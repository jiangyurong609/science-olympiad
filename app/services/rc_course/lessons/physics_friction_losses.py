"""Unit 2, lesson 3: friction, rolling resistance and the energy that never reaches the finish (rule 3.e)."""
from __future__ import annotations

import math

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course.lessons._h_c import num_cp

SLUG = "rc-physics-friction-losses"
SEQ = 12
TITLE = "Counting the Losses: Friction, Rolling Resistance and Efficiency"
SUMMARY = ("Rolling resistance as a force Crr x weight, the energy it removes, the speed and stopping distance it "
           "predicts, and how a team can measure Crr from a roll-out test.")
RULES = ["3.e", "3.a"]
CONTESTED = [{"id": "C15", "statement": "Real values of rolling-resistance coefficients of materials.",
              "why": "The course gives no measured Crr for any real ball or track material; the right value depends on the actual surfaces and must be measured by the team.",
              "reading_used": "Every Crr in this lesson is hypothetical, and the lesson teaches how to measure it from a roll-out test."}]
K = D.K_SOLID


def _fig_speed(figs):
    fig, ax = figs.new(8.0, 5.2)
    L, rise, crr = 1.2, 0.06, 0.01
    xs = [i * L / 120 for i in range(0, 121)]
    ideal = [math.sqrt(2 * D.G * rise * x / L / (1 + K)) for x in xs]
    real = [math.sqrt(max(0.0, 2 * D.G * (rise * x / L - crr * x) / (1 + K))) for x in xs]
    ax.plot([x * 100 for x in xs], ideal, color=C.C_GREY, ls="--", lw=2.2, label="No losses")
    ax.plot([x * 100 for x in xs], real, color=C.C_BLUE, lw=2.2, label="Crr = 0.01 (hypothetical)")
    ax.set_xlabel("Distance along the track (cm)")
    ax.set_ylabel("Speed of a solid ball (m/s)")
    ax.set_title("Rolling resistance steals a little at every centimeter")
    ax.legend(loc="lower right", fontsize=9)
    return figs.save(fig, "speed", alt=f"Graph of the speed of a solid ball against distance along a 120 centimeter track that drops 6 centimeters: without losses the speed reaches {ideal[-1]:.2f} meters per second, and with a hypothetical rolling-resistance coefficient of 0.01 it reaches {real[-1]:.2f} meters per second.",
                     label="Speed along a track with and without rolling resistance", note="Hypothetical Crr = 0.01, a gentle slope so cos(theta) is about 1. The real Crr of a ball and track must be measured.",
                     generator="energy balance (1+k)/2 v^2 = g (rise x/L - Crr x)")


def _fig_energy(figs):
    fig, ax = figs.new(8.0, 5.2)
    h, s, crr = 0.30, 1.0, 0.01
    loss = crr * s / h
    rest = 1.0 - loss
    trans = rest / (1 + K)
    rot = rest * K / (1 + K)
    bars = [("Stored at the start", [1.0, 0, 0, 0]), ("At the bottom", [0, trans, rot, loss])]
    cols = [C.C_BLUE, C.C_GREEN, C.C_ORANGE, C.C_RED]
    labels = ["Potential energy", "Forward motion", "Spin", "Lost to rolling resistance"]
    used = set()
    for xi, (name, vals) in enumerate(bars):
        bottom = 0
        for v, c, lab in zip(vals, cols, labels):
            if v:
                ax.bar(xi, v * 100, bottom=bottom * 100, color=c, label=lab if lab not in used else None, width=0.55)
                used.add(lab)
                if v < 0.06:
                    ax.text(xi + 0.3, (bottom + v / 2) * 100, f"{v * 100:.1f}% lost", ha="left", va="center", color=C.C_RED, fontsize=10)
                else:
                    ax.text(xi, (bottom + v / 2) * 100, f"{v * 100:.1f}%", ha="center", va="center", color="white", fontsize=10)
                bottom += v
    ax.set_xticks([0, 1], [b[0] for b in bars])
    ax.set_ylabel("Share of the starting energy (percent)")
    ax.set_title("A 30 cm drop over 1.00 m of track")
    ax.legend(loc="upper center", ncol=2, fontsize=9)
    ax.set_xlim(-0.5, 1.9)
    ax.set_ylim(0, 145)
    return figs.save(fig, "energy", alt=f"Stacked bar chart: at the start 100 percent of the energy is potential; at the bottom of a 30 centimeter drop over 1 meter of track with a hypothetical rolling-resistance coefficient of 0.01, {loss * 100:.1f} percent is lost, {trans * 100:.1f} percent is forward motion and {rot * 100:.1f} percent is spin.",
                     label="Where the starting energy ends up", note="Hypothetical Crr = 0.01 and k = 0.4. Forward motion and spin split what is left in the ratio 1 to k.",
                     generator="PE share = 1; loss = Crr s / h; remainder split 1 : k")


def build(figs):
    b = C.LessonBuilder(SLUG, TITLE, 2, SEQ, SUMMARY, RULES, figs, minutes=22)
    b.opening("Physics", "The ideal speed is an upper bound",
              "Rule 3.e leaves the ball only its own stored energy. Friction and other losses can only take that energy away, never add to it. "
              "This lesson gives one simple model of the loss, rolling resistance, so you can predict how much slower a real run is than the ideal one, "
              "and shows how to measure the loss with a roll-out test on your own track.", ["3.e"])
    b.cards("Sliding friction and rolling resistance",
            "Both are forces that turn mechanical energy into heat. They act in different ways.", [
                ("Sliding friction", "A ball dragged along the track", "If a ball skids instead of rolling, the surfaces rub and the force depends on the normal force. A ball that skids loses much more energy and does not behave like the model of the last lesson."),
                ("Rolling resistance", "A ball rolling as it should", "A rolling ball still slows because the ball or the track deforms a little at the contact and some energy leaves as heat. A common model says the resisting force is Crr x N, where N is the normal force and Crr is a coefficient with no unit."),
                ("What a team can know", "Hypothetical numbers here", "The value of Crr depends on the actual ball and track surfaces. This lesson uses hypothetical values such as 0.01 so you can practice the arithmetic. Your own track's value must be measured."),
                ("Where the energy goes", "Heat, sound, small deformation", "Rule 3.e forbids adding energy, so every loss is permanent. The energy that is lost does not come back as speed later on the track."),
            ], ["3.e"])
    b.steps("The rolling-resistance model, step by step",
            [("1. Energy removed", "On a gentle slope the normal force is about the ball's weight m g, so the energy lost over a path of length s is Crr m g s."),
             ("2. Speed with a loss", "m g h - Crr m g s = 1/2 (1 + k) m v^2, so v = sqrt(2 g (h - Crr s) / (1 + k)). It is positive only if h > Crr s."),
             ("3. Deceleration on level track", "With no drop, the loss alone slows the ball: a = Crr g / (1 + k). Starting at speed v it stops after d = (1 + k) v^2 / (2 Crr g)."),
             ("4. Does the ball keep going?", "On a slope the gravity component g sin(theta) must beat the resisting Crr g cos(theta). So the ball only keeps moving if tan(theta) is greater than Crr."),
             ("5. Efficiency", "Efficiency in energy is (measured speed / ideal speed)^2. A ball at 90 percent of the ideal speed kept 81 percent of the energy it could have.")],
            "Rules 3.e and 3.a: gravity is the only source, so the loss decides how much time the ball can fill.", ["3.e", "3.a"])
    f1, f2 = _fig_speed(figs), _fig_energy(figs)
    b.gallery("A loss curve and an energy budget", "Compare the two speed curves, then read the energy budget for the whole drop.", [f1, f2], ["3.e"])

    h, s, crr = 30, 100, 0.01
    v = math.sqrt(2 * D.G * (0.30 - crr * 1.0) / (1 + K))
    b.worked("Worked example: speed at the bottom with a loss",
             "Under rule 3.e the only energy is the drop. A solid ball (k = 0.4) rolls down a gentle track that drops 30 cm over a path of 100 cm. Suppose Crr = 0.01 (hypothetical). What is its speed at the bottom, and what share of the energy was lost?",
             ["Energy lost per unit weight: Crr x s = 0.01 x 1.00 m = 0.010 m, which is like losing 1.0 cm of drop.",
              "Usable drop: 0.30 - 0.010 = 0.290 m.",
              f"v = sqrt(2 x 9.8 x 0.290 / 1.4) = {v:.2f} m/s.",
              f"Without loss it would be {D.v_drop(0.30, K):.2f} m/s. Share of the energy lost = 0.010 / 0.30 = {0.01 / 0.3 * 100:.1f} percent."],
             kind="C.v_loss", inputs={"h_cm": h, "s_cm": s, "crr": crr, "k": K}, answer=v, rules=["3.e"])

    def c1():
        h_, s_, crr_ = 25, 150, 0.008
        key = math.sqrt(2 * D.G * (h_ / 100 - crr_ * s_ / 100) / (1 + K))
        ideal = D.v_drop(h_ / 100, K)
        wr = [(ideal, "Ignored the loss."),
              (math.sqrt(2 * D.G * (h_ / 100 - crr_ * s_ / 100)), "Applied the loss but forgot the spin factor (1 + k)."),
              (ideal - crr_ * s_ / 100, "Subtracted the energy lost in meters from the speed in m/s; the loss comes out of the height, before the square root."),
              (math.sqrt(2 * D.G * (h_ / 100 - crr_) / (1 + K)), "Used the loss over 1 cm of path instead of the path length given.")]
        return num_cp(b, f"{SLUG}-c1", "Speed with a loss", f"A solid ball is released from rest, rolls without slipping and has k = I/(m r^2) = 0.4, down a gentle track that drops {h_} cm over a path of {s_} cm. Suppose Crr = {crr_} (hypothetical). Use g = 9.8 m/s^2 and cos(theta) = 1. What is its speed at the bottom?",
                      key, wr, 2, "m/s", f"Usable drop = {h_ / 100} - {crr_} x {s_ / 100} = {h_ / 100 - crr_ * s_ / 100:.3f} m. v = sqrt(2 x 9.8 x usable drop / 1.4) = {key:.2f} m/s.", "application", "C.v_loss", {"h_cm": h_, "s_cm": s_, "crr": crr_, "k": K}, ["3.e"])

    def c2():
        h_, s_, crr_ = 40, 250, 0.012
        key = crr_ * s_ / h_ * 100
        wr = [(crr_ * s_ / h_, "Left the ratio as a fraction instead of converting it to a percent."),
              (100 - key, "That is the share that is left, not the share lost."),
              (crr_ * 100, "Used Crr alone as the percent lost; it must be multiplied by path and divided by drop.")]
        return num_cp(b, f"{SLUG}-c2", "Share of energy lost", f"Suppose Crr = {crr_} (hypothetical). A ball drops {h_} cm in total over a gentle, shallow path of {s_} cm, so the normal force is approximately the ball's weight m g and the resisting force is Crr m g. What percent of its starting energy is lost to rolling resistance?",
                      key, wr, 1, "percent", f"Energy lost / energy stored = Crr m g s / (m g h) = {crr_} x {s_} / {h_} = {key / 100:.3f}, which is {key:.1f} percent.", "application", "C.loss_frac", {"h_cm": h_, "s_cm": s_, "crr": crr_}, ["3.e"])

    def c3():
        v_, crr_ = 0.60, 0.012
        key = (1 + K) * v_ * v_ / (2 * crr_ * D.G) * 100
        wr = [(v_ * v_ / (2 * crr_ * D.G) * 100, "Left out the spin factor (1 + k): the spin also has to be stopped."),
              ((1 + K) * v_ / (2 * crr_ * D.G) * 100, "Did not square the speed."),
              ((1 + K) * v_ * v_ / (crr_ * D.G) * 100, "Dropped the 1/2 in the energy.")]
        return num_cp(b, f"{SLUG}-c3", "Stopping on level track", f"A solid ball (rolling without slipping, k = I/(m r^2) = 0.4) rolls onto a level track at {v_} m/s. Suppose Crr = {crr_} (hypothetical). Use g = 9.8 m/s^2. How far does it roll before it stops?",
                      key, wr, 0, "cm", f"d = (1 + k) v^2 / (2 Crr g) = 1.4 x {v_}^2 / (2 x {crr_} x 9.8) = {key / 100:.2f} m = {key:.0f} cm.", "application", "C.stop_dist", {"v": v_, "crr": crr_, "k": K}, ["3.e"])

    def c4():
        crr_, run = 0.012, 800
        key = crr_ * run
        wr = [(crr_ * run * (1 + K), "Multiplied by (1 + k): the spin does not change the resisting force on the ball."),
              (crr_ * run / 10, "Off by a factor of ten when converting."),
              (run / crr_ / 100, "Divided instead of multiplied: tan(theta) = rise / run, so rise = Crr x run.")]
        return num_cp(b, f"{SLUG}-c4", "Smallest slope that keeps it moving", f"Suppose Crr = {crr_} (hypothetical). A straight section of track is {run} mm long in the horizontal direction. What is the smallest rise, in mm, at which a rolling ball released from rest at the raised end can just roll downhill and keep moving instead of stalling? (Give the threshold; any larger rise also works but is not the smallest.) (For a gentle slope, tan(theta) is rise / run.)",
                      key, wr, 1, "mm", f"The ball keeps moving only if tan(theta) > Crr, so rise > {crr_} x {run} = {key:.1f} mm.", "transfer", "C.min_slope", {"crr": crr_, "run_mm": run}, ["3.e"])

    def c5():
        h_, v_m = 30, 1.80
        ideal = D.v_drop(h_ / 100, K)
        key = (v_m / ideal) ** 2 * 100
        wr = [(v_m / ideal * 100, "That is the speed ratio; efficiency in energy is the square of it."),
              (100 - key, "That is the share lost, not the share kept."),
              (v_m / D.G * 100, "Used a formula with no physical meaning here.")]
        return num_cp(b, f"{SLUG}-c5", "Efficiency from a measurement", f"A solid ball is released from rest, rolls without slipping and has k = I/(m r^2) = 0.4, from a point 30 cm above the bottom. Its measured speed at the bottom is {v_m} m/s. Use g = 9.8 m/s^2. What percent of the energy that could have been in motion is it keeping?",
                      key, wr, 1, "percent", f"Ideal speed = {ideal:.3f} m/s. Energy goes as speed squared: ({v_m} / {ideal:.3f})^2 = {key / 100:.3f}, or {key:.1f} percent.", "transfer", "C.efficiency", {"h_cm": h_, "k": K, "v_meas": v_m}, ["3.e"])

    def c6():
        v_, d_ = 0.60, 2.4
        key = (1 + K) * v_ * v_ / (2 * D.G * d_)
        wr = [(v_ * v_ / (2 * D.G * d_), "Left out (1 + k): the stopping distance includes the spin energy."),
              ((1 + K) * v_ * v_ / (D.G * d_), "Dropped the 1/2."),
              ((1 + K) * v_ / (2 * D.G * d_), "Did not square the speed.")]
        return num_cp(b, f"{SLUG}-c6", "Measuring Crr", f"In a roll-out test a solid ball (rolling without slipping, k = I/(m r^2) = 0.4) leaves a ramp at {v_} m/s and rolls {d_} m along level track before it stops. Use g = 9.8 m/s^2. What Crr does this give? (Use Crr = (1 + k) v^2 / (2 g d).)",
                      key, wr, 4, "", f"Crr = 1.4 x {v_}^2 / (2 x 9.8 x {d_}) = {key:.4f}. A team can repeat the test for each candidate ball and track surface and pick on measured numbers.", "transfer", "C.crr_rollout", {"v": v_, "d_m": d_, "k": K}, ["3.e", "3.a"])

    for f in (c1, c2, c3, c4, c5, c6):
        b.check(f())
    b.summary([
        "Rolling resistance removes energy Crr m g s over a path s. The model needs a Crr measured on your own ball and track; values in this course are hypothetical.",
        "Speed with a loss: v = sqrt(2 g (h - Crr s) / (1 + k)). On level track a ball starting at v stops after (1 + k) v^2 / (2 Crr g).",
        "A slope keeps the ball moving only if tan(theta) is greater than Crr.",
        "Energy efficiency = (measured speed / ideal speed)^2. Rule 3.e means no energy lost is ever recovered, so measure the loss rather than guess it.",
    ], "Next: slopes, times and why a long path is needed.")
    return b.done()
