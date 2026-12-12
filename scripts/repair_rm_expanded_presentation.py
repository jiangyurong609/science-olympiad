"""Restore student-visible section and tiebreaker metadata; never alter exam keys."""

import argparse
import copy
import json
import os

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.models.entities import Attempt, AuditLog, Exam, ExamItem
from app.services import rm_exam_loader as loader
from app.services.rm_expanded_mocks import SPEC_PATH
from scripts.release_rm_station_exam import connect


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    if args.apply and os.environ.get("SOPLAT_PROD_WRITE") != "1":
        raise ValueError("Explicit production write opt-in required")
    suite = json.loads(SPEC_PATH.read_text())
    engine = connect()
    results = []
    with Session(engine) as db:
        if args.apply:
            # Prevent a new student attempt between the zero-attempt check and commit.
            db.execute(text("SET LOCAL lock_timeout = '5s'"))
            db.execute(text("LOCK TABLE attempts IN SHARE MODE"))
        else:
            db.execute(text("SET TRANSACTION READ ONLY"))
        for test, eid in zip(suite["tests"], [462, 463, 464]):
            exam = (
                db.scalar(select(Exam).where(Exam.id == eid).with_for_update())
                if args.apply
                else db.get(Exam, eid)
            )
            if exam.event_id != 61 or exam.blueprint["generated_original"][
                "spec_sha256"
            ] != loader.spec_sha256(test):
                raise ValueError("Live paper does not match reviewed source")
            if db.scalar(select(func.count(Attempt.id)).where(Attempt.exam_id == eid)):
                raise ValueError("A student attempt exists; stop and reassess")
            authored = {i["position"]: i for i in test["items"]}
            stations = {s["number"]: s["title"] for s in test["stations"]}
            before = []
            for item in db.scalars(
                select(ExamItem).where(ExamItem.exam_id == eid).order_by(ExamItem.position)
            ):
                source = authored[item.position + 1]
                section = f"Station {source['station']}: {stations[source['station']]}"
                if item.position == 0:
                    section = (
                        test["instructions"]
                        + " This online paper allows navigation between sections; it is not a locked physical station rotation. "
                        + section
                    )
                presentation = {
                    "section": section,
                    "tiebreaker": source["position"] in test["tiebreaker_positions"],
                }
                snapshot = copy.deepcopy(item.snapshot)
                if snapshot.get("presentation") == presentation:
                    continue
                before.append(
                    {
                        "item_id": item.id,
                        "presentation_present": "presentation" in snapshot,
                        "presentation": snapshot.get("presentation"),
                    }
                )
                original = copy.deepcopy(snapshot)
                snapshot["presentation"] = presentation
                assert {k: v for k, v in snapshot.items() if k != "presentation"} == {
                    k: v for k, v in original.items() if k != "presentation"
                }
                if args.apply:
                    item.snapshot = snapshot
            if args.apply and before:
                db.add(
                    AuditLog(
                        actor_user_id=None,
                        action="rm_expanded_presentation_repair",
                        entity_type="exam",
                        entity_id=str(eid),
                        details={
                            "old_presentation": before,
                            "science_and_keys_unchanged": True,
                            "source_sha256": loader.spec_sha256(test),
                        },
                    )
                )
            results.append(
                {"exam_id": eid, "items_updated": len(before), "science_and_keys_unchanged": True}
            )
        if args.apply:
            db.commit()
    engine.dispose()
    print(json.dumps({"applied": args.apply, "exams": results}, indent=2))


if __name__ == "__main__":
    main()
