"""Helpers for fork D lessons (loops, forces, simple machines, Elevator design)."""
from __future__ import annotations

import math

from app.services.rc_course import common as C
from app.services.rc_course import derive as D


def numcp(cid, heading, stem, key, cands, d, unit, explanation, level, rng, *, kind, inputs, rules):
    """Numeric checkpoint: key rounded to d decimals, up to three distinct computed wrong-method values."""
    key_r = D.safe_round(key, d)

    def fmt(v):
        return f"{v:.{d}f} {unit}".strip()
    seen = {fmt(key_r)}
    picked = []
    for v, m in cands:
        if v is None or not math.isfinite(v) or v <= 0:
            continue
        t = fmt(v)
        if t in seen:
            continue
        seen.add(t)
        picked.append((v, m))
    if len(picked) < 3:
        raise D.Refuse(f"{cid}: fewer than 3 distinct wrong values")
    inputs = {**inputs, "d": d}
    return C.numeric_checkpoint(cid, heading, stem, key_r, picked[:3], fmt, explanation, level, rng,
                                kind=kind, inputs=inputs, rules=rules)


def normal_g(drop_m: float, rc_m: float, k: float, phi_deg: float) -> float:
    """N / (m g) at angle phi from the loop bottom (0 = bottom, 180 = top), release `drop_m` above the bottom level."""
    phi = math.radians(phi_deg)
    v2 = 2.0 * D.G * (drop_m - rc_m * (1.0 - math.cos(phi))) / (1.0 + k)
    return v2 / (D.G * rc_m) + math.cos(phi)
