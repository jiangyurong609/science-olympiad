"""Original Roller Coaster B 2027 rules-and-physics tests: generate, load UNPUBLISHED, retire.

The event has no written test, so these are practice on the rules and physics, never a mock of a real paper.

    # 1. regenerate the committed spec; --render also draws the PNG figures (needs matplotlib:
    #    `uv pip install --python .venv/bin/python matplotlib`, declared in the `figures` extra)
    PYTHONPATH=. python -m scripts.build_rc_original_tests generate --render

    # 2. LOCAL sqlite (default ./science_olympiad.db, event roller-coaster-b-2027, season 2027)
    PYTHONPATH=. python -m scripts.build_rc_original_tests load
    PYTHONPATH=. python -m scripts.build_rc_original_tests retire --test-id rc-orig-1

    # 3. PRODUCTION, unpublished only. Dry-run by default (prints the plan, touches no database).
    #    Writing needs --apply AND SOPLAT_PROD_WRITE=1, a prod DATABASE_URL in the environment
    #    (Cloud SQL proxy, never printed) and --event-id of the live Roller Coaster B 2027 event.
    #    DEPLOY FIRST: the figures are static files; an exam loaded before the deploy serves broken images.
    PYTHONPATH=. python -m scripts.build_rc_original_tests load --target prod-unpublished --event-id <the live Roller Coaster B 2027 row>
    SOPLAT_PROD_WRITE=1 PYTHONPATH=. python -m scripts.build_rc_original_tests load \\
        --target prod-unpublished --event-id <the live Roller Coaster B 2027 row> --apply

Nothing here publishes. A loaded exam has `published = false`; its disposition is whatever
`classify_exam` says. Rollback is `retire` (unpublish + mark `blueprint.retired`, never delete).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("command", choices=["generate", "load", "retire", "check"])
    ap.add_argument("--target", choices=["local", "prod-unpublished"], default="local")
    ap.add_argument("--db-url", default=f"sqlite:///{ROOT}/science_olympiad.db")
    ap.add_argument("--event-slug", default="roller-coaster-b")
    ap.add_argument("--season", type=int, default=2027)
    ap.add_argument("--event-id", type=int, default=None,
                    help="prod: the live event row; refused unless its slug starts with --event-slug and its division is B")
    ap.add_argument("--test-id", default=None, help="load/retire only this test (default: all)")
    ap.add_argument("--render", action="store_true", help="generate: draw the PNG figures (matplotlib)")
    ap.add_argument("--apply", action="store_true", help="prod only: really write (also needs SOPLAT_PROD_WRITE=1)")
    ap.add_argument("--replace", action="store_true", help="retire an existing exam of the same test id first")
    return ap.parse_args(argv)


def cmd_generate(render: bool) -> int:
    sys.path.insert(0, str(ROOT))
    from app.services import rc_exam_assembler as asm

    out = asm.generate_all(render=render)
    keep = {sc["figure_file"] for t in out["tests"] for sc in t["scenarios"]}
    if render:
        for stale in asm.MEDIA_DIR.glob("*.png"):               # a regeneration never leaves orphans behind
            if stale.name not in keep:
                stale.unlink()
    asm.SPEC_PATH.parent.mkdir(parents=True, exist_ok=True)
    asm.SPEC_PATH.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    for t in out["tests"]:
        p = t["profile"]
        print(f"{t['test_id']}: {p['items']} items, {p['total_points']} pts, figure share {p['figure_share']}, "
              f"{p['figures']} figures, single-choice {p['single_choice_share']}, violations {t['profile_violations'] or 'none'}, "
              f"{len(t['refusals'])} refusals logged")
    print(f"wrote {asm.SPEC_PATH.relative_to(ROOT)} and {len(keep)} figures in {asm.MEDIA_DIR.relative_to(ROOT)}")
    return 0


def _spec():
    from app.services import rc_exam_assembler as asm
    return json.loads(asm.SPEC_PATH.read_text())


def cmd_check() -> int:
    sys.path.insert(0, str(ROOT))
    from app.services import rc_exam_profile as prof
    bad = 0
    for t in _spec()["tests"]:
        s = prof.summarize(t["items"])
        v = prof.check_profile(s)
        bad += len(v)
        print(t["test_id"], s["items"], s["total_points"], v or "profile ok")
    return 1 if bad else 0


def cmd_load_or_retire(args) -> int:
    prod = args.target == "prod-unpublished"
    if prod and args.apply and os.environ.get("SOPLAT_PROD_WRITE") != "1":
        print("refusing: --apply needs SOPLAT_PROD_WRITE=1 in the environment", file=sys.stderr)
        return 2
    if prod and args.event_id is None:
        print("refusing: --target prod-unpublished needs --event-id (the live -2027 row)", file=sys.stderr)
        return 2
    if not prod:
        if not args.db_url.startswith("sqlite"):
            print("refusing: the local target only writes to a sqlite DB", file=sys.stderr)
            return 2
        os.environ["DATABASE_URL"] = args.db_url
    sys.path.insert(0, str(ROOT))
    spec = _spec()
    tests = [t for t in spec["tests"] if args.test_id in (None, t["test_id"])]
    if not tests:
        print(f"no test {args.test_id!r} in the spec", file=sys.stderr)
        return 2
    if prod and not args.apply:
        plan = [{"test_id": t["test_id"], "title": t["title"], "items": t["profile"]["items"],
                 "points": t["profile"]["total_points"], "figures": t["profile"]["figures"], "published": False,
                 "event_id": args.event_id} for t in tests]
        print("PROD DRY-RUN (nothing written):", json.dumps(plan, indent=1))
        return 0
    if prod:
        url = os.environ.get("DATABASE_URL", "")
        if not url or url.startswith("sqlite"):
            print("refusing: --target prod-unpublished --apply needs DATABASE_URL set to the prod database "
                  "(Cloud SQL proxy); it is unset or sqlite", file=sys.stderr)
            return 2

    from sqlalchemy import select
    from app.core.database import Base, SessionLocal, engine
    from app.models.entities import Event
    from app.services import rc_exam_loader as loader

    if not prod:
        Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if args.event_id is not None:
            event = db.get(Event, args.event_id)
            if event is not None and not (event.slug.startswith(args.event_slug) and event.division == "B"):
                print(f"refusing: event {args.event_id} is {event.slug!r}/{event.division!r}, "
                      f"not {args.event_slug!r}/B", file=sys.stderr)
                return 2
        else:
            event = db.scalar(select(Event).where(Event.slug.like(f"{args.event_slug}%"), Event.season == args.season,
                                                  Event.division == "B"))
        if event is None:
            print(f"refusing: no event {args.event_slug!r} season {args.season}", file=sys.stderr)
            return 2
        for t in tests:
            if args.command == "retire":
                res = loader.retire_test(db, event, t["test_id"])
            else:
                res = loader.load_test(db, event, t, spec["meta"], replace=args.replace)
            print(t["test_id"], json.dumps(res))
        db.commit()
    return 0


def main(argv=None) -> int:
    args = parse_args(argv)
    if args.command == "generate":
        return cmd_generate(args.render)
    if args.command == "check":
        return cmd_check()
    return cmd_load_or_retire(args)


if __name__ == "__main__":
    raise SystemExit(main())
