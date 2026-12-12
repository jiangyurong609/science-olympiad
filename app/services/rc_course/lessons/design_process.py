"""Unit 4, lesson 23: designing against the score (rules 5.d, 5.e, 5.f, 5.g, 4.d)."""
from __future__ import annotations

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course.lessons._h_f import distract

SLUG = "rc-design-process"
SEQ = 23
TITLE = "The Design Process: Spend Build Time Where the Points Are"
SUMMARY = ("Turn the scoring rules into exchange rates, compare features by expected net points, and plan a build "
           "that gets a working, tunable run first and adds features later.")
RULES = ["5.d", "5.e.i", "5.e.ii", "5.f", "5.g", "5.b", "4.d", "3.j.v"]
CONTESTED: list[dict] = []

FEATURES = [  # name, gain (points on success), success probability (hypothetical), size cost in cm of device growth
    ("Elevator Type 1", D.elevator_score({1}), 0.8, 12),
    ("Elevator Type 2", D.elevator_score({2}), 0.5, 5),
    ("an 18.4 cm Loop", D.loop_score(184), 0.6, 10),
    ("shortening the track by 9 cm", 9, 0.9, 0),
]


def ev(gain: float, p: float, cost: float) -> float:
    return p * gain - cost


def _fig_ev(figs: C.Figures):
    pl = C.plt()
    fig, ax = figs.new(8.4, 5.0)
    names = ["Elevator\nType 1", "Elevator\nType 2", "18.4 cm\nLoop", "Shorter\ntrack"]
    x = range(len(FEATURES))
    exp_gain = [p * g for _, g, p, _ in FEATURES]
    cost = [c for *_, c in FEATURES]
    net = [ev(g, p, c) for _, g, p, c in FEATURES]
    ax.bar([i - 0.27 for i in x], [g for _, g, _, _ in FEATURES], 0.26, color=C.C_LIGHT, label="Points if it works")
    ax.bar([i for i in x], exp_gain, 0.26, color=C.C_BLUE, label="Expected points (probability x points)")
    ax.bar([i + 0.27 for i in x], net, 0.26, color=C.C_GREEN, label="Expected net points (minus Size Score cost)")
    for i, v in zip(x, net):
        ax.text(i + 0.27, v + 1, f"{v:.1f}", ha="center", fontsize=9)
    ax.set_xticks(list(x))
    ax.set_xticklabels(names)
    ax.set_ylabel("Points")
    ax.set_title("Four possible features, compared by expected net points")
    ax.legend(frameon=False, fontsize=8.5, loc="upper right")
    ax.set_ylim(0, 66)
    return figs.save(fig, "expected-points", alt="Bar chart comparing four features. For each: the points if it works, the expected points after multiplying by a success probability, and the expected net points after subtracting the Size Score cost. Elevator Type 1 has the highest net value.",
                     label="Expected points by feature", note="Success probabilities and size costs are example numbers, not measurements.",
                     generator="expected net points = probability x gain - cost, gains from the 5.f and 5.g formulas",
                     data={"features": [f[0] for f in FEATURES], "net": net})


PHASES = [("Read the rules, list requirements", 0.5), ("Base track: a working run", 2.0), ("Add adjusting knobs, calibrate", 1.5),
          ("Elevator (best expected value)", 2.0), ("Loop, if time allows", 2.0), ("Full rehearsals of the 8 minutes", 1.0)]


def _fig_timeline(figs: C.Figures):
    fig, ax = figs.new(8.4, 4.4)
    start = 0.0
    colors = [C.C_GREY, C.C_BLUE, C.C_BLUE, C.C_ORANGE, C.C_ORANGE, C.C_GREEN]
    for i, ((name, w), col) in enumerate(zip(PHASES, colors)):
        ax.barh(i, w, left=start, color=col)
        ax.text(start + w + 0.08, i, f"{name} ({w:g} wk)", va="center", fontsize=9)
        start += w
    ax.set_yticks([])
    ax.invert_yaxis()
    ax.set_xlabel("Weeks from the start of the build")
    ax.set_xlim(0, 13.5)
    ax.set_title("Example build order: a tunable run first, features after")
    ax.spines["left"].set_visible(False)
    return figs.save(fig, "build-order", alt="Horizontal bar timeline of an example build order over nine weeks: rules, a base track, adjusting knobs and calibration, an Elevator, a Loop, and full rehearsals of the 8 minutes.",
                     label="Example build order", note="Durations are example numbers for planning, not rules.",
                     generator="cumulative sum of the phase durations", data={"phases": PHASES})


def build(figs: C.Figures) -> C.Lesson:
    b = C.LessonBuilder(SLUG, TITLE, 4, SEQ, SUMMARY, RULES, figs, minutes=22)
    rng = b.rng_for("x")
    b.opening("Design", "Where does the next hour of build time go?",
              "A build event is won by good choices before it is won by good building. The scoring rules are a price list: "
              "each centimeter of size (rule 5.d), each second of Run Time, each Elevator and each centimeter of Loop has a price in points. "
              "By the end you can compare features by expected net points, find the break-even chance of success for a feature, "
              "and lay out a build order that protects a working, tunable run.", ["5.d"])
    b.cards("The price list from the rules",
            "Read these four rules as exchange rates. Everything in a design decision turns them into points.", [
                ("Size (rule 5.d)", "What is a centimeter worth?", "Size Score = (60 - height) + (30 - width) + (80 - length). Every centimeter you remove from any one dimension is worth 1 point."),
                ("Time (rules 5.e.i, 5.e.ii)", "What is a second worth?", "5 points for every full second up to the Target Time, and 5 points lost for every full second past it."),
                ("Elevators (rules 5.f, 3.j.v)", "What is an Elevator worth?", "50 points for each type that works, and each type scores only once."),
                ("Loop (rule 5.g)", "What is a centimeter of Loop worth?", "3 points for each whole centimeter of Loop height, measured from the POI (point of intersection, where the loop track crosses itself) to the highest inner point."),
                ("Best run (rule 5.b)", "Does a bad run sink you?", "Only the higher of the two Run Scores is the Final Score."),
            ], ["5.d", "5.e.i", "5.e.ii", "5.f", "3.j.v", "5.g", "5.b"])
    b.steps("A design loop driven by the score",
            [("1. Requirements", "List what the rules require and what each feature pays (rules 5.d to 5.g). A requirement you cannot meet in the box is not a feature."),
             ("2. Concept", "Sketch two or three ways to get a run near the Target Time. A concept that cannot be adjusted is a weak concept, because the Target Time is revealed on the day (rule 4.c)."),
             ("3. Prototype", "Build the cheapest version that rolls the ball from the Start Line to the Finish Line."),
             ("4. Test", "Run it several times and write down every Run Time. One run tells you almost nothing."),
             ("5. Iterate", "Change one thing, test again, keep what moves the numbers the right way."),
             ], rules=["4.c", "5.d"])
    b.cards("Expected net points",
            "A feature can fail. If a feature earns G points when it works, works with probability p, and makes the device c cm bigger, its expected net value is p x G - c. "
            "The size cost is paid whether or not the feature works, because the parts are still on the device (rule 5.d). The probability p is a number you estimate from your own tests.", [
                ("Gain G", "Points if it works", "50 for an Elevator type, or 3 per whole cm of Loop height."),
                ("Probability p", "How often does it work?", "Count successes in your test log. Ten tries with 7 successes gives p = 0.7."),
                ("Cost c", "What does it take away?", "Each added centimeter in height, width or length costs 1 point in the Size Score."),
                ("Break-even", "How reliable must it be?", "A feature is worth adding only if p x G > c. The break-even probability is c / G."),
            ], ["5.d", "5.f", "5.g"])
    f1, f2 = _fig_ev(figs), _fig_timeline(figs)
    b.gallery("Compare features, then plan the order", "The left chart prices four example features. The right chart puts the work in an order that always leaves you with a run you can tune.", [f1, f2], ["5.d", "5.f", "5.g"])
    b.cards("Build order and risk",
            "The first thing to build is a track that finishes near the Target Time and can be adjusted. A feature added to a track that cannot finish earns nothing. "
            "In the 8 minutes you get at most two scorable runs and the better one counts (rules 4.d, 5.b), so each feature is also a chance for the run to go wrong.", [
                ("Working run first", "What is the base?", "A track that rolls the ball over the Finish Line, with a knob that changes the Run Time."),
                ("Then one feature at a time", "How do you add risk safely?", "After each feature, repeat the tests and write down whether the Run Time changed."),
                ("Reliability beats ambition", "When is a feature not worth it?", "When p is below the break-even probability, or when the same build time would buy more points elsewhere."),
                ("Two scorable runs", "How do you use them?", "Rule 5.b keeps the better one, so a risky feature belongs in the run where a failure costs the least."),
            ], ["4.d", "5.b"])

    # worked examples
    G1, p1, c1 = D.elevator_score({1}), 0.7, 8
    b.worked("Worked example: an Elevator", f"An Elevator is worth {G1} points if it works. Suppose it works 7 times in 10 tests and adds 8 cm to the device length. What is its expected net value?",
             [f"Gain G = {G1} points (rule 5.f).", f"Expected points = p x G = {p1} x {G1} = {p1 * G1:.1f} points.", f"Size cost = 8 cm x 1 point per cm = {c1} points (rule 5.d), paid even if the Elevator fails.",
              f"Expected net value = {p1 * G1:.1f} - {c1} = {ev(G1, p1, c1):.1f} points."], kind="F.ev", inputs={"gain": G1, "p": p1, "cost": c1}, answer=ev(G1, p1, c1), rules=["5.f", "5.d"])
    Gl = D.loop_score(184)
    b.worked("Worked example: a Loop", "A Loop is 18.4 cm tall from the POI to its highest inner point. Suppose it works 6 times in 10 tests, and the extra height it needs makes the device 10 cm taller. What is its expected net value?",
             [f"Whole centimeters of Loop height: 18 (rule 5.g counts whole centimeters only). Gain = 3 x 18 = {Gl} points.", f"Expected points = 0.6 x {Gl} = {0.6 * Gl:.1f} points.", "Size cost = 10 cm x 1 point = 10 points (rule 5.d).",
              f"Expected net value = {0.6 * Gl:.1f} - 10 = {ev(Gl, 0.6, 10):.1f} points."], kind="F.ev", inputs={"gain": Gl, "p": 0.6, "cost": 10}, answer=ev(Gl, 0.6, 10), rules=["5.g", "5.d"])

    w2, s2 = (4, 3, 2), (3, 4, 5)
    t2 = sum(w * s for w, s in zip(w2, s2))
    b.worked("Worked example: a weighted decision matrix",
             "A team scores a track concept from 1 to 5 on three criteria: expected points (weight 4) scores 3, reliability (weight 3) scores 4, and build time (weight 2) scores 5. What is its weighted total?",
             ["A weighted total = the sum of (weight x criterion score), so important criteria count more.", f"Expected points: 4 x 3 = {4 * 3}. Reliability: 3 x 4 = {3 * 4}. Build time: 2 x 5 = {2 * 5}.",
              f"Weighted total = {4 * 3} + {3 * 4} + {2 * 5} = {t2}. Compare options by their totals, then check the winner against the expected net points above."],
             kind="F.matrix", inputs={"weights": list(w2), "scores": list(s2)}, answer=t2, rules=[])
    # checkpoints
    fmt_pt = lambda v: f"{v:.1f} points"
    key = ev(G1, p1, c1)
    b.check(C.checkpoint(f"{SLUG}-c1", "Expected net value",
        f"An Elevator is worth 50 points if it works. It works in 70% of tests, and the parts add 8 cm to the device length whether or not it works. What is the Elevator's expected net value?",
        fmt_pt(key), distract(fmt_pt(key), [(p1 * G1, "That is the expected points before subtracting the Size Score cost."), (G1 - c1, "That treats the Elevator as certain to work."), (p1 * (G1 - c1), "The size cost is paid even when the Elevator fails, so it is not multiplied by the probability.")], fmt_pt),
        "Expected points 0.7 x 50 = 35.0. The 8 cm of added length costs 8 points. Net = 35.0 - 8 = 27.0 points.", "application", rng, kind="F.ev", inputs={"gain": 50, "p": 0.7, "cost": 8}, answer=key, rules=["5.f", "5.d"]))

    evs = [ev(g, p, c) for _, g, p, c in FEATURES]
    order = sorted(range(4), key=lambda i: -evs[i])
    if evs[order[0]] - evs[order[1]] < 0.5:
        raise D.Refuse("top two features tie")
    best = FEATURES[order[0]][0]
    raw_best = max(range(4), key=lambda i: FEATURES[i][1])
    wrong = []
    for i in range(4):
        if i == order[0]:
            continue
        m = ("That has the most points on offer, but the chance of success and the size cost are left out." if i == raw_best else
             "Its expected net value is lower once probability and Size Score cost are counted.")
        wrong.append((FEATURES[i][0], m))
    stem = "Which feature should be added first if the team has time for only one? Each is judged by expected net points. " + "; ".join(
        f"{n}: {g} points if it works, works {int(p * 100)}% of the time, costs {c} cm of size" for n, g, p, c in FEATURES) + "."
    b.check(C.checkpoint(f"{SLUG}-c2", "Which feature first", stem, best, wrong,
        "Expected net values: " + "; ".join(f"{FEATURES[i][0]} {evs[i]:.1f}" for i in range(4)) + ".", "application", rng, kind="F.best_feature",
        inputs={"features": [[n, g, p, c] for n, g, p, c in FEATURES]}, answer=best, rules=["5.f", "5.g", "5.d"]))

    weights, scores = (4, 3, 2), (5, 3, 2)
    tot = sum(w * s for w, s in zip(weights, scores))
    unw = sum(scores)
    b.check(C.numeric_checkpoint(f"{SLUG}-c3", "Decision matrix",
        "A team scores one design option from 1 to 5 on three criteria. Expected points has weight 4 and the option scores 5. Reliability has weight 3 and it scores 3. Build time has weight 2 and it scores 2. What is the weighted total?",
        tot, [(unw, "That adds the scores and ignores the weights."), (5 * sum(weights), "That multiplies the best score by the sum of the weights."),
              (sum(w * s for w, s in zip(weights, reversed(scores))), "The weights were matched to the wrong criteria.")], lambda v: f"{int(v)} points",
        "Weighted total = 4 x 5 + 3 x 3 + 2 x 2 = 20 + 9 + 4 = 33.", "application", rng, kind="F.matrix", inputs={"weights": list(weights), "scores": list(scores)}))

    gain, cost = 45, 9
    pstar = 100 * cost / gain
    b.check(C.numeric_checkpoint(f"{SLUG}-c4", "Break-even chance",
        f"A feature is worth {gain} points if it works and adds {cost} cm to the device, which costs {cost} points of Size Score. How often must it work for it to break even on expected net points?",
        pstar, [(100 * (gain - cost) / gain, "That is the chance it can fail, not the break-even chance of working."), (100 * cost / (gain - cost), "The cost is compared with the gain after the cost is subtracted, which counts it twice."),
                (100 * (gain - cost) / cost, "That inverts the ratio.")], lambda v: f"{v:.0f}%",
        "Break even when p x 45 = 9, so p = 9 / 45 = 0.20, or 20%.", "application", rng, kind="F.breakeven", inputs={"gain": gain, "cost": cost}, rules=["5.d"]))

    base = (50, 0.6, 8)
    opts = [("Extra test runs raise the Elevator's success rate from 60% to 75%, with no change in size", 0.15, 0),
            ("Lengthen the Elevator arm, which adds 10 cm to the device length and does not change how often it works", 0.0, 10),
            ("Add track that adds 12 cm to the device length and raises the success rate from 60% to 70%", 0.10, 12),
            ("Shrink the Elevator frame, which removes 4 cm from the device length and does not change how often it works", 0.0, -4)]
    short = ["Extra test runs", "Longer arm", "Added track", "Smaller frame"]
    deltas = [base[0] * dp - dc for _, dp, dc in opts]
    top = max(range(4), key=lambda i: deltas[i])
    if sorted(deltas)[-1] - sorted(deltas)[-2] < 0.5:
        raise D.Refuse("tie")
    wrong = [(opts[i][0], "Its change in expected net points is smaller: " + f"{deltas[i]:+.1f}.") for i in range(4) if i != top]
    b.check(C.checkpoint(f"{SLUG}-c5", "Which change helps most",
        "An Elevator is worth 50 points, works 60% of the time and adds 8 cm of device length. Assume the device length is the dimension that sets the Size Score, so each cm added or removed there changes the Size Score by 1 point. Which single change raises the team's expected net points the most?",
        opts[top][0], wrong, "Change in expected net points = 50 x (change in probability) - (cm added): " + "; ".join(f"{s} {d:+.1f}" for s, d in zip(short, deltas)) + ".", "transfer", rng,
        kind="F.best_change", inputs={"gain": 50, "options": [[o[1], o[2]] for o in opts]}, answer=top, rules=["5.f", "5.d"]))

    settings, repeats, T, reset = 4, 3, 40, 15
    mins = settings * repeats * (T + reset) / 60
    b.check(C.numeric_checkpoint(f"{SLUG}-c6", "Size of a test plan",
        f"Before the tournament, at home, a team plans to test 4 knob settings with 3 runs at each. Every run lasts about the 40 s Target Time and each of the 12 runs is followed by a 15 s reset (12 resets in all). How many minutes of testing is that?",
        mins, [(settings * repeats * T / 60, "That leaves out the time to reset the ball between runs."), (repeats * (T + reset) / 60, "That counts one setting only."),
               (settings * (T + reset) / 60, "That counts one run per setting instead of three.")], lambda v: f"{v:.1f} minutes",
        "4 settings x 3 runs = 12 runs. Each takes 40 + 15 = 55 s. 12 x 55 s = 660 s = 11.0 minutes.", "application", rng, kind="F.test_plan",
        inputs={"settings": settings, "repeats": repeats, "run_s": T, "reset_s": reset}, rules=["4.d"]))

    before, after = (420, 180, 610), (350, 150, 610)
    gainpts = (D.size_score_t(*after) - D.size_score_t(*before)) // 10
    b.check(C.numeric_checkpoint(f"{SLUG}-c7", "What a centimeter is worth",
        "A device measures 42.0 cm high, 18.0 cm wide and 61.0 cm long. After a rebuild it is 35.0 cm high, 15.0 cm wide and 61.0 cm long. By how many points does the Size Score rise?",
        gainpts, [(7, "That counts only the height change."), (50, "That uses 5 points per centimeter, which is the time rate, not the size rate."),
                  (D.size_score_t(*after) // 10, "That is the new Size Score, not the change.")], lambda v: f"{int(v)} points",
        "Rule 5.d gives 1 point per centimeter removed from any dimension: 7 cm of height + 3 cm of width = 10 points.", "recall", rng, kind="F.size_delta",
        inputs={"before": list(before), "after": list(after)}, rules=["5.d"]))
    b.summary(["Each centimeter of size is 1 point, each full second of Run Time is 5 points, each Elevator type is 50 points and each whole centimeter of Loop is 3 points.",
               "Expected net value = probability x points - size cost. Add a feature only when probability exceeds cost / points.",
               "Build a working, adjustable run first and add features one at a time, testing after each.",
               "Rule 5.b keeps the better of two runs, so plan which run carries a risky feature."], "Next: measuring and building a track that behaves the way the numbers say.")
    return b.done()
