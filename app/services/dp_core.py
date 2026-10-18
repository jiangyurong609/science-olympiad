"""Shared helpers for the ORIGINAL Dynamic Planet (Earth's Fresh Waters) practice tests.

Every key in these tests is computed from the raw data of a scenario by plain Python in the kind
modules (`dp_kinds_fig`, `dp_kinds_more`, `dp_kinds_calc`); nothing is asked of a model. A
scenario or an item that cannot be keyed cleanly (a tie, a value on a classification boundary, a
common-error distractor that lands inside the tolerance, two identical distractors) raises
`Refuse`; the assembler logs the reason into the committed spec and tries other data.

Conventions pinned in the stems so that a computed key is "the" answer: lag time is peak rainfall
to peak discharge; recurrence interval is (n + 1) / m with m = 1 the largest flow; hydraulic
gradient is the difference in HYDRAULIC HEAD divided by the straight-line distance; sinuosity is
channel length over straight-line valley length; storage change dS = P - ET - Q.
"""
from __future__ import annotations

import itertools
import math
import random

LETTERS = "ABCDEFGHIJ"
COMPASS8 = ["north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"]
FIGURE_PHRASE = "Use the figure below."


class Refuse(Exception):
    """The scenario or item cannot be keyed without a tie, a boundary case or an ambiguity."""


def fnum(v: float, d: int = 0) -> str:
    """Stable number text: fixed decimals, no negative zero."""
    s = f"{v:.{d}f}"
    return f"{0.0:.{d}f}" if float(s) == 0 else s


def safe_round(v: float, d: int) -> float:
    """Round, refusing a value so close to a rounding midpoint that students could land either way."""
    scaled = abs(v) * 10 ** d
    if abs((scaled - math.floor(scaled)) - 0.5) < 1e-6:
        raise Refuse(f"value {v!r} sits on a rounding midpoint at {d} decimals")
    return round(v, d)


def compass_of(bearing: float, margin: float = 8.0) -> str:
    """8-point compass word for a bearing (degrees clockwise from north); refuses near a boundary."""
    b = bearing % 360.0
    off = (b + 22.5) % 45.0
    if min(off, 45.0 - off) < margin:
        raise Refuse(f"bearing {b:.1f} deg is within {margin} deg of a compass-sector boundary")
    return COMPASS8[int(((b + 22.5) % 360.0) // 45.0)]


def opposite(word: str) -> str:
    return COMPASS8[(COMPASS8.index(word) + 4) % 8]


def turned(word: str, steps: int) -> str:
    return COMPASS8[(COMPASS8.index(word) + steps) % 8]


def set_variants(labels: list[str]) -> list[str]:
    """Every accepted way of writing an unordered set of labels (all orders; callers keep it <= 4)."""
    out: set[str] = set()
    for perm in itertools.permutations(labels):
        for sep in (", ", ",", " and ", " "):
            out.add(sep.join(perm))
        out.add("".join(perm))
    return sorted(out)


def order_variants(labels: list[str]) -> list[str]:
    out: set[str] = set()
    for sep in (" > ", ">", " ", ", ", ",", " then ", "-", " - ", ""):
        out.add(sep.join(labels))
    return sorted(out)


def _base(kind, topic, ask, stem, qtype, points, tier, key_value, key_text, needs_figure, rubric, why):
    return {
        "kind": kind, "topic": topic, "ask": ask, "stem": stem, "question_type": qtype,
        "choices": [], "correct_index": None, "answer": key_text, "accepted": [], "tolerance": 0.0,
        "points": float(points), "tier": tier, "key_value": key_value, "key_text": key_text,
        "error_values": [], "needs_figure": bool(needs_figure), "rubric": rubric, "explanation": why,
    }


def numeric_item(*, kind, topic, ask, stem, key, d, points, tier="medium", errors=(), needs_figure=True,
                 why="", rubric="Computed from the scenario data.", tol=None) -> dict:
    """A numeric item. `errors` are (value, label) results of the common wrong methods: each must
    fall OUTSIDE the tolerance or the item is refused (a wrong method would score as correct)."""
    answer = safe_round(key, d)
    if answer <= 0:
        # an iPhone decimal keypad has no minus sign, and zero is not a reading: ask for a size, not a signed value
        raise Refuse(f"{ask}: numeric key {answer} is not positive")
    tolerance = tol if tol is not None else 0.5 * 10 ** (-d) + 1e-9
    if tol is None and points >= 3:
        # multi-step items: allow for rounding an intermediate result (1 percent of the key, never less than half a unit)
        tolerance = max(tolerance, round(0.01 * answer, 6))
    for val, label in errors:
        if abs(val - answer) <= tolerance:
            raise Refuse(f"{ask}: the wrong method '{label}' gives {val:.4f}, inside the tolerance of {answer}")
    it = _base(kind, topic, ask, stem, "numeric", points, tier, key, fnum(answer, d), needs_figure, rubric, why)
    it["answer"] = answer
    it["tolerance"] = tolerance
    it["decimals"] = d
    it["error_values"] = [[round(v, 6), l] for v, l in errors]
    return it


def mc_item(*, kind, topic, ask, stem, key_text, key_value, wrong, rng, points=2.0, tier="medium",
            needs_figure=True, why="", rubric="Computed from the scenario data.", sort=None) -> dict:
    """Single choice. `wrong` = [(text, label)] in priority order (the common errors first); the
    first three distinct texts that differ from the key are used. Refuses if fewer than three."""
    seen = {str(key_text).strip().lower()}
    picked: list[tuple[str, str]] = []
    for text, label in wrong:
        t = str(text).strip()
        if t.lower() in seen:
            continue
        seen.add(t.lower())
        picked.append((t, label))
        if len(picked) == 3:
            break
    if len(picked) < 3:
        raise Refuse(f"{ask}: fewer than 3 distinct wrong choices")
    choices = [(str(key_text), "KEY")] + picked
    if sort:
        choices.sort(key=lambda c: sort(c[0]))
    else:
        rng.shuffle(choices)
    it = _base(kind, topic, ask, stem, "single_choice", points, tier, key_value, str(key_text), needs_figure, rubric, why)
    it["choices"] = [c[0] for c in choices]
    it["correct_index"] = [c[1] for c in choices].index("KEY")
    it["answer"] = str(key_text)
    it["error_values"] = [[t, l] for t, l in picked]
    return it


def set_item(*, kind, topic, ask, stem, labels, universe, points=3.0, tier="hard", needs_figure=True,
             why="", rubric="Computed from the scenario data.") -> dict:
    """'Select all that apply' as short answer: the key is the set of labels (any order accepted)."""
    labels = sorted(labels)
    if not 1 <= len(labels) <= 4:
        raise Refuse(f"{ask}: the key set has {len(labels)} members (1-4 supported)")
    if len(labels) == len(universe):
        raise Refuse(f"{ask}: every option is correct")
    text = ", ".join(labels)
    it = _base(kind, topic, ask, stem, "short_answer", points, tier, labels, text, needs_figure, rubric, why)
    it["accepted"] = set_variants(labels)
    it["universe"] = list(universe)
    return it


def explain_item(*, kind, topic, ask, stem, reference, rubric, numbers, points=3.0, tier="hard", needs_figure=True,
                 why="") -> dict:
    """Short answer graded against a rubric (LLM grader; its deterministic fallback is exact match on `reference`).
    `numbers` are the data-derived values the reference and the rubric must quote."""
    it = _base(kind, topic, ask, stem, "short_answer", points, tier, numbers, reference, needs_figure, rubric, why)
    it["accepted"] = [reference]
    it["key_numbers"] = list(numbers)
    it["explain"] = True
    return it


def word_item(*, kind, topic, ask, stem, key_text, key_value, accepted, points=2.0, tier="medium",
              needs_figure=True, why="", rubric="Computed from the scenario data.") -> dict:
    it = _base(kind, topic, ask, stem, "short_answer", points, tier, key_value, key_text, needs_figure, rubric, why)
    it["accepted"] = sorted(set(accepted) | {key_text})
    return it


def rng_for(*parts) -> random.Random:
    return random.Random(":".join(str(p) for p in parts))


def dist(a, b) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def all_distinct(values, min_gap: float) -> bool:
    s = sorted(values)
    return all(b - a >= min_gap for a, b in zip(s, s[1:]))
