"""Helpers for fork E (tuning lessons): checkpoint plumbing and a small segment-time model."""
from __future__ import annotations

import math

from app.services.rc_course import common as C
from app.services.rc_course import derive as D

STATE_STEP = {"Regional": 5, "State": 2, "National": 1}


def legal_targets(level: str) -> list[int]:
    """Target Times counted from 30 s in the stated step up to 60 s (rule 4.c)."""
    return list(range(30, 61, STATE_STEP[level]))


def pick(key, wrongs, fmt):
    seen = {fmt(key)}
    out = []
    for v, m in wrongs:
        t = fmt(v)
        if t in seen:
            continue
        seen.add(t)
        out.append((v, m))
    if len(out) < 3:
        raise D.Refuse("fewer than three distinct wrong values")
    return out[:3]


def num_cp(cid, heading, stem, key, wrongs, d, unit, expl, level, rng, kind, inputs, rules):
    D.safe_round(key, d)

    def fmt(v):
        return f"{v:.{d}f} {unit}".strip()
    return C.numeric_checkpoint(cid, heading, stem, key, pick(key, wrongs, fmt), fmt, expl, level, rng,
                                kind=kind, inputs=inputs, rules=rules)


def trough_accel(tan_theta: float, crr: float, k: float) -> float:
    return D.net_slope_accel(tan_theta, crr, k)


def trough_time(s_m: float, tan_theta: float, crr: float, k: float) -> float:
    """Time to cover s from rest on a slope of tan(theta) with hypothetical rolling-resistance Crr."""
    return D.slope_time(s_m, trough_accel(tan_theta, crr, k))
