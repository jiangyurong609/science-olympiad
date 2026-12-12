"""Unit 0, lesson 1: what Roller Coaster B is and how a run is scored, at a glance."""
from __future__ import annotations

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course import rulefacts as RF
from app.services.rc_course.lessons import _h_a as H

SLUG = "rc-event-overview"
SEQ = 1
TITLE = "Roller Coaster B: The Event at a Glance"
SUMMARY = ("What the 2027 rules ask a team to build, what to bring, how event day runs and the four parts of the Run Score.")
RULES = ["1", "2.a", "2.b", "2.c", "2.d", "2.f", "4.a", "4.c", "4.d", "5.a", "5.b", "5.c", "6.b", "6.c", "6.e", "6.f"]
CONTESTED: list = []

EXAMPLE = D.Run(400, 200, 500, 4430, 45, True, (1,), 124)


def _fig_parts(figs: C.Figures):
    c = H.comps(EXAMPLE)
    names = ["Size", "Time", "Elevator", "Loop"]
    vals = [c["size"] / 10, c["time"] / 10, c["elevator"] / 10, c["loop"] / 10]
    fig, ax = figs.new(8.0, 5.0)
    bars = ax.bar(names, vals, color=[C.C_BLUE, C.C_ORANGE, C.C_GREEN, C.C_PURPLE])
    for bar, v in zip(bars, vals):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 4, f"{v:g}", ha="center")
    ax.set_ylabel("Points in one run")
    ax.set_xlabel("Part of the Run Score (rule 5.c)")
    ax.set_title(f"Example run: {EXAMPLE.score_t() / 10:g} points in all")
    ax.set_ylim(0, max(vals) * 1.2)
    return figs.save(fig, "parts", alt=("Bar chart of an example run's four Run Score parts: Size 60 points, Time 220 points, Elevator 50 points "
                                         "and Loop 36 points, adding to 366 points."),
                     label="The four parts of an example Run Score",
                     note="Example device 40.0 cm high, 20.0 cm wide, 50.0 cm long; Target Time 45 s, Run Time 44.3 s, one Elevator type, a 12.4 cm Loop.",
                     generator="derive.Run components for the example scoresheet")


def build(figs: C.Figures) -> C.Lesson:
    b = C.LessonBuilder(SLUG, TITLE, 0, SEQ, SUMMARY, RULES, figs, minutes=18)
    rng = b.rng_for("x")
    b.opening("Start here", "A ball, a track and a clock",
              "Roller Coaster B is a build event. Under rule 1, teams design, build and test a track that guides a ball using only its own "
              "gravitational potential energy, and the aim is to travel as close as possible to a Target Time. The 2027 rules describe a build and "
              "a run and no written test. What they do require is that you can answer questions about your own device (rule 2.f). "
              "By the end you can say what you bring, how event day runs and what the four parts of the Run Score are.", ["1", "2.f"])
    b.cards("What the rules ask you to bring and wear",
            "Read these as a packing list and a safety list. Each item comes straight from rule 2.", [
                ("One track (rule 2.a)", "What goes in the impound?", "One Roller Coaster, which is a track that guides a ball, at least one ball, non-electronic tools and spare parts, all impounded before the start."),
                ("Extra balls (rule 2.b)", "Can I bring more than one ball?", "Yes, extra balls may be impounded, but only one is used in a given run."),
                ("Eye protection (rule 2.c)", "When do I wear it?", "Properly worn at all times."),
                ("What the Event Supervisor provides (rule 2.d)", "What do I not bring?", "An unsharpened #2 pencil with an unused eraser, all measurement tools for scoring and the timers."),
                ("Your own device (rule 2.f)", "What if the judge asks?", "Participants must be able to answer questions about the design, construction and operation of the device."),
            ], ["2.a", "2.b", "2.c", "2.d", "2.f"])
    b.cards("Words the rules define",
            "Four short definitions in rule 6 are worth knowing by heart.", [
                ("Roller Coaster (rule 6.c)", "What is it?", "A track to guide a ball or sphere."),
                ("Gravitational potential energy (rule 6.b)", "What powers the ball?", "Stored energy an object has because of its position."),
                ("Elevator (rule 6.e)", "What does it do?", "A device that lifts the ball from a lower level in the Roller Coaster to a higher level."),
                ("Loop (rule 6.f)", "What is a Loop?", "A continuously concave section of track that appears to cross itself at a Point of Intersection (POI). The track for the loop may not be enclosed."),
            ], ["6.b", "6.c", "6.e", "6.f"])
    b.cards("A run that does not finish",
            "Rule 4.k decides what a missed finish costs.", [
                ("No Time Score (rule 4.k)", "Ball never crosses the Finish Line", "If the ball fails to cross the Finish Line on a scorable run, the run has a Time Score of zero."),
                ("The rest still counts (rule 4.k)", "Size, Elevator, Loop", "The run still receives its other scores. Only an Elevator and a Loop that were successful before timing stopped earn their points."),
            ], ["4.k"])
    b.cards("The Target Time (rule 4.c)",
            "The Target Time is the number every run is scored against.", [
                ("Range", "How long can it be?", "Between 30 s and 60 s, chosen by the Event Supervisor and the same for every team at the tournament."),
                ("Steps", "How finely is it chosen?", "In 5 s steps at Regional tournaments, 2 s steps at State and 1 s steps at National."),
                ("When you learn it", "Can I plan for one value?", "It is revealed just before the team sets up the device.")], ["4.c", "4.c.reveal"])
    b.steps("A map of event day",
            [("1. Impound (rule 4.a)", "Everything, including your data and notes, is impounded before the competition starts."),
             ("2. The Target Time is revealed (rule 4.c)", "It is between 30 s and 60 s and is revealed just before you set up."),
             ("3. Eight minutes (rule 4.d)", "Set up, make as many practice runs as you want, and complete up to two scorable runs."),
             ("4. Score (rule 5.b)", "Your Final Score is the higher of your two Run Scores. High score wins (rule 5.a).")],
            rules=["4.a", "4.c", "4.d", "5.a", "5.b"])
    f = _fig_parts(figs)
    b.gallery("The four parts of a Run Score",
              "Rule 5.c says Run Score = Size Score + Time Score + Elevator Score + Loop Score. Look at how large each part can be in one example run.", [f], ["5.c"])
    ex = EXAMPLE
    c = H.comps(ex)
    b.worked("Worked example: add the four parts",
             "An example device is 40.0 cm high, 20.0 cm wide and 50.0 cm long. The Target Time is 45 s and the Run Time is 44.3 s. One Elevator type worked, and the Loop is 12.4 cm high. What is the Run Score?",
             [f"Size Score (rule 5.d): (60 - 40.0) + (30 - 20.0) + (80 - 50.0) = 20 + 10 + 30 = {c['size'] / 10:g} points.",
              f"Time Score (rule 5.e): 44 full seconds, all before the target, so 5 x 44 = {c['time'] / 10:g} points.",
              f"Elevator Score (rule 5.f): one type succeeded, so {c['elevator'] / 10:g} points.",
              f"Loop Score (rule 5.g): 12 whole centimeters x 3 = {c['loop'] / 10:g} points.",
              f"Run Score (rule 5.c) = {c['size'] / 10:g} + {c['time'] / 10:g} + {c['elevator'] / 10:g} + {c['loop'] / 10:g} = {ex.score_t() / 10:g} points."],
             kind="A.run_score", inputs=H.run_dict(ex), answer=ex.score_t(), rules=["5.c", "5.d", "5.e", "5.f", "5.g"])

    for i, (fid, lvl) in enumerate([("best_run", "recall"), ("eye", "recall"), ("building_policy", "recall"), ("setup_minutes", "application")], 1):
        cp = RF.fact_checkpoint(f"{SLUG}-c{i}", fid, rng, level=lvl)
        if fid == "building_policy":
            cp["explanation"] = "Rule 2.f: participants must be able to answer questions regarding the design, construction, and operation of the device."
        b.check(cp)
    reg = list(range(30, 61, 5))
    n = len(reg)
    b.check(C.numeric_checkpoint(
        f"{SLUG}-c5", "Possible Target Times",
        "At a Regional tournament the Target Time is between 30 s and 60 s and is chosen in 5 s steps. Counting both 30 s and 60 s, how many different Target Times are possible?",
        n, [(n - 1, "Leaves out one end of the range; both 30 s and 60 s can be chosen."), (n + 1, "Counts one value too many."), (5, "Divides 30 by 5 and forgets the range runs from 30 to 60.")],
        lambda v: f"{v} Target Times", f"The values are {', '.join(str(x) for x in reg)}: {n} in all.", "application", rng,
        kind="A.regional_targets", inputs={"lo": 30, "hi": 60, "step": 5}, rules=["4.c"]))
    opts = ["Elevator Score", "Ball Mass Score", "Safety Score", "Speed Score"]
    b.check(C.checkpoint(
        f"{SLUG}-c6", "Parts of the Run Score", "Which of these is one of the four parts that rule 5.c adds to make a Run Score?",
        "Elevator Score", [("Ball Mass Score", "No such part exists in rule 5.c."), ("Safety Score", "Safety is checked (rules 2.e, 5.h) but it is not a scored part."), ("Speed Score", "Speed alone is not scored; the Time Score rewards closeness to the Target Time.")],
        "The four parts are Size Score, Time Score, Elevator Score and Loop Score.", "recall", rng, kind="A.component", inputs={"options": opts}, answer="Elevator Score", rules=["5.c"]))
    unf = D.Run(350, 200, 600, 5200, 50, False, (2,), 150)
    b.check(C.checkpoint(
        f"{SLUG}-c7", "A ball that never finishes",
        "The ball stalls and timing stops before it crosses the Finish Line. The team's Elevator and Loop were completed earlier in the run. Which part of that Run Score is zero?",
        "Time Score", [("Size Score", "The device is still measured, so it keeps a Size Score."), ("Elevator Score", "Elevators completed before timing stops still count (rule 4.k)."), ("Loop Score", "A Loop completed before timing stops still counts (rule 4.k).")],
        "Rule 4.k: with no finish, the Time Score is zero. The Size, Elevator and Loop parts are unaffected.", "application", rng,
        kind="A.zero_unfinished", inputs=H.run_dict(unf), answer="Time Score", rules=["4.k", "5.c"]))
    b.summary(["Roller Coaster B is a build event: a gravity-driven ball track scored against a Target Time (rule 1).",
               "The rules describe no written test, but both builders must be able to explain the device (rule 2.f).",
               "Bring one impounded track, at least one ball, non-electronic tools and spare parts; wear eye protection (rules 2.a, 2.c).",
               "You get 8 minutes and up to two scorable runs; the higher Run Score is your Final Score (rules 4.d, 5.b).",
               "Run Score = Size + Time + Elevator + Loop (rule 5.c)."],
              "Next: adding up a full scoresheet.")
    return b.done()
