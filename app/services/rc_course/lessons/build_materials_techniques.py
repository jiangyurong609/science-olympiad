"""Unit 4, lesson 24: measuring, leveling, joints and materials that obey the rules."""
from __future__ import annotations

import math

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course import legality as L
from app.services.rc_course.lessons._h_f import distract  # noqa: F401

SLUG = "rc-build-materials-techniques"
SEQ = 24
TITLE = "Building Well: Measuring, Leveling, Joints and Safe Materials"
SUMMARY = ("Turn ruler measurements into slopes, see how a 1 mm error changes the Run Time, judge joints by step height, "
           "and check material choices against the rules.")
RULES = ["3.c", "3.f", "3.i", "3.e.stored", "3.k.iv", "3.k.v", "6.g", "5.d", "4.e"]
CONTESTED: list[dict] = [
    {"id": "C15", "statement": "Real rolling-resistance and friction values of track materials.",
     "why": "The manual gives no material data and values depend on the exact material and ball; this lesson names no material as better and gives no measured coefficient.",
     "reading_used": "Materials are discussed only through ideas (smoothness, stiffness) and hypothetical numbers."}]

K = D.K_SOLID


def rise_time(rise_mm: float, length_cm: float = 40.0, k: float = K) -> float:
    return D.slope_time(length_cm / 100, D.accel_slope(rise_mm / 1000, length_cm / 100, k))


def _fig_time_error(figs: C.Figures):
    fig, ax = figs.new(8.2, 5.0)
    errs = [i / 20 for i in range(-20, 21)]
    for base, col in [(4.0, C.C_RED), (8.0, C.C_ORANGE), (16.0, C.C_BLUE)]:
        t0 = rise_time(base)
        ax.plot(errs, [rise_time(base + e) - t0 for e in errs], color=col, lw=2, label=f"Intended rise {base:g} mm (rolling time {t0:.1f} s)")
    ax.axhline(0, color=C.C_GREY, lw=0.8)
    ax.axhline(1, color=C.C_GREY, lw=0.8, ls=":")
    ax.axhline(-1, color=C.C_GREY, lw=0.8, ls=":")
    ax.set_xlabel("Error in the measured rise (mm)")
    ax.set_ylabel("Change in the time to roll 40 cm (s)")
    ax.set_title("A small error in a small rise is a large error in time")
    ax.legend(frameon=False, fontsize=8.5, loc="lower left")
    return figs.save(fig, "time-error", alt="Line chart of the change in rolling time over a 40 centimeter slope against the error in the measured rise from minus 1 to plus 1 millimeter, for intended rises of 4, 8 and 16 millimeters. The 4 millimeter line is steepest.",
                     label="Rise error against time error", note="Solid sphere rolling from rest; example slope model, no resistance.",
                     generator="D.slope_time(D.accel_slope(...)) for rises 3 to 17 mm")


def _fig_step(figs: C.Figures):
    fig, ax = figs.new(7.6, 4.8)
    xs = [i / 100 for i in range(0, 101)]
    ax.plot(xs, [math.degrees(math.acos(1 - x)) for x in xs], color=C.C_PURPLE, lw=2.2)
    for x in (0.1, 0.25, 0.5):
        y = math.degrees(math.acos(1 - x))
        ax.plot([x], [y], "o", color=C.C_ORANGE)
        ax.annotate(f"{y:.0f} deg", (x, y), xytext=(x + 0.03, y - 7))
    ax.set_xlabel("Step height / ball radius (s / r)")
    ax.set_ylabel("Angle from vertical to the contact point (degrees)")
    ax.set_title("A small step meets the ball at a steep angle")
    return figs.save(fig, "step-angle", alt="Curve of the contact angle in degrees against the ratio of a step height to the ball radius from 0 to 1. A step of one tenth of the radius gives about 26 degrees, and a step equal to the radius gives 90 degrees.",
                     label="Step height and contact angle", note="cos(angle) = 1 - s/r. At s = r the edge pushes straight back, like a wall.",
                     generator="acos(1 - s/r)")


def _design(name, **kw):
    return {"name": name, **kw}


SETS = [
    [_design("A clear plastic tube encloses part of the track", track_enclosed=True, enclosed_track_clear=True),
     _design("A magnet under the track slows the ball", magnets=True),
     _design("A smooth wooden ramp carries the ball"),
     _design("A rail track the same width as the ball")],
    [_design("A solid lid covers the middle of the track, so the ball cannot be seen there", ball_hidden=True),
     _design("A clear cover is added over the finish area", track_enclosed=True, enclosed_track_clear=True),
     _design("A felt patch slows the ball"),
     _design("Tape marks the Start Line and Finish Line")],
]
RULE_TEXT = {"3.i": "Rule 3.i: no magnets, electrical or electronic parts", "3.c": "Rule 3.c: the ball must remain visible at all times",
             "3.e.stored": "Rule 3.e: no stored energy such as springs or rubber bands", "6.g": "Rule 6.g: an enclosed track must be clear"}


def _strip(d):
    return {k: v for k, v in d.items() if k != "name"}


def build(figs: C.Figures) -> C.Lesson:
    b = C.LessonBuilder(SLUG, TITLE, 4, SEQ, SUMMARY, RULES, figs, minutes=22)
    rng = b.rng_for("x")
    b.opening("Building", "Why a millimeter matters",
              "The physics in this course is only as good as the track you build. A ruler, a level and a careful joint decide whether the ball behaves the way your numbers say. "
              "By the end you can turn ruler readings into a slope, estimate how a measuring error changes the Run Time, judge a joint by its step height, and check a material choice against rule 6.g and the other build rules.", ["6.g"])
    b.cards("Measure the slope, then trust it",
            "A slope is rise divided by run. A ruler gives both, and a track that is meant to be slow is a track with a very small rise.", [
                ("Slope", "How steep is it?", "Slope = rise / run. A 12 mm rise over a 400 mm run is 0.03, or 3%."),
                ("Angle", "How many degrees?", "Angle = arctan(rise / run). For slopes this gentle the angle in degrees is about 57 times the slope."),
                ("Leveling", "Why level at all?", "Rule 4.e lets you level the device before each run. A tilted table changes every slope you built."),
                ("Error grows on slow slopes", "Why does 1 mm matter?", "Time depends on the square root of 1 / rise. When the rise is small, a 1 mm error is a large share of it."),
            ], ["4.e"])
    b.cards("Joints, gaps and steps",
            "Where two pieces of track meet, a small step acts like a tiny wall. A ball of radius r meets a step of height s at an edge. The line from the ball's center to the edge makes an angle with the vertical, and cos(angle) = 1 - s/r.", [
                ("Small step", "s much smaller than r", "The angle is small and the ball rolls on with a slight bump."),
                ("Step equal to the radius", "s = r", "The angle is 90 degrees. The edge pushes straight back against the ball, like a wall."),
                ("Gap", "A crack between pieces", "A wide gap lets the ball dip. Keep joints tight and flat, and test each one by rolling the ball slowly over it."),
            ])
    b.cards("Materials: ideas, not recommendations",
            "The manual does not rank materials, and this course names none as best. Think in terms of what each idea does for your numbers, and check each choice against the rules.", [
                ("Smoothness", "What does it change?", "A smoother surface may lose less energy per centimeter. How much less must be measured on your own track."),
                ("Stiffness", "What does it change?", "A track that sags changes its slopes while the ball rolls. A stiff track keeps the slopes you measured."),
                ("Fasteners and supports", "What do they do?", "They hold the slopes in place and keep the device inside the 30.0 x 80.0 x 60.0 cm envelope of rule 3.b. Each extra centimeter of size costs 1 point (rule 5.d)."),
                ("Rules on materials", "What must always hold?", "Materials must not create a safety concern, and an enclosed track must be clear (rule 6.g). The ball must stay visible (rule 3.c). No magnets or electronics (rule 3.i). No springs or rubber bands (rule 3.e)."),
                ("Labels", "What must be labeled?", "Exactly one Start Line and one Finish Line (rule 3.f), and the loop height and POI (point of intersection, where the loop track crosses itself) where a Loop is claimed (rules 3.k.iv, 3.k.v)."),
            ], ["6.g", "3.c", "3.i", "3.e.stored", "3.f", "3.k.iv", "3.k.v", "5.d"])
    f1, f2 = _fig_time_error(figs), _fig_step(figs)
    b.gallery("How errors turn into time", "The first chart shows how far the rolling time moves when the rise is wrong. The second shows how a step meets the ball.", [f1, f2])

    t4, t5 = rise_time(4.0), rise_time(5.0)
    b.worked("Worked example: a 1 mm error",
             "A 40.0 cm track is meant to have a 4.0 mm rise (the vertical drop over the 40.0 cm of track) and the ball is a solid sphere released from rest. Suppose the rise is really 5.0 mm. How much shorter is the real rolling time, ignoring friction?",
             [f"Acceleration along the slope = g x (rise / length) / (1 + 0.4) = 9.8 x (4.0 / 400) / 1.4 = {D.accel_slope(0.004, 0.4, K):.4f} m/s^2.",
              f"Time = sqrt(2 x 0.40 / a) = {t4:.2f} s for the intended rise.",
              f"With a 5.0 mm rise the acceleration is {D.accel_slope(0.005, 0.4, K):.4f} m/s^2 and the time is {t5:.2f} s.",
              f"The 1 mm error moves the time by {t4 - t5:.2f} s. A full second is worth 5 points (rule 5.e), so a small slope error is worth real points."],
             kind="F.rise_time_error", inputs={"rise_mm": 4.0, "err_mm": 1.0, "length_cm": 40.0}, answer=t4 - t5, rules=["5.e.i"])

    f_pct = lambda v: f"{v:.1f}%"
    f_deg = lambda v: f"{v:.1f} degrees"
    f_s = lambda v: f"{v:.2f} s"
    ri, ru = 18, 600
    pctv = 100 * ri / ru
    b.check(C.numeric_checkpoint(f"{SLUG}-c1", "Slope from a ruler", f"A ruler shows a rise of {ri} mm over a horizontal run of {ru} mm. What is the slope as a percentage?",
        pctv, [(100 * ru / ri, "That is run divided by rise, the reverse of a slope."), (math.degrees(math.atan(ri / ru)), "That is the angle in degrees, not a percentage."), (ri / ru, "That is the slope as a decimal, not a percentage.")],
        f_pct, "Slope = rise / run = 18 / 600 = 0.030, which is 3.0%.", "recall", rng, kind="F.slope_pct", inputs={"rise_mm": ri, "run_mm": ru}))
    ri, ru = 120, 400
    ang = math.degrees(math.atan(ri / ru))
    b.check(C.numeric_checkpoint(f"{SLUG}-c2", "Angle of a steeper section", f"A steeper section of track rises {ri} mm over a horizontal run of {ru} mm. What angle does it make with the level?",
        ang, [(100 * ri / ru, "That is the slope as a percentage read as degrees."), (math.degrees(math.atan(ru / ri)), "That is the angle from the vertical, using run divided by rise."), (math.degrees(ri / ru), "Treating the ratio itself as an angle in radians is only close for very gentle slopes.")],
        f_deg, "Angle = arctan(120 / 400) = arctan(0.30) = 16.7 degrees.", "application", rng, kind="F.slope_angle", inputs={"rise_mm": ri, "run_mm": ru}))
    key = t4 - t5
    b.check(C.numeric_checkpoint(f"{SLUG}-c3", "Time error", "A solid ball rolls without slipping 40.0 cm from rest along a slope meant to have a 4.0 mm rise (the VERTICAL drop over the 40.0 cm of track length) with no resistance. The real rise is 5.0 mm. How much shorter is the real rolling time than the intended one?",
        key, [(5.0 / 4.0, "That is the ratio of the rises, not a time."), (math.sqrt(5.0 / 4.0) - 1, "That is a change in a ratio, not in seconds."), (t4 - t4 * 4.0 / 5.0, "Time does not scale as 1 / rise; it scales as the square root.")],
        f_s, f"Time = sqrt(2s / a) with a proportional to the rise. {t4:.2f} s for 4.0 mm and {t5:.2f} s for 5.0 mm, a difference of {key:.2f} s.", "application", rng, kind="F.rise_time_error",
        inputs={"rise_mm": 4.0, "err_mm": 1.0, "length_cm": 40.0}))
    d16 = rise_time(16.0) - rise_time(17.0)
    b.check(C.checkpoint(f"{SLUG}-c4", "Which error matters more",
        "Two 40.0 cm slopes for a solid ball that rolls without slipping from rest are each built with a rise 1.0 mm larger than intended (the rise is the VERTICAL drop over the 40.0 cm of track length, and there is no resistance). One was meant to have a 4.0 mm rise (built 5.0 mm) and the other a 16.0 mm rise (built 17.0 mm). Which has the larger error in rolling time?",
        "The 4.0 mm slope", [("The 16.0 mm slope", "A larger rise leaves a smaller share of error for the same 1 mm, so a smaller time error."),
                             ("Both the same, because both rises are 1.0 mm off", "The same 1 mm is a different share of each rise, so the times change by different amounts."),
                             ("Neither, because time depends only on the length", "Time depends on the acceleration, which depends on the rise.")],
        f"Errors in time: {t4 - t5:.2f} s for the 4.0 mm slope and {d16:.2f} s for the 16.0 mm slope.", "transfer", rng, kind="F.which_error",
        inputs={"rises_mm": [4.0, 16.0], "err_mm": 1.0, "length_cm": 40.0}, answer=0, rules=["4.e"]))
    s_, r_ = 0.3, 0.8
    phi = math.degrees(math.acos(1 - s_ / r_))
    b.check(C.numeric_checkpoint(f"{SLUG}-c5", "A step at a joint", "A ball of radius 0.80 cm meets a step of height 0.30 cm at a joint. The angle between the vertical and the line from the ball's center to the step edge follows cos(angle) = 1 - s/r. What is the angle?",
        phi, [(math.degrees(math.asin(s_ / r_)), "Sine of the angle is not s / r; the vertical distance from the center to the edge is r - s."), (math.degrees(math.acos(s_ / r_)), "That uses s / r instead of 1 - s / r."), (100 * s_ / r_, "That is the step as a percentage of the radius, not an angle.")],
        f_deg, "cos(angle) = 1 - 0.30 / 0.80 = 0.625, so the angle is 51.3 degrees.", "application", rng, kind="F.step_angle", inputs={"s_cm": s_, "r_cm": r_}))

    for n, designs in enumerate(SETS, start=1):
        bad = [d for d in designs if L.violations(_strip(d))]
        if len(bad) != 1:
            raise D.Refuse("need exactly one design that breaks a rule")
        b.check(C.checkpoint(f"{SLUG}-c{5 + n}", "Which choice breaks a rule",
            "A team lists four material or design choices. Which ONE breaks a rule of the 2027 event?", bad[0]["name"],
            [(d["name"], "This choice is allowed by the rules quoted in this lesson.") for d in designs if d is not bad[0]],
            "Rule check: " + ", ".join(RULE_TEXT.get(x, x) for x in L.violations(_strip(bad[0]))) + ".", "application" if n == 1 else "transfer", rng,
            kind="F.violations", inputs={"designs": designs}, answer=bad[0]["name"], rules=["6.g", "3.c", "3.i"]))
    rid = L.violations(_strip(SETS[0][1]))[0]
    others = [x for x in RULE_TEXT if x != rid][:3]
    b.check(C.checkpoint(f"{SLUG}-c8", "Which rule", "A team puts a magnet under the track to slow the ball. Which rule does that break?", RULE_TEXT[rid],
        [(RULE_TEXT[x], "That rule is about something else.") for x in others], "Rule 3.i: magnets, electrical and electronic devices may not be used for any part of the Roller Coaster.", "recall", rng,
        kind="F.violation_rule", inputs={"design": _strip(SETS[0][1])}, answer=rid, rules=["3.i"]))
    b.summary(["Slope = rise / run. Small rises are slow tracks, and on a slow track a 1 mm error can move the rolling time by a large fraction of a second.",
               "A joint step of height s meets a ball of radius r at an angle with cos(angle) = 1 - s/r. Keep steps small.",
               "Materials must be safe, an enclosed track must be clear, the ball must stay visible, and there are no magnets, electronics, springs or rubber bands (rules 6.g, 3.c, 3.i, 3.e).",
               "Label the Start Line, the Finish Line, and the loop height and POI (rules 3.f, 3.k.iv, 3.k.v)."], "Next: stopping the ball at the finish.")
    return b.done()
