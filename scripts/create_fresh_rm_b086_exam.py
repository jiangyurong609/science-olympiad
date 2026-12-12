"""Issue a genuinely fresh exam and question identities; preserve all earlier work.

Default is read-only. --apply needs SOPLAT_PROD_WRITE=1 and SOPLAT_PROD_EXPOSE=1.
The existing source-paper classifier earns publication; no disposition is assigned.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
import os

from sqlalchemy import func, select, text

from app.models.entities import AuditLog, Attempt, Exam, ExamItem, Question, Source, SourceSnapshot
from app.services.past_test_import import _snapshot
from app.services.source_paper_practice import MODE, snapshot_digest
from app.services.student_visibility import can_start_new_attempt, classify_exam
from scripts.import_rm_b086 import OUT, write_json

FRESH_KEY = "rm-b086-fresh-exam-20261128-01"
TITLE = "Rocks and Minerals B — Mock Exam 10 (B086)"
ACTION = "rm_b086_fresh_exam_create"


def create_fresh(db, old_id=474):
    existing = [e for e in db.scalars(select(Exam).where(Exam.event_id == 61))
                if (e.blueprint or {}).get("fresh_exam_key") == FRESH_KEY]
    if existing:
        if len(existing) != 1:
            raise ValueError("Duplicate fresh release keys")
        return {"action": "already_created", "exam_id": existing[0].id}
    old = db.get(Exam, old_id)
    if not old or classify_exam(db, old) != MODE:
        raise ValueError("Original must be the released source paper")
    old_items = db.scalars(select(ExamItem).where(ExamItem.exam_id == old_id)
                          .order_by(ExamItem.position)).all()
    if len(old_items) != 86:
        raise ValueError("Incomplete source paper")
    before = {"published": old.published, "blueprint": deepcopy(old.blueprint)}
    parent_source = db.get(Source, old.blueprint["exam_source_id"])
    source = Source(url=parent_source.url + "/" + FRESH_KEY,
                    title=parent_source.title + " — fresh exam copy",
                    publisher=parent_source.publisher, rights_status=parent_source.rights_status,
                    license_name=parent_source.license_name, content_hash=parent_source.content_hash,
                    extracted_text=parent_source.extracted_text,
                    metadata_json={**deepcopy(parent_source.metadata_json or {}),
                                   "import_id": FRESH_KEY, "parent_source_id": parent_source.id})
    db.add(source)
    db.flush()
    parent_snapshot = db.scalar(select(SourceSnapshot).where(SourceSnapshot.source_id == parent_source.id)
                                .order_by(SourceSnapshot.id.desc()))
    if parent_snapshot:
        db.add(SourceSnapshot(source_id=source.id, final_url=source.url,
            content_hash=parent_snapshot.content_hash, content_type=parent_snapshot.content_type,
            byte_count=parent_snapshot.byte_count, extracted_text=parent_snapshot.extracted_text,
            metadata_json={"parent_snapshot_id": parent_snapshot.id, "import_id": FRESH_KEY}))
    new = Exam(event_id=old.event_id, organization_id=old.organization_id, title=TITLE,
               duration_minutes=old.duration_minutes, published=False, release_class=MODE,
               question_ids=[], blueprint={k: deepcopy(v) for k, v in old.blueprint.items()
                   if k not in {"source_paper_release", "preview_release", "paper_preview_url"}})
    db.add(new)
    db.flush()
    new_items = []
    for row in old_items:
        parent = db.get(Question, row.question_id)
        q = Question(event_id=parent.event_id, source_id=source.id, concept_id=parent.concept_id,
                     status="draft", version=1,
                     **{k: deepcopy(getattr(parent, k)) for k in ["question_type", "stem", "choices", "assets",
                         "answer_spec", "explanation", "difficulty", "cognitive_level", "estimated_seconds",
                         "validation_report", "similarity_report"]},
                     citations=[{**c, "source_id": source.id} if c.get("source_id") == parent_source.id else deepcopy(c)
                                for c in (parent.citations or [])],
                     generation_provenance={**deepcopy(parent.generation_provenance or {}),
                         "import_id": FRESH_KEY, "exam_source_id": source.id,
                         "parent_question_id": parent.id, "fresh_exam_key": FRESH_KEY})
        db.add(q)
        db.flush()
        snap = _snapshot(q)
        for key in ["scored", "scoring_note", "figure_missing", "presentation"]:
            if key in row.snapshot:
                snap[key] = deepcopy(row.snapshot[key])
        copied = ExamItem(exam_id=new.id, question_id=q.id, question_version=q.version,
                          position=row.position, snapshot=snap)
        db.add(copied)
        new_items.append(copied)
    new.question_ids = [i.question_id for i in new_items]
    new.blueprint = {**new.blueprint, "import_id": FRESH_KEY, "fresh_exam_key": FRESH_KEY,
                     "exam_source_id": source.id, "parent_exam_id": old.id,
                     "retired": False, "publication_mode": MODE, "strict_timer": True}
    db.flush()
    audit = AuditLog(action=ACTION, entity_type="exam", entity_id=str(new.id), details={
        "old_exam_id": old.id, "old_before": before, "new_exam_id": new.id,
        "fresh_exam_key": FRESH_KEY, "new_question_ids": new.question_ids,
        "prior_attempts_preserved": db.scalar(select(func.count(Attempt.id)).where(Attempt.exam_id == old.id)),
        "rollback": f"SOPLAT_PROD_WRITE=1 .venv/bin/python -m scripts.create_fresh_rm_b086_exam rollback --exam-id {new.id} --apply"})
    db.add(audit)
    db.flush()
    new.blueprint = {**new.blueprint, "source_paper_release": {
        **deepcopy(old.blueprint["source_paper_release"]),
        "snapshot_sha256": snapshot_digest(new_items), "release_audit_id": audit.id}}
    if set(new.question_ids) & set(old.question_ids):
        raise ValueError("Fresh exam reused question identities")
    new.published = True
    db.flush()
    if not can_start_new_attempt(db, new)[0]:
        raise ValueError("Fresh exam did not earn source-paper practice classification")
    old.published = False
    old.blueprint = {**old.blueprint, "retired": True, "replaced_by_exam_id": new.id,
                     "retired_reason": "Replaced by a new exam with fresh question identities; earlier work retained"}
    return {"action": "created_fresh_exam", "exam_id": new.id, "old_exam_id": old.id,
            "title": new.title, "questions": len(new.question_ids), "new_question_ids": True,
            "startable": True, "prior_work_preserved": True,
            "attempts_on_new_exam": db.scalar(select(func.count(Attempt.id)).where(Attempt.exam_id == new.id)),
            "scoring_summary": new.blueprint["scoring_summary"]}


def rollback(db, exam_id):
    new = db.get(Exam, exam_id)
    if not new or (new.blueprint or {}).get("fresh_exam_key") != FRESH_KEY:
        raise ValueError("Not this fresh exam")
    audit = db.get(AuditLog, new.blueprint["source_paper_release"]["release_audit_id"])
    if not audit or audit.action != ACTION:
        raise ValueError("Rollback record missing")
    old = db.get(Exam, audit.details["old_exam_id"])
    old.published = audit.details["old_before"]["published"]
    old.blueprint = audit.details["old_before"]["blueprint"]
    new.published = False
    new.blueprint = {**new.blueprint, "retired": True, "retired_reason": "Fresh exam release rolled back"}
    db.add(AuditLog(action=ACTION + "_rollback", entity_type="exam", entity_id=str(new.id),
                    details={"restored_exam_id": old.id, "retained_exam_id": new.id}))
    return {"restored_exam_id": old.id, "retained_unpublished_exam_id": new.id}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=["create", "rollback"])
    ap.add_argument("--exam-id", type=int, default=474)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    if args.apply and (os.environ.get("SOPLAT_PROD_WRITE") != "1"
                       or args.command == "create" and os.environ.get("SOPLAT_PROD_EXPOSE") != "1"):
        raise ValueError("--apply needs SOPLAT_PROD_WRITE=1; publication also needs SOPLAT_PROD_EXPOSE=1")
    if args.apply and args.command == "create":
        from scripts.publish_rm_b086_preview import check_live
        check_live()
    from scripts.release_rm_station_exam import connect
    from sqlalchemy.orm import Session
    engine = connect()
    try:
        with Session(engine) as db:
            if not args.apply:
                db.execute(text("SET TRANSACTION READ ONLY"))
                exam = db.get(Exam, args.exam_id)
                result = {"action": "dry_run_no_writes", "command": args.command,
                          "exam_id": exam.id, "title": exam.title, "new_question_identities": True}
            else:
                result = create_fresh(db, args.exam_id) if args.command == "create" else rollback(db, args.exam_id)
                db.commit()
        if args.apply:
            write_json(OUT / ("fresh-exam-release.json" if args.command == "create" else "fresh-exam-rollback.json"), result)
        print(json.dumps(result, indent=2))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
