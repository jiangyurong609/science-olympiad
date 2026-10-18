"""Figure-based items of the ORIGINAL Roller Coaster B 2027 tests.

Each kind has `gen_<kind>(rng) -> data` (raw numbers; raises Refuse for degenerate data) and
`items_<kind>(data, rng) -> (items, refusals)`. The key of every item is computed from `data` by rc_course.derive and
recorded with `spec = {"template": "fig:<kind>", "ask": ..., "data": data}` so tests re-derive it independently.
rc_figures draws the same `data` (and never prints a key).
"""
from __future__ import annotations

import math

from app.services.dp_core import FIGURE_PHRASE, Refuse, fnum, mc_item, numeric_item, safe_round
from app.services.rc_course import derive as D

G = D.G


def _guard(fn, *a, **kw):
    try:
        return fn(*a, **kw)
    except D.Refuse as exc:
        raise Refuse(str(exc)) from exc


def _spec(it, kind, ask, data):
    it["spec"] = {"template": f"fig:{kind}", "ask": ask, "data": data}
    return it


def _num(kind, topic, ask, stem, key, d, points, errors, data, tier="medium", why=""):
    tol = max(0.5 * 10 ** (-d), 0.01 * abs(key)) + 1e-9
    errors = [(v, lbl) for v, lbl in errors if abs(v - key) > tol]
    if len(errors) < 2:
        raise Refuse(f"{ask}: fewer than two distinct wrong methods")
    it = numeric_item(kind="figure", topic=topic, ask=ask, stem=f"{FIGURE_PHRASE} {stem}", key=key, d=d, points=points, tier=tier, errors=errors,
                      needs_figure=True, why=why)
    return _spec(it, kind, ask, data)


def _mc(kind, topic, ask, stem, key_text, key_value, wrong, rng, data, points=2.0, tier="medium", why=""):
    it = mc_item(kind="figure", topic=topic, ask=ask, stem=f"{FIGURE_PHRASE} {stem}", key_text=key_text, key_value=key_value, wrong=wrong, rng=rng,
                 points=points, tier=tier, needs_figure=True, why=why)
    return _spec(it, kind, ask, data)


# ----------------------------------------------------------------------------- calibration table
def gen_calib(rng):
    xs = sorted(rng.sample(range(2, 20), 4))
    t0 = rng.randrange(30, 44)
    slope = rng.choice([-1.4, -1.0, 0.9, 1.3])
    pts = [(x, round(t0 + slope * (x - xs[0]) + rng.choice([-0.1, 0.0, 0.1]), 1)) for x in xs]
    ts = [t for _, t in pts]
    if not (all(b > a for a, b in zip(ts, ts[1:])) or all(b < a for a, b in zip(ts, ts[1:]))):
        raise Refuse("not monotone")
    lo, hi = min(ts), max(ts)
    target = rng.randrange(int(lo) + 1, int(hi) + 1)
    if not lo < target < hi or target in ts:
        raise Refuse("target not strictly inside the calibrated range")
    return {"points": pts, "target_s": target}


def items_calib(data, rng):
    pts, T = data["points"], data["target_s"]
    items, refs = [], []
    key = _guard(D.interpolate_setting, pts, T)
    near = min(pts, key=lambda p: abs(p[1] - T))[0]
    try:
        items.append(_num("calib", "tuning", "interp", f"The Target Time is {T} s. Assuming the Run Time changes steadily between neighboring measured settings, "
                          f"what setting (in mm) should the team try? Give the number only, to one decimal place.", key, 1, 3,
                          [(near, "nearest measured setting"), (sum(x for x, _ in pts) / 4, "average setting"), (key * (T / pts[0][1]), "setting scaled by a ratio of times")],
                          data, "hard", "Linear interpolation between the bracketing runs."))
    except Refuse as e:
        refs.append({"ask": "interp", "reason": str(e)})
    (x0, t0), (x1, t1) = pts[0], pts[1]
    sens = abs(t1 - t0) / (x1 - x0)
    try:
        items.append(_num("calib", "tuning", "sens", f"By how many seconds does the Run Time change for each 1 mm of setting between the first two measured settings (give the size of "
                          f"the change, ignoring its sign)? Give the number only, to two decimal places.", sens, 2, 3,
                          [(abs(t1 - t0), "time change not divided by the setting change"), ((x1 - x0) / abs(t1 - t0), "inverted"), (abs(pts[-1][1] - pts[0][1]) / (pts[-1][0] - pts[0][0]) if abs(pts[-1][1] - pts[0][1]) / (pts[-1][0] - pts[0][0]) != sens else sens * 1.5, "slope across all four runs")],
                          data, "medium", "Change in time over change in setting."))
    except Refuse as e:
        refs.append({"ask": "sens", "reason": str(e)})
    pairs = list(zip(pts, pts[1:]))
    key_pair = next(p for p in pairs if min(p[0][1], p[1][1]) < T < max(p[0][1], p[1][1]))
    def lab(p):
        return f"{p[0][0]} mm and {p[1][0]} mm"
    wrong = [(lab(p), "Those two runs do not bracket the Target Time.") for p in pairs if p is not key_pair]
    wrong.append(("It is outside the measured range", "The Target Time lies between two of the measured times."))
    items.append(_mc("calib", "tuning", "bracket", f"The Target Time is {T} s. Between which two measured settings should the team look for the setting that gives the Target Time?",
                     lab(key_pair), lab(key_pair), wrong, rng, data, 2.0, "medium", "The target lies between the two measured times."))
    return items, refs


# ----------------------------------------------------------------------------- practice-run log
def gen_runlog(rng):
    T = rng.choice([35, 40, 45, 50, 55])
    n = 6
    runs = [round(T + rng.choice([-1.7, -1.4, -0.6, -0.3, 0.2, 0.4, 0.6, 1.3, 1.5, 2.4]), 1) for _ in range(n)]
    inside = sum(1 for r in runs if T <= r < T + 1)
    if not 1 <= inside <= n - 2:
        raise Refuse("number of runs in the best second is degenerate")
    return {"runs": runs, "target_s": T}


def items_runlog(data, rng):
    runs, T = data["runs"], data["target_s"]
    n = len(runs)
    items, refs = [], []
    mean = D.mean(runs)
    srt = sorted(runs)
    med = (srt[n // 2 - 1] + srt[n // 2]) / 2
    items.append(_num("runlog", "analysis_strategy", "mean", f"What is the mean Run Time of these {n} practice runs? Give the number only, in seconds, to two decimal places.",
                      mean, 2, 3, [(min(runs), "the smallest run"), (max(runs), "the largest run"), (sum(runs) / (n - 1), "divided by n - 1")], data, "easy", "Add and divide by n."))
    inside = sum(1 for r in runs if T <= r < T + 1)
    others = [x for x in (inside + 1, inside + 2, n, max(1, inside - 1)) if x != inside]
    items.append(_num("runlog", "analysis_strategy", "best_second", f"The Target Time is {T} s. Count whole seconds completed (round each Run Time down). How many of these runs would earn "
                      f"the maximum Time Score of 5 x {T}? Give the number only.", inside, 0, 2,
                      [(sum(1 for r in runs if abs(r - T) <= 0.5), "runs within half a second of the target"), (sum(1 for r in runs if r < T), "runs shorter than the target"),
                       (sum(1 for r in runs if r >= T), "runs at or past the target")], data, "medium", "A run from T to T + 0.99 s completes T full seconds."))
    scores = [D.time_score(int(round(r * 100)), T) for r in runs]
    items.append(_num("runlog", "analysis_strategy", "avg_ts", f"The Target Time is {T} s. Count whole seconds completed (round each Run Time down) and apply rule 5.e to each run. "
                      f"What is the average Time Score of the {n} runs? Give the number only, in points, to one decimal place.", sum(scores) / n,
                      1, 4, [(5 * T, "the maximum assumed for every run"), (max(scores), "the best run only"), (sum(scores), "scores added, not averaged")], data, "hard", f"Scores {scores}."))
    return items, refs


# ----------------------------------------------------------------------------- the envelope
def gen_envelope(rng):
    return {"h_cm": round(rng.uniform(25, 56), 1), "w_cm": round(rng.uniform(10, 28), 1), "l_cm": round(rng.uniform(36, 76), 1)}


def items_envelope(data, rng):
    h, w, l = data["h_cm"], data["w_cm"], data["l_cm"]
    ht, wt, lt = D.to_tenths(h), D.to_tenths(w), D.to_tenths(l)
    size = _guard(D.size_score_t, ht, wt, lt) / 10
    items, refs = [], []
    items.append(_num("envelope", "scoring", "size", "The drawing shows a Roller Coaster measured at the end of a run. Using rule 5.d, what is its Size Score? Give the number only, in points, to one decimal place.",
                      size, 1, 3, [(h + w + l, "dimensions added"), ((60 - h) + (30 - w), "length term left out"), ((80 - h) + (30 - w) + (60 - l), "80 and 60 swapped between length and height")], data, "medium",
                      f"(60 - {h}) + (30 - {w}) + (80 - {l})."))
    margins = {"height": 60 - h, "width": 30 - w, "length": 80 - l}
    ordered = sorted(margins.values())
    if ordered[1] - ordered[0] < 0.6:
        refs.append({"ask": "tightest", "reason": "tie in tightest margin"})
    else:
        tight = min(margins, key=margins.get)
        wrong = [(f"The {k}", "Compare each dimension with its own limit (60, 30 and 80 cm).") for k in margins if k != tight]
        wrong.append(("They all have the same margin", "The margins differ."))
        items.append(_mc("envelope", "rules_build", "tightest", "Which dimension of this device is closest to its limit in rule 3.b (30.0 cm wide, 80.0 cm long, 60.0 cm high)?",
                         f"The {tight}", tight, wrong, rng, data, 2.0, "medium", f"Margins: {margins}."))
    items.append(_num("envelope", "rules_build", "margin_len", "By how many centimeters is the length of this device below the limit for length in rule 3.b? Give the number only, to one decimal place.",
                      80 - l, 1, 2, [(l, "the length itself"), (60 - h, "the height margin"), (80 - l + (30 - w), "two margins added")], data, "easy", "80 - length."))
    return items, refs


# ----------------------------------------------------------------------------- two scorable runs
def gen_scoresheet(rng):
    T = rng.choice([40, 45, 50, 55])
    runs = []
    for name in ("Run 1", "Run 2"):
        size = round(rng.uniform(60, 120), 1)
        time_pts = rng.randrange(120, 5 * T, 5)
        elev = rng.choice([0, 50, 100])
        loop = rng.choice([0, 21, 30, 39, 48])
        runs.append({"name": name, "parts": [size, time_pts, elev, loop]})
    t = [sum(r["parts"]) for r in runs]
    if abs(t[0] - t[1]) < 8:
        raise Refuse("runs too close")
    return {"runs": runs, "target_s": T}


def items_scoresheet(data, rng):
    runs = data["runs"]
    t = [round(sum(r["parts"]), 1) for r in runs]
    items, refs = [], []
    items.append(_num("scoresheet", "scoring", "run2", "Using rule 5.c, what is the Run Score of Run 2? Give the number only, in points, to one decimal place.", t[1], 1, 3,
                      [(t[1] - runs[1]["parts"][0], "Size Score left out"), (t[0] + t[1], "both runs added"), (t[1] - runs[1]["parts"][1], "Time Score left out")], data, "medium", "Add the four parts."))
    items.append(_num("scoresheet", "scoring", "final", "Using rule 5.b, what is the team's Final Score? Give the number only, in points, to one decimal place.", max(t), 1, 3,
                      [(t[0] + t[1], "the two Run Scores added"), (min(t), "the lower Run Score"), ((t[0] + t[1]) / 2, "the average")], data, "medium", "The higher Run Score counts."))
    wrong = [("Run 1" if t[1] > t[0] else "Run 2", "The higher total counts."), ("Both, added together", "Rule 5.b uses one run."), ("The later run, whichever it scored", "Rule 5.b uses the higher.")]
    items.append(_mc("scoresheet", "scoring", "which", "Which run's Run Score is used as the Final Score?", "Run 2" if t[1] > t[0] else "Run 1", t, wrong, rng, data, 2.0, "easy",
                     "The higher of the two Run Scores."))
    return items, refs


# ----------------------------------------------------------------------------- side profile with a loop
def gen_profile(rng):
    Rc = rng.choice([5, 6, 7, 8])
    yb = rng.choice([4, 5, 6])
    H0 = round(yb + 2.7 * Rc * rng.choice([0.82, 0.9, 1.12, 1.2, 1.35]), 1)
    top = yb + 2 * Rc
    import math as _m
    loop = [(75 - Rc * _m.sin(a), yb + Rc - Rc * _m.cos(a)) for a in [i * _m.pi / 12 for i in range(25)]]
    pts = [(0, H0), (10, H0 - 0.6), (40, yb + 3), (60, yb + 0.5), (68, yb)] + loop + [(110, yb)]
    pts = [(round(x, 1), round(y, 1)) for x, y in pts]
    top = yb + 2 * Rc
    return {"pts": pts, "marks": {"Release": [0, H0], "Loop bottom": [75, yb], "Loop top": [75, round(top, 1)]}, "Rc_cm": Rc, "yb": yb, "H0": H0}


def items_profile(data, rng):
    Rc, yb, H0 = data["Rc_cm"], data["yb"], data["H0"]
    drop = H0 - yb
    need = _guard(D.loop_min_drop, Rc / 100, D.K_SOLID) * 100
    items, refs = [], []
    v_bottom = _guard(D.v_drop, drop / 100, D.K_SOLID)
    items.append(_num("profile", "energy_rolling", "v_bottom", "All heights in the figure are heights of the ball's center above the table. A solid steel sphere (I = 2/5 m r^2) is released from rest with its center at the 'Release' height and rolls without slipping to the "
                      "'Loop bottom'. Ignoring losses and using g = 9.8 m/s^2, what is its speed at the bottom? Give the number only, in m/s, to two decimal places.", v_bottom, 2, 3,
                      [(_guard(D.v_drop, drop / 100, 0.0), "no spin energy"), (_guard(D.v_drop, H0 / 100, D.K_SOLID), "height above the table used, not the drop"), (math.sqrt(G * drop / 100), "KE written as m v^2")],
                      data, "medium", "v = sqrt(2 g drop / 1.4)."))
    margin = drop / need - 1
    if abs(margin) < 0.06:
        refs.append({"ask": "loop_ok", "reason": "within 6 percent of the minimum"})
    else:
        ok = margin > 0
        key = "Yes: the drop is more than the minimum needed" if ok else "No: the drop is less than the minimum needed"
        wrong = [("No: the drop is less than the minimum needed" if ok else "Yes: the drop is more than the minimum needed", "Compare the drop with 2.7 times the center-path radius."),
                 ("Yes: any ball that reaches the Loop completes it", "Contact at the top needs enough speed."),
                 ("It cannot be told without the ball's mass", "The mass cancels from the energy equation.")]
        items.append(_mc("profile", "loops_forces", "loop_ok", f"The Loop's center path has a radius of {Rc} cm (its top is {2 * Rc} cm above its bottom, measured at the ball's center). The solid sphere (I = 2/5 m r^2) is released from rest at the 'Release' height "
                         f"and rolls without slipping with no losses. Does it stay in contact with the track over the top?", key, ok, wrong, rng, data, 3.0, "hard", f"Minimum starting center height above the bottom position {need:.1f} cm; the ball starts {drop:.1f} cm above it."))
    return items, refs


# ----------------------------------------------------------------------------- lever drawn to scale
def gen_lever(rng):
    f, l, e = rng.sample([3, 6, 9, 13, 18, 24], 3)
    return {"f": f, "l": l, "e": e}


def items_lever(data, rng):
    f, l, e = data["f"], data["l"], data["e"]
    cls = _guard(D.lever_class, f, l, e)
    names = {1: "First-class", 2: "Second-class", 3: "Third-class"}
    items, refs = [], []
    items.append(_mc("lever", "elevators", "class", "Which class of lever is drawn?", names[cls], cls,
                     [(names[c], "The class is named by which of fulcrum, load and effort lies in the middle.") for c in (1, 2, 3) if c != cls] + [("It is a wheel and axle", "The drawing is a bar on a pivot.")],
                     rng, data, 2.0, "easy", "The middle point names the class."))
    ima = abs(e - f) / abs(l - f)
    items.append(_num("lever", "elevators", "ima", "What is the ideal mechanical advantage of this lever (IMA = effort arm / load arm, each measured from the fulcrum)? Give the number only, to two decimal places.",
                      ima, 2, 3, [(abs(l - f) / abs(e - f), "inverted"), (e / l, "positions used instead of arms from the fulcrum"), (abs(e - f) + abs(l - f), "arms added")], data, "medium", f"Effort arm {abs(e - f)} cm, load arm {abs(l - f)} cm; IMA = {abs(e - f)}/{abs(l - f)} = {ima:.2f}."))
    if abs(l - f) >= 12:
      items.append(_num("lever", "elevators", "effort_move", "To raise the load 10 cm in an ideal, friction-free lever, how far must the effort point move? Give the number only, in centimeters, to one decimal place.",
                      ima * 10, 1, 3, [(10 / ima, "load distance divided by the IMA"), (10 * ima * ima, "IMA squared"), (10 + ima, "added")], data, "medium", "IMA = effort arm / load arm = effort distance / load distance, so effort distance = IMA x 10 cm."))
    return items, refs


# ----------------------------------------------------------------------------- a circular loop to scale
def gen_loopgeom(rng):
    R = round(rng.uniform(5.2, 11.4), 1)
    if abs(2 * R - round(2 * R)) < 0.05:
        raise Refuse("height almost a whole number")
    return {"R_cm": R, "H_cm": round(2 * R, 1), "r_cm": rng.choice([0.8, 1.0, 1.25])}


def items_loopgeom(data, rng):
    R, H, r = data["R_cm"], data["H_cm"], data["r_cm"]
    items, refs = [], []
    ht = D.to_tenths(H)
    items.append(_num("loopgeom", "scoring", "loop_score", "The ball completes this Loop, whose POI is at the bottom and whose height is labeled. Using rule 5.g, what is the Loop Score? Give the number only, in points.",
                      D.loop_score(ht), 0, 3, [(3 * H, "height not rounded down to whole centimeters"), (3 * math.ceil(H), "height rounded up"), (3 * R, "radius used instead of the height")], data, "medium", "3 x whole cm of height."))
    rc = (R - r) / 100
    need = _guard(D.loop_min_drop, rc, D.K_SOLID) * 100
    items.append(_num("loopgeom", "loops_forces", "min_drop", f"A solid sphere of radius {r} cm (I = 2/5 m r^2) is released from rest and rolls without slipping, with no losses, on the inside of this circular Loop, so its center follows a circle of radius (inside radius - ball radius). "
                      f"What is the least drop of the ball's center from release to the bottom of the Loop that keeps it on the track over the top? Give the number only, in centimeters, to one decimal place.",
                      need, 1, 4, [(2.7 * R, "the ball's radius ignored"), (2 * (R - r), "just the height of the center path"), (2.5 * (R - r), "spin energy ignored")], data, "hard", "H = 2.7 Rc."))
    return items, refs


# ----------------------------------------------------------------------------- where the time goes
def gen_segments(rng):
    T = rng.choice([40, 45, 50, 55])
    names = ["Drop", "Switchbacks", "Elevator", "Slow trough"]
    secs = [round(rng.uniform(2, 9), 1) for _ in names]
    secs[1] = round(rng.uniform(10, 20), 1)
    secs[3] = round(rng.uniform(10, 16), 1)
    total = round(sum(secs), 1)
    if abs(total - T) < 3 or total >= 2 * T - 2 or not D.time_reading_safe(int(round(total * 100)), T):
        raise Refuse("total not clearly different from the target or reading-dependent")
    return {"segments": list(zip(names, secs)), "target_s": T}


def items_segments(data, rng):
    segs, T = data["segments"], data["target_s"]
    total = round(sum(s for _, s in segs), 1)
    cs = int(round(total * 100))
    items, refs = [], []
    items.append(_num("segments", "slopes_time", "total", "The bars show the time the ball spends in each part of one run. What is the Run Time? Give the number only, in seconds, to one decimal place.", total, 1, 2,
                      [(total - segs[2][1], "Elevator time left out"), (max(s for _, s in segs), "the longest part only"), (total / len(segs), "the average part")], data, "easy", "Add the parts."))
    ts = _guard(D.time_score, cs, T)
    if ts > 0:
        items.append(_num("segments", "scoring", "time_score", f"The Target Time is {T} s and the ball finishes at the end of the last bar. Using rule 5.e, what is the Time Score? Give the number only, in points.", ts, 0, 3,
                          [(5 * int(total), "all full seconds counted as bonus"), (5 * min(int(total), T), "penalty ignored"), (5 * abs(int(total) - T), "only the distance from the target")], data, "medium",
                          f"Run Time {total} s completes {int(total)} full seconds (rounded down): bonus 5 x {min(int(total), T)}, penalty 5 x {max(0, int(total) - T)}."))
    gap = abs(T - total)
    items.append(_num("segments", "tuning", "gap", f"The Target Time is {T} s. By how many seconds must the Run Time change to equal the Target Time? Give the number only, in seconds, to one decimal place.", gap, 1, 2,
                      [(T, "the target itself"), (T + total, "target and run added"), (gap * 2, "twice the gap")], data, "easy", "|target - total|."))
    return items, refs


KINDS = {
    "calib": (gen_calib, items_calib), "runlog": (gen_runlog, items_runlog), "envelope": (gen_envelope, items_envelope),
    "scoresheet": (gen_scoresheet, items_scoresheet), "profile": (gen_profile, items_profile), "lever": (gen_lever, items_lever),
    "loopgeom": (gen_loopgeom, items_loopgeom), "segments": (gen_segments, items_segments),
}
