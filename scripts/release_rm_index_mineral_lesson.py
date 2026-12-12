"""Revise the Rocks & Minerals index-mineral lesson without losing saved student work.

Default is a read-only plan. Production write requires --apply, SOPLAT_PROD_WRITE=1,
and SOPLAT_PROD_EXPOSE=1. --rollback restores the prior version pointer and disposition
from the audit record; the new immutable lesson version is retained.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import subprocess
from pathlib import Path

from sqlalchemy import create_engine, func, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parent.parent
SPEC_PATH = ROOT / "data/review/rm-course-2027/index-minerals-revision.json"
EVENT_SLUG = "rocks-and-minerals-b-2027"
ACTION = "rm_index_mineral_lesson_revision"


def connect():
    raw = subprocess.check_output([
        "gcloud", "secrets", "versions", "access", "latest",
        "--secret=soplat-database-url", "--project=video-agent-493605"
    ], text=True).strip()
    url = make_url(raw).set(drivername="postgresql+psycopg2", host="127.0.0.1", port=5434).difference_update_query(["host", "port"])
    return create_engine(url, pool_pre_ping=True)


def update_content(content: list[dict], spec: dict) -> list[dict]:
    out = copy.deepcopy(content)
    by_heading = {b.get("heading"): b for b in out}
    opening = by_heading.get("Read grade and metamorphic setting")
    if not opening:
        raise ValueError("expected lesson opening not found")
    opening.update(spec["opening"])

    cards = by_heading.get("The seven index minerals in rules order")
    if not cards:
        raise ValueError("expected index-mineral cards not found")
    cards.update(spec["index_cards"])

    first = by_heading.get("Put the minerals in order")
    if not first:
        raise ValueError("expected first index-mineral checkpoint not found")
    first.update(spec["checkpoint_list"])
    first["misconception_by_choice"] = {
        "0": "The rules list the minerals but do not claim every rock contains all seven or follows one universal reaction sequence.",
        "2": "A single index mineral does not determine one exact pressure and temperature independent of composition.",
        "3": "An index mineral indicates degree; metamorphic setting requires other evidence."
    }

    steps = by_heading.get("What an index mineral tells you")
    if not steps:
        raise ValueError("expected index-mineral steps not found")
    steps.update(spec["grade_steps"])

    second = by_heading.get("Interpret an index mineral")
    if not second:
        raise ValueError("expected second index-mineral checkpoint not found")
    second.update(spec["checkpoint_sillimanite"])
    second["misconception_by_choice"] = {
        "1": "Sillimanite alone does not distinguish contact from regional metamorphism.",
        "2": "The exact pressure-temperature conditions depend on composition and the P-T path.",
        "3": "A metamorphic rock need not contain every mineral in the official list."
    }

    summary = by_heading.get("Remember the sequence and the setting")
    if not summary:
        raise ValueError("expected lesson summary not found")
    summary.update(spec["summary"])
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--rollback", action="store_true")
    ap.add_argument("--event-slug", default=EVENT_SLUG)
    args = ap.parse_args(argv)
    if args.apply and os.environ.get("SOPLAT_PROD_WRITE") != "1":
        raise SystemExit("refusing: --apply requires SOPLAT_PROD_WRITE=1")
    if args.apply and os.environ.get("SOPLAT_PROD_EXPOSE") != "1":
        raise SystemExit("refusing: --apply requires SOPLAT_PROD_EXPOSE=1 for the explicitly requested student release")
    spec = json.loads(SPEC_PATH.read_text())
    from app.models.entities import AuditLog, Event, Lesson, LessonVersion

    engine = connect()
    try:
        with Session(engine) as db:
            if not args.apply:
                db.execute(text("SET TRANSACTION READ ONLY"))
            event = db.scalar(select(Event).where(Event.slug == args.event_slug, Event.season == 2027))
            if not event or event.division != "B":
                raise SystemExit("refusing: target is not the 2027 Division B Rocks & Minerals event")
            lesson = db.scalar(select(Lesson).where(Lesson.event_id == event.id,
                                                     Lesson.slug == spec["lesson_slug"]))
            if lesson is None:
                raise SystemExit("refusing: index-mineral lesson was not found")

            if args.rollback:
                audit = db.scalar(select(AuditLog).where(AuditLog.action == ACTION,
                                                        AuditLog.entity_id == str(lesson.id))
                                  .order_by(AuditLog.id.desc()))
                if not audit:
                    raise SystemExit("refusing: no revision audit record is available to roll back")
                details = audit.details or {}
                if lesson.current_version != details.get("new_version"):
                    raise SystemExit("refusing: the lesson has changed since this revision")
                if not args.apply:
                    print(json.dumps({"action": "rollback_dry_run", "lesson": lesson.slug,
                                      "current_version": lesson.current_version,
                                      "restore_version": details["old_version"]}, indent=2))
                else:
                    lesson.current_version = details["old_version"]
                    lesson.summary = details["old_summary"]
                    if lesson.disposition == "unreviewed_practice":
                        lesson.disposition_version = details["old_version"]
                    db.add(AuditLog(actor_user_id=None, action=ACTION + "_rollback", entity_type="lesson",
                                    entity_id=str(lesson.id), details={"restored_version": details["old_version"],
                                                                       "retained_version": details["new_version"]}))
                    db.commit()
                    print(json.dumps({"action": "rolled_back", "lesson": lesson.slug,
                                      "current_version": lesson.current_version}, indent=2))
                return 0

            if lesson.current_version != spec["expected_version"]:
                raise SystemExit(f"refusing: expected current version {spec['expected_version']}, found {lesson.current_version}")
            current = db.scalar(select(LessonVersion).where(LessonVersion.lesson_id == lesson.id,
                                                            LessonVersion.version == lesson.current_version))
            if current is None:
                raise SystemExit("refusing: current lesson version is missing")
            content = update_content(current.content, spec)
            citations = list(current.citations or [])
            for citation in spec["citations"]:
                if not any(c.get("url") == citation["url"] for c in citations if isinstance(c, dict)):
                    citations.append(citation)
            new_version = (db.scalar(select(func.max(LessonVersion.version)).where(
                LessonVersion.lesson_id == lesson.id)) or 0) + 1
            report = {"lesson": lesson.slug, "old_version": lesson.current_version,
                      "new_version": new_version, "blocks": len(content), "disposition": lesson.disposition,
                      "student_work_preserved": True, "published": lesson.status == "published"}
            if args.apply:
                db.add(LessonVersion(lesson_id=lesson.id, version=new_version, content=content,
                                     claim_ids=list(current.claim_ids or []), citations=citations,
                                     review_status="ai_draft"))
                old_summary = lesson.summary
                lesson.current_version = new_version
                lesson.summary = spec["new_summary"]
                if lesson.status == "published" and lesson.disposition == "unreviewed_practice":
                    lesson.disposition_version = new_version
                db.flush()
                db.add(AuditLog(actor_user_id=None, action=ACTION, entity_type="lesson",
                                entity_id=str(lesson.id), details={"old_version": report["old_version"],
                                                                   "new_version": new_version,
                                                                   "old_summary": old_summary,
                                                                   "new_summary": spec["new_summary"],
                                                                   "student_work_preserved": True,
                                                                   "source": str(SPEC_PATH.relative_to(ROOT))}))
                db.commit()
                report["action"] = "released_as_labelled_practice"
                report["disposition"] = lesson.disposition
            else:
                db.rollback()
                report["action"] = "dry_run_no_write"
            print(json.dumps(report, indent=2))
    finally:
        engine.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
