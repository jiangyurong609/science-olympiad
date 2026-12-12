"""Unit 0, lesson 6: exchange rates, tie-breakers and tiers (rules 5.d-5.i, 5.h)."""
from __future__ import annotations

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course import legality as L
from app.services.rc_course.lessons import _h_a as H

SLUG = "rc-score-tradeoffs-tiebreaks"
SEQ = 6
TITLE = "Trade-offs, Tie-breakers and Tiers"
SUMMARY = "What a centimeter, a second, an Elevator and a Loop centimeter are each worth, how ties are broken and what the tiers mean."
RULES = ["5.d", "5.e.i", "5.f", "5.g", "5.h.i", "5.h.ii", "5.h.iii", "5.h.iv", "5.i", "5.i.i", "5.i.ii", "5.i.iii", "5.i.iv", "4.k.tb"]
CONTESTED = [
    {"id": "C5", "statement": "How Tier 1, Tier 2 and Tier 3 teams rank against each other.",
     "why": "Rule 5.h lists the tiers but this event's text does not say how a Tier 2 or Tier 3 team is ranked relative to Tier 1.",
     "reading_used": "The lesson says what each tier is and that the ranking is not spelled out here; it keys only the classification of a run."},
    {"id": "C6", "statement": "Which run's Loop, Size and Time Scores feed the rule 5.i tie-breakers when a team's two runs differ.",
     "why": "Rule 5.i lists the order but not which run supplies the numbers.",
     "reading_used": "Every keyed tie-break uses one run per team, the run behind the Final Score; the lesson says the manual does not settle the two-run case."}]


def _fig_rates(figs: C.Figures):
    fig, ax = figs.new(8.0, 4.8)
    labels = ["1 cm off any\ndimension", "1 full second\ncloser (below target)", "1 whole cm\nof Loop", "1 Elevator\ntype"]
    vals = [1, 5, 3, 50]
    bars = ax.bar(labels, vals, color=[C.C_BLUE, C.C_ORANGE, C.C_PURPLE, C.C_GREEN])
    for bar, v in zip(bars, vals):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 1, f"{v}", ha="center")
    ax.set_ylabel("Points")
    ax.set_xlabel("Change to the device or the run")
    ax.set_title("Exchange rates in the Run Score")
    ax.set_ylim(0, 58)
    return figs.save(fig, "rates", alt="Bar chart of exchange rates: 1 point for a centimeter saved in any dimension, 5 points for a full second closer to the target below it, 3 points for a whole centimeter of Loop and 50 points for an Elevator type.",
                     label="What each change is worth", note="Rates from rules 5.d, 5.e, 5.f and 5.g.", generator="rule 5 constants")


TEAM_X = D.Run(400, 200, 500, 3810, 40, True, (1,), 120)
TEAM_Y = D.Run(300, 150, 340, 4020, 40, True, (), 150)


def _fig_ladder(figs: C.Figures):
    pl = C.plt()
    fig, ax = figs.new(8.0, 3.8)
    ax.axis("off")
    rows = []
    for name, r in (("Team X", TEAM_X), ("Team Y", TEAM_Y)):
        rows.append([name, f"{r.score_t() / 10:g}", f"{D.loop_score(r.loop_t)}", f"{r.size_t() / 10:g}", f"{r.time_pts()}"])
    tbl = ax.table(cellText=rows, colLabels=["Team", "Run Score", "1st: Loop Score", "2nd: Size Score", "3rd: Time Score"], loc="center", cellLoc="center")
    tbl.scale(1, 2.2)
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(10)
    ax.set_title("Tied at 336 points: the first line that differs decides (rule 5.i)", pad=18)
    return figs.save(fig, "ladder", alt="Table of two teams tied at 336 points showing Loop Score 36 and 45, Size Score 60 and 91, Time Score 190 and 200; Team Y wins at the first tie-break, the Loop Score.",
                     label="A tie broken by the Loop Score", note="Both teams: one run each, no Elevator for Team Y.", generator="derive.Run components for two example scoresheets")


def build(figs: C.Figures) -> C.Lesson:
    assert TEAM_X.score_t() == TEAM_Y.score_t()
    b = C.LessonBuilder(SLUG, TITLE, 0, SEQ, SUMMARY, RULES, figs, minutes=22)
    rng = b.rng_for("x")
    b.opening("Strategy", "What is a change worth?",
              "A design choice is only good if the points it earns are larger than the points it costs. This lesson turns the formulas of rule 5 into exchange rates, "
              "then covers the tie-breakers (rule 5.i) and the tiers (rule 5.h).", ["5.i", "5.h.i"])
    b.cards("The exchange rates",
            "Each rate comes straight from one formula.", [
                ("A centimeter of size", "Rule 5.d", "Any dimension 1 cm smaller is 1 more point."),
                ("A second of time", "Rule 5.e.i", "Below the Target Time, each full second closer is 5 more points."),
                ("An Elevator type", "Rule 5.f", "50 points once per type, up to two types."),
                ("A centimeter of Loop", "Rule 5.g", "3 points for each whole centimeter of Loop height. If a taller Loop makes the whole device taller, it also costs 1 point per centimeter of height (rule 5.d)."),
            ], ["5.d", "5.e.i", "5.f", "5.g"])
    b.steps("How to compare two options",
            [("1. Write the gain", "Points the option earns by the formulas of rule 5."), ("2. Write the cost", "Points it loses, such as centimeters added to a dimension (rule 5.d)."),
             ("3. Subtract", "Net points = gain - cost."), ("4. Check the conditions", "A gain only counts if the Loop or Elevator works (rules 5.f, 5.g).")], rules=["5.d", "5.f", "5.g"])
    b.cards("Ties and tiers",
            "Two more rules decide placing when scores are equal or a run breaks a rule.", [
                ("Tie-breakers (rule 5.i)", "In what order?", "Highest Loop Score first (5.i.i), then highest Size Score (5.i.ii), then highest Time Score (5.i.iii), then the longest time the ball ran before leaving the device or stopping (5.i.iv)."),
                ("Which run?", "Not settled", "The manual does not say which run supplies the numbers when a team's two runs differ. The examples here use one run per team."),
                ("Tier 1 (rule 5.h.i)", "No violations", "A run with no violations."),
                ("Tier 2 (rule 5.h.ii)", "Any violation", "A run with any construction or competition violations."),
                ("Tier 3 (rule 5.h.iii)", "Not impounded", "A team with a Roller Coaster or ball that was not impounded during the impound period."),
                ("Participation points (rule 5.h.iv)", "No run", "Awarded to teams who cannot start any run within the 8 minutes or have unresolved safety issues. How the tiers rank against each other is not spelled out in this event's text."),
            ], ["5.i", "5.i.i", "5.i.ii", "5.i.iii", "5.i.iv", "5.h.i", "5.h.ii", "5.h.iii", "5.h.iv"])
    b.cards("Examples of violations that make a Tier 2 run",
            "Rule 5.h.ii calls any construction or competition violation Tier 2. These are violations drawn from the construction rules.", [
                ("Stored energy (rule 3.e)", "Rubber band or spring", "No added energy by stored potential energy is allowed, for example springs or rubber bands (rule 3.e)."),
                ("Magnets (rule 3.i)", "Magnets, electrical or electronic parts", "They may not be used for any part of the Roller Coaster (rule 3.i)."),
                ("No stopping mechanism (rule 3.h)", "After the Finish Line", "The device must include a mechanism that safely stops the ball after it crosses the Finish Line (rule 3.h)."),
                ("Oversize (rule 3.b)", "Larger than 30.0 x 80.0 x 60.0 cm", "The device must be no larger than the envelope at all times (rule 3.b)."),
                ("Moved Finish Line (rule 3.g)", "Lines changed after impound", "The relative positions of the Start Line and Finish Line must not change after impound (rule 3.g)."),
            ], ["3.e", "3.e.stored", "3.i", "3.h", "3.b", "3.g", "5.h.ii"])
    f1, f2 = _fig_rates(figs), _fig_ladder(figs)
    b.gallery("Rates and a tie", "Compare the heights of the bars, then read the tie-break table from left to right.", [f1, f2], ["5.i"])
    b.worked("Worked example: a taller Loop",
             "A team can add a Loop 15.0 cm high. Building it raises the whole device by 6.0 cm. What is the net change in points?",
             ["Gain (rule 5.g): 15 whole centimeters x 3 = 45 points.", "Cost (rule 5.d): the device is 6.0 cm higher, so 6.0 points are lost.", "Net = 45 - 6.0 = 39.0 points."],
             kind="A.net_loop", inputs={"loop_t": 150, "added_t": 60}, answer=390, rules=["5.g", "5.d"])
    b.worked("Worked example: break a tie",
             f"Team X and Team Y both have {TEAM_X.score_t() / 10:g} points. Team X has a Loop Score of {D.loop_score(TEAM_X.loop_t)} and Team Y has {D.loop_score(TEAM_Y.loop_t)}. Who wins?",
             ["The first tie-break is the highest Loop Score (rule 5.i.i).", f"Team Y has {D.loop_score(TEAM_Y.loop_t)}, Team X has {D.loop_score(TEAM_X.loop_t)}.", "Team Y wins; the later tie-breakers are not needed."],
             kind="A.tiebreak", inputs={"a": H.run_dict(TEAM_X), "b": H.run_dict(TEAM_Y)}, answer="B", rules=["5.i.i"])

    # net loop
    loop_t, add_t = 130, 50
    key = D.loop_score(loop_t) * 10 - add_t
    b.check(C.numeric_checkpoint(
        f"{SLUG}-c1", "Net points of a Loop", "A team adds a completed Loop 13.0 cm high. It raises the whole device's height by 5.0 cm. What is the net change in the Run Score?",
        key, [(D.loop_score(loop_t) * 10, "Ignores the cost: 5.0 cm more height costs 5.0 points."), (D.loop_score(loop_t) * 10 + add_t, "Adds the cost instead of subtracting it."), (130 - add_t, "Scores 1 point per centimeter of Loop instead of 3.")],
        H.pts_t, "Gain 13 x 3 = 39. Cost 5.0. Net 34.0 points.", "application", rng, kind="A.net_loop", inputs={"loop_t": loop_t, "added_t": add_t}, rules=["5.g", "5.d"]))
    # net elevator
    add2 = 80
    key2 = 500 - add2
    b.check(C.numeric_checkpoint(
        f"{SLUG}-c2", "Net points of an Elevator", "A team adds a working Elevator of a type it did not have, and the Elevator succeeds in the run. It makes the device 8.0 cm longer, and the device stays within the rule 3.b limits. Height, width, Time Score and Loop Score do not change. What is the net change in the Run Score?",
        key2, [(500, "Ignores the 8.0 points lost to the extra length."), (500 + add2, "Adds the cost instead of subtracting it."), (50 - add2 // 10, "Treats the Elevator as worth 5 points instead of 50.")],
        H.pts_t, "Gain 50. Cost 8.0. Net 42.0 points.", "application", rng, kind="A.net_elevator", inputs={"added_t": add2}, rules=["5.f", "5.d"]))
    # worth more
    opts = [{"label": "Trim 4.0 cm off the length", "kind": "trim", "cm_t": 40}, {"label": "Finish 1 full second closer to a Target Time you are below", "kind": "seconds", "n": 1},
            {"label": "Add 2 whole centimeters of Loop height at no cost in device height", "kind": "loop_cm", "n": 2}, {"label": "Trim 1.0 cm off the width", "kind": "trim", "cm_t": 10}]
    vals = {"trim": lambda o: o["cm_t"], "seconds": lambda o: 50 * o["n"], "loop_cm": lambda o: 30 * o["n"]}
    vs = [vals[o["kind"]](o) for o in opts]
    if len(set(vs)) != 4:
        raise D.Refuse("tie among options")
    top = opts[vs.index(max(vs))]["label"]
    b.check(C.checkpoint(
        f"{SLUG}-c3", "Which change is worth most?", "Which single change adds the most points to the Run Score?", top,
        [(o["label"], f"Worth {vs[i] / 10:g} points, which is less than the best option.") for i, o in enumerate(opts) if o["label"] != top],
        "Values: " + "; ".join(f"{o['label']} = {vs[i] / 10:g}" for i, o in enumerate(opts)) + ".", "application", rng, kind="A.worth_more", inputs={"options": opts}, answer=top, rules=["5.d", "5.e.i", "5.g"]))
    # tie-breaks
    b.check(C.checkpoint(
        f"{SLUG}-c4", "Break the tie (Loop first)",
        f"Team X and Team Y each have a Run Score of {TEAM_X.score_t() / 10:g}. Team X: Loop Score {D.loop_score(TEAM_X.loop_t)}, Size Score {TEAM_X.size_t() / 10:g}, Time Score {TEAM_X.time_pts()}. Team Y: Loop Score {D.loop_score(TEAM_Y.loop_t)}, Size Score {TEAM_Y.size_t() / 10:g}, Time Score {TEAM_Y.time_pts()}. Using one run per team, who wins the tie under rule 5.i?",
        "Team Y", [("Team X", "Compares the Time Score first; the first tie-break is the Loop Score."), ("They stay tied", "Rule 5.i gives an order for breaking ties."), ("Team X, because it has an Elevator", "The Elevator Score is not a tie-breaker.")],
        "Rule 5.i.i: the highest Loop Score wins the tie, 45 to 36.", "application", rng, kind="A.tiebreak", inputs={"a": H.run_dict(TEAM_X), "b": H.run_dict(TEAM_Y)}, answer="B", rules=["5.i", "5.i.i"]))
    z1 = D.Run(400, 200, 400, 3040, 30, True, (1,), 100)
    z2 = D.Run(350, 150, 400, 2820, 30, True, (1,), 100)
    if z1.score_t() != z2.score_t():
        raise D.Refuse("not tied")
    if not (D.time_reading_safe(z1.run_cs, 30) and D.time_reading_safe(z2.run_cs, 30)):
        raise D.Refuse("reading")
    b.check(C.checkpoint(
        f"{SLUG}-c5", "Break the tie (Size second)",
        f"Team P and Team Q each have a Run Score of {z1.score_t() / 10:g}. Team P: Size Score {z1.size_t() / 10:g} + Time Score {z1.time_pts()} + Elevator Score 50 + Loop Score {D.loop_score(z1.loop_t)}. Team Q: Size Score {z2.size_t() / 10:g} + Time Score {z2.time_pts()} + Elevator Score 50 + Loop Score {D.loop_score(z2.loop_t)}. Using one run per team, who wins the tie under rule 5.i?",
        "Team Q", [("Team P", "Compares the Time Score; the Size Score is the second tie-break and Team Q's is higher."), ("They stay tied because the Loop Scores match", "Equal Loop Scores send the tie to the next tie-break, the Size Score."), ("Team P, because its Time Score is higher", "The Time Score is only the third tie-break; the Size Score is checked first.")],
        "Rule 5.i: the Loop Scores are equal, so the Size Score decides, 80.0 for Team Q against 70.0 for Team P.", "application", rng, kind="A.tiebreak", inputs={"a": H.run_dict(z1), "b": H.run_dict(z2)}, answer="B", rules=["5.i.i", "5.i.ii"]))
    d_stored = {"h_cm": 40.0, "w_cm": 20.0, "l_cm": 50.0, "stored_energy": True}
    assert L.violations(d_stored) == ["3.e.stored"]
    b.check(C.checkpoint(
        f"{SLUG}-c6", "Classify a run (violation)",
        "A team impounded its device and ball on time. During the run its ball is also pushed along by a rubber band that is part of the track. Under rule 5.h, what kind of run is this?",
        "Tier 2", [("Tier 1", "Tier 1 is a run with no violations; a rubber band breaks rule 3.e."), ("Tier 3", "Tier 3 is for a device or ball that was not impounded; this one was."), ("Participation points only", "Those are for teams that cannot start a run or have unresolved safety issues.")],
        "A rubber band is stored energy, which rule 3.e does not allow. A run with any construction violation is Tier 2 (rule 5.h.ii).", "transfer", rng, kind="A.tier", inputs={"design": d_stored, "impounded": True}, answer="Tier 2", rules=["5.h.ii", "3.e.stored"]))
    d_ok = {"h_cm": 40.0, "w_cm": 20.0, "l_cm": 50.0}
    b.check(C.checkpoint(
        f"{SLUG}-c7", "Classify a run (not impounded)",
        "A team's ball was not impounded during the impound period. Its device is otherwise within the size limits and uses only gravity. Under rule 5.h, which tier does this fall in?",
        "Tier 3", [("Tier 1", "Tier 1 requires no violations, and an unimpounded ball is a Tier 3 case."), ("Tier 2", "Tier 2 is for construction or competition violations during a run; rule 5.h.iii names this case Tier 3."), ("Tier 0", "There is no such tier.")],
        "Rule 5.h.iii: a team with a Roller Coaster or ball not impounded during the impound period is Tier 3.", "transfer", rng, kind="A.tier", inputs={"design": d_ok, "impounded": False}, answer="Tier 3", rules=["5.h.iii"]))
    b.summary(["Exchange rates: 1 point per centimeter saved, 5 per full second closer to the target, 3 per whole centimeter of Loop, 50 per Elevator type.",
               "Net points = points earned - points the change costs elsewhere; check that the feature will really work.",
               "Ties are broken by Loop Score, then Size Score, then Time Score, then the longest time before the ball left or stopped (rule 5.i).",
               "Tier 1 is no violations, Tier 2 any violation, Tier 3 not impounded (rule 5.h); how tiers rank is not spelled out in this event's text."],
              "Next unit: the build constraints and safety.")
    return b.done()
