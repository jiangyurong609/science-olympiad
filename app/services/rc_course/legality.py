"""A device-legality checker built only from the 'must' sentences of rules 2, 3 and 6.

`violations(design)` returns the sorted rule ids a device breaks (construction or competition violations, a Tier 2 run
under 5.h.ii). `loop_counts` / `elevator_counts` say whether a Loop or Elevator can earn points, which is a different
question: the manual says a Loop must be labelled "for the Loop to count for points" (3.k.iv) and an Elevator must
lift at least 10 cm, so a missing label costs the points, not the run's tier. Where the manual leaves a reading open
(how the IMA is checked, 3.j.i) the checker does not decide it.

A design is a plain dict; absent keys mean "fine". Lengths are in cm.
"""
from __future__ import annotations

ENVELOPE_CM = {"h_cm": 60.0, "w_cm": 30.0, "l_cm": 80.0}


def violations(d: dict) -> list[str]:
    out: set[str] = set()
    if any(float(d.get(k, 0)) > lim for k, lim in ENVELOPE_CM.items()):
        out.add("3.b")
    if float(d.get("ball_diameter_cm", 1.0)) < 1.0 or d.get("ball_hidden", False):
        out.add("3.c")
    if d.get("release") not in (None, "pencil"):
        out.add("3.d")
    if d.get("participant_push", False):
        out.add("3.e")
    if d.get("stored_energy", False):
        out.add("3.e.stored")
    if (d.get("start_lines", 1) != 1 or d.get("finish_lines", 1) != 1 or not d.get("lines_labeled", True)
            or not d.get("lines_perpendicular", True)):
        out.add("3.f")
    if d.get("lines_moved_after_impound", False):
        out.add("3.g")
    if not d.get("stop_mechanism", True):
        out.add("3.h")
    if d.get("magnets", False) or d.get("electrical", False) or d.get("electronic", False):
        out.add("3.i")
    if d.get("track_enclosed", False) and not d.get("enclosed_track_clear", True):
        out.add("6.g")
    if not d.get("eye_protection", True):
        out.add("2.c")
    types = {e["type"] for e in d.get("elevators", [])}
    if len(types) > 2 or not types <= {1, 2}:
        out.add("3.j")
    return sorted(out)


def loop_counts(loop: dict | None) -> tuple[bool, list[str]]:
    """Can this Loop earn points? Reasons are the rule ids it fails (3.k.ii, 3.k.iv, 3.k.v, 3.k.vi)."""
    if not loop:
        return False, ["none"]
    why = []
    if loop.get("enclosed", False):
        why.append("3.k.ii")
    if not loop.get("height_labeled", True):
        why.append("3.k.iv")
    if not loop.get("poi_touching", True) or not loop.get("poi_labeled", True):
        why.append("3.k.v")
    if not loop.get("ball_completes", True) or loop.get("ball_leaves_track", False) or loop.get("supported_at_top", False):
        why.append("3.k.vi")
    return not why, why


def elevator_counts(e: dict) -> tuple[bool, list[str]]:
    """Can this Elevator earn points (5.f)? Fails: unlabeled (3.j), lift under 10 cm (3.j.i), or the ball does not
    reach the top track and keep travelling (5.f)."""
    why = []
    if not e.get("labeled", True):
        why.append("3.j")
    if float(e.get("lift_cm", 10.0)) < 10.0:
        why.append("3.j.i")
    if not e.get("ball_continues", True):
        why.append("5.f")
    return not why, why
