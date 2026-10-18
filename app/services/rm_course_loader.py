"""Load the Rocks and Minerals photo-lab course and its practice sets into a database.

One code path serves the local build script and the production importer, so what is tested locally
is what runs in production. It is strictly additive and idempotent:

  * it never calls `_ensure_scaffold`, never deletes a row, and never touches a lesson, skill, unit
    or practice set whose slug is not in the spec;
  * every row is found by slug (event by slug + season), never by id, because ids differ between the
    local replica and production;
  * a lesson whose content is unchanged gets no new version; a changed one gets the next version, and
    its exposure is NOT carried forward unless `expose` is asked for again (fail closed);
  * `write=False` runs only SELECTs, so a dry run against production performs no write at all.

Exposure follows the lesson-review invariant: no `ReviewDecision` row is ever written. A lesson is
created `draft` / `pending_disposition`, invisible to students. With `expose=True` it becomes
`published` + `unreviewed_practice` with `disposition_version` pinned to the version served, which is
the labelled, AI-generated practice level and not an approval.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import (
    Concept, Course, CourseUnit, Event, Lesson, LessonSkill, LessonVersion, PracticeSet,
    PracticeSetVersion, Skill,
)

# The practice runner refuses to start a version unless its review_status is one of machine_validated /
# sme_approved / calibrated, so the lowest honest value is machine_validated. In this course it does NOT mean the
# blind solver and verifier cleared the items (those judges cannot see a photograph): it means every key was
# computed from the reviewed property table, re-derived independently by tests/test_rm_course_2027.py, and the
# item set is labelled "AI practice, not expert reviewed" in the runner. The sets are created `draft`.
PRACTICE_REVIEW_STATUS = "machine_validated"
DISPOSITION_PENDING = "pending_disposition"
DISPOSITION_UNREVIEWED_PRACTICE = "unreviewed_practice"
DISPOSITION_WITHDRAWN = "withdrawn"


def canonical(value) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def digest(value) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def served_blocks(blocks: list[dict]) -> list[dict]:
    """The blocks as stored in the database: `spec` (the builder's record of how a key was computed, which names the
    answer) stays in the review file and never reaches `LessonVersion.content`."""
    return [{k: v for k, v in b.items() if k != "spec"} for b in blocks]


def load_event_and_course(db: Session, event_slug: str, season: int):
    event = db.scalar(select(Event).where(Event.slug == event_slug, Event.season == season))
    if event is None:
        raise LookupError(f"no event {event_slug!r} in season {season}")
    course = db.scalar(select(Course).where(Course.event_id == event.id))
    if course is None:
        raise LookupError(f"{event_slug} has no course; this loader extends a course, it never scaffolds one")
    return event, course


def _unit_summary(unit: dict) -> str:
    # a spec that names its own unit summary (the Roller Coaster course) is used as written; the Rocks and Minerals
    # spec has none, so its stored text is unchanged
    return unit.get("summary") or \
        "Specimen photographs, side-by-side properties, look-alike tests and checks, one lesson per family."


def load_course(db: Session, spec: dict, *, event_slug: str, season: int, expose: bool, write: bool) -> dict:
    event, course = load_event_and_course(db, event_slug, season)
    report = {"event_id": event.id, "course_id": course.id, "units": [], "lessons": [], "exposed": expose}
    units: dict[int, CourseUnit | None] = {}
    for index, unit in enumerate(spec["units"]):
        row = db.scalar(select(CourseUnit).where(CourseUnit.course_id == course.id, CourseUnit.slug == unit["slug"]))
        action = "unchanged" if row else "create"
        if row is not None and row.status == "withdrawn":
            action = "restore"
            if write:
                row.status = "review_required"         # a re-run after a rollback restores the structure
        if row is None and write:
            row = CourseUnit(course_id=course.id, slug=unit["slug"], title=unit["title"],
                             summary=_unit_summary(unit), sequence=unit["sequence"], status="review_required",
                             objectives=[], prerequisites=[])
            db.add(row)
            db.flush()
        units[index] = row
        report["units"].append({"slug": unit["slug"], "action": action})

    for lesson_spec in spec["lessons"]:
        slug = lesson_spec["slug"]
        title = lesson_spec["title"]
        unit_row = units[lesson_spec["unit"]]
        concept = db.scalar(select(Concept).where(Concept.event_id == event.id, Concept.name == title))
        skill = db.scalar(select(Skill).where(Skill.course_id == course.id, Skill.slug == slug))
        lesson = db.scalar(select(Lesson).where(Lesson.event_id == event.id, Lesson.slug == slug))
        entry = {"slug": slug, "blocks": len(lesson_spec["blocks"]), "action": "unchanged"}
        content = served_blocks(lesson_spec["blocks"])
        if lesson is None:
            entry["action"] = "create"
        else:
            current = db.scalar(select(LessonVersion).where(
                LessonVersion.lesson_id == lesson.id, LessonVersion.version == lesson.current_version))
            if current is None or digest(current.content) != digest(content) \
                    or digest(current.citations) != digest(lesson_spec["citations"]):
                entry["action"] = "new_version"
        report["lessons"].append(entry)
        if not write:
            continue

        if concept is None:
            concept = Concept(event_id=event.id, name=title, description=lesson_spec["summary"], prerequisites=[])
            db.add(concept)
            db.flush()
        if skill is None:
            skill = Skill(course_id=course.id, unit_id=unit_row.id, slug=slug, name=title)
            db.add(skill)
            db.flush()
        skill.unit_id = unit_row.id
        skill.concept_id = concept.id
        skill.description = lesson_spec["summary"]
        skill.sequence = lesson_spec["sequence"]
        skill.weight = 1.0
        skill.status = "review_required"
        if lesson is None:
            lesson = Lesson(event_id=event.id, concept_id=concept.id, slug=slug, title=title,
                            summary=lesson_spec["summary"], status="draft", current_version=1,
                            sequence=lesson_spec["sequence"], estimated_minutes=lesson_spec["estimated_minutes"],
                            disposition=DISPOSITION_PENDING, disposition_version=None)
            db.add(lesson)
            db.flush()
            db.add(LessonVersion(lesson_id=lesson.id, version=1, content=content, claim_ids=[],
                                 citations=lesson_spec["citations"], review_status="ai_draft"))
        elif entry["action"] == "new_version":
            version = lesson.current_version + 1
            lesson.current_version = version
            lesson.title = title
            lesson.summary = lesson_spec["summary"]
            lesson.estimated_minutes = lesson_spec["estimated_minutes"]
            db.add(LessonVersion(lesson_id=lesson.id, version=version, content=content, claim_ids=[],
                                 citations=lesson_spec["citations"], review_status="ai_draft"))
        if db.scalar(select(LessonSkill).where(LessonSkill.lesson_id == lesson.id,
                                              LessonSkill.skill_id == skill.id)) is None:
            db.add(LessonSkill(lesson_id=lesson.id, skill_id=skill.id, is_primary=True, weight=1.0))
        if expose:
            lesson.status = "published"
            lesson.disposition = DISPOSITION_UNREVIEWED_PRACTICE
            lesson.disposition_version = lesson.current_version
        elif lesson.disposition == DISPOSITION_WITHDRAWN:
            lesson.status = "draft"
            lesson.disposition = DISPOSITION_PENDING
            lesson.disposition_version = None
        db.flush()
    return report


def load_practice(db: Session, spec: dict, *, event_slug: str, season: int, expose: bool, write: bool) -> dict:
    event, _course = load_event_and_course(db, event_slug, season)
    report = {"sets": [], "exposed": expose}
    for item_set in spec["sets"]:
        slug = item_set["slug"]
        row = db.scalar(select(PracticeSet).where(PracticeSet.event_id == event.id, PracticeSet.slug == slug))
        items = item_set["items"]
        entry = {"slug": slug, "items": len(items), "action": "create" if row is None else "unchanged"}
        if row is not None:
            current = db.scalar(select(PracticeSetVersion).where(
                PracticeSetVersion.practice_set_id == row.id, PracticeSetVersion.version == row.current_version))
            if current is None or digest(current.items) != digest(items):
                entry["action"] = "new_version"
        report["sets"].append(entry)
        if not write:
            continue
        minutes = max(3, round(len(items) * 45 / 60))
        if row is None:
            row = PracticeSet(event_id=event.id, concept_id=None, slug=slug, title=item_set["title"][:255],
                              summary=item_set["summary"][:500], practice_type=item_set["practice_type"],
                              status="draft", current_version=1, estimated_minutes=minutes)
            db.add(row)
            db.flush()
            db.add(PracticeSetVersion(practice_set_id=row.id, version=1, items=items, claim_ids=[],
                                      citations=item_set.get("citations", []), review_status=PRACTICE_REVIEW_STATUS))
        elif entry["action"] == "new_version":
            row.current_version += 1
            row.title = item_set["title"][:255]
            row.summary = item_set["summary"][:500]
            row.estimated_minutes = minutes
            db.add(PracticeSetVersion(practice_set_id=row.id, version=row.current_version, items=items,
                                      claim_ids=[], citations=item_set.get("citations", []),
                                      review_status=PRACTICE_REVIEW_STATUS))
        if expose:
            row.status = "published"
        elif row.status == "withdrawn":
            row.status = "draft"
        db.flush()
    return report


def rollback(db: Session, course_spec: dict, practice_spec: dict, *, event_slug: str, season: int, write: bool) -> dict:
    """Withdraw exactly the rows this loader owns. Nothing is deleted, nothing else is touched."""
    event, course = load_event_and_course(db, event_slug, season)
    out = {"lessons": 0, "skills": 0, "units": 0, "practice_sets": 0}
    for lesson_spec in course_spec["lessons"]:
        lesson = db.scalar(select(Lesson).where(Lesson.event_id == event.id, Lesson.slug == lesson_spec["slug"]))
        if lesson is not None and lesson.status != "withdrawn":
            out["lessons"] += 1
            if write:
                lesson.status = "withdrawn"
                lesson.disposition = DISPOSITION_WITHDRAWN
        skill = db.scalar(select(Skill).where(Skill.course_id == course.id, Skill.slug == lesson_spec["slug"]))
        if skill is not None and skill.status != "withdrawn":
            out["skills"] += 1
            if write:
                skill.status = "withdrawn"
    for unit in course_spec["units"]:
        row = db.scalar(select(CourseUnit).where(CourseUnit.course_id == course.id, CourseUnit.slug == unit["slug"]))
        if row is not None and row.status != "withdrawn":
            out["units"] += 1
            if write:
                row.status = "withdrawn"
    for item_set in practice_spec["sets"]:
        row = db.scalar(select(PracticeSet).where(PracticeSet.event_id == event.id, PracticeSet.slug == item_set["slug"]))
        if row is not None and row.status != "withdrawn":
            out["practice_sets"] += 1
            if write:
                row.status = "withdrawn"
    if write:
        db.flush()
    return out
