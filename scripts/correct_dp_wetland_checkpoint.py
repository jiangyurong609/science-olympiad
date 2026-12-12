"""Version one wetland checkpoint correction; retain progress and reversible version pointers."""

import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
from sqlalchemy import select, func, text
from sqlalchemy.orm import Session
from app.models.entities import Lesson, LessonVersion, AuditLog
from scripts.release_rm_station_exam import connect
from scripts.gate_fw_checkpoints import digest
from app.services.fw_course.wetland_checkpoint import corrected
from scripts.review_fw_revision import review_visual
from app.services.model_provider import OpenAICompatibleProvider

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / "data/review/dp-coach-2027"
SLUG = "fw-wetlands-types-hydrology"
BLOCK = SLUG + "-visual-transfer"


def payload_hash(block):
    image_hashes = [
        hashlib.sha256((ROOT / "app" / i["url"].lstrip("/")).read_bytes()).hexdigest()
        for i in block.get("images", [])
    ]
    return hashlib.sha256(json.dumps([block, image_hashes], sort_keys=True).encode()).hexdigest()


def apply_one(db, lesson, block, review):
    if (
        review.get("input_sha256") != payload_hash(block)
        or not review["result"].get("passed")
        or len(review["result"].get("rounds", [])) != 3
        or not all(r["passed"] for r in review["result"]["rounds"])
    ):
        raise ValueError("Three exact unanimous visual rounds required")
    old = db.scalar(
        select(LessonVersion).where(
            LessonVersion.lesson_id == lesson.id, LessonVersion.version == lesson.current_version
        )
    )
    blocks = copy.deepcopy(old.content)
    positions = [n for n, b in enumerate(blocks) if b.get("id") == BLOCK]
    if len(positions) != 1:
        raise ValueError("Expected exactly one checkpoint")
    newblock = copy.deepcopy(block)
    newblock["gate"] = {
        "unanimous": True,
        "rounds": 3,
        "digest": digest(block),
        "review_input_sha256": payload_hash(block),
        "method": "blind-image-solver-and-keyed-image-verifier",
    }
    blocks[positions[0]] = newblock
    before = {
        "current_version": lesson.current_version,
        "disposition_version": lesson.disposition_version,
    }
    number = (
        db.scalar(
            select(func.max(LessonVersion.version)).where(LessonVersion.lesson_id == lesson.id)
        )
        or 0
    ) + 1
    db.add(
        LessonVersion(
            lesson_id=lesson.id,
            version=number,
            content=blocks,
            claim_ids=old.claim_ids,
            citations=old.citations,
            review_status="ai_draft",
        )
    )
    lesson.current_version = number
    lesson.disposition_version = number
    manifest = {
        "lesson_id": lesson.id,
        "before": before,
        "after_version": number,
        "block_id": BLOCK,
        "human_sme_approved": False,
    }
    db.add(
        AuditLog(
            actor_user_id=None,
            action="dp_wetland_checkpoint_corrected",
            entity_type="lesson",
            entity_id=str(lesson.id),
            details=manifest,
        )
    )
    db.flush()
    return manifest


def rollback_one(db, manifest):
    lesson = db.get(Lesson, manifest["lesson_id"])
    if lesson.current_version != manifest["after_version"]:
        raise ValueError("Concurrent lesson revision; refuse rollback")
    lesson.current_version = manifest["before"]["current_version"]
    lesson.disposition_version = manifest["before"]["disposition_version"]
    db.add(
        AuditLog(
            actor_user_id=None,
            action="dp_wetland_checkpoint_rollback",
            entity_type="lesson",
            entity_id=str(lesson.id),
            details=manifest,
        )
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action", choices=["prepare", "review", "apply", "rollback"])
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    source = DIRECTORY / "course-checkpoint-source.json"
    review_file = DIRECTORY / "course-checkpoint-review.json"
    manifest_file = DIRECTORY / "course-checkpoint-release.json"
    if a.action == "prepare":
        engine = connect()
        with Session(engine) as db:
            db.execute(text("SET TRANSACTION READ ONLY"))
            lesson = db.scalar(select(Lesson).where(Lesson.event_id == 58, Lesson.slug == SLUG))
            v = db.scalar(
                select(LessonVersion).where(
                    LessonVersion.lesson_id == lesson.id,
                    LessonVersion.version == lesson.current_version,
                )
            )
            block = next(b for b in v.content if b.get("id") == BLOCK)
            record = {
                "lesson_id": lesson.id,
                "version": lesson.current_version,
                "original_block": block,
                "corrected_block": corrected(block),
            }
        engine.dispose()
        source.write_text(json.dumps(record, indent=1) + "\n")
        print("Prepared one checkpoint correction from live content")
        return
    record = json.loads(source.read_text())
    block = record["corrected_block"]
    if a.action == "review":
        result = review_visual(OpenAICompatibleProvider(), block)
        review_file.write_text(
            json.dumps(
                {
                    "input_sha256": payload_hash(block),
                    "result": result,
                    "human_sme_approved": False,
                },
                indent=1,
            )
            + "\n"
        )
        print("Three-round visual result:", result["passed"])
        return
    if not a.apply:
        print(
            json.dumps({"action": "dry_run", "command": a.action, "lesson_id": record["lesson_id"]})
        )
        return
    if os.environ.get("SOPLAT_PROD_WRITE") != "1":
        raise ValueError("Production opt-in required")
    if a.action == "apply":
        import httpx

        for image in block.get("images", []):
            response = httpx.get("https://science-olympiad.com" + image["url"], timeout=30)
            response.raise_for_status()
            if response.content != (ROOT / "app" / image["url"].lstrip("/")).read_bytes():
                raise ValueError("Live checkpoint figure differs from reviewed bytes")
    engine = connect()
    with Session(engine) as db:
        lesson = db.get(Lesson, record["lesson_id"])
        if a.action == "apply":
            if lesson.current_version != record["version"]:
                raise ValueError("Concurrent version change")
            manifest = apply_one(db, lesson, block, json.loads(review_file.read_text()))
            db.commit()
            manifest_file.write_text(json.dumps(manifest, indent=1) + "\n")
            print(json.dumps(manifest))
        else:
            rollback_one(db, json.loads(manifest_file.read_text()))
            db.commit()
            print("Restored prior version pointer; retained all version and progress records")
    engine.dispose()


if __name__ == "__main__":
    main()
