"""Helpers local to the unit 2 (physics) lessons written by fork C."""
from __future__ import annotations

from app.services.rc_course import common as C
from app.services.rc_course import derive as D


def g(x: float) -> str:
    """Minimal number text for stems: 30 -> '30', 2.5 -> '2.5'."""
    return f"{x:g}"


def num_cp(b, cid, heading, stem, key, wrongs, d, unit, expl, level, kind, inputs, rules=None, answer=None):
    """Numeric four-choice checkpoint. Wrong values are (value, misconception); the first three whose text differs
    from the key and from each other are used, else Refuse."""
    D.safe_round(key, d)
    fmt = lambda v: f"{v:.{d}f} {unit}".strip()  # noqa: E731
    seen = {fmt(key)}
    picked = []
    for v, m in wrongs:
        t = fmt(v)
        if t not in seen and v > 0:
            seen.add(t)
            picked.append((v, m))
    if len(picked) < 3:
        raise D.Refuse(f"{cid}: fewer than 3 distinct wrong values")
    return C.checkpoint(cid, heading, stem, fmt(key), [(fmt(v), m) for v, m in picked[:3]], expl, level,
                        b.rng_for(cid), kind=kind, inputs=inputs, answer=key if answer is None else answer,
                        rules=rules)


def choice_cp(b, cid, heading, stem, correct, wrong, expl, level, kind, inputs, answer, rules=None):
    return C.checkpoint(cid, heading, stem, correct, wrong, expl, level, b.rng_for(cid), kind=kind, inputs=inputs,
                        answer=answer, rules=rules)
