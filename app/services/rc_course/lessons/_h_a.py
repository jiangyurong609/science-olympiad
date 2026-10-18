"""Helpers shared by fork A's unit-0 lessons (not a lesson: no SLUG)."""
from __future__ import annotations

from app.services.rc_course import derive as D


def run_dict(r: D.Run) -> dict:
    return {"h_t": r.h_t, "w_t": r.w_t, "l_t": r.l_t, "run_cs": r.run_cs, "target_s": r.target_s,
            "finished": r.finished, "elevators": list(r.elevators), "loop_t": r.loop_t}


def run_from(d: dict) -> D.Run:
    return D.Run(d["h_t"], d["w_t"], d["l_t"], d["run_cs"], d["target_s"], d["finished"],
                 tuple(d["elevators"]), d["loop_t"])


def pts_t(t: int) -> str:
    return f"{D.fmt_tenths(t)} points"


def pts(n) -> str:
    return f"{n} points" if n != 1 else "1 point"


def comps(r: D.Run) -> dict:
    """Components in tenths of a point."""
    return {"size": r.size_t(), "time": 10 * r.time_pts(), "elevator": 10 * D.elevator_score(r.elevators),
            "loop": 10 * D.loop_score(r.loop_t)}


def pick_wrong(key, cands, n=3):
    out, seen = [], {key}
    for v, m in cands:
        if v in seen or v <= 0:
            continue
        seen.add(v)
        out.append((v, m))
        if len(out) == n:
            return out
    raise D.Refuse("not enough distinct positive distractors")


def wrong_run_scores(r: D.Run) -> list:
    c = comps(r)
    total = r.score_t()
    out = [(total - c["size"], "Leaves the Size Score out of the sum (rule 5.c adds all four parts)."),
           (total - c["time"], "Leaves the Time Score out of the sum (rule 5.c adds all four parts).")]
    if c["elevator"]:
        out.append((total - c["elevator"], "Leaves the Elevator Score out of the sum."))
        out.append((total + c["elevator"], "Counts the Elevator points twice."))
    if r.loop_t is not None and r.loop_t % 10:
        out.append((total - c["loop"] + 3 * r.loop_t, "Counts 3 points for every centimeter including the part of a centimeter; rule 5.g counts whole centimeters only."))
    out.append((total - c["size"] + r.h_t + r.w_t + r.l_t, "Adds the three dimensions instead of subtracting each from its limit."))
    if not r.finished:
        out.append((total + 10 * D.time_score(r.run_cs, r.target_s, True),
                    "Keeps a Time Score even though the ball never crossed the Finish Line (rule 4.k)."))
    out.append((total - c["loop"] if c["loop"] else total + 300, "Drops the Loop Score." if c["loop"] else "Adds Loop points that were never earned."))
    return out
