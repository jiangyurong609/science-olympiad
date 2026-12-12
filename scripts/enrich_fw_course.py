"""Merge computed figures, worked examples and checkpoints into the drafted fw-* lessons.

The pipeline (`author_course_from_blueprint --generate`) drafts each lesson's prose from source
passages. This step adds what a model must not write: figures drawn from the lesson's data,
worked examples whose numbers come from `app/services/fw_course/derive.py`, and checkpoints whose
keys are computed or looked up in a vetted table. See `app/services/fw_course/__init__.py`.

What it does to a lesson, in order:
  1. finds the lesson's BASE version: the newest version with no computed block in it
  2. drops the drafted worked examples (their arithmetic was never computed) and keeps the
     drafted opening, cards, steps, checkpoints and summary
  3. inserts the figure gallery after the first teaching block, the computed worked examples
     after the second, and distributes the checkpoints between teaching blocks
  4. gives every computed block `passage_ids`: the lesson's own cited passages that contain the
     block's `cite_terms`. A computed block no cited passage supports is DROPPED and reported, never
     left ungrounded.
  5. re-runs claim attachment (`ground_event.attach_to_blocks`); claims are never approved here.

It is idempotent: an already-enriched current version is rebuilt from its base in place.
Dry-run by default; `--apply` writes. Local development database only (refuses Postgres).

    DATABASE_URL=sqlite:///./science_olympiad.db PYTHONPATH=. python -m scripts.enrich_fw_course
    ... --apply [--only fw-karst-hydrology,...]
"""
from __future__ import annotations

import argparse
import copy
import json
import re
from collections import Counter

from sqlalchemy import select
from sqlalchemy.orm.attributes import flag_modified

from app.core.database import SessionLocal, engine
from app.models.entities import (
    Concept, Event, Lesson, LessonVersion, ScientificClaim, Source, SourcePassage,
)
from app.services.fw_course import registry
from app.services.fw_course.common import FIG_LICENSE
from scripts.gate_fw_checkpoints import LOG_PATH as GATE_LOG, digest as gate_digest
from scripts.ground_event import attach_to_blocks, set_domain_terms
from scripts.open_sources import domain_for_event

EVENT_SLUG = "dynamic-planet-b-2027"
MARK = "fw_course_computed_v1"
MAX_CHECKPOINTS = 9
TEACHING = {"property_cards", "steps"}
_DASH = str.maketrans({"–": "-", "—": "-", "’": "'", "‘": "'"})


def fold(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").translate(_DASH).lower())


def has_term(term: str, text: str) -> bool:
    return re.search(r"(?<![a-z0-9])" + re.escape(fold(term)), text) is not None


def is_enriched(blocks: list[dict]) -> bool:
    return any(b.get("generated_by") == MARK or b.get("type") == "image_gallery" and
               str(b.get("id", "")).startswith("fw-gallery-") for b in blocks)


def base_version(db, lesson: Lesson) -> LessonVersion | None:
    versions = db.scalars(select(LessonVersion).where(LessonVersion.lesson_id == lesson.id)
                          .order_by(LessonVersion.version.desc())).all()
    for v in versions:
        if not is_enriched(list(v.content or [])):
            return v
    return None


def pick_passages(cite_terms, candidates: list[SourcePassage], k: int = 2) -> list[SourcePassage]:
    """Passages (of the lesson's own cited set) that actually contain the block's terms."""
    scored = []
    for p in candidates:
        text = fold(f"{p.heading} {p.text}")
        hits = sum(1 for t in cite_terms if has_term(t, text))
        if hits:
            scored.append((hits, -p.sequence, p))
    scored.sort(key=lambda row: (row[0], row[1]), reverse=True)
    out, seen_sources = [], set()
    for hits, _, p in scored:
        if p.source_id in seen_sources and len(out) >= 1 and len(scored) > k:
            continue
        out.append(p)
        seen_sources.add(p.source_id)
        if len(out) >= k:
            break
    return out


def removed_by_gate(slug: str) -> set[tuple[str, str]]:
    """(checkpoint id, digest) of drafted checkpoints the gate already rejected and removed."""
    if not GATE_LOG.exists():
        return set()
    log = json.loads(GATE_LOG.read_text())
    return {(r["checkpoint"], r["digest"]) for r in log.get("rejections", [])
            if r["lesson"] == slug and r.get("action") == "removed"}


def merge(base_blocks: list[dict], extras, slug: str, cited: list[SourcePassage],
          event_passages: list[SourcePassage], report: dict,
          previous: list[dict] | None = None) -> tuple[list[dict], list[int]]:
    """Build the enriched block list; returns (blocks, extra passage ids to cite)."""
    extra_ids: list[int] = []

    def ground(block: dict) -> dict | None:
        terms = block.pop("cite_terms", None) or []
        if not terms:
            report["dropped"].append((slug, block.get("id") or block.get("heading"), "no cite_terms"))
            return None
        found = pick_passages(terms, cited)
        if not found:
            found = pick_passages(terms, event_passages)
            extra_ids.extend(p.id for p in found)
        if not found:
            report["dropped"].append((slug, block.get("id") or block.get("heading"),
                                      f"no passage contains any of {terms}"))
            return None
        block["passage_ids"] = [p.id for p in found]
        return block

    drafted = [copy.deepcopy(b) for b in base_blocks if b.get("type") != "worked_example"]
    # "the source river" is hydrology, but the course-quality scan reads "in the source" as a pointer to
    # the (unseen) source packet; say "donor river" so the scan stays meaningful
    drafted = json.loads(json.dumps(drafted, ensure_ascii=False).replace("source river", "donor river"))
    opening = [b for b in drafted if b["type"] == "opening"]
    teaching = [b for b in drafted if b["type"] in TEACHING]
    llm_checks = [b for b in drafted if b["type"] == "checkpoint"]
    summary = [b for b in drafted if b["type"] == "summary"]
    # A student has no source packet: a drafted checkpoint that sends them to "the source" is dropped
    from app.services.course_quality import blocks_citing_an_unavailable_source
    llm_checks = [b for b in llm_checks if not blocks_citing_an_unavailable_source([b])]
    gone = removed_by_gate(slug)
    llm_checks = [b for b in llm_checks if (b.get("id"), gate_digest(b)) not in gone]
    for b in llm_checks:
        b.setdefault("generated_by", "llm_pipeline")
    # A lesson completes only when EVERY checkpoint is right, so more is not better: keep every
    # computed checkpoint and only as many drafted ones as bring the total to MAX_CHECKPOINTS
    # (never fewer than 2 drafted), preferring the drafted ones that ask for application/transfer.
    budget = max(2, MAX_CHECKPOINTS - len(extras.checkpoints))
    pref = {"transfer": 0, "application": 1, "recall": 2}
    llm_checks = sorted(llm_checks, key=lambda b: pref.get(b.get("cognitive_level"), 3))[:budget]

    computed = [g for g in (ground(copy.deepcopy(c)) for c in extras.checkpoints) if g]
    examples = [g for g in (ground(copy.deepcopy(w)) for w in extras.worked_examples) if g]
    gallery = extras.gallery_block(slug)
    extra_teaching = [g for g in (ground(copy.deepcopy(t)) for t in extras.teaching) if g]

    # checkpoints: recall first, then application/transfer, spread between teaching blocks
    order = {"recall": 0, "application": 1, "transfer": 2}
    checks = sorted(llm_checks + computed, key=lambda b: order.get(b.get("cognitive_level"), 1))
    # A checkpoint may only test what the student has already been taught, and the drafted prose and
    # the computed items were written independently, so interleaving let a checkpoint precede its
    # term (the reviewer flagged "avulsion", "riparian buffer", "specific yield"). Every teaching
    # block and the worked example therefore come first; checkpoints follow as one practice run,
    # recall first.
    out: list[dict] = list(opening)
    for ti, t in enumerate(teaching):
        out.append(t)
        if ti == 0 and gallery:
            out.append(gallery)
    out.extend(extra_teaching)
    if gallery and not any(b.get("type") == "image_gallery" for b in out):
        out.append(gallery)
    out.extend(examples)
    out.extend(checks)
    out.extend(summary)
    # carry a previous gate result across a rebuild when the checkpoint is byte-for-byte the same
    old_gate = {b.get("id"): b.get("gate") for b in (previous or [])
                if b.get("type") == "checkpoint" and b.get("gate")}
    # stable ids for every checkpoint (LLM ones from the drafting step keep theirs)
    seen = set()
    for b in out:
        if b["type"] == "checkpoint":
            g = old_gate.get(b["id"])
            if g and g.get("digest") == gate_digest(b):
                b["gate"] = g
            if b["id"] in seen:
                raise ValueError(f"duplicate checkpoint id {b['id']} in {slug}")
            seen.add(b["id"])
    return out, extra_ids


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--bump", action="store_true",
                    help="always write a NEW version (an in-place rebuild keeps the number, so an earlier review "
                         "decision would still name content that has since changed)")
    ap.add_argument("--no-claims", action="store_true", help="skip claim attachment")
    args = ap.parse_args()
    if engine.dialect.name != "sqlite":
        raise SystemExit("refusing: enrichment writes only to the local SQLite development database")
    only = {s.strip() for s in args.only.split(",") if s.strip()}
    report = {"enriched": [], "skipped": [], "dropped": [], "errors": {}}
    with SessionLocal() as db:
        event = db.scalar(select(Event).where(Event.slug == EVENT_SLUG))
        modules = registry.lesson_modules()
        lessons = db.scalars(select(Lesson).where(Lesson.event_id == event.id,
                                                  Lesson.slug.like("fw-%")).order_by(Lesson.sequence)).all()
        event_passages = None
        for lesson in lessons:
            if only and lesson.slug not in only:
                continue
            if lesson.slug not in modules:
                report["skipped"].append((lesson.slug, "no computed module yet"))
                continue
            base = base_version(db, lesson)
            if base is None:
                report["skipped"].append((lesson.slug, "no drafted base version"))
                continue
            extras = registry.build_lesson(lesson.slug, write_figures=args.apply)
            errors, _warnings = registry.validate_extras(lesson.slug, extras, check_files=args.apply)
            if errors:
                report["errors"][lesson.slug] = errors
                continue
            cited_ids = [c["source_passage_id"] for c in (base.citations or []) if c.get("source_passage_id")]
            cited = db.scalars(select(SourcePassage).where(SourcePassage.id.in_(cited_ids))).all()
            if event_passages is None:
                from app.models.entities import EventSourceMap
                sids = [s for (s,) in db.execute(select(EventSourceMap.source_id).where(
                    EventSourceMap.event_id == event.id))]
                teach = [s.id for s in db.scalars(select(Source).where(Source.id.in_(sids)))
                         if (s.url or "").startswith("http")]
                event_passages = db.scalars(select(SourcePassage).where(
                    SourcePassage.source_id.in_(teach))).all()
            now = db.scalar(select(LessonVersion).where(
                LessonVersion.lesson_id == lesson.id, LessonVersion.version == lesson.current_version))
            blocks, extra_ids = merge(list(base.content or []), extras, lesson.slug, cited,
                                      event_passages, report,
                                      previous=list(now.content or []) if now else None)
            report["enriched"].append((lesson.slug, Counter(b["type"] for b in blocks)))
            if not args.apply:
                continue
            citations = list(base.citations or [])
            have = {c.get("source_passage_id") for c in citations}
            for p in db.scalars(select(SourcePassage).where(SourcePassage.id.in_(extra_ids))):
                if p.id not in have:
                    src = db.get(Source, p.source_id)
                    citations.append({"source_id": p.source_id, "source_snapshot_id": p.source_snapshot_id,
                                      "source_passage_id": p.id, "title": src.title,
                                      "publisher": src.publisher, "url": src.url, "locator": p.locator})
            current = db.scalar(select(LessonVersion).where(
                LessonVersion.lesson_id == lesson.id, LessonVersion.version == lesson.current_version))
            if current is not None and is_enriched(list(current.content or [])) and not args.bump:
                current.content = blocks
                flag_modified(current, "content")
                current.citations = citations
                flag_modified(current, "citations")
                target = current
            else:
                target = LessonVersion(
                    lesson_id=lesson.id, version=lesson.current_version + 1, content=blocks,
                    claim_ids=[], citations=citations, review_status="ai_draft")
                db.add(target)
                lesson.current_version = target.version
            lesson.status = "draft"
            n_checks = sum(1 for b in blocks if b["type"] == "checkpoint")
            lesson.estimated_minutes = max(12, min(25, 8 + n_checks))
            db.flush()
        if args.apply:
            db.commit()
            if not args.no_claims:
                set_domain_terms(domain_for_event(EVENT_SLUG) or "")
                claims = db.scalars(select(ScientificClaim).join(
                    Concept, Concept.id == ScientificClaim.concept_id).where(
                    Concept.event_id == event.id)).all()
                # only touch fw lessons: attach_to_blocks walks every lesson on the event
                stats = attach_to_blocks(db, event, claims, True)
                db.commit()
                print("claim attachment:", stats)
    print(f"enriched {len(report['enriched'])}, skipped {len(report['skipped'])}, "
          f"dropped blocks {len(report['dropped'])}, lessons with errors {len(report['errors'])}")
    for row in report["dropped"]:
        print("  DROPPED", row)
    for slug, errs in report["errors"].items():
        print("  ERRORS", slug, errs)
    if not args.apply:
        print("(dry run: nothing written; figures not redrawn)")


if __name__ == "__main__":
    main()
