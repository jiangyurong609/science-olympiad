"""Review, prepare, publish or reversibly unpublish ONE freshwater paper at a time."""

from __future__ import annotations
import argparse
import json
import os
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.entities import AuditLog, Event, Exam, ExamItem
from app.services.dp_coach_mocks import SPEC_PATH, generate_suite
from app.services import dp_exam_loader as loader, dp_exam_profile as profile
from scripts.release_rm_station_exam import connect
from scripts.build_rm_expanded_mocks import store_inline_assets
from scripts.review_dp_coach_mocks import require_review
from app.services.student_visibility import can_start_new_attempt


def activate_one(db, exam, test):
    import copy

    exam.published = True
    if not can_start_new_attempt(db, exam)[0]:
        raise ValueError("Start gate refused paper")
    if test.get("replaces_exam_id") and not exam.blueprint.get("coach_replaces"):
        old = db.get(Exam, test["replaces_exam_id"])
        if old.event_id != 58 or not old.published:
            raise ValueError("Prior paper state changed")
        prior = {
            "id": old.id,
            "published": old.published,
            "blueprint": copy.deepcopy(old.blueprint),
        }
        old.published = False
        old.blueprint = {
            **old.blueprint,
            "archived_by_coach_exam": exam.id,
            "archive_reason": "Corrected immutable freshwater replacement; attempts retained",
        }
        exam.blueprint = {**exam.blueprint, "coach_replaces": prior}


def rollback_one(db, event, test):
    existing = loader.find_existing(db, event, test["test_id"])
    result = loader.retire_test(db, event, test["test_id"], "Corrective rollback")
    for exam in existing:
        prior = exam.blueprint.get("coach_replaces")
        if prior:
            old = db.get(Exam, prior["id"])
            if old and old.blueprint.get("archived_by_coach_exam") == exam.id:
                old.published = prior["published"]
                old.blueprint = prior["blueprint"]
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action", choices=["generate", "check", "prepare", "publish", "rollback"])
    ap.add_argument("--test-id")
    ap.add_argument("--spec-path", type=__import__("pathlib").Path, default=SPEC_PATH)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    if args.action == "generate":
        if args.spec_path.resolve() != SPEC_PATH.resolve():
            raise ValueError("Use the dedicated builder for an alternate exam suite; refusing to overwrite the original source")
        SPEC_PATH.write_text(json.dumps(generate_suite(), indent=1) + "\n")
    suite = json.loads(args.spec_path.read_text())
    for t in suite["tests"]:
        if profile.check_profile(profile.summarize(t["items"])):
            raise ValueError("Profile violation")
        if not set(t["profile"]["topic_count"]) == set(profile.TOPIC_LABEL):
            raise ValueError("Missing freshwater topic")
        if not all(
            i["answer"] is not None and i["rubric"] and i["science_source"] for i in t["items"]
        ):
            raise ValueError("Missing key/rubric/source")
    if args.action in {"generate", "check"}:
        print(
            json.dumps(
                [{"test_id": t["test_id"], "profile": t["profile"]} for t in suite["tests"]],
                indent=2,
            )
        )
        return
    test = next(t for t in suite["tests"] if t["test_id"] == args.test_id)
    if not args.apply:
        print(
            json.dumps(
                {
                    "action": "dry_run",
                    "command": args.action,
                    "test_id": args.test_id,
                    "items": len(test["items"]),
                    "replaces_exam_id": test.get("replaces_exam_id"),
                }
            )
        )
        return
    if os.getenv("SOPLAT_PROD_WRITE") != "1":
        raise ValueError("SOPLAT_PROD_WRITE=1 required")
    if args.action == "publish" and os.getenv("SOPLAT_PROD_EXPOSE") != "1":
        raise ValueError("SOPLAT_PROD_EXPOSE=1 required")
    keys = {}
    if args.action != "rollback":
        require_review(suite, args.spec_path.parent / "review.json")
        keys = store_inline_assets(test, namespace="dp-2027")
    from scripts.repair_dp_historical_metadata import protected
    engine = connect()
    with Session(engine) as db:
        event = db.get(Event, 58)
        if not event or event.slug != "dynamic-planet-b-2027" or event.division != "B":
            raise ValueError("Wrong event")
        protected_ids = [test["replaces_exam_id"]] if test.get("replaces_exam_id") else []
        before = {eid: protected(db, eid) for eid in protected_ids}
        existing = loader.find_existing(db, event, test["test_id"])
        if args.action == "rollback":
            result = rollback_one(db, event, test)
            db.add(
                AuditLog(
                    actor_user_id=None,
                    action="dp_coach_exam_rollback",
                    entity_type="exam",
                    entity_id=test["test_id"],
                    details=result,
                )
            )
        else:
            if any(
                e.blueprint["generated_original"]["spec_sha256"] != loader.spec_sha256(test)
                for e in existing
            ):
                raise ValueError("Refuse to replace different source")
            result = loader.load_test(
                db, event, test, {**suite["meta"], "asset_storage_keys": keys}
            )
            eid = result.get("exam_id") or result["exam_ids"][0]
            exam = db.get(Exam, eid)
            rows = list(db.scalars(select(ExamItem).where(ExamItem.exam_id == eid)))
            if (
                len(rows) != len(test["items"])
                or sum(r.snapshot["answer_spec"]["points"] for r in rows)
                != test["profile"]["total_points"]
            ):
                raise ValueError("Snapshot mismatch")
            if not all(
                r.snapshot["answer_spec"] and r.snapshot.get("presentation", {}).get("section")
                for r in rows
            ):
                raise ValueError("Missing key/topic delivery")
            if args.action == "publish":
                activate_one(db, exam, test)
                db.add(
                    AuditLog(
                        actor_user_id=None,
                        action="dp_coach_exam_published",
                        entity_type="exam",
                        entity_id=str(eid),
                        details={
                            "test_id": test["test_id"],
                            "source_sha256": loader.spec_sha256(test),
                            "human_sme_approved": False,
                            "verified_private_figures": len(keys),
                            "prior_exam_id": test.get("replaces_exam_id"),
                        },
                    )
                )
            result.update(exam_id=eid, published=exam.published, stored_figures_checked=len(keys))
            if args.action == "publish":
                result["action"] = "published"
        db.flush()
        db.expire_all()
        assert before == {eid: protected(db, eid) for eid in protected_ids}, "Protected student work changed"
        result["protected_unchanged"] = before
        db.commit()
        print(json.dumps(result, indent=2))
    engine.dispose()


if __name__ == "__main__":
    main()
