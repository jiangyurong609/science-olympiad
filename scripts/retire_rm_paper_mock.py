"""Reversible publication rollback; keep every question, attempt and response."""

import argparse
import json
import os
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.models.entities import AuditLog, Exam


def retire(db, exam_id):
    exam = db.get(Exam, exam_id)
    if not exam or (exam.blueprint or {}).get("generated_original", {}).get("test_id") not in {
        "rm-2027-b-mock-11",
        "rm-2027-b-mock-12",
    }:
        raise ValueError("Not one of the new written papers")
    exam.published = False
    exam.blueprint = {
        **exam.blueprint,
        "retired": True,
        "retired_reason": "Written-paper publication rolled back; student work retained",
    }
    db.add(
        AuditLog(
            action="rm_written_paper_unpublished",
            entity_type="exam",
            entity_id=str(exam.id),
            details={"retained_all_work": True},
        )
    )
    return {"exam_id": exam.id, "published": False, "retained_all_work": True}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--exam-id", type=int, required=True)
    p.add_argument("--apply", action="store_true")
    a = p.parse_args()
    if a.apply and os.environ.get("SOPLAT_PROD_WRITE") != "1":
        raise ValueError("Write opt-in required")
    from scripts.release_rm_station_exam import connect

    engine = connect()
    try:
        with Session(engine) as db:
            if a.apply:
                result = retire(db, a.exam_id)
                db.commit()
            else:
                db.execute(text("SET TRANSACTION READ ONLY"))
                exam = db.get(Exam, a.exam_id)
                result = {"dry_run": True, "exam_id": exam.id, "published": exam.published}
        print(json.dumps(result, indent=2))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
