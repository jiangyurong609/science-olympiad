"""Independent oracles for the unit-4 lessons (rc-design-process, rc-build-materials-techniques,
rc-build-stop-and-finish, rc-troubleshooting). Different methods from derive.py: outcome enumeration, bisection,
energy balance, exact fractions, numerical integration."""
import math
from fractions import Fraction

g = 9.8


def F_ev(i):
    # two outcomes: works (probability p): +gain - cost; fails: -cost
    p = Fraction(str(i["p"]))
    return float(p * (Fraction(i["gain"]) - Fraction(i["cost"])) + (1 - p) * (-Fraction(i["cost"])))


def F_best_feature(i):
    best, name = None, None
    for n, gain, p, cost in i["features"]:
        v = F_ev({"gain": gain, "p": p, "cost": cost})
        if best is None or v > best:
            best, name = v, n
    return name


def F_matrix(i):
    t = 0
    for w, s in zip(i["weights"], i["scores"]):
        t += w * s
    return t


def F_breakeven(i):
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if mid * i["gain"] - i["cost"] < 0:
            lo = mid
        else:
            hi = mid
    return 100 * hi


def F_best_change(i):
    vals = [i["gain"] * dp - dc for dp, dc in i["options"]]
    return vals.index(max(vals))


def F_test_plan(i):
    seconds = 0
    for _ in range(i["settings"]):
        for _ in range(i["repeats"]):
            seconds += i["run_s"] + i["reset_s"]
    return seconds / 60


def F_size_delta(i):
    def score(h, w, l):
        return (Fraction(600 - h) + Fraction(300 - w) + Fraction(800 - l)) / 10
    return int(score(*i["after"]) - score(*i["before"]))


def _roll_time(rise_mm, length_cm):
    # energy method: v(x) = sqrt(2 g (rise/length) x / 1.4) = c sqrt(x); t = integral dx / v with x = u^2 -> 2/c du (constant)
    c = math.sqrt(2 * g * (rise_mm / 1000) / (length_cm / 100) / 1.4)
    L = length_cm / 100
    return 2 * math.sqrt(L) / c


def F_rise_time_error(i):
    return _roll_time(i["rise_mm"], i["length_cm"]) - _roll_time(i["rise_mm"] + i["err_mm"], i["length_cm"])


def F_which_error(i):
    errs = [_roll_time(r, i["length_cm"]) - _roll_time(r + i["err_mm"], i["length_cm"]) for r in i["rises_mm"]]
    return errs.index(max(errs))


def F_slope_pct(i):
    return float(Fraction(i["rise_mm"], i["run_mm"]) * 100)


def F_slope_angle(i):
    return math.degrees(math.asin(i["rise_mm"] / math.hypot(i["rise_mm"], i["run_mm"])))


def F_step_angle(i):
    x = i["s_cm"] / i["r_cm"]
    return math.degrees(math.asin(math.sqrt(2 * x - x * x)))


def _bad(d):
    return bool(d.get("magnets") or d.get("electrical") or d.get("electronic") or d.get("stored_energy") or d.get("ball_hidden")
                or (d.get("track_enclosed") and not d.get("enclosed_track_clear", True)))


def F_violations(i):
    names = [d["name"] for d in i["designs"] if _bad(d)]
    assert len(names) == 1
    return names[0]


def F_violation_rule(i):
    d = i["design"]
    if d.get("magnets") or d.get("electrical") or d.get("electronic"):
        return "3.i"
    if d.get("ball_hidden"):
        return "3.c"
    if d.get("stored_energy"):
        return "3.e.stored"
    return "6.g"


def F_finish_delay(i):
    # the back edge starts one diameter behind the line and moves at constant speed; find when it reaches the line
    pos, t, dt = -i["diameter_cm"], 0.0, 1e-5
    v = i["speed_cm_s"]
    return Fraction(str(i["diameter_cm"])) / Fraction(str(v)) * 1.0


def F_ramp_height(i):
    v, r, m = i["v_m_s"], 0.008, 1.0
    ke = 0.5 * m * v * v + 0.5 * (0.4 * m * r * r) * (v / r) ** 2
    return 100 * ke / (m * g)


def F_stop_distance(i):
    v, crr, k = i["v_m_s"], i["crr"], i["k"]
    energy = 0.5 * v * v * (1 + k)      # per unit mass
    return 100 * energy / (crr * g)


def F_cheaper_stop(i):
    sf = F_stop_distance({"v_m_s": i["v_m_s"], "crr": i["crr"], "k": i["k"]})
    h = F_ramp_height({"v_m_s": i["v_m_s"]})
    sb = h / math.tan(math.radians(i["theta_deg"]))
    return "Design B, the ramp" if sb < sf else "Design A, the friction patch"


def F_stops_on_patch(i):
    need = F_stop_distance({"v_m_s": i["v_m_s"], "crr": i["crr"], "k": i["k"]})
    return f"{'Yes' if need <= i['patch_cm'] else 'No'}: it needs {need:.1f} cm and the patch is {i['patch_cm']:.1f} cm"


def F_net_accel(i):
    t = i["tan"]
    s, c = t / math.sqrt(1 + t * t), 1 / math.sqrt(1 + t * t)
    return 100 * g * (s - i["crr"] * c) / (1 + i["k"])


def F_stall(i):
    return "stalls" if Fraction(i["drop_mm"], i["run_mm"]) <= Fraction(str(i["crr"])) else "rolls"


def F_required_speed(i):
    return i["path_cm"] / i["target_s"]


def F_curve_speed_limit(i):
    lo, hi = 0.0, 50.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if i["mass_kg"] * mid * mid / i["radius_m"] > i["force_n"]:
            hi = mid
        else:
            lo = mid
    return 100 * lo


def _completes(H, Rc, k):
    for n in range(0, 3601):
        phi = math.pi * n / 3600
        y = Rc * (1 - math.cos(phi))
        if H < y:
            return False
        v2 = 2 * g * (H - y) / (1 + k)
        if v2 / Rc + g * math.cos(phi) < -1e-12:
            return False
    return True


def F_loop_shortfall(i):
    Rc = (i["R_cm"] - i["r_cm"]) / 100
    lo, hi = 2 * Rc, 6 * Rc
    for _ in range(100):
        mid = (lo + hi) / 2
        if _completes(mid, Rc, i["k"]):
            hi = mid
        else:
            lo = mid
    return 100 * hi - i["drop_cm"]


def _sd(xs):
    m = sum(xs) / len(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def F_sd(i):
    return _sd(i["runs"])


def F_symptom(i):
    xs = i["runs"]
    m = sum(xs) / len(xs)
    if _sd(xs) > 1.0:
        return "i"
    return "o" if abs(m - i["target_s"]) >= 1.0 else "t"


def F_elevator_counts(i):
    if not i.get("labeled", True):
        return "3.j"
    if i["lift_cm"] < 10:
        return "3.j.i"
    if not i.get("ball_continues", True):
        return "5.f"
    return None


ORACLES = {name[2:] and "F." + name[2:]: fn for name, fn in list(globals().items()) if name.startswith("F_") and callable(fn)}
