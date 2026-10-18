"""Unit 1, lesson 8: gravity-only propulsion and the banned parts."""
from __future__ import annotations

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course import legality as L
from app.services.rc_course import rulefacts as RF
from app.services.rc_course.lessons import _h_b as H

SLUG = "rc-build-gravity-only-banned"
SEQ = 8
TITLE = "Gravity Only: What May Push the Ball and What May Not"
SUMMARY = ("Rule 3.e lets the ball use only its own gravitational potential energy, rule 3.i bans magnets and electronics, "
           "and this lesson sorts device features into allowed and not allowed and budgets the ball's energy with numbers.")
RULES = ["3.e", "3.e.stored", "3.i", "3.d", "3.j.ii", "6.b", "4.h"]
CONTESTED = [
    {"id": "C7", "statement": "What supplies the energy that drives an Elevator, and how a counterweight is set before a run.",
     "why": "Rule 3.e allows 'the simple machines required for the Elevators' as an exception, rule 3.j.ii allows counterweights, and rule 4.h says nobody may touch the device during a scorable run. "
            "The manual does not say more.",
     "reading_used": "The lesson says only that counterweights are allowed in the operation of the Elevator and tells students to ask the Event Supervisor about anything further."},
]

FEATURES = [
    ("A ramp that the ball rolls down on its own after the pencil is removed", {}),
    ("A rubber band that flicks the ball down the first slope", {"stored_energy": True}),
    ("A spring plunger the participant pulls back before the run", {"stored_energy": True}),
    ("A small magnet that slows the ball on a flat section", {"magnets": True}),
    ("A battery-powered fan that blows the ball along", {"electrical": True}),
    ("A light sensor that opens a gate", {"electronic": True}),
    ("A gentle push from the participant as the pencil comes out", {"participant_push": True}),
    ("A counterweight used in the operation of an Elevator", {}),
]
BASE = {"h_cm": 50.0, "w_cm": 25.0, "l_cm": 70.0}


def _verdict(over):
    v = L.violations({**BASE, **over})
    return "allowed" if not v else "breaks " + ", ".join(sorted({x.split(".stored")[0] for x in v}))


def _fig_pe(figs):
    plt = C.plt()
    fig, ax = figs.new(8.0, 4.8)
    masses = [2.0, 5.0, 8.0]
    heights = [20, 40, 60]
    w = 0.25
    cols = [C.C_BLUE, C.C_ORANGE, C.C_GREEN]
    data = {}
    for i, m in enumerate(masses):
        vals = [D.lift_work_mj(m, h) for h in heights]
        data[m] = vals
        bars = ax.bar([k + (i - 1) * w for k in range(3)], vals, w, color=cols[i], label=f"{m:g} g ball")
        for bar, v in zip(bars, vals):
            ax.text(bar.get_x() + bar.get_width() / 2, v + 0.3, f"{v:.1f}", ha="center", fontsize=8)
    ax.set_xticks(range(3))
    ax.set_xticklabels([f"{h} cm" for h in heights])
    ax.set_xlabel("Release height of the ball above its lowest point (cm)")
    ax.set_ylabel("Gravitational potential energy (mJ)")
    ax.set_title("The ball's only fuel: m x g x h (g = 9.8 m/s²)")
    ax.legend(frameon=False)
    return figs.save(fig, "pe-bars", alt=("Grouped bar chart of gravitational potential energy in millijoules for balls of 2, 5 and 8 grams released from 20, 40 and 60 centimeters, "
                                          "showing the energy rising in proportion to both mass and height."),
                     label="Potential energy for three balls and three heights", note="Energy = mass x 9.8 x height. Doubling the height doubles the energy.",
                     generator="derive.lift_work_mj for each mass and height", data={str(k): v for k, v in data.items()})


def _fig_table(figs):
    plt = C.plt()
    fig, ax = plt.subplots(figsize=(9.4, 4.2))
    ax.axis("off")
    rows, cols = [], []
    for name, over in FEATURES:
        v = _verdict(over)
        extra = "  (rule 3.j.ii)" if "counterweight" in name else ""
        rows.append([name, v + extra])
        cols.append(["white", "#cfe8d4" if v == "allowed" else "#f4c7c3"])
    tab = ax.table(cellText=rows, colLabels=["Device feature", "Verdict"], cellColours=cols, loc="center", cellLoc="left", colWidths=[0.72, 0.28])
    tab.auto_set_font_size(False)
    tab.set_fontsize(9)
    tab.scale(1, 2.0)
    ax.set_title("Sorting features under rules 3.e and 3.i")
    return figs.save(fig, "allowed-table", alt=("Table of eight device features with a verdict beside each: a ramp and an Elevator counterweight are allowed; a rubber band, spring plunger, "
                                                "magnet, battery fan, light sensor and hand push each break a rule 3.e or 3.i."),
                     label="Allowed and not allowed features", note="Green means no rule is broken by that feature alone; red names the rule it breaks.",
                     generator="legality.violations for each feature")


def build(figs: C.Figures) -> C.Lesson:
    b = C.LessonBuilder(SLUG, TITLE, 1, SEQ, SUMMARY, RULES, figs, minutes=18)
    rng = b.rng_for("x")
    b.opening("Build rules", "The ball gets one tank of fuel",
              "Rule 3.e says the ball travels using only its own gravitational potential energy at the ready-to-run position. That energy depends only on how heavy the ball is "
              "and how high it starts. Nothing may add to it, except the simple machines of the Elevators. By the end you can sort a device feature into allowed or not allowed and "
              "compute how much energy a ball starts with.", ["3.e"])
    b.cards("What the rules say about power",
            "Four short sentences settle most questions about what may move the ball.", [
                ("Gravity only (rule 3.e)", "What moves the ball?", "The ball must travel using only its own gravitational potential energy available at the ready-to-run position, with the exception of the simple machines required for the Elevators."),
                ("No stored energy (rule 3.e)", "What about springs?", "No added energy by use of stored potential energy is allowed. The rule gives springs and rubber bands as examples."),
                ("No magnets or electronics (rule 3.i)", "What parts are banned?", "Magnets, electrical devices and electronic devices may not be used for any part of the Roller Coaster."),
                ("Gravitational potential energy (rule 6.b)", "What is it?", "Stored energy an object possesses due to its position. A higher ball has more of it."),
            ], ["3.e", "3.e.stored", "3.i", "6.b"])
    b.cards("Release and Elevators",
            "Two more rules decide what a person and an Elevator may do.", [
                ("The participant's hand (rule 3.d)", "What does the hand do?", "The pencil holds the ball and is held only in the participant's hand. The ball is released when the pencil is removed from the track. The hand does not push the ball, because rule 3.e allows only the ball's own energy."),
                ("Counterweights (rule 3.j.ii)", "Are they allowed?", "Counterweights are allowed in the operation of the Elevator."),
                ("Hands off (rule 4.h)", "During a scorable run?", "Participants may not touch the device during a scorable run."),
                ("Open points", "What does the manual not say?", "The manual does not say what supplies the energy that drives an Elevator or how a counterweight is set before a run. Ask the Event Supervisor before you rely on a design for either."),
            ], ["3.d", "3.j.ii", "4.h", "3.e"])
    f1, f2 = _fig_pe(figs), _fig_table(figs)
    b.gallery("Energy and verdicts", "The first chart shows the fuel; the second sorts features by what the rules allow.", [f1, f2], ["3.e", "3.i"])
    b.worked("Worked example: the energy budget of the ball",
             "A 5.0 g ball is held 40 cm above the lowest point of the track at the ready-to-run position. Using g = 9.8 m/s², how much gravitational potential energy does the ball have to spend?",
             ["Convert units: 5.0 g = 0.0050 kg and 40 cm = 0.40 m.",
              "Energy = m x g x h = 0.0050 x 9.8 x 0.40 = 0.0196 J.",
              f"In millijoules that is {D.lift_work_mj(5.0, 40):.1f} mJ.",
              "Rule 3.e says this is all the ball has, apart from the Elevators' simple machines. Friction will take some of it, so the ball arrives with less."],
             kind="B.pe_mj", inputs={"m_g": 5, "h_cm": 40}, answer=D.lift_work_mj(5, 40), rules=["3.e", "6.b"])

    b.check(RF.fact_checkpoint(f"{SLUG}-c1", "gravity_only", rng, heading="Gravity only"))
    b.check(RF.fact_checkpoint(f"{SLUG}-c2", "banned", rng, heading="Banned parts"))
    cw = RF.fact_checkpoint(f"{SLUG}-c3", "counterweights", rng, heading="Counterweights")
    cw["explanation"] = "Rule 3.j.ii: counterweights are allowed in the operation of the Elevator. The rule says nothing that allows them elsewhere to add energy to the ball."
    b.check(cw)
    # legal feature
    opts = [FEATURES[0], FEATURES[1], FEATURES[3], FEATURES[4]]
    options = [{"name": n, "design": {**BASE, **o}} for n, o in opts]
    legal = [o["name"] for o in options if not L.violations(o["design"])]
    if len(legal) != 1:
        raise D.Refuse("need exactly one legal feature")
    mis = {FEATURES[1][0]: "A rubber band stores energy, and rule 3.e allows no added stored energy.",
           FEATURES[3][0]: "A magnet is banned for any part of the Roller Coaster by rule 3.i.",
           FEATURES[4][0]: "A battery-powered device is electrical, and rule 3.i bans it."}
    b.check(C.checkpoint(
        f"{SLUG}-c4", "Which feature is allowed?", "A team is choosing parts for its first slope. Which one of these features does not break rule 3.e or rule 3.i?",
        legal[0], [(n, mis[n]) for n, _ in [opts[1], opts[2], opts[3]]],
        "A ramp that the ball rolls down on its own uses only the ball's gravitational potential energy (rule 3.e), so it is allowed. The rubber band adds stored energy, which rule 3.e forbids. The magnet is banned by rule 3.i. The battery-powered fan is an electrical device, which rule 3.i also bans.",
        "application", rng, kind="B.legal_feature", inputs={"options": options}, answer=legal[0], rules=["3.e", "3.i"]))
    spring = {**BASE, "stored_energy": True}
    b.check(H.violation_cp(f"{SLUG}-c5", "Which rule?", "A team adds a spring plunger. The participant pulls it back before the run, and it pushes the ball when the pencil is removed.", spring, rng))
    pe = D.lift_work_mj(6.0, 30)
    key = D.safe_round(pe, 1)
    wrong = [(D.safe_round(pe / 2, 1), "That is half of m x g x h; the one-half belongs to kinetic energy, not potential energy."),
             (D.safe_round(pe * 100, 1), "The height was used in centimeters in a formula that needs meters."),
             (D.safe_round(6.0 * 30 / 100, 1), "That leaves out the 9.8 for gravity.")]
    b.check(C.numeric_checkpoint(
        f"{SLUG}-c6", "Energy budget", "A 6.0 g ball is released from rest 30 cm above the lowest point of the track. Using g = 9.8 m/s², what gravitational potential energy does it start with?",
        pe, wrong, lambda v: f"{v:.1f} mJ", f"m g h = 0.0060 x 9.8 x 0.30 = 0.01764 J = {key:.1f} mJ.", "application", rng,
        kind="B.pe_mj", inputs={"m_g": 6, "h_cm": 30}, rules=["3.e", "6.b"]))
    m1, h1, m2 = 4, 50, 10
    h2 = m1 * h1 / m2
    wrong = [(float(h1), "The same height does not give the same energy when the mass is different."),
             (m2 * h1 / m1, "The mass ratio was turned upside down: the heavier ball needs less height, not more."),
             (float(h1 - (m2 - m1)), "Energy depends on the product m x h, not on subtracting the mass difference from the height.")]
    b.check(C.numeric_checkpoint(
        f"{SLUG}-c7", "Matching energy", "A 4 g ball released from 50 cm has a certain gravitational potential energy. From what height must a 10 g ball be released to start with the same energy?",
        h2, wrong, lambda v: f"{v:.0f} cm", f"m x h must match: 4 x 50 = 200, so the 10 g ball needs 200 / 10 = {h2:.0f} cm.", "transfer", rng,
        kind="B.equal_pe_height", inputs={"m1_g": m1, "h1_cm": h1, "m2_g": m2}, rules=["3.e", "6.b"]))
    b.summary([
        "The ball uses only its own gravitational potential energy at the ready-to-run position, apart from the Elevators' simple machines (rule 3.e).",
        "No springs, rubber bands or other stored energy; no magnets, electrical or electronic parts (rules 3.e, 3.i).",
        "Energy at the start is m x g x h. At 9.8 m/s², a 5.0 g ball at 40 cm has 19.6 mJ, and that is all it has to spend.",
        "Counterweights are allowed in the Elevator (rule 3.j.ii). How an Elevator is powered is not spelled out, so ask before you build it.",
    ], "Next: eye protection, inspection and the Building Policy questions.")
    return b.done()
