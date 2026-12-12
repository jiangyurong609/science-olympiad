"""Put the B086 source paper in the normal saved/submit/retake exam runner.

Unresolved items remain present with blank scoring keys. Publication is earned by the
source-paper classifier; this script NEVER assigns a disposition or human approval.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
import os

from sqlalchemy import func, select

from app.models.entities import Attempt, AuditLog, Exam, ExamItem, Question
from app.services.scoring import is_gradeable
from app.services.source_paper_practice import MODE, snapshot_digest
from app.services.student_visibility import can_start_new_attempt, classify_exam
from scripts.import_rm_b086 import IMPORT_ID, OUT, SPEC, validate, write_json

ACTION = "rm_b086_saved_exam_release"


def release(db, exam_id=474):
    exam = db.get(Exam, exam_id)
    if not exam or (exam.blueprint or {}).get("import_id") != IMPORT_ID:
        raise ValueError("Not the imported B086 paper")
    if db.scalar(select(func.count(Attempt.id)).where(Attempt.exam_id == exam_id)):
        raise ValueError("Refusing to alter snapshots after a student has started")
    if (exam.blueprint or {}).get("publication_mode") == MODE:
        raise ValueError("Already released; inspect rather than replay")
    spec = json.loads(SPEC.read_text())
    validate(spec)
    rows = db.scalars(select(ExamItem).where(ExamItem.exam_id == exam_id).order_by(ExamItem.position)).all()
    if len(rows) != 86:
        raise ValueError("Incomplete paper")
    before = {"title": exam.title, "blueprint": deepcopy(exam.blueprint),
              "published": exam.published, "release_class": exam.release_class,
              "rows": []}
    file_by_hash = {f["sha256"]: name for name, f in spec["figures"].items()}
    for row, item in zip(rows, spec["items"]):
        q = db.get(Question, row.question_id)
        if not row.snapshot["stem"].endswith(item["stem"]) or not q.generation_provenance.get("topic_tags"):
            raise ValueError("Source differs from reviewed transcription")
        before["rows"].append({"id": row.id, "question_id": q.id,
                               "snapshot": deepcopy(row.snapshot), "question_version": row.question_version,
                               "q_version": q.version, "q_assets": deepcopy(q.assets)})
        assets = deepcopy(q.assets)
        for asset in assets:
            asset["url"] = "/static/papers/rocks-and-minerals-b086/figures/" + file_by_hash[asset["sha256"]]
        if assets != q.assets:
            q.assets = assets
            q.version += 1
        snap = deepcopy(row.snapshot)
        snap["assets"] = assets
        snap["scored"] = is_gradeable(snap["question_type"], snap["answer_spec"])
        snap["scoring_note"] = ("This source question or its key needs review. Your answer is saved, but this item does not count toward your score."
                                if not snap["scored"] else "")
        snap["figure_missing"] = item["position"] == 57
        row.snapshot, row.question_version = snap, q.version
    audit = AuditLog(action=ACTION, entity_type="exam", entity_id=str(exam.id),
                     details={"before": before, "owner_request": "Normal mock exam with direct start and repeat attempts",
                              "rollback": f"SOPLAT_PROD_WRITE=1 .venv/bin/python -m scripts.release_rm_b086_attempts rollback --exam-id {exam.id} --apply"})
    db.add(audit)
    db.flush()
    held = [r.position + 1 for r in rows if not r.snapshot["scored"]]
    scored = sum(r.snapshot["answer_spec"]["points"] for r in rows if r.snapshot["scored"])
    original = sum(r.snapshot["answer_spec"]["points"] for r in rows)
    exam.title = "Rocks and Minerals B — B086 Past Paper"
    exam.release_class = MODE
    exam.blueprint = {**exam.blueprint, "publication_mode": MODE,
                      "publication_blocked": False,
                      "scoring_summary": {"original_points": original, "scored_points": scored,
                                          "unscored_count": len(held)},
                      "source_paper_release": {"snapshot_sha256": snapshot_digest(rows),
                          "original_points": original, "scored_points": scored,
                          "unscored_positions": held, "verified_figure_sha256": sorted(file_by_hash),
                          "release_audit_id": audit.id}}
    exam.published = True
    db.flush()
    allowed, reason = can_start_new_attempt(db, exam)
    if not allowed or classify_exam(db, exam) != MODE:
        raise ValueError("Source-paper classification refused: " + reason)
    return {"exam_id": exam.id, "title": exam.title, "published": True,
            "disposition": exam.disposition, "earned_classification": classify_exam(db, exam),
            "startable": True, "questions": 86, "original_points": original,
            "scored_points": scored, "unscored_positions": held, "release_audit_id": audit.id}


def rollback(db, exam_id=474):
    exam = db.get(Exam, exam_id)
    release_meta = (exam.blueprint or {}).get("source_paper_release") if exam else None
    if not release_meta:
        raise ValueError("Not a source-paper release")
    audit = db.get(AuditLog, release_meta["release_audit_id"])
    if not audit or audit.action != ACTION:
        raise ValueError("Missing rollback record")
    attempts = db.scalar(select(func.count(Attempt.id)).where(Attempt.exam_id == exam_id))
    if not attempts:
        before = audit.details["before"]
        for old in before["rows"]:
            row = db.get(ExamItem, old["id"])
            q = db.get(Question, old["question_id"])
            row.snapshot, row.question_version = old["snapshot"], old["question_version"]
            q.assets, q.version = old["q_assets"], old["q_version"]
        exam.title, exam.blueprint = before["title"], before["blueprint"]
        exam.release_class = before["release_class"]
    # Once work exists, retain immutable snapshots for resumption. In either case
    # rollback closes new attempts instead of deleting student rows.
    exam.published = False
    db.add(AuditLog(action=ACTION + "_rollback", entity_type="exam", entity_id=str(exam.id),
                    details={"retained_attempts": attempts, "published": False}))
    return {"exam_id": exam_id, "published": False, "retained_attempts": attempts}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=["publish", "rollback"])
    ap.add_argument("--exam-id", type=int, default=474)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    if not args.apply:
        print(json.dumps({"action": "dry_run_no_writes", "command": args.command,
                          "exam_id": args.exam_id, "questions": 86, "scored_points": 224}))
        return
    if os.environ.get("SOPLAT_PROD_WRITE") != "1" or (args.command == "publish" and os.environ.get("SOPLAT_PROD_EXPOSE") != "1"):
        raise ValueError("--apply needs SOPLAT_PROD_WRITE=1; publishing also needs SOPLAT_PROD_EXPOSE=1")
    if args.command == "publish":
        from scripts.publish_rm_b086_preview import check_live
        check_live()
    from scripts.release_rm_station_exam import connect
    from sqlalchemy.orm import Session
    engine = connect()
    try:
        with Session(engine) as db:
            result = release(db, args.exam_id) if args.command == "publish" else rollback(db, args.exam_id)
            db.commit()
        write_json(OUT / ("saved-exam-release.json" if args.command == "publish" else "saved-exam-rollback.json"), result)
        print(json.dumps(result, indent=2))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
