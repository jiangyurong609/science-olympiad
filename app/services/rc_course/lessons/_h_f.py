"""Helpers local to the unit-4 lessons (fork F)."""
from __future__ import annotations

from app.services.rc_course import derive as D


def distract(key_text: str, cands: list[tuple[float, str]], fmt, n: int = 3) -> list[tuple[str, str]]:
    """First n candidate wrong values whose formatted text differs from the key and from each other."""
    seen = {key_text.strip().casefold()}
    out = []
    for v, m in cands:
        t = fmt(v)
        if t.strip().casefold() in seen:
            continue
        seen.add(t.strip().casefold())
        out.append((t, m))
        if len(out) == n:
            return out
    raise D.Refuse("not enough distinct wrong values")


def pct(x: float) -> str:
    return f"{x:.0f}%"
