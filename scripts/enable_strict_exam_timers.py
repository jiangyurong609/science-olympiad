"""Audit all exam timers. Never change an attempt, its deadline, or its saved work.

Rollback: SOPLAT_PROD_WRITE=1 python -m scripts.enable_strict_exam_timers --rollback AUDIT_ID --apply
"""

import argparse
from copy import deepcopy
import json
import os
from sqlalchemy import select, text
from sqlalchemy.orm import Session
from app.models.entities import AuditLog, Attempt, Exam

ACTION = "all_exams_strict_timer_20261128"


def enable(db):
    exams = db.scalars(select(Exam).order_by(Exam.id).with_for_update()).all()
    before = {
        str(e.id): {
            "present": "strict_timer" in (e.blueprint or {}),
            "value": deepcopy((e.blueprint or {}).get("strict_timer")),
        }
        for e in exams
        if (e.blueprint or {}).get("strict_timer") is not True
    }
    paused = db.scalars(
        select(Attempt.id).where(Attempt.status == "in_progress", Attempt.paused_at.is_not(None))
    ).all()
    audit = AuditLog(
        action=ACTION,
        entity_type="exam_library",
        entity_id="all",
        details={
            "before": before,
            "legacy_paused_attempt_ids": paused,
            "transition": "Preserve existing pause until first resume; no new pauses.",
            "attempts_modified": 0,
        },
    )
    db.add(audit)
    db.flush()
    for e in exams:
        if str(e.id) in before:
            e.blueprint = {**(e.blueprint or {}), "strict_timer": True}
    return {
        "audit_id": audit.id,
        "exams_updated": len(before),
        "exams_checked": len(exams),
        "legacy_paused_preserved": len(paused),
        "attempts_modified": 0,
        "rollback": f"SOPLAT_PROD_WRITE=1 python -m scripts.enable_strict_exam_timers --rollback {audit.id} --apply",
    }


def rollback(db, audit_id):
    audit = db.get(AuditLog, audit_id)
    if not audit or audit.action != ACTION:
        raise ValueError("Wrong strict-timer audit")
    for eid, previous in audit.details["before"].items():
        exam = db.get(Exam, int(eid))
        bp = dict(exam.blueprint or {})
        if previous["present"]:
            bp["strict_timer"] = previous["value"]
        else:
            bp.pop("strict_timer", None)
        exam.blueprint = bp
    db.add(
        AuditLog(
            action=ACTION + "_rollback",
            entity_type="exam_library",
            entity_id="all",
            details={"audit_id": audit_id, "attempts_modified": 0},
        )
    )
    return {"restored_exams": len(audit.details["before"]), "attempts_modified": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--rollback", type=int)
    args = parser.parse_args()
    if args.apply and os.environ.get("SOPLAT_PROD_WRITE") != "1":
        raise ValueError("--apply requires SOPLAT_PROD_WRITE=1")
    from scripts.release_rm_station_exam import connect

    engine = connect()
    try:
        with Session(engine) as db:
            if args.apply:
                result = rollback(db, args.rollback) if args.rollback else enable(db)
                db.commit()
            else:
                db.execute(text("SET TRANSACTION READ ONLY"))
                exams = db.scalars(select(Exam)).all()
                result = {
                    "dry_run": True,
                    "exam_count": len(exams),
                    "need_update": sum(
                        (e.blueprint or {}).get("strict_timer") is not True for e in exams
                    ),
                    "rollback_audit": args.rollback,
                }
            print(json.dumps(result, indent=2))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
