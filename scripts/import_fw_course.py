"""Load the fw-* Earth's Fresh Waters course bundle into a database. Dry-run by default.

    # local development database (sqlite) -- nothing here needs a flag beyond --apply
    DATABASE_URL=sqlite:///./science_olympiad.db PYTHONPATH=. python -m scripts.import_fw_course
    DATABASE_URL=sqlite:///./science_olympiad.db PYTHONPATH=. python -m scripts.import_fw_course --apply

    # PRODUCTION (Cloud SQL proxy on :5434; build DATABASE_URL in-process from Secret Manager,
    # never print it). The dry-run opens a READ ONLY transaction and writes nothing.
    DATABASE_URL=<prod, from the environment> PYTHONPATH=. python -m scripts.import_fw_course --target prod
    SOPLAT_PROD_WRITE=1 DATABASE_URL=<prod> PYTHONPATH=. python -m scripts.import_fw_course --target prod --apply

What `--apply` writes, all inside ONE transaction that rolls back on any problem:
  * sources the bundle cites but the database lacks (Source + SourceSnapshot with the exact
    snapshot text + EventSourceMap + deterministic passages), so passage hashes match everywhere
  * unapproved ScientificClaim rows for claims the lessons cite and the database lacks.
    NOTHING is approved here, and no existing claim's `approved` flag is touched
  * missing concepts, units and skills, appended after the existing ones. Existing units,
    skills, lessons and the course row are NEVER modified
  * the 35 fw-* lessons as `status='draft'`, `disposition='pending_disposition'`: WITHHELD from
    students. No ReviewDecision rows are written. An existing fw-* lesson gets a new version only
    when its content changed; it is never published by this script
  * one AuditLog row

Exposure is a separate, explicit act (the lesson disposition policy, see CLAUDE.md memory):
    ... --target prod --apply --grant-practice   # unreviewed_practice pinned to the current version
Run it only on the owner's go-ahead: it makes lessons readable (labelled AI-generated). Lessons
that fail the gates (an unresolved checkpoint rejection, an ungradeable checkpoint) are skipped.
Rollback of either step:
    ... --target prod --apply --withdraw         # status=draft, disposition=withdrawn, nothing deleted

Every figure a lesson shows must be tracked and committed in git, because production serves
figures only after a deploy; an untracked figure refuses the whole import.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

from sqlalchemy import func, select

ROOT = Path(__file__).resolve().parent.parent
BUNDLE = ROOT / "data" / "courses" / "dynamic-planet-b-2027-fw.bundle.json"
SOURCES = ROOT / "data" / "courses" / "dynamic-planet-b-2027-fw.sources.json.gz"
LESSON_SEQUENCE_BASE = 1000


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip().lower()


def claim_key(url: str, excerpt: str) -> str:
    return f"{url}|{hashlib.sha1(excerpt.encode()).hexdigest()}"


def tracked_and_clean(path: Path) -> bool:
    rel = str(path.relative_to(ROOT))
    tracked = subprocess.run(["git", "ls-files", "--error-unmatch", rel], cwd=ROOT,
                             capture_output=True).returncode == 0
    if not tracked:
        return False
    dirty = subprocess.run(["git", "status", "--porcelain", "--", rel], cwd=ROOT,
                           capture_output=True, text=True).stdout.strip()
    return not dirty


def check_figures(bundle: dict) -> list[str]:
    bad = []
    for lesson in bundle["lessons"]:
        for block in lesson["blocks"]:
            for image in block.get("images") or []:
                url = image["url"]
                path = ROOT / "app" / url.lstrip("/")
                if not path.exists():
                    bad.append(f"{lesson['slug']}: figure file missing {url}")
                elif not tracked_and_clean(path):
                    bad.append(f"{lesson['slug']}: figure not tracked+committed in git {url}")
    return bad


def run(args) -> int:
    from app.core.database import SessionLocal, engine
    from app.models.entities import (
        AuditLog, Concept, Course, CourseUnit, Event, EventSourceMap, Lesson, LessonSkill,
        LessonVersion, ScientificClaim, Skill, Source, SourcePassage, SourceSnapshot,
    )
    from app.services import lesson_blocks
    from app.services.source_passages import ensure_source_passages, extract_passage_payloads, _hash

    dialect = engine.dialect.name
    prod = args.target == "prod"
    if prod and dialect == "sqlite":
        print("refusing: --target prod needs a Postgres DATABASE_URL in the environment", file=sys.stderr)
        return 2
    if not prod and dialect != "sqlite":
        print("refusing: --target local writes only to a sqlite database", file=sys.stderr)
        return 2
    if args.apply and prod and os.environ.get("SOPLAT_PROD_WRITE") != "1":
        print("refusing: --apply on prod needs SOPLAT_PROD_WRITE=1 in the environment", file=sys.stderr)
        return 2
    if (args.grant_practice or args.withdraw) and not args.apply:
        print("note: --grant-practice / --withdraw are previewed only without --apply")

    bundle = json.loads(BUNDLE.read_text())
    sources_payload = json.loads(gzip.decompress(SOURCES.read_bytes()).decode())
    only = {s.strip() for s in args.only.split(",") if s.strip()}
    lessons_in = [l for l in bundle["lessons"] if not only or l["slug"] in only]
    stats: Counter = Counter()
    problems: list[str] = []
    notes: list[str] = []

    with SessionLocal() as db:
        if prod and not args.apply:
            db.connection().exec_driver_sql("SET TRANSACTION READ ONLY")
        apply = args.apply
        event = db.scalar(select(Event).where(Event.slug == bundle["event_slug"],
                                              Event.season == bundle["season"]))
        if event is None:
            print(f"refusing: no event {bundle['event_slug']} season {bundle['season']}", file=sys.stderr)
            return 2
        course = db.scalar(select(Course).where(Course.event_id == event.id))
        if course is None:
            print("refusing: the event has no course row; scaffold it first", file=sys.stderr)
            return 2
        notes.append(f"event id {event.id} season_status={event.season_status} course status={course.status}")

        # ------------------------------------------------------------------ withdraw / grant
        if args.withdraw or args.grant_practice:
            rows = db.scalars(select(Lesson).where(Lesson.event_id == event.id, Lesson.slug.like("fw-%"))).all()
            for lesson in rows:
                if only and lesson.slug not in only:
                    continue
                version = db.scalar(select(LessonVersion).where(
                    LessonVersion.lesson_id == lesson.id, LessonVersion.version == lesson.current_version))
                if args.withdraw:
                    stats["withdrawn"] += 1
                    if apply:
                        lesson.status = "draft"
                        lesson.disposition = "withdrawn"
                    continue
                content = list(version.content or [])
                failed_gate = [b.get("id") for b in content if b.get("type") == "checkpoint"
                               and (b.get("gate") or {}).get("unanimous") is not True]
                if lesson_blocks.ungradeable_checkpoints(content) or failed_gate:
                    stats["grant_skipped_gate"] += 1
                    notes.append(f"not granting {lesson.slug}: ungradeable or ungated checkpoints {failed_gate[:3]}")
                    continue
                stats["granted_unreviewed_practice"] += 1
                if apply:
                    lesson.status = "published"
                    lesson.disposition = "unreviewed_practice"
                    lesson.disposition_version = lesson.current_version
            if apply:
                db.add(AuditLog(actor_user_id=None, action="fw_course.withdraw" if args.withdraw else "fw_course.grant_practice",
                                entity_type="event", entity_id=str(event.id), details=dict(stats)))
                db.commit()
            print(("APPLIED " if apply else "DRY-RUN ") + json.dumps(dict(stats)))
            for n in notes:
                print("  note:", n)
            return 0

        # ------------------------------------------------------------------ figures
        if args.skip_figure_check and prod:
            print("refusing: --skip-figure-check is for the local target only", file=sys.stderr)
            return 2
        bad_figs = [] if args.skip_figure_check else check_figures(bundle)
        if bad_figs:
            problems.extend(bad_figs[:20])
            stats["figure_problems"] = len(bad_figs)

        # ------------------------------------------------------------------ sources + passages
        passage_id_by_key: dict[str, int] = {}
        expected_hashes: dict[str, set[str]] = {}      # url -> hashes a not-yet-created source WILL have
        source_by_url: dict[str, Source] = {}
        needed_urls = sorted({bundle["passages"][k]["url"] for l in lessons_in for k in
                              (l["citation_refs"] + [r for b in l["blocks"] for r in b.get("passage_refs", [])])
                              if k in bundle["passages"]} |
                             {bundle["claims"][k]["url"] for l in lessons_in for k in l["claim_refs"]
                              if k in bundle["claims"]})
        for url in needed_urls:
            payload = sources_payload.get(url)
            src = db.scalar(select(Source).where(Source.url == url))
            if src is None:
                if payload is None or not payload["text"]:
                    problems.append(f"source {url} is neither in the database nor in the bundle")
                    continue
                stats["sources_to_create"] += 1
                if apply:
                    src = Source(url=url, title=payload["title"], publisher=payload["publisher"] or "",
                                 rights_status=payload["rights_status"], license_name=payload["license_name"] or "",
                                 approved=True, content_hash=payload["content_hash"], extracted_text=payload["text"])
                    db.add(src)
                    db.flush()
                else:
                    snap = SourceSnapshot(source_id=0, final_url=payload["final_url"],
                                          content_hash=payload["content_hash"], extracted_text=payload["text"],
                                          metadata_json={})
                    expected_hashes[url] = {_hash(p["text"]) for p in extract_passage_payloads(snap)}
            if src is not None:
                source_by_url[url] = src
                has_map = db.scalar(select(EventSourceMap.id).where(
                    EventSourceMap.event_id == event.id, EventSourceMap.source_id == src.id))
                if not has_map:
                    stats["event_source_maps_to_create"] += 1
                    if apply:
                        db.add(EventSourceMap(
                            event_id=event.id, source_id=src.id, purpose="fact_grounding", source_tier=0,
                            required=False, required_artifact_types=["parsed_text"],
                            source_universe_version="hydrology", reviewed=True,
                            notes="open hydrology reference registered by import_fw_course"))
                snaps = db.scalars(select(SourceSnapshot).where(SourceSnapshot.source_id == src.id)
                                   .order_by(SourceSnapshot.id.desc())).all()
                payload = sources_payload.get(url)
                snap = snaps[0] if snaps else None
                have_bundle_snapshot = any(sn.content_hash == (payload or {}).get("content_hash") for sn in snaps)
                if payload and payload["text"] and not have_bundle_snapshot:
                    # The database holds no snapshot with the bundle's exact text (none at all, or an
                    # older/newer fetch of the same page). Add the bundle's as a NEW snapshot so every
                    # cited passage resolves by hash; existing snapshots and passages are untouched.
                    stats["snapshots_to_create" if snap is None else "snapshots_added_for_drift"] += 1
                    if snap is not None:
                        notes.append(f"{url}: database snapshot differs from the bundle; adding the bundle's as a new snapshot")
                    if apply:
                        snap = SourceSnapshot(source_id=src.id, final_url=payload["final_url"],
                                              content_hash=payload["content_hash"], content_type="text/html",
                                              byte_count=len(payload["text"]), extracted_text=payload["text"],
                                              metadata_json={}, change_kind="new" if snap is None else "updated",
                                              previous_snapshot_id=snap.id if snap is not None else None)
                        db.add(snap)
                        db.flush()
                    else:
                        fake = SourceSnapshot(source_id=0, final_url=payload["final_url"],
                                              content_hash=payload["content_hash"],
                                              extracted_text=payload["text"], metadata_json={})
                        expected_hashes[url] = {_hash(p["text"]) for p in extract_passage_payloads(fake)}
                if snap is not None and apply:
                    for sn in db.scalars(select(SourceSnapshot).where(SourceSnapshot.source_id == src.id)):
                        before = db.scalar(select(func.count()).select_from(SourcePassage).where(
                            SourcePassage.source_snapshot_id == sn.id)) or 0
                        if not before and (sn.extracted_text or "").strip():
                            ensure_source_passages(db, sn, commit=False)
                            stats["snapshots_passages_extracted"] += 1
        if apply:
            db.flush()
        by_source_hash: dict[tuple[int, str], int] = {}
        passages_by_source: dict[int, list] = {}
        for url, src in source_by_url.items():
            rows = db.scalars(select(SourcePassage).where(SourcePassage.source_id == src.id)).all()
            passages_by_source[src.id] = rows
            for p in rows:
                by_source_hash[(src.id, p.content_hash)] = p.id

        def resolve_passage(key: str) -> int | None:
            ref = bundle["passages"].get(key)
            if ref is None:
                return None
            if key in passage_id_by_key:
                return passage_id_by_key[key]
            src = source_by_url.get(ref["url"])
            if src is not None:
                pid = by_source_hash.get((src.id, ref["hash"]))
                if pid is not None:
                    passage_id_by_key[key] = pid
                    return pid
            if ref["hash"] in expected_hashes.get(ref["url"], set()):
                passage_id_by_key[key] = -1          # dry-run: exists once the snapshot is written
                return -1
            if src is not None:
                # last resort (no bundle snapshot could be added): the passage carrying the same words
                quote = norm(ref["quote"])[:100]
                for p in passages_by_source.get(src.id, []):
                    if quote and quote in norm(p.text):
                        stats["passages_resolved_by_quote"] += 1
                        passage_id_by_key[key] = p.id
                        return p.id
            return None

        # ------------------------------------------------------------------ claims
        claim_id_by_key: dict[str, int] = {}
        concept_cache: dict[str, Concept] = {}

        def concept_for(lesson_in: dict):
            name = lesson_in["concept"]["name"]
            if name in concept_cache:
                return concept_cache[name]
            c = db.scalar(select(Concept).where(Concept.event_id == event.id, Concept.name == name))
            if c is None:
                stats["concepts_to_create"] += 1
                if apply:
                    c = Concept(event_id=event.id, name=name, description=lesson_in["concept"]["description"],
                                prerequisites=[])
                    db.add(c)
                    db.flush()
            concept_cache[name] = c
            return c

        def resolve_claim(key: str, lesson_in: dict) -> int | None:
            if key in claim_id_by_key:
                return claim_id_by_key[key]
            ref = bundle["claims"].get(key)
            if ref is None:
                return None
            src = source_by_url.get(ref["url"])
            existing = None
            if src is not None:
                existing = db.scalar(select(ScientificClaim).where(
                    ScientificClaim.source_id == src.id, ScientificClaim.evidence_excerpt == ref["excerpt"]))
            if existing is not None:
                claim_id_by_key[key] = existing.id
                return existing.id
            stats["claims_to_create_unapproved"] += 1
            if not apply:
                claim_id_by_key[key] = -1
                return -1
            snap = db.scalar(select(SourceSnapshot).where(SourceSnapshot.source_id == src.id)
                             .order_by(SourceSnapshot.id.desc()))
            concept = concept_for(lesson_in)
            claim = ScientificClaim(source_id=src.id, source_snapshot_id=snap.id if snap else None,
                                    concept_id=concept.id if concept else None,
                                    claim_text=ref["claim_text"][:500], evidence_excerpt=ref["excerpt"],
                                    locator=ref["locator"], confidence=0.8, approved=False)
            db.add(claim)
            db.flush()
            claim_id_by_key[key] = claim.id
            return claim.id

        # ------------------------------------------------------------------ units, skills, lessons
        max_unit_seq = db.scalar(select(func.max(CourseUnit.sequence)).where(CourseUnit.course_id == course.id)) or 0
        unit_rows: dict[str, CourseUnit | None] = {}
        for index, u in enumerate(bundle["units"], start=1):
            unit = db.scalar(select(CourseUnit).where(CourseUnit.course_id == course.id, CourseUnit.slug == u["slug"]))
            if unit is None:
                stats["units_to_create"] += 1
                if apply:
                    unit = CourseUnit(course_id=course.id, slug=u["slug"], title=u["title"], summary=u["summary"],
                                      sequence=max_unit_seq + 10 * index, status="review_required",
                                      objectives=u["objectives"], prerequisites=[])
                    db.add(unit)
                    db.flush()
            unit_rows[u["slug"]] = unit

        for lesson_in in lessons_in:
            concept = concept_for(lesson_in)
            blocks = []
            for block in lesson_in["blocks"]:
                b = dict(block)
                if "passage_refs" in b:
                    ids = []
                    for key in b.pop("passage_refs"):
                        pid = resolve_passage(key)
                        if pid is None:
                            problems.append(f"{lesson_in['slug']}: unresolved passage {key[:90]}")
                        else:
                            ids.append(pid)
                    b["passage_ids"] = ids
                if "claim_refs" in b:
                    b["claim_ids"] = [i for i in (resolve_claim(k, lesson_in) for k in b.pop("claim_refs"))
                                      if i is not None]
                blocks.append(b)
            citations = []
            for key in lesson_in["citation_refs"]:
                pid = resolve_passage(key)
                ref = bundle["passages"].get(key)
                if pid is None or ref is None:
                    problems.append(f"{lesson_in['slug']}: unresolved citation {key[:90]}")
                    continue
                src = source_by_url.get(ref["url"])
                payload = sources_payload.get(ref["url"], {})
                citations.append({"source_id": src.id if src else None, "source_passage_id": pid,
                                  "locator": ref["locator"], "title": (src.title if src else payload.get("title", "")),
                                  "publisher": (src.publisher if src else payload.get("publisher", "")),
                                  "url": ref["url"]})
            claim_ids = sorted({i for i in (resolve_claim(k, lesson_in) for k in lesson_in["claim_refs"])
                                if i is not None and i > 0})
            lesson = db.scalar(select(Lesson).where(Lesson.event_id == event.id, Lesson.slug == lesson_in["slug"]))
            canonical = json.dumps(blocks, sort_keys=True, ensure_ascii=False)
            if lesson is None:
                stats["lessons_to_create"] += 1
                if not apply:
                    continue
                unit = unit_rows[lesson_in["unit_slug"]]
                skill = db.scalar(select(Skill).where(Skill.course_id == course.id, Skill.slug == lesson_in["skill"]["slug"]))
                if skill is None:
                    skill = Skill(course_id=course.id, unit_id=unit.id, concept_id=concept.id,
                                  slug=lesson_in["skill"]["slug"], name=lesson_in["skill"]["name"],
                                  description=lesson_in["skill"]["description"],
                                  sequence=lesson_in["skill"]["sequence"], weight=lesson_in["skill"]["weight"],
                                  status="review_required", prerequisites=[])
                    db.add(skill)
                    db.flush()
                    stats["skills_created"] += 1
                lesson = Lesson(event_id=event.id, concept_id=concept.id, slug=lesson_in["slug"],
                                title=lesson_in["title"], summary=lesson_in["summary"], status="draft",
                                current_version=1, sequence=LESSON_SEQUENCE_BASE + lesson_in["sequence"],
                                estimated_minutes=lesson_in["estimated_minutes"],
                                disposition="pending_disposition")
                db.add(lesson)
                db.flush()
                db.add(LessonVersion(lesson_id=lesson.id, version=1, content=blocks, claim_ids=claim_ids,
                                     citations=citations, review_status="ai_draft"))
                db.add(LessonSkill(lesson_id=lesson.id, skill_id=skill.id, is_primary=True, weight=1.0))
                continue
            current = db.scalar(select(LessonVersion).where(
                LessonVersion.lesson_id == lesson.id, LessonVersion.version == lesson.current_version))
            same = current is not None and json.dumps(list(current.content or []), sort_keys=True,
                                                      ensure_ascii=False) == canonical
            if same:
                stats["lessons_unchanged"] += 1
                continue
            stats["lessons_to_revise"] += 1
            if apply:
                latest = db.scalar(select(func.max(LessonVersion.version)).where(LessonVersion.lesson_id == lesson.id))
                db.add(LessonVersion(lesson_id=lesson.id, version=latest + 1, content=blocks, claim_ids=claim_ids,
                                     citations=citations, review_status="ai_draft"))
                if lesson.status == "published":
                    notes.append(f"{lesson.slug} is published: new version staged, current_version NOT bumped")
                else:
                    lesson.current_version = latest + 1

        stats["problems"] = len(problems)
        if problems:
            db.rollback()
            print(("APPLY REFUSED " if apply else "DRY-RUN ") + json.dumps(dict(stats)))
            for p in problems[:40]:
                print("  PROBLEM:", p)
            return 1
        if apply:
            db.add(AuditLog(actor_user_id=None, action="fw_course.import", entity_type="event",
                            entity_id=str(event.id), details=dict(stats)))
            db.commit()
        else:
            db.rollback()
    print(("APPLIED " if args.apply else "DRY-RUN ") + json.dumps(dict(stats)))
    for n in notes[:30]:
        print("  note:", n)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--target", choices=["local", "prod"], default="local")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--grant-practice", action="store_true",
                    help="after import: make fw-* lessons readable as unreviewed_practice (owner go-ahead)")
    ap.add_argument("--withdraw", action="store_true", help="rollback: status=draft, disposition=withdrawn")
    ap.add_argument("--skip-figure-check", action="store_true",
                    help="local target only: skip the 'figure is tracked and committed in git' check")
    return run(ap.parse_args())


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    raise SystemExit(main())
