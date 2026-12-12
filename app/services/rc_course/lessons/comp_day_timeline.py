"""Unit 5, lesson 27: the competition day, rule by rule (4.a to 4.n, 5.h.iii)."""
from __future__ import annotations

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course import rulefacts as RF

SLUG = "rc-comp-day-timeline"
SEQ = 27
TITLE = "Competition Day, Step by Step"
SUMMARY = ("The day in the order the rules describe it: impound, the Target Time, the 8 minutes, the scorable run, "
           "what ends the clock, and the scoresheet.")
RULES = ["2.a", "2.b", "2.d", "4.a", "4.b", "4.c", "4.c.reveal", "4.d", "4.e", "4.f", "4.g", "4.h", "4.i", "4.i.go",
         "4.j", "4.l", "4.m", "4.n", "5.h.ii", "5.h.iii"]
CONTESTED = [
    {"id": "C10", "statement": "Whether the final position of an Elevator counts toward the height measured after the run.",
     "why": "Rule 4.l says height is measured at the conclusion of each scorable run and 3.b limits the device at all times; "
            "the manual does not say how a moved Elevator part is measured.",
     "reading_used": "The lesson says only what 4.l says and tells the team to ask; no key depends on it."},
    {"id": "C12", "statement": "Timing device precision.", "why": "Rule 4.i says the Run Time is in seconds to the precision of the timing device used.",
     "reading_used": "Not asserted; keyed items avoid fractions of a second."},
]

# (id, short text, rule, rank). Rank is used only for steps whose order the rules fix; None means the manual does not rank it.
STEPS = [
    ("impound", "Impound device, ball(s), tools, spare parts, notes", "4.a", 1),
    ("retrieve", "Retrieve the device from the Impound Area", "4.d", 2),
    ("reveal", "Learn the Target Time (revealed just before set-up)", "4.c", None),
    ("setup", "The 8 minutes: set up, practice, up to 2 scorable runs", "4.d", 3),
    ("declare", "Declare the scorable run before it starts", "4.h", None),
    ("pencil", "Pencil on the Start Line, ball completely behind it", "4.g", None),
    ("go", "Event Supervisor counts 3, 2, 1, Go; remove the pencil", "4.i", 4),
    ("timing", "Timing ends at the first of the four ending events", "4.j", 5),
    ("height", "Height measured at the conclusion of the run", "4.l", 6),
    ("review", "Scoresheet reviewed with the Event Supervisor", "4.m", 7),
]
TEXT = {s[0]: s[1] for s in STEPS}
RULE_OF = {s[0]: s[2] for s in STEPS}
RANK = {s[0]: s[3] for s in STEPS if s[3] is not None}


def _fig_gantt(figs: C.Figures, targets=(30, 60), setup=60, reset=20):
    fig, ax = figs.new(9.0, 4.4)
    colors = {"set-up": C.C_GREY, "practice": C.C_BLUE, "scorable": C.C_ORANGE}
    data = {}
    for row, T in enumerate(targets):
        n = D.practice_runs_possible(480, setup, reset, T)
        t = 0
        segs = [("set-up", t, setup)]
        t += setup
        for _ in range(n):
            segs.append(("practice", t, T + reset))
            t += T + reset
        for _ in range(2):
            segs.append(("scorable", t, T + reset))
            t += T + reset
        data[T] = {"practice_runs": n, "end_s": t}
        y = len(targets) - 1 - row
        for kind, start, length in segs:
            ax.barh(y, length, left=start, height=0.5, color=colors[kind], edgecolor="white")
        ax.text(480 + 4, y, f"{n} practice\nruns", va="center", fontsize=9)
    ax.axvline(480, color=C.C_INK, ls="--", lw=1)
    ax.set_yticks(range(len(targets)))
    ax.set_yticklabels([f"Target Time {T} s" for T in reversed(targets)])
    ax.set_xlabel("Seconds into the 8 minutes (s)")
    ax.set_xlim(0, 540)
    ax.set_title("A hypothetical 8 minutes: 60 s set-up, then runs of Target Time + 20 s reset")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=c, label=k) for k, c in colors.items()], loc="upper center", bbox_to_anchor=(0.5, -0.18), fontsize=8, ncol=3, frameon=False)
    return figs.save(fig, "gantt", alt=("Horizontal bars showing how 480 seconds could be used for two Target Times, 30 s and 60 s: a set-up block, "
                                         "several practice runs and two scorable runs, with the 480 s limit marked."),
                     label="One way to spend the 8 minutes", note="Hypothetical: set-up 60 s, every run lasts the Target Time plus a 20 s reset.",
                     generator="derive.practice_runs_possible", data=data)


def _fig_flow(figs: C.Figures):
    fig, ax = figs.new(8.2, 8.6)
    ax.axis("off")
    n = len(STEPS)
    for i, (sid, text, rule, rank) in enumerate(STEPS):
        y = n - 1 - i
        col = C.C_BLUE if rank is not None else C.C_LIGHT
        ax.add_patch(__import__("matplotlib").patches.FancyBboxPatch((0.6, y + 0.1), 8.2, 0.7, boxstyle="round,pad=0.02",
                                                                     fc="white", ec=col, lw=2))
        ax.text(0.9, y + 0.45, f"{i + 1}", fontsize=12, fontweight="bold", va="center", color=col)
        ax.text(1.5, y + 0.45, text, fontsize=9.5, va="center")
        ax.text(8.6, y + 0.45, f"rule {rule}", fontsize=9, va="center", ha="right", color=C.C_GREY)
        if i < n - 1:
            ax.annotate("", (4.7, y - 0.02), (4.7, y + 0.1), arrowprops={"arrowstyle": "->", "color": C.C_GREY})
    ax.set_xlim(0, 9.4)
    ax.set_ylim(-0.3, n + 0.2)
    ax.set_title("The day in the order the rules describe it", pad=8)
    ax.text(0.6, -0.25, "Blue boxes: order fixed by the rules.  Grey boxes: the manual does not rank them against their neighbors.", fontsize=8)
    return figs.save(fig, "flow", alt=("Ten stacked boxes joined by arrows listing the competition day from impound through retrieving the device, "
                                        "the Target Time, the 8 minutes, declaring a run, the pencil, Go, the end of timing, the height measurement and the scoresheet."),
                     label="The competition day as a list", note="Each box names the rule it comes from.", generator="STEPS table in this module",
                     data={"steps": [s[0] for s in STEPS]})


def order_cp(b, cid, ids, ask, rng):
    ranks = [RANK[i] for i in ids]
    if len(set(ranks)) != len(ranks):
        raise D.Refuse("tied ranks")
    key = (min if ask == "first" else max)(ids, key=lambda i: RANK[i])
    wrong = [(TEXT[i], f"That step comes {'later' if ask == 'first' else 'earlier'} in the day (rule {RULE_OF[i]}).") for i in ids if i != key]
    return C.checkpoint(cid, "Order of the day", f"Which of these steps of a competition run comes {ask.upper()}?", TEXT[key], wrong,
                        f"Rule {RULE_OF[key]} puts this step {ask}: impound, then the 8 minutes, then Go, then the end of timing, then the height measurement, then the scoresheet review.",
                        "recall", rng, kind="G.order", inputs={"steps": ids, "ask": ask}, answer=key,
                        rules=sorted({RULE_OF[i] for i in ids}))


def build(figs: C.Figures) -> C.Lesson:
    b = C.LessonBuilder(SLUG, TITLE, 5, SEQ, SUMMARY, RULES, figs, minutes=22)
    rng = b.rng_for("x")
    b.opening("Competition day", "Know the day before you live it",
              "Most of the points in this event are earned months before the tournament, but a few can be lost in minutes. "
              "This lesson walks through the day using the rule numbers, so that every step is something you have already planned. "
              "The Roller Coaster, the ball(s), the tools, the spare parts and your data and notes are impounded first (rule 4.a). "
              "Then you get 8 minutes (rule 4.d). Tools are non-electronic (rule 2.a) and the Event Supervisor provides the timers (rule 2.d), "
              "so your notes are on paper and your clock is theirs.", ["4.a", "4.d", "2.a", "2.d"])
    b.cards("Before the 8 minutes start", "Four rules govern the time before you touch the device.", [
        ("Impound (rules 4.a, 2.a, 2.b)", "What goes in?",
         "One Roller Coaster, at least one ball, non-electronic tools and spare parts are impounded. You may impound extra balls, but only one is used in a given run. Data and notes are impounded too."),
        ("Not impounded (rule 5.h.iii)", "What if something is missing?",
         "A team with a Roller Coaster or ball not impounded during the impound period is Tier 3. Impound on time."),
        ("The event area (rule 4.b)", "Who is in the room?",
         "Only the participants and the Event Supervisor are allowed in the impound and event areas. Once you enter to compete you must not leave or receive outside assistance, materials or communications."),
        ("The Target Time (rules 4.c, 4.c.reveal)", "When do you learn it?",
         "It is between 30 s and 60 s, chosen by the Event Supervisor, the same for every team, and revealed just before you set up the device. You cannot tune for it in advance, only be ready to tune."),
    ], ["4.a", "5.h.iii", "4.b", "4.c", "4.c.reveal", "2.a", "2.b"])
    b.cards("Inside the 8 minutes", "After you retrieve the device you have 8 minutes to set up and complete up to two scorable runs (rule 4.d).", [
        ("Practice runs (rule 4.d)", "How many?", "As many as you want in the 8 minutes. The scorable runs are at most two."),
        ("Adjustments (rule 4.e)", "What may change?",
         "Before each run you may modify the track, add or remove parts of track, swap the ball or level the device. You may not change the Start and Finish Lines."),
        ("The clock (rule 4.f)", "What is not counted?",
         "Time the Event Supervisor uses for measuring is not counted in the 8 minutes. A scorable run that begins before the 8 minutes end is allowed to run to completion."),
        ("Declare and do not touch (rule 4.h)", "How is a run scorable?",
         "A scorable run must be declared before it starts. You may not touch the device during it."),
    ], ["4.d", "4.e", "4.f", "4.h"])
    b.steps("A scorable run, in order", [
        ("Pencil and ball (rule 4.g)", "Before a scorable run, place the Event Supervisor's #2 pencil on the Start Line. The ball is placed completely behind the Start Line."),
        ("Count and release (rule 4.i)", "The Event Supervisor checks that the timekeepers and participants are ready, then counts aloud 3, 2, 1, Go. On Go you remove the pencil so that it does not exert a force on the ball. Three timekeepers are suggested, and the median of their times is recorded as the Run Time (rule 4.i)."),
        ("Timing ends (rule 4.j)", "Timing ends at the first of: the ball completely crosses the Finish Line, twice the Target Time passes, the ball leaves the device, or the ball stops moving and does not start again within 3 seconds."),
        ("Height and scoresheet (rules 4.l, 4.m)", "The height of the Roller Coaster is measured at the conclusion of each scorable run. The Event Supervisor reviews the scoresheet data with you."),
        ("Appeals (rule 4.n)", "A team filing an appeal must leave all impounded materials with the Event Supervisor."),
    ], rules=["4.g", "4.i", "4.j", "4.l", "4.m", "4.n"])
    b.gallery("The day as a picture", "The first drawing is the order of the steps. The second shows one hypothetical way the 8 minutes could be spent for a short and a long Target Time.",
              [_fig_flow(figs), _fig_gantt(figs)], ["4.d"])
    b.cards("What the manual does not settle", "Good teams plan around these, and ask the Event Supervisor rather than guess.", [
        ("Order of declaring and the pencil", "Which comes first?", "Rules 4.g and 4.h both say before the run. The manual does not rank them, so do both before every scorable run."),
        ("Height with moving parts", "Does the Elevator's final position count?", "An Elevator is a device that lifts the ball from a lower level of the track to a higher level (rule 6.e). Rule 4.l measures height at the conclusion of each scorable run and rule 3.b limits the device at all times. The manual does not say how a moved part is measured, so check your final position fits."),
        ("Timer precision (rule 4.i)", "How exact is the Run Time?", "It is in seconds to the precision of the timing device the Event Supervisor uses. Your notes cannot predict the last decimal."),
    ], ["4.l", "4.i"])

    # worked example: time budget
    setup, reset = 60, 20
    rows = []
    for T in (30, 60):
        n = D.practice_runs_possible(480, setup, reset, T)
        rows.append((T, n))
    steps = ["Assume (hypothetically) 60 s to set up and that every run lasts the Target Time plus a 20 s reset."]
    for T, n in rows:
        per = T + reset
        steps.append(f"Target Time {T} s: each run costs {per} s. Two scorable runs use {2 * per} s, set-up uses {setup} s, leaving {480 - setup - 2 * per} s. "
                     f"{480 - setup - 2 * per} // {per} = {n} practice runs.")
    steps.append("A longer Target Time leaves fewer practice runs, so calibrate before the day to need fewer (rule 4.d gives 8 minutes in total).")
    b.worked("Worked example: how many practice runs fit?",
             "The rules give 8 minutes (480 s) for set-up, practice runs and up to two scorable runs. How many practice runs fit for a 30 s and for a 60 s Target Time?",
             steps, kind="G.practice_runs", inputs={"budget_s": 480, "setup_s": setup, "overhead_s": reset, "target_s": 60, "scorable": 2},
             answer=rows[1][1], rules=["4.d"])

    # checkpoints
    b.check(order_cp(b, f"{SLUG}-c1", ["setup", "go", "height", "review"], "first", rng))
    b.check(order_cp(b, f"{SLUG}-c2", ["impound", "timing", "height", "review"], "last", rng))
    for i, fid in enumerate(["setup_minutes", "declare", "run_time"], start=3):
        b.check(RF.fact_checkpoint(f"{SLUG}-c{i}", fid, b.rng_for(fid), level="recall"))
    # begin before end
    begin_s, T = 475, 50
    outcome = "It is allowed to run to completion."
    wrong = [("It is stopped at 8 minutes and the Run Time is what had elapsed.", "Rule 4.f lets a run that began in time run to completion."),
             ("It does not count, because the 8 minutes were nearly over.", "A run that begins before the end of the 8 minutes is allowed (rule 4.f)."),
             ("It counts only if the ball finishes before the 8 minutes end.", "Rule 4.f does not tie the finish to the 8 minutes.")]
    b.check(C.checkpoint(f"{SLUG}-c6", "Late start",
                         f"The Target Time is {T} s. Your team declares a scorable run and the Event Supervisor says Go {begin_s} seconds after the 8 minutes began (8 minutes is 480 s). What happens?",
                         outcome, wrong, "Rule 4.f: a scorable run that begins before the end of the 8-minute period is allowed to run to completion.",
                         "application", rng, kind="G.begin_before_end", inputs={"begin_s": begin_s, "budget_s": 480}, answer="completes", rules=["4.f"]))
    # tier lookup
    case = "A team brings its Roller Coaster to the competition but never impounds the ball; the device itself has no violations."
    tier_choices = {"Tier 1": "Tier 1 is a run with no violations; the missing impound is not a run violation here.",
                    "Tier 2": "Tier 2 is a run with a construction or competition violation; this case is named in a different tier.",
                    "Tier 3": None}
    b.check(C.checkpoint(f"{SLUG}-c7", "Which tier?",
                         f"{case} Using rule 5.h, which tier describes the team?", "Tier 3: a ball not impounded during the impound period",
                         [("Tier 1: a run with no violations", tier_choices["Tier 1"]),
                          ("Tier 2: a run with any construction or competition violation", tier_choices["Tier 2"]),
                          ("Participation points only", "Participation points are for teams that cannot start any run in 8 minutes or have unresolved safety issues (rule 5.h.iv).")],
                         "Rule 5.h.iii names a team with a Roller Coaster or ball not impounded during the impound period as Tier 3.", "application", rng,
                         kind="G.tier", inputs={"roller_coaster_impounded": True, "ball_impounded": False, "violation": False}, answer="Tier 3", rules=["5.h.iii", "5.h.ii"]))
    # clock total
    setup2, per_run = 90, 70
    key = 0
    t = setup2
    while t + per_run <= 480:
        t += per_run
        key += 1
    wrong = [(480 // per_run, "Set-up time was left out."), ((480 - setup2) // (per_run - 25), "The 25 s reset was left out of each run."),
             (key + 2, "Counted the two scorable runs as extra instead of part of the 8 minutes.")]
    b.check(C.numeric_checkpoint(f"{SLUG}-c8", "Time budget",
                                 "Suppose set-up takes 90 s and every run, practice or scorable, takes about 70 s including a reset. How many runs of any kind fit in the 8 minutes (480 s)?",
                                 key, wrong, lambda n: f"{n} runs", f"(480 - 90) // 70 = {key}. The 8 minutes are rule 4.d; the 90 s and 70 s are made-up numbers.",
                                 "application", rng, kind="G.clock_total", inputs={"budget_s": 480, "setup_s": setup2, "per_run_s": per_run}, rules=["4.d"]))
    b.summary([
        "Impound everything, including notes, before the competition starts (rule 4.a). A ball or device not impounded makes the team Tier 3 (rule 5.h.iii).",
        "The Target Time is revealed just before set-up (rule 4.c), so the device must be tunable, not fixed.",
        "You have 8 minutes for set-up, any number of practice runs and up to two scorable runs (rule 4.d). A run that begins in time finishes (rule 4.f).",
        "Declare a scorable run and do not touch the device during it (rule 4.h). The Event Supervisor counts 3, 2, 1, Go and you remove the pencil (rule 4.i).",
        "Timing ends at the first of four events (rule 4.j). Height is measured at the end of each scorable run (rule 4.l).",
    ], "Next: how to spend the 8 minutes and what to write down.")
    return b.done()
