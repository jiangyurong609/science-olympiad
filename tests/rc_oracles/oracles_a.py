"""Oracles for fork A (unit 0). Written from the rule text with exact fractions; no import of the production derive module."""
from fractions import Fraction as F


def _full_seconds(cs):
    return cs // 100


def _time(run, finished=None):
    if not run["finished"]:
        return 0
    total = 0
    for sec in range(1, _full_seconds(run["run_cs"]) + 1):
        total += 5 if sec <= run["target_s"] else -5
    return total


def _size(run):
    h, w, l = (F(run[k], 10) for k in ("h_t", "w_t", "l_t"))
    return (60 - h) + (30 - w) + (80 - l)


def _elev(types):
    return 50 * len(set(types))


def _loop(loop_t):
    return 0 if loop_t is None else 3 * (F(loop_t, 10).__floor__())


def _score(run):
    return _size(run) + _time(run) + _elev(run["elevators"]) + _loop(run["loop_t"])


def run_score(i):
    return int(_score(i) * 10)


def run_score_keepers(i):
    k = sorted(i["keepers_cs"])
    run = dict(i)
    run["run_cs"] = k[len(k) // 2]
    return int(_score(run) * 10)


def final_score(i):
    return max(int(_score(r) * 10) for r in i["runs"])


def better_run(i):
    a, b = (_score(r) for r in i["runs"])
    assert a != b
    return "Run 1" if a > b else "Run 2"


def size_score(i):
    return int(_size(i) * 10)


def size_compare(i):
    a = {"h_t": i["a"][0], "w_t": i["a"][1], "l_t": i["a"][2]}
    b = {"h_t": i["b"][0], "w_t": i["b"][1], "l_t": i["b"][2]}
    assert _size(a) != _size(b)
    return "A" if _size(a) > _size(b) else "B"


def trim_gain(i):
    base = {"h_t": i["h_t"], "w_t": i["w_t"], "l_t": i["l_t"]}
    less = dict(base, l_t=i["l_t"] - i["trim_t"])
    return int((_size(less) - _size(base)) * 10)


def per_cm(i):
    base = {"h_t": 400, "w_t": 200, "l_t": 500}
    return int(_size(dict(base, w_t=190)) - _size(base))


def loop_score(i):
    return int(_loop(i["loop_t"]))


def _elev_counts(e):
    return bool(e.get("labeled", True)) and e.get("lift_cm", 10) >= 10 and bool(e.get("ball_continues", True))


def elevator_total(i):
    types = {e["type"] for e in i["elevators"] if _elev_counts(e)}
    return 50 * len(types)


def counts(i):
    it = i["item"]
    if i["what"] == "loop":
        order = [("3.k.ii", it.get("enclosed", False)), ("3.k.iv", not it.get("height_labeled", True)),
                 ("3.k.v", not it.get("poi_touching", True) or not it.get("poi_labeled", True)),
                 ("3.k.vi", it.get("ball_leaves_track", False) or it.get("supported_at_top", False) or not it.get("ball_completes", True))]
    else:
        order = [("3.j", not it.get("labeled", True)), ("3.j.i", it.get("lift_cm", 10) < 10), ("5.f", not it.get("ball_continues", True))]
    bad = [r for r, f in order if f]
    assert len(bad) == 1
    return bad[0]


def elev_loop_total(i):
    return elevator_total(i) + int(_loop(i["loop_t"]))


def partial(i):
    total = 0
    done = {}
    for typ, t in i["elevators_done"]:
        if t < i["stop_s"]:
            done[typ] = 1
    total += 50 * len(done)
    if i["loop_done_s"] < i["stop_s"]:
        total += int(_loop(i["loop_t"]))
    return total


def net_loop(i):
    return int(_loop(i["loop_t"]) * 10 - i["added_t"])


def net_elevator(i):
    return 500 - i["added_t"]


def _value_t(o):
    return {"trim": lambda: o["cm_t"], "seconds": lambda: 50 * o["n"], "loop_cm": lambda: 30 * o["n"],
            "elevator": lambda: 500 * o["n"]}[o["kind"]]()


def worth_more(i):
    vals = [(_value_t(o), o["label"]) for o in i["options"]]
    top = max(vals)
    assert [v for v, _ in vals].count(top[0]) == 1
    return top[1]


def tiebreak(i):
    a, b = i["a"], i["b"]
    assert _score(a) == _score(b)
    ta = (_loop(a["loop_t"]), _size(a), _time(a), a["run_cs"])
    tb = (_loop(b["loop_t"]), _size(b), _time(b), b["run_cs"])
    assert ta != tb
    return "A" if ta > tb else "B"


def tier(i):
    d = i["design"]
    if not i["impounded"]:
        return "Tier 3"
    broken = (d.get("h_cm", 0) > 60 or d.get("w_cm", 0) > 30 or d.get("l_cm", 0) > 80 or d.get("stored_energy", False)
              or d.get("magnets", False) or d.get("electronic", False) or d.get("electrical", False)
              or not d.get("stop_mechanism", True) or d.get("participant_push", False) or not d.get("eye_protection", True))
    return "Tier 2" if broken else "Tier 1"


def regional_targets(i):
    return sum(1 for t in range(i["lo"], i["hi"] + 1) if (t - i["lo"]) % i["step"] == 0)


def component(i):
    real = {"Size Score", "Time Score", "Elevator Score", "Loop Score"}
    (hit,) = [o for o in i["options"] if o in real]
    return hit


def zero_unfinished(i):
    run = dict(i)
    fin = dict(i, finished=True)
    parts = {"Size Score": (_size(run), _size(fin)), "Time Score": (_time(run), _time(fin)),
             "Elevator Score": (_elev(run["elevators"]),) * 2, "Loop Score": (_loop(run["loop_t"]),) * 2}
    (z,) = [k for k, (u, f) in parts.items() if u == 0 and f != 0]
    return z


ORACLES = {"A.run_score": run_score, "A.run_score_keepers": run_score_keepers, "A.final_score": final_score,
           "A.better_run": better_run, "A.size_score": size_score, "A.size_compare": size_compare,
           "A.trim_gain": trim_gain, "A.per_cm": per_cm, "A.loop_score": loop_score, "A.elevator_total": elevator_total,
           "A.counts": counts, "A.elev_loop_total": elev_loop_total, "A.partial": partial, "A.net_loop": net_loop,
           "A.net_elevator": net_elevator, "A.worth_more": worth_more, "A.tiebreak": tiebreak, "A.tier": tier,
           "A.regional_targets": regional_targets, "A.component": component, "A.zero_unfinished": zero_unfinished}
