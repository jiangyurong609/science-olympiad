"""Unit 3, lesson 21: calibration runs, interpolation to a revealed target, and the confirm run."""
from __future__ import annotations

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course.lessons import _h_e as H

SLUG = "rc-tune-calibration-table"
SEQ = 21
TITLE = "Calibration: A Table That Turns a Target Into a Setting"
SUMMARY = ("Practice runs at known settings become a table. When the Target Time is revealed, interpolate to a setting, "
           "make a confirm run, and correct by the measured error divided by the sensitivity.")
RULES = ["4.c", "4.c.reveal", "4.d", "4.e", "4.h", "4.a", "2.a", "5.e"]
CONTESTED = [
    {"id": "C15", "statement": "The trough model (hypothetical Crr 0.010, solid ball, fixed 22 s of other track) that generates the tables is not a measurement.",
     "why": "Real tracks must be measured; no real rolling-resistance value is claimed.", "reading_used": "All table values are supposed teaching data."},
]

S_M, CRR, K, FIXED = 0.6, 0.010, D.K_SOLID, 22.0


def model_total(r_mm):
    return FIXED + H.trough_time(S_M, r_mm / 600.0, CRR, K)


TABLE = [(r, round(model_total(r), 1)) for r in (6.4, 6.6, 6.8, 7.0, 7.2)]


def piecewise(pts, x):
    pts = sorted(pts)
    for (x0, t0), (x1, t1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            return t0 + (t1 - t0) * (x - x0) / (x1 - x0)
    raise D.Refuse("outside the calibrated settings")


def valid_table(pts, target):
    xs = [p[0] for p in pts]
    ts = [p[1] for p in sorted(pts)]
    if len(set(xs)) != len(xs):
        return "two runs share a setting"
    mono = all(b < a for a, b in zip(ts, ts[1:])) or all(b > a for a, b in zip(ts, ts[1:]))
    if not mono:
        return "the times do not fall steadily as the setting rises"
    if not (min(ts) < target < max(ts)):
        return "the target is outside the calibrated times"
    return None


def _fig_curve(figs, target, x_t):
    fig, ax = figs.new(8.0, 5.0)
    xs = [6.3 + 0.01 * i for i in range(100)]
    ax.plot(xs, [model_total(x) for x in xs], color=C.C_GREY, ls="--", lw=1.5, label="what the track really does")
    ax.plot([p[0] for p in TABLE], [p[1] for p in TABLE], "o-", color=C.C_BLUE, lw=2, label="calibration runs and straight links")
    ax.axhline(target, color=C.C_ORANGE, ls=":", lw=1.6)
    ax.axvline(x_t, color=C.C_GREEN, lw=1.6)
    ax.plot([x_t], [target], "s", color=C.C_GREEN, ms=8)
    ax.text(6.31, target + 0.3, f"Target Time {target} s", color=C.C_ORANGE)
    ax.text(x_t + 0.02, 37.2, f"interpolated setting\n{x_t:.3f} mm", color=C.C_GREEN)
    ax.set_xlabel("Leveling setting: rise over 600 mm (mm)")
    ax.set_ylabel("Run Time (s)")
    ax.set_title("Calibration table and interpolation to a revealed target")
    ax.legend(loc="upper right", fontsize=8.5)
    return figs.save(fig, "curve", alt="Run Time falls from 38 to 31.3 seconds as the leveling setting rises from 6.4 to 7.2 millimeters; five measured points joined by straight lines sit on a dashed true curve, and a green marker shows the setting for a 34 second target.",
                     label="Calibration points and the setting for a target", note="Straight links between measured points are close to the true curve where the points are close together.",
                     generator="model_total at five settings, linear links, interpolation")


def _fig_resid(figs, errs, target):
    fig, ax = figs.new(7.0, 4.4)
    labels = ["Interpolated\nsetting", "After 1st\ncorrection", "After 2nd\ncorrection"]
    ax.bar(labels[:len(errs)], errs, color=[C.C_ORANGE, C.C_BLUE, C.C_GREEN][:len(errs)])
    for i, e in enumerate(errs):
        ax.text(i, e + max(errs) * 0.02, f"{e:.2f} s", ha="center")
    ax.set_ylabel("Miss: |Run Time - Target Time| (s)")
    ax.set_xlabel(f"Confirm runs for a {target} s target")
    ax.set_ylim(0, max(errs) * 1.15)
    ax.set_title("Each confirm run shrinks the miss")
    return figs.save(fig, "residual", alt=f"Three bars of the miss from a {target} second Target Time, shrinking from the interpolated setting through the first and second corrections.",
                     label="The miss after each confirm run", note="Supposing the track runs 1.6 s slower on the day than when it was calibrated, each correction is (target - measured time) divided by the local sensitivity.",
                     generator="repeated secant-style correction on the model")


def _fig_extrap(figs):
    fig, ax = figs.new(8.0, 5.0)
    xs = [6.06 + 0.01 * i for i in range(140)]
    ax.plot(xs, [model_total(x) for x in xs], color=C.C_GREY, ls="--", lw=1.5, label="what the track really does")
    ax.plot([p[0] for p in TABLE], [p[1] for p in TABLE], "o-", color=C.C_BLUE, lw=2, label="calibrated range")
    (x0, t0), (x1, t1) = TABLE[0], TABLE[1]
    ex = [6.0 + 0.01 * i for i in range(0, 41)]
    ax.plot(ex, [t0 + (t1 - t0) * (x - x0) / (x1 - x0) for x in ex], color=C.C_RED, lw=1.6, label="straight-line guess beyond the table")
    ax.axvspan(6.4, 7.2, color=C.C_BLUE, alpha=0.08)
    ax.set_ylim(28, 56)
    ax.set_xlabel("Leveling setting: rise over 600 mm (mm)")
    ax.set_ylabel("Run Time (s)")
    ax.set_title("Outside the calibrated range, the straight line is wrong")
    ax.legend(loc="upper right", fontsize=8.5)
    return figs.save(fig, "extrapolation", alt="A shaded calibrated range from 6.4 to 7.2 millimeters where measured points follow the true curve, and a red straight line extended to lower settings that falls well below the true curve, which climbs steeply.",
                     label="Why not to extrapolate", note="The true time rises faster than the straight line at low settings, so a guess outside the table misses by seconds.",
                     generator="model_total versus extended first calibration segment")


def build(figs: C.Figures) -> C.Lesson:
    b = C.LessonBuilder(SLUG, TITLE, 3, SEQ, SUMMARY, RULES, figs, minutes=22)
    rng = b.rng_for("cp")
    b.opening("Tuning", "Practice runs that pay off later",
              "Rule 4.c says the Target Time is revealed just before set-up, and rule 4.d gives 8 minutes with as many practice runs as you want. "
              "A calibration table is how you prepare: before the event you run the device at known settings and write down the Run Times. "
              "On the day you look up the setting for the Target Time instead of guessing.", ["4.c", "4.d"])
    b.cards("Parts of a calibration table",
            "A good table has a few clean features. Each one prevents a specific mistake.", [
                ("Settings and times", "What goes in each row?", "One knob setting (for example the leveling rise in mm) and the Run Time you measured at that setting. Several runs per setting, averaged, are better than one."),
                ("Strictly monotone", "Do the times fall steadily?", "If time falls every time the setting rises, a setting maps to exactly one time. A table whose times wobble cannot be used to look up a setting."),
                ("Covers the range", "Which targets can you reach?", "Interpolation works only between measured points. Plan the table to span the legal targets of rule 4.c (30 to 60 s)."),
                ("On paper (rules 4.a, 2.a)", "Where does it live?", "Data and notes are impounded with the device (rule 4.a), and tools must be non-electronic (rule 2.a). Write the setting for every legal target in advance so no arithmetic is needed on the day."),
            ], ["4.a", "2.a", "4.c"])
    b.steps("The algorithm for the day",
            [("1. Target revealed", "Read the Target Time (rule 4.c). Find the two table rows whose times bracket it."),
             ("2. Interpolate", "Setting = x0 + (target - t0) x (x1 - x0) / (t1 - t0), using those two rows."),
             ("3. Set and practice", "Make the adjustment allowed by rule 4.e and make a practice run, which rule 4.d allows as often as you like."),
             ("4. Correct", "Change the setting by (target - measured time) / sensitivity, where sensitivity is the slope in seconds per unit of setting."),
             ("5. Declare", "When the confirm run is close, declare the scorable run before it starts (rule 4.h).")],
            body="This is the whole procedure. Practice it until it takes a minute.", rules=["4.c", "4.d", "4.e", "4.h"])
    target = 34
    x_t = D.interpolate_setting([(r, t) for r, t in TABLE], target)
    f1 = _fig_curve(figs, target, x_t)
    # iterative corrections
    slope = (TABLE[2][1] - TABLE[1][1]) / (TABLE[2][0] - TABLE[1][0])
    OFFSET = 1.6   # suppose the track runs 1.6 s slower on the day than when it was calibrated
    r = x_t
    errs = [abs(model_total(r) + OFFSET - target)]
    for _ in range(2):
        r = r + (target - (model_total(r) + OFFSET)) / slope
        errs.append(abs(model_total(r) + OFFSET - target))
    f2 = _fig_resid(figs, errs, target)
    f3 = _fig_extrap(figs)
    b.gallery("From table to setting, and why to stay inside it", "Read the dashed true curve against the straight links. Then watch confirm-run corrections shrink a 1.6 s surprise, and see what a straight-line guess outside the table does.", [f1, f2, f3], ["4.c", "4.e"])

    (xa, ta), (xb, tb) = TABLE[1], TABLE[2]
    b.worked("Worked example: a target of 34 s",
             f"The table has {', '.join(f'{x:.1f} mm gives {t:.1f} s' for x, t in TABLE)}. The Target Time is 34 s (rule 4.c). What leveling setting should the team try first?",
             [f"The times 35.1 s and 33.3 s bracket 34 s, at settings {xa:.1f} mm and {xb:.1f} mm.",
              f"Fraction of the way: (35.1 - 34) / (35.1 - 33.3) = {(ta - target) / (ta - tb):.3f}.", f"Setting = {xa:.1f} + {(ta - target) / (ta - tb):.3f} x 0.2 = {x_t:.3f} mm.",
              f"The confirm run (rule 4.d) gives {model_total(x_t):.2f} s in this model, a miss of {abs(model_total(x_t) - target):.2f} s from straight-line interpolation."],
             kind="E.interp", inputs={"points": [list(p) for p in TABLE], "target": target}, answer=x_t, rules=["4.c", "4.d"])
    tm = 35.6
    adj = (34 - tm) / slope
    b.worked("Worked example: correcting after a confirm run",
             f"The local slope of the table is {slope:.1f} s per mm. A confirm run gives {tm} s for a 34 s target. What change in setting corrects it?",
             [f"Error = target - measured = 34 - {tm} = {34 - tm:.1f} s.", f"Change = error / slope = {34 - tm:.1f} / ({slope:.1f}) = {adj:+.3f} mm.",
              "The sign is positive, so the rise goes up and the time falls (the slope is negative).", "Adjusting is allowed between runs by rule 4.e."],
             kind="E.adjust", inputs={"target": 34, "measured": tm, "slope": slope}, answer=adj, rules=["4.e", "4.d"])

    # checkpoints
    pts1 = [(6.5, round(model_total(6.5), 1)), (6.7, round(model_total(6.7), 1)), (6.9, round(model_total(6.9), 1)), (7.1, round(model_total(7.1), 1))]
    T1 = 33.0
    x1 = D.interpolate_setting(pts1, T1)
    (xl, tl), (xh, th) = pts1[1], pts1[2]
    nearest = min(pts1, key=lambda p: abs(p[1] - T1))[0]
    b.check(H.num_cp(f"{SLUG}-c1", "Interpolate a setting",
                     "A team measured these Run Times at leveling settings (setting in mm: time in s): " + "; ".join(f"{x:.1f}: {t:.1f}" for x, t in pts1) + ". The Target Time is 33.0 s. "
                     "Using a straight line between the two bracketing rows, what setting should the team try?",
                     x1, [(nearest, "Used the nearest measured row instead of interpolating."), ((xl + xh) / 2, "Took the midpoint of the bracketing settings; 33.0 s is not halfway between the two times."),
                          (xl + (T1 - th) * (xh - xl) / (tl - th), "Measured the fraction from the wrong end, so the setting is mirrored.")],
                     3, "mm", f"Between {xl:.1f} mm ({tl:.1f} s) and {xh:.1f} mm ({th:.1f} s): setting = {xl:.1f} + ({tl:.1f} - 33.0) / ({tl:.1f} - {th:.1f}) x 0.2 = {x1:.3f} mm.",
                     "application", rng, "E.interp", {"points": [list(p) for p in pts1], "target": T1}, ["4.c"]))

    x2 = 6.75
    t2 = piecewise(TABLE, x2)
    nearest2 = min(TABLE, key=lambda p: abs(p[0] - x2))[1]
    avg2 = (TABLE[1][1] + TABLE[2][1]) / 2
    ext2 = TABLE[0][1] + (TABLE[1][1] - TABLE[0][1]) * (x2 - TABLE[0][0]) / (TABLE[1][0] - TABLE[0][0])
    b.check(H.num_cp(f"{SLUG}-c2", "Predict a time",
                     "A calibration table gives " + "; ".join(f"{x:.1f} mm: {t:.1f} s" for x, t in TABLE) + ". Using straight links between neighbors, what Run Time should a setting of 6.75 mm give?",
                     t2, [(nearest2, "Used the time of the nearest row without interpolating."), (avg2, "Averaged the two neighbors; 6.75 mm is three quarters of the way, not halfway."),
                          (ext2, "Extended the first segment instead of using the neighbors of 6.75 mm.")],
                     2, "s", f"6.75 is 0.75 of the way from 6.6 to 6.8: 35.1 + 0.75 x (33.3 - 35.1) = {t2:.2f} s.", "application", rng, "E.predict",
                     {"points": [list(p) for p in TABLE], "setting": x2}, ["4.d"]))

    tabs = {
        "Log A": [(6.4, 38.0), (6.6, 35.1), (6.8, 35.9), (7.0, 32.1)],
        "Log B": [(6.6, 35.1), (6.8, 33.3), (7.0, 32.1), (7.2, 31.3)],
        "Log C": [(6.4, 38.0), (6.6, 35.1), (6.8, 33.3), (7.0, 32.1)],
        "Log D": [(6.4, 38.0), (6.6, 35.1), (6.6, 34.8), (6.8, 33.3)],
    }
    Tt = 36.0
    reasons = {k: valid_table(v, Tt) for k, v in tabs.items()}
    good = [k for k, v in reasons.items() if v is None]
    if len(good) != 1:
        raise D.Refuse("exactly one table must be usable")
    stem_tabs = " ".join(f"{k} (setting mm: time s): " + ", ".join(f"{x:.1f}: {t:.1f}" for x, t in v) + "." for k, v in tabs.items())
    b.check(C.checkpoint(f"{SLUG}-c3", "Which log can you use?",
                         f"The Target Time is {Tt:.1f} s. Four calibration logs were recorded. {stem_tabs} Which log can be used to interpolate a setting for the target?",
                         good[0], [(k, f"This log cannot be used: {reasons[k]}.") for k in tabs if k != good[0]],
                         "A usable log has distinct settings, times that fall steadily, and a time range that brackets the target.", "application", rng,
                         kind="E.usable", inputs={"tables": {k: [list(p) for p in v] for k, v in tabs.items()}, "target": Tt}, answer=good[0], rules=["4.c", "4.d"]))

    tm2, T4, sl = 35.6, 34.0, -9.0
    adj4 = (T4 - tm2) / sl
    wrong4 = [(-adj4, "Flipped the sign: a time that is too long needs a higher rise, not a lower one."), ((T4 - tm2) * sl, "Multiplied the error by the slope instead of dividing."),
              ((tm2 - T4) / abs(sl) * 2, "Doubled the correction.")]

    def fmt4(v):
        return f"{v:+.3f} mm"
    D.safe_round(adj4, 3)
    b.check(C.numeric_checkpoint(f"{SLUG}-c4", "Correct after a confirm run",
                                 "On a confirm run the Run Time was 35.6 s but the Target Time is 34.0 s. Near this setting the table's slope is -9.0 seconds per mm of rise. By how much should the rise change?",
                                 adj4, H.pick(adj4, wrong4, fmt4), fmt4, "Change = (target - measured) / slope = (34.0 - 35.6) / (-9.0) = +0.178 mm.", "application", rng,
                                 kind="E.adjust", inputs={"target": T4, "measured": tm2, "slope": sl}, rules=["4.e"]))

    cands = [30, 34, 40, 48]
    ts = [t for _, t in TABLE]
    inside = [c for c in cands if min(ts) < c < max(ts)]
    if len(inside) != 1:
        raise D.Refuse("exactly one candidate inside")
    b.check(C.checkpoint(f"{SLUG}-c5", "Inside the table?",
                         "At a State tournament (Target Times in 2 s steps from 30 s to 60 s), a table's measured times run from 38.0 s (at 6.4 mm) down to 31.3 s (at 7.2 mm). Which of these legal Target Times can be reached by interpolating between its rows?",
                         f"{inside[0]} s", [(f"{c} s", f"{c} s is outside the measured times {min(ts):.1f} to {max(ts):.1f} s, so it would be extrapolation.") for c in cands if c != inside[0]],
                         "Interpolation needs a target strictly between two measured times.", "recall", rng, kind="E.in_range_cal",
                         inputs={"times": ts, "candidates": cands}, answer=inside[0], rules=["4.c"]))

    Tx = 30.0
    (xa2, ta2), (xb2, tb2) = TABLE[-2], TABLE[-1]
    slope_end = (tb2 - ta2) / (xb2 - xa2)
    x_ext = xb2 + (Tx - tb2) / slope_end
    wr = [(xb2 + (Tx - tb2) / ((TABLE[1][1] - TABLE[0][1]) / (TABLE[1][0] - TABLE[0][0])), "Used the slope of the first two rows instead of the last two."),
          (xb2, "Kept the last calibrated setting; it gives 31.3 s, not 30.0 s."),
          (xb2 + (tb2 - Tx) / slope_end, "Flipped the sign of the extension, moving the setting the wrong way.")]
    b.check(H.num_cp(f"{SLUG}-c6", "Extending the line past the table",
                     "A table ends with 7.0 mm: 32.1 s and 7.2 mm: 31.3 s (its first rows are 6.4 mm: 38.0 s and 6.6 mm: 35.1 s). The Target Time is 30.0 s, shorter than anything measured. "
                     "A team extends the straight line through the last two rows. What setting does that line give? (It is a guess outside the calibrated range, so confirm it with a run.)",
                     x_ext, wr, 3, "mm", f"Slope of the last two rows = {slope_end:.1f} s per mm; setting = 7.2 + (30.0 - 31.3) / ({slope_end:.1f}) = {x_ext:.3f} mm.", "transfer", rng,
                     "E.extrap_setting", {"points": [list(p) for p in TABLE], "target": Tx}, ["4.c", "4.e"]))
    b.summary([
        "A calibration table pairs settings with measured Run Times. It must have distinct settings and times that fall steadily, and it should span the 30 to 60 s targets (rule 4.c).",
        "On the day: interpolate to a setting, make a practice run (rule 4.d), correct by (target - measured) / sensitivity, then declare the scorable run (rule 4.h).",
        "Stay inside the calibrated range; a straight line beyond the table can miss by seconds.",
        "Data and notes are impounded paper (rule 4.a) and tools are non-electronic (rule 2.a), so write the setting for every legal target ahead of time.",
    ], "Next: how repeatable a setting is, and what the spread costs in points.")
    return b.done()
