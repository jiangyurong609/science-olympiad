"""Release one revised Rocks & Minerals original station paper, or roll it back.

Dry-run is read-only. Publish exactly one `--test-id` at a time. A release replaces the
previous paper with a retained, reversible revision; no exam, question, attempt or answer is deleted.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import subprocess
from pathlib import Path

import httpx
from sqlalchemy import create_engine, func, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parent.parent
SPEC_PATH = ROOT / "data/review/rm-generated-stations/tests.json"
EVENT_ID = 61
ACTION = "rm_original_station_exam_release"


def connect():
    raw = subprocess.check_output([
        "gcloud", "secrets", "versions", "access", "latest",
        "--secret=soplat-database-url", "--project=video-agent-493605"
    ], text=True).strip()
    url = make_url(raw).set(drivername="postgresql+psycopg2", host="127.0.0.1", port=5434).difference_update_query(["host", "port"])
    return create_engine(url, pool_pre_ping=True)


def check_spec(test: dict) -> dict:
    from app.services.exam_profile import check_profile, summarize
    summary = summarize(test["items"])
    violations = check_profile(summary)
    if violations:
        raise ValueError("exam profile failed: " + "; ".join(violations))
    if not 0.30 <= summary["identification_point_share"] <= 0.50:
        raise ValueError("identification point share is outside the official 30–50% range")
    if abs(summary["total_points"] - float(test["profile"]["total_points"])) > 0.001:
        raise ValueError("spec total does not match its item points")
    for item in test["items"]:
        if item["question_type"] == "single_choice":
            if not isinstance(item.get("correct_index"), int) or not 0 <= item["correct_index"] < len(item["choices"]):
                raise ValueError(f"item {item['position']} has no valid keyed choice")
        elif not item.get("reference_answer") or not item.get("accepted") or not item.get("rubric"):
            raise ValueError(f"item {item['position']} is missing a key or rubric")
    return summary


def check_live_figures(test: dict) -> int:
    urls = sorted({a["url"] for item in test["items"] for a in item.get("assets", [])})
    with httpx.Client(follow_redirects=True, timeout=20) as client:
        for url in urls:
            response = client.get("https://science-olympiad.com" + url)
            response.raise_for_status()
            local = ROOT / "app" / url.lstrip("/")
            if not local.is_file() or response.content != local.read_bytes():
                raise ValueError(f"live image differs from reviewed local asset: {url}")
            if not response.headers.get("content-type", "").startswith("image/"):
                raise ValueError(f"figure URL is not served as an image: {url}")
    return len(urls)


def publish_one(db: Session, event, test: dict, meta: dict, figure_count: int) -> dict:
    from app.models.entities import AuditLog, Attempt, Exam, ExamItem, Question
    from app.services import rm_exam_loader as loader
    from app.services.student_visibility import can_start_new_attempt

    matches = [x for x in loader.find_existing(db, event, test["test_id"])
               if x.published and not (x.blueprint or {}).get("retired")]
    if len(matches) != 1:
        raise ValueError(f"expected exactly one active published paper for {test['test_id']}, found {len(matches)}")
    old = matches[0]
    old_blueprint_before = copy.deepcopy(old.blueprint)
    attempts = db.scalar(select(func.count(Attempt.id)).where(Attempt.exam_id == old.id)) or 0
    if attempts:
        raise ValueError(f"refusing to replace exam {old.id}: it already has {attempts} student attempt(s)")

    loaded = loader.load_test(db, event, test, meta, replace=True)
    new = db.get(Exam, loaded.get("exam_id"))
    if new is None or new.published:
        raise ValueError("loader did not create a separate unpublished replacement")
    new.blueprint = {**(new.blueprint or {}), "quality_release": {
        "replaced_exam_id": old.id, "old_blueprint": old_blueprint_before,
        "old_published": True, "figure_count": figure_count,
    }}
    item_points = 0.0
    for snap in db.scalars(select(ExamItem).where(ExamItem.exam_id == new.id).order_by(ExamItem.position)).all():
        q = db.get(Question, snap.question_id)
        tags = ((q.generation_provenance or {}).get("topic_tags") if q else None)
        if not tags:
            raise ValueError(f"exam item at position {snap.position} has no topic tag")
        answer = (snap.snapshot or {}).get("answer_spec") or {}
        if not answer.get("points"):
            raise ValueError(f"exam item at position {snap.position} has no point value")
        item_points += float(answer["points"])
    if abs(item_points - float(test["profile"]["total_points"])) > 0.001:
        raise ValueError(f"loaded points {item_points} do not match the committed spec")
    new.published = True
    allowed, reason = can_start_new_attempt(db, new)
    if not allowed:
        raise ValueError(f"student start gate rejected replacement: {reason}")
    db.add(AuditLog(actor_user_id=None, action=ACTION, entity_type="exam", entity_id=str(new.id),
                    details={"test_id": test["test_id"], "old_exam_id": old.id, "new_exam_id": new.id,
                             "identification_point_share": test["profile"]["identification_point_share"],
                             "figure_count": figure_count, "points": item_points,
                             "rollback": f"python -m scripts.release_rm_station_exam --rollback-exam-id {new.id} --apply"}))
    return {"test_id": test["test_id"], "old_exam_id": old.id, "new_exam_id": new.id,
            "items": len(test["items"]), "points": item_points, "identification_point_share": test["profile"]["identification_point_share"],
            "figures_checked": figure_count, "can_start": [allowed, reason], "published": True}


def rollback_one(db: Session, new_exam_id: int) -> dict:
    from app.models.entities import AuditLog, Exam
    new = db.get(Exam, new_exam_id)
    if new is None:
        raise ValueError(f"replacement exam {new_exam_id} not found")
    release = (new.blueprint or {}).get("quality_release")
    if not release or not release.get("replaced_exam_id"):
        raise ValueError("exam has no reversible quality-release manifest")
    old = db.get(Exam, release["replaced_exam_id"])
    if old is None:
        raise ValueError("replaced exam row is missing")
    new.published = False
    new.blueprint = {**(new.blueprint or {}), "retired": True,
                     "retired_reason": "quality release rolled back; retained for existing work"}
    old.published = bool(release["old_published"])
    old.blueprint = release["old_blueprint"]
    db.add(AuditLog(actor_user_id=None, action=ACTION + "_rollback", entity_type="exam", entity_id=str(new.id),
                    details={"restored_exam_id": old.id, "retained_unpublished_exam_id": new.id}))
    return {"action": "rolled_back", "restored_exam_id": old.id, "retained_unpublished_exam_id": new.id}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--test-id", help="one original station test ID (required to publish; no bulk releases)")
    ap.add_argument("--rollback-exam-id", type=int)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args(argv)
    if bool(args.test_id) == bool(args.rollback_exam_id):
        raise SystemExit("provide exactly one of --test-id or --rollback-exam-id")
    if args.apply and os.environ.get("SOPLAT_PROD_WRITE") != "1":
        raise SystemExit("refusing: --apply requires SOPLAT_PROD_WRITE=1")
    if args.apply and args.test_id and os.environ.get("SOPLAT_PROD_EXPOSE") != "1":
        raise SystemExit("refusing: publishing requires SOPLAT_PROD_EXPOSE=1")

    from app.models.entities import Event
    engine = connect()
    try:
        with Session(engine) as db:
            if not args.apply:
                db.execute(text("SET TRANSACTION READ ONLY"))
            if args.rollback_exam_id:
                result = rollback_one(db, args.rollback_exam_id)
                if args.apply:
                    db.commit()
                else:
                    db.rollback()
                    result["action"] = "rollback_dry_run"
                print(json.dumps(result, indent=2))
                return 0
            spec = json.loads(SPEC_PATH.read_text())
            matches = [t for t in spec["tests"] if t["test_id"] == args.test_id]
            if len(matches) != 1:
                raise SystemExit(f"unknown test id {args.test_id!r}")
            test = matches[0]
            profile = check_spec(test)
            figure_count = check_live_figures(test)
            event = db.get(Event, EVENT_ID)
            if event is None or event.division != "B" or not event.slug.startswith("rocks-and-minerals-b"):
                raise SystemExit("refusing: production event id is not Rocks & Minerals Division B")
            meta = spec["meta"]
            if db.bind.dialect.name == "postgresql":
                db.execute(text("SET TRANSACTION READ ONLY")) if not args.apply else None
            if args.apply:
                result = publish_one(db, event, test, meta, figure_count)
                db.commit()
                result["action"] = "published_one_exam"
            else:
                from app.services import rm_exam_loader as loader
                active = [x for x in loader.find_existing(db, event, test["test_id"])
                          if x.published and not (x.blueprint or {}).get("retired")]
                result = {"action": "dry_run_no_write", "test_id": test["test_id"],
                          "currently_published": [x.id for x in active], "items": len(test["items"]),
                          "points": test["profile"]["total_points"],
                          "identification_point_share": profile["identification_point_share"],
                          "figures_checked": figure_count, "rollback_supported": True}
                db.rollback()
            print(json.dumps(result, indent=2))
    finally:
        engine.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
