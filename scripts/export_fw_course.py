"""Export the local fw-* course as a portable bundle that `import_fw_course.py` can load anywhere.

Local database ids (passage, claim, concept, skill, unit) mean nothing in another database. The
bundle therefore refers to evidence by NATURAL KEY:

  passage  -> "<source url>|<passage content_hash>"        (hash = hash of the passage text)
  claim    -> "<source url>|<sha1 of evidence excerpt>"

and carries, once, what a reader needs to resolve each key: the source URL/title/rights, the
verbatim snapshot text of every source a lesson cites (so a database that never held that page
can be given exactly the same passages), and each claim's excerpt.

Outputs (both tracked in git, both deterministic):
  data/courses/dynamic-planet-b-2027-fw.bundle.json      lessons, units, skills, concepts, refs
  data/courses/dynamic-planet-b-2027-fw.sources.json.gz  snapshot text of the cited sources

    DATABASE_URL=sqlite:///./science_olympiad.db PYTHONPATH=. python -m scripts.export_fw_course
"""
from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path

from sqlalchemy import select

from app.core.database import SessionLocal, engine
from app.models.entities import (
    Concept, CourseUnit, Course, Event, Lesson, LessonSkill, LessonVersion, ScientificClaim, Skill,
    Source, SourcePassage, SourceSnapshot,
)

ROOT = Path(__file__).resolve().parent.parent
BUNDLE = ROOT / "data" / "courses" / "dynamic-planet-b-2027-fw.bundle.json"
SOURCES = ROOT / "data" / "courses" / "dynamic-planet-b-2027-fw.sources.json.gz"
EVENT_SLUG = "dynamic-planet-b-2027"
FORMAT = "fw-course-bundle/1"

# fields that exist only for authoring/review and must not travel as student content
INTERNAL_BLOCK_KEYS = ("cite_terms",)


def claim_key(url: str, excerpt: str) -> str:
    return f"{url}|{hashlib.sha1(excerpt.encode()).hexdigest()}"


def passage_key(url: str, content_hash: str) -> str:
    return f"{url}|{content_hash}"


def export() -> dict:
    if engine.dialect.name != "sqlite":
        raise SystemExit("refusing: export reads the local SQLite development database")
    from app.services.fw_course.registry import write_figure_manifest
    write_figure_manifest()
    with SessionLocal() as db:
        event = db.scalar(select(Event).where(Event.slug == EVENT_SLUG))
        course = db.scalar(select(Course).where(Course.event_id == event.id))
        lessons = db.scalars(select(Lesson).where(Lesson.event_id == event.id, Lesson.slug.like("fw-%"))
                             .order_by(Lesson.sequence)).all()
        passages: dict[str, dict] = {}
        claims: dict[str, dict] = {}
        used_sources: dict[int, Source] = {}
        units: dict[str, dict] = {}
        out_lessons = []

        def ref_passage(pid: int) -> str | None:
            p = db.get(SourcePassage, pid)
            if p is None:
                return None
            src = used_sources.get(p.source_id) or db.get(Source, p.source_id)
            used_sources[src.id] = src
            key = passage_key(src.url, p.content_hash)
            passages.setdefault(key, {"url": src.url, "hash": p.content_hash, "locator": p.locator,
                                      "heading": p.heading, "sequence": p.sequence,
                                      "quote": " ".join(p.text.split())[:160]})
            return key

        def ref_claim(cid: int) -> str | None:
            c = db.get(ScientificClaim, cid)
            if c is None:
                return None
            src = used_sources.get(c.source_id) or db.get(Source, c.source_id)
            used_sources[src.id] = src
            key = claim_key(src.url, c.evidence_excerpt)
            claims.setdefault(key, {"url": src.url, "excerpt": c.evidence_excerpt,
                                    "claim_text": c.claim_text, "locator": c.locator,
                                    "approved_locally": bool(c.approved)})
            return key

        for lesson in lessons:
            version = db.scalar(select(LessonVersion).where(
                LessonVersion.lesson_id == lesson.id, LessonVersion.version == lesson.current_version))
            link = db.scalar(select(LessonSkill).where(LessonSkill.lesson_id == lesson.id,
                                                       LessonSkill.is_primary.is_(True)))
            skill = db.get(Skill, link.skill_id)
            unit = db.get(CourseUnit, skill.unit_id)
            concept = db.get(Concept, lesson.concept_id)
            units.setdefault(unit.slug, {"slug": unit.slug, "title": unit.title, "summary": unit.summary,
                                         "objectives": unit.objectives, "sequence": unit.sequence})
            blocks = []
            for block in version.content:
                b = {k: v for k, v in block.items() if k not in INTERNAL_BLOCK_KEYS}
                if "passage_ids" in b:
                    b["passage_refs"] = [k for k in (ref_passage(i) for i in b.pop("passage_ids")) if k]
                if "claim_ids" in b:
                    b["claim_refs"] = [k for k in (ref_claim(i) for i in b.pop("claim_ids")) if k]
                blocks.append(b)
            cites = []
            for c in version.citations or []:
                key = ref_passage(c["source_passage_id"]) if c.get("source_passage_id") else None
                if key:
                    cites.append(key)
            out_lessons.append({
                "slug": lesson.slug, "title": lesson.title, "summary": lesson.summary,
                "sequence": lesson.sequence, "estimated_minutes": lesson.estimated_minutes,
                "unit_slug": unit.slug,
                "concept": {"name": concept.name, "description": concept.description},
                "skill": {"slug": skill.slug, "name": skill.name, "description": skill.description,
                          "sequence": skill.sequence, "weight": skill.weight},
                "blocks": blocks, "citation_refs": sorted(set(cites)),
                "claim_refs": sorted({k for k in (ref_claim(i) for i in (version.claim_ids or [])) if k}),
            })

        sources_payload = {}
        for src in sorted(used_sources.values(), key=lambda s: s.url):
            snap = db.scalar(select(SourceSnapshot).where(SourceSnapshot.source_id == src.id)
                             .order_by(SourceSnapshot.id.desc()))
            sources_payload[src.url] = {
                "title": src.title, "publisher": src.publisher, "rights_status": src.rights_status,
                "license_name": src.license_name, "content_hash": snap.content_hash if snap else None,
                "final_url": snap.final_url if snap else src.url,
                "text": snap.extracted_text if snap else ""}
        bundle = {
            "format": FORMAT, "event_slug": EVENT_SLUG, "season": event.season,
            "course": {"title": course.title, "summary": course.summary},
            "units": sorted(units.values(), key=lambda u: u["sequence"]),
            "lessons": out_lessons,
            "passages": dict(sorted(passages.items())),
            "claims": dict(sorted(claims.items())),
            "source_urls": sorted(sources_payload),
        }
    BUNDLE.write_text(json.dumps(bundle, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
    with gzip.GzipFile(SOURCES, "wb", mtime=0) as fh:
        fh.write(json.dumps(sources_payload, ensure_ascii=False, sort_keys=True).encode())
    return {"lessons": len(out_lessons), "passages": len(passages), "claims": len(claims),
            "sources": len(sources_payload), "bundle_bytes": BUNDLE.stat().st_size,
            "sources_bytes": SOURCES.stat().st_size}


if __name__ == "__main__":
    print(json.dumps(export()))
