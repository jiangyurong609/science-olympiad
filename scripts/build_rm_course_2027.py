"""Rocks and Minerals B 2027 photo-lab course: build the reviewed spec, load it into the LOCAL database.

    # 1. rebuild the committed spec (lessons, practice sets) and the hash-named practice photos
    PYTHONPATH=. python -m scripts.build_rm_course_2027 generate

    # 2. check the committed spec still matches the property table
    PYTHONPATH=. python -m scripts.build_rm_course_2027 check

    # 3. LOCAL sqlite only (default ./science_olympiad.db, event rocks-and-minerals-b-2027)
    PYTHONPATH=. python -m scripts.build_rm_course_2027 load            # lessons stay withheld
    PYTHONPATH=. python -m scripts.build_rm_course_2027 load --expose   # unreviewed_practice + pinned version
    PYTHONPATH=. python -m scripts.build_rm_course_2027 rollback

Production goes through scripts/import_rm_course_prod.py, which is dry-run by default.
No ReviewDecision row is ever written here; see app/services/rm_course_loader.py.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

COURSE_PATH = ROOT / "data" / "review" / "rm-course-2027" / "course.json"
PRACTICE_PATH = ROOT / "data" / "review" / "rm-course-2027" / "practice.json"
PHOTO_MAP_PATH = ROOT / "data" / "review" / "rm-course-2027" / "practice_photo_map.json"


def read_specs() -> tuple[dict, dict]:
    from app.services import rm_course
    course = json.loads(COURSE_PATH.read_text())
    practice = json.loads(PRACTICE_PATH.read_text())
    if course["table_sha256"] != rm_course.table_sha256():
        raise SystemExit("refusing: the property table changed since the spec was generated; run `generate` "
                         "and review the diff first")
    return course, practice


def cmd_generate() -> int:
    from app.services import rm_course, rm_practice_lab
    course = rm_course.build_course()
    COURSE_PATH.parent.mkdir(parents=True, exist_ok=True)
    COURSE_PATH.write_text(json.dumps(course, indent=1, ensure_ascii=False) + "\n")
    practice = rm_practice_lab.build_practice()
    photo_map = practice.pop("photo_map")
    PHOTO_MAP_PATH.write_text(json.dumps(photo_map, indent=1, ensure_ascii=False) + "\n")
    PRACTICE_PATH.write_text(json.dumps(practice, indent=1, ensure_ascii=False) + "\n")
    print(f"{len(course['lessons'])} lessons, {sum(len(l['blocks']) for l in course['lessons'])} blocks, "
          f"{len(course['refusals'])} checkpoints refused")
    print(f"{len(practice['sets'])} practice sets, {sum(len(s['items']) for s in practice['sets'])} items, "
          f"{len(photo_map)} practice photos")
    return 0


def cmd_check() -> int:
    course, practice = read_specs()
    print("spec matches the property table:", len(course["lessons"]), "lessons,", len(practice["sets"]), "practice sets")
    return 0


def cmd_db(args) -> int:
    if not args.db_url.startswith("sqlite"):
        print("refusing: this script only writes to a local sqlite DB; production uses import_rm_course_prod",
              file=sys.stderr)
        return 2
    os.environ["DATABASE_URL"] = args.db_url
    course, practice = read_specs()
    from app.core.database import Base, SessionLocal, engine
    from app.services import rm_course_loader as loader
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if args.command == "rollback":
            res = loader.rollback(db, course, practice, event_slug=args.event_slug, season=args.season, write=True)
        else:
            res = {
                "course": loader.load_course(db, course, event_slug=args.event_slug, season=args.season,
                                             expose=args.expose, write=True),
                "practice": loader.load_practice(db, practice, event_slug=args.event_slug, season=args.season,
                                                 expose=args.expose, write=True),
            }
        db.commit()
    if args.command == "rollback":
        print(json.dumps(res))
    else:
        c, p = res["course"], res["practice"]
        from collections import Counter
        print("lessons:", dict(Counter(x["action"] for x in c["lessons"])), "units:",
              dict(Counter(x["action"] for x in c["units"])), "practice sets:",
              dict(Counter(x["action"] for x in p["sets"])), "exposed:", args.expose)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("command", choices=["generate", "check", "load", "rollback"])
    ap.add_argument("--db-url", default=f"sqlite:///{ROOT}/science_olympiad.db")
    ap.add_argument("--event-slug", default="rocks-and-minerals-b-2027")
    ap.add_argument("--season", type=int, default=2027)
    ap.add_argument("--expose", action="store_true",
                    help="local only: publish as unreviewed_practice with disposition_version pinned")
    args = ap.parse_args(argv)
    if args.command == "generate":
        return cmd_generate()
    if args.command == "check":
        return cmd_check()
    return cmd_db(args)


if __name__ == "__main__":
    raise SystemExit(main())
