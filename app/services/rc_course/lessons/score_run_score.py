"""Unit 0, lesson 2: adding up a full scoresheet (rules 5.b, 5.c, 4.i, 4.k)."""
from __future__ import annotations

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course.lessons import _h_a as H

SLUG = "rc-score-run-score"
SEQ = 2
TITLE = "The Run Score Calculator"
SUMMARY = "Add the four parts of a Run Score from a scoresheet, handle a run that does not finish, and pick the better of two runs."
RULES = ["4.i", "4.k", "4.k.partial", "5.a", "5.b", "5.c", "5.d", "5.e", "5.f", "5.g"]
CONTESTED = [{
    "id": "C2", "statement": "Rule 4.k says an unfinished run 'will still receive scores for the Height, Elevator(s), and Loop', but no Height score exists in rule 5.",
    "why": "The Run Score components are Size, Time, Elevator and Loop (5.c); 'Height' appears to mean the Size Score, whose height term is measured at the end of the run (4.l).",
    "reading_used": "The lesson says the Size Score, Elevator Score and Loop Score are unaffected by a missed finish and does not assert what 'Height' means."}]

RUN_A = D.Run(420, 180, 560, 4430, 45, True, (1, 2), 150)
RUN_B = D.Run(380, 200, 500, 4200, 45, True, (), None)
RUN_U = D.Run(450, 220, 600, 5100, 50, False, (1,), 98)


def _fig(figs: C.Figures):
    pl = C.plt()
    names = ["Run 1 (finished)", "Run 2 (finished)"]
    runs = [RUN_A, RUN_B]
    labels = ["Size", "Time", "Elevator", "Loop"]
    cols = [C.C_BLUE, C.C_ORANGE, C.C_GREEN, C.C_PURPLE]
    fig, ax = figs.new(8.0, 5.0)
    bottom = [0.0, 0.0]
    for k, (lab, col) in enumerate(zip(labels, cols)):
        vals = [list(H.comps(r).values())[k] / 10 for r in runs]
        ax.bar(names, vals, bottom=bottom, label=lab, color=col)
        bottom = [x + v for x, v in zip(bottom, vals)]
    for x, tot in enumerate(bottom):
        ax.text(x, tot + 4, f"{tot:g} points", ha="center")
    ax.set_ylabel("Run Score (points)")
    ax.set_xlabel("Scorable run (example team)")
    ax.set_title("Two runs, four parts each")
    ax.legend(title="Part (rule 5.c)", loc="upper right", frameon=False)
    ax.set_ylim(0, max(bottom) * 1.25)
    return figs.save(fig, "stack", alt=("Stacked bars for two example runs with Size, Time, Elevator and Loop points stacked; Run 1 totals "
                                         f"{bottom[0]:g} points and Run 2 totals {bottom[1]:g} points."),
                     label="Two example runs, split into the four parts", note="The higher bar is the team's Final Score (rule 5.b).",
                     generator="derive.Run components for two example scoresheets")


def _score_cp(b, cid, heading, r, level, rng, stem_extra=""):
    key = r.score_t()
    c = H.comps(r)
    wrong = H.pick_wrong(key, H.wrong_run_scores(r))
    bits = [f"{r.h_t / 10:g} cm high, {r.w_t / 10:g} cm wide, {r.l_t / 10:g} cm long", f"Target Time {r.target_s} s"]
    if r.finished:
        bits.append(f"Run Time {D.fmt_cs(r.run_cs)} s")
    else:
        bits.append(f"the ball did not finish; timing stopped at {D.fmt_cs(r.run_cs)} s")
    bits.append("Elevator types that succeeded: " + (", ".join(f"Type {t}" for t in r.elevators) if r.elevators else "none"))
    bits.append(f"completed Loop height {r.loop_t / 10:g} cm" if r.loop_t is not None else "no completed Loop")
    if not D.time_reading_safe(r.run_cs, r.target_s) and r.finished:
        raise D.Refuse("run time reading dependent")
    exp = (f"Size {c['size'] / 10:g} + Time {c['time'] / 10:g} + Elevator {c['elevator'] / 10:g} + Loop {c['loop'] / 10:g} = {key / 10:g} points.")
    b.check(C.numeric_checkpoint(cid, heading, "A scoresheet shows: " + "; ".join(bits) + ". What is the Run Score?", key, wrong,
                                 H.pts_t, exp, level, rng, kind="A.run_score", inputs=H.run_dict(r), rules=["5.c", "5.d", "5.e", "5.f", "5.g", "4.k"]))


def build(figs: C.Figures) -> C.Lesson:
    b = C.LessonBuilder(SLUG, TITLE, 0, SEQ, SUMMARY, RULES, figs, minutes=22)
    rng = b.rng_for("x")
    b.opening("Scoring", "Add it up like a judge",
              "Every Run Score is the sum of four parts (rule 5.c). If you can add the four parts from a scoresheet, you can also decide where "
              "to spend build time. This lesson is the calculator: the order of steps, a run that does not finish, and how two runs become one "
              "Final Score (rule 5.b).", ["5.c", "5.b"])
    b.steps("The scoresheet routine",
            [("1. Size Score (rule 5.d)", "(60 - height) + (30 - width) + (80 - length), each in cm to the nearest 0.1 cm."),
             ("2. Run Time (rule 4.i)", "Three timekeepers are suggested. The median of their times is the Run Time."),
             ("3. Time Score (rule 5.e)", "5 points per full second up to the Target Time, minus 5 per full second past it. A run that does not finish gets zero (rule 4.k)."),
             ("4. Elevator Score (rule 5.f)", "50 points for each type of Elevator that succeeded."),
             ("5. Loop Score (rule 5.g)", "3 points for each whole centimeter of Loop height, only if the ball completed the Loop."),
             ("6. Run Score (rule 5.c)", "Add the four parts.")], rules=["4.i", "5.c", "5.d", "5.e", "5.f", "5.g", "4.k"])
    b.cards("When the ball does not finish",
            "Rule 4.k separates the Time Score from the rest of the run.", [
                ("Time Score is zero", "No finish", "If the ball fails to cross the Finish Line, the run has a Time Score of zero (rule 4.k)."),
                ("The rest still counts", "Size, Elevator, Loop", "The run still receives its other scores, but only an Elevator and a Loop that were successful before timing stopped can earn points (rule 4.k)."),
                ("Longer is a tie-breaker", "Last tie-break", "The time when the run stopped or left the device may serve as the final tie-breaker, with the longer time preferred (rule 4.k)."),
                ("A wording note", "What does 'Height' mean?", "Rule 4.k says 'Height', but rule 5.c has no Height part. Treat the Size Score as the part that is unaffected and ask the Event Supervisor if it matters."),
            ], ["4.k", "4.k.partial"])
    f = _fig(figs)
    b.gallery("Two runs, one Final Score", "The Final Score is the higher of the two Run Scores (rule 5.b), not their sum and not their average.", [f], ["5.b"])
    keepers = [4380, 4430, 4490]
    ra = RUN_A
    b.worked("Worked example: a full scoresheet",
             "Three timekeepers record 43.8 s, 44.3 s and 44.9 s. The Target Time is 45 s. The device is 42.0 cm high, 18.0 cm wide and 56.0 cm long. Both Elevator types succeeded and the Loop is 15.0 cm high. What is the Run Score?",
             [f"The median of the three times is {D.fmt_cs(D.median3(*keepers))} s (rule 4.i), which is 44 full seconds.",
              f"Size Score: (60 - 42.0) + (30 - 18.0) + (80 - 56.0) = 18 + 12 + 24 = {ra.size_t() / 10:g} points.",
              f"Time Score: 44 full seconds before the target, so 5 x 44 = {ra.time_pts()} points.",
              "Elevator Score: two types succeeded, 2 x 50 = 100 points.",
              f"Loop Score: 15 whole centimeters x 3 = {D.loop_score(ra.loop_t)} points.",
              f"Run Score = {ra.size_t() / 10:g} + {ra.time_pts()} + 100 + {D.loop_score(ra.loop_t)} = {ra.score_t() / 10:g} points."],
             kind="A.run_score_keepers", inputs={**H.run_dict(ra), "keepers_cs": keepers}, answer=ra.score_t(), rules=["4.i", "5.c", "5.d", "5.e", "5.f", "5.g"])
    ru = RUN_U
    b.worked("Worked example: a run that stalls",
             "A team's ball stalls after the Type 1 Elevator and a 9.8 cm Loop were completed. Timing stops at 51.0 s of a 50 s Target Time, short of the Finish Line. The device is 45.0 cm high, 22.0 cm wide and 60.0 cm long. What is the Run Score?",
             [f"Size Score: (60 - 45.0) + (30 - 22.0) + (80 - 60.0) = 15 + 8 + 20 = {ru.size_t() / 10:g} points.",
              "Time Score: the ball did not cross the Finish Line, so 0 (rule 4.k).",
              "Elevator Score: the Type 1 Elevator was successful before timing stopped, so 50 points.",
              f"Loop Score: 9 whole centimeters x 3 = {D.loop_score(ru.loop_t)} points.",
              f"Run Score = {ru.size_t() / 10:g} + 0 + 50 + {D.loop_score(ru.loop_t)} = {ru.score_t() / 10:g} points."],
             kind="A.run_score", inputs=H.run_dict(ru), answer=ru.score_t(), rules=["4.k", "5.c", "5.d", "5.f", "5.g"])

    _score_cp(b, f"{SLUG}-c1", "Score a run with no extras", D.Run(410, 190, 540, 3700, 40, True, (), None), "recall", rng)
    _score_cp(b, f"{SLUG}-c2", "Score a run with an Elevator and a Loop", D.Run(430, 170, 520, 5130, 55, True, (2,), 127), "application", rng)
    _score_cp(b, f"{SLUG}-c3", "Score a run that did not finish", D.Run(400, 210, 580, 4600, 60, False, (1,), 111), "application", rng)
    k2 = [3840, 3910, 3960]
    r4 = D.Run(440, 200, 530, D.median3(*k2), 40, True, (1,), None)
    if not D.time_reading_safe(r4.run_cs, 40):
        raise D.Refuse("reading")
    key = r4.score_t()
    c = H.comps(r4)
    wrong = H.pick_wrong(key, H.wrong_run_scores(r4) + [(key - 50, "Uses the fastest timekeeper's 38.4 s instead of the median, so one full second fewer than it should.")])
    b.check(C.numeric_checkpoint(
        f"{SLUG}-c4", "Median first",
        "Three timekeepers record 38.4 s, 39.1 s and 39.6 s for a finished run with a Target Time of 40 s. The device is 44.0 cm high, 20.0 cm wide and 53.0 cm long, one Elevator type succeeded and there was no Loop. What is the Run Score?",
        key, wrong, H.pts_t, f"The median is {D.fmt_cs(r4.run_cs)} s = 39 full seconds, Time Score 195. Size {c['size'] / 10:g} + Time 195 + Elevator 50 = {key / 10:g}.",
        "application", rng, kind="A.run_score_keepers", inputs={**H.run_dict(r4), "keepers_cs": k2}, rules=["4.i", "5.c"]))
    r1 = D.Run(400, 200, 500, 4000, 40, True, (1,), 100)
    r2 = D.Run(380, 180, 460, 3900, 40, True, (), 80)
    s1, s2 = r1.score_t(), r2.score_t()
    if s1 == s2:
        raise D.Refuse("tie")
    final = max(s1, s2)
    wrong = H.pick_wrong(final, [(s1 + s2, "Adds the two runs; rule 5.b uses the higher one."), ((s1 + s2) // 2, "Averages the two runs; rule 5.b uses the higher one."), (min(s1, s2), "Takes the lower run, or the second run just because it was second."), (final + 500, "Adds an Elevator that did not succeed.")])
    b.check(C.numeric_checkpoint(
        f"{SLUG}-c5", "Final Score from two runs",
        "Run 1 scores " + H.pts_t(s1) + " and Run 2 scores " + H.pts_t(s2) + ". What is the team's Final Score under rule 5.b?",
        final, wrong, H.pts_t, f"Rule 5.b: the higher Run Score is the Final Score, {final / 10:g} points.", "recall", rng,
        kind="A.final_score", inputs={"runs": [H.run_dict(r1), H.run_dict(r2)]}, rules=["5.b"]))
    q1 = D.Run(400, 200, 500, 3700, 40, True, (1,), 90)
    q2 = D.Run(400, 200, 500, 4100, 40, True, (), 120)
    t1, t2 = q1.score_t(), q2.score_t()
    if t1 == t2:
        raise D.Refuse("tie")
    better = "Run 1" if t1 > t2 else "Run 2"
    b.check(C.checkpoint(
        f"{SLUG}-c6", "Which run counts?",
        f"A team's Run 1 scores {H.pts_t(t1)} and its Run 2 scores {H.pts_t(t2)}. Which run is used as the Final Score?",
        better, [("Run 2" if better == "Run 1" else "Run 1", "The run that scores less is not the one used."), ("Always Run 2, the later run", "Rule 5.b picks the higher score, not the later run."),
                 ("Both, added together", "Run Scores are not added across runs.")],
        "Rule 5.b: the higher of the two Run Scores.", "application", rng, kind="A.better_run", inputs={"runs": [H.run_dict(q1), H.run_dict(q2)]}, answer=better, rules=["5.b"]))
    b.summary(["Run Score = Size + Time + Elevator + Loop (rule 5.c): add the four parts in the order of the scoresheet routine.",
               "Use the median of three timekeepers as the Run Time (rule 4.i).",
               "A ball that does not finish gets a Time Score of zero but keeps the Elevator and Loop points earned before timing stopped (rule 4.k).",
               "The Final Score is the higher of two Run Scores, never the sum (rule 5.b)."], "Next: the Time Score in detail.")
    return b.done()
