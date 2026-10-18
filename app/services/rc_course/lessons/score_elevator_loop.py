"""Unit 0, lesson 5: Elevator Score and Loop Score (rules 5.f, 5.g, 3.j, 3.k, 4.k)."""
from __future__ import annotations

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course import legality as L
from app.services.rc_course.lessons import _h_a as H

SLUG = "rc-score-elevator-loop"
SEQ = 5
TITLE = "Elevator and Loop Points"
SUMMARY = "How 50 points per Elevator type and 3 points per whole centimeter of Loop are earned, and which conditions cancel them."
RULES = ["3.j", "3.j.i.1", "3.j.i.2", "3.j.v", "3.k", "3.k.iii", "3.k.iv", "3.k.v", "3.k.vi", "4.k.partial", "5.f", "5.f.cond", "5.g", "5.g.cond"]
CONTESTED = [{
    "id": "C3", "statement": "Whether 'with an IMA of less than 1' in rule 3.j.i modifies the whole combination or only the wheel-and-axle or pulley.",
    "why": "The sentence structure allows both; a second-class lever alone always has an IMA above 1. The manual does not say how the Event Supervisor checks it (C11).",
    "reading_used": "This lesson scores Elevators by the conditions in rule 5.f and the 10 cm lift; it never keys the IMA reading."}]

REASON_TEXT = {
    "3.k.ii": "The Loop track is fully enclosed", "3.k.iv": "The Loop height is not labeled", "3.k.v": "The two sections at the POI do not touch at a labeled point",
    "3.k.vi": "The ball does not stay on the track through the Loop", "3.j": "The Elevator is not clearly labeled", "3.j.i": "The Elevator lifts the ball less than 10 cm",
    "5.f": "The ball does not reach the top track and keep travelling"}


def _fig_loop(figs: C.Figures):
    hs = [x / 10 for x in range(0, 301)]
    ys = [D.loop_score(int(round(h * 10))) for h in hs]
    fig, ax = figs.new(8.0, 5.0)
    ax.plot(hs, ys, color=C.C_PURPLE, lw=2.2, drawstyle="steps-post")
    ax.annotate("17.9 cm counts as 17 whole cm: 51 points", (17.9, 51), xytext=(2, 70), arrowprops={"arrowstyle": "->"})
    ax.set_xlabel("Loop height, POI to highest inner point (cm)")
    ax.set_ylabel("Loop Score (points)")
    ax.set_title("Loop Score is a staircase of whole centimeters")
    return figs.save(fig, "loop", alt="Step graph of Loop Score against Loop height from 0 to 30 cm: the score rises by 3 points at each whole centimeter, reaching 90 points at 30 cm.",
                     label="Loop Score against Loop height", note="Only whole centimeters count (rule 5.g).", generator="derive.loop_score over 0.1 cm steps")


def _fig_elev(figs: C.Figures):
    fig, ax = figs.new(7.0, 4.6)
    labels = ["No Elevator", "Type 1 only", "Type 2 only", "Both types"]
    vals = [D.elevator_score(s) for s in [(), (1,), (2,), (1, 2)]]
    bars = ax.bar(labels, vals, color=[C.C_LIGHT, C.C_GREEN, C.C_GREEN, C.C_BLUE])
    for bar, v in zip(bars, vals):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 2, f"{v}", ha="center")
    ax.set_ylabel("Elevator Score (points)")
    ax.set_xlabel("Elevator types that succeeded (rule 5.f)")
    ax.set_title("Elevator Score: 50 points per type, at most 100")
    ax.set_ylim(0, 115)
    return figs.save(fig, "elevator", alt="Bar chart of Elevator Score: 0 points with no Elevator, 50 with only Type 1, 50 with only Type 2 and 100 with both types.",
                     label="Elevator Score by types that succeeded", note="Each type scores once (rule 3.j.v).", generator="derive.elevator_score")


def _elev(t, **kw):
    return {"type": t, "labeled": True, "lift_cm": 12.0, "ball_continues": True, **kw}


def build(figs: C.Figures) -> C.Lesson:
    b = C.LessonBuilder(SLUG, TITLE, 0, SEQ, SUMMARY, RULES, figs, minutes=22)
    rng = b.rng_for("x")
    b.opening("Scoring", "Fifty points a lift, three points a centimeter",
              "The Elevator Score and the Loop Score are the two parts of the Run Score you can choose to add. Rule 5.f gives 50 points for each "
              "type of Elevator that works, and rule 5.g gives 3 points for each whole centimeter of Loop height. Both have conditions. A missed "
              "condition turns the points into zero, so learn the conditions as well as the numbers.", ["5.f", "5.g"])
    b.cards("Elevator Score (rules 5.f, 3.j)",
            "Up to 2 distinct types of clearly labeled Elevators may be included to earn points (rule 3.j).", [
                ("50 points per type", "How much?", "Rule 5.f: 50 points for each first successful use of each type of Elevator. Each type may earn points only once (rule 3.j.v)."),
                ("Two types exist", "Which ones?", "Type 1 is a first-class lever with a wheel and axle (rule 3.j.i (1)). Type 2 is a second-class lever with a pulley (rule 3.j.i (2)). Both must raise the ball vertically at least 10 cm. Two Elevators of the same type earn the 50 points once."),
                ("The ball must keep going", "What is the condition?", "Rule 5.f: the ball must reach the track at the top of the Elevator, meet all the requirements in rule 3.j, and continue traveling on the track."),
                ("The maximum", "How many points?", "Two types at 50 points each is 100 points."),
            ], ["5.f", "3.j", "3.j.v", "3.j.i.1", "3.j.i.2", "5.f.cond"])
    b.cards("Loop Score (rules 5.g, 3.k)",
            "A Loop is a continuously concave section of track that appears to cross itself at the Point of Intersection (POI) (rule 3.k).", [
                ("3 points per whole centimeter", "How is height scored?", "Rule 5.g measures from the POI to the highest inner point of the Loop. A 17.9 cm Loop has 17 whole centimeters, so 51 points."),
                ("Labeled height", "What must be marked?", "The measurement from the POI to the highest inside point must be clearly labeled for the Loop to count (rule 3.k.iv). The two sections of track at the POI must touch at a clearly labeled point (rule 3.k.v)."),
                ("Not enclosed, in contact", "What must the ball do?", "The track must not be fully enclosed anywhere in the Loop (rule 3.k.ii). The ball must stay in contact with the track and be completely unsupported from below at the highest point (rule 3.k.vi)."),
                ("Completed Loops only", "When are points given?", "Rule 5.g: only if the ball successfully completes the Loop and fulfills all the requirements in rule 3.k."),
            ], ["5.g", "3.k", "3.k.iii", "3.k.iv", "3.k.v", "3.k.ii", "3.k.vi", "5.g.cond"])
    b.cards("Partial credit when the run ends early",
            "A run can end before the ball finishes.", [
                ("Before timing stops", "What still counts?", "Rule 4.k: only the Elevators and Loop that are successful before timing stops can receive their points."),
                ("After timing stops", "What does not?", "A Loop the ball would have completed one second after timing stopped earns nothing.")], ["4.k.partial"])
    f1, f2 = _fig_loop(figs), _fig_elev(figs)
    b.gallery("The two staircases", "Loop points rise in steps of 3 at each whole centimeter. Elevator points come in two steps of 50.", [f1, f2], ["5.f", "5.g"])
    b.worked("Worked example: a Loop height that is not whole",
             "A completed Loop measures 17.9 cm from the POI to the highest inner point. What is the Loop Score?",
             ["Rule 5.g counts whole centimeters only.", "17.9 cm contains 17 whole centimeters.", f"Loop Score = 17 x 3 = {D.loop_score(179)} points."],
             kind="A.loop_score", inputs={"loop_t": 179}, answer=D.loop_score(179), rules=["5.g"])
    b.worked("Worked example: both Elevator types and a Loop",
             "Both Elevator types succeed and the ball completes a 12.4 cm Loop. What are the Elevator Score, the Loop Score and their total?",
             ["Elevator Score: 2 types x 50 = 100 points (rule 5.f).", f"Loop Score: 12 whole centimeters x 3 = {D.loop_score(124)} points (rule 5.g).", f"Total of the two parts = 100 + {D.loop_score(124)} = {100 + D.loop_score(124)} points."],
             kind="A.elev_loop_total", inputs={"elevators": [_elev(1), _elev(2)], "loop_t": 124}, answer=100 + D.loop_score(124), rules=["5.f", "5.g"])

    def loop_cp(cid, h_t, level, heading):
        key = D.loop_score(h_t)
        whole = h_t // 10
        wrong = [(round(0.3 * h_t, 1) if h_t % 10 else 3 * whole + 5, "Counts 3 points for every centimeter including the part of a centimeter; rule 5.g counts whole centimeters only."),
                 (3 * (whole + 1), "Rounds the height up to the next whole centimeter instead of down."),
                 (whole, "Counts 1 point per centimeter instead of 3.")]
        wrong = H.pick_wrong(key, wrong + [(key + 50, "Adds an Elevator bonus that was not asked about.")])
        b.check(C.numeric_checkpoint(cid, heading, f"A completed Loop meets every requirement of rule 3.k and measures {D.fmt_tenths(h_t)} cm from the POI to the highest inner point. Rule 5.g gives 3 points for each whole centimeter of that height, so a part of a centimeter earns nothing. What is the Loop Score in points?", key, wrong,
                                     lambda v: f"{v:g} points", f"{whole} whole centimeters x 3 = {key} points.", level, rng, kind="A.loop_score", inputs={"loop_t": h_t}, rules=["5.g"]))

    loop_cp(f"{SLUG}-c1", 237, "recall", "Score a Loop")
    loop_cp(f"{SLUG}-c2", 99, "application", "A Loop just under a whole number")

    def elev_total_cp(cid, elevs, heading, level, why):
        key = L_total(elevs)
        wrong = H.pick_wrong(key, [(100, "Counts both types even though one did not meet the conditions."), (50, "Counts only one type."), (150, "Counts a type twice."), (0, "Gives nothing, but a successful type still scores."), (200, "Counts every Elevator at 100 points.")])
        b.check(C.numeric_checkpoint(cid, heading, why, key, wrong, lambda v: f"{v} points", "Only a labeled Elevator that lifts at least 10 cm and lets the ball continue earns its 50 points, once per type.", level, rng,
                                     kind="A.elevator_total", inputs={"elevators": elevs}, rules=["5.f", "3.j.v"]))

    def L_total(elevs):
        types = {e["type"] for e in elevs if L.elevator_counts(e)[0]}
        return D.elevator_score(types)

    e1 = [_elev(1), _elev(2, ball_continues=False)]
    elev_total_cp(f"{SLUG}-c3", e1, "One type fails", "application",
                  "A team has a Type 1 and a Type 2 Elevator. Both are labeled and lift the ball 12 cm. The ball rides Type 1 and continues, but after Type 2 the ball falls off and does not continue on the track. What is the Elevator Score?")
    e2 = [_elev(1), _elev(1, lift_cm=14.0)]
    elev_total_cp(f"{SLUG}-c4", e2, "The same type twice", "application",
                  "A team builds two Elevators, both of Type 1. Both are labeled, lift the ball 12 cm and 14 cm, and the ball continues on the track after each. Rule 3.j.v says each type of Elevator may earn points only once, and rule 5.f gives 50 points per type. What is the Elevator Score?")

    def counts_cp(cid, what, item, heading):
        ok, why = (L.loop_counts(item) if what == "loop" else L.elevator_counts(item))
        if ok or len(why) != 1:
            raise D.Refuse("needs exactly one failing reason")
        key = REASON_TEXT[why[0]]
        pool = [r for r in (["3.k.ii", "3.k.iv", "3.k.v", "3.k.vi"] if what == "loop" else ["3.j", "3.j.i", "5.f"]) if r != why[0]]
        wrong = [(REASON_TEXT[r], "This condition is met in the description, so it is not why the points are lost.") for r in pool[:3]]
        if len(wrong) < 3:
            wrong.append(("The ball is heavier than allowed", "The rules state no maximum ball mass."))
        desc = {"loop": "A team's Loop", "elevator": "A team's Elevator"}[what]
        b.check(C.checkpoint(cid, heading, f"{desc} earns no points although the ball rolls through it. The description: {item['text']} Which rule condition is not met?", key, wrong,
                            f"Rule {why[0]} is the failed condition, so the points are lost.", "transfer", rng, kind="A.counts", inputs={"what": what, "item": {k: v for k, v in item.items() if k != 'text'}},
                            answer=why[0], rules=["3.j.i.1", "3.j.i.2"] if why[0] == "3.j.i" else [why[0]]))

    counts_cp(f"{SLUG}-c5", "loop", {"enclosed": True, "text": "the loop is a closed tube; the ball runs inside it and can only be seen through the walls; its height is labeled and the POI is marked."}, "Why no Loop points?")
    counts_cp(f"{SLUG}-c6", "elevator", {"lift_cm": 8.0, "text": "it is labeled Type 2, the ball continues afterward, and it raises the ball 8 cm vertically."}, "Why no Elevator points?")
    stop = 40.0
    key = 50 + D.loop_score(140)
    b.check(C.numeric_checkpoint(
        f"{SLUG}-c7", "Partial credit",
        "Timing stops at 40.0 s because the ball stalls before the Finish Line. A Type 1 Elevator was successful at 22.0 s. A 14.0 cm Loop was completed at 31.0 s. A Type 2 Elevator would have been successful at 47.0 s, after timing stopped. How many points do the Elevators and the Loop earn together?",
        key, [(key + 50, "Counts the Type 2 Elevator that finished after timing stopped."), (D.loop_score(140), "Leaves out the Elevator that was successful before timing stopped."), (50, "Leaves out the completed Loop.")],
        lambda v: f"{v} points", "Rule 4.k: only events successful before timing stops count. Type 1: 50. Loop: 14 x 3 = 42. Type 2 came too late. Total 92.", "transfer", rng, kind="A.partial",
        inputs={"stop_s": stop, "elevators_done": [[1, 22.0], [2, 47.0]], "loop_t": 140, "loop_done_s": 31.0}, rules=["4.k.partial", "5.f", "5.g"]))
    b.summary(["Elevator Score: 50 points for each type that succeeds, at most 100; the ball must reach the top track and keep traveling (rule 5.f).",
               "Loop Score: 3 points for each whole centimeter from the POI to the highest inner point, only for a completed Loop that meets rule 3.k (rule 5.g).",
               "A missing label, an enclosed Loop or a lift under 10 cm turns the points into zero.",
               "After a missed finish, only Elevators and Loops that were successful before timing stopped count (rule 4.k)."], "Next: trading these points against each other.")
    return b.done()
