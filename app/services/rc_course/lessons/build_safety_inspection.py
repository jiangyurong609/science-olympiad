"""Unit 1, lesson 9: eye protection, inspection, the Building Policy questions, impound and tiers."""
from __future__ import annotations

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course import rulefacts as RF
from app.services.rc_course.lessons import _h_b as H

SLUG = "rc-build-safety-inspection"
SEQ = 9
TITLE = "Safety, Inspection, Impound and Tiers"
SUMMARY = ("Eye protection, the unsafe-device rule, the questions the Event Supervisor may ask about your design, what impound covers, "
           "how Tier 1, 2 and 3 are defined and a pre-impound margin check.")
RULES = ["2.a", "2.c", "2.e", "2.f", "3.c", "3.b", "4.a", "4.b", "5.h.i", "5.h.ii", "5.h.iii", "5.h.iv", "6.g"]
CONTESTED = [
    {"id": "C5", "statement": "How Tier 1, Tier 2 and Tier 3 rank against each other.",
     "why": "Rule 5.h defines the three tiers (and participation points) but the event text does not say how they are ordered against one another.",
     "reading_used": "The lesson defines each tier in the manual's words and tells students to read the general Science Olympiad tier policy and ask the Event Supervisor."},
    {"id": "C4", "statement": "An oversize device is a rule 3.b violation; the manual defines no reduced or negative size term.",
     "why": "Rule 5.d gives the Size Score formula and 3.b the limits; neither says what happens to the score of an oversize device.",
     "reading_used": "The lesson says only that oversize breaks 3.b, which makes the run a Tier 2 run under 5.h.ii."},
]
BASE = {"h_cm": 52.0, "w_cm": 26.0, "l_cm": 72.0}

DEVICES = [("Device A", ("55.3", "27.4", "76.8")), ("Device B", ("59.6", "29.8", "79.5")), ("Device C", ("58.0", "31.2", "74.0"))]


def _fig_margins(figs):
    plt = C.plt()
    fig, ax = figs.new(8.4, 4.8)
    w = 0.25
    names = ["Height (limit 60.0)", "Width (limit 30.0)", "Length (limit 80.0)"]
    cols = [C.C_BLUE, C.C_ORANGE, C.C_GREEN]
    for i, (dev, dims) in enumerate(DEVICES):
        t = [D.to_tenths(x) for x in dims]
        m = [v / 10 for v in H.margins_t(*t)]
        xs = [k + (i - 1) * w for k in range(3)]
        bars = ax.bar(xs, m, w, color=[C.C_RED if v < 0 else cols[i] for v in m], label=dev)
        for bar, v in zip(bars, m):
            ax.text(bar.get_x() + bar.get_width() / 2, v + (0.2 if v >= 0 else -0.5), f"{v:.1f}", ha="center", fontsize=8)
    ax.axhline(0, color=C.C_INK, lw=1.2)
    ax.set_xticks(range(3))
    ax.set_xticklabels(names)
    ax.set_ylabel("Margin to the rule 3.b limit (cm)")
    ax.set_xlabel("Direction measured with the device sitting flat")
    ax.set_title("Pre-impound margins for three devices (red bar = over the limit)")
    ax.set_ylim(-2.2, 7.6)
    ax.legend(frameon=False, loc="upper center", ncol=3)
    return figs.save(fig, "margins", alt=("Grouped bar chart of the margin in centimeters between each of three devices and the 60.0 high, 30.0 wide and 80.0 long limits; "
                                          "Device C has a red bar below zero for width, meaning it is 1.2 centimeters too wide."),
                     label="Margins before impound", note="A bar below zero is a rule 3.b violation. Small positive bars mean little room for error.",
                     generator="margin = limit - measurement, tenths of a cm")


def build(figs: C.Figures) -> C.Lesson:
    b = C.LessonBuilder(SLUG, TITLE, 1, SEQ, SUMMARY, RULES, figs, minutes=20)
    rng = b.rng_for("x")
    b.opening("Build rules", "Passing inspection is part of the score",
              "A run with a violation is a Tier 2 run (rule 5.h.ii), and a team that does not impound is Tier 3 (rule 5.h.iii). "
              "Safety rules can also keep the device from running at all (rule 2.e). By the end you can name the safety and impound rules, "
              "classify a run into its tier, and check your own device with measured margins before you hand it in.", ["5.h.ii", "2.e"])
    b.cards("Safety and inspection",
            "These rules protect people first. They are short and they apply to everyone on the floor.", [
                ("Eye protection (rule 2.c)", "When?", "Participants must properly wear eye protection at all times."),
                ("Unsafe device (rule 2.e)", "What if it looks dangerous?", "If the device is deemed unsafe, it will not be allowed to run until the safety concerns are resolved to the Event Supervisor's satisfaction."),
                ("Safe materials (rule 6.g)", "What may the track be made of?", "Materials used must not create a safety concern. If the track is enclosed, it must be clear."),
                ("Visible ball (rule 3.c)", "Can I hide the ball?", "The ball must remain visible at all times, so a cloudy or opaque cover over the track is a problem."),
            ], ["2.c", "2.e", "6.g", "3.c"])
    b.cards("Questions, impound and tiers",
            "Three more rules decide what you bring, what you must explain and how a run is classified.", [
                ("Building Policy questions (rule 2.f)", "Who must explain?", "Participants must be able to answer questions about the design, construction and operation of the device, per the Building Policy on soinc.org."),
                ("Impound (rules 2.a, 4.a, 4.b)", "What is handed in?", "The Roller Coaster, at least one ball, non-electronic tools and spare parts are impounded (rule 2.a), and so are data and notes (rule 4.a). Once you enter the event area you may not leave it or get outside help, materials or communications (rule 4.b)."),
                ("The tiers (rule 5.h)", "How is a run classified?", "Tier 1 is a run with no violations. Tier 2 is a run with any construction or competition violations. Tier 3 is a team with a Roller Coaster or ball not impounded during the impound period. Participation points go to teams that cannot start any run within the 8 minutes or have unresolved safety issues."),
                ("A violation makes a Tier 2 run (rules 3.i, 5.h.ii)", "What counts as a violation?", "Rule 3.i bans magnets, electrical devices and electronic devices for any part of the Roller Coaster. So a small magnet that slows the ball is a construction violation, and rule 5.h.ii makes any run with a violation a Tier 2 run, even if the device was impounded on time."),
                ("What the manual does not say (C5)", "How do tiers rank?", "The event text lists the tiers but does not say how they rank against each other. Read the general Science Olympiad tier policy and ask the Event Supervisor."),
            ], ["2.f", "2.a", "4.a", "4.b", "5.h.i", "5.h.ii", "5.h.iii", "5.h.iv", "3.i"])
    b.steps("A practice list of questions to answer out loud", [
                ("Design", "Why did you choose this slope and path length for a Target Time between 30 s and 60 s?"),
                ("Construction", "Which parts did you build, how are they joined, and where does the track touch the Start Line and Finish Line?"),
                ("Operation", "What do you adjust between runs, and how do you know the setting?"),
                ("Energy", "Where does the ball get its energy, and what do the Elevators do?"),
                ("Safety", "What stops the ball after the Finish Line, and what could hurt someone if it failed?"),
            ], body="These are practice questions we wrote, not the manual's list (rule 2.f). Both builders should be able to answer each one from memory.", rules=["2.f"])
    f1 = _fig_margins(figs)
    b.gallery("Check the margins before impound", "Measure your device the way a ruler will. A device with almost no margin leaves no room for a part that shifts.", [f1], ["3.b"])
    ht, wt, lt = D.to_tenths("58.0"), D.to_tenths("31.2"), D.to_tenths("74.0")
    dC = {"h_cm": 58.0, "w_cm": 31.2, "l_cm": 74.0}
    tier = H.tier_of(dC, True)
    b.worked("Worked example: which tier?",
             "Device C was impounded on time. Sitting flat it measures 58.0 cm high, 31.2 cm wide and 74.0 cm long. Under rule 5.h, which tier is the run?",
             ["The team impounded the device and ball, so rule 5.h.iii does not apply.",
              f"Check rule 3.b: height {D.fmt_tenths(H.margins_t(ht, wt, lt)[0])} cm of room, width {D.fmt_tenths(H.margins_t(ht, wt, lt)[1])} cm, length {D.fmt_tenths(H.margins_t(ht, wt, lt)[2])} cm. The negative width margin means 1.2 cm too wide.",
              "A device wider than 30.0 cm is a construction violation of rule 3.b.",
              f"A run with any construction violation is Tier {tier} (rule 5.h.ii).",
              "Our suggestion, not a rule: leave a small margin, such as a few millimeters, so a part that shifts or a ruler reading does not push you over."],
             kind="B.tier", inputs={"design": dC, "impounded": True}, answer=tier, rules=["3.b", "5.h.ii", "5.h.iii"])

    b.check(RF.fact_checkpoint(f"{SLUG}-c1", "eye", rng, heading="Eye protection"))
    q2 = RF.fact_checkpoint(f"{SLUG}-c2", "building_policy", rng, heading="Questions")
    q2["explanation"] = "Rule 2.f: participants must be able to answer questions regarding the design, construction, and operation of the device, per the Building Policy."
    b.check(q2)
    b.check(H.tier_cp(f"{SLUG}-c3", "Tier: a clean run", "A team impounds its device and ball on time. The device fits the box, uses only gravity, has one labeled Start Line and one Finish Line, and a stopping mechanism. The team declares a scorable run, and nothing else about the team or the run breaks a construction or competition rule.", BASE, True, rng))
    b.check(H.tier_cp(f"{SLUG}-c4", "Tier: a violation", "A team impounds on time, but its track has a small magnet that slows the ball on a flat section.", {**BASE, "magnets": True}, True, rng))
    b.check(H.tier_cp(f"{SLUG}-c5", "Tier: not impounded", "A team's device is perfectly legal, but its spare ball stayed in the team's bag and was never handed in during the impound period. The ball it plans to use is that spare ball.", BASE, False, rng, "transfer"))
    b.check(H.violation_cp(f"{SLUG}-c6", "Which rule?", "While a teammate rolls a practice run, one participant pushes her goggles up onto her forehead to read the timer. The device itself is legal.", {**BASE, "eye_protection": False}, rng))
    cp7 = H.violation_cp(f"{SLUG}-c7", "Which rule?", "A team encloses part of its track in an opaque tube. A long open slot along the top keeps the ball visible the whole way, but the tube is not clear.", {**BASE, "track_enclosed": True, "enclosed_track_clear": False}, rng)
    cp7["explanation"] = "Rule 6.g: if the track is enclosed, it must be clear. An opaque tube is not clear, so rule 6.g is broken."
    b.check(cp7)
    mt = [D.to_tenths("55.4"), D.to_tenths("29.4"), D.to_tenths("77.9")]
    mm = H.margins_t(*mt)
    key = min(mm) / 10
    wrong = [(max(mm) / 10, "That is the largest margin; the risk is in the direction with the least room."),
             (mm[2] / 10, "That is the length margin, but another direction has less room."),
             (sum(mm) / 10, "Margins in different directions are not added together.")]
    b.check(C.numeric_checkpoint(
        f"{SLUG}-c8", "Margin check", "Before impound a team measures its device sitting flat: 55.4 cm high, 29.4 cm wide and 77.9 cm long. The rule 3.b limits are 60.0 cm high, 30.0 cm wide and 80.0 cm long. A margin is a limit minus the measurement in that direction. Of the three margins (one per direction), which value is the smallest?",
        key, wrong, H.cmfmt, f"Margins: height {D.fmt_tenths(mm[0])}, width {D.fmt_tenths(mm[1])}, length {D.fmt_tenths(mm[2])} cm. Smallest: {H.cmfmt(key)}.", "application", rng,
        kind="B.min_margin", inputs={"h_t": mt[0], "w_t": mt[1], "l_t": mt[2]}, rules=["3.b"]))
    b.summary([
        "Eye protection is worn at all times (rule 2.c). An unsafe device does not run until the Event Supervisor is satisfied (rule 2.e).",
        "Both builders must be able to answer questions about the design, construction and operation of the device (rule 2.f).",
        "Impound the device, a ball, non-electronic tools, spare parts and your data and notes (rules 2.a, 4.a). Tier 3 is a team with a Roller Coaster or ball not impounded.",
        "Tier 1 is a run with no violations; Tier 2 is a run with any violation (rule 5.h). The manual does not say here how tiers rank, so check the general policy.",
        "Measure your margins to 30.0 x 80.0 x 60.0 cm before you hand the device in. A margin is an engineering suggestion, not a rule.",
    ], "Next: the physics that decides how the ball moves.")
    return b.done()
