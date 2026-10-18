"""Audit the Dynamic Planet 2027 (Earth's Fresh Waters) course against the official scope.

Reads `data/courses/dynamic-planet-b-2027.topics.json` (one row per sub-item of the 2027
Division B event section) and reports, per required topic, over the CURRENT version of every
lesson on the event:

  * which lessons teach it (>= 2 of the topic's terms in the lesson text; 1 for a 1-2 term topic)
  * whether any of those lessons is GROUNDED for it: a block that names a topic term AND cites a
    source passage (`passage_ids`) -- and, separately, an approved claim (`claim_ids`)
  * which terms appear nowhere in any lesson (the keyword audit)
  * how many passages of the event's sources contain the topic's terms (is the corpus the limit?)

This script is READ-ONLY. Point it at any database with DATABASE_URL; against Postgres it opens
a READ ONLY transaction. It never approves, publishes or edits anything.

    DATABASE_URL=... PYTHONPATH=. python -m scripts.audit_fw_course
    PYTHONPATH=. python -m scripts.audit_fw_course --lessons fw        # only the new fw-* set
    PYTHONPATH=. python -m scripts.audit_fw_course --lessons legacy    # only the pre-existing set
    PYTHONPATH=. python -m scripts.audit_fw_course --json out.json
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from sqlalchemy import select

from app.core.database import SessionLocal, engine
from app.models.entities import (
    Concept, Event, EventSourceMap, Lesson, LessonVersion, ScientificClaim, Source, SourcePassage,
)

TOPICS_PATH = Path(__file__).resolve().parent.parent / "data" / "courses" / "manifests" / "dynamic-planet-b-2027.topics.json"
EVENT_SLUG = "dynamic-planet-b-2027"
NEW_PREFIX = "fw-"

_DASHES = str.maketrans({"–": "-", "—": "-", "‑": "-", "−": "-",
                         "’": "'", "‘": "'", "“": '"', "”": '"'})


def fold(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").translate(_DASHES).lower())


def has_term(term: str, text: str) -> bool:
    """Whole-word-start match, so 'dune' finds 'dunes' but 'arid' does not find 'semiarid'."""
    return re.search(r"(?<![a-z0-9])" + re.escape(fold(term)), text) is not None


def load_topics() -> list[dict]:
    return json.loads(TOPICS_PATH.read_text())["topics"]


def block_text(block: dict) -> str:
    """Every string the student reads in a block (not ids, keys or metadata)."""
    parts: list[str] = []
    skip = {"type", "id", "passage_ids", "claim_ids", "correct_index", "answer_index",
            "misconception_by_choice", "cognitive_level", "generated_by", "images", "figure_ids"}

    def walk(node):
        if isinstance(node, str):
            parts.append(node)
        elif isinstance(node, dict):
            for key, value in node.items():
                if key not in skip:
                    walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(block)
    # images carry the alt text and caption, which a student also reads
    for image in block.get("images") or []:
        for key in ("alt", "label", "note"):
            if isinstance(image.get(key), str):
                parts.append(image[key])
    return fold(" ".join(parts))


def needed_hits(topic: dict) -> int:
    return 1 if len(topic["terms"]) <= 2 else 2


def audit(db, which: str = "all") -> dict:
    event = db.scalar(select(Event).where(Event.slug == EVENT_SLUG))
    if event is None:
        raise SystemExit(f"no event {EVENT_SLUG}")
    topics = load_topics()
    lessons = db.scalars(select(Lesson).where(Lesson.event_id == event.id)
                         .order_by(Lesson.sequence, Lesson.id)).all()
    if which == "fw":
        lessons = [l for l in lessons if l.slug.startswith(NEW_PREFIX)]
    elif which == "legacy":
        lessons = [l for l in lessons if not l.slug.startswith(NEW_PREFIX)]

    approved_claims = {c for (c,) in db.execute(
        select(ScientificClaim.id).join(Concept, Concept.id == ScientificClaim.concept_id)
        .where(Concept.event_id == event.id, ScientificClaim.approved.is_(True)))}

    lesson_rows = []
    for lesson in lessons:
        version = db.scalar(select(LessonVersion).where(
            LessonVersion.lesson_id == lesson.id, LessonVersion.version == lesson.current_version))
        blocks = list(version.content or []) if version else []
        lesson_rows.append({
            "slug": lesson.slug, "status": lesson.status, "disposition": lesson.disposition,
            "blocks": blocks,
            "texts": [(b, block_text(b)) for b in blocks],
            "full": " ".join(block_text(b) for b in blocks),
        })

    source_ids = db.scalars(select(EventSourceMap.source_id).where(
        EventSourceMap.event_id == event.id)).all()
    local_ids = {s.id for s in db.scalars(select(Source).where(Source.id.in_(source_ids)))
                 if (s.url or "").startswith(("local://", "rules://"))}
    passage_text = [fold(f"{p.heading} {p.text}") for p in db.scalars(
        select(SourcePassage).where(SourcePassage.source_id.in_(
            [i for i in source_ids if i not in local_ids])))]

    rows = []
    for topic in topics:
        terms = [fold(t) for t in topic["terms"]]
        need = needed_hits(topic)
        taught, grounded, claimed = [], [], []
        present: set[str] = set()
        for lesson in lesson_rows:
            hits = [t for t in terms if has_term(t, lesson["full"])]
            present.update(hits)
            if len(hits) >= need:
                taught.append(lesson["slug"])
                for block, text in lesson["texts"]:
                    if any(has_term(t, text) for t in terms) and block.get("passage_ids"):
                        grounded.append(lesson["slug"])
                        break
                for block, text in lesson["texts"]:
                    if any(has_term(t, text) for t in terms) and any(
                            c in approved_claims for c in (block.get("claim_ids") or [])):
                        claimed.append(lesson["slug"])
                        break
        support = sum(1 for p in passage_text if any(has_term(t, p) for t in terms))
        rows.append({
            "id": topic["id"], "scope": topic["scope"], "group": topic["group"],
            "title": topic["title"],
            "lessons_teaching": taught, "lessons_grounded": sorted(set(grounded)),
            "lessons_with_approved_claim": sorted(set(claimed)),
            "terms_total": len(terms), "terms_present": len(present),
            "terms_missing": [t for t in topic["terms"] if fold(t) not in present],
            "source_passages_with_terms": support,
        })
    summary = {
        "event": event.slug, "season_status": event.season_status, "lessons_audited": len(lesson_rows),
        "lesson_status": {s: sum(1 for l in lesson_rows if l["status"] == s)
                          for s in sorted({l["status"] for l in lesson_rows})},
        "topics": len(rows),
        "topics_taught": sum(1 for r in rows if r["lessons_teaching"]),
        "topics_zero_grounded_lessons": [r["id"] for r in rows if not r["lessons_grounded"]],
        "topics_zero_lessons": [r["id"] for r in rows if not r["lessons_teaching"]],
        "topics_no_approved_claim": [r["id"] for r in rows if not r["lessons_with_approved_claim"]],
        "terms_total": sum(r["terms_total"] for r in rows),
        "terms_present": sum(r["terms_present"] for r in rows),
        "approved_claims_in_event": len(approved_claims),
    }
    return {"summary": summary, "topics": rows}


def print_table(report: dict) -> None:
    s = report["summary"]
    print(f"event {s['event']} season_status={s['season_status']} lessons={s['lessons_audited']} {s['lesson_status']}")
    print(f"topics taught {s['topics_taught']}/{s['topics']}; terms present {s['terms_present']}/{s['terms_total']}; "
          f"approved claims in event {s['approved_claims_in_event']}")
    print(f"{'id':3} {'scope':7} {'teach':>5} {'ground':>6} {'aprClm':>6} {'terms':>7} {'srcPass':>7}  title / missing terms")
    for r in report["topics"]:
        miss = ", ".join(r["terms_missing"])
        print(f"{r['id']:3} {r['scope']:7} {len(r['lessons_teaching']):5} {len(r['lessons_grounded']):6} "
              f"{len(r['lessons_with_approved_claim']):6} {r['terms_present']:3}/{r['terms_total']:<3} "
              f"{r['source_passages_with_terms']:7}  {r['title'][:46]}" + (f"  [missing: {miss}]" if miss else ""))
    print("zero-lesson topics:", s["topics_zero_lessons"])
    print("zero-grounded topics:", s["topics_zero_grounded_lessons"])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lessons", choices=["all", "fw", "legacy"], default="all")
    ap.add_argument("--json")
    args = ap.parse_args()
    with SessionLocal() as db:
        if engine.dialect.name == "postgresql":
            db.connection().exec_driver_sql("SET TRANSACTION READ ONLY")
        report = audit(db, args.lessons)
        db.rollback()
    print_table(report)
    if args.json:
        Path(args.json).write_text(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
