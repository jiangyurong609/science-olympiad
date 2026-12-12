"""Unit 5, lesson 28: spending the 8 minutes and the two scorable runs (4.d, 4.k, 5.b, 5.i)."""
from __future__ import annotations

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course import rulefacts as RF

SLUG = "rc-comp-run-strategy"
SEQ = 28
TITLE = "Run Strategy: The 8 Minutes and Two Scorable Runs"
SUMMARY = "How many practice runs fit, what to write down, how to adjust after each run, and when the second scorable run is worth taking."
RULES = ["2.a", "4.a", "4.d", "4.e", "4.f", "4.k", "4.k.partial", "5.b", "5.c", "5.i"]
CONTESTED = [
    {"id": "C6", "statement": "Which run's components feed the 5.i tie-breakers when a team's two runs differ.",
     "why": "Rule 5.i lists the order (Loop Score, Size Score, Time Score, longest time) but not which run supplies them.",
     "reading_used": "Not asserted. The lesson only recites the order and tells the team the manual is silent."},
    {"id": "C2", "statement": "Rule 4.k says a run that does not finish still receives scores for the 'Height', Elevator(s) and Loop.",
     "why": "No Height score exists; the Run Score has Size, Time, Elevator and Loop parts (5.c).",
     "reading_used": "The lesson says the Size Score still counts, as the nearest reading, and notes the wording."},
]


def uniq(wrong, key):
    """First three wrong (value, why) pairs whose values differ from the key and from each other."""
    out, seen = [], {key}
    for v, m in wrong:
        if v not in seen:
            seen.add(v)
            out.append((v, m))
    if len(out) < 3:
        raise D.Refuse("fewer than three distinct wrong values")
    return out[:3]


def run_obj(d: dict) -> D.Run:
    return D.Run(d["h_t"], d["w_t"], d["l_t"], d["run_cs"], d["target_s"], d.get("finished", True),
                 tuple(d.get("elevators", ())), d.get("loop_t"))


def _fig_gantt(figs: C.Figures, setup=45, reset=15):
    fig, ax = figs.new(9.0, 4.2)
    colors = {"set-up": C.C_GREY, "practice": C.C_BLUE, "scorable": C.C_ORANGE}
    data = {}
    for row, T in enumerate((35, 60)):
        n = D.practice_runs_possible(480, setup, reset, T)
        t = setup
        ax.barh(1 - row, setup, left=0, height=0.5, color=colors["set-up"], edgecolor="white")
        for kind, count in (("practice", n), ("scorable", 2)):
            for _ in range(count):
                ax.barh(1 - row, T + reset, left=t, height=0.5, color=colors[kind], edgecolor="white")
                t += T + reset
        data[T] = {"practice_runs": n, "end_s": t}
        ax.text(t + 6, 1 - row, f"{n} practice\n+ 2 scorable", va="center", fontsize=9)
    ax.axvline(480, color=C.C_INK, ls="--", lw=1)
    ax.set_yticks([1, 0])
    ax.set_yticklabels(["Target Time 35 s", "Target Time 60 s"])
    ax.set_xlabel("Seconds into the 8 minutes (s)")
    ax.set_xlim(0, 600)
    ax.set_title("Hypothetical plan: 45 s set-up, each run = Target Time + 15 s reset")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=c, label=k) for k, c in colors.items()], loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=3, fontsize=8, frameon=False)
    return figs.save(fig, "gantt", alt=("Horizontal bars for Target Times of 35 s and 60 s showing a 45 s set-up block, practice runs and two scorable runs "
                                         "packed into the 480 s of the 8 minutes, with the 480 s limit marked."),
                     label="Packing practice and scorable runs into 480 s", note="Made-up numbers: 45 s set-up and a 15 s reset after every run.",
                     generator="derive.practice_runs_possible", data=data)


def _fig_gain(figs: C.Figures, outcomes):
    fig, ax = figs.new(8.0, 4.8)
    xs = list(range(300, 421, 2))
    ys = [sum(max(x, o) for o in outcomes) / len(outcomes) - x for x in xs]
    ax.plot(xs, ys, color=C.C_BLUE, lw=2.4)
    for o in outcomes:
        ax.axvline(o, color=C.C_LIGHT, lw=1)
        ax.text(o, max(ys) * 1.02, str(o), ha="center", fontsize=8, color=C.C_GREY)
    ax.set_xlabel("Run Score of the first run (points)")
    ax.set_ylabel("Expected gain from a second run (points)")
    ax.set_title("A second run never lowers the Final Score: the gain only shrinks to zero")
    ax.set_ylim(-1, max(ys) * 1.12)
    ax.text(0.02, 0.05, "Grey lines: four equally likely second-run scores (hypothetical)", transform=ax.transAxes, fontsize=8, color=C.C_GREY)
    return figs.save(fig, "gain", alt=("Line graph of expected gain from a second scorable run against the first run's score, falling from "
                                        "about 65 points to zero as the first score rises above every possible second score."),
                     label="Expected gain from the second run", note="Gain = average of max(first, second) minus the first score.",
                     generator="sum(max(s1, o) for o in outcomes)/n - s1", data={"outcomes": outcomes})


def build(figs: C.Figures) -> C.Lesson:
    b = C.LessonBuilder(SLUG, TITLE, 5, SEQ, SUMMARY, RULES, figs, minutes=22)
    rng = b.rng_for("x")
    b.opening("Strategy", "Eight minutes is a budget",
              "Rule 4.d gives 8 minutes to set up and complete up to two scorable runs, with as many practice runs as you want in that time. "
              "Think of it as a budget. Set-up and every run spend seconds, and a longer Target Time spends more of them. "
              "You will compute how many practice runs fit, write down what each one tells you, adjust by a simple rule, and decide when the second scorable run is worth taking.",
              ["4.d"])
    b.cards("What to write down on paper", "Rule 2.a allows non-electronic tools only, and rule 4.a impounds your notes. Plan a paper log with the same columns every run.", [
        ("Run number and kind", "Practice or scorable?", "Number every run. Mark the scorable runs so nothing is mixed up on the scoresheet review."),
        ("Setting", "What did you change?", "Write the value of the one adjustable setting you used, for example a leveling screw turned to 6 mm. Rule 4.e lets you adjust before each run."),
        ("Run Time", "What did the Event Supervisor's timers say?", "Write the Run Time you were told. The Event Supervisor provides the timers (rule 2.d)."),
        ("Error", "How far from the target?", "Error = Run Time - Target Time. A positive error means too slow."),
        ("Change and notes", "What will you try next?", "Write the next setting, and notes such as the ball bounced at the first bend or stalled on the flat."),
    ], ["2.a", "4.a", "4.e", "2.d"])
    b.steps("A decision rule after each practice run", [
        ("1. Compute the error", "Error = Run Time - Target Time, in seconds."),
        ("2. Use your calibration slope", "Your calibration table gave a slope, in seconds of Run Time per millimeter of setting. It is negative if turning the setting up makes the run faster."),
        ("3. Change the setting", "New setting = old setting - error / slope. The sign works out by itself: a run that is too slow with a negative slope means turn the setting up."),
        ("4. Change one thing at a time", "Rule 4.e lets you modify the track, swap the ball or level the device before each run. If you change several things, you cannot tell which one helped."),
        ("5. Stop when close", "Stop adjusting when the error is small compared with your run-to-run spread. Chasing noise wastes seconds of the 8 minutes."),
    ], rules=["4.e", "4.d"])
    b.cards("The second scorable run and failed runs", "Two rules decide how to think about risk.", [
        ("Best of two (rule 5.b)", "Which run counts?", "The higher of the 2 Run Scores is the Final Score. The Final Score is the maximum of the two, so it can never be lower than the first run's score. Declaring and taking the second run cannot reduce the Final Score by rule 5.b."),
        ("When a second run is worth it", "Is there anything to gain?", "The gain is positive only if some possible second score is higher than the first. If your first run already scored higher than every second run could, the second run gains nothing, but it does not cost points either."),
        ("A failed run (rule 4.k)", "What does it still score?", "If the ball does not cross the Finish Line, the run has a Time Score of zero. Elevator and Loop points earned before timing stops still count, and so does the Size Score, which comes from the device itself. Rule 4.k mentions a Height score, but the Run Score has no such part (rule 5.c), so the Size Score is the nearest reading."),
        ("Ties (rule 5.i)", "What if two teams tie?", "Ties are broken by Loop Score, then Size Score, then Time Score, then the longest time before the ball left or stopped. The manual does not say which run's numbers are used when a team's two runs differ."),
        ("Late starts (rule 4.f)", "Is a late run lost?", "A scorable run that begins before the 8 minutes end runs to completion, so the clock limits when a run starts, not when it ends."),
    ], ["5.b", "4.k", "4.k.partial", "5.c", "5.i", "4.f"])
    b.cards("Contingency planning", "Decide these before the day, from the rules and arithmetic, not during the 8 minutes.", [
        ("A 7-minute check", "When do you decide?", "Plan to know by about 7 minutes which setting your last scorable run will use. A run that begins before 8 minutes finishes (rule 4.f), so a start at 7 minutes 45 seconds is still legal. This timing is a planning suggestion, not a rule."),
        ("Spare parts and balls", "What if a part breaks?", "Spare parts and extra balls may be impounded (rules 2.a, 2.b). Only one ball is used in a given run."),
        ("A bad first run", "What if the first scorable run fails?", "Look at what scored anyway (Size, plus any Elevator or Loop completed). Then use the second run to try for the Time Score, since the Final Score is the higher run."),
    ], ["2.a", "2.b", "4.f"])
    b.cards("Score recap: rules 5.c to 5.g", "The checkpoints below add up Run Scores, so here are the formulas in one place.", [
        ("Run Score (rule 5.c)", "How do the parts combine?", "Run Score = Size Score + Time Score + Elevator Score + Loop Score."),
        ("Size Score (rule 5.d)", "Smaller scores more", "(60 - height) + (30 - width) + (80 - length), each in cm."),
        ("Time Score (rule 5.e)", "Bonus minus penalty", "5 points per full second of Run Time up to the Target Time, minus 5 points per full second past it. No finish means 0."),
        ("Elevator Score (rule 5.f)", "Per type", "50 points for each Elevator type that succeeds."),
        ("Loop Score (rule 5.g)", "Per whole cm", "3 points for each whole centimeter of Loop height."),
    ], ["5.c", "5.d", "5.e", "5.f", "5.g"])
    out = [326, 380, 395, 360]
    b.gallery("Budgets and gains", "The first drawing packs runs into 480 seconds for two Target Times. The second shows the expected gain from a second run for one set of made-up outcomes.",
              [_fig_gantt(figs), _fig_gain(figs, out)], ["4.d", "5.b"])

    # worked examples
    new_set = D.safe_round(6 - (52.0 - 47) / -2.5, 2)
    b.worked("Worked example: adjust after a practice run",
             "Target Time 47 s. The calibration slope is -2.5 s per mm. The last practice run used a 6 mm setting and the Run Time was 52.0 s. What setting should the next run use?",
             ["Error = 52.0 - 47 = 5.0 s (too slow).", "Slope = -2.5 s per mm, so one more millimeter saves 2.5 s.",
              f"Change = -error / slope = -5.0 / -2.5 = +2.0 mm. New setting = 6 + 2.0 = {new_set} mm.",
              "Check: at 8 mm the model predicts 52.0 - 2.5 x 2.0 = 47.0 s. The next run will show whether the slope still holds. Rule 4.e lets you adjust before each run."],
             kind="G.adjust", inputs={"setting_mm": 6.0, "run_s": 52.0, "target_s": 47.0, "slope_s_per_mm": -2.5}, answer=new_set, rules=["4.e"])
    s1 = 371
    gain = sum(max(s1, o) for o in out) / len(out) - s1
    b.worked("Worked example: is a second run worth taking?",
             f"The first run scored {s1} points. Four equally likely second-run scores are {out}. What is the expected gain from the second run?",
             ["Final Score = the higher of two Run Scores (rule 5.b), so each outcome gives max(371, second).",
              f"The four finals: {', '.join(str(max(s1, o)) for o in out)}.", f"Average final = {sum(max(s1, o) for o in out) / len(out)}.",
              f"Expected gain = {sum(max(s1, o) for o in out) / len(out)} - {s1} = {gain}. It is never negative."],
             kind="G.rerun_gain", inputs={"s1": s1, "outcomes": out}, answer=gain, rules=["5.b"])

    # checkpoints
    setup, over, T = 45, 15, 45
    key = D.practice_runs_possible(480, setup, over, T)
    raw = [(480 - setup) // (T + over), 480 // (T + over), (480 - setup - 2 * T) // T, key + 1]
    wrong = uniq(list(zip(raw, ["The two scorable runs were not reserved.", "Set-up time was left out and the scorable runs were not reserved.",
                               "The reset after each run was left out.", "One practice run too many."])), key)
    b.check(C.numeric_checkpoint(f"{SLUG}-c1", "Practice runs",
                                 "Set-up takes 45 s. Every run, practice or scorable, lasts the Target Time of 45 s plus a 15 s reset. The team plans (a planning convention, stricter than rule 4.f) so that set-up and every run are finished within the 8 minutes (480 s), with the practice runs coming before both scorable runs. After reserving the two scorable runs, how many practice runs fit?",
                                 key, wrong, lambda n: f"{n} practice runs", f"Each run costs 60 s. 480 - 45 - 2 x 60 = {480 - setup - 120}; {480 - setup - 120} // 60 = {key}.",
                                 "application", rng, kind="G.practice_runs", inputs={"budget_s": 480, "setup_s": setup, "overhead_s": over, "target_s": T, "scorable": 2}, rules=["4.d"]))
    st, rs, tg, sl = 8.0, 41.5, 46.0, -1.8
    key = D.safe_round(st - (rs - tg) / sl, 2)
    wrong = [(D.safe_round(st + (rs - tg) / sl, 2), "The sign of the change is reversed."), (D.safe_round(st - (rs - tg), 2), "The error in seconds was used as millimeters; the slope was left out."),
             (D.safe_round(st + (rs - tg), 2), "Error used as millimeters, with the wrong sign.")]
    b.check(C.numeric_checkpoint(f"{SLUG}-c2", "Adjusting",
                                 f"Target Time {tg:g} s. The calibration slope is {sl} s per mm of setting. The setting was {st:g} mm and the Run Time was {rs} s. Define error = Run Time - Target Time (negative means too fast) and slope = change in Run Time per mm of setting (negative means a larger setting is faster). By the rule new setting = old setting - error / slope, what setting should be tried next?",
                                 key, wrong, lambda v: f"{v:g} mm", f"Error = {rs} - {tg:g} = {rs - tg:g} s (too fast). New setting = {st:g} - ({rs - tg:g}) / ({sl}) = {key:g} mm.",
                                 "application", rng, kind="G.adjust", inputs={"setting_mm": st, "run_s": rs, "target_s": tg, "slope_s_per_mm": sl}, rules=["4.e"]))
    r1 = {"h_t": 450, "w_t": 200, "l_t": 600, "run_cs": 5230, "target_s": 50, "elevators": [1], "loop_t": 120}
    r2 = {"h_t": 450, "w_t": 200, "l_t": 600, "run_cs": 4940, "target_s": 50, "elevators": [], "loop_t": 120}
    s_1, s_2 = run_obj(r1).score_t(), run_obj(r2).score_t()
    if s_1 == s_2 or not (D.time_reading_safe(5230, 50) and D.time_reading_safe(4940, 50)):
        raise D.Refuse("final score runs tie or are reading-dependent")
    final = max(s_1, s_2)
    wrong = [((s_1 + s_2) / 10, "The two Run Scores were added; rule 5.b uses the higher one."), (s_2 / 10 if s_1 > s_2 else s_1 / 10, "The lower run was used."),
             ((s_1 + s_2) / 20, "The two Run Scores were averaged; rule 5.b uses the higher one.")]
    b.check(C.numeric_checkpoint(f"{SLUG}-c3", "Final Score",
                                 "Target Time 50 s. The device is 45.0 cm high, 20.0 cm wide and 60.0 cm long. Run 1: Run Time 52.3 s, Type 1 Elevator succeeded, Loop of 12.0 cm completed. "
                                 "Run 2: Run Time 49.4 s, no Elevator success, the same Loop completed. What is the Final Score?",
                                 final / 10, wrong, lambda v: f"{v:g} points",
                                 f"Size Score {D.fmt_tenths(D.size_score_t(450, 200, 600))}. Run 1 = {s_1 / 10:g}, Run 2 = {s_2 / 10:g}. The Final Score is the higher (rule 5.b): {final / 10:g}.",
                                 "application", rng, kind="G.final_score", inputs={"runs": [r1, r2]}, rules=["5.b", "5.c", "5.d", "5.e", "5.f", "5.g"]))
    s1c = 371
    outc = [326, 380, 395, 360]
    gain = sum(max(s1c, o) for o in outc) / len(outc) - s1c
    wrong = [(sum(outc) / len(outc) - s1c, "The average second score minus the first; the Final Score is the higher run, so the gain cannot be negative."),
             (max(outc) - s1c, "That is the best case, not the expected gain."), (sum(o - s1c for o in outc if o > s1c) / len(outc) + 4, "Gains were added up with an extra amount.")]
    b.check(C.numeric_checkpoint(f"{SLUG}-c4", "Second run",
                                 f"The first scorable run scored {s1c} points. A second scorable run is equally likely to score {outc}. What is the expected gain in the Final Score from taking it?",
                                 gain, wrong, lambda v: f"{v:g} points", f"Finals: {[max(s1c, o) for o in outc]}. Average {gain + s1c:g}; gain {gain:g}.", "transfer", rng,
                                 kind="G.rerun_gain", inputs={"s1": s1c, "outcomes": outc}, rules=["5.b"]))
    fr = {"h_t": 450, "w_t": 200, "l_t": 600, "run_cs": 3100, "target_s": 50, "finished": False, "elevators": [1], "loop_t": 120}
    key = run_obj(fr).score_t()
    wrong = [(0, "The whole Run Score was set to zero; rule 4.k zeroes only the Time Score."), (45.0, "Only the Size Score was kept; Elevator and Loop points earned before timing stopped also count."),
             (key / 10 - 50, "The Elevator points were dropped; rule 4.k keeps those earned before timing stops.")]
    b.check(C.numeric_checkpoint(f"{SLUG}-c5", "A failed run",
                                 "Device 45.0 cm high, 20.0 cm wide, 60.0 cm long. In a scorable run the Type 1 Elevator succeeds and the 12.0 cm Loop is completed, then the ball stalls and timing stops at 31 s before the Finish Line. What is the Run Score?",
                                 key / 10, wrong, lambda v: f"{v:g} points", "Size Score 45 + Time Score 0 (no finish, rule 4.k) + Elevator 50 + Loop 36 = 131.", "application", rng,
                                 kind="G.run_score", inputs={"run": fr}, rules=["4.k", "4.k.partial", "5.c", "5.d", "5.f", "5.g"]))
    for i, fid in enumerate(["best_run", "no_finish"], start=6):
        b.check(RF.fact_checkpoint(f"{SLUG}-c{i}", fid, b.rng_for(fid), level="application"))
    b.summary([
        "The 8 minutes (rule 4.d) is a budget: set-up, practice runs and up to two scorable runs. A longer Target Time leaves fewer practice runs.",
        "Keep a paper log: run number, setting, Run Time, error, change. Tools are non-electronic (rule 2.a).",
        "Adjust by: new setting = old setting - error / slope, and change one thing at a time (rule 4.e).",
        "The Final Score is the higher of two Run Scores (rule 5.b), so a second scorable run cannot lower it.",
        "A run that does not finish has a Time Score of zero, but Elevator and Loop points earned first still count (rule 4.k).",
    ], "Next: analyze a build log with real numbers.")
    return b.done()
