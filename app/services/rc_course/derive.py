"""Every formula of the Roller Coaster B 2027 course, in plain Python.

Two families:

  * SCORING -- the Run Score of rule 5.c and its four parts. Done in INTEGERS (lengths in tenths of a cm,
    times in hundredths of a second) so a floor never lands on the wrong side of a binary float (60 - 42.3 is
    17.700000000000003 as a float). Rule 5.d measures in 0.1 cm increments (5.d), so tenths lose nothing.
  * PHYSICS -- energy, rolling dynamics, slopes, loops, levers. Floats, with g = 9.8 m/s^2 as the stated
    convention in every example, and `safe_round` refusing a value that sits on a rounding midpoint.

Nothing here is read from a model. tests/test_rc_course_2027.py re-derives the scoring from the rule text with
exact fractions and the physics by simulation, never by calling these functions.
"""
from __future__ import annotations

import math
import statistics
from dataclasses import dataclass, field
from decimal import Decimal

from app.services.rc_course import rules as R

G = 9.8                 # m/s^2, the convention printed in every stem that needs it
K_SOLID = 0.4           # I/(m r^2) of a solid sphere
K_SHELL = 2.0 / 3.0     # I/(m r^2) of a thin hollow shell


class Refuse(Exception):
    """The scenario cannot be keyed without a tie, an ambiguity, a boundary case or an invalid design."""


# ----------------------------------------------------------------------------- number text
def to_tenths(x) -> int:
    """'42.3' -> 423, exactly (no float)."""
    d = Decimal(str(x)) * 10
    if d != d.to_integral_value():
        raise Refuse(f"{x!r} has more than one decimal place; rule 5.d measures in 0.1 cm increments")
    return int(d)


def fmt_tenths(t: int, drop_zero: bool = True) -> str:
    sign = "-" if t < 0 else ""
    t = abs(t)
    whole, frac = divmod(t, 10)
    if frac == 0 and drop_zero:
        return f"{sign}{whole}"
    return f"{sign}{whole}.{frac}"


def fmt_cs(cs: int) -> str:
    """Hundredths of a second as seconds text: 4450 -> '44.5', 4425 -> '44.25'."""
    whole, frac = divmod(cs, 100)
    if frac == 0:
        return f"{whole}"
    s = f"{frac:02d}".rstrip("0")
    return f"{whole}.{s}"


def fnum(v: float, d: int = 0) -> str:
    s = f"{v:.{d}f}"
    return f"{0.0:.{d}f}" if float(s) == 0 else s


def safe_round(v: float, d: int) -> float:
    scaled = abs(v) * 10 ** d
    if abs((scaled - math.floor(scaled)) - 0.5) < 1e-6:
        raise Refuse(f"value {v!r} sits on a rounding midpoint at {d} decimals")
    return round(v, d)


# ----------------------------------------------------------------------------- scoring (rule 5)
def envelope_violations(h_t: int, w_t: int, l_t: int) -> list[str]:
    """Rule 3.b: no larger than 30.0 wide x 80.0 long x 60.0 high. An oversize device is a construction
    violation (Tier 2, 5.h.ii); the manual defines no negative size term, so the calculator flags it."""
    out = []
    if h_t > R.ENVELOPE_H_T:
        out.append("height")
    if w_t > R.ENVELOPE_W_T:
        out.append("width")
    if l_t > R.ENVELOPE_L_T:
        out.append("length")
    return out


def size_score_t(h_t: int, w_t: int, l_t: int) -> int:
    """Rule 5.d in tenths of a point: (60 - height) + (30 - width) + (80 - length)."""
    if min(h_t, w_t, l_t) <= 0:
        raise Refuse("a dimension must be positive")
    bad = envelope_violations(h_t, w_t, l_t)
    if bad:
        raise Refuse(f"over the 3.b envelope in {bad}: a violation, not a size score")
    return (R.ENVELOPE_H_T - h_t) + (R.ENVELOPE_W_T - w_t) + (R.ENVELOPE_L_T - l_t)


def full_seconds(run_cs: int, mode: str = "floor") -> int:
    """'Every full second' of rule 5.e. The plain reading is the whole seconds completed (floor); `round` is the
    other reading a scoresheet might use. contested_facts.json lists this; keyed items avoid the difference."""
    if run_cs < 0:
        raise Refuse("negative run time")
    if mode == "floor":
        return run_cs // 100
    if mode == "round":
        return (run_cs + 50) // 100
    raise ValueError(mode)


def time_score(run_cs: int, target_s: int, finished: bool = True, mode: str = "floor") -> int:
    """Rule 5.e. Bonus = 5 per full second up to the Target Time; penalty = 5 per full second past it.
    No finish (4.k) = 0. A finishing run is shorter than twice the Target Time (4.j.ii ends timing there)."""
    if not (R.TARGET_RANGE_S[0] <= target_s <= R.TARGET_RANGE_S[1]):
        raise Refuse(f"target {target_s} s is outside 30-60 s (4.c)")
    if not finished:
        return 0
    if run_cs <= 0 or run_cs >= 2 * target_s * 100:
        raise Refuse("a finishing run lies between 0 and twice the Target Time (4.j.ii)")
    secs = full_seconds(run_cs, mode)
    bonus = R.TIME_POINTS_PER_SECOND * min(secs, target_s)
    penalty = R.TIME_POINTS_PER_SECOND * max(0, secs - target_s)
    return bonus - penalty


def time_reading_safe(run_cs: int, target_s: int) -> bool:
    """True when the floor and the nearest-second readings of 'full second' give the same Time Score."""
    return time_score(run_cs, target_s, mode="floor") == time_score(run_cs, target_s, mode="round")


def timing_end(target_s: int, *, finish_s: float | None = None, exit_s: float | None = None,
               stall_from_s: float | None = None, stall_for_s: float = 0.0) -> tuple[float, str, bool]:
    """Rule 4.j: timing ends at the FIRST of: the ball completely crosses the Finish Line (i); twice the Target Time
    elapses (ii); the ball leaves the device (iii); the ball has not moved for 3 seconds (iv: it may pause briefly).
    Returns (end time in s, reason, finished). A stall starts at `stall_from_s` and lasts `stall_for_s`; timing
    stops 3 s after it began if the ball has still not moved."""
    cands = []
    if finish_s is not None:
        cands.append((finish_s, "finish"))
    cands.append((2.0 * target_s, "twice_target"))
    if exit_s is not None:
        cands.append((exit_s, "left_device"))
    if stall_from_s is not None and stall_for_s > R.STALL_SECONDS:
        cands.append((stall_from_s + R.STALL_SECONDS, "stopped"))
    cands.sort()
    if len(cands) > 1 and cands[0][0] == cands[1][0]:
        raise Refuse("two timing ends at the same instant")
    t, why = cands[0]
    return t, why, why == "finish"


def elevator_score(types_succeeded) -> int:
    """Rule 5.f: 50 per Elevator type that succeeded; there are two types, each scoring once (3.j.v)."""
    s = set(types_succeeded)
    if not s <= {1, 2}:
        raise Refuse("only Elevator types 1 and 2 exist (3.j)")
    return R.ELEVATOR_POINTS * len(s)


def loop_score(height_t: int | None) -> int:
    """Rule 5.g: 3 per WHOLE cm of Loop height (POI to highest inner point). None = no completed Loop."""
    if height_t is None:
        return 0
    if height_t < 0:
        raise Refuse("negative loop height")
    return R.LOOP_POINTS_PER_CM * (height_t // 10)


@dataclass
class Run:
    h_t: int
    w_t: int
    l_t: int
    run_cs: int
    target_s: int
    finished: bool = True
    elevators: tuple = ()
    loop_t: int | None = None

    def size_t(self) -> int:
        return size_score_t(self.h_t, self.w_t, self.l_t)

    def time_pts(self) -> int:
        return time_score(self.run_cs, self.target_s, self.finished)

    def score_t(self) -> int:
        """Run Score in tenths of a point (5.c)."""
        return self.size_t() + 10 * (self.time_pts() + elevator_score(self.elevators) + loop_score(self.loop_t))

    def tiebreak(self) -> tuple:
        """Rule 5.i order: Loop Score, Size Score, Time Score, then the longest run time."""
        return (loop_score(self.loop_t), self.size_t(), self.time_pts(), self.run_cs)


def final_score_t(runs: list[Run]) -> int:
    """Rule 5.b: the higher of the two Run Scores."""
    if not 1 <= len(runs) <= R.MAX_SCORABLE_RUNS:
        raise Refuse("one or two scorable runs (4.d)")
    return max(r.score_t() for r in runs)


# ----------------------------------------------------------------------------- energy and rolling
def pe_joules(m_kg: float, h_m: float) -> float:
    return m_kg * G * h_m


def v_drop(h_m: float, k: float = 0.0) -> float:
    """Speed after falling a height h: all PE into translation + rotation. k = I/(m r^2) (0 = sliding, no spin)."""
    return math.sqrt(2.0 * G * h_m / (1.0 + k))


def accel_slope(rise: float, length: float, k: float) -> float:
    """Acceleration along a straight slope, rolling without slipping: g sin(theta) / (1 + k), sin = rise / length."""
    if not 0 < rise < length:
        raise Refuse("rise must be positive and less than the slope length")
    return G * (rise / length) / (1.0 + k)


def slope_time(s_m: float, a: float, v0: float = 0.0) -> float:
    """Time to cover s from entry speed v0 at constant acceleration a (a > 0)."""
    if a <= 0:
        raise Refuse("non-positive acceleration")
    return (-v0 + math.sqrt(v0 * v0 + 2.0 * a * s_m)) / a


def rail_rho(r_cm: float, d_cm: float) -> float:
    """Effective rolling radius of a sphere (radius r) riding two parallel rails d apart: sqrt(r^2 - (d/2)^2)."""
    if not 0 < d_cm < 2 * r_cm:
        raise Refuse("rail spacing must be between 0 and the ball diameter")
    rho = math.sqrt(r_cm * r_cm - (d_cm / 2.0) ** 2)
    if rho < 0.15 * r_cm:
        raise Refuse("rails so wide the ball is nearly falling through")
    return rho


def k_rail(r_cm: float, d_cm: float, k_ball: float = K_SOLID) -> float:
    """Effective I/(m rho^2) for a ball riding rails: k_ball * (r / rho)^2."""
    rho = rail_rho(r_cm, d_cm)
    return k_ball * (r_cm / rho) ** 2


def rolling_decel(crr: float, k: float) -> float:
    """Deceleration on a level track when the rolling-resistance force is Crr * m * g: Crr * g / (1 + k)."""
    return crr * G / (1.0 + k)


def stop_distance(v: float, crr: float, k: float) -> float:
    return v * v / (2.0 * rolling_decel(crr, k))


def net_slope_accel(tan_theta: float, crr: float, k: float) -> float:
    """Acceleration down a slope with rolling resistance: g (sin t - Crr cos t) / (1 + k); positive only if tan t > Crr."""
    theta = math.atan(tan_theta)
    a = G * (math.sin(theta) - crr * math.cos(theta)) / (1.0 + k)
    if a <= 0:
        raise Refuse("slope not steeper than the rolling-resistance angle: the ball stalls")
    return a


# ----------------------------------------------------------------------------- loops and curves
def loop_min_drop(rc_m: float, k: float = K_SOLID) -> float:
    """Least height the ball's CENTRE must start above the loop-bottom centre level to stay on a circular loop
    (centre-path radius rc): at the top v^2 = g rc, so g H = 2 g rc + (1 + k) g rc / 2  ->  H = rc (2 + (1 + k)/2)."""
    return rc_m * (2.0 + (1.0 + k) / 2.0)


def loop_top_speed(drop_m: float, rc_m: float, k: float = K_SOLID) -> float:
    """Speed at the top for a release `drop_m` above the loop-bottom centre level (centre rises 2 rc)."""
    v2 = 2.0 * G * (drop_m - 2.0 * rc_m) / (1.0 + k)
    if v2 <= 0:
        raise Refuse("the ball does not reach the top")
    return math.sqrt(v2)


def contact_ok_at_top(drop_m: float, rc_m: float, k: float = K_SOLID) -> bool:
    return drop_m >= loop_min_drop(rc_m, k) - 1e-12


def bottom_g(drop_m: float, rc_m: float, k: float = K_SOLID) -> float:
    """Normal force at the loop bottom in units of m g: 1 + v^2 / (g rc), v^2 = 2 g H / (1 + k)."""
    return 1.0 + 2.0 * drop_m / ((1.0 + k) * rc_m)


def centripetal_accel(v: float, r_m: float) -> float:
    return v * v / r_m


# ----------------------------------------------------------------------------- simple machines
def lever_ima(effort_arm: float, load_arm: float) -> float:
    """Ideal mechanical advantage of a lever by distances: effort arm / load arm (ratio of effort travel to load travel)."""
    if effort_arm <= 0 or load_arm <= 0:
        raise Refuse("lever arms must be positive")
    return effort_arm / load_arm


def wheel_axle_ima(r_effort: float, r_load: float) -> float:
    """Effort acts at radius r_effort, the load rope at r_load: IMA = r_effort / r_load."""
    if r_effort <= 0 or r_load <= 0:
        raise Refuse("radii must be positive")
    return r_effort / r_load


def compound_ima(*imas: float) -> float:
    out = 1.0
    for x in imas:
        out *= x
    return out


def lift_work_mj(m_g: float, h_cm: float) -> float:
    """Minimum work to raise a ball of m grams by h cm, in millijoules: m g h."""
    return (m_g / 1000.0) * G * (h_cm / 100.0) * 1000.0


def lever_class(fulcrum: float, load: float, effort: float) -> int:
    """Class of a lever from the positions along the bar: 1 fulcrum in the middle, 2 load in the middle, 3 effort in the middle."""
    pts = {"F": fulcrum, "L": load, "E": effort}
    if len(set(pts.values())) != 3:
        raise Refuse("two points at the same position")
    middle = sorted(pts, key=pts.get)[1]
    return {"F": 1, "L": 2, "E": 3}[middle]


# ----------------------------------------------------------------------------- data analysis and tuning
def mean(xs) -> float:
    return statistics.fmean(xs)


def sample_sd(xs) -> float:
    if len(xs) < 2:
        raise Refuse("need two or more runs for a spread")
    return statistics.stdev(xs)


def median3(a: int, b: int, c: int) -> int:
    """The Run Time of rule 4.i: the median of three timekeepers."""
    return sorted((a, b, c))[1]


def interpolate_setting(points: list[tuple[float, float]], target: float) -> float:
    """Setting expected to give `target` time, by linear interpolation between the two bracketing calibration runs.
    Refuses unsorted/duplicate settings, non-monotone times, a target outside the range, or a target equal to a point."""
    pts = sorted(points)
    if len(pts) < 2:
        raise Refuse("need two calibration points")
    xs = [p[0] for p in pts]
    ts = [p[1] for p in pts]
    if len(set(xs)) != len(xs):
        raise Refuse("two calibration runs at the same setting")
    inc = all(b > a for a, b in zip(ts, ts[1:]))
    dec = all(b < a for a, b in zip(ts, ts[1:]))
    if not (inc or dec):
        raise Refuse("times are not strictly monotone in the setting")
    if not (min(ts) < target < max(ts)):
        raise Refuse("target outside the calibrated range (extrapolation) or equal to an end point")
    if target in ts:
        raise Refuse("target equals a measured point")
    for (x0, t0), (x1, t1) in zip(pts, pts[1:]):
        if min(t0, t1) < target < max(t0, t1):
            return x0 + (target - t0) * (x1 - x0) / (t1 - t0)
    raise Refuse("no bracket")


def practice_runs_possible(budget_s: int, setup_s: int, per_run_overhead_s: int, target_s: int, scorable: int = 2) -> int:
    """Whole practice runs that fit in the 8 minutes after set-up and the scorable runs, if each run costs
    (a run of about the Target Time) + a reset. Assumes every run lasts the Target Time."""
    per = target_s + per_run_overhead_s
    left = budget_s - setup_s - scorable * per
    return max(0, left // per)
