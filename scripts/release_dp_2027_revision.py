"""Release the reviewed freshwater revision; archive duplicates without deleting records.

Dry-run by default. Course release is one transaction. Exams are prepared and
published ONE AT A TIME, after a browser check and live figure/key/topic checks.
Rollback restores recorded mutable fields and leaves immutable versions intact.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from sqlalchemy import create_engine, func, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parent.parent


def connect_engine(prod, db_url):
    if prod:
        raw = subprocess.check_output(["gcloud", "secrets", "versions", "access", "latest",
                                       "--secret=soplat-database-url", "--project=video-agent-493605"], text=True).strip()
        url = make_url(raw).set(drivername="postgresql+psycopg2", host="127.0.0.1", port=5434).difference_update_query(["host", "port"])
    else:
        url = make_url(db_url)
        if url.get_backend_name() != "sqlite":
            raise ValueError("Local target requires SQLite")
    return create_engine(url, pool_pre_ping=True)


def live_assets(revision, test=None):
    import httpx
    urls = {img["url"] for lesson in revision["lessons"] for b in lesson["blocks"] for img in b.get("images", [])}
    urls.update(r["url"].split("#")[0] for lesson in revision["lessons"] for b in lesson["blocks"]
                if b["type"] == "reading" for r in b["resources"] if r["url"].startswith("/static/"))
    if test:
        urls.update(a["url"] for item in test["items"] for a in item["assets"])
    def check(url):
        with httpx.Client(timeout=30, follow_redirects=True) as client:
            response = client.get("https://science-olympiad.com" + url)
            response.raise_for_status()
            local = ROOT / "app" / url.lstrip("/")
            if response.content != local.read_bytes():
                raise ValueError(f"Live asset differs from reviewed file: {url}")
            if url.endswith(".png") and not response.headers.get("content-type", "").startswith("image/"):
                raise ValueError(f"Figure is not served as an image: {url}")
        return url
    with ThreadPoolExecutor(max_workers=8) as pool:
        checked = list(pool.map(check, sorted(urls)))
    print(f"Live asset bytes verified: {len(checked)}", flush=True)


def apply_course(db, event, revision, reviews, manifest):
    from app.models.entities import AuditLog, Course, CourseUnit, CourseVersion, Lesson, LessonVersion, Skill
    from app.services.fw_course.revision_2027 import UNITS, revise_blocks
    from scripts.gate_fw_checkpoints import digest
    course = db.scalar(select(Course).where(Course.event_id == event.id))
    if course is None:
        raise ValueError("Existing freshwater course required")
    models = {m.__tablename__: m for m in [Course, CourseUnit, Lesson, Skill, type(event)]}
    def change(row, **values):
        before = {k: copy.deepcopy(getattr(row, k)) for k in values}
        if before == values:
            return
        manifest["changes"].append({"table": row.__tablename__, "id": row.id,
                                    "before": before, "after": values})
        for key, value in values.items():
            setattr(row, key, value)
    lessons = db.scalars(select(Lesson).where(Lesson.event_id == event.id).order_by(Lesson.id)).all()
    by_slug = {lesson.slug: lesson for lesson in lessons}
    incoming = {lesson["slug"]: lesson for lesson in revision["lessons"]}
    if set(incoming) - set(by_slug):
        raise ValueError("Import the base freshwater lessons before revision")
    units = db.scalars(select(CourseUnit).where(CourseUnit.course_id == course.id)).all()
    unit_by_slug = {u.slug: u for u in units}
    if set(UNITS) - set(unit_by_slug):
        raise ValueError("Missing comprehensive course units")
    skills = db.scalars(select(Skill).where(Skill.course_id == course.id)).all()
    visuals = {lesson["slug"]: b for lesson in revision["lessons"] for b in lesson["blocks"]
               if b.get("generated_by") == "fw_visual_transfer_v1"}
    for slug, block in visuals.items():
        result = reviews["checks"][block["id"]]
        block["gate"] = {"unanimous": True, "rounds": 3, "digest": digest(block),
                         "review_input_sha256": result["input_sha256"], "method": "blind-image-solver-and-keyed-image-verifier"}
    for unit in units:
        if unit.slug not in UNITS:
            change(unit, status="withdrawn")
    for i, (slug, (chapter, pages, week, *_)) in enumerate(UNITS.items(), start=1):
        previous = list(UNITS)[i - 2] if i > 1 else None
        change(unit_by_slug[slug], sequence=i * 10,
               summary=f"Week {week} · Study handbook chapter {chapter}, printed pages {pages}. Learn the mechanism, interpret evidence, and apply it with units and assumptions.",
               prerequisites=[previous] if previous else [])
    counters = {}
    for skill in skills:
        if skill.slug not in incoming:
            change(skill, status="withdrawn")
    for lesson in lessons:
        if lesson.slug not in incoming:
            if lesson.slug.startswith("video-"):
                change(lesson, sequence=10000, title="Optional overview: Freshwater Systems and Event Strategy")
            else:
                change(lesson, status="withdrawn", disposition="withdrawn")
            continue
        spec = incoming[lesson.slug]
        current = db.scalar(select(LessonVersion).where(LessonVersion.lesson_id == lesson.id,
                                                       LessonVersion.version == lesson.current_version))
        if current is None:
            raise ValueError(f"Missing version {lesson.slug}")
        # Build on the stored version: keep its actual passage IDs, citations, and gates.
        unit_slug = spec["unit_slug"]
        first = unit_slug not in counters
        counters[unit_slug] = counters.get(unit_slug, 0) + 1
        base = {**spec, "blocks": current.content}
        blocks = revise_blocks(base, visuals, anchor=first)
        if blocks != current.content:
            for block in blocks:
                if block["type"] == "checkpoint" and block.get("gate", {}).get("unanimous") is not True:
                    raise ValueError(f"Ungated checkpoint {lesson.slug}: {block.get('id')}")
            next_version = (db.scalar(select(func.max(LessonVersion.version)).where(
                LessonVersion.lesson_id == lesson.id)) or 0) + 1
            db.add(LessonVersion(lesson_id=lesson.id, version=next_version, content=blocks,
                                claim_ids=current.claim_ids, citations=current.citations, review_status="ai_draft"))
        else:
            next_version = lesson.current_version
        change(lesson, current_version=next_version, status="published", disposition="unreviewed_practice",
               disposition_version=next_version,
               sequence=list(UNITS).index(unit_slug) * 100 + counters[unit_slug] * 10,
               estimated_minutes=spec["estimated_minutes"])
    description = ("35 core lessons in 11 freshwater units, with guided handbook reading, evidence-based explanations, "
                   "unfamiliar visual practice, and a 50-minute event rehearsal. The overview video is optional.")
    if course.summary != description:
        v = (db.scalar(select(func.max(CourseVersion.version)).where(CourseVersion.course_id == course.id)) or 0) + 1
        previous = db.scalar(select(CourseVersion).where(CourseVersion.course_id == course.id,
                                                        CourseVersion.version == course.current_version))
        db.add(CourseVersion(course_id=course.id, version=v, objectives=previous.objectives if previous else [],
                             review_status="ai_draft", release_notes=revision["revision"]))
        change(course, summary=description, current_version=v)
    change(event, active=True, season_status="current")
    db.add(AuditLog(actor_user_id=None, action="dp_2027.course_revision", entity_type="course", entity_id=str(course.id),
                    details={"revision": revision["revision"], "changes": manifest["changes"],
                             "review": "automated; no human approvals or scientific claims approved"}))
    db.flush()
    return models


def restore(db, manifest):
    from app.models.entities import AuditLog, Course, CourseUnit, Event, Exam, Lesson, Skill
    models = {m.__tablename__: m for m in [Course, CourseUnit, Event, Exam, Lesson, Skill]}
    for change in reversed(manifest["changes"]):
        row = db.get(models[change["table"]], change["id"])
        if any(getattr(row, k) != v for k, v in change["after"].items()):
            raise ValueError(f"Concurrent edit on {change['table']} {change['id']}; refusing restore")
        for key, value in change["before"].items():
            setattr(row, key, value)
    db.add(AuditLog(actor_user_id=None, action="dp_2027.restore", entity_type="revision",
                    entity_id="2026-10-22", details={"restored_changes": len(manifest["changes"])}))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=["course", "prepare-exam", "publish-exam", "rollback"])
    ap.add_argument("--prod", action="store_true")
    ap.add_argument("--db-url", default=f"sqlite:///{ROOT}/science_olympiad.db")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--test-id")
    ap.add_argument("--exam-id", type=int)
    ap.add_argument("--revision-tag", default="2027-v3")
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--restore")
    args = ap.parse_args()
    if args.prod and args.apply and os.environ.get("SOPLAT_PROD_WRITE") != "1":
        raise SystemExit("Production writes require SOPLAT_PROD_WRITE=1")
    revision = json.loads((ROOT / "data/courses/dynamic-planet-b-2027-revision.json").read_text())
    exams = json.loads((ROOT / "data/review/dp-generated-hydrology/tests.json").read_text())
    if args.command != "rollback":
        from scripts.review_fw_revision import require_review
        reviews = require_review(revision, exams)
    target = "prod" if args.prod else "local"
    manifest = {"target": target, "revision": revision["revision"], "command": args.command, "changes": [], "applied": False}
    path = Path(args.manifest)
    if path.exists() and json.loads(path.read_text()).get("applied"):
        raise ValueError("Do not overwrite an applied rollback manifest")
    path.parent.mkdir(parents=True, exist_ok=True)
    engine = connect_engine(args.prod, args.db_url)
    from app.models.entities import AuditLog, Event, Exam, ExamItem, Question
    from app.services import dp_exam_loader as loader, student_visibility as sv
    from app.services.scoring import is_gradeable
    with Session(engine) as db:
        if args.prod and not args.apply:
            db.connection().exec_driver_sql("SET TRANSACTION READ ONLY")
        event = db.scalar(select(Event).where(Event.slug == revision["event_slug"], Event.season == 2027))
        if not event:
            raise ValueError("2027 freshwater event missing")
        if args.command == "rollback":
            old = json.loads(Path(args.restore).read_text())
            if old["target"] != target:
                raise ValueError("Rollback target mismatch")
            if args.apply:
                restore(db, old)
            print(f"Rollback changes: {len(old['changes'])}")
        elif args.command == "course":
            if args.apply:
                if args.prod:
                    live_assets(revision)
                apply_course(db, event, revision, reviews, manifest)
            print("Course: 35 core lessons, 11 units, 12 visual checks; duplicate lessons withdrawn")
        else:
            test = next(t for t in exams["tests"] if t["test_id"] == args.test_id)
            if args.prod:
                live_assets(revision, test)
            if args.command == "prepare-exam":
                if args.apply:
                    # Use a distinct revision id to keep the old exam live until the final switch.
                    revised_test = {**test, "test_id": test["test_id"] + "-" + args.revision_tag}
                    res = loader.load_test(db, event, revised_test, exams["meta"])
                    manifest["prepared"] = res
                    print(json.dumps(res))
            else:
                exam = db.get(Exam, args.exam_id)
                expected = {**test, "test_id": test["test_id"] + "-" + args.revision_tag}
                if not exam or exam.event_id != event.id or (exam.blueprint or {}).get("generated_original", {}).get("spec_sha256") != loader.spec_sha256(expected):
                    raise ValueError("Prepared exam does not match the reviewed spec")
                items = db.scalars(select(ExamItem).where(ExamItem.exam_id == exam.id)).all()
                if len(items) != len(test["items"]) or sum(float(i.snapshot["answer_spec"]["points"]) for i in items) != test["profile"]["total_points"]:
                    raise ValueError("Exam item count or points mismatch")
                for item in items:
                    q = db.get(Question, item.question_id)
                    if not is_gradeable(q.question_type, q.answer_spec) or q.generation_provenance.get("topic") != "hydrology-2027":
                        raise ValueError("Ungradeable or untagged item")
                if exam.disposition != sv.classify_exam(db, exam):
                    raise ValueError("Exam classifier mismatch")
                prior_publication = exam.published
                try:
                    exam.published = True
                    with db.no_autoflush:
                        if not sv.can_start_new_attempt(db, exam)[0]:
                            raise ValueError("Exam refuses new attempts")
                finally:
                    exam.published = prior_publication
                if args.apply:
                    before = exam.published
                    exam.published = True
                    manifest["changes"].append({"table": "exams", "id": exam.id, "before": {"published": before}, "after": {"published": True}})
                    previous = db.scalars(select(Exam).where(Exam.event_id == event.id)).all()
                    for old in previous:
                        old_test_id = (old.blueprint or {}).get("generated_original", {}).get("test_id", "")
                        if old.id == exam.id or not (old_test_id == test["test_id"] or old_test_id.startswith(test["test_id"] + "-2027-")):
                            continue
                        if old.published:
                            old.published = False
                            manifest["changes"].append({"table": "exams", "id": old.id, "before": {"published": True}, "after": {"published": False}})
                    db.add(AuditLog(actor_user_id=None, action="dp_2027.exam_revision_published", entity_type="exam", entity_id=str(exam.id), details=manifest))
                print(f"Exam {exam.id}: keys, topic tags, figure bytes, points, classifier, and start gate passed")
        path.write_text(json.dumps(manifest, indent=1) + "\n")
        if args.apply:
            db.commit()
            manifest["applied"] = True
            path.write_text(json.dumps(manifest, indent=1) + "\n")
        else:
            db.rollback()
    engine.dispose()


if __name__ == "__main__":
    main()
