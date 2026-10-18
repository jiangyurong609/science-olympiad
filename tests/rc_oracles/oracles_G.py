"""Oracles for fork G lessons (competition day, build log lab, capstone). Independent of app.services.rc_course.derive."""
from fractions import Fraction
import math

# ---- lesson rc-comp-day-timeline -------------------------------------------------------------
_RANK = {"impound": 1, "setup": 3, "go": 4, "timing": 5, "height": 6, "review": 7}


def order(i):
    ids = i["steps"]
    ranked = sorted(ids, key=lambda s: _RANK[s])
    return ranked[0] if i["ask"] == "first" else ranked[-1]


def practice_runs(i):
    """Simulate the clock: reserve the scorable runs, then add practice runs while they still fit."""
    per = i["target_s"] + i["overhead_s"]
    clock = i["setup_s"] + i["scorable"] * per
    n = 0
    while clock + per <= i["budget_s"]:
        clock += per
        n += 1
    return n


def clock_total(i):
    clock, n = i["setup_s"], 0
    while clock + i["per_run_s"] <= i["budget_s"]:
        clock += i["per_run_s"]
        n += 1
    return n


def begin_before_end(i):
    return "completes" if i["begin_s"] < i["budget_s"] else "late"


def tier(i):
    if not (i["roller_coaster_impounded"] and i["ball_impounded"]):
        return "Tier 3"
    return "Tier 2" if i["violation"] else "Tier 1"


ORACLES = {"G.order": order, "G.practice_runs": practice_runs, "G.clock_total": clock_total,
           "G.begin_before_end": begin_before_end, "G.tier": tier}


# ---- lesson rc-comp-run-strategy -------------------------------------------------------------
def _run_tenths(r):
    """Run Score in tenths of a point straight from rule 5.c-5.g with exact fractions."""
    size = (600 - r["h_t"]) + (300 - r["w_t"]) + (800 - r["l_t"])
    T = r["target_s"]
    full = r["run_cs"] // 100
    if r.get("finished", True):
        t_pts = sum(5 if s <= T else -5 for s in range(1, full + 1))
    else:
        t_pts = 0
    elev = 50 * len(set(r.get("elevators", [])))
    loop = 0 if r.get("loop_t") is None else 3 * (r["loop_t"] // 10)
    return size + 10 * (t_pts + elev + loop)


def adjust(i):
    # solve time(setting) = target on the line through (setting, run) with the given slope
    s = Fraction(str(i["setting_mm"]))
    slope = Fraction(str(i["slope_s_per_mm"]))
    run, tgt = Fraction(str(i["run_s"])), Fraction(str(i["target_s"]))
    x = s + (tgt - run) / slope
    return round(float(x), 2)


def rerun_gain(i):
    outs = i["outcomes"]
    total = sum(max(i["s1"], o) for o in outs)
    return float(Fraction(total, len(outs)) - i["s1"])


def final_score(i):
    return max(_run_tenths(r) for r in i["runs"]) / 10


def run_score(i):
    return _run_tenths(i["run"]) / 10


ORACLES.update({"G.adjust": adjust, "G.rerun_gain": rerun_gain, "G.final_score": final_score, "G.run_score": run_score})


# ---- lesson rc-lab-build-log-analysis --------------------------------------------------------
def _F(x):
    return Fraction(str(x))


def _mean(xs):
    return sum((_F(x) for x in xs), Fraction(0)) / len(xs)


def _sd(xs):
    m = _mean(xs)
    var = sum(((_F(x) - m) ** 2 for x in xs), Fraction(0)) / (len(xs) - 1)
    return math.sqrt(var)


def _normal_eq(pts):
    """Least squares by the normal equations n*b + a*Sx = Sy etc., solved with exact fractions (Cramer's rule)."""
    n = len(pts)
    sx = sum(_F(p[0]) for p in pts)
    sy = sum(_F(p[1]) for p in pts)
    sxx = sum(_F(p[0]) ** 2 for p in pts)
    sxy = sum(_F(p[0]) * _F(p[1]) for p in pts)
    det = n * sxx - sx * sx
    slope = (n * sxy - sx * sy) / det
    icpt = (sy * sxx - sx * sxy) / det
    return slope, icpt


def g_mean(i):
    return round(float(_mean(i["times"])), i["d"])


def g_sd(i):
    return round(_sd(i["times"]), i["d"])


def g_slope(i):
    return round(float(_normal_eq(i["pts"])[0]), i["d"])


def g_predict(i):
    s, a = _normal_eq(i["pts"])
    return round(float((_F(i["target"]) - a) / s), i["d"])


def g_largest_residual(i):
    s, a = _normal_eq([(r[1], r[2]) for r in i["runs"]])
    return max(i["runs"], key=lambda r: abs(_F(r[2]) - (a + s * _F(r[1]))))[0]


def g_outlier(i):
    flagged = []
    groups = {}
    for r in i["runs"]:
        groups.setdefault(r[1], []).append(r)
    for grp in groups.values():
        if len(grp) < 4:
            continue
        for r in grp:
            rest = [x[2] for x in grp if x[0] != r[0]]
            if abs(float(_F(r[2]) - _mean(rest))) > 2 * _sd(rest):
                flagged.append(r[0])
    assert len(flagged) == 1
    return flagged[0]


def g_compare_sd(i):
    return "A" if _sd(i["a"]) < _sd(i["b"]) else "B"


ORACLES.update({"G.mean": g_mean, "G.sd": g_sd, "G.slope": g_slope, "G.predict_setting": g_predict,
                "G.largest_residual": g_largest_residual, "G.outlier_run": g_outlier, "G.compare_sd": g_compare_sd})


# ---- lesson rc-capstone-design-review --------------------------------------------------------
def size_score(i):
    return ((600 - i["h_t"]) + (300 - i["w_t"]) + (800 - i["l_t"])) / 10


def _min_drop_search(R, r, k):
    """Bisection on the release drop H (cm): the ball stays on at the top iff N = m v^2/Rc - m g >= 0 there."""
    g, rc = 980.0, R - r

    def ok(h):
        v2 = 2 * g * (h - 2 * rc) / (1 + k)      # energy balance with spin: g(h-2rc) = (1+k) v^2 / 2
        return h > 2 * rc and v2 / rc >= g
    lo, hi = 0.0, 1000.0
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if ok(mid) else (mid, hi)
    return hi


def min_drop(i):
    return round(_min_drop_search(i["R_cm"], i["r_cm"], i["k"]), 2)


def loop_completes(i):
    return "yes" if i["drop_cm"] >= _min_drop_search(i["R_cm"], i["r_cm"], i["k"]) else "no"


def interp(i):
    pts = sorted((_F(a), _F(b)) for a, b in i["pts"])
    t = _F(i["target"])
    for (x0, t0), (x1, t1) in zip(pts, pts[1:]):
        if min(t0, t1) < t < max(t0, t1):
            # solve x so that the line through the two runs passes through (x, t)
            return round(float(x0 + (x1 - x0) * (t - t0) / (t1 - t0)), 2)
    raise AssertionError("no bracket")


def best_option(i):
    scores = {k: _run_tenths({**i["base"], **o}) for k, o in i["options"].items()}
    top = sorted(scores.values(), reverse=True)
    assert top[0] > top[1]
    return max(scores, key=scores.get)


def violations(i):
    d = i["design"]
    out = set()
    if d.get("h_cm", 0) > 60 or d.get("w_cm", 0) > 30 or d.get("l_cm", 0) > 80:
        out.add("3.b")
    for key, rule in (("magnets", "3.i"), ("electrical", "3.i"), ("electronic", "3.i")):
        if d.get(key):
            out.add(rule)
    if d.get("stop_mechanism") is False:
        out.add("3.h")
    if d.get("start_lines", 1) != 1 or d.get("finish_lines", 1) != 1:
        out.add("3.f")
    return sorted(out)


ORACLES.update({"G.size_score": size_score, "G.min_drop": min_drop, "G.loop_completes": loop_completes, "G.interp": interp,
                "G.best_option": best_option, "G.violations": violations})
