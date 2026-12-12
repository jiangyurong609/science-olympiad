"""Release one optimized immutable mock edition; audit and preserve prior student work."""

import argparse
from contextlib import contextmanager
import hashlib, json, os
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.services.rm_optimized_mocks import SPEC_PATH, OUT, validate_suite
from app.models.entities import AuditLog, Exam
from scripts import release_rm_repairs as common

PARENTS = {"mock11": 479, "mock12": 480}
ACTION = "rm_mock_evidence_optimization_20261129"


def load_specs(which):
    suite = json.loads(SPEC_PATH.read_text())
    number = 11 if which == "mock11" else 12
    return next(t for t in suite["tests"] if t["test_id"] == f"rm-2027-b-mock-{number}"), suite[
        "meta"
    ]


@contextmanager
def configuration():
    prior = common.PARENTS, common.ACTION, common.load_specs
    common.PARENTS, common.ACTION, common.load_specs = PARENTS, ACTION, load_specs
    try:
        yield
    finally:
        common.PARENTS, common.ACTION, common.load_specs = prior


def publish(db, which):
    with configuration():
        return common.publish(db, which)


def rollback(db, eid):
    with configuration():
        return common.rollback(db, eid)


def require_evidence():
    from scripts.review_rm_optimized import require_review

    require_review()
    suite = json.loads(SPEC_PATH.read_text())
    errors = validate_suite(suite)
    if errors:
        raise ValueError(errors)
    cal = json.loads((OUT / "grading-calibration.json").read_text())
    if (
        not cal.get("passed")
        or cal.get("spec_sha256") != hashlib.sha256(SPEC_PATH.read_bytes()).hexdigest()
    ):
        raise ValueError("Stale/failed calibration")
    if (
        cal.get("grader_sha256")
        != hashlib.sha256(open("app/services/answer_grading.py", "rb").read()).hexdigest()
    ):
        raise ValueError("Grader changed after calibration")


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
            raise ValueError("Choose one exam")
        require_evidence()
        if a.apply:
            from scripts.build_rm_expanded_mocks import check_live_assets

            test, meta = load_specs(a.which)
            check_live_assets({}, test)
    from scripts.release_rm_station_exam import connect

    engine = connect()
    try:
        with Session(engine) as db:
            if not a.apply:
                db.execute(text("SET TRANSACTION READ ONLY"))
                result = {"dry_run": True, "which": a.which, "command": a.command}
            elif a.command == "publish":
                result = publish(db, a.which)
                if result.get("exam_id"):
                    e = db.get(Exam, result["exam_id"])
                    audit = db.get(AuditLog, result["audit_id"])
                    evidence = {
                        name: hashlib.sha256((OUT / name).read_bytes()).hexdigest()
                        for name in ["review.json", "grading-calibration.json"]
                    }
                    audit.details = {
                        **audit.details,
                        "evidence_sha256": evidence,
                        "rollback": f"SOPLAT_PROD_WRITE=1 PYTHONPATH=. .venv/bin/python -m scripts.release_rm_optimized rollback --exam-id {e.id} --apply",
                    }
                db.commit()
            else:
                result = rollback(db, a.exam_id)
                db.commit()
        if a.apply:
            (
                OUT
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
