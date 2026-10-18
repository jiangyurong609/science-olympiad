"""Import the Rocks and Minerals B 2027 photo-lab course into PRODUCTION, withheld.

Dry-run by default: it reads the database (opened READ ONLY) and prints what it would create, change
or leave alone. Nothing is written without BOTH `--apply` and SOPLAT_PROD_WRITE=1.

    # plan only (needs DATABASE_URL = prod through the Cloud SQL proxy; never print it)
    PYTHONPATH=. python -m scripts.import_rm_course_prod

    # write: lessons arrive draft / pending_disposition (invisible), practice sets arrive draft
    SOPLAT_PROD_WRITE=1 PYTHONPATH=. python -m scripts.import_rm_course_prod --apply

    # the owner's separate decision, after reading the lessons: serve them as labelled unreviewed practice
    SOPLAT_PROD_WRITE=1 SOPLAT_PROD_EXPOSE=1 PYTHONPATH=. python -m scripts.import_rm_course_prod --apply --expose

    # rollback: withdraws exactly the rows this importer owns (never deletes)
    SOPLAT_PROD_WRITE=1 PYTHONPATH=. python -m scripts.import_rm_course_prod --apply --rollback

Prerequisites, in order (none of this has been done):
  1. DEPLOY FIRST. The practice photos (app/static/media/rocks-and-minerals-b-practice/, 130 files) and the lesson
     photos (app/static/media/rocks-and-minerals/) ship with the app image, and so do the practice-runner change
     that draws item photos (app.js) and the remediation change that carries a photo into the Error Notebook
     transfer check (routes.py, remediation.py). Rows imported before the deploy point at files production lacks,
     and a published photo item would be answered without its photo.
  2. Run this importer as a dry run and read the plan. It opens the database READ ONLY.
  3. `--apply` creates everything withheld. Read the lessons in the admin queue before `--expose`.

What `review_status = machine_validated` means on the practice versions: the runner will not start a version
with any lower status. Here it does NOT mean the blind solver and verifier cleared the items (they cannot see
a photograph). It means every key was computed from the reviewed property table, re-derived by
tests/test_rm_course_2027.py, and the runner labels the set "AI practice, not expert reviewed". The lesson
checkpoints, which are text, were blind-solved and verified in three unanimous rounds
(data/review/rm-course-2027/solver_report.json).

Idempotent: rows are found by slug (event by slug + season), so a second run changes nothing. A lesson
whose content changed gets a new version and is withheld again unless `--expose` is repeated.
No ReviewDecision row is ever written; `--expose` sets `unreviewed_practice` with `disposition_version`
pinned to the version served, the labelled AI-generated practice level, which is not an approval.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--apply", action="store_true", help="really write (also needs SOPLAT_PROD_WRITE=1)")
    ap.add_argument("--expose", action="store_true",
                    help="serve as unreviewed_practice (also needs SOPLAT_PROD_EXPOSE=1); default: withheld")
    ap.add_argument("--rollback", action="store_true", help="withdraw the rows this importer owns")
    ap.add_argument("--event-slug", default="rocks-and-minerals-b-2027")
    ap.add_argument("--season", type=int, default=2027)
    return ap.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    url = os.environ.get("DATABASE_URL", "")
    if not url or url.startswith("sqlite"):
        print("refusing: DATABASE_URL is unset or sqlite. This importer targets production (Cloud SQL proxy); "
              "the local database is loaded by scripts.build_rm_course_2027.", file=sys.stderr)
        return 2
    if args.apply and os.environ.get("SOPLAT_PROD_WRITE") != "1":
        print("refusing: --apply needs SOPLAT_PROD_WRITE=1 in the environment", file=sys.stderr)
        return 2
    if args.expose and not args.apply:
        print("note: --expose only matters with --apply; this run is a dry run", file=sys.stderr)
    if args.expose and args.apply and os.environ.get("SOPLAT_PROD_EXPOSE") != "1":
        print("refusing: --expose needs SOPLAT_PROD_EXPOSE=1. Serving the lessons to students is the owner's "
              "decision, taken after reading them.", file=sys.stderr)
        return 2
    if args.expose and args.rollback:
        print("refusing: --expose and --rollback together make no sense", file=sys.stderr)
        return 2

    from sqlalchemy import select, text
    from app.core.database import SessionLocal
    from app.models.entities import Event
    from app.services import rm_course, rm_course_loader as loader

    course = json.loads((ROOT / "data/review/rm-course-2027/course.json").read_text())
    practice = json.loads((ROOT / "data/review/rm-course-2027/practice.json").read_text())
    if course["table_sha256"] != rm_course.table_sha256():
        print("refusing: the property table changed since the spec was generated; regenerate and review first",
              file=sys.stderr)
        return 2

    write = bool(args.apply)
    with SessionLocal() as db:
        if not write and db.get_bind().dialect.name == "postgresql":
            db.execute(text("SET TRANSACTION READ ONLY"))      # a dry run cannot write even by mistake
        event = db.scalar(select(Event).where(Event.slug == args.event_slug, Event.season == args.season))
        if event is None or event.division != "B":
            print(f"refusing: no Division B event {args.event_slug!r} in season {args.season}", file=sys.stderr)
            return 2
        if args.rollback:
            res = loader.rollback(db, course, practice, event_slug=args.event_slug, season=args.season, write=write)
            print(("ROLLBACK " if write else "ROLLBACK DRY-RUN ") + json.dumps(res))
        else:
            c = loader.load_course(db, course, event_slug=args.event_slug, season=args.season,
                                   expose=args.expose and write, write=write)
            p = loader.load_practice(db, practice, event_slug=args.event_slug, season=args.season,
                                     expose=args.expose and write, write=write)
            print(("APPLIED" if write else "DRY-RUN (nothing written)"), f"event {event.slug} (id {event.id})")
            print("  units:  ", dict(Counter(x["action"] for x in c["units"])))
            print("  lessons:", dict(Counter(x["action"] for x in c["lessons"])),
                  "-> served as", "unreviewed_practice" if args.expose and write else "draft / pending_disposition (withheld)")
            print("  practice sets:", dict(Counter(x["action"] for x in p["sets"])),
                  "-> status", "published" if args.expose and write else "draft")
        if write:
            db.commit()
        else:
            db.rollback()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
