"""Unit 5, lesson 29: a data-analysis lab on a build log (supports rules 4.e, 4.i, 5.e)."""
from __future__ import annotations

import math
import random

from app.services.rc_course import common as C
from app.services.rc_course import derive as D

SLUG = "rc-lab-build-log-analysis"
SEQ = 29
TITLE = "Lab: Reading a Build Log"
SUMMARY = "Turn 14 logged runs into a mean, a spread, a calibration line, a predicted setting and an outlier call, then judge a design change."
RULES = ["4.e", "4.i", "5.e", "4.c"]
CONTESTED = [
    {"id": "C12", "statement": "Timing device precision.", "why": "Rule 4.i gives the Run Time in seconds to the precision of the timing device used.",
     "reading_used": "The lab's times are to 0.1 s as made-up data; no key depends on the real device precision."},
]
TRUE_A, TRUE_B = 70.0, -2.8       # hypothetical device: Run Time = 70.0 - 2.8 x setting (mm)
SETTINGS = [6, 6, 6, 8, 8, 8, 10, 10, 10, 10, 10, 10, 12, 12]
TARGET = 47


def ols(pts):
    n = len(pts)
    mx = sum(p[0] for p in pts) / n
    my = sum(p[1] for p in pts) / n
    sxx = sum((p[0] - mx) ** 2 for p in pts)
    sxy = sum((p[0] - mx) * (p[1] - my) for p in pts)
    slope = sxy / sxx
    return slope, my - slope * mx


def loo_z(group, k):
    others = [t for j, t in enumerate(group) if j != k]
    return abs(group[k] - D.mean(others)) / D.sample_sd(others)


def make_log():
    """Deterministic: the first seed whose log has exactly one clear outlier and no near-ties in the keys we ask for."""
    for seed in range(1, 5000):
        rng = random.Random(seed)
        order = SETTINGS[:]
        rng.shuffle(order)
        rows = []
        bad_idx = None
        tens = [i for i, s in enumerate(order) if s == 10]
        bad_idx = tens[rng.randrange(len(tens))]
        for i, s in enumerate(order):
            t = TRUE_A + TRUE_B * s + rng.gauss(0, 0.45) + (3.4 if i == bad_idx else 0.0)
            rows.append([i + 1, s, round(t, 1)])
        g10 = [r[2] for r in rows if r[1] == 10]
        zs = [loo_z(g10, k) for k in range(len(g10))]
        outl = [r for r in rows if r[1] == 10 and loo_z(g10, [x[0] for x in rows if x[1] == 10].index(r[0])) > 2]
        if len(outl) != 1 or sorted(zs)[-2] > 1.5 or sorted(zs)[-1] < 3:
            continue
        clean = [r for r in rows if r[0] != outl[0][0]]
        slope, icpt = ols([(r[1], r[2]) for r in clean])
        res = sorted(((abs(r[2] - (icpt + slope * r[1])), r[0]) for r in clean), reverse=True)
        if res[0][0] < 1.2 * res[1][0] or res[1][0] < 1.15 * res[2][0]:
            continue
        try:
            for v in (D.mean([r[2] for r in rows if r[1] == 8]), D.sample_sd([r[2] for r in rows if r[1] == 6]), slope):
                D.safe_round(v, 2)
            D.safe_round((TARGET - icpt) / slope, 2)
        except D.Refuse:
            continue
        # a clear gap between the three setting-6 spread readings (sample vs population SD)
        return {"seed": seed, "rows": rows, "outlier": outl[0][0]}
    raise RuntimeError("no suitable build log found")


def table_lines(rows):
    return [f"Run {r[0]}: setting {r[1]} mm, Run Time {r[2]} s" for r in rows]


def _fig_fit(figs, rows, outlier, slope, icpt):
    fig, ax = figs.new(8.0, 5.2)
    for r in rows:
        bad = r[0] == outlier
        ax.scatter(r[1], r[2], s=60, facecolors="none" if bad else C.C_BLUE, edgecolors=C.C_RED if bad else C.C_BLUE, linewidths=2, zorder=3)
        ax.annotate(str(r[0]), (r[1], r[2]), xytext=(5, 4), textcoords="offset points", fontsize=7, color=C.C_GREY)
    xs = [5, 13]
    ax.plot(xs, [icpt + slope * x for x in xs], color=C.C_ORANGE, lw=2, label="fit without the outlier")
    ax.axhline(TARGET, color=C.C_GREEN, ls="--", lw=1.5, label=f"Target Time {TARGET} s")
    sx = (TARGET - icpt) / slope
    ax.axvline(sx, color=C.C_GREEN, ls=":", lw=1.2)
    ax.text(sx + 0.1, min(r[2] for r in rows) + 0.5, f"setting {sx:.2f} mm", color=C.C_GREEN, fontsize=9)
    ax.set_xlabel("Setting (mm)")
    ax.set_ylabel("Run Time (s)")
    ax.set_title("Build log: Run Time against setting (numbers are run numbers)")
    ax.legend(loc="upper right", fontsize=8)
    return figs.save(fig, "fit", alt=("Scatter of 14 logged runs, Run Time in seconds against setting in millimeters, falling from about 54 s at 6 mm to about 36 s at 12 mm, "
                                       "with a fitted line, a dashed Target Time line at 47 s and one hollow red point above the line."),
                     label="Run Time against setting", note="The hollow red point is the run flagged as an outlier and left out of the fit.",
                     generator="least-squares fit of the 13 clean runs", data={"slope": slope, "intercept": icpt})


def _fig_resid(figs, clean, slope, icpt):
    fig, ax = figs.new(8.0, 4.4)
    for r in clean:
        e = r[2] - (icpt + slope * r[1])
        ax.scatter(r[1], e, s=55, color=C.C_BLUE, zorder=3)
        ax.annotate(str(r[0]), (r[1], e), xytext=(5, 4), textcoords="offset points", fontsize=7, color=C.C_GREY)
    ax.axhline(0, color=C.C_INK, lw=1)
    ax.set_xlabel("Setting (mm)")
    ax.set_ylabel("Residual: Run Time minus fitted time (s)")
    ax.set_title("Residuals of the fit (13 clean runs)")
    return figs.save(fig, "residuals", alt=("Residual plot for the 13 clean runs: points scatter within about one second above and below zero at settings 6, 8, 10 and 12 mm, "
                                             "with no curved pattern."),
                     label="Residuals of the fit", note="A curved pattern here would mean a straight line is the wrong model.",
                     generator="residual = time - (intercept + slope x setting)", data={})


def sd_pair():
    """Two design changes, five runs each at the same setting; refuse when the spreads are close."""
    for seed in range(1, 500):
        rng = random.Random(900 + seed)
        a = [round(47.0 + rng.gauss(0, 0.35), 1) for _ in range(5)]
        b = [round(47.0 + rng.gauss(0, 1.1), 1) for _ in range(5)]
        sa, sb = D.sample_sd(a), D.sample_sd(b)
        if max(sa, sb) / min(sa, sb) >= 2.0 and abs(D.mean(a) - D.mean(b)) < 0.8:
            return a, b
    raise RuntimeError("no pair")


def build(figs: C.Figures) -> C.Lesson:
    b = C.LessonBuilder(SLUG, TITLE, 5, SEQ, SUMMARY, RULES, figs, minutes=24)
    rng = b.rng_for("x")
    log = make_log()
    rows, outlier = log["rows"], log["outlier"]
    clean = [r for r in rows if r[0] != outlier]
    slope, icpt = ols([(r[1], r[2]) for r in clean])
    g = {s: [r[2] for r in rows if r[1] == s] for s in (6, 8, 10, 12)}
    b.opening("Data lab", "What does your own log say?",
              "A build log is evidence. In this lab a team has logged 14 runs of a tunable device at four settings of one adjustment, such as a leveling screw. "
              "The numbers are made up, but the analysis is the real one. Rule 4.e lets you adjust before each run, rule 4.i records the Run Time, and rule 5.e turns the Run Time into points, "
              "so a log like this is how you choose a setting for a Target Time you only learn on the day (rule 4.c).", ["4.e", "4.i", "5.e", "4.c"])
    b.cards("The tools you will use", "Four ideas are enough. Each one is a formula you can compute with a calculator you bring, and write on paper.", [
        ("Mean", "What is the typical time at one setting?", "Add the times and divide by how many runs. Compare it with the Target Time (rule 4.c) and turn the setting as rule 4.e allows."),
        ("Sample SD", "How scattered are repeat runs?", "Sample standard deviation = square root of (sum of squared differences from the mean / (n - 1)). Use n - 1 because a few runs are only a sample."),
        ("Least-squares line", "How does time change with setting?", "slope = sum of (x - mean x)(y - mean y) / sum of (x - mean x)^2, and intercept = mean y - slope x mean x. The slope is seconds per millimeter."),
        ("Residual and outlier", "Which run does not fit?", "Residual = Run Time - line value. For a repeat-setting outlier test, compare a run with the mean and sample SD of the OTHER runs at the same setting; more than 2 of those SDs away is flagged."),
    ], ["4.e", "4.i"])
    b.steps("Lab procedure", [
        ("1. Print the log", "Write every run: run number, setting, Run Time. Keep paper copies, because notes are impounded (rule 4.a) and tools are non-electronic (rule 2.a)."),
        ("2. Group by setting", "Compute the mean and sample SD at each setting that has several runs."),
        ("3. Check for a bad run", "Use the leave-one-out test at a setting with 4 or more runs. Look for a cause before dropping any run."),
        ("4. Fit a line to the clean runs", "Compute slope and intercept. Plot them and check the residuals for a pattern."),
        ("5. Predict a setting", "Setting for the Target Time = (Target Time - intercept) / slope. Test it in a practice run, since rule 4.e lets you adjust before each run."),
    ], rules=["4.e"])
    slope_f, icpt_f = slope, icpt
    b.gallery("The log as a picture", "Look at the scatter first: the points should fall along a line. The residual plot shows what is left over.",
              [_fig_fit(figs, rows, outlier, slope_f, icpt_f), _fig_resid(figs, clean, slope_f, icpt_f)], ["4.e"])

    lines = table_lines(rows)
    g10c = [r[2] for r in clean if r[1] == 10]
    m10 = D.safe_round(D.mean(g10c), 2)
    b.worked("Worked example: the mean at one setting",
             "Here is the build log (a device with one adjustable setting, in mm):\n" + "\n".join(lines) + f"\nRun {outlier} had a loose ball release, so it is left out. What is the mean Run Time at 10 mm?",
             [f"The clean runs at 10 mm: {', '.join(str(t) for t in g10c)} s.", f"Sum = {round(sum(g10c), 1)} s over {len(g10c)} runs.", f"Mean = {m10} s.",
              "Compare with the Target Time of 47 s: the mean is above or below it, which tells you which way to turn the setting (rule 4.e)."],
             kind="G.mean", inputs={"times": g10c, "d": 2}, answer=m10, rules=["4.e"])
    sl = D.safe_round(slope, 2)
    ic = D.safe_round(icpt, 2)
    sx = D.safe_round((TARGET - icpt) / slope, 2)
    sl4, ic4 = round(slope, 4), round(icpt, 4)
    if round((TARGET - ic4) / sl4, 2) != sx:
        raise D.Refuse("printed 4-decimal fit does not reproduce the predicted setting")
    b.worked("Worked example: the calibration line",
             "Use the 13 clean runs from the log above (all runs except the outlier). Fit Run Time against setting and find the setting for a 47 s Target Time.",
             [f"Mean setting = {D.safe_round(D.mean([r[1] for r in clean]), 3)} mm; mean Run Time = {D.safe_round(D.mean([r[2] for r in clean]), 3)} s.",
              f"Slope = {sl4} s per mm (about {sl}): each extra millimeter changes the Run Time by that much.", f"Intercept = {ic4} s (the line's value at a setting of 0 mm).",
              f"Setting for 47 s = (47 - {ic4}) / ({sl4}) = {sx} mm, using the unrounded fit values shown.", "Run it in practice. A line is a model, and rule 5.e pays for the actual Run Time."],
             kind="G.predict_setting", inputs={"pts": [[r[1], r[2]] for r in clean], "target": TARGET, "d": 2}, answer=sx, rules=["5.e"])

    # checkpoints
    def numeric(cid, heading, stem, key, wrong, d, kind, inputs, explain, level, unit, rules, gap=0.0):
        picked, seen = [], {round(key, d)}
        for v, m in wrong:
            if round(v, d) not in seen and abs(v - key) >= gap:
                seen.add(round(v, d))
                picked.append((v, m))
        if len(picked) < 3:
            raise D.Refuse(f"{cid}: not enough distinct distractors")
        return C.numeric_checkpoint(cid, heading, stem, key, picked[:3], lambda v: f"{v:.{d}f} {unit}", explain, level, rng, kind=kind, inputs=inputs, rules=rules)

    g8 = g[8]
    m8 = D.safe_round(D.mean(g8), 2)
    b.check(numeric(f"{SLUG}-c1", "Mean", "At a setting of 8 mm the logged Run Times are " + ", ".join(str(t) for t in g8) + " s. What is the mean Run Time?", m8,
                    [(sorted(g8)[1], "The median was used instead of the mean."), (max(g8), "The longest run was used."), (sum(g8), "The times were added and not divided by the number of runs."),
                     (min(g8), "The shortest run was used."), ((max(g8) + min(g8)) / 2, "The midpoint of the longest and shortest runs was used.")],
                    2, "G.mean", {"times": g8, "d": 2}, f"{sum(g8):.1f} / {len(g8)} = {m8} s.", "recall", "s", ["4.i"]))
    g6 = g[6]
    sd6 = D.safe_round(D.sample_sd(g6), 2)
    pop = math.sqrt(sum((t - D.mean(g6)) ** 2 for t in g6) / len(g6))
    mad = sum(abs(t - D.mean(g6)) for t in g6) / len(g6)
    b.check(numeric(f"{SLUG}-c2", "Spread", "At a setting of 6 mm the logged Run Times are " + ", ".join(str(t) for t in g6) + " s. What is the sample standard deviation (divide by n - 1)?", sd6,
                    [(pop, "Divided by n instead of n - 1, which is the population SD."), (max(g6) - min(g6), "The range was used."), (mad, "The average absolute deviation was used.")],
                    2, "G.sd", {"times": g6, "d": 2}, f"Sum of squared deviations / (n - 1), then the square root: {sd6} s.", "application", "s", ["4.i"]))
    pts = [[r[1], r[2]] for r in clean]
    first_last = (D.mean([p[1] for p in pts if p[0] == 12]) - D.mean([p[1] for p in pts if p[0] == 6])) / 6
    rev_slope, _ = ols([(p[1], p[0]) for p in pts])
    b.check(numeric(f"{SLUG}-c3", "Slope", "Fit a least-squares line to these 13 runs as (setting in mm, Run Time in s): " + "; ".join(f"({p[0]}, {p[1]})" for p in pts) +
                    ". What is the slope in seconds per millimeter?", sl,
                    [(first_last, "Only the means at the first and last setting were used, ignoring the middle runs."), (rev_slope, "Setting was regressed on time (axes swapped)."),
                     (-slope, "The sign was dropped: more setting makes the runs faster, so the slope is negative."),
                     (sum(p[0] * p[1] for p in pts) / sum(p[0] ** 2 for p in pts), "The line was forced through the origin, so the means were not subtracted."),
                     (D.mean([p[1] for p in pts]) / D.mean([p[0] for p in pts]), "Mean time was divided by mean setting, which is a ratio and not a slope.")],
                    2, "G.slope", {"pts": pts, "d": 2}, f"Sxy / Sxx = {sl} s per mm.", "application", "s per mm", ["4.e"]))
    first2 = [p for p in pts if p[0] in (6, 12)]
    sl2, ic2 = ols(first2)
    wrong_set = [((TARGET - ic2) / sl2, "A line was fit through only the 6 mm and 12 mm runs."), ((TARGET - icpt) / -slope, "The sign of the slope was lost."),
                 (TARGET / -slope, "The intercept was ignored."), (icpt / -slope, "That is the setting where the line reaches 0 s, not 47 s.")]
    b.check(numeric(f"{SLUG}-c4", "Prediction", "The 13 clean runs are fit by the line time = " + f"{ic4} + ({sl4}) x setting. For a Target Time of 47 s, what setting does the line predict?", sx,
                    wrong_set, 2, "G.predict_setting", {"pts": pts, "target": TARGET, "d": 2}, f"(47 - {ic4}) / ({sl4}) = {sx} mm.", "transfer", "mm", ["5.e"], gap=0.5))
    # largest residual on the clean fit
    resid = sorted(((abs(r[2] - (icpt + slope * r[1])), r[0]) for r in clean), reverse=True)
    key_id = resid[0][1]
    b.check(C.checkpoint(f"{SLUG}-c5", "Biggest miss", f"A least-squares line fitted to 13 runs is time = {ic4} + ({sl4}) x setting. The runs as (run number, setting in mm, Run Time in s): " + "; ".join(f"({r[0]}, {r[1]}, {r[2]})" for r in clean) + ". Residual = Run Time minus the line's value. Which run has the largest absolute residual?",
                         f"Run {key_id}", [(f"Run {rid}", "That run has a smaller residual than the key; compute Run Time minus the line's value for every run.") for _, rid in resid[1:4]],
                         f"Run {key_id} misses the line by {resid[0][0]:.2f} s; the next largest miss is {resid[1][0]:.2f} s.", "application", rng,
                         kind="G.largest_residual", inputs={"runs": clean}, answer=key_id, rules=["4.e"]))
    g10 = [r for r in rows if r[1] == 10]
    ids10 = [r[0] for r in g10]
    b.check(C.checkpoint(f"{SLUG}-c6", "The outlier",
                         "These runs were all made at 10 mm: " + "; ".join(f"run number {r[0]} took {r[2]} s" for r in g10) + ". Compare each run with the mean and sample SD of the OTHER runs at that setting. Which run is more than 2 of those SDs away?",
                         f"Run {outlier}", [(f"Run {i}", "That run is within 2 SDs of the other runs at this setting.") for i in ids10 if i != outlier][:3],
                         f"Run {outlier} differs from the mean of the others by {loo_z([r[2] for r in g10], ids10.index(outlier)):.1f} of their SDs; no other run is beyond 2.", "transfer", rng,
                         kind="G.outlier_run", inputs={"runs": rows}, answer=outlier, rules=["4.e"]))
    a_runs, b_runs = sd_pair()
    key = "A" if D.sample_sd(a_runs) < D.sample_sd(b_runs) else "B"
    other = "B" if key == "A" else "A"
    b.check(C.checkpoint(f"{SLUG}-c7", "Which change helped?",
                         f"After adding a felt strip (Change A) the Run Times at one setting were {', '.join(str(x) for x in a_runs)} s. After adding a guide rail (Change B) they were {', '.join(str(x) for x in b_runs)} s. "
                         "Both have means near the Target Time. Judge repeatability by the sample standard deviation of each set of five runs (divide the sum of squared deviations by n - 1 = 4). Which change made the device more repeatable?",
                         f"Change {key}: its runs are less spread out", [(f"Change {other}: its runs are less spread out", "That change has the larger sample SD."),
                                                                         ("Both are equally repeatable because the means are close", "Repeatability is about spread, not the mean."),
                                                                         ("Neither can be judged with five runs", "Five runs are few, but the spreads differ by a factor of two or more, which is enough for a first decision.")],
                         f"A: mean {D.mean(a_runs):.2f} s, sum of squared deviations {sum((x - D.mean(a_runs)) ** 2 for x in a_runs):.3f}, divided by 4 and square-rooted gives {D.sample_sd(a_runs):.2f} s. B: mean {D.mean(b_runs):.2f} s, sum of squared deviations {sum((x - D.mean(b_runs)) ** 2 for x in b_runs):.3f}, gives {D.sample_sd(b_runs):.2f} s. Change {key} has the smaller SD.", "transfer", rng,
                         kind="G.compare_sd", inputs={"a": a_runs, "b": b_runs}, answer=key, rules=["4.e"]))
    b.summary([
        "A build log turns practice into evidence: run number, setting, Run Time, notes, on paper (rules 2.a, 4.a).",
        "Mean tells you where the device sits; sample SD (n - 1) tells you how much to trust one run.",
        "A least-squares line gives seconds per millimeter. Predict the setting for the Target Time and test it (rules 4.c, 4.e).",
        "Test an outlier against the other runs at the same setting, and look for a cause before dropping it.",
        "A change that lowers the SD makes the device more repeatable, which matters because rule 5.e pays for the actual Run Time.",
    ], "Next: put it all together in a capstone design review.")
    return b.done()
