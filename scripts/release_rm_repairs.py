"""Publish one corrected immutable edition at a time; retain prior student attempts.

Requires exact review + grader calibration, live asset hashes and earned startability.
Default read-only. Rollback restores the old publication metadata without deleting work.
"""

import argparse
from copy import deepcopy
import hashlib
import json
import os
from sqlalchemy import select, text, func
from sqlalchemy.orm import Session
from app.models.entities import AuditLog, Attempt, Exam, ExamItem, Question, Source, SourceSnapshot
from app.services import rm_exam_loader as loader
from app.services.source_paper_practice import MODE, snapshot_digest
from app.services.student_visibility import can_start_new_attempt, classify_exam
from app.services.rm_b086_corrected import SPEC_PATH as SOURCE
from app.services.rm_paper_expansion import SPEC_PATH as MOCKS

ACTION = "rm_exam_gap_repair_20261129"
PARENTS = {"b086": 475, "mock11": 476, "mock12": 477}


def load_specs(which):
    if which == "b086":
        return json.loads(SOURCE.read_text()), None
    suite = json.loads(MOCKS.read_text())
    number = 11 if which == "mock11" else 12
    return next(t for t in suite["tests"] if t["test_id"] == f"rm-2027-b-mock-{number}"), suite[
        "meta"
    ]


def source_draft(db, old, spec):
    key = spec["test_id"]
    source = Source(
        url=f"corrected-source-practice://{key}",
        title=spec["title"],
        publisher="B086 source with explicit corrected-practice additions",
        content_hash=loader.spec_sha256(spec),
        metadata_json={
            "import_id": key,
            "parent_source_id": old.blueprint["exam_source_id"],
            "original_source_sha256": spec["source_sha256"],
            "corrected_edition": True,
            "edition_note": spec["edition_note"],
            "spec_sha256": loader.spec_sha256(spec),
        },
    )
    db.add(source)
    db.flush()
    db.add(
        SourceSnapshot(
            source_id=source.id,
            final_url=source.url,
            content_hash=source.content_hash,
            content_type="application/json",
            extracted_text="\n\n".join(i["stem"] for i in spec["items"]),
            metadata_json={"corrected_practice": True, "original_source_preserved": True},
        )
    )
    items = []
    for i in spec["items"]:
        q = Question(
            event_id=old.event_id,
            source_id=source.id,
            status="draft",
            version=1,
            question_type=i["question_type"],
            stem=i["stem"],
            choices=i["choices"],
            assets=i["assets"],
            answer_spec=i["answer_spec"],
            explanation=i["reference_answer"],
            citations=[{"source_id": source.id}] + [{"url": u} for u in i["scientific_sources"]],
            difficulty=0.6,
            cognitive_level="analysis",
            generation_provenance={
                "import_kind": "past_test",
                "import_id": key,
                "source_page": i["page"],
                "source_key": i["source_key"],
                "original_stem": i["original_stem"],
                "original_hold_reasons": i["original_hold_reasons"],
                "adaptation_kind": i["adaptation_kind"],
                "topic_tags": i["topic_tags"],
                "hold_reasons": [],
                "image_dependent": bool(i["assets"]),
                "spec_sha256": loader.spec_sha256(spec),
            },
        )
        db.add(q)
        db.flush()
        items.append((q, i))
    exam = Exam(
        event_id=old.event_id,
        title=spec["title"],
        duration_minutes=50,
        published=False,
        release_class=MODE,
        question_ids=[q.id for q, _ in items],
        blueprint={
            "import_kind": "past_test",
            "import_id": key,
            "exam_source_id": source.id,
            "source_sha256": source.content_hash,
            "original_source_sha256": spec["source_sha256"],
            "question_count": 86,
            "total_points": 375,
            "publication_mode": MODE,
            "strict_timer": True,
            "corrected_edition": True,
            "edition_note": spec["edition_note"],
            "corrected_positions": spec["corrected_positions"],
            "scoring_summary": {"original_points": 375, "scored_points": 375, "unscored_count": 0},
        },
    )
    db.add(exam)
    db.flush()
    snapshots = []
    for position, (q, i) in enumerate(items):
        snap = loader._snapshot(q)
        snap.update(
            scored=True, scoring_note="", figure_missing=False, presentation=i["presentation"]
        )
        row = ExamItem(
            exam_id=exam.id,
            question_id=q.id,
            question_version=q.version,
            position=position,
            snapshot=snap,
        )
        db.add(row)
        snapshots.append(row)
    db.flush()
    exam.blueprint = {
        **exam.blueprint,
        "source_paper_release": {
            "snapshot_sha256": snapshot_digest(snapshots),
            "original_points": 375,
            "scored_points": 375,
            "unscored_positions": [],
            "verified_figure_sha256": sorted(
                {a["sha256"] for i in spec["items"] for a in i["assets"]}
            ),
        },
    }
    return exam


def publish(db, which):
    spec, meta = load_specs(which)
    old = db.get(Exam, PARENTS[which])
    sha = loader.spec_sha256(spec)
    existing = [
        e
        for e in db.scalars(select(Exam).where(Exam.event_id == old.event_id))
        if (e.blueprint or {}).get("repair_release", {}).get("spec_sha256") == sha
    ]
    if existing:
        return {"already_created": existing[0].id, "published": existing[0].published}
    before = {"published": old.published, "blueprint": deepcopy(old.blueprint)}
    if which == "b086":
        new = source_draft(db, old, spec)
    else:
        result = loader.load_test(db, old.event, spec, meta, replace=True)
        new = db.get(Exam, result["exam_id"])
    audit = AuditLog(
        action=ACTION,
        entity_type="exam",
        entity_id=str(new.id),
        details={
            "old_exam_id": old.id,
            "before": before,
            "new_exam_id": new.id,
            "spec_sha256": sha,
            "prior_attempts_preserved": db.scalar(
                select(func.count(Attempt.id)).where(Attempt.exam_id == old.id)
            ),
            "rollback": f"SOPLAT_PROD_WRITE=1 python -m scripts.release_rm_repairs rollback --exam-id {new.id} --apply",
        },
    )
    db.add(audit)
    db.flush()
    new.blueprint = {
        **new.blueprint,
        "repair_release": {"audit_id": audit.id, "spec_sha256": sha, "old_exam_id": old.id},
    }
    if which == "b086":
        new.blueprint = {
            **new.blueprint,
            "source_paper_release": {
                **new.blueprint["source_paper_release"],
                "release_audit_id": audit.id,
            },
        }
    old.published = False
    old.blueprint = {
        **old.blueprint,
        "retired": True,
        "replaced_by_exam_id": new.id,
        "retired_reason": "Superseded by corrected immutable edition; original work retained",
    }
    new.published = True
    db.flush()
    allowed, reason = can_start_new_attempt(db, new)
    if not allowed:
        raise ValueError("Earned start gate refused: " + reason)
    if set(new.question_ids) & set(old.question_ids):
        raise ValueError("Reused question identities")
    rows = db.scalars(select(ExamItem).where(ExamItem.exam_id == new.id)).all()
    if len(rows) != 86 or sum(float(r.snapshot["answer_spec"]["points"]) for r in rows) != 375:
        raise ValueError("Wrong count/points")
    return {
        "exam_id": new.id,
        "old_exam_id": old.id,
        "title": new.title,
        "questions": 86,
        "scored_points": 375,
        "strict_timer": new.blueprint["strict_timer"],
        "classification": classify_exam(db, new),
        "startable": True,
        "audit_id": audit.id,
        "prior_attempts_preserved": audit.details["prior_attempts_preserved"],
    }


def rollback(db, eid):
    new = db.get(Exam, eid)
    release = (new.blueprint or {}).get("repair_release") if new else None
    if not release:
        raise ValueError("Not a gap-repair edition")
    audit = db.get(AuditLog, release["audit_id"])
    if not audit or audit.action != ACTION:
        raise ValueError("Missing rollback audit")
    old = db.get(Exam, audit.details["old_exam_id"])
    old.published = audit.details["before"]["published"]
    old.blueprint = audit.details["before"]["blueprint"]
    new.published = False
    new.blueprint = {
        **new.blueprint,
        "retired": True,
        "retired_reason": "Gap repair rollback; work retained",
    }
    db.add(
        AuditLog(
            action=ACTION + "_rollback",
            entity_type="exam",
            entity_id=str(eid),
            details={"restored_exam_id": old.id, "retained_exam_id": new.id},
        )
    )
    return {"restored_exam_id": old.id, "retained_unpublished_exam_id": new.id}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=["publish", "rollback"])
    ap.add_argument("--which", choices=list(PARENTS))
    ap.add_argument("--exam-id", type=int)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    if a.apply and (
        os.environ.get("SOPLAT_PROD_WRITE") != "1"
        or a.command == "publish"
        and os.environ.get("SOPLAT_PROD_EXPOSE") != "1"
    ):
        raise ValueError("Explicit production write/expose flags required")
    if a.command == "publish":
        if not a.which:
            raise ValueError("Choose exactly one edition")
        from scripts.review_rm_repairs import require_review

        require_review()
        calibration = json.loads((SOURCE.parent / "grading-calibration.json").read_text())
        expected = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (SOURCE, MOCKS)}
        if not calibration.get("passed") or calibration.get("spec_hashes") != expected:
            raise ValueError("Stale or failed grading calibration")
        if a.apply:
            from scripts.build_rm_expanded_mocks import check_live_assets

            spec, meta = load_specs(a.which)
            check_live_assets({}, spec)
    from scripts.release_rm_station_exam import connect

    engine = connect()
    try:
        with Session(engine) as db:
            if not a.apply:
                db.execute(text("SET TRANSACTION READ ONLY"))
                result = {"dry_run": True, "which": a.which, "command": a.command}
            else:
                result = publish(db, a.which) if a.command == "publish" else rollback(db, a.exam_id)
                db.commit()
        if a.apply:
            (
                SOURCE.parent
                / (
                    f"{a.which}-release.json"
                    if a.command == "publish"
                    else f"rollback-{a.exam_id}.json"
                )
            ).write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result, indent=2))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
