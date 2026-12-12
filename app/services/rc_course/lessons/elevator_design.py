"""Unit 2, lesson 18: designing, scoring and timing an Elevator (rules 3.j, 5.f)."""
from __future__ import annotations

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course import legality
from app.services.rc_course.lessons._h_d import numcp

SLUG = "rc-elevator-design"
SEQ = 18
TITLE = "Designing an Elevator: Requirements, Points and Cost"
SUMMARY = ("What an Elevator must do to score 50 points (rules 3.j and 5.f), the minimum work of a lift, how an Elevator adds to the run's time, "
           "and when its points are worth the size it costs.")
RULES = ["3.j", "3.j.i.1", "3.j.i.2", "3.j.ii", "3.j.iii", "3.j.iv", "3.j.v", "5.f", "5.f.cond", "4.k.partial", "4.l", "3.b", "5.d", "6.e", "4.h", "3.e"]
CONTESTED = [
    {"id": "C3", "statement": "Rule 3.j.i 'with an IMA of less than 1' could apply to the whole combination or only to the wheel and axle or pulley.",
     "why": "The manual does not say which IMA is meant.", "reading_used": "None; no key depends on it."},
    {"id": "C7", "statement": "The manual does not say what supplies the energy that drives an Elevator, or how a counterweight is set before the run.",
     "why": "Rule 3.e allows 'the simple machines required for the Elevators' and rule 3.j.ii allows counterweights, while rule 4.h forbids touching the device during a scorable run.",
     "reading_used": "None; the lesson only does the energy arithmetic and tells students to ask."},
    {"id": "C10", "statement": "Whether the final position of an Elevator counts toward the height measured after the run (rule 4.l with 3.b).",
     "why": "Our inference from 4.l and 3.b; the manual does not discuss Elevators and height together.",
     "reading_used": "The net-points examples assume the Elevator adds the stated centimeters; they are labeled as assumptions."},
    {"id": "C11", "statement": "How an Event Supervisor verifies an IMA is not stated.", "why": "No procedure is given.", "reading_used": "None."},
]
SEGMENTS_CS = [("Ramp to the Elevator", 1240), ("Ball enters the carrier", 210), ("Lift", 860), ("Track after the lift", 1590), ("Last run to the finish", 520)]
REASON_TEXT = {
    "3.j": "No: the Elevator is not clearly labeled (rule 3.j)",
    "3.j.i": "No: it raises the ball less than the 10 cm of rule 3.j.i",
    "5.f": "No: the ball does not continue traveling on the track after the lift (rule 5.f)",
}


def _fig_timeline(figs: C.Figures):
    fig, ax = figs.new(9.0, 3.8)
    left = 0.0
    cols = [C.C_BLUE, C.C_GOLD, C.C_ORANGE, C.C_GREEN, C.C_PURPLE]
    short = ["Ramp", "Enter carrier", "Lift", "Track after lift", "To finish"]
    for n_i, ((name, cs), col) in enumerate(zip(SEGMENTS_CS, cols)):
        w = cs / 100
        ax.barh(0, w, left=left, color=col, edgecolor="white", height=0.55)
        if w > 3:
            ax.text(left + w / 2, 0, f"{w:.1f} s", ha="center", va="center", color="white", fontsize=9, fontweight="bold")
        else:
            ax.text(left + w / 2, -0.38, f"{w:.1f} s", ha="center", va="top", color=col, fontsize=9, fontweight="bold")
        ax.text(left + w / 2, 0.36 + 0.22 * (n_i % 2), short[n_i], ha="center", va="bottom", fontsize=8.5)
        left += w
    ax.axvline(45, color=C.C_RED, ls="--", lw=1.5)
    ax.text(45.2, 0.9, "Target Time 45 s", color=C.C_RED, fontsize=9)
    ax.set_xlim(0, 50)
    ax.set_ylim(-0.8, 1.2)
    ax.set_yticks([])
    ax.set_xlabel("Time since Go (s)")
    ax.set_title(f"A run with an Elevator: total {left:.1f} s")
    ax.spines["left"].set_visible(False)
    return figs.save(fig, "timeline", alt=("Horizontal stacked bar of five run segments in seconds: ramp 12.4, ball enters the carrier 2.1, lift 8.6, track after the lift 15.9, last run 5.2, "
                                            "ending at 44.2 seconds just before a dashed red line marking a 45 second Target Time."),
                     label="A run timeline with an Elevator", note="The lift is a long segment. Its dwell time is a design variable you can change to place the total near the Target Time.",
                     generator="segment times from SEGMENTS_CS")


def _fig_net(figs: C.Figures):
    fig, ax = figs.new(8.4, 5.0)
    opts = [("Type 1 works\n(+6.5 cm high,\n+4.0 cm long)", 65, 40, True), ("Type 1 fails\n(same cost)", 65, 40, False),
            ("Type 2 works\n(+9.0 cm high,\n+3.0 cm long)", 90, 30, True)]
    vals = []
    for name, dh, dl, ok in opts:
        gross = D.elevator_score([1]) if ok else 0
        vals.append(gross - (dh + dl) / 10)
    cols = [C.C_GREEN if v > 0 else C.C_RED for v in vals]
    ax.bar(range(3), vals, color=cols)
    for i, v in enumerate(vals):
        ax.text(i, v + (1.5 if v > 0 else -4), f"{v:+.1f}", ha="center", fontsize=10)
    ax.axhline(0, color=C.C_INK, lw=1)
    ax.set_xticks(range(3))
    ax.set_xticklabels([o[0] for o in opts], fontsize=8.5)
    ax.set_ylabel("Net change in Run Score (points)")
    ax.set_title("Net points of adding an Elevator (assumed extra size, 1 point per cm)")
    ax.set_ylim(-20, 55)
    return figs.save(fig, "net", alt=("Bar chart of net Run Score change: Type 1 working gains 39.5 points, Type 1 failing loses 10.5 points, and Type 2 working gains 38.0 points, "
                                       "after charging one point per added centimeter of height and length."),
                     label="Net points of adding an Elevator", note="Assumes the Elevator adds the stated centimeters to the device's height and length (an assumption, see rule 4.l); a failed Elevator still costs its size.",
                     generator="50 points per Elevator type minus 1 point per added cm (rule 5.d)")


def counts_checkpoint(cid, heading, e, level, rng):
    ok, reasons = legality.elevator_counts(e)
    answer = "yes" if ok else "no:" + ",".join(sorted(reasons))
    if len(reasons) > 1:
        raise D.Refuse("two failing reasons: ambiguous key")
    yes = "Yes: it earns 50 points"
    if ok:
        key = yes
        wrong = [(REASON_TEXT[r], "That condition is met in this design.") for r in ["3.j", "3.j.i", "5.f"]]
    else:
        key = REASON_TEXT[reasons[0]]
        wrong = [(yes, "Lifting the ball is not enough: every condition for the points must hold.")]
        wrong += [(REASON_TEXT[r], "That condition is met in this design.") for r in ["3.j", "3.j.i", "5.f"] if r != reasons[0]]
    stem = (f"A Type {e['type']} Elevator is {'clearly labeled' if e['labeled'] else 'not labeled'}, raises the ball {e['lift_cm']} cm vertically, "
            f"and at the top the ball {'continues traveling on the track' if e['ball_continues'] else 'stops on the top track and does not continue'}. Does it earn Elevator points?")
    return C.checkpoint(cid, heading, stem, key, wrong[:3], "Rules 3.j, 3.j.i and 5.f: " + ("all conditions hold." if ok else REASON_TEXT[reasons[0]] + "."),
                        level, rng, kind="D.counts", inputs={"elevator": e}, answer=answer, rules=["3.j", "5.f"])


def build(figs: C.Figures) -> C.Lesson:
    b = C.LessonBuilder(SLUG, TITLE, 2, SEQ, SUMMARY, RULES, figs, minutes=24)
    rng = b.rng_for("x")
    b.opening("Physics of the track", "Fifty points for lifting a ball",
              "An Elevator (rule 6.e) lifts the ball from a lower level of the track to a higher level, and each of the two types is worth 50 points once (rules 5.f and 3.j.v). "
              "That is the price of 50 centimeters of size, so an Elevator is worth building if it works and costs less than that. "
              "By the end you can check an Elevator against the rules, compute the least work of its lift, add its time to a run timeline, and decide whether its points pay for its size.",
              ["5.f", "6.e", "3.j.v"])
    b.cards("What each Elevator must be",
            "The rules name exactly two types. Both must be clearly labeled and lift the ball vertically at least 10 cm.", [
                ("Up to two types (rule 3.j)", "How many?", "Up to 2 distinct types of clearly labeled Elevators may be included to earn points. Each type may earn points only once (rule 3.j.v)."),
                ("Type 1 (rule 3.j.i.1)", "Lever plus wheel and axle", "A first-class lever combined with a wheel and axle with an IMA of less than 1 must raise the ball vertically at least 10 cm."),
                ("Type 2 (rule 3.j.i.2)", "Lever plus pulley", "A second-class lever combined with a pulley with an IMA of less than 1 must raise the ball vertically at least 10 cm."),
                ("Which IMA?", "Read with care", "The manual does not say if 'an IMA of less than 1' is for the whole combination or only the wheel and axle or pulley, and does not say how it is checked. Ask the Event Supervisor."),
            ], ["3.j", "3.j.i.1", "3.j.i.2"])
    b.cards("What the rules let an Elevator use",
            "Four short permissions shape the design. No permission says how the lift is powered.", [
                ("Counterweights (rule 3.j.ii)", "Allowed", "Counterweights are allowed in the operation of the Elevator."),
                ("Reused track (rule 3.j.iii)", "Allowed", "Parts of the track can be reused by the ball after it has been lifted vertically."),
                ("Gates and barriers (rule 3.j.iv)", "Allowed", "Gates or barriers may be activated or put in place as part of Elevator actions."),
                ("Open questions (rules 3.e and 4.h)", "What drives it?", "Rule 3.e allows 'the simple machines required for the Elevators' as the one exception to gravity-only travel, and rule 4.h bars touching the device during a scorable run. The manual does not say what supplies the lifting energy or how a counterweight is set before the run. Ask before you design around it."),
            ], ["3.j.ii", "3.j.iii", "3.j.iv", "3.e", "4.h"])
    b.cards("When the 50 points are awarded",
            "A lift that happens but does not meet the conditions earns nothing.", [
                ("All conditions (rule 5.f)", "50 points per type", "50 points for the first successful use of each type of Elevator."),
                ("The ball must continue (rule 5.f)", "Reach the top and travel on", "Points are only awarded if the ball successfully reaches the track at the top of the Elevator, fulfills all requirements in rule 3.j, and continues traveling on the track."),
                ("A run that does not finish (rule 4.k)", "Still counts", "Only Elevators and Loops that are successful before timing stops receive points, so an Elevator that worked before a stall still scores."),
                ("Only once (rule 3.j.v)", "Not per use", "A second use of the same type adds nothing."),
            ], ["5.f", "3.j.v", "4.k.partial"])
    f1 = _fig_timeline(figs)
    f2 = _fig_net(figs)
    b.gallery("An Elevator's cost in time and in points", "Read the timeline for how long the lift takes, then the chart for what the Elevator is worth after its size is charged.", [f1, f2], ["5.f"])
    b.steps("Design checks before you add an Elevator",
            body="Each step is a question to answer by testing, framed from the scoring conditions of rule 5.f.",
            steps=[
                ("1. Does the ball reach the carrier every time?", "Release the ball from the Start Line 20 times and count how often it enters the carrier. Rule 5.f gives no points unless the ball reaches the top track."),
                ("2. Does the lift reach 10 cm?", "Measure the vertical rise of the ball, not the length of the arm (rules 3.j.i.1 and 3.j.i.2)."),
                ("3. Does the ball continue?", "The ball must leave the top and keep traveling on the track (rule 5.f). Check the hand-off from the carrier to the track."),
                ("4. Does it jam or stall?", "A stalled ball stops the clock after 3 seconds (rule 4.j.iv). Test the carrier with a dirty or slightly bent track."),
                ("5. What does it cost?", "Measure the height and length it adds. Each added centimeter costs 1 Size Score point (rule 5.d); the height is measured after each run (rule 4.l, and rule 3.b limits it to 60.0 cm)."),
            ], rules=["5.f", "3.j.i.1", "3.j.i.2", "5.d", "4.l"])
    total = sum(cs for _, cs in SEGMENTS_CS)
    secs = total // 100
    ts = D.time_score(total, 45)
    b.worked("Worked example: the timeline of a run with an Elevator",
             "Run segments are measured in practice runs: ramp 12.4 s, ball enters the carrier 2.1 s, lift 8.6 s, track after the lift 15.9 s, last run 5.2 s. The Target Time is 45 s. What is the Run Time and the Time Score?",
             [f"Add the segments: 12.4 + 2.1 + 8.6 + 15.9 + 5.2 = {total / 100:.1f} s.",
              f"That is {secs} full seconds. Time Bonus = 5 x {secs} = {5 * secs} points; no full second is past the target, so no penalty (rule 5.e).",
              f"Time Score = {ts} points. The maximum for a 45 s target is 225, reached by a Run Time from 45.00 s to 45.99 s (plain reading of 'full second').",
              "The lift's dwell (8.6 s) is the easiest segment to lengthen, so a slightly slower carrier moves the total onto the top step."],
             kind="D.timeline_total", inputs={"segments_cs": [[n, c] for n, c in SEGMENTS_CS], "d": None}, answer=total / 100, rules=["5.e", "5.f"])
    b.worked("Worked example: when an Elevator pays for itself",
             "An Elevator would add 6.5 cm to the device's height and 4.0 cm to its length. If it works it earns 50 points. How often must it work for the added size to be worth it?",
             ["Size cost: 6.5 + 4.0 = 10.5 cm, and each centimeter costs 1 Size Score point (rule 5.d): 10.5 points.",
              "If it works: net = 50 - 10.5 = +39.5 points. If it fails the size is still paid: net = -10.5 points.",
              "Break-even chance of success p: 50 p = 10.5, so p = 0.21.",
              "A reliable Elevator (it works on most runs in testing) clears that easily; one that works on 1 run in 10 does not. This assumes the Elevator adds those centimeters to the measured height and length (rules 4.l and 3.b)."],
             kind="D.breakeven_p", inputs={"dh_t": 65, "dl_t": 40}, answer=0.21, rules=["5.d", "5.f"])

    kmin = 8.0
    wmin = D.lift_work_mj(kmin, 10)
    b.check(numcp(f"{SLUG}-c1", "Least work of the lift",
                  f"Use g = 9.8 m/s^2. A ball of {kmin:.0f} g must be raised vertically at least 10 cm (rule 3.j.i). What is the least work the lift must do on the ball?",
                  wmin, [(0.008 * D.G * 10, "Used 10 cm as 10 meters in m g h."),
                         (wmin / 2, "Halved it, as in the kinetic-energy formula (1/2) m v^2; the work against gravity is m g h."),
                         (wmin * 1000, "Used grams instead of kilograms for the mass.")],
                  1, "mJ", f"W = m g h = 0.008 x 9.8 x 0.10 = {wmin / 1000:.5f} J = {wmin:.2f} mJ, about {wmin:.1f} mJ.", "application", rng,
                  kind="D.min_lift_work", inputs={"m_g": kmin, "lift_cm": 10}, rules=["3.j.i.1"]))
    b.check(numcp(f"{SLUG}-c2", "Effort travel",
                  "An Elevator's mechanism has an IMA of 0.25, where IMA = effort distance / load distance, and it raises the ball (the load) 12 cm. Ignoring friction, how far does the effort move?",
                  3.0, [(12 / 0.25, "Divided by the IMA; the effort moves IMA times the load distance."),
                        (12 - 0.25, "Subtracted the IMA from the lift."),
                        (12 * (1 - 0.25), "Took 75 percent of the lift instead of 25 percent.")],
                  1, "cm", "Effort distance = IMA x load distance = 0.25 x 12 = 3.0 cm.", "application", rng,
                  kind="D.effort_travel", inputs={"ima": 0.25, "lift_cm": 12}, rules=["3.j.i.1"]))
    b.check(counts_checkpoint(f"{SLUG}-c3", "Does it score? (short lift)",
                              {"type": 1, "labeled": True, "lift_cm": 8.5, "ball_continues": True}, "application", rng))
    b.check(counts_checkpoint(f"{SLUG}-c4", "Does it score? (ball stops)",
                              {"type": 2, "labeled": True, "lift_cm": 12.0, "ball_continues": False}, "transfer", rng))
    cost_t = 65 + 40
    net = (500 - cost_t) / 10
    b.check(numcp(f"{SLUG}-c5", "Net points",
                  "A Type 1 Elevator works in the run and earns its points. It makes the device 6.5 cm taller and 4.0 cm longer than it would otherwise be (assume the added centimeters are the ones measured). One Size Score point is lost per added centimeter. The Time Score, the Loop Score and everything else stay exactly the same. By how many points does the Run Score change?",
                  net, [(50 - 6.5, "Charged only the added height and forgot the added length."),
                        (50.0, "Ignored the size cost."),
                        (50 + 10.5, "Added the size cost instead of subtracting it.")],
                  1, "points", "Gain 50 (rule 5.f), lose 6.5 + 4.0 = 10.5 (rule 5.d): net +39.5.", "application", rng,
                  kind="D.elevator_net", inputs={"dh_t": 65, "dl_t": 40}, rules=["5.f", "5.d"]))
    b.check(numcp(f"{SLUG}-c6", "Total run time",
                  "A run has these measured segments: ramp 12.4 s, ball enters the carrier 2.1 s, lift 8.6 s, track after the lift 15.9 s, last run 5.2 s. What is the total Run Time?",
                  total / 100, [((total - 860) / 100, "Left out the lift: the Elevator's dwell is part of the clock."),
                                ((total + 860) / 100, "Counted the lift twice."),
                                ((total - 1240) / 100, "Left out the ramp before the Elevator.")],
                  1, "s", "Sum of the five segments: 44.2 s.", "application", rng,
                  kind="D.timeline_total", inputs={"segments_cs": [[n, c] for n, c in SEGMENTS_CS]}, rules=["5.e"]))
    uses = [[1, True], [1, True], [2, True], [2, True]]
    b.check(numcp(f"{SLUG}-c7", "Elevator Score",
                  "In one scorable run the Type 1 Elevator lifts the ball successfully twice, and the Type 2 Elevator lifts the ball successfully twice, each time with the ball continuing on the track. What is the Elevator Score?",
                  100.0, [(200.0, "Paid 50 points for every use; each type earns points only once."),
                          (150.0, "Counted three of the four uses."),
                          (50.0, "Counted only one type.")],
                  0, "points", "Two distinct types, each once: 2 x 50 = 100 points (rules 5.f and 3.j.v).", "transfer", rng,
                  kind="D.elevator_score", inputs={"uses": uses}, rules=["5.f", "3.j.v"]))
    b.summary([
        "Each of the two Elevator types is worth 50 points once (rules 5.f, 3.j.v), and only if the ball reaches the top track, the rules of 3.j hold, and the ball continues traveling.",
        "A lift needs at least m g h of work and 10 cm of vertical rise (rule 3.j.i); the effort moves IMA x the lift.",
        "The Elevator's dwell is part of the Run Time, so build it into the timeline that has to land on the Target Time.",
        "Its size costs 1 Size Score point per added centimeter; it pays when its chance of working exceeds cost / 50. The manual leaves open what powers the lift and how the IMA is read, so ask the Event Supervisor.",
    ], "Next: tuning the run to a Target Time.")
    return b.done()
