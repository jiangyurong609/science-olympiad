"""Independent oracles for fork C (unit 2 physics, lessons 1-5). No import of app.services.rc_course.derive.

Methods: bisection on the energy equation, force-and-torque derivation of the acceleration, trapezoid stepping of
the motion with an exact last step, exact fractions, and direct geometry."""
import math
from fractions import Fraction

GG = 9.8


def bisect(f, lo, hi, n=200):
    """root of an increasing function f on [lo, hi]"""
    for _ in range(n):
        mid = (lo + hi) / 2
        if f(mid) < 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def v_energy(h_m, k):
    """speed from m g h = 1/2 m v^2 + 1/2 (k m r^2)(v/r)^2, solved by bisection (m = 1, r cancels)"""
    return bisect(lambda v: 0.5 * v * v * (1 + k) - GG * h_m, 0.0, 100.0)


def accel_forces(rise, length, k):
    """Newton along the slope with a friction force f and torque f r = I alpha, a = alpha r:  m a = m g s - f, f = k m a"""
    s = rise / length
    return GG * s / (1 + k)


def sim(rise, length, k, v0=0.0, dt=1e-3):
    """(time, end speed) to cover `length` down a slope, trapezoid stepping, exact quadratic in the last step"""
    a = accel_forces(rise, length, k)
    x, v, t = 0.0, v0, 0.0
    while True:
        step = v * dt + 0.5 * a * dt * dt
        if x + step >= length:
            rem = length - x
            tau = bisect(lambda u: v * u + 0.5 * a * u * u - rem, 0.0, dt)
            return t + tau, v + a * tau
        x += step
        v += a * dt
        t += dt


def sim_cm(rise_cm, len_cm, k, v0=0.0, dt=1e-3):
    return sim(rise_cm / 100.0, len_cm / 100.0, k, v0, dt)


def pe(i):
    return float(Fraction(str(i["m_g"])) / 1000 * Fraction("9.8") * Fraction(str(i["h_cm"])) / 100 * 1000)


def v_slide(i):
    return v_energy(i["h_cm"] / 100, 0.0)


def h_from_v(i):
    return float(Fraction(str(i["v"])) ** 2 / (2 * Fraction("9.8")) * 100)


def energy_frac(i):
    return float(Fraction(i["h0_cm"] - i["h1_cm"], i["h0_cm"]) * 100)


def path_compare(i):
    ta, va = sim_cm(i["drop_cm"], i["len_a_cm"], 0.0)
    tb, vb = sim_cm(i["drop_cm"], i["len_b_cm"], 0.0)
    assert math.isclose(va, vb, rel_tol=1e-9), "equal drops must give equal end speeds"
    assert math.isclose(va, v_energy(i["drop_cm"] / 100, 0.0), rel_tol=1e-9)
    return "A" if ta > tb else "B"


def avg_speed(i):
    return float(Fraction(i["L_cm"]) / Fraction(i["T_s"]))


# ---- lesson 2
def v_roll(i):
    return v_energy(i["h_cm"] / 100, i["k"])


def v_ratio(i):
    return 100 * v_energy(1.0, i["k"]) / v_energy(1.0, 0.0)


def a_slope(i):
    return accel_forces(i["rise_cm"], i["len_cm"], i["k"])


def t_slope(i):
    return sim_cm(i["rise_cm"], i["len_cm"], i["k"])[0]


def time_ratio(i):
    t1 = sim_cm(i["rise_cm"], i["len_cm"], i["k1"])[0]
    t2 = sim_cm(i["rise_cm"], i["len_cm"], i["k2"])[0]
    return (t2 / t1 - 1) * 100


def first_arrive(i):
    t1 = sim_cm(i["rise_cm"], i["len_cm"], i["k1"])[0]
    t2 = sim_cm(i["rise_cm"], i["len_cm"], i["k2"])[0]
    if abs(t1 - t2) < 1e-9:
        return "tie"
    return "first" if t1 < t2 else "second"


# ---- lesson 3
def v_loss(i):
    # (1+k)/2 v^2 + crr g s = g h
    h, s = i["h_cm"] / 100, i["s_cm"] / 100
    return bisect(lambda v: 0.5 * v * v * (1 + i["k"]) + i["crr"] * GG * s - GG * h, 0.0, 100.0)


def loss_frac(i):
    return float(Fraction(str(i["crr"])) * Fraction(str(i["s_cm"])) / Fraction(str(i["h_cm"])) * 100)


def stop_dist(i):
    # energy: total kinetic (1+k)/2 v^2 (per kg) is removed by crr g d
    return (1 + i["k"]) * i["v"] ** 2 / 2 / (i["crr"] * GG) * 100


def min_slope(i):
    run = i["run_mm"]
    # smallest rise for which the gravity component along the slope beats the resistance crr x normal force
    return bisect(lambda r: (r / math.hypot(r, run)) - i["crr"] * (run / math.hypot(r, run)), 0.0, run)


def efficiency(i):
    v_ideal = v_energy(i["h_cm"] / 100, i["k"])
    return 100 * (i["v_meas"] / v_ideal) ** 2


def crr_rollout(i):
    def stop(crr):
        a = crr * GG / (1 + i["k"])
        v, x, dt = i["v"], 0.0, 1e-3
        while v - a * dt > 0:
            x += v * dt - 0.5 * a * dt * dt
            v -= a * dt
        tau = v / a
        return x + v * tau - 0.5 * a * tau * tau
    return bisect(lambda c: -(stop(c) - i["d_m"]), 1e-6, 1.0, 60)


# ---- lesson 4
def composite(i):
    t_total, v = 0.0, 0.0
    for rise, length in i["segments"]:
        t, v = sim_cm(rise, length, i["k"], v0=v)
        t_total += t
    return t_total


def req_rise(i):
    L = i["len_cm"]
    return bisect(lambda r: -(sim_cm(r, L, i["k"], dt=5e-3)[0] - i["T_s"]), 1e-9, L / 2, 100) * 10


def slower_track(i):
    ta = composite({"segments": i["a"], "k": i["k"]})
    tb = composite({"segments": i["b"], "k": i["k"]})
    return "A" if ta > tb else "B"


def req_rise_loss(i):
    """rise (mm) giving the target time with rolling resistance: gentle-slope rise ~ tan(theta) x length, as stated in the lesson"""
    a_need = 2 * (i["len_cm"] / 100) / i["T_s"] ** 2
    tan_t = bisect(lambda t: GG * (math.sin(math.atan(t)) - i["crr"] * math.cos(math.atan(t))) / (1 + i["k"]) - a_need, 1e-9, 0.5, 200)
    return tan_t * i["len_cm"] * 10


def path_for_time(i):
    return float(Fraction(str(i["v_cm_s"])) * Fraction(str(i["T_s"])))


# ---- lesson 5
def rho(i):
    from decimal import Decimal, getcontext
    getcontext().prec = 40
    r, d = Decimal(str(i["r_mm"])), Decimal(str(i["d_mm"]))
    return float((r * r - (d / 2) ** 2).sqrt())


def a_rail(i):
    r, d = i["r_mm"], i["d_mm"]
    rho_ = math.sqrt(r * r - (d / 2) ** 2)
    k = i["k_ball"] * (r / rho_) ** 2
    drop = i["rise_cm"] / 100
    v = v_energy(drop, k)
    return v * v / (2 * i["len_cm"] / 100)


def slower_spacing(i):
    a1 = a_rail({**i, "d_mm": i["d1_mm"]})
    a2 = a_rail({**i, "d_mm": i["d2_mm"]})
    return i["d1_mm"] if a1 < a2 else i["d2_mm"]


def a_c(i):
    return float(Fraction(str(i["v"])) ** 2 / (Fraction(str(i["r_cm"])) / 100))


def bank_angle(i):
    target = i["v"] ** 2 / (GG * i["r_m"])
    th = bisect(lambda t: math.sin(t) / math.cos(t) - target, 0.0, math.pi / 2 - 1e-9)
    return math.degrees(th)


def step_angle(i):
    r, s = i["r_mm"], i["s_mm"]
    # the contact point sits where the ball centre is r from the corner; the corner is s below the top of... height gained r(1-cos phi) = s
    ph = bisect(lambda p: r * (1 - math.cos(p)) - s, 0.0, math.pi / 2)
    return math.degrees(ph)


ORACLES = {
    "C.pe": pe, "C.v_slide": v_slide, "C.h_from_v": h_from_v, "C.energy_frac": energy_frac,
    "C.path_compare": path_compare, "C.avg_speed": avg_speed,
    "C.v_roll": v_roll, "C.v_ratio": v_ratio, "C.a_slope": a_slope, "C.t_slope": t_slope,
    "C.time_ratio": time_ratio, "C.first_arrive": first_arrive,
    "C.v_loss": v_loss, "C.loss_frac": loss_frac, "C.stop_dist": stop_dist, "C.min_slope": min_slope,
    "C.efficiency": efficiency, "C.crr_rollout": crr_rollout,
    "C.composite": composite, "C.req_rise": req_rise, "C.slower_track": slower_track, "C.path_for_time": path_for_time, "C.req_rise_loss": req_rise_loss,
    "C.rho": rho, "C.a_rail": a_rail, "C.slower_spacing": slower_spacing, "C.a_c": a_c,
    "C.bank_angle": bank_angle, "C.step_angle": step_angle,
}
