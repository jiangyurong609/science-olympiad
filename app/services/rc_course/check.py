"""Build, validate and oracle-check lesson modules from the command line.

    PYTHONPATH=. .venv/bin/python -m app.services.rc_course.check rc-score-time [more slugs]   (default: all)

For each lesson: builds it (drawing its figures), runs the structural validator, then re-derives every
checkpoint and worked-example key with the independent oracles in tests/rc_oracles. Exit 1 on any error.
"""
from __future__ import annotations

import inspect
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests"))

from app.services.rc_course import registry  # noqa: E402


def same(got, want) -> bool:
    if isinstance(want, bool) or isinstance(got, bool):
        return got == want
    if isinstance(want, (int, float)) and isinstance(got, (int, float)):
        return math.isclose(got, want, rel_tol=1e-6, abs_tol=1e-9)
    return got == want


def oracle_errors(lesson, oracles: dict) -> list[str]:
    errs = []
    for b in lesson.blocks:
        spec = b.get("spec") or {}
        kind = spec.get("kind")
        if b["type"] not in {"checkpoint", "worked_example"}:
            continue
        label = b.get("id") or b.get("heading")
        if not kind:
            errs.append(f"{label}: no kind")
            continue
        fn = oracles.get(kind)
        if fn is None:
            errs.append(f"{label}: no oracle for kind {kind!r}")
            continue
        try:
            n_args = len(inspect.signature(fn).parameters)
            got = fn(spec["inputs"], spec["answer"]) if n_args >= 2 else fn(spec["inputs"])
        except Exception as exc:  # noqa: BLE001
            errs.append(f"{label}: oracle {kind} raised {type(exc).__name__}: {exc}")
            continue
        if not same(got, spec["answer"]):
            errs.append(f"{label}: oracle {kind} says {got!r} but the lesson records {spec['answer']!r}")
    return errs


def main(argv=None) -> int:
    import rc_oracles
    oracles = rc_oracles.load()
    slugs = (argv if argv is not None else sys.argv[1:]) or sorted(registry.lesson_modules())
    bad = 0
    for slug in slugs:
        lesson = registry.build_lesson(slug, write_figures=True)
        errors, warnings = registry.validate_lesson(lesson)
        errors += oracle_errors(lesson, oracles)
        n_cp = sum(1 for b in lesson.blocks if b["type"] == "checkpoint")
        print(f"{slug}: blocks={len(lesson.blocks)} figures={len(lesson.figures)} checkpoints={n_cp} "
              f"errors={len(errors)} warnings={len(warnings)}")
        for e in errors:
            print("   ERROR", e)
        for w in warnings:
            print("   warn ", w)
        bad += bool(errors)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
