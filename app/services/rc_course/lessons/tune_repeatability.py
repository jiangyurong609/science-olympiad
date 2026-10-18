"""Unit 3, lesson 22: run-to-run variation, the median of three timekeepers, and what spread costs in points."""
from __future__ import annotations

import statistics

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course.lessons import _h_e as H

SLUG = "rc-tune-repeatability"
SEQ = 22
TITLE = "Repeatability: Spread, the Median Clock and Where to Aim"
SUMMARY = ("A setting is only useful if it repeats. Measure the spread, see how the median of three timekeepers becomes the Run Time, "
           "and aim for the middle of the best second, because the Time Score is a staircase.")
RULES = ["4.i", "5.e", "5.e.i", "5.e.ii", "4.d", "5.b", "4.c"]
CONTESTED = [
    {"id": "C1", "statement": "'Every full second' (rule 5.e) is read here as whole seconds completed (rounding down). The manual gives no worked example.",
     "why": "A scoresheet could round differently.", "reading_used": "Stems that need it say 'count only whole seconds completed'; no key depends on another reading."},
    {"id": "C12", "statement": "Rule 4.i records the Run Time to the precision of the timing device used; the course does not assume a precision.",
     "why": "The manual does not say what the timers show.", "reading_used": "Examples use hundredths of a second as supposed readings."},
]

T = 45
TIGHT = [4510, 4550, 4580, 4530, 4570]          # spread within one second, centered near T + 0.5
WIDE = [4380, 4640, 4470, 4720, 4560]           # same average, much wider spread
RES_TIGHT = [-0.40, -0.15, 0.05, 0.20, 0.30]    # offsets (s) about an aim point; they sum to zero, so the aim is the average
RES_WIDE = [-1.2, -0.6, 0.0, 0.6, 1.2]   # also sums to zero


def score_runs(runs_cs, target=T):
    return [D.time_score(x, target) for x in runs_cs]


def mean_score_at(aim_s, res, target=T):
    cs = [int(round((aim_s + r) * 100)) for r in res]
    return statistics.fmean(score_runs(cs, target))


def s2(x_cs):
    return f"{x_cs / 100:.2f}"


def _fig_strip(figs):
    fig, ax = figs.new(8.0, 4.4)
    for y, (name, runs, col) in enumerate([("Setting B (wide)", WIDE, C.C_ORANGE), ("Setting A (tight)", TIGHT, C.C_BLUE)]):
        xs = [r / 100 for r in runs]
        ax.plot(xs, [y] * len(xs), "o", color=col, ms=9, label=f"{name}: mean {statistics.fmean(xs):.2f} s, SD {statistics.stdev(xs):.2f} s")
    ax.axvspan(T, T + 1, color=C.C_GREEN, alpha=0.22, label=f"best second ({T}.00 to {T}.99 s)")
    ax.axvline(T, color=C.C_GREY, ls="--", lw=1.2)
    ax.set_yticks([0, 1])
    ax.set_yticklabels(["B (wide)", "A (tight)"])
    ax.set_ylim(-0.7, 1.9)
    ax.set_xlabel("Run Time (s)")
    ax.set_ylabel("Setting")
    ax.set_title(f"Five runs of two settings, Target Time {T} s")
    ax.legend(fontsize=8.5, loc="upper left")
    return figs.save(fig, "strip", alt="Strip plot of five Run Times for two settings against a shaded best second from 45.00 to 45.99 seconds: setting A has all five dots inside the band, while setting B has the same average but dots on both sides well outside it.",
                     label="Spread of two settings", note="Both settings have almost the same mean. Only the tight one lands in the best second every time.",
                     generator="two lists of run times in hundredths of a second")


def _fig_aim(figs):
    fig, ax = figs.new(8.0, 4.6)
    aims = [T - 2 + 0.02 * i for i in range(200)]
    ax.plot(aims, [mean_score_at(a, RES_TIGHT) for a in aims], color=C.C_BLUE, lw=2.2, label="runs spread about 0.8 s")
    ax.plot(aims, [mean_score_at(a, RES_WIDE) for a in aims], color=C.C_ORANGE, lw=2.2, label="runs spread about 2.4 s")
    ax.axvspan(T, T + 1, color=C.C_GREEN, alpha=0.15)
    ax.set_xlabel("Aim point: average Run Time (s)")
    ax.set_ylabel("Average Time Score of five runs (points)")
    ax.set_title(f"Where to aim when the Target Time is {T} s")
    ax.legend(loc="lower center", fontsize=8.5)
    return figs.save(fig, "aim", alt="Two curves of average Time Score against aim point near 45 seconds: the narrow-spread curve peaks near 225 points at an aim of about 45.5 seconds, and the wide-spread curve peaks lower and is flatter, with the shaded best second marked.",
                     label="Average score against aim point", note="The tight setting earns the full 225 points when aimed at the middle of the best second; the wide one always loses points.",
                     generator="mean derive.time_score over offsets about each aim point")


def build(figs: C.Figures) -> C.Lesson:
    b = C.LessonBuilder(SLUG, TITLE, 3, SEQ, SUMMARY, RULES, figs, minutes=22)
    rng = b.rng_for("cp")
    b.opening("Tuning", "A setting you cannot repeat is a setting you cannot use",
              "A calibration table tells you the average time at a setting. The Run Time on the day is one draw from the spread around that average. "
              "Rule 5.b uses the better of your two scorable runs, and rule 5.e turns each Run Time into a staircase of points. This lesson shows how to measure the spread, "
              "how the Run Time is chosen from three timekeepers (rule 4.i), and where to aim so the staircase works for you.", ["5.b", "5.e", "4.i"])
    b.cards("Measuring variation",
            "Run the same setting several times. Four numbers describe what you see.", [
                ("Mean", "The average of the runs", "Add the times and divide by how many runs. It tells you where the setting is centered."),
                ("Range", "Largest minus smallest", "Quick to read, but one odd run stretches it."),
                ("Sample standard deviation (SD)", "Typical distance from the mean", "Find each run's difference from the mean, square them, add, divide by (runs - 1), then take the square root. Smaller SD means more repeatable."),
                ("Median of three (rule 4.i)", "The middle timer reading", "Three timekeepers are suggested, and the median of their times is recorded as the Run Time. One slow or fast timer is ignored."),
            ], ["4.i"])
    b.cards("Spread meets the staircase",
            "Rule 5.e gives 5 points per full second up to the Target Time and takes 5 per full second beyond it. Reading 'full second' as whole seconds completed (rounding down), "
            "every run from the Target Time up to one second past it earns the maximum, 5 x the Target Time. The manual gives no worked example, so confirm the rounding with the Event Supervisor.", [
                ("The best second", "Where the maximum lives", f"For a {T} s target, a run of {T}.00 to {T}.99 s scores {5 * T} points (5.e.i, 5.e.ii)."),
                ("Aim point", "Your average Run Time", "If your runs spread evenly about the aim, aim at the middle of the best second, not at the Target Time itself."),
                ("Why not aim at the target?", "The staircase is not symmetric", f"A run of {T - 1}.99 s scores {5 * (T - 1)}, five points less, while a run of {T}.99 s still scores {5 * T}. The edge at the Target Time is the dangerous side."),
                ("Spread costs points", "A wide setting always leaves the best second", "If the spread is wider than one second, some runs must land outside the best second wherever you aim."),
            ], ["5.e", "5.e.i", "5.e.ii"])
    b.steps("How a team can test repeatability",
            [("1. Fix one setting", "Pick a setting from the calibration table and do not touch the knobs (rule 4.e allows adjustment, so be strict about not adjusting during the test)."),
             ("2. Run five times", "Reset the ball to the Start Line each time. Record each Run Time on paper in the build log."),
             ("3. Compute", "Mean, range and sample SD."),
             ("4. Reduce variation first", "If the SD is over about a third of a second, look for sources of variation (a loose joint, a ball that bounces, an uneven release) before trying to tune the mean."),
             ("5. Then aim", "Move the mean to the middle of the best second for the Target Time (rule 4.c).")],
            body="Variation is a design problem. Tuning the mean is easy once the spread is small.", rules=["4.e", "4.c"])
    f1 = _fig_strip(figs)
    f2 = _fig_aim(figs)
    b.gallery("Same mean, different spread", "Look at which dots sit inside the shaded second, then at how the best aim point changes with the spread.", [f1, f2], ["5.e"])

    sd_runs = [4490, 4530, 4510, 4560, 4470]
    xs = [x / 100 for x in sd_runs]
    m = statistics.fmean(xs)
    devs = [(x - m) for x in xs]
    sd = statistics.stdev(xs)
    b.worked("Worked example: the sample SD of five runs",
             "Five runs of one setting took " + ", ".join(s2(x) for x in sd_runs) + " s. What is the sample standard deviation?",
             [f"Mean = {m:.3f} s.", "Differences from the mean: " + ", ".join(f"{d:+.3f}" for d in devs) + ".",
              f"Squares add to {sum(d * d for d in devs):.5f}. Divide by (5 - 1) = 4: {sum(d * d for d in devs) / 4:.6f}.", f"Square root: SD = {sd:.3f} s.",
              "The mean tells you where to aim; the SD tells you whether aiming can work (rule 4.i gives the clock, rule 5.e the staircase)."],
             kind="E.sd", inputs={"runs_cs": sd_runs}, answer=sd, rules=["4.i", "5.e"])
    res = RES_TIGHT
    aim = T + 0.5
    cs = [int(round((aim + r) * 100)) for r in res]
    sc = score_runs(cs)
    b.worked("Worked example: expected points for an aim point",
             f"The Target Time is {T} s. A setting is aimed at {aim:.1f} s and its five runs fall at offsets of " + ", ".join(f"{r:+.2f}" for r in res) +
             " s from that aim. Counting only whole seconds completed, what is the average Time Score?",
             ["Run Times: " + ", ".join(s2(x) for x in cs) + " s.", "Whole seconds: " + ", ".join(str(x // 100) for x in cs) + ".",
              "Scores (rule 5.e): " + ", ".join(str(x) for x in sc) + ".", f"Average = {statistics.fmean(sc):.1f} points; the maximum is {5 * T}, so every run landed in the best second."],
             kind="E.exp_score", inputs={"runs_cs": cs, "target_s": T}, answer=statistics.fmean(sc), rules=["5.e", "5.e.i", "5.e.ii"])

    # c1 mean
    r1 = [4420, 4480, 4440, 4490, 4600]
    x1 = [x / 100 for x in r1]
    mean1 = statistics.fmean(x1)
    b.check(H.num_cp(f"{SLUG}-c1", "Mean of five runs",
                     "Five runs of one setting took " + ", ".join(s2(x) for x in r1) + " s. What is the mean Run Time?",
                     mean1, [(statistics.median(x1), "That is the median, the middle value, not the mean."), ((min(x1) + max(x1)) / 2, "Took the midpoint of the smallest and largest, which depends only on two runs."),
                             (statistics.fmean(sorted(x1)[:-1]), "Dropped the largest run before averaging.")],
                     2, "s", f"Sum divided by 5 = {mean1:.2f} s.", "recall", rng, "E.mean", {"runs_cs": r1}, ["4.i"]))
    # c2 sd
    r2 = [4505, 4550, 4520, 4575, 4480]
    x2 = [x / 100 for x in r2]
    sd2 = statistics.stdev(x2)
    b.check(H.num_cp(f"{SLUG}-c2", "Sample SD",
                     "Five runs took " + ", ".join(s2(x) for x in r2) + " s. What is the sample standard deviation (divide the sum of squared differences by n - 1)?",
                     sd2, [(statistics.pstdev(x2), "Divided by n = 5 instead of n - 1 = 4."), (max(x2) - min(x2), "That is the range, not the SD."), (statistics.variance(x2), "Forgot the final square root.")],
                     3, "s", f"Sample SD = {sd2:.3f} s.", "application", rng, "E.sd", {"runs_cs": r2}, ["4.i"]))
    # c3 median of three
    t3 = [4452, 4431, 4480]
    med = sorted(t3)[1] / 100
    b.check(H.num_cp(f"{SLUG}-c3", "The Run Time from three timers",
                     "Three timekeepers record 44.52 s, 44.31 s and 44.80 s for one scorable run. Rule 4.i suggests using the median (the middle value when sorted) as the Run Time. What is the Run Time?",
                     med, [(statistics.fmean(x / 100 for x in t3), "That is the mean of the three timers; rule 4.i uses the median."), (min(t3) / 100, "Took the fastest timer."), (max(t3) / 100, "Took the slowest timer.")],
                     2, "s", "Sorted: 44.31, 44.52, 44.80. The middle value is 44.52 s.", "recall", rng, "E.median3", {"timers_cs": t3}, ["4.i"]))
    # c4 expected score
    r4 = [4390, 4520, 4560, 4610, 4730]
    sc4 = score_runs(r4)
    key4 = statistics.fmean(sc4)
    mean_run = statistics.fmean(r4)
    b.check(H.num_cp(f"{SLUG}-c4", "Average Time Score",
                     f"The Target Time is {T} s. Five runs of a setting took " + ", ".join(s2(x) for x in r4) + " s. All five runs cross the Finish Line. Counting only whole seconds completed (rounding down), what is the average Time Score of the five runs?",
                     key4, [(float(D.time_score(int(round(mean_run)), T)), "Scored the average Run Time instead of averaging the five scores; the staircase is not linear."), (float(sum(sc4)), "Added the five scores without dividing by five."),
                            (statistics.fmean(5 * min(x // 100, T) for x in r4), "Counted the bonus only and forgot the penalty past the Target Time.")],
                     1, "points", "Scores: " + ", ".join(str(x) for x in sc4) + f"; their mean is {key4:.1f}.", "application", rng, "E.exp_score", {"runs_cs": r4, "target_s": T}, ["5.e", "5.e.i", "5.e.ii"]))
    # c5 best aim
    offs = [(-0.5, f"Aim at {T - 0.5:.1f} s"), (0.0, f"Aim at {T + 0.0:.1f} s"), (0.5, f"Aim at {T + 0.5:.1f} s"), (1.0, f"Aim at {T + 1.0:.1f} s")]
    means = [(mean_score_at(T + o, RES_TIGHT), lab) for o, lab in offs]
    top = sorted(means, reverse=True)
    if top[0][0] - top[1][0] < 1.0:
        raise D.Refuse("best aim not clearly best")
    b.check(C.checkpoint(f"{SLUG}-c5", "Where to aim",
                         f"The Target Time is {T} s. A setting's runs fall at offsets of " + ", ".join(f"{r:+.2f}" for r in RES_TIGHT) + " s around its average. Assume every run crosses the Finish Line. Counting only whole seconds completed, which average Run Time gives the best average Time Score?",
                         top[0][1], [(lab, f"Its average Time Score is {mv:.1f} points, below the best {top[0][0]:.1f}.") for mv, lab in top[1:]],
                         "Compute the average score at each aim: " + "; ".join(f"{lab}: {mv:.1f}" for mv, lab in means) + ".", "transfer", rng,
                         kind="E.best_aim", inputs={"target_s": T, "offsets": RES_TIGHT, "aims": [[o, lab] for o, lab in offs]}, answer=top[0][1], rules=["5.e", "5.e.i", "5.e.ii"]))
    # c6 count in best second
    r6 = [4480, 4500, 4520, 4560, 4590, 4610, 4430, 4540]
    inside = sum(1 for x in r6 if T * 100 <= x < (T + 1) * 100)
    near = sum(1 for x in r6 if abs(x - T * 100) <= 50)
    under = sum(1 for x in r6 if x < T * 100)
    after = sum(1 for x in r6 if x >= T * 100)
    b.check(H.num_cp(f"{SLUG}-c6", "Runs in the best second",
                     f"The Target Time is {T} s. Eight runs took " + ", ".join(s2(x) for x in r6) + " s. All eight runs cross the Finish Line. Counting whole seconds completed, how many of them have a full-second count equal to the Target Time (from 45.00 to 45.99 s)?",
                     inside, [(near, "Counted runs within half a second of the target; the best second runs from the target to one second after it."), (under, "Counted runs shorter than the Target Time."),
                              (after, "Counted every run at or past the Target Time, including those at 46 s or more.")],
                     0, "runs", f"The runs from 45.00 to 45.99 are the {inside} that score {5 * T} points.", "application", rng, "E.count_best", {"runs_cs": r6, "target_s": T}, ["5.e"]))
    # c7 cost of spread
    aim_s = T + 0.5
    mean_wide = mean_score_at(aim_s, RES_WIDE)
    loss = 5 * T - mean_wide
    b.check(H.num_cp(f"{SLUG}-c7", "What spread costs",
                     f"The Target Time is {T} s. A setting is aimed at {aim_s:.1f} s, but its runs fall at offsets of " + ", ".join(f"{r:+.1f}" for r in RES_WIDE) +
                     f" s around that aim. Every run crosses the Finish Line. Counting only whole seconds completed, how many points below the maximum ({5 * T}) is its average Time Score?",
                     loss, [(0.0, "Assumed aiming at the middle of the best second removes all loss, but the runs spread past the second's edges."), (5.0, "Took the loss of a single run as the average."),
                            (20.0, "Added the five losses instead of averaging them.")],
                     1, "points", f"Scores: {', '.join(str(x) for x in score_runs([int(round((aim_s + r) * 100)) for r in RES_WIDE]))}; mean {mean_wide:.1f}; loss {loss:.1f}.", "transfer", rng, "E.loss",
                     {"target_s": T, "aim_s": aim_s, "offsets": RES_WIDE}, ["5.e", "5.b"]))
    b.summary([
        "Measure repeatability with five runs at one fixed setting: mean, range and sample SD. Reduce variation before tuning the mean.",
        "The Run Time is the median of three timekeepers (rule 4.i), which ignores one odd timer.",
        f"Read plainly, any run from the Target Time to one second past it scores the maximum 5 x Target Time (rule 5.e); confirm the rounding with the Event Supervisor. Aim at the middle of that second.",
        "A spread wider than one second must leave the best second, and rule 5.b keeps the better of your two scorable runs.",
    ], "Next, the design process that produces a device worth tuning.")
    return b.done()
