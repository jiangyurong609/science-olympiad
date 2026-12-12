"""Import the Roller Coaster B 2027 course (30 rc-* lessons, 6 practice sets, 3 original quizzes) into PRODUCTION, withheld.

DO NOT RUN AGAINST PRODUCTION without the owner's go-ahead. Dry-run by default: it reads the database (opened READ ONLY)
and prints what it would create, change or leave alone. Nothing is written without BOTH `--apply` and SOPLAT_PROD_WRITE=1.

    # plan only (DATABASE_URL = prod through the Cloud SQL proxy; never print it)
    PYTHONPATH=. python -m scripts.import_rc_course_prod

    # write: lessons arrive draft / pending_disposition (invisible), practice sets draft, the 3 quizzes unpublished
    SOPLAT_PROD_WRITE=1 PYTHONPATH=. python -m scripts.import_rc_course_prod --apply

    # the owner's separate decision, after reading the lessons: serve lessons and practice sets as labelled
    # unreviewed practice. This NEVER publishes an exam: exams are published one at a time by a person, after the
    # server-side checks in CLAUDE.md (starts, figure URLs return images, every question keyed and tagged, points add up).
    SOPLAT_PROD_WRITE=1 SOPLAT_PROD_EXPOSE=1 PYTHONPATH=. python -m scripts.import_rc_course_prod --apply --expose

    # rollback: withdraws exactly the lessons, skills, units and practice sets this importer owns, and retires
    # (unpublishes and marks) the quizzes. Nothing is deleted.
    SOPLAT_PROD_WRITE=1 PYTHONPATH=. python -m scripts.import_rc_course_prod --apply --rollback

Prerequisites, in order (none of this has been done):
  1. DEPLOY FIRST. The lesson figures (app/static/media/roller-coaster-2027-course/) and the quiz figures
     (roller-coaster-2027-original/) ship with the app image, and so does the new import kind
     `generated_original_coaster` in student_visibility (without it the quizzes classify as unreviewed practice and
     refuse new attempts). Rows imported before the deploy point at files production lacks.
  2. Run this importer as a dry run and read the plan.
  3. `--apply` creates everything withheld. Read the lessons (admin queue) before `--expose`.

Idempotent: rows are found by slug (event by slug + season), never by id, so a second run changes nothing and no row
this importer does not own is touched (every slug is rc-*). A lesson whose content changed gets a new version and is
withheld again unless `--expose` is repeated. No ReviewDecision row is ever written; `--expose` sets
`unreviewed_practice` with `disposition_version` pinned to the version served, the labelled AI-generated practice
level, which is not an approval. The practice sets carry `review_status = machine_validated` only because the runner
refuses lower: every key was computed by code and re-derived by tests/test_rc_original_tests.py, nothing more.
The event row's `modality` ('written' in production) is NOT changed here; that is the owner's call.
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
                    help="serve lessons and practice sets as unreviewed_practice (also needs SOPLAT_PROD_EXPOSE=1); never publishes an exam")
    ap.add_argument("--rollback", action="store_true", help="withdraw the rows this importer owns and retire its quizzes")
    ap.add_argument("--no-exams", action="store_true", help="skip the three original quizzes")
    ap.add_argument("--event-slug", default="roller-coaster-b-2027")
    ap.add_argument("--season", type=int, default=2027)
    return ap.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    url = os.environ.get("DATABASE_URL", "")
    if not url or url.startswith("sqlite"):
        print("refusing: DATABASE_URL is unset or sqlite. This importer targets production (Cloud SQL proxy); "
              "the local database is loaded by scripts.build_rc_course_2027 and scripts.build_rc_original_tests.", file=sys.stderr)
        return 2
    if args.apply and os.environ.get("SOPLAT_PROD_WRITE") != "1":
        print("refusing: --apply needs SOPLAT_PROD_WRITE=1 in the environment", file=sys.stderr)
        return 2
    if args.expose and not args.apply:
        print("note: --expose only matters with --apply; this run is a dry run", file=sys.stderr)
    if args.expose and args.apply and os.environ.get("SOPLAT_PROD_EXPOSE") != "1":
        print("refusing: --expose needs SOPLAT_PROD_EXPOSE=1. Serving the lessons to students is the owner's decision, "
              "taken after reading them.", file=sys.stderr)
        return 2
    if args.expose and args.rollback:
        print("refusing: --expose and --rollback together make no sense", file=sys.stderr)
        return 2

    from sqlalchemy import select, text
    from app.core.database import SessionLocal
    from app.models.entities import Event
    from app.services import rc_exam_loader, rm_course_loader as loader
    from app.services.rc_course import registry

    course = json.loads((ROOT / "data/review/rc-course-2027/course.json").read_text())
    practice = json.loads((ROOT / "data/review/rc-course-2027/practice.json").read_text())
    exams = json.loads((ROOT / "data/review/rc-original-tests/tests.json").read_text())
    if course["rules_sha256"] != registry.course_rules_sha():
        print("refusing: the rules extract changed since the spec was generated; regenerate and review first", file=sys.stderr)
        return 2
    assert all(l["slug"].startswith("rc-") for l in course["lessons"]) and all(u["slug"].startswith("rc-unit-") for u in course["units"])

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
            retired = []
            if not args.no_exams:
                for t in exams["tests"]:
                    if write:
                        retired += rc_exam_loader.retire_test(db, event, t["test_id"], reason="roller coaster import rollback")["retired"]
                    else:
                        retired += [e.id for e in rc_exam_loader.find_existing(db, event, t["test_id"])]
            print(("ROLLBACK " if write else "ROLLBACK DRY-RUN ") + json.dumps({**res, "quizzes_retired": retired}))
        else:
            c = loader.load_course(db, course, event_slug=args.event_slug, season=args.season, expose=args.expose and write, write=write)
            p = loader.load_practice(db, practice, event_slug=args.event_slug, season=args.season, expose=args.expose and write, write=write)
            print(("APPLIED" if write else "DRY-RUN (nothing written)"), f"event {event.slug} (id {event.id})")
            print("  units:  ", dict(Counter(x["action"] for x in c["units"])))
            print("  lessons:", dict(Counter(x["action"] for x in c["lessons"])),
                  "-> served as", "unreviewed_practice" if args.expose and write else "draft / pending_disposition (withheld)")
            print("  practice sets:", dict(Counter(x["action"] for x in p["sets"])), "-> status", "published" if args.expose and write else "draft")
            if not args.no_exams:
                for t in exams["tests"]:
                    existing = [e for e in rc_exam_loader.find_existing(db, event, t["test_id"]) if not (e.blueprint or {}).get("retired")]
                    same = [e for e in existing if e.blueprint["generated_original"].get("spec_sha256") == rc_exam_loader.spec_sha256(t)]
                    if write:
                        res = rc_exam_loader.load_test(db, event, t, exams["meta"])
                        print("  quiz", t["test_id"], res["action"], "| unpublished | disposition", res.get("disposition", "(existing)"))
                    else:
                        print("  quiz", t["test_id"], "exists unchanged" if same else "would be created", "| unpublished |",
                              f"{t['profile']['items']} items, {t['profile']['total_points']} points")
        if write:
            db.commit()
        else:
            db.rollback()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
