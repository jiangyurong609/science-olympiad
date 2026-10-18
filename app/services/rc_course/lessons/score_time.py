"""Unit 1, lesson 3: the Time Score (rules 5.e, 4.c, 4.i, 4.j, 4.k)."""
from __future__ import annotations

from app.services.rc_course import common as C
from app.services.rc_course import derive as D

SLUG = "rc-score-time"
SEQ = 3
TITLE = "The Time Score: Landing on the Target Time"
SUMMARY = ("How rule 5.e turns a run time into points, why the best run is the one that lands in the second after "
           "the Target Time, and what ends a run early.")
RULES = ["4.c", "4.c.reveal", "4.i", "4.j.i", "4.j.ii", "4.j.iii", "4.j.iv", "4.k", "5.e", "5.e.i", "5.e.ii"]


def _fig_staircase(figs: C.Figures, target: int):
    pl = C.plt()
    fig, ax = figs.new(8.0, 5.2)
    xs = list(range(1, 2 * target * 100 - 1, 5))
    ys = [D.time_score(x, target) for x in xs]
    ax.plot([x / 100 for x in xs], ys, color=C.C_BLUE, lw=2.2, drawstyle="steps-post")
    ax.axvline(target, color=C.C_ORANGE, ls="--", lw=1.5)
    ax.axvspan(target, target + 1, color=C.C_ORANGE, alpha=0.25)
    ax.text(target - 1, 8, f"Target Time {target} s", color=C.C_ORANGE, ha="right")
    ax.annotate(f"best: {5 * target} points\n(any run from {target}.00 to {target}.99 s)", (target + 0.5, 5 * target),
                xytext=(target + 10, 5 * target - 8), arrowprops={"arrowstyle": "->", "color": C.C_INK}, color=C.C_INK)
    ax.set_xlabel("Run Time (s)")
    ax.set_ylabel("Time Score (points)")
    ax.set_title(f"Time Score for a finishing run, Target Time {target} s")
    ax.set_xlim(0, 2 * target)
    ax.set_ylim(0, 5 * target + 25)
    return figs.save(fig, "staircase", alt=(f"Step graph of Time Score against Run Time for a Target Time of {target} seconds: "
                                             f"the score climbs in 5-point steps to {5 * target} points at {target} seconds, then falls in 5-point steps to zero at {2 * target} seconds."),
                     label="Time Score against Run Time", note=f"Target Time {target} s. Each step is one full second; the shaded second is the maximum.",
                     generator="derive.time_score over run times 0.01 s to twice the target")


def _fig_zoom(figs: C.Figures, target: int):
    fig, ax = figs.new(8.0, 4.6)
    xs = [x / 100 for x in range(target * 100 - 400, target * 100 + 500, 5)]
    ys = [D.time_score(int(round(x * 100)), target) for x in xs]
    ax.plot(xs, ys, color=C.C_BLUE, lw=2.2, drawstyle="steps-post")
    ax.axvline(target, color=C.C_ORANGE, ls="--", lw=1.5)
    ax.axvspan(target, target + 1, color=C.C_ORANGE, alpha=0.25)
    for x, y, dx, dy in [(target - 0.5, D.time_score((target - 1) * 100 + 50, target), -3.6, -9),
                         (target + 1.5, D.time_score((target + 1) * 100 + 50, target), 1.3, -9)]:
        ax.annotate(f"{y} points", (x, y), xytext=(x + dx * 0.0 + (-1.0 if dx < 0 else 0.2), y + dy), color=C.C_INK)
    ax.set_xlabel("Run Time (s)")
    ax.set_ylabel("Time Score (points)")
    ax.set_title("Near the target: a run just over scores more than a run just under")
    return figs.save(fig, "zoom", alt=(f"Close-up of the Time Score steps for a Target Time of {target} seconds from {target - 4} to {target + 4} seconds, "
                                        f"with the shaded second after {target} showing the highest score."),
                     label="Close-up of the steps around the target", note="A run of 44.9 s earns 5 points less than one of 45.1 s when the target is 45 s.",
                     generator="derive.time_score over run times near the target")


def build(figs: C.Figures) -> C.Lesson:
    b = C.LessonBuilder(SLUG, TITLE, 0, SEQ, SUMMARY, RULES, figs, minutes=22)
    rng = b.rng_for("x")
    T = 45
    b.opening("Scoring", "How many points is a second worth?",
              "In this event the clock is a scoring tool, not a race. Rule 5.e gives 5 points for every full second of Run Time "
              "up to the Target Time and takes 5 points away for every full second past it, so the best run is the one that lands "
              "on the Target Time, not the fastest one. By the end you can compute a Time Score from a Run Time, say what ends a run, "
              "and explain why a run of 45.4 s beats a run of 44.6 s when the target is 45 s.", ["5.e"])
    b.cards("The rules behind the Time Score",
            "Four short rules decide the Time Score. Read each one as a sentence you could check on a scoresheet.", [
                ("Target Time (rule 4.c)", "How long should the run last?",
                 "The Target Time is between 30 s and 60 s, in 5 s steps at Regional, 2 s at State and 1 s at National tournaments. "
                 "It is the same for every team and is revealed just before the team sets up the device."),
                ("Time Bonus (rule 5.e.i)", "What earns points?", "5 points for every full second of Run Time up to the Target Time."),
                ("Time Penalty (rule 5.e.ii)", "What loses points?",
                 "5 points for every full second of Run Time past the Target Time, up to twice the Target Time. Time Score = Time Bonus - Time Penalty."),
                ("Run Time (rule 4.i)", "Whose clock counts?",
                 "Three timekeepers are suggested, and the median of their times is the Run Time, in seconds to the precision of the timing device."),
            ], ["4.c", "4.c.reveal", "5.e.i", "5.e.ii", "4.i", "5.e"])
    b.cards("What ends the clock, and what a failed finish costs",
            "Timing begins at the word Go (rule 4.j). It stops at the first of four events. Only the first one gives a Time Score.", [
                ("Finish (rule 4.j.i)", "The good ending", "The ball completely crosses the Finish Line. The run has a Run Time and a Time Score."),
                ("Twice the Target Time (rule 4.j.ii)", "The time limit", "When twice the Target Time has elapsed since Go, timing stops whether or not the ball has finished."),
                ("Leaves the device (rule 4.j.iii)", "The ball falls off", "The ball travels outside the boundary of the device."),
                ("Stops moving (rule 4.j.iv)", "The ball stalls", "The ball may pause briefly, but timing stops if it does not move within 3 seconds."),
                ("No finish (rule 4.k)", "The cost", "A run that does not cross the Finish Line has a Time Score of zero. The Elevator and Loop points earned before timing stops still count."),
            ], ["4.j.i", "4.j.ii", "4.j.iii", "4.j.iv", "4.k"])
    f1 = _fig_staircase(figs, T)
    f2 = _fig_zoom(figs, T)
    b.gallery("The Time Score as a staircase", "Rule 5.e makes a staircase, not a smooth hill. Find the top step and see which side of the Target Time it sits on.", [f1, f2], ["5.e"])
    b.cards("Reading the staircase",
            "The words full second matter. Read plainly, a run of 44.9 s has completed 44 full seconds, and a run of 45.9 s has completed 45. "
            "This is the plain reading of rule 5.e; the manual gives no worked example, so confirm the rounding with the Event Supervisor.", [
                ("Below the target", "Run Time under the Target Time", "Time Score = 5 x (full seconds). Every full second short of the target costs 5 points."),
                ("In the target second", "From the Target Time up to one second past it", f"The bonus is already at its maximum, 5 x the Target Time, and no full second of penalty has built up yet. For a {T} s target, every run from {T}.00 s to {T}.99 s scores {5 * T} points."),
                ("Past the target", "One full second late or more", "The bonus stays at its maximum and 5 points per full second are removed."),
                ("Never negative on a finish", "A finishing run is shorter than twice the target", "The penalty can only reach the whole bonus at twice the Target Time, where timing has already stopped."),
            ], ["5.e", "5.e.i", "5.e.ii"])

    # worked examples (kind time_score)
    def ex(target, run_cs, label):
        secs = run_cs // 100
        bonus = 5 * min(secs, target)
        pen = 5 * max(0, secs - target)
        score = D.time_score(run_cs, target)
        steps = [f"Target Time {target} s. Run Time {D.fmt_cs(run_cs)} s, which is {secs} full seconds.",
                 f"Time Bonus: 5 x {min(secs, target)} = {bonus} points (full seconds up to the Target Time, rule 5.e.i).",
                 (f"Time Penalty: no full second past the target, so 0 points (rule 5.e.ii)." if pen == 0 else
                  f"Time Penalty: {secs - target} full seconds past the target x 5 = {pen} points (rule 5.e.ii)."),
                 f"Time Score = {bonus} - {pen} = {score} points."]
        b.worked(label, f"The Target Time is {target} s and the median Run Time is {D.fmt_cs(run_cs)} s. What is the Time Score?",
                 steps, kind="time_score", inputs={"run_cs": run_cs, "target_s": target}, answer=score, rules=["5.e", "5.e.i", "5.e.ii"])
    ex(45, 3820, "Worked example: a run that is early")
    ex(40, 4370, "Worked example: a run that is late")
    b.worked("Worked example: the ball never finishes",
             "The Target Time is 50 s. The ball stalls on a flat piece of track at the 31 s mark and has not moved by the 34 s mark. What is the Time Score, and what else is still scored?",
             ["Timing stops 3 seconds after the stall began, at 34 s (rule 4.j.iv): this is before twice the target (100 s).",
              "The ball has not crossed the Finish Line, so there is no Run Time to score (rule 4.k).",
              "Time Score = 0.", "Elevator and Loop points earned before 34 s still count (rule 4.k); the Size Score is unaffected."],
             kind="timing_end", inputs={"target_s": 50, "stall_from_s": 31.0, "stall_for_s": 10.0}, answer=0, rules=["4.j.iv", "4.k"])

    # ---- checkpoints, all keyed by derive.time_score / timing_end
    def money(n):
        return f"{n} points"

    def tscore_cp(cid, heading, target, run_cs, level, rules=("5.e", "5.e.i", "5.e.ii")):
        key = D.time_score(run_cs, target)
        secs = run_cs // 100
        bonus_only = 5 * secs
        penalty_only = -5 * max(0, secs - target)
        bonus_cap = 5 * min(secs, target)
        wrong = [(bonus_only, "That counts every full second as bonus, even the ones past the Target Time."),
                 (bonus_cap + 5 * max(0, secs - target), "Penalty added instead of subtracted."),
                 (5 * abs(secs - target), "That scores only the distance from the target; the bonus up to the target is missing."),
                 (bonus_cap, "That ignores the penalty for full seconds past the Target Time."),
                 (5 * (2 * target - secs), "A penalty counted from twice the Target Time rather than the bonus minus the penalty."),
                 (penalty_only, "The penalty alone; the bonus has been left out.")]
        picked, seen = [], {key}
        for v, m in wrong:
            if v not in seen:
                seen.add(v)
                picked.append((v, m))
        picked = picked[:3]
        if len(picked) < 3:
            raise D.Refuse(f"{cid}: not enough distinct distractors")
        if not D.time_reading_safe(run_cs, target):
            raise D.Refuse(f"{cid}: the key depends on how 'full second' is read")
        return C.numeric_checkpoint(
            cid, heading, f"The Target Time is {target} s and a finishing run has a Run Time of {D.fmt_cs(run_cs)} s. What Time Score does rule 5.e give?",
            key, picked, money,
            f"{secs} full seconds. Bonus 5 x {min(secs, target)} = {bonus_cap}; penalty 5 x {max(0, secs - target)} = {5 * max(0, secs - target)}; Time Score {key}.",
            level, rng, kind="time_score", inputs={"run_cs": run_cs, "target_s": target}, rules=list(rules))

    b.check(tscore_cp(f"{SLUG}-c1", "Early run", 40, 3610, "recall"))
    b.check(tscore_cp(f"{SLUG}-c2", "Late run", 55, 5920, "application"))

    # which of two runs scores more: early by 4 s vs late by 3 s (not a tie)
    T2 = 50
    a_cs, b_cs = (T2 - 4) * 100 + 20, (T2 + 3) * 100 + 30
    sa, sb = D.time_score(a_cs, T2), D.time_score(b_cs, T2)
    if sa == sb or not (D.time_reading_safe(a_cs, T2) and D.time_reading_safe(b_cs, T2)):
        raise D.Refuse("run comparison is tied or reading-dependent")
    better = "Run B (late by 3 s)" if sb > sa else "Run A (early by 4 s)"
    other = "Run A (early by 4 s)" if sb > sa else "Run B (late by 3 s)"
    b.check(C.checkpoint(
        f"{SLUG}-c3", "Early or late?",
        f"The Target Time is {T2} s. In each of two scorable runs the ball crosses the Finish Line without leaving the device or stalling. Run A has a Run Time of {D.fmt_cs(a_cs)} s and Run B has a Run Time of {D.fmt_cs(b_cs)} s. Count only whole seconds completed, as rule 5.e counts full seconds. Which run has the higher Time Score?",
        better, [(other, "Compares only the distance from the target; the bonus and penalty are not symmetric in full seconds."),
                 ("They tie, because each is within 5 s of the target", "Being close to the target is not the rule; the score is bonus minus penalty."),
                 ("Neither: a run that misses the Target Time scores zero", "A finishing run always scores; only a run that never finishes has a zero Time Score (rule 4.k).")],
        f"Run A has {a_cs // 100} full seconds: score {sa}. Run B has {b_cs // 100} full seconds: bonus {5 * T2}, penalty {5 * (b_cs // 100 - T2)}: score {sb}.",
        "application", rng, kind="time_compare", inputs={"target_s": T2, "a_cs": a_cs, "b_cs": b_cs}, answer="B" if sb > sa else "A",
        rules=["5.e", "5.e.i", "5.e.ii"]))

    # the maximum possible Time Score
    Tm = 35
    wrong_max = [(5 * 2 * Tm, "That is the bonus for twice the Target Time; the bonus stops at the Target Time."),
                 (5 * (Tm - 1), "One second short: the target second itself earns the full bonus."),
                 (50 * Tm, "Ten times too large; the rate is 5 points a second.")]
    b.check(C.numeric_checkpoint(
        f"{SLUG}-c4", "The ceiling", f"The Target Time is {Tm} s. What is the highest Time Score any finishing run can earn?", 5 * Tm,
        wrong_max, money, f"The bonus is 5 points for each full second up to the Target Time: 5 x {Tm} = {5 * Tm}, with no penalty.", "recall", rng,
        kind="time_max", inputs={"target_s": Tm}, rules=["5.e.i"]))

    # what ends the clock: stalls
    cases = [
        ({"target_s": 40, "finish_s": 46.0, "stall_from_s": 12.0, "stall_for_s": 5.0}, "the ball stalls at 12 s for 5 s, though it would have finished at 46 s"),
        ({"target_s": 40, "finish_s": 41.0, "exit_s": 30.0}, "the ball would finish at 41 s but leaves the device at 30 s"),
        ({"target_s": 30, "finish_s": 70.0}, "the ball would cross the Finish Line at 70 s"),
    ]
    reason_text = {"finish": "The ball crosses the Finish Line", "twice_target": "Twice the Target Time elapses",
                   "left_device": "The ball leaves the device", "stopped": "The ball stops moving and does not begin to move again within 3 seconds"}
    for i, (kw, desc) in enumerate(cases[:3], start=1):
        t_end, why, fin = D.timing_end(**kw)
        wrong = [reason_text[r] for r in reason_text if r != why][:3]
        b.check(C.checkpoint(
            f"{SLUG}-c{4 + i}", "What ends the run?",
            f"Target Time {kw['target_s']} s. In a scorable run {desc}. Only the events named in this sentence happen; no other timing-ending event occurs. Which event ends the timing first?",
            reason_text[why], [(w, "Timing stops at the first of the four events in rule 4.j, not the last.") for w in wrong],
            f"Rule 4.j: timing stops at the first event. Here it is at {D.fmt_cs(int(round(t_end * 100)))} s. Finished: {'yes' if fin else 'no, so the Time Score is 0 (rule 4.k)'}.",
            "application", rng, kind="timing_end", inputs=kw, answer=why, rules=["4.j.i", "4.j.ii", "4.j.iii", "4.j.iv", "4.k"]))
    b.summary([
        "Time Score = Time Bonus - Time Penalty (rule 5.e). Each full second up to the Target Time earns 5 points; each full second past it costs 5.",
        f"The best score is 5 x Target Time, earned by any finishing run from the Target Time up to one second past it (plain reading of 'full second').",
        "A run that does not cross the Finish Line has a Time Score of zero (rule 4.k), but the Elevator and Loop points earned before timing stopped still count.",
        "The clock stops at the first of: finish, twice the Target Time, the ball leaving the device, or a stall longer than 3 seconds (rule 4.j).",
    ], "Next: the Size Score and how it trades against everything else.")
    return b.done()
