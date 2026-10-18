"""Oracles for rc-score-time, written straight from rules 4.j and 5.e with exact arithmetic."""
from fractions import Fraction


def _time_score(run_cs, target):
    # rule 5.e: walk through each full second the run completed, +5 up to the target, -5 beyond it
    full = Fraction(run_cs, 100).__floor__()
    total = 0
    for sec in range(1, full + 1):
        total += 5 if sec <= target else -5
    return total


def time_score(i):
    return _time_score(i["run_cs"], i["target_s"])


def time_compare(i):
    a, b = _time_score(i["a_cs"], i["target_s"]), _time_score(i["b_cs"], i["target_s"])
    assert a != b
    return "A" if a > b else "B"


def time_max(i):
    return max(_time_score(cs, i["target_s"]) for cs in range(1, 2 * i["target_s"] * 100, 7))


def _first_ending(i):
    T = i["target_s"]
    events = []
    if i.get("finish_s") is not None:
        events.append((Fraction(str(i["finish_s"])), "finish"))
    events.append((Fraction(2 * T), "twice_target"))
    if i.get("exit_s") is not None:
        events.append((Fraction(str(i["exit_s"])), "left_device"))
    if i.get("stall_from_s") is not None and Fraction(str(i["stall_for_s"])) > 3:
        events.append((Fraction(str(i["stall_from_s"])) + 3, "stopped"))
    assert len({e[0] for e in events}) == len(events), "tie between two timing ends"
    return min(events)[1]


def timing_end(i, answer):
    """The checkpoints record the ending event (a string); the worked example records the Time Score (0 unless finished)."""
    reason = _first_ending(i)
    if isinstance(answer, str):
        return reason
    return 0 if reason != "finish" else None


ORACLES = {"time_score": time_score, "time_compare": time_compare, "time_max": time_max, "timing_end": timing_end}
