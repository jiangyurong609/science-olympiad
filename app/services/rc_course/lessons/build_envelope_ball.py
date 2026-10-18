"""Unit 1, lesson 7: the size envelope, the ball, the pencil release and the Start and Finish Lines."""
from __future__ import annotations

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course import rulefacts as RF
from app.services.rc_course import rules as R
from app.services.rc_course.lessons import _h_b as H

SLUG = "rc-build-envelope-and-ball"
SEQ = 7
TITLE = "The Size Envelope, the Ball and the Start and Finish Lines"
SUMMARY = ("The 30.0 x 80.0 x 60.0 cm envelope, what the ball must be, how the pencil releases it, and why the "
           "Start and Finish Lines are fixed after impound, with a measured-margin check of a real design.")
RULES = ["3.b", "3.c", "3.d", "3.f", "3.g", "4.e", "4.g", "4.l", "2.b"]
CONTESTED = [
    {"id": "C10", "statement": "Whether the final position of an Elevator counts toward the height measured after the run.",
     "why": "Rule 4.l says height is measured at the conclusion of each scorable run and 3.b limits the device at all times; "
            "the manual does not say how a moving part is treated.",
     "reading_used": "The lesson tells students to keep every part, in every position it can reach, inside the envelope, and to ask the Event Supervisor."},
    {"id": "C13", "statement": "The manual gives only a minimum ball diameter (1 cm); no maximum ball size or mass is stated.",
     "why": "Rule 3.c states only 'at least 1 cm' and 'remain visible'.",
     "reading_used": "The lesson states the minimum and visibility only."},
]

DIMS = ("height", "width", "length")


def _fig_views(figs: C.Figures, h_t, w_t, l_t):
    plt = C.plt()
    fig, axes = plt.subplots(1, 3, figsize=(11.5, 4.4))
    H, W, Lg = h_t / 10, w_t / 10, l_t / 10
    views = [("Top view", Lg, W, 80.0, 30.0, "length (cm)", "width (cm)", f"{Lg:g} x {W:g}"),
             ("Side view", Lg, H, 80.0, 60.0, "length (cm)", "height (cm)", f"{Lg:g} x {H:g}"),
             ("Front view", W, H, 30.0, 60.0, "width (cm)", "height (cm)", f"{W:g} x {H:g}")]
    for ax, (name, a, b, la, lb, xl, yl, txt) in zip(axes, views):
        ax.add_patch(plt.Rectangle((0, 0), la, lb, fill=False, ls="--", ec=C.C_ORANGE, lw=1.8))
        ax.add_patch(plt.Rectangle((0, 0), a, b, fc=C.C_BLUE, alpha=0.35, ec=C.C_BLUE, lw=1.5))
        ax.set_xlim(-3, la + 4)
        ax.set_ylim(-4, lb + 4)
        ax.set_aspect("equal")
        ax.set_xlabel(xl)
        ax.set_ylabel(yl)
        ax.text(a / 2, b / 2, f"device\n{txt} cm", ha="center", va="center", fontsize=8.5, color=C.C_INK)
        ax.set_title(f"{name}\nroom left: {xl.split(' ')[0]} {la - a:.1f} cm, {yl.split(' ')[0]} {lb - b:.1f} cm", fontsize=10)
    fig.suptitle("A device inside the rule 3.b envelope (dashed orange)", fontweight="bold")
    fig.tight_layout()
    return figs.save(fig, "views", alt=("Three scaled outlines of one device, top, side and front, each drawn inside the dashed 30.0 by 80.0 by 60.0 centimeter "
                                        "envelope with the leftover margin in each direction labeled in centimeters."),
                     label="Three views of a device inside the envelope", note="Dashed orange is the limit; blue is the device; green numbers are the margins in cm.",
                     generator="margins computed from the device's tenths-of-a-cm dimensions")


def _fig_table(figs: C.Figures, devices):
    plt = C.plt()
    fig, ax = plt.subplots(figsize=(9.2, 3.4))
    ax.axis("off")
    labels = ["Device", "Height\n/ limit (cm)", "Width\n/ limit (cm)", "Length\n/ limit (cm)", "Height\nmargin (cm)", "Width\nmargin (cm)", "Length\nmargin (cm)"]
    full = []
    full_colors = []
    for name, (h, w, l) in devices:
        m = H.margins_t(h, w, l)
        full.append([name, f"{h/10:.1f} / 60.0", f"{w/10:.1f} / 30.0", f"{l/10:.1f} / 80.0"] + [f"{x/10:.1f}" for x in m])
        full_colors.append(["white"] * 4 + [("#f4c7c3" if x < 0 else "#cfe8d4") for x in m])
    tab = ax.table(cellText=full, colLabels=labels, cellColours=full_colors, loc="center", cellLoc="center")
    tab.auto_set_font_size(False)
    tab.set_fontsize(8.5)
    tab.scale(1, 2.6)
    ax.set_title("Margins to the rule 3.b limits (red = over the limit)")
    return figs.save(fig, "margins", alt=("Table of three devices with their height, width and length in centimeters beside the limits of 60, 30 and 80, and the margin in each "
                                          "direction; green cells have room left and a red cell marks a dimension over the limit."),
                     label="Margins for three devices", note="A negative margin means the device is over the rule 3.b limit in that direction.",
                     generator="margin = limit - measured, in tenths of a cm")


def build(figs: C.Figures) -> C.Lesson:
    b = C.LessonBuilder(SLUG, TITLE, 1, SEQ, SUMMARY, RULES, figs, minutes=20)
    rng = b.rng_for("x")
    b.opening("Build rules", "Will it fit, will it start, will it be allowed?",
              "Before any point is scored, the device has to be legal. Rule 3.b puts a box around it, rule 3.c says what the ball must be, "
              "rule 3.d says how the ball is let go, and rules 3.f and 3.g say where the Start and Finish Lines are and that they stay put. "
              "By the end you can measure your margin to the box, audit a design for one of these rules, and say which rule a description breaks.",
              ["3.b", "3.c", "3.d", "3.f", "3.g"])
    b.cards("The box and the ball",
            "These two rules are checked with a ruler and a look. Each one has a number or a plain word you can test.", [
                ("Envelope (rule 3.b)", "How big may it be?",
                 "At all times during the competition the device, not counting the ball, must be no larger than 30.0 cm wide x 80.0 cm long x 60.0 cm high, sitting flat. "
                 "The words at all times mean every part has to stay inside the box, not just at impound."),
                ("Height after the run (rule 4.l)", "When is height measured?",
                 "The height is measured at the conclusion of each scorable run. The manual does not say how a part that moves, such as an Elevator, is treated. "
                 "Our advice, not a rule: keep every part, in every position it can reach, inside the box, and ask the Event Supervisor."),
                ("Ball size (rule 3.c)", "What must the ball be?",
                 "The ball must be at least 1 cm in diameter and must remain visible at all times. The manual gives no maximum size or mass."),
                ("Extra balls (rules 2.b, 4.e)", "May I bring spares?",
                 "You may bring and impound more than one ball, but only one is used in a given run (rule 2.b). Swapping the ball before a run is one of the adjustments rule 4.e lists."),
            ], ["3.b", "4.l", "3.c", "2.b", "4.e"])
    b.steps("From pencil to Finish Line", [
                ("1. Lines are labeled", "There must be exactly one clearly labeled Start Line and one clearly labeled Finish Line, each running perpendicular to the direction the ball travels, designated before the Target Time is released (rule 3.f)."),
                ("2. Lines stay put", "The relative positions of the Start Line and Finish Line must not change after impound (rule 3.g). During the 8 minutes you may adjust other things but not the lines (rule 4.e)."),
                ("3. Pencil on the Start Line", "Before a scorable run you place the Event Supervisor's #2 pencil on the Start Line, with the ball completely behind the line (rule 4.g)."),
                ("4. Held by the pencil", "The pencil holds the ball in the ready-to-run position and is held only in the participant's hand (rule 3.d)."),
                ("5. Released by removal", "The ball is released when the participant removes the pencil from the track (rule 3.d)."),
            ], body="The rules describe one run in order. Here is the part about the ball and the lines.", rules=["3.f", "3.g", "4.e", "4.g", "3.d"])
    # worked example
    h_t, w_t, l_t = D.to_tenths("55.3"), D.to_tenths("27.4"), D.to_tenths("76.8")
    m = H.margins_t(h_t, w_t, l_t)
    f1 = _fig_views(figs, h_t, w_t, l_t)
    f2 = _fig_table(figs, [("Device A", (h_t, w_t, l_t)), ("Device B", (D.to_tenths("59.6"), D.to_tenths("29.8"), D.to_tenths("79.5"))),
                           ("Device C", (D.to_tenths("58.0"), D.to_tenths("31.2"), D.to_tenths("74.0")))])
    b.gallery("Margins to the envelope", "Look at how much room each direction has. A margin is the limit minus the measurement.", [f1, f2], ["3.b"])
    b.worked("Worked example: how much room is left?",
             f"Device A sits flat and measures {D.fmt_tenths(h_t)} cm high, {D.fmt_tenths(w_t)} cm wide and {D.fmt_tenths(l_t)} cm long. How much room does it have in each direction under rule 3.b?",
             ["Rule 3.b allows 60.0 cm high, 30.0 cm wide and 80.0 cm long.",
              f"Height margin: 60.0 - {D.fmt_tenths(h_t)} = {D.fmt_tenths(m[0])} cm.",
              f"Width margin: 30.0 - {D.fmt_tenths(w_t)} = {D.fmt_tenths(m[1])} cm.",
              f"Length margin: 80.0 - {D.fmt_tenths(l_t)} = {D.fmt_tenths(m[2])} cm.",
              f"The tightest direction is width, with {D.fmt_tenths(min(m))} cm of room. Any part that sticks out more than that breaks rule 3.b."],
             kind="B.margins", inputs={"h_t": h_t, "w_t": w_t, "l_t": l_t}, answer=m, rules=["3.b"])

    # checkpoints
    b.check(RF.fact_checkpoint(f"{SLUG}-c1", "envelope", rng, heading="The box"))
    b.check(RF.fact_checkpoint(f"{SLUG}-c2", "ball_diameter", rng, heading="The ball"))
    base = {"h_cm": 55.0, "w_cm": 27.0, "l_cm": 76.0}
    b.check(H.violation_cp(f"{SLUG}-c3", "Audit: the long device",
                           "A team measures its device sitting flat: 55.0 cm high, 27.0 cm wide and 82.5 cm long. Everything else about it is fine.",
                           {**base, "l_cm": 82.5}, rng))
    b.check(H.violation_cp(f"{SLUG}-c4", "Audit: the lines",
                           "A track has one labeled Start Line. It splits into two branches, and each branch ends at its own labeled Finish Line.",
                           {**base, "finish_lines": 2}, rng))
    b.check(H.violation_cp(f"{SLUG}-c5", "Audit: after impound",
                           "After impound, a team slides its Finish Line 6 cm closer to the Start Line so the run will be shorter.",
                           {**base, "lines_moved_after_impound": True}, rng))
    cp6 = H.violation_cp(f"{SLUG}-c6", "Audit: the small ball",
                         "A team plans to run a steel ball that is 0.8 cm in diameter because it is easy to hide behind a post.",
                         {**base, "ball_diameter_cm": 0.8}, rng)
    cp6["explanation"] = ("Rule 3.c requires the ball to be at least 1 cm in diameter and to remain visible at all times; "
                          "a 0.8 cm ball is under the minimum, and hiding it behind a post would also break the visibility requirement.")
    b.check(cp6)
    ht, wt, lt = D.to_tenths("54.6"), D.to_tenths("27.9"), D.to_tenths("78.3")
    mm = H.margins_t(ht, wt, lt)
    key = min(mm) / 10
    wrong = [(max(mm) / 10, "That is the biggest margin; the question asks for the tightest direction."),
             (sum(mm) / 10, "Margins in different directions are not added; each direction is its own limit."),
             (mm[1] / 10, "That is the width margin, but another direction has less room.")]
    b.check(C.numeric_checkpoint(
        f"{SLUG}-c7", "Tightest margin",
        f"A device sitting flat measures {D.fmt_tenths(ht)} cm high, {D.fmt_tenths(wt)} cm wide and {D.fmt_tenths(lt)} cm long. Using the rule 3.b limits, what is its smallest margin?",
        key, wrong, H.cmfmt, f"Margins: height {D.fmt_tenths(mm[0])}, width {D.fmt_tenths(mm[1])}, length {D.fmt_tenths(mm[2])} cm. The smallest is {H.cmfmt(key)}.",
        "application", rng, kind="B.min_margin", inputs={"h_t": ht, "w_t": wt, "l_t": lt}, rules=["3.b"]))
    b.check(RF.fact_checkpoint(f"{SLUG}-c8", "pencil", rng, heading="The pencil"))
    b.summary([
        "At all times the device, not counting the ball, fits in 30.0 cm wide x 80.0 cm long x 60.0 cm high (rule 3.b). Measure your margin in all three directions.",
        "The ball is at least 1 cm across and always visible (rule 3.c). No maximum size is given, so do not claim one.",
        "The Event Supervisor's pencil holds the ball and is held only in your hand; pulling it away releases the ball (rules 3.d, 4.g).",
        "One labeled Start Line, one labeled Finish Line, perpendicular to travel, and neither moves after impound (rules 3.f, 3.g, 4.e).",
    ], "Next: what may and may not push the ball.")
    return b.done()
