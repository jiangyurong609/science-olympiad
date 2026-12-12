"""Vision-based past-test import: render pages, read photos + visual answer keys, serve whole.

    # dry run (default): extract, save figure crops, print the per-item table; no DB
    PYTHONPATH=. python -m scripts.vision_import_past_test --pdf T.pdf --key K.pdf \
        --event-slug rocks-and-minerals-b

    # build into a LOCAL scratch sqlite DB (never prod; non-sqlite URLs are refused)
    PYTHONPATH=. python -m scripts.vision_import_past_test ... --build

    # PRODUCTION: create the exam UNPUBLISHED in the DATABASE_URL database. Dry-run by default
    # (prints the plan, touches no database). Writing needs --apply AND SOPLAT_PROD_WRITE=1.
    PYTHONPATH=. python -m scripts.vision_import_past_test ... --target prod-unpublished \
        --tournament "Rickards Invitational" --year 2026 --division B --key-source "official key PDF"
    SOPLAT_PROD_WRITE=1 PYTHONPATH=. python -m scripts.vision_import_past_test ... \
        --target prod-unpublished --apply [--replace]

The paper is refused if extracted points are under 90% of its stated total points.
The shell's OPENAI_API_KEY shadows .env, so the three LLM variables are loaded from the
repo .env before any app code is imported. Keys are never printed.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LLM_VARS = ("OPENAI_API_KEY", "OPENAI_COMPATIBLE_BASE_URL", "OPENAI_MODEL")


def load_llm_env(env_file: Path = ROOT / ".env") -> None:
    """Force the LLM settings from .env over whatever the shell exported."""
    if not env_file.exists():
        return
    for line in env_file.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key.strip() in LLM_VARS:
            os.environ[key.strip()] = value.strip().strip("\"'")


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--pdf", required=True, type=Path)
    ap.add_argument("--key", type=Path, help="answer key PDF (without it nothing is gradeable)")
    ap.add_argument("--event-slug", required=True)
    ap.add_argument("--dry-run", dest="dry_run", action="store_true", default=True)
    ap.add_argument("--build", action="store_true", help="build Questions+Exam in the LOCAL sqlite DB")
    ap.add_argument("--db-url", default=f"sqlite:///{ROOT}/vision_import_scratch.db")
    ap.add_argument("--division", default="B")
    ap.add_argument("--season", type=int, default=2026)
    ap.add_argument("--event-id", type=int, default=None,
                    help="prod: target this Event row (its slug may carry a season suffix such as "
                         "-2027); --event-slug stays the media/figure-URL slug. Must match "
                         "--event-slug as a slug prefix and --division.")
    ap.add_argument("--model", default=None, help="deployment override (default: OPENAI_MODEL)")
    ap.add_argument("--total-points", type=float, default=None,
                    help="the paper's stated total points, if the model could not read it")
    ap.add_argument("--key-votes", type=int, default=2)
    ap.add_argument("--cache-dir", type=Path, default=ROOT / "data" / "import-reports" / "vision-cache")
    ap.add_argument("--target", choices=["local", "prod-unpublished"], default="local")
    ap.add_argument("--apply", action="store_true",
                    help="prod-unpublished only: really write (also needs SOPLAT_PROD_WRITE=1)")
    ap.add_argument("--replace", action="store_true",
                    help="retire (unpublish + audit, never delete) an existing vision exam of this PDF")
    ap.add_argument("--tournament", default="")
    ap.add_argument("--year", type=int, default=None)
    ap.add_argument("--key-source", default="", help="where the key came from, for provenance")
    ap.add_argument("--json-out", type=Path, default=None)
    return ap.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    load_llm_env()
    prod = args.target == "prod-unpublished"
    if prod and args.build:
        print("refusing: --build is the local-sqlite path; use --target prod-unpublished --apply",
              file=sys.stderr)
        return 2
    if prod and args.apply and os.environ.get("SOPLAT_PROD_WRITE") != "1":
        print("refusing: --apply needs SOPLAT_PROD_WRITE=1 in the environment", file=sys.stderr)
        return 2
    if args.build:
        if not args.db_url.startswith("sqlite"):
            print("refusing: --build only writes to a local sqlite DB", file=sys.stderr)
            return 2
        os.environ["DATABASE_URL"] = args.db_url
    sys.path.insert(0, str(ROOT))
    from app.services import vision_import as vi
    from app.services.model_provider import OpenAICompatibleProvider

    provider = OpenAICompatibleProvider()
    if not provider.configured:
        print("no model provider configured (OPENAI_* in .env)", file=sys.stderr)
        return 2
    test_bytes = args.pdf.read_bytes()
    key_bytes = args.key.read_bytes() if args.key else None
    paper = args.pdf.stem
    ext = vi.extract_paper(test_bytes, key_bytes, provider, model=args.model,
                           cache_dir=args.cache_dir, key_votes=args.key_votes, workers=1)
    vi.check_verbatim(ext.items, ext.test_pages)
    out_dir = ROOT / "app" / "static" / "media" / f"{args.event_slug}-real"
    vi.resolve_figures(ext, test_bytes, out_dir, args.event_slug, paper, args.pdf.name)
    stated = args.total_points or ext.stated_total
    comp = vi.completeness(ext.items, stated)
    comp["stated_total"] = stated
    cover_div = vi.detect_division(ext.test_pages)
    print(f"division: declared={args.division}  cover_text={cover_div}")
    if cover_div and cover_div != args.division and not (
            cover_div == "B/C" and args.division in ("B", "C")):
        print(f"REFUSED: cover text says Division {cover_div}, declared {args.division}")
        return 3
    rows = vi.to_import_items(ext, args.event_slug, paper, has_key=key_bytes is not None)

    from app.services.past_test_import import answer_confidence, parse_confidence
    print(f"{'n':>5} {'type':<13} {'pts':>5} {'key':<4} {'imgs':>4} {'conf':>5}  notes")
    keyed = imgs = 0
    for item, row in zip(ext.items, rows):
        pc, _ = parse_confidence(row)
        ac, a_reasons = answer_confidence(row)
        has_key = (isinstance(row["correct_index"], int) if row["question_type"] == "single_choice"
                   else bool(row["reference_answer"]))
        keyed += has_key
        n_img = len(row["figures"])
        imgs += bool(n_img)
        notes = list(row["hold_reasons"]) + item.get("unresolved_refs", [])
        if item.get("verbatim_ok") is None:
            notes.append("no_text_layer")
        print(f"{item['label'][:5]:>5} {row['vision_type']:<13} {row['points']:>5g} "
              f"{'yes' if has_key else 'NO':<4} {n_img:>4} {min(pc, ac):>5.2f}  {','.join(map(str, notes))}")
    print(f"\nitems={comp['items']}  points {comp['extracted_points']:g}/{stated}  "
          f"coverage={comp['coverage']}  keyed={keyed}  with_images={imgs}  "
          f"missing_numbers={comp['missing_item_numbers']}")
    if ext.uncertain_keys:
        print("UNCERTAIN KEYS:")
        for u in ext.uncertain_keys:
            print("  ", u)
    if not comp["ok"]:
        print(f"REFUSED to build: {comp['reason']}")

    summary = {"paper": paper, "completeness": comp, "keyed": keyed, "with_images": imgs,
               "uncertain_keys": ext.uncertain_keys, "model": args.model or provider.model}
    if args.build and comp["ok"]:
        from app.core.database import Base, SessionLocal, engine
        from app.models.entities import Event, Source
        Base.metadata.create_all(bind=engine)
        with SessionLocal() as db:
            from sqlalchemy import select
            event = db.scalar(select(Event).where(Event.slug == args.event_slug,
                                                  Event.season == args.season)) or Event(
                slug=args.event_slug, name=args.event_slug.replace("-", " ").title(),
                division=args.division, season=args.season)
            exam_src = Source(url=f"local://{paper}.pdf", title=paper, publisher="vision-import")
            key_src = Source(url=f"local://{paper}-key.pdf", title=f"{paper} KEY",
                             publisher="vision-import") if key_bytes else None
            db.add_all([x for x in (event, exam_src, key_src) if x])
            db.flush()
            summary["build"] = vi.build_into_db(db, event, exam_src, key_src, ext,
                                                args.event_slug, paper, comp)
            db.commit()
        print("BUILD (local DB):", json.dumps(summary["build"]))
    if prod:
        meta = dict(tournament=args.tournament, year=args.year, division=args.division,
                    key_source=args.key_source or (args.key.name if args.key else "none"),
                    event_slug=args.event_slug)
        summary["prod_plan"] = {**meta, "paper": paper, "apply": bool(args.apply and comp["ok"]),
                                "published": False}
        if not comp["ok"]:
            print("PROD: not importing (completeness refusal)")
        elif not args.apply:
            print("PROD DRY-RUN (nothing written):", json.dumps(summary["prod_plan"]))
        else:
            from app.core.database import SessionLocal
            from app.models.entities import Event
            from sqlalchemy import select
            with SessionLocal() as db:
                if args.event_id is not None:
                    event = db.get(Event, args.event_id)
                    if event is not None and not (
                            event.slug.startswith(args.event_slug)
                            and event.division == args.division):
                        print(f"refusing: event {args.event_id} is {event.slug!r}/{event.division!r}, "
                              f"not {args.event_slug!r}/{args.division!r}")
                        return 2
                else:
                    event = db.scalar(select(Event).where(Event.slug == args.event_slug,
                                                          Event.season == args.season))
                if event is None:
                    print(f"refusing: no event {args.event_slug!r} season {args.season}")
                    return 2
                summary["prod_result"] = vi.import_unpublished(
                    db, event, ext, slug=args.event_slug, paper=paper, pdf_bytes=test_bytes,
                    key_bytes=key_bytes, comp=comp, meta=meta, replace=args.replace)
                db.commit()
            print("PROD APPLIED (unpublished):", json.dumps(summary["prod_result"]))
    if args.json_out:
        args.json_out.write_text(json.dumps(
            {**summary, "items": [{k: v for k, v in r.items() if k != "figures"} | {
                "figures": [f["url"] for f in r["figures"]]} for r in rows]}, indent=1))
    return 0 if comp["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
