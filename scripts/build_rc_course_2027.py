"""Roller Coaster B 2027 course: build the committed spec from code, load it into the LOCAL database.

    PYTHONPATH=. python -m scripts.build_rc_course_2027 generate   # course.json, practice.json, specs, contested_facts.json, figure manifest
    PYTHONPATH=. python -m scripts.build_rc_course_2027 check      # the committed spec still equals what the code produces
    PYTHONPATH=. python -m scripts.build_rc_course_2027 load            # LOCAL sqlite only; lessons stay withheld
    PYTHONPATH=. python -m scripts.build_rc_course_2027 load --expose   # local only: unreviewed_practice + pinned version
    PYTHONPATH=. python -m scripts.build_rc_course_2027 rollback

Production goes through scripts/import_rc_course_prod.py (dry-run by default). No ReviewDecision row is ever written.
Nothing in the course is drafted by a model: prose and keys are code; see app/services/rc_course/__init__.py.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "data" / "review" / "rc-course-2027"
COURSE_PATH, PRACTICE_PATH, SPECS_PATH, CONTESTED_PATH = (OUT / n for n in ("course.json", "practice.json", "practice_specs.json", "contested_facts.json"))


def contested_file() -> dict:
    from app.services.rc_course import contested, registry
    canon = {c["id"]: {**c, "lessons": []} for c in contested.CANONICAL}
    extra: dict[str, dict] = {}
    for slug, mod in sorted(registry.lesson_modules().items()):
        for c in getattr(mod, "CONTESTED", []) or []:
            if c["id"] in canon:
                canon[c["id"]]["lessons"].append(slug)
            else:
                extra.setdefault(c["id"], {**c, "lessons": []})["lessons"].append(slug)
    return {"note": "Readings the course does not assert. Each needs a human expert (Event Supervisor or physics teacher) before it is stated as fact.",
            "canonical": list(canon.values()), "lesson_specific": list(extra.values())}


def build_all():
    from app.services import rc_practice
    from app.services.rc_course import registry
    course = registry.build_course(write_figures=True)
    registry.write_figure_manifest(registry.build_all(write_figures=False))
    practice, specs = rc_practice.build_practice()
    return course, practice, specs, contested_file()


def dump(o) -> str:
    return json.dumps(o, indent=1, ensure_ascii=False) + "\n"


def cmd_generate() -> int:
    course, practice, specs, contested = build_all()
    OUT.mkdir(parents=True, exist_ok=True)
    COURSE_PATH.write_text(dump(course))
    PRACTICE_PATH.write_text(dump(practice))
    SPECS_PATH.write_text(dump(specs))
    CONTESTED_PATH.write_text(dump(contested))
    print(f"{len(course['lessons'])} lessons, {sum(len(l['blocks']) for l in course['lessons'])} blocks, "
          f"{sum(1 for l in course['lessons'] for b in l['blocks'] if b['type'] == 'checkpoint')} checkpoints; "
          f"{len(practice['sets'])} practice sets, {sum(len(s['items']) for s in practice['sets'])} items; "
          f"{len(contested['canonical'])} contested readings")
    return 0


def read_specs():
    from app.services.rc_course import registry
    course = json.loads(COURSE_PATH.read_text())
    practice = json.loads(PRACTICE_PATH.read_text())
    if course["rules_sha256"] != registry.course_rules_sha():
        raise SystemExit("refusing: the rules extract changed since the spec was generated; run `generate` and review the diff")
    return course, practice


def cmd_check() -> int:
    course, practice = read_specs()
    from app.services import rc_practice
    from app.services.rc_course import registry
    fresh = json.loads(json.dumps(registry.build_course(write_figures=False)))
    if fresh != course:
        print("the committed course.json differs from what the code produces; run `generate`")
        return 1
    fresh_p, _ = rc_practice.build_practice()
    if json.loads(json.dumps(fresh_p)) != practice:
        print("the committed practice.json differs from what the code produces; run `generate`")
        return 1
    print("spec matches the code:", len(course["lessons"]), "lessons,", len(practice["sets"]), "practice sets")
    return 0


def cmd_db(args) -> int:
    if not args.db_url.startswith("sqlite"):
        print("refusing: this script only writes to a local sqlite DB; production uses import_rc_course_prod", file=sys.stderr)
        return 2
    os.environ["DATABASE_URL"] = args.db_url
    course, practice = read_specs()
    from collections import Counter
    from app.core.database import Base, SessionLocal, engine
    from app.services import rm_course_loader as loader
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if args.command == "rollback":
            res = loader.rollback(db, course, practice, event_slug=args.event_slug, season=args.season, write=True)
            print(json.dumps(res))
        else:
            c = loader.load_course(db, course, event_slug=args.event_slug, season=args.season, expose=args.expose, write=True)
            p = loader.load_practice(db, practice, event_slug=args.event_slug, season=args.season, expose=args.expose, write=True)
            print("lessons:", dict(Counter(x["action"] for x in c["lessons"])), "units:", dict(Counter(x["action"] for x in c["units"])),
                  "practice sets:", dict(Counter(x["action"] for x in p["sets"])), "exposed:", args.expose)
        db.commit()
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("command", choices=["generate", "check", "load", "rollback"])
    ap.add_argument("--db-url", default=f"sqlite:///{ROOT}/science_olympiad.db")
    ap.add_argument("--event-slug", default="roller-coaster-b-2027")
    ap.add_argument("--season", type=int, default=2027)
    ap.add_argument("--expose", action="store_true", help="local only: unreviewed_practice with disposition_version pinned")
    args = ap.parse_args(argv)
    if args.command == "generate":
        return cmd_generate()
    if args.command == "check":
        return cmd_check()
    return cmd_db(args)


if __name__ == "__main__":
    raise SystemExit(main())
