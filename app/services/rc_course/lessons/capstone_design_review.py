"""Unit 5, lesson 30: an integrated design review of one hypothetical Roller Coaster."""
from __future__ import annotations

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course import legality as L

SLUG = "rc-capstone-design-review"
SEQ = 30
TITLE = "Capstone: Review a Complete Design"
SUMMARY = "Check one hypothetical design against the rules, score it, test its loop, tune it to a Target Time and choose the change worth the most points."
RULES = ["3.b", "3.i", "3.j", "3.k.iii", "3.k.vi", "4.e", "5.c", "5.d", "5.e", "5.f", "5.g"]
CONTESTED = [
    {"id": "C8", "statement": "Loop height is the vertical distance from the POI to the highest inside point (3.k.iii); for a circular loop it is 2R.",
     "why": "A non-circular loop is not automatically 2R.", "reading_used": "The capstone assumes a circular loop with the POI at the bottom, and says so."},
    {"id": "C3", "statement": "How the IMA limit on each Elevator type is checked (3.j.i).", "why": "The manual does not say whether the combination or one part must be below 1.",
     "reading_used": "The review never judges an Elevator's IMA; it only adds the 50 points if the Elevator works as planned."},
    {"id": "C10", "statement": "Whether an Elevator's final position counts toward the height measured after the run.", "why": "Rule 4.l with 3.b.",
     "reading_used": "The plan adds 6.0 cm to the device height for a second Elevator and keeps the total inside 60.0 cm so the question does not arise."},
]

BASE = {"h_t": 524, "w_t": 210, "l_t": 635, "run_cs": 5230, "target_s": 47, "elevators": [1], "loop_t": 160}
OPTIONS = {
    "A": ({"run_cs": 4730}, "Tune the setting so the Run Time is 47.3 s"),
    "B": ({"h_t": 584, "elevators": [1, 2]}, "Add a second Elevator type that makes the device 6.0 cm taller"),
    "C": ({"h_t": 564, "loop_t": 200}, "Raise the Loop from 16.0 cm to 20.0 cm, making the device 4.0 cm taller"),
    "D": ({"l_t": 580}, "Shorten the device from 63.5 cm to 58.0 cm"),
}
CAL = [(2.0, 58.0), (4.0, 51.5), (6.0, 44.5), (8.0, 38.2)]
R_LOOP, R_BALL, K = 8.0, 0.8, 0.4


def run_obj(d):
    return D.Run(d["h_t"], d["w_t"], d["l_t"], d["run_cs"], d["target_s"], d.get("finished", True), tuple(d.get("elevators", ())), d.get("loop_t"))


def merged(over):
    return {**BASE, **over}


def _fig_breakdown(figs, base, improved):
    fig, ax = figs.new(7.5, 5.0)
    parts = [("Size", lambda r: r.size_t() / 10, C.C_BLUE), ("Time", lambda r: r.time_pts(), C.C_ORANGE),
             ("Elevator", lambda r: D.elevator_score(r.elevators), C.C_GREEN), ("Loop", lambda r: D.loop_score(r.loop_t), C.C_PURPLE)]
    runs = [("Baseline", run_obj(base)), ("Improved plan", run_obj(improved))]
    for xi, (name, r) in enumerate(runs):
        bottom = 0
        for label, fn, col in parts:
            v = fn(r)
            ax.bar(xi, v, bottom=bottom, color=col, width=0.55, label=label if xi == 0 else None)
            ax.text(xi, bottom + v / 2, f"{v:g}", ha="center", va="center", color="white", fontsize=9)
            bottom += v
        ax.text(xi, bottom + 5, f"{bottom:g} points", ha="center", fontsize=10, fontweight="bold")
    ax.set_xticks([0, 1])
    ax.set_xticklabels([n for n, _ in runs])
    ax.set_ylabel("Run Score (points)")
    ax.set_title("Run Score by part: baseline and improved plan")
    ax.set_ylim(0, 470)
    ax.legend(loc="upper left", fontsize=8, ncol=2)
    return figs.save(fig, "breakdown", alt=("Two stacked bars of Run Score by part, baseline 341.1 points and improved plan 410.1 points, "
                                             "with Size, Time, Elevator and Loop segments labeled in points."),
                     label="Score by part, before and after", note="Improved plan: tuned to the Target Time and a second Elevator type added.",
                     generator="derive.Run scoring of the two plans", data={})


def _fig_margins(figs):
    pl = C.plt()
    fig, (a1, a2) = pl.subplots(1, 2, figsize=(9.0, 4.2), gridspec_kw={"width_ratios": [1.3, 1]})
    dims = [("Height", BASE["h_t"] / 10, 60.0), ("Width", BASE["w_t"] / 10, 30.0), ("Length", BASE["l_t"] / 10, 80.0)]
    for i, (n, v, lim) in enumerate(dims):
        a1.barh(i, 100, color=C.C_LIGHT)
        a1.barh(i, 100 * v / lim, color=C.C_BLUE)
        a1.text(2, i, f"{v:g} of {lim:g} cm", va="center", fontsize=9, color="white", fontweight="bold")
    a1.axvline(100, color=C.C_RED, ls="--")
    a1.set_yticks(range(3))
    a1.set_yticklabels([d[0] for d in dims])
    a1.set_xlim(0, 150)
    a1.set_xlabel("Share of the 3.b limit used (%)")
    a1.set_title("Envelope margin")
    rc = R_LOOP - R_BALL
    need = D.loop_min_drop(rc / 100, K) * 100
    a2.bar([0, 1], [need, 26.0], color=[C.C_ORANGE, C.C_GREEN], width=0.5)
    a2.set_xticks([0, 1])
    a2.set_xticklabels(["Ideal minimum\ndrop", "Planned\nrelease drop"])
    for x, v in ((0, need), (1, 26.0)):
        a2.text(x, v + 0.5, f"{v:.2f} cm", ha="center", fontsize=9)
    a2.set_ylabel("Drop above the loop bottom (cm)")
    a2.set_title("Loop margin (ideal, no losses)")
    a2.set_ylim(0, 31)
    return figs.save(fig, "margins", alt=("Left, three bars showing the share of the height, width and length limits used by the design; right, two bars comparing the ideal minimum "
                                           "release drop of 19.44 cm with the planned 26.0 cm drop."),
                     label="Margins to the limits", note="A thin margin is a risk: friction in a real loop raises the true minimum.",
                     generator="BASE dimensions and derive.loop_min_drop", data={"min_drop_cm": need})


def build(figs: C.Figures) -> C.Lesson:
    b = C.LessonBuilder(SLUG, TITLE, 5, SEQ, SUMMARY, RULES, figs, minutes=25)
    rng = b.rng_for("x")
    size_t = D.size_score_t(BASE["h_t"], BASE["w_t"], BASE["l_t"])
    base_run = run_obj(BASE)
    base_total = base_run.score_t()
    b.opening("Capstone", "Review a whole design the way a judge and a coach would",
              "A hypothetical team has a device 52.4 cm high, 21.0 cm wide and 63.5 cm long with a Type 1 Elevator, a circular Loop 16.0 cm tall and a leveling screw that tunes the Run Time. "
              "You will check it against the envelope in rule 3.b, compute its Size Score (rule 5.d), test whether its loop can work, interpolate a setting for the Target Time, "
              f"add up the Run Score by rule 5.c, and pick the one change worth the most points. The baseline Run Score is {base_total / 10:g} points.", ["3.b", "5.d", "5.c"])
    b.cards("The design and the rules it must meet", "Everything the review uses is on this card.", [
        ("Dimensions (rules 3.b, 5.d)", "How big is it?", "52.4 cm high, 21.0 cm wide, 63.5 cm long. The limit is 30.0 cm wide, 80.0 cm long and 60.0 cm high (rule 3.b). Size Score = (60 - height) + (30 - width) + (80 - length) (rule 5.d)."),
        ("Elevator (rules 5.f, 3.j)", "What does it earn?", "One Type 1 Elevator. Rule 5.f gives 50 points for the first successful use of each type, if the ball reaches the top track and keeps travelling. The review does not judge the IMA, which the manual leaves unclear."),
        ("Loop (rules 3.k.iii, 3.k.vi, 5.g)", "How tall, and will it work?", "A circular Loop with an inside radius of 8.0 cm has a height of 2R = 16.0 cm if the POI is at the bottom (rule 3.k.iii). Rule 5.g gives 3 points per whole cm: 48 points. The ball must stay in contact all the way round (rule 3.k.vi)."),
        ("Time (rules 5.e, 4.e)", "How is it tuned?", "A leveling screw changes the Run Time. Rule 4.e lets the team adjust before each run. Calibration runs gave: 2 mm 58.0 s, 4 mm 51.5 s, 6 mm 44.5 s, 8 mm 38.2 s."),
    ], ["3.b", "5.d", "5.f", "3.k.iii", "3.k.vi", "5.g", "4.e", "5.e"])
    b.steps("The review in five steps", [
        ("1. Legality", "Check every must in rules 3.b to 3.i. A magnet anywhere is a violation of rule 3.i."),
        ("2. Size Score", "Apply rule 5.d to the measured dimensions in tenths of a centimeter."),
        ("3. Loop test", "For a circular loop of path radius Rc = R - r, an ideal solid ball needs a drop of at least Rc x (2 + (1 + 0.4) / 2) = 2.7 Rc above the loop bottom. Real friction raises the true minimum."),
        ("4. Tuning", "Interpolate between the two calibration runs that bracket the Target Time (rule 4.e)."),
        ("5. Score the options", "Compute each option's Run Score by rule 5.c and compare. Choose by net points, not by size of the gain alone."),
    ], rules=["3.b", "5.d", "5.c", "4.e"])
    improved = merged({"run_cs": 4730, "h_t": 584, "elevators": [1, 2]})
    b.gallery("Where the points are, and where the margins are", "The first picture sums the score by part. The second shows how close the design is to its limits.",
              [_fig_breakdown(figs, BASE, improved), _fig_margins(figs)], ["5.c", "3.b"])

    min_drop = D.safe_round(D.loop_min_drop((R_LOOP - R_BALL) / 100, K) * 100, 2)
    b.worked("Worked example: the loop test",
             "The Loop has an inside radius R of 8.0 cm and the ball has a radius r of 0.8 cm. The ball is a solid sphere (k = 0.4). What is the smallest release drop, measured to the ball's center above the loop-bottom level, that an ideal ball needs?",
             ["Path radius of the ball's center: Rc = R - r = 8.0 - 0.8 = 7.2 cm.", "At the top, contact needs v^2 = g Rc. Energy: g H = 2 g Rc + (1 + k) v^2 / 2 = g Rc (2 + 0.7).",
              f"H = 2.7 x 7.2 = {min_drop} cm.", "The plan releases from 26.0 cm, so the ideal margin is 6.56 cm. Friction eats into that margin (rule 3.k.vi needs contact all the way round)."],
             kind="G.min_drop", inputs={"R_cm": R_LOOP, "r_cm": R_BALL, "k": K}, answer=min_drop, rules=["3.k.vi"])
    b.worked("Worked example: score the baseline and the improved plan",
             f"Baseline: Run Time 52.3 s for a 47 s Target Time, Type 1 Elevator succeeded, 16.0 cm Loop completed. Improved: tuned to 47.3 s and a second Elevator type that adds 6.0 cm of height. What are the two Run Scores?",
             [f"Baseline Size Score: (60 - 52.4) + (30 - 21.0) + (80 - 63.5) = 7.6 + 9.0 + 16.5 = {D.fmt_tenths(size_t)}.",
              "Baseline Time Score: 52 full seconds gives bonus 235 and penalty 5 x 5 = 25: 210. Elevator 50. Loop 3 x 16 = 48.",
              f"Baseline Run Score (rule 5.c) = {D.fmt_tenths(size_t)} + 210 + 50 + 48 = {base_total / 10:g}.",
              f"Improved: Size Score {D.fmt_tenths(run_obj(improved).size_t())}, Time Score 235, Elevators 100, Loop 48: {run_obj(improved).score_t() / 10:g}."],
             kind="G.run_score", inputs={"run": improved}, answer=run_obj(improved).score_t() / 10, rules=["5.c", "5.d", "5.e", "5.f", "5.g"])

    # checkpoints
    def pts(v):
        return f"{v:g} points"

    key = size_t / 10
    wrong = [((D.size_score_t(BASE["h_t"], BASE["w_t"], BASE["l_t"]) - 100) / 10 + 4.3, "Each term was subtracted from the wrong limit."),
             ((BASE["h_t"] + BASE["w_t"] + BASE["l_t"]) / 10, "The dimensions were added; rule 5.d subtracts each from its limit."),
             ((600 - BASE["h_t"]) / 10, "Only the height term was used."), (((600 - BASE["h_t"]) + (300 - BASE["w_t"])) / 10, "The length term was left out.")]
    wrong = [(v, m) for v, m in wrong if v != key][:3]
    b.check(C.numeric_checkpoint(f"{SLUG}-c1", "Size Score", "The device is 52.4 cm high, 21.0 cm wide and 63.5 cm long. By rule 5.d what is its Size Score?", key, wrong, pts,
                                 "(60 - 52.4) + (30 - 21.0) + (80 - 63.5) = 7.6 + 9.0 + 16.5 = 33.1.", "recall", rng, kind="G.size_score",
                                 inputs={"h_t": 524, "w_t": 210, "l_t": 635}, rules=["5.d"]))
    rc = R_LOOP - R_BALL
    wrong = [(D.safe_round(2 * rc, 2), "Only the height of the top (2 Rc) was used, which leaves the ball with no speed there."),
             (D.safe_round(2.5 * rc, 2), "Rotation was ignored (a sliding ball); a rolling solid ball also needs energy for spin."),
             (D.safe_round(2.7 * R_LOOP, 2), "The loop radius R was used where the ball's center path radius R - r belongs.")]
    b.check(C.numeric_checkpoint(f"{SLUG}-c2", "Loop minimum", "A circular Loop has an inside radius of 8.0 cm and a solid ball with radius 0.8 cm rolls inside it. Ignoring friction, what is the smallest drop of the ball's center above the loop-bottom level that keeps it in contact at the top? Use H = Rc (2 + (1 + k) / 2) with k = 0.4 and Rc = R - r.",
                                 min_drop, wrong, lambda v: f"{v:.2f} cm", "Rc = 7.2 cm; H = 7.2 x 2.7 = 19.44 cm.", "application", rng, kind="G.min_drop",
                                 inputs={"R_cm": R_LOOP, "r_cm": R_BALL, "k": K}, rules=["3.k.vi"]))
    drop = 18.6
    verdict = "yes" if D.contact_ok_at_top(drop / 100, rc / 100, K) else "no"
    b.check(C.checkpoint(f"{SLUG}-c3", "Will the loop complete?",
                         f"For a circular Loop with inside radius R = 8.0 cm, a solid ball of radius r = 0.8 cm rolling without slipping (k = I/(m r^2) = 0.4) must keep contact at the top, which needs a drop H of its center above the loop-bottom level of at least Rc (2 + (1 + k)/2) with Rc = R - r. A teammate lowers the release so the drop is 18.6 cm. Ignoring friction, will the ball complete the Loop?",
                         "No: the ideal minimum is 19.44 cm and 18.6 cm falls short",
                         [("Yes: 18.6 cm is above the 14.4 cm height of the top of the ball's path", "That compares with 2 Rc and ignores the speed the ball needs at the top."),
                          ("Yes: a ball that only slides would need 18.0 cm, so 18.6 cm is enough", "A rolling solid ball also stores energy in spin, so the sliding value is too low."),
                          ("Yes: the Loop is only 16.0 cm tall, so any drop of 16.0 cm or more works", "The Loop's height is not the drop needed; the ball needs speed at the top.")],
                         "H_min = 2.7 x 7.2 = 19.44 cm. 18.6 cm is less, so the ideal ball loses contact before the top (rule 3.k.vi).", "transfer", rng, kind="G.loop_completes",
                         inputs={"R_cm": R_LOOP, "r_cm": R_BALL, "k": K, "drop_cm": drop}, answer=verdict, rules=["3.k.vi"]))
    tgt = 47.0
    sx = D.safe_round(D.interpolate_setting(CAL, tgt), 2)
    nearest = min(CAL, key=lambda p: abs(p[1] - tgt))[0]
    sl01 = (CAL[1][1] - CAL[0][1]) / (CAL[1][0] - CAL[0][0])
    wrong = [(nearest, "The calibration run nearest the target was used instead of interpolating."), (D.safe_round(CAL[1][0] + (tgt - CAL[1][1]) / sl01, 2), "A line through the first two runs was extended instead of using the bracketing pair."),
             ((CAL[1][0] + CAL[2][0]) / 2, "The midpoint of the two bracketing settings was used, which ignores where 47 s sits between 51.5 s and 44.5 s.")]
    b.check(C.numeric_checkpoint(f"{SLUG}-c4", "Setting for the target",
                                 "Calibration runs: 2 mm gave 58.0 s, 4 mm gave 51.5 s, 6 mm gave 44.5 s and 8 mm gave 38.2 s. By linear interpolation between the two runs that bracket 47 s, what setting should you try?",
                                 sx, wrong, lambda v: f"{v:.2f} mm", "4 + (47 - 51.5) x (6 - 4) / (44.5 - 51.5) = 4 + 1.2857 = 5.29 mm.", "application", rng, kind="G.interp",
                                 inputs={"pts": [list(p) for p in CAL], "target": tgt}, rules=["4.e", "5.e"]))
    imp_total = run_obj(improved).score_t() / 10
    wrong = [(imp_total - 6, "The 6.0 cm height cost of the second Elevator was subtracted twice."), (imp_total - run_obj(improved).size_t() / 10, "The Size Score was left out of the sum in rule 5.c."),
             (imp_total + 6, "The extra height was added to the Size Score instead of subtracted.")]
    b.check(C.numeric_checkpoint(f"{SLUG}-c5", "Improved plan",
                                 "Baseline: device 52.4 cm high, 21.0 cm wide, 63.5 cm long, Run Time 52.3 s for a 47 s Target Time, Type 1 Elevator succeeded, 16.0 cm Loop completed. "
                                 "Improved plan: Run Time 47.3 s and a second Elevator type that works and makes the device 6.0 cm taller (58.4 cm). What is the Run Score of the improved plan?",
                                 imp_total, wrong, pts, "Size 27.1 + Time 235 + Elevators 100 + Loop 48 = 410.1.", "application", rng, kind="G.run_score", inputs={"run": improved},
                                 rules=["5.c", "5.d", "5.e", "5.f", "5.g"]))
    scores = {k: run_obj(merged(o)).score_t() for k, (o, _t) in OPTIONS.items()}
    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    if ranked[0][1] == ranked[1][1]:
        raise D.Refuse("best option tied")
    best = ranked[0][0]
    deltas = {k: (v - base_total) / 10 for k, v in scores.items()}
    b.check(C.checkpoint(f"{SLUG}-c6", "The best single change",
                         "The baseline is 52.4 cm high, 21.0 cm wide, 63.5 cm long, Run Time 52.3 s for a 47 s Target Time, one Type 1 Elevator and a 16.0 cm Loop. Assuming each change works as planned, which single change adds the most points?",
                         f"{OPTIONS[best][1]}", [(OPTIONS[k][1], f"Net change is {deltas[k]:+g} points, less than the best option once every part of rule 5.c is counted.") for k in OPTIONS if k != best],
                         "Change in Run Score, using Size = (60 - H) + (30 - W) + (80 - L), Time 5 per full second up to the target minus 5 per full second past it, Elevator 50 per type, Loop 3 per whole cm: Tuning the Run Time to 47.3 s: Time Score 210 to 235 = +25. Adding a second Elevator type that is 6.0 cm taller: +50 and height costs 6.0 = +44. Raising the Loop to 20.0 cm and making the device 4.0 cm taller: Loop 48 to 60 = +12 and height costs 4.0 = +8. Shortening the device by 5.5 cm: +5.5. The best is the second Elevator type.", "transfer", rng, kind="G.best_option",
                         inputs={"base": BASE, "options": {k: o for k, (o, _t) in OPTIONS.items()}}, answer=best, rules=["5.c", "5.d", "5.e", "5.f", "5.g"]))
    design = {"h_cm": 57.0, "w_cm": 28.0, "l_cm": 78.0, "magnets": True}
    viol = L.violations(design)
    if viol != ["3.i"]:
        raise D.Refuse("legality design must break exactly rule 3.i")
    b.check(C.checkpoint(f"{SLUG}-c7", "Legal?",
                         "A device is 57.0 cm high, 28.0 cm wide and 78.0 cm long. It has one labeled Start Line and one labeled Finish Line, a stopping mechanism after the Finish Line, and a small magnet near the Finish Line that slows the ball. Which rule does it break?",
                         "Rule 3.i: no magnets, electrical or electronic parts",
                         [("Rule 3.b: it is larger than the size limit", "57.0, 28.0 and 78.0 cm are all inside 60.0, 30.0 and 80.0 cm."),
                          ("Rule 3.h: it has no stopping mechanism", "The device does have a stopping mechanism."),
                          ("Rule 3.f: it has more than one Start Line", "It has exactly one Start Line and one Finish Line.")],
                         "Rule 3.i says magnets, electrical and electronic devices may not be used for any part of the Roller Coaster. The size is within rule 3.b.", "application", rng,
                         kind="G.violations", inputs={"design": design}, answer=viol, rules=["3.i", "3.b"]))
    b.summary([
        "Review in order: legality (rules 3.b to 3.i), Size Score (5.d), loop feasibility (3.k.vi), tuning (4.e, 5.e), then Run Score (5.c).",
        "Each cm of height costs 1 Size point. A Loop earns 3 points per whole cm (5.g) and an Elevator type earns 50 (5.f), so net points decide.",
        "An ideal solid ball needs a drop of 2.7 Rc to complete a circular loop; real friction needs more.",
        "Interpolate a setting between the two calibration runs that bracket the Target Time, then test it.",
        "No magnets, electrical or electronic parts anywhere (rule 3.i).",
    ], "You have finished the course. Build, tune, log and compete.")
    return b.done()
