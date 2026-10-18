"""Discovers the lesson modules and builds every lesson's computed extras."""
from __future__ import annotations

import importlib
import pkgutil

from app.services.fw_course import lessons as lessons_pkg
from app.services.fw_course.common import BuildCtx, Figures, LessonExtras


def lesson_modules() -> dict[str, object]:
    out = {}
    for info in pkgutil.iter_modules(lessons_pkg.__path__):
        module = importlib.import_module(f"{lessons_pkg.__name__}.{info.name}")
        slug = getattr(module, "SLUG", None)
        if slug:
            if slug in out:
                raise ValueError(f"two modules claim {slug}")
            out[slug] = module
    return out


def build_lesson(slug: str, *, write_figures: bool = True, media_dir=None) -> LessonExtras:
    module = lesson_modules()[slug]
    figs = Figures(slug, write=write_figures, media_dir=media_dir)
    extras = module.build(BuildCtx(slug=slug, figs=figs))
    extras.figures = list(figs.refs)
    seen = set()
    for block in extras.checkpoints:
        if block["id"] in seen:
            raise ValueError(f"duplicate checkpoint id {block['id']}")
        seen.add(block["id"])
    return extras


def build_all(*, write_figures: bool = True, media_dir=None) -> dict[str, LessonExtras]:
    return {slug: build_lesson(slug, write_figures=write_figures, media_dir=media_dir)
            for slug in sorted(lesson_modules())}


# ----------------------------------------------------------------------------- validation
import math
import re
from pathlib import Path

from app.services.fw_course.derive import DERIVE

BANNED_STUDENT_TEXT = re.compile(
    r"the (passage|source packet|supplied (evidence|material))|according to the source|"
    r"\b(figure|graph|map|table|image|diagram)\s+\d+\b", re.I)


def validate_extras(slug: str, extras: LessonExtras, *, check_files: bool = True) -> tuple[list[str], list[str]]:
    """(errors, warnings) for one lesson's computed extras. Errors block the build."""
    from app.services.fw_course.common import MEDIA_DIR
    errors: list[str] = []
    warnings: list[str] = []
    if not extras.figures:
        errors.append("no figure")
    for fig in extras.figures:
        if check_files and not (Path(MEDIA_DIR) / fig.filename).exists():
            errors.append(f"figure file missing: {fig.filename}")
        if len(fig.alt) < 40:
            errors.append(f"alt text too short for {fig.filename}")
        if not fig.note.strip() or not fig.label.strip():
            errors.append(f"figure {fig.filename} needs a label and a note")
    if not extras.worked_examples:
        errors.append("no worked example")
    for w in extras.worked_examples:
        text = " ".join([w["prompt"], *w["steps"]])
        if re.search(r"\bnan\b|\binf\b|None", text):
            errors.append(f"worked example {w['heading']!r} prints a bad number")
        if BANNED_STUDENT_TEXT.search(text):
            errors.append(f"worked example {w['heading']!r} has banned phrasing")
    if len(extras.checkpoints) < 4:
        errors.append(f"only {len(extras.checkpoints)} checkpoints (need >= 4)")
    if sum(1 for c in extras.checkpoints if c["cognitive_level"] in {"application", "transfer"}) < 2:
        errors.append("need at least 2 application/transfer checkpoints")
    for c in extras.checkpoints:
        cid = c["id"]
        if not c.get("computed") or "kind" not in c["computed"] and "answer" not in c["computed"]:
            errors.append(f"{cid}: no `computed` record")
        kind = (c.get("computed") or {}).get("kind")
        if kind in DERIVE and "inputs" in c["computed"]:
            got = DERIVE[kind](**c["computed"]["inputs"])
            want = c["computed"].get("answer")
            if isinstance(got, (int, float)) and isinstance(want, (int, float)):
                if not math.isclose(got, want, rel_tol=1e-9, abs_tol=1e-9):
                    errors.append(f"{cid}: derive({kind}) = {got} but record says {want}")
        if len(c["choices"]) != 4 or len({x.strip().casefold() for x in c["choices"]}) != 4:
            errors.append(f"{cid}: choices not four distinct strings")
        if not (0 <= c["correct_index"] < 4):
            errors.append(f"{cid}: bad correct_index")
        if len(c["question"]) < 25:
            errors.append(f"{cid}: stem too short to stand alone")
        blob = " ".join([c["question"], *c["choices"], c["explanation"]])
        if BANNED_STUDENT_TEXT.search(blob):
            errors.append(f"{cid}: banned phrasing (a student has no passage/source and no numbered figures)")
        if re.search(r"\bnan\b|\binf\b|None", blob):
            errors.append(f"{cid}: prints a bad number")
        wrong = [i for i in range(4) if i != c["correct_index"]]
        if set(c["misconception_by_choice"]) != {str(i) for i in wrong}:
            errors.append(f"{cid}: misconception_by_choice must cover exactly the 3 wrong choices")
        key = c["choices"][c["correct_index"]]
        if key.strip().casefold() in c["question"].casefold() and len(key) > 3:
            warnings.append(f"{cid}: the keyed text appears inside the stem")
        lens = sorted(len(c["choices"][i]) for i in wrong)
        if len(key) > 1.8 * max(lens[-1], 1) and len(key) > 40:
            warnings.append(f"{cid}: keyed choice is much longer than every distractor (a giveaway)")
    return errors, warnings


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser(description="Build and validate computed lesson extras")
    ap.add_argument("slugs", nargs="*", help="lesson slugs (default: all)")
    args = ap.parse_args()
    mods = lesson_modules()
    slugs = args.slugs or sorted(mods)
    bad = 0
    for slug in slugs:
        extras = build_lesson(slug, write_figures=True)
        errors, warnings = validate_extras(slug, extras)
        print(f"{slug}: figures={len(extras.figures)} examples={len(extras.worked_examples)} "
              f"checkpoints={len(extras.checkpoints)} errors={len(errors)} warnings={len(warnings)}")
        for e in errors:
            print("   ERROR", e)
        for w in warnings:
            print("   warn ", w)
        bad += bool(errors)
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()


# ----------------------------------------------------------------------------- figure manifest
def write_figure_manifest(media_dir=None) -> dict:
    """Write manifest.json beside the PNGs: one entry per figure with its generator, licence and
    sha256, so a reviewer (and the tests) can tell every file is self-drawn and accounted for."""
    import hashlib
    import json
    import matplotlib

    from app.services.fw_course.common import FIG_ATTRIBUTION, FIG_LICENSE, MEDIA_DIR

    base = Path(media_dir or MEDIA_DIR)
    entries = []
    for slug, extras in build_all(write_figures=False).items():
        for fig in extras.figures:
            path = base / fig.filename
            data = path.read_bytes() if path.exists() else b""
            entries.append({
                "file": fig.filename, "lesson": slug, "name": fig.name,
                "generator": fig.generator, "alt": fig.alt, "label": fig.label, "note": fig.note,
                "license": FIG_LICENSE, "attribution": FIG_ATTRIBUTION, "origin": "self-drawn (matplotlib, computed from lesson data)",
                "sha256": hashlib.sha256(data).hexdigest() if data else None, "bytes": len(data)})
    entries.sort(key=lambda e: e["file"])
    manifest = {"course": "dynamic-planet-b-2027 (Earth's Fresh Waters)",
                "tool": f"matplotlib {matplotlib.__version__}",
                "note": "Every figure here is drawn by app/services/fw_course from the data written in its lesson module. No photograph, copied or traced image is used.",
                "figures": entries}
    (base / "manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n")
    return manifest
