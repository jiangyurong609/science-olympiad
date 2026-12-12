"""Discovers the rc-* lesson modules, validates them and assembles the course spec."""
from __future__ import annotations

import hashlib
import importlib
import math
import pkgutil
import re
from pathlib import Path

from app.services.rc_course import common as C
from app.services.rc_course import lessons as lessons_pkg
from app.services.rc_course import rules as R

UNITS = [
    {"slug": "rc-unit-rules-and-score", "title": "Roller Coaster: Rules and Scoring",
     "summary": "The 2027 rules, the four parts of the Run Score and a score calculator you can trust, with every number computed from the real formulas."},
    {"slug": "rc-unit-build-rules", "title": "Roller Coaster: Build Constraints, Safety and Inspection",
     "summary": "What the device may and may not be, how it is checked, and how to stay Tier 1."},
    {"slug": "rc-unit-physics", "title": "Roller Coaster: The Physics of the Track",
     "summary": "Energy, rolling balls, friction, slopes, curves, loops and the lever-and-pulley Elevators, worked with numbers."},
    {"slug": "rc-unit-target-time", "title": "Roller Coaster: Tuning to a Target Time",
     "summary": "A device that can be adjusted to land on a Target Time revealed on the day: knobs, calibration and repeatability."},
    {"slug": "rc-unit-build-and-fix", "title": "Roller Coaster: Designing, Building and Troubleshooting",
     "summary": "The design process, materials and construction, the finish and stop, and fixing what goes wrong."},
    {"slug": "rc-unit-competition", "title": "Roller Coaster: Competition Day and the Build Log",
     "summary": "The eight minutes, the runs, what to record, and a data-analysis lab on a build log."},
]
LESSON_SEQ0, LESSON_SEQ_STEP = 210, 10
UNIT_SEQ0, UNIT_SEQ_STEP = 110, 10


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


def build_lesson(slug: str, *, write_figures: bool = True, media_dir=None) -> C.Lesson:
    module = lesson_modules()[slug]
    figs = C.Figures(slug, write=write_figures, media_dir=media_dir)
    lesson = module.build(figs)
    lesson.sequence = LESSON_SEQ0 + LESSON_SEQ_STEP * module.SEQ
    ids = [b["id"] for b in lesson.blocks if b["type"] == "checkpoint"]
    if len(ids) != len(set(ids)):
        raise ValueError(f"duplicate checkpoint id in {slug}")
    return lesson


def build_all(*, write_figures: bool = True, media_dir=None) -> list[C.Lesson]:
    mods = lesson_modules()
    lessons = [build_lesson(s, write_figures=write_figures, media_dir=media_dir) for s in mods]
    return sorted(lessons, key=lambda l: l.sequence)


# ----------------------------------------------------------------------------- validation
def visible_text(block: dict) -> str:
    parts: list[str] = []

    def walk(o):
        if isinstance(o, str):
            parts.append(o)
        elif isinstance(o, dict):
            for k, v in o.items():
                if k in {"spec", "id", "type", "url", "generated_by", "misconception_by_choice", "explanation",
                         "correct_index", "cognitive_level"}:
                    continue
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(block)
    return " ".join(parts)


def _label_in_text(rule_id: str, text: str) -> bool:
    parts = [p for p in rule_id.split(".") if p.isalnum()]
    base = ".".join(parts[:2]) if len(parts) >= 2 else parts[0]
    return re.search(r"(?<![0-9A-Za-z.])" + re.escape(base) + r"(?![0-9A-Za-z])", text) is not None


def validate_lesson(lesson: C.Lesson, *, check_files: bool = True) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    blocks = lesson.blocks
    if not blocks or blocks[0]["type"] != "opening":
        errors.append("first block must be the opening")
    if not blocks or blocks[-1]["type"] != "summary":
        errors.append("last block must be the summary")
    if not lesson.figures:
        errors.append("no figure")
    for fig in lesson.figures:
        if check_files and not (Path(C.MEDIA_DIR) / fig.filename).exists():
            errors.append(f"figure file missing: {fig.filename}")
        if len(fig.alt) < 40:
            errors.append(f"alt text too short for {fig.filename}")
        if not fig.note.strip() or not fig.label.strip():
            errors.append(f"figure {fig.filename} needs a label and a note")
    examples = [b for b in blocks if b["type"] == "worked_example"]
    if not examples:
        errors.append("no worked example")
    checks = [b for b in blocks if b["type"] == "checkpoint"]
    if not 5 <= len(checks) <= 9:
        errors.append(f"{len(checks)} checkpoints (need 5 to 9)")
    if sum(1 for c in checks if c["cognitive_level"] in {"application", "transfer"}) < 2:
        errors.append("need at least 2 application/transfer checkpoints")
    first_teach = next((i for i, b in enumerate(blocks) if b["type"] in {"property_cards", "steps"}), None)
    first_check = next((i for i, b in enumerate(blocks) if b["type"] == "checkpoint"), None)
    if first_teach is None:
        errors.append("no teaching block (cards/steps)")
    elif first_check is not None and first_check < first_teach:
        errors.append("a checkpoint comes before any teaching")
    for b in blocks:
        text = visible_text(b)
        if C.BANNED_STUDENT_TEXT.search(text) or re.search(r"\bnan\b|\binf\b|\bNone\b", text):
            errors.append(f"{b.get('id') or b['type']}: banned phrasing or a bad number")
        rules = (b.get("spec") or {}).get("rules") or []
        for rid in rules:
            if rid not in R.RULES:
                errors.append(f"{b.get('id') or b['type']}: unknown rule {rid}")
        if rules and b["type"] in {"opening", "property_cards", "steps", "worked_example"}:
            if not any(_label_in_text(r, text) for r in rules):
                errors.append(f"{b.get('id') or b['type']}: cites {rules} in spec but names none of them in the text")
    for c in checks:
        cid = c["id"]
        if len(c["choices"]) != 4 or len({C.norm_choice(x) for x in c["choices"]}) != 4:
            errors.append(f"{cid}: choices not four distinct strings")
        if not 0 <= c["correct_index"] < 4:
            errors.append(f"{cid}: bad correct_index")
        if len(c["question"]) < 25:
            errors.append(f"{cid}: stem too short to stand alone")
        wrong = [i for i in range(4) if i != c["correct_index"]]
        if set(c["misconception_by_choice"]) != {str(i) for i in wrong}:
            errors.append(f"{cid}: misconception_by_choice must cover exactly the 3 wrong choices")
        key = c["choices"][c["correct_index"]]
        if len(key) > 3 and C.norm_choice(key) in C.norm_choice(c["question"]):
            warnings.append(f"{cid}: the keyed text appears inside the stem")
        blob = " ".join([c["question"], *c["choices"], c["explanation"]])
        if C.BANNED_STUDENT_TEXT.search(blob) or re.search(r"\bnan\b|\binf\b|\bNone\b", blob):
            errors.append(f"{cid}: banned phrasing or a bad number")
        lens = sorted(len(c["choices"][i]) for i in wrong)
        if len(key) > 1.8 * max(lens[-1], 1) and len(key) > 40:
            warnings.append(f"{cid}: keyed choice is much longer than every distractor (a giveaway)")
        if not (c.get("spec") or {}).get("kind"):
            errors.append(f"{cid}: no computed kind recorded")
    return errors, warnings


# ----------------------------------------------------------------------------- course spec
def citations(lesson: C.Lesson) -> list[dict]:
    rules_sha = hashlib.sha256(R.RULES_FILE.read_bytes()).hexdigest()
    out = [{
        "title": "Science Olympiad 2027 Division B Rules Manual, Roller Coaster B (event section)",
        "publisher": "Science Olympiad, Inc.", "url": "https://www.soinc.org/roller-coaster-b",
        "kind": "official_rules", "path": "docs/season_2027/manual_scope/roller-coaster.md",
        "sha256": rules_sha, "source_passage_id": None}]
    if lesson.physics:
        out.append({
            "title": "Standard introductory mechanics (energy, rolling motion, circular motion, simple machines), computed by code",
            "publisher": "Science Olympiad platform; machine-authored, not yet read by a physics or engineering expert",
            "url": "", "kind": "standard_physics", "path": "app/services/rc_course/derive.py",
            "sha256": hashlib.sha256(Path(__file__).with_name("derive.py").read_bytes()).hexdigest(), "source_passage_id": None})
    return out


def course_rules_sha() -> str:
    return hashlib.sha256(R.RULES_FILE.read_bytes()).hexdigest()


def build_course(*, write_figures: bool = True, media_dir=None) -> dict:
    lessons = build_all(write_figures=write_figures, media_dir=media_dir)
    refusals = []
    spec_lessons = []
    for les in lessons:
        errors, warnings = validate_lesson(les, check_files=write_figures)
        if errors:
            raise ValueError(f"{les.slug}: " + "; ".join(errors))
        refusals.extend({"lesson": les.slug, "warning": w} for w in warnings)
        spec_lessons.append({
            "slug": les.slug, "title": les.title, "summary": les.summary, "estimated_minutes": les.minutes,
            "unit": les.unit, "sequence": les.sequence, "rules": les.rules, "blocks": les.blocks,
            "figures": [f.filename for f in les.figures], "citations": citations(les)})
    return {
        "version": C.COURSE_VERSION, "rules_sha256": course_rules_sha(),
        "units": [{**u, "sequence": UNIT_SEQ0 + UNIT_SEQ_STEP * i} for i, u in enumerate(UNITS)],
        "lessons": spec_lessons, "refusals": refusals}


def write_figure_manifest(lessons: list[C.Lesson], media_dir=None) -> dict:
    import json
    import matplotlib
    base = Path(media_dir or C.MEDIA_DIR)
    entries = []
    for les in lessons:
        for fig in les.figures:
            path = base / fig.filename
            data = path.read_bytes() if path.exists() else b""
            entries.append({
                "file": fig.filename, "lesson": les.slug, "name": fig.name, "generator": fig.generator,
                "alt": fig.alt, "label": fig.label, "note": fig.note, "license": C.FIG_LICENSE,
                "attribution": C.FIG_ATTRIBUTION, "origin": "self-drawn (matplotlib, computed from lesson data)",
                "sha256": hashlib.sha256(data).hexdigest() if data else None, "bytes": len(data)})
    entries.sort(key=lambda e: e["file"])
    manifest = {"course": "roller-coaster-b-2027 (rc-* lessons)", "tool": f"matplotlib {matplotlib.__version__}",
                "note": "Every figure here is drawn by app/services/rc_course from the data written in its lesson module. "
                        "No photograph, copied or traced image is used.",
                "figures": entries}
    base.mkdir(parents=True, exist_ok=True)
    (base / "manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n")
    return manifest
