"""Unit 2, lesson 17: levers, wheel and axle, pulleys and IMA (rule 3.j.i)."""
from __future__ import annotations

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course import rulefacts
from app.services.rc_course.lessons._h_d import numcp

SLUG = "rc-physics-simple-machines"
SEQ = 17
TITLE = "Levers, Wheel and Axle, and Pulleys: IMA"
SUMMARY = ("Lever classes, ideal mechanical advantage (IMA) as a ratio of distances, how IMA multiplies in a combination, "
           "and the work bookkeeping behind the Elevators of rule 3.j.i.")
RULES = ["3.j", "3.j.i.1", "3.j.i.2", "3.j.ii", "3.e"]
CONTESTED = [
    {"id": "C3", "statement": "Rule 3.j.i says 'with an IMA of less than 1'. It could mean the IMA of the whole combination or only of the wheel and axle (Type 1) or the pulley (Type 2).",
     "why": "The manual does not say. A second-class lever alone always has IMA greater than 1 (arithmetic), so the two readings give different designs for Type 2.",
     "reading_used": "None. Keys only use arithmetic on stated IMAs; the lesson tells students to check the reading with the Event Supervisor."},
    {"id": "C11", "statement": "How an Event Supervisor measures or verifies an IMA is not stated.",
     "why": "No procedure is given in the event section.",
     "reading_used": "None. IMA is defined here as effort distance divided by load distance, a standard definition."},
]


def _lever_panel(ax, title, F, L, E, ima):
    from matplotlib.patches import Polygon
    lo, hi = min(F, L, E) - 2, max(F, L, E) + 2
    ax.plot([min(F, L, E) - 1, max(F, L, E) + 1], [1, 1], color=C.C_INK, lw=5, solid_capstyle="butt")
    ax.add_patch(Polygon([[F - 0.8, 0], [F + 0.8, 0], [F, 1]], color=C.C_GREY))
    ax.annotate("", (L, 1.05), (L, 2.6), arrowprops={"arrowstyle": "->", "color": C.C_RED, "lw": 2})
    ax.text(L, 2.75, "load", color=C.C_RED, ha="center", fontsize=9)
    up = E == max(F, L, E) and title.startswith(("2", "3"))
    if up:
        ax.annotate("", (E, 2.6), (E, 1.05), arrowprops={"arrowstyle": "->", "color": C.C_GREEN, "lw": 2})
        ax.text(E, 2.75, "effort", color=C.C_GREEN, ha="center", fontsize=9)
    else:
        ax.annotate("", (E, 1.05), (E, 2.6), arrowprops={"arrowstyle": "->", "color": C.C_GREEN, "lw": 2})
        ax.text(E, 2.75, "effort", color=C.C_GREEN, ha="center", fontsize=9)
    ax.text(F, -0.55, "fulcrum", ha="center", color=C.C_GREY, fontsize=9)
    ax.set_xlim(lo - 1, hi + 1)
    ax.set_ylim(-1, 3.4)
    ax.set_yticks([])
    ax.set_title(title, fontsize=10)
    ax.set_xlabel(f"Position along the bar (cm); IMA = {abs(E - F)} / {abs(L - F)} = {ima:.2f}", fontsize=9)
    ax.spines["left"].set_visible(False)


def _fig_levers(figs: C.Figures):
    pl = C.plt()
    fig, axes = pl.subplots(1, 3, figsize=(12, 4.0))
    specs = [(10, 0, 16), (0, 7, 16), (0, 16, 6)]
    for ax, (F, L, E) in zip(axes, specs):
        cls = D.lever_class(F, L, E)
        _lever_panel(ax, f"{cls}: " + {1: "first-class (fulcrum between)", 2: "second-class (load between)", 3: "third-class (effort between)"}[cls],
                     F, L, E, D.lever_ima(abs(E - F), abs(L - F)))
    fig.tight_layout()
    return figs.save(fig, "levers", alt=("Three lever drawings to scale with positions in centimeters: a first-class lever with the fulcrum between load and effort and IMA 0.60, "
                                          "a second-class lever with the load between fulcrum and effort and IMA 2.29, and a third-class lever with the effort between and IMA 0.38."),
                     label="Three lever classes", note="IMA is the effort arm divided by the load arm. The class comes from which of the three points is in the middle.",
                     generator="derive.lever_class and derive.lever_ima on the drawn positions")


def _fig_ima(figs: C.Figures):
    fig, ax = figs.new(11.0, 5.4)
    combos = [
        ("first-class\nlever (6 / 10)", D.lever_ima(6, 10)),
        ("wheel and axle\n(3 / 6)", D.wheel_axle_ima(3, 6)),
        ("lever x wheel\nand axle", D.compound_ima(D.lever_ima(6, 10), D.wheel_axle_ima(3, 6))),
        ("second-class\nlever (16 / 7)", D.lever_ima(16, 7)),
        ("second-class\nlever (12 / 8)", D.lever_ima(12, 8)),
        ("moving pulley,\neffort on pulley", 0.5),
        ("second-class\n(12 / 8) x pulley", D.compound_ima(D.lever_ima(12, 8), 0.5)),
    ]
    cols = [C.C_BLUE if v < 1 else C.C_ORANGE for _, v in combos]
    ax.bar(range(len(combos)), [v for _, v in combos], color=cols)
    for i, (_, v) in enumerate(combos):
        ax.text(i, v + 0.04, f"{v:.2f}", ha="center", fontsize=9)
    ax.axhline(1, color=C.C_INK, ls="--", lw=1.2)
    ax.set_xticks(range(len(combos)))
    ax.set_xticklabels([n for n, _ in combos], fontsize=7.5)
    ax.set_ylabel("IMA (effort distance / load distance)")
    ax.set_title("IMA of single machines and combinations (blue: below 1, orange: above 1)")
    ax.set_ylim(0, 2.6)
    return figs.save(fig, "ima", alt=("Bar chart of seven IMA values with a dashed line at 1: first-class lever 0.60, wheel and axle 0.50, their product 0.30, second-class lever 2.29, second-class lever 1.50, "
                                       "a moving pulley with the effort on the pulley 0.50, and the 1.50 lever with that pulley 0.75."),
                     label="IMA of machines and combinations", note="A combination multiplies the IMAs. A second-class lever alone is always above 1.",
                     generator="derive.lever_ima, wheel_axle_ima, compound_ima")


def build(figs: C.Figures) -> C.Lesson:
    b = C.LessonBuilder(SLUG, TITLE, 2, SEQ, SUMMARY, RULES, figs, minutes=22)
    rng = b.rng_for("x")
    b.opening("Physics of the track", "The machines behind the Elevators",
              "Rule 3.j.i describes two Elevators in the language of simple machines: Type 1 combines a first-class lever with a wheel and axle, "
              "Type 2 combines a second-class lever with a pulley, and each must have an IMA of less than 1 and lift the ball at least 10 cm. "
              "By the end you can classify a lever from where its three points sit, compute an IMA, multiply IMAs in a combination, and do the work bookkeeping for a lift.",
              ["3.j", "3.j.i.1", "3.j.i.2"])
    b.cards("Lever classes and IMA",
            "Three points on a bar decide everything: the fulcrum (pivot), the load and the effort. Whichever is in the middle names the class.", [
                ("First-class lever", "Fulcrum in the middle", "Effort and load are on opposite sides of the fulcrum. Type 1 in rule 3.j.i.1 starts from this class."),
                ("Second-class lever", "Load in the middle", "The load sits between the fulcrum and the effort. Type 2 in rule 3.j.i.2 starts from this class."),
                ("Third-class lever", "Effort in the middle", "The effort sits between the fulcrum and the load. The manual does not use it for an Elevator."),
                ("IMA", "Ideal mechanical advantage", "IMA = effort distance / load distance, which for a lever is effort arm / load arm. IMA below 1 means the effort moves less than the load does. It ignores friction."),
            ], ["3.j.i.1", "3.j.i.2"])
    b.cards("Wheel and axle, pulleys and combinations",
            "Each machine has an IMA of its own, and in a chain the movements multiply. Read rule 3.j.i with care.", [
                ("Wheel and axle", "Radii", "IMA = effort radius / load radius. Effort on the rim of the big wheel to turn a small axle gives an IMA above 1; effort on the small axle to turn the big wheel gives an IMA below 1."),
                ("Pulley", "Rope segments", "Pulling the free end of a movable pulley gives IMA = 2 (two rope segments hold the load). Pulling the moving pulley itself makes the load end of the rope move twice as far: IMA = 1/2."),
                ("Combination", "Multiply", "If one machine drives another, the IMAs multiply: IMA total = IMA 1 x IMA 2."),
                ("What rule 3.j.i leaves open", "Which IMA?", "The rule says 'with an IMA of less than 1' after naming the second machine. The manual does not say whether that is the IMA of the whole combination or of the wheel and axle or pulley alone, or how it is checked. A second-class lever by itself always has IMA greater than 1 (the load is between the fulcrum and the effort, so the effort arm is longer). Ask the Event Supervisor before you build around either reading."),
            ], ["3.j.i.1", "3.j.i.2"])
    f1 = _fig_levers(figs)
    f2 = _fig_ima(figs)
    b.gallery("Levers to scale, and IMA values", "Locate the point in the middle of each bar, then read the IMA of each machine and combination against the line at 1.", [f1, f2], ["3.j.i.1"])
    b.steps("Work bookkeeping for a lift",
            body="An ideal machine neither makes nor loses energy, so work in equals work out. Real machines lose some to friction (rule 3.e allows no stored-energy help except the Elevators' simple machines).",
            steps=[
                ("1. Work out", "Lifting a ball of mass m by height h needs at least m g h. A 5.0 g ball lifted 10 cm needs 0.005 x 9.8 x 0.10 = 4.9 mJ."),
                ("2. Distances", "Effort distance = IMA x load distance. With IMA = 0.4 and a 10 cm lift the effort moves 4.0 cm."),
                ("3. Force", "Ideal effort force = load force / IMA, so with IMA = 0.4 the effort force is 2.5 times the weight: 122.5 mN for the 5.0 g ball."),
                ("4. Real machines", "If a machine is 80 percent efficient, the work in must be the ideal work divided by 0.8: 4.9 / 0.8 = 6.1 mJ."),
                ("5. Counterweights", "Counterweights are allowed in the Elevator's operation (rule 3.j.ii). On a balanced bar the torques match: counterweight mass x its arm = load mass x its arm."),
            ], rules=["3.j.ii", "3.e"])
    imaL = D.lever_ima(8, 10)
    imaW = D.wheel_axle_ima(3, 6)
    imaT = D.compound_ima(imaL, imaW)
    trav = imaT * 10
    force_mn = 0.005 * D.G * 1000 / imaT
    b.worked("Worked example: a lever driving a wheel and axle",
             "A lever has an effort arm of 8 cm and a load arm of 10 cm. It drives a wheel and axle whose effort radius is 3 cm and load radius is 6 cm. The load is a 5.0 g ball to be lifted 10 cm. Use g = 9.8 m/s^2.",
             [f"Lever IMA = 8 / 10 = {imaL:.2f}. Wheel and axle IMA = 3 / 6 = {imaW:.2f}.",
              f"Combined IMA = {imaL:.2f} x {imaW:.2f} = {imaT:.2f} (the IMAs multiply).",
              f"Effort distance for a 10 cm lift = {imaT:.2f} x 10 = {trav:.1f} cm.",
              f"Ideal effort force = weight / IMA = 49 mN / {imaT:.2f} = {force_mn:.1f} mN. Work in = {force_mn / 1000:.4f} N x {trav / 100:.3f} m = {force_mn / 1000 * trav / 100 * 1000:.1f} mJ, the same as the work out.",
              "Whether a combined IMA of 0.40 satisfies rule 3.j.i is a question for the manual's wording and the Event Supervisor; this example only does the arithmetic."],
             kind="D.machine_chain", inputs={"parts": [[8, 10], [3, 6]], "d": None}, answer=imaT, rules=["3.j.i.1"])

    b.check(C.checkpoint(
        f"{SLUG}-c1", "Name the lever",
        "A lever class is decided by which of the three points lies in the middle: fulcrum in the middle is first-class, load in the middle is second-class, effort in the middle is third-class. Along a rigid bar the fulcrum is at 0 cm, the load is at 7 cm and the effort is at 15 cm, so the load lies between the fulcrum and the effort. Which class of lever is this?",
        "Second-class lever (the load is in the middle)", [("First-class lever (the fulcrum is in the middle)", "The fulcrum is at the end, not between the load and the effort."),
                               ("Third-class lever (the effort is in the middle)", "The effort is at the far end here; in a third-class lever the effort is the middle point."),
                               ("It cannot be classified until the load's weight is known", "Class depends only on the order of the fulcrum, load and effort.")],
        "The load (7 cm) is the middle point, between the fulcrum (0 cm) and the effort (15 cm).", "recall", rng,
        kind="D.lever_class", inputs={"fulcrum": 0, "load": 7, "effort": 15}, answer=2, rules=["3.j.i.2"]))
    b.check(numcp(f"{SLUG}-c2", "IMA of a lever",
                  "A lever has an effort arm of 6 cm and a load arm of 15 cm. What is its IMA?",
                  D.lever_ima(6, 15), [(15 / 6, "Inverted the ratio: IMA is effort over load, not load over effort."),
                                       (15 - 6, "Subtracted the arms instead of dividing them."),
                                       (15 + 6, "Added the arms instead of dividing them.")],
                  2, "", "IMA = effort arm / load arm = 6 / 15 = 0.40.", "recall", rng,
                  kind="D.lever_ima", inputs={"effort_arm": 6, "load_arm": 15}, rules=["3.j.i.1"]))
    b.check(numcp(f"{SLUG}-c3", "IMA of a combination",
                  "A lever with an effort arm of 9 cm and a load arm of 12 cm drives a movable pulley, used so that the load end of the rope moves 2 cm for each 1 cm the effort moves (IMA 1/2). What is the combined IMA?",
                  D.compound_ima(0.75, 0.5), [(0.75 + 0.5, "Added the two IMAs; they multiply."),
                                              (0.75 / 0.5, "Divided one IMA by the other."),
                                              ((0.75 + 0.5) / 2, "Averaged the two IMAs.")],
                  3, "", "Combined IMA = 0.75 x 0.5 = 0.375.", "application", rng,
                  kind="D.compound_ima", inputs={"parts": [[9, 12], [1, 2]]}, rules=["3.j.i.2"]))
    b.check(numcp(f"{SLUG}-c4", "Effort travel for a 10 cm lift",
                  "A combination has an IMA of 0.40, where IMA = effort distance / load distance, and it must raise the ball (the load) 10 cm. Ignoring friction, how far does the effort move?",
                  4.0, [(10 / 0.4, "Divided by the IMA; IMA is effort distance over load distance, so the effort moves IMA times the load distance."),
                        (10 - 0.4, "Subtracted the IMA from the lift."),
                        (10.0, "Assumed the effort moves as far as the load, which is IMA = 1.")],
                  1, "cm", "Effort distance = IMA x load distance = 0.40 x 10 = 4.0 cm.", "application", rng,
                  kind="D.effort_travel", inputs={"ima": 0.4, "lift_cm": 10}, rules=["3.j.i.1"]))
    b.check(numcp(f"{SLUG}-c5", "Balance with a counterweight",
                  "A massless bar is balanced on a fulcrum. A carrier and ball of 6.0 g hang 10 cm from the fulcrum on one side. A counterweight hangs on the other side, 4 cm from the fulcrum. What counterweight mass just balances the bar?",
                  15.0, [(6.0 * 4 / 10, "Put the arms the wrong way round."),
                         (6.0, "Assumed equal masses balance regardless of the arms."),
                         (60.0, "Used the load's torque as a mass without dividing by the counterweight's arm.")],
                  1, "g", "Torques match: m x 4 cm = 6.0 g x 10 cm, so m = 15.0 g (rule 3.j.ii allows counterweights).", "application", rng,
                  kind="D.counterweight", inputs={"load_g": 6.0, "load_arm_cm": 10.0, "cw_arm_cm": 4.0}, rules=["3.j.ii"]))
    ideal = 5.0 / 1000 * D.G * 0.10 * 1000
    real = ideal / 0.8
    b.check(numcp(f"{SLUG}-c6", "Real work in",
                  "Use g = 9.8 m/s^2. An Elevator lifts a 5.0 g ball 10 cm and is 80 percent efficient (it wastes 20 percent of the work put in). How much work must the effort supply?",
                  real, [(ideal, "Gave the ideal work; friction means more must go in."),
                         (ideal * 0.8, "Multiplied by 0.8 instead of dividing, which would make the work in smaller than the work out."),
                         (ideal / 0.4, "Divided by the IMA instead of the efficiency.")],
                  1, "mJ", f"Work out = {ideal:.1f} mJ; work in = {ideal:.2f} / 0.8 = {real:.2f} mJ, about {real:.1f} mJ.", "transfer", rng,
                  kind="D.work_in_real", inputs={"ball_g": 5.0, "lift_cm": 10, "efficiency": 0.8}, rules=["3.e"]))
    b.check(rulefacts.fact_checkpoint(f"{SLUG}-c7", "type2", rng, level="recall", heading="What Type 2 is made of"))
    b.summary([
        "Lever class comes from which of fulcrum, load and effort is in the middle: first-class (fulcrum), second-class (load), third-class (effort).",
        "IMA = effort distance / load distance. A first-class lever can be above or below 1; a second-class lever alone is always above 1.",
        "In a combination the IMAs multiply. Effort distance = IMA x load distance, and ideal work in = work out; real machines need more.",
        "Rule 3.j.i names the IMA of less than 1 but not how it is read or checked: confirm with the Event Supervisor before relying on either reading.",
    ], "Next: how the Elevators are designed, scored and timed.")
    return b.done()
