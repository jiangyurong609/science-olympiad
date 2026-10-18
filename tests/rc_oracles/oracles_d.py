"""Fork D oracles: loops, forces, simple machines, Elevator design. Independent of app.services.rc_course.derive."""
from fractions import Fraction
import math

GRAV = 9.8


# ---------------------------------------------------------------- loop sweep (angle by angle, bisection)
def _n_over_mg(drop, rc, k, phi_deg):
    """Normal force / (m g) at angle phi from the bottom, from energy at that angle (centre height rc (1 - cos phi))."""
    phi = math.radians(phi_deg)
    kinetic_per_mass = GRAV * (drop - rc * (1 - math.cos(phi)))        # = (1/2)(1+k) v^2
    v2 = kinetic_per_mass * 2 / (1 + k)
    return v2 / (GRAV * rc) + math.cos(phi)


def _stays_on(drop, rc, k):
    return all(_n_over_mg(drop, rc, k, a / 2) >= -1e-12 for a in range(0, 361))


def _min_drop_sweep(rc, k):
    lo, hi = 0.0, 10.0 * rc
    assert _stays_on(hi, rc, k)
    for _ in range(80):
        mid = (lo + hi) / 2
        if _stays_on(mid, rc, k):
            hi = mid
        else:
            lo = mid
    return hi


def _rnd(x, i):
    d = i.get("d")
    return x if d is None else round(x, d)


def loop_min_drop_Rr(i):
    return _rnd(_min_drop_sweep(i["R_cm"] - i["r_cm"], i["k"]), i)


def loop_min_drop(i):
    return _rnd(_min_drop_sweep(i["rc_cm"], i["k"]), i)


def loop_completes(i):
    need = _min_drop_sweep(i["R_cm"] - i["r_cm"], i["k"])
    return "yes" if i["drop_cm"] >= need else "no"


def loop_top_speed(i):
    ke_per_mass = GRAV * (i["drop_m"] - 2 * i["rc_m"])
    return _rnd(math.sqrt(2 * ke_per_mass / (1 + i["k"])), i)


def loop_compare(i):
    a = _min_drop_sweep(i["A"]["R"] - i["A"]["r"], i["A"]["k"])
    b = _min_drop_sweep(i["B"]["R"] - i["B"]["r"], i["B"]["k"])
    return "Loop B" if b > a else "Loop A"


# ---------------------------------------------------------------- forces
def centripetal(i):
    return _rnd(i["v_ms"] ** 2 / i["rc_m"], i)


def bottom_g(i):
    return _rnd(_n_over_mg(i["drop_m"], i["rc_m"], i["k"], 0), i)


def bottom_force_mn(i):
    return _rnd(_n_over_mg(i["drop_m"], i["rc_m"], i["k"], 0) * i["m_g"] / 1000 * GRAV * 1000, i)


def max_normal_point(i):
    pts = {"the bottom of the loop": 0, "the side, level with the center": 90, "the top of the loop": 180}
    vals = {n: _n_over_mg(i["drop_m"], i["rc_m"], i["k"], a) for n, a in pts.items()}
    return max(vals, key=vals.get)


def bottom_g_doubled(i):
    return _rnd(_n_over_mg(i["drop_m"], i["rc_m"], i["k"], 0), i)


# ---------------------------------------------------------------- levers, brute force torque balance
def lever_class(i):
    f, l, e = i["fulcrum"], i["load"], i["effort"]
    order = sorted([("F", f), ("L", l), ("E", e)], key=lambda t: t[1])
    return {"F": 1, "L": 2, "E": 3}[order[1][0]]


def lever_ima(i):
    # distances: tip the bar by a small angle, compare the arc each end travels
    theta = 1e-4
    load_arc = i["load_arm"] * math.sin(theta)
    effort_arc = i["effort_arm"] * math.sin(theta)
    return _rnd(effort_arc / load_arc, i)


def compound_ima(i):
    out = Fraction(1)
    for part in i["parts"]:
        out *= Fraction(str(part[0])) / Fraction(str(part[1]))
    return _rnd(float(out), i)


def effort_travel(i):
    # effort travel such that ideal work balances: F_in d_in = F_out d_out with F_in = F_out / IMA
    out_force, d_out = 1.0, i["lift_cm"]
    in_force = out_force / i["ima"]
    return _rnd(out_force * d_out / in_force, i)


def counterweight(i):
    m = 0.0
    while m * i["cw_arm_cm"] < i["load_g"] * i["load_arm_cm"] - 1e-9:
        m += 0.01
    return _rnd(round(m, 2), i)


def work_in_real(i):
    m, h = i["ball_g"] / 1000, i["lift_cm"] / 100
    return _rnd(m * GRAV * h / i["efficiency"] * 1000, i)


def machine_chain(i):
    return compound_ima(i)


# ---------------------------------------------------------------- elevator
def min_lift_work(i):
    return _rnd(i["m_g"] * GRAV * i["lift_cm"] / 100, i)    # grams x m/s^2 x m = mJ


def effort_travel_cm(i):
    return effort_travel(i)


def counts(i, answer=None):
    e = i["elevator"]
    why = []
    if not e["labeled"]:
        why.append("3.j")
    if e["lift_cm"] < 10:
        why.append("3.j.i")
    if not e["ball_continues"]:
        why.append("5.f")
    return "yes" if not why else "no:" + ",".join(sorted(why))


def elevator_net(i):
    cost = i["dh_t"] + i["dl_t"]          # one Size Score point per cm in each dimension, tenths of a point
    return (500 - cost) / 10


def timeline_total(i):
    return _rnd(sum(s[1] for s in i["segments_cs"]) / 100, i)


def elevator_score(i):
    return 50 * len({t for t, ok in i["uses"] if ok})


ORACLES = {
    "D.loop_min_drop_Rr": loop_min_drop_Rr, "D.loop_min_drop": loop_min_drop, "D.loop_completes": loop_completes,
    "D.loop_top_speed": loop_top_speed, "D.loop_compare": loop_compare,
    "D.centripetal": centripetal, "D.bottom_g": bottom_g, "D.bottom_force_mn": bottom_force_mn,
    "D.max_normal_point": max_normal_point, "D.bottom_g_doubled": bottom_g_doubled,
    "D.lever_class": lever_class, "D.lever_ima": lever_ima, "D.compound_ima": compound_ima,
    "D.effort_travel": effort_travel, "D.counterweight": counterweight, "D.work_in_real": work_in_real,
    "D.machine_chain": machine_chain,
    "D.min_lift_work": min_lift_work, "D.counts": counts, "D.elevator_net": elevator_net,
    "D.timeline_total": timeline_total, "D.elevator_score": elevator_score,
}


def breakeven_p(i):
    return (i["dh_t"] + i["dl_t"]) / 500


ORACLES["D.breakeven_p"] = breakeven_p
