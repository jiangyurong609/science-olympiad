"""Oracles for fork E (tuning lessons). Independent of app.services.rc_course: simulations, bisection, exact fractions."""
from __future__ import annotations

import math
from fractions import Fraction

G = 9.8


# ---------------------------------------------------------------- shared simulation helpers
def sim_time(s, accel, v0=0.0, dt=0.01):
    """Step a constant-acceleration run forward in dt steps (exact kinematics per step) until s metres are covered."""
    x, v, t = 0.0, v0, 0.0
    while True:
        dx = v * dt + 0.5 * accel * dt * dt
        if x + dx >= s:
            # solve the partial step 0.5 a u^2 + v u = s - x
            rem = s - x
            u = (-v + math.sqrt(v * v + 2 * accel * rem)) / accel
            return t + u
        x += dx
        v += accel * dt
        t += dt
        if t > 5000:
            raise ValueError("never arrives")


def rolling_accel(sin_t, k, crr=0.0, cos_t=None):
    """Newton-Euler: m a = m g sin - f - Crr m g cos ; static friction f = k m a. Solved by fixed-point iteration."""
    cos_t = math.sqrt(1 - sin_t * sin_t) if cos_t is None else cos_t
    a = 0.0
    for _ in range(400):
        a = G * sin_t - crr * G * cos_t - k * a
    return a


def slope_rise(i):
    s, T, k = i["s_m"], i["T_s"], i["k"]
    lo, hi = 0.0, 0.5 * s
    for _ in range(80):
        mid = (lo + hi) / 2
        t = sim_time(s, rolling_accel(mid / s, k), dt=0.05)
        if t > T:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2 * 1e6


def slope_time(i):
    sin_t = math.sin(math.radians(i["deg"]))
    return sim_time(i["s_m"], rolling_accel(sin_t, i["k"]), dt=0.005)


def composite(i):
    return float(sum(Fraction(str(l)) / Fraction(str(v)) for l, v in i["segments"]))


def avg_speed(i):
    return float(Fraction(i["L_cm"]) / Fraction(i["T_s"]))


def path_len(i):
    pieces = []
    for p in range(i["n"]):
        pieces.append(i["pass_cm"])
        if p < i["n"] - 1:
            pieces.append(i["turn_cm"])
    return sum(pieces)


def in_range(i):
    hits = [t for t in i["candidates"] if i["vmin"] <= i["L_cm"] / t <= i["vmax"]]
    assert len(hits) == 1
    return hits[0]


def count_targets(i):
    step = {"Regional": 5, "State": 2, "National": 1}[i["level"]]
    n = 0
    t = 30
    while t <= 60:
        if i["lo"] <= t <= i["hi"]:
            n += 1
        t += step
    return n


def size_cost(i):
    def size(h, w, l):
        return Fraction(600 - h + 300 - w + 800 - l, 10)
    return int(size(*i["base"]) - size(*i["new"]))


# ---------------------------------------------------------------- lesson 20 (trough model)
def trough_sim(s, tan, crr, k):
    root = math.sqrt(1 + tan * tan)
    return sim_time(s, rolling_accel(tan / root, k, crr, 1 / root), dt=0.05)


def rail_k(r, d):
    h = math.sqrt(r * r - (d / 2) ** 2)  # centre height above the line joining the two contact points
    return 0.4 * (r / h) ** 2


def level_dt(i):
    a = trough_sim(i["s_m"], i["rise_mm"] / 600, i["crr"], i["k"])
    b = trough_sim(i["s_m"], (i["rise_mm"] + i["step_mm"]) / 600, i["crr"], i["k"])
    return a - b


def fine_setting(i):
    need = i["target_s"] - i["fast_s"] - i["n_pass"] * i["pass_s"]
    lo, hi = 6.2, 7.6
    for _ in range(50):
        mid = (lo + hi) / 2
        if trough_sim(i["s_m"], mid / 600, i["crr"], i["k"]) > need:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def finest_knob(i):
    s, crr, k = i["s_m"], i["crr"], i["k"]
    mags = {
        "leveling": abs(trough_sim(s, i["level_rise"] / 600, crr, k) - trough_sim(s, (i["level_rise"] + i["level_step"]) / 600, crr, k)),
        "rails": abs(trough_sim(s, 0.02, crr, rail_k(i["rail_r_cm"], i["rail_d_cm"] + i["rail_step_cm"])) - trough_sim(s, 0.02, crr, rail_k(i["rail_r_cm"], i["rail_d_cm"]))),
        "patch": abs(trough_sim(s, i["patch_rise"] / 600, crr + i["patch_step"], k) - trough_sim(s, i["patch_rise"] / 600, crr, k)),
        "pass": i["pass_s"],
    }
    names = {"leveling": "Leveling screw, 0.01 mm per step", "rails": "Rail spacing, 0.1 cm per step",
             "patch": "Rougher patch, Crr 0.001 per step", "pass": "Adding one switchback pass"}
    return names[min(mags, key=mags.get)]


def coverage(i):
    times = [trough_sim(i["s_m"], (i["r_lo"] + i["step"] * j) / 600, i["crr"], i["k"]) for j in range(i["steps"] + 1)]
    step = 2
    n = 0
    for target in range(30, 61, step):
        reachable = any(abs(i["fast_s"] + p * i["pass_s"] + x - target) <= i["tol"] for p in i["coarse"] for x in times)
        n += reachable
    return n


def ball_swap(i):
    # pick any track: driving acceleration g_eff = a (1 + k) is the same for both balls
    a0 = 0.02
    s = 0.5 * a0 * i["t0"] ** 2
    g_eff = a0 * (1 + i["k_from"])
    return sim_time(s, g_eff / (1 + i["k_to"]), dt=0.05)


def ball_dir(i):
    g_eff = 0.1 * 1.4
    best = max(i["swaps"], key=lambda sw: sim_time(1.0, g_eff / (1 + sw[1]), dt=0.05) / sim_time(1.0, g_eff / (1 + sw[0]), dt=0.05))
    return best[2]


def rail_time(i):
    return trough_sim(i["s_m"], i["tan"], i["crr"], rail_k(i["r_cm"], i["d_cm"]))


ORACLES = {
    "E.level_dt": level_dt, "E.fine_setting": fine_setting, "E.finest_knob": finest_knob, "E.coverage": coverage,
    "E.ball_swap": ball_swap, "E.ball_dir": ball_dir, "E.rail_time": rail_time,
    "E.slope_rise": slope_rise, "E.slope_time": slope_time, "E.composite": composite, "E.avg_speed": avg_speed,
    "E.path_len": path_len, "E.in_range": in_range, "E.count_targets": count_targets, "E.size_cost": size_cost,
}


# ---------------------------------------------------------------- lesson 21 (calibration)
def _f(points, x):
    pts = sorted((float(a), float(b)) for a, b in points)
    for (x0, t0), (x1, t1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            return t0 + (t1 - t0) * (x - x0) / (x1 - x0)
    raise ValueError("outside")


def interp(i):
    pts = sorted((float(a), float(b)) for a, b in i["points"])
    lo, hi = pts[0][0], pts[-1][0]
    inc = pts[-1][1] > pts[0][1]
    for _ in range(100):
        mid = (lo + hi) / 2
        above = _f(pts, mid) > i["target"]
        if above == inc:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def predict(i):
    return _f(i["points"], i["setting"])


def usable(i):
    ok = []
    for name, pts in i["tables"].items():
        xs = [p[0] for p in pts]
        ts = [p[1] for p in sorted(pts)]
        distinct = len(set(xs)) == len(xs)
        falling = all(ts[j + 1] < ts[j] for j in range(len(ts) - 1))
        brackets = min(ts) < i["target"] < max(ts)
        if distinct and falling and brackets:
            ok.append(name)
    assert len(ok) == 1
    return ok[0]


def adjust(i):
    return float(Fraction(str(i["target"])) - Fraction(str(i["measured"]))) / i["slope"]


def in_range_cal(i):
    ok = [c for c in i["candidates"] if min(i["times"]) < c < max(i["times"])]
    assert len(ok) == 1
    return ok[0]


def extrap(i):
    (x0, t0), (x1, t1) = [(float(a), float(b)) for a, b in sorted(i["points"])[:2]]
    x = x0 + (i["target"] - t0) / ((t1 - t0) / (x1 - x0))
    return abs(i["fixed_s"] + trough_sim(i["s_m"], x / 600, i["crr"], i["k"]) - i["target"])


ORACLES.update({"E.interp": interp, "E.predict": predict, "E.usable": usable, "E.adjust": adjust,
                "E.in_range_cal": in_range_cal, "E.extrap": extrap})


# ---------------------------------------------------------------- lesson 22 (repeatability)
def _score(cs, T):
    """Rule 5.e by walking the whole seconds completed: +5 up to the target, -5 for each beyond it."""
    total = 0
    for sec in range(1, cs // 100 + 1):
        total += 5 if sec <= T else -5
    return total


def _mean(xs):
    return sum(Fraction(x) for x in xs) / len(xs)


def r_mean(i):
    return float(_mean(i["runs_cs"])) / 100


def r_sd(i):
    xs = [Fraction(x, 100) for x in i["runs_cs"]]
    m = sum(xs) / len(xs)
    var = sum((x - m) ** 2 for x in xs) / (len(xs) - 1)
    return math.sqrt(float(var))


def r_median3(i):
    a, b, c = i["timers_cs"]
    return (a + b + c - min(a, b, c) - max(a, b, c)) / 100


def r_exp_score(i):
    return float(sum(Fraction(_score(x, i["target_s"])) for x in i["runs_cs"]) / len(i["runs_cs"]))


def _mean_at(T, aim, offs):
    cs = [round((aim + o) * 100) for o in offs]
    return sum(_score(x, T) for x in cs) / len(cs)


def r_best_aim(i):
    best = max(i["aims"], key=lambda a: _mean_at(i["target_s"], i["target_s"] + a[0], i["offsets"]))
    vals = sorted(_mean_at(i["target_s"], i["target_s"] + a[0], i["offsets"]) for a in i["aims"])
    assert vals[-1] > vals[-2]
    return best[1]


def r_count_best(i):
    return sum(1 for x in i["runs_cs"] if i["target_s"] <= x / 100 < i["target_s"] + 1)


def r_loss(i):
    return 5 * i["target_s"] - _mean_at(i["target_s"], i["aim_s"], i["offsets"])


ORACLES.update({"E.mean": r_mean, "E.sd": r_sd, "E.median3": r_median3, "E.exp_score": r_exp_score, "E.best_aim": r_best_aim,
                "E.count_best": r_count_best, "E.loss": r_loss})


def extrap_setting(i):
    (x0, t0), (x1, t1) = [(float(a), float(b)) for a, b in sorted(i["points"])[-2:]]
    return x1 + (i["target"] - t1) * (x1 - x0) / (t1 - t0)


ORACLES["E.extrap_setting"] = extrap_setting
