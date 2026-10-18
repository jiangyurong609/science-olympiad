"""Unit 4, lesson 25: the finish and the stopping mechanism (rules 3.h, 4.j.i, 3.f, 5.d)."""
from __future__ import annotations

import math

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course import rulefacts
from app.services.rc_course.lessons._h_f import distract

SLUG = "rc-build-stop-and-finish"
SEQ = 25
TITLE = "The Finish and the Stop"
SUMMARY = ("What 'completely crosses the Finish Line' means for the clock, and how to stop the ball safely with a ramp or a "
           "friction patch without paying more Size Score than you need.")
RULES = ["3.h", "4.j.i", "3.f", "5.d", "6.g"]
CONTESTED: list[dict] = [
    {"id": "C15", "statement": "Real rolling-resistance coefficients of materials used in a stopping patch.",
     "why": "The manual gives none and values depend on the materials and ball. Every Crr in this lesson is a hypothetical input.",
     "reading_used": "Crr values are labeled 'suppose' and never presented as measured."}]
K = D.K_SOLID
G = D.G
V0, CRR, THETA = 0.45, 0.04, 10.0


def ramp_height_cm(v, k=K):
    return 100 * v * v * (1 + k) / (2 * G)


def friction_cm(v, crr, k=K):
    return 100 * D.stop_distance(v, crr, k)


def ramp_base_cm(v, theta_deg, k=K):
    return ramp_height_cm(v, k) / math.tan(math.radians(theta_deg))


def _fig_speed(figs: C.Figures):
    fig, ax = figs.new(8.2, 5.0)
    a_f = D.rolling_decel(CRR, K)
    s_f = friction_cm(V0, CRR)
    xs = [s_f * i / 200 for i in range(201)]
    ax.plot(xs, [100 * math.sqrt(max(0.0, V0 ** 2 - 2 * a_f * x / 100)) for x in xs], color=C.C_ORANGE, lw=2.2, label=f"Friction patch (Crr {CRR}): stops in {s_f:.1f} cm")
    a_r = G * math.sin(math.radians(THETA)) / (1 + K)
    s_r = 100 * V0 ** 2 / (2 * a_r)
    xr = [s_r * i / 200 for i in range(201)]
    ax.plot(xr, [100 * math.sqrt(max(0.0, V0 ** 2 - 2 * a_r * x / 100)) for x in xr], color=C.C_BLUE, lw=2.2, label=f"{THETA:g} degree ramp: stops after {s_r:.1f} cm of ramp")
    ax.set_xlabel("Distance traveled after the Finish Line (cm)")
    ax.set_ylabel("Ball speed (cm/s)")
    ax.set_title("Two ways to stop a ball arriving at 45 cm/s")
    ax.legend(frameon=False, fontsize=9)
    ax.set_ylim(0, 50)
    return figs.save(fig, "stop-speed", alt="Line chart of ball speed in centimeters per second against distance after the Finish Line for two stopping designs. A friction patch slows the ball to zero in about 36 centimeters, and a 10 degree ramp stops it in about 8 centimeters.",
                     label="Speed through two stops", note="Solid sphere arriving at 0.45 m/s; Crr 0.04 is a hypothetical value.", generator="v = sqrt(v0^2 - 2 a s) with a from the friction patch and the ramp")


def _fig_cost(figs: C.Figures):
    fig, ax = figs.new(7.0, 4.4)
    costs = [friction_cm(V0, CRR), ramp_base_cm(V0, THETA)]
    bars = ax.bar(["Friction patch", f"{THETA:g} degree ramp"], costs, color=[C.C_ORANGE, C.C_BLUE], width=0.5)
    for rect, v in zip(bars, costs):
        ax.text(rect.get_x() + rect.get_width() / 2, v + 0.8, f"{v:.1f} points", ha="center")
    ax.set_ylabel("Size Score cost (points, 1 per cm of added length)")
    ax.set_title("What each stop adds to the device length")
    ax.set_ylim(0, 44)
    return figs.save(fig, "stop-cost", alt="Bar chart of the Size Score cost of two stopping designs if each adds its length to the device: about 36.2 points for a friction patch and about 8.2 points for a 10 degree ramp.",
                     label="Size Score cost of two stops", note="Assumes the stop adds to the length dimension, 1 point per centimeter (rule 5.d).", generator="stop length in cm = points")


def build(figs: C.Figures) -> C.Lesson:
    b = C.LessonBuilder(SLUG, TITLE, 4, SEQ, SUMMARY, RULES, figs, minutes=20)
    rng = b.rng_for("x")
    b.opening("Finish", "The run is not over when the front of the ball arrives",
              "Rule 3.h says the device must include a mechanism that safely stops the ball after it crosses the Finish Line. "
              "Rule 4.j.i ends the clock only when the ball completely crosses that line. By the end you can compute the extra time that clearing the line adds, size a stop with energy, "
              "and compare two stops by the Size Score they cost.", ["3.h", "4.j.i"])
    b.cards("What the rules say about the finish",
            "Three short rules shape the end of the track.", [
                ("The line (rule 3.f)", "What is the Finish Line?", "Exactly one clearly labeled Finish Line, running perpendicular to the direction the ball travels."),
                ("The clock (rule 4.j.i)", "When does it stop?", "Timing ends when the ball completely crosses the Finish Line. The front edge crosses first, and the ball is across only when its back edge clears the line, one ball diameter later."),
                ("The stop (rule 3.h)", "What must be there?", "A mechanism that safely stops the ball after the Finish Line. The manual does not say what kind."),
                ("The price (rule 5.d)", "What does it cost?", "Any length the stop adds to the device costs 1 point per centimeter, if that dimension is the one that sets your size."),
            ], ["3.f", "4.j.i", "3.h", "5.d"])
    b.cards("Two ways to remove the ball's energy",
            "A ball with speed v has kinetic energy that includes rotation: (1/2) m v^2 (1 + k), where k is 0.4 for a solid sphere. The stop must take all of it. Energy methods give the size of each stop.", [
                ("Rising ramp", "Turn motion into height", "The ball stops momentarily at height h = v^2 (1 + k) / (2 g). A steeper ramp is shorter in length but must be built stiffly."),
                ("Friction patch", "Turn motion into heat", "On a level patch with rolling resistance coefficient Crr the stopping distance is v^2 (1 + k) / (2 Crr g). Crr values are not given by the manual; treat any number as an example."),
                ("Design risks to test", "What can go wrong?", "A ball that rolls back across the line, or off the device, is a risk to test for. Rule 3.h asks for a safe stop and says no more than that."),
            ], ["3.h"])
    f1, f2 = _fig_speed(figs), _fig_cost(figs)
    b.gallery("Compare the two stops", "The left chart follows the ball's speed through each stop. The right chart prices the two stops in Size Score.", [f1, f2], ["3.h", "5.d"])

    d, v = 1.6, 12.0
    dt = d / v
    b.worked("Worked example: the extra time to clear the line",
             "A ball of diameter 1.6 cm crosses the Finish Line at 12 cm/s. How much later does the clock stop than when the front edge reaches the line?",
             ["Timing ends when the ball completely crosses the line (rule 4.j.i), so the back edge must travel one diameter, 1.6 cm, past the line.", f"Time = distance / speed = 1.6 cm / 12 cm/s = {dt:.3f} s.",
              "At a slow finish speed this matters more: at 3 cm/s the same ball adds " + f"{d / 3:.2f} s, about {int(d / 3 * 5)} points' worth of tuning error at 5 points a second.",
              "Tune your Run Time by watching the whole ball cross the line, not the front edge."], kind="F.finish_delay", inputs={"diameter_cm": d, "speed_cm_s": v}, answer=dt, rules=["4.j.i"])
    sf = friction_cm(V0, CRR)
    b.worked("Worked example: a friction patch",
             "Suppose a solid ball arrives at 0.45 m/s and the patch has Crr = 0.04. How far does it roll on the patch before stopping?",
             ["Energy removed per meter = Crr x m x g, and the ball carries (1/2) m v^2 (1 + 0.4).", f"Distance = v^2 (1 + k) / (2 Crr g) = 0.45^2 x 1.4 / (2 x 0.04 x 9.8) = {sf / 100:.3f} m.",
              f"That is {sf:.1f} cm of patch. If the patch lengthens the device, it costs {sf:.1f} points of Size Score (rule 5.d)."],
             kind="F.stop_distance", inputs={"v_m_s": V0, "crr": CRR, "k": K}, answer=sf, rules=["5.d", "3.h"])

    b.check(C.numeric_checkpoint(f"{SLUG}-c1", "Clearing the line", "A ball of diameter 1.6 cm crosses the Finish Line at 12 cm/s. The clock stops when the ball completely crosses the line. How long after the front edge reaches the line does the clock stop?",
        dt, [(v / d, "That is speed divided by diameter, the reverse of time = distance / speed."), ((d / 2) / v, "Only the radius is covered if the center is used as the mark; rule 4.j.i says completely crosses."), (d * v, "That multiplies distance and speed.")],
        lambda x: f"{x:.2f} s", "Rule 4.j.i: the whole ball must cross, so the back edge travels one diameter. 1.6 cm / 12 cm/s = 0.13 s.", "application", rng, kind="F.finish_delay",
        inputs={"diameter_cm": d, "speed_cm_s": v}, rules=["4.j.i"]))
    v2 = 0.85
    h = ramp_height_cm(v2)
    fmtc = lambda x: f"{x:.1f} cm"
    b.check(C.numeric_checkpoint(f"{SLUG}-c2", "Ramp height", "A solid ball arrives at 0.85 m/s and rolls without slipping up a ramp, with no energy lost to friction or drag. Using g = 9.8 m/s^2, how high does it rise before it stops for an instant? (Rolling without slipping, a solid sphere's kinetic energy is (1/2) m v^2 x 1.4, k = 2/5, and all of it becomes height.)",
        h, [(100 * v2 ** 2 / (2 * G), "That leaves out the energy of rotation."), (100 * v2 ** 2 / (2 * G * 1.4), "The rotation factor divides instead of multiplies; rotation adds energy to remove."), (100 * v2 ** 2 * 1.4 / G, "That drops the factor of 2 from v^2 / (2 g).")],
        fmtc, "h = v^2 (1 + k) / (2 g) = 0.85^2 x 1.4 / 19.6 = 0.0516 m = 5.2 cm.", "application", rng, kind="F.ramp_height", inputs={"v_m_s": v2, "k": K}, rules=["3.h"]))
    b.check(C.numeric_checkpoint(f"{SLUG}-c3", "Friction stop", "Suppose a solid ball arrives at 0.45 m/s and rolls without slipping on a level friction patch whose rolling resistance coefficient is 0.04 (an example value), so the resisting force is 0.04 x m x g. Its kinetic energy is (1/2) m v^2 x 1.4. With g = 9.8 m/s^2, how far does it roll before stopping?",
        sf, [(100 * V0 ** 2 / (2 * CRR * G), "That ignores the energy in the ball's rotation."), (100 * V0 ** 2 * 1.4 / (CRR * G), "That drops the factor of 2."), (100 * V0 ** 2 / (2 * CRR * G * 1.4), "Rotation adds energy to be removed; it does not reduce the distance.")],
        fmtc, "d = v^2 (1 + k) / (2 Crr g) = 0.2025 x 1.4 / 0.784 = 0.362 m = 36.2 cm.", "application", rng, kind="F.stop_distance", inputs={"v_m_s": V0, "crr": CRR, "k": K}, rules=["3.h"]))
    sb = ramp_base_cm(V0, THETA)
    if abs(sf - sb) < 1.0:
        raise D.Refuse("stop costs tie")
    cheaper = "Design B, the ramp" if sb < sf else "Design A, the friction patch"
    other = "Design A, the friction patch" if sb < sf else "Design B, the ramp"
    b.check(C.checkpoint(f"{SLUG}-c4", "Which stop costs fewer points",
        "A solid ball rolling without slipping (k = 2/5, kinetic energy (1/2) m v^2 x 1.4) arrives at 0.45 m/s. Design A is a level friction patch with Crr 0.04 (an example value). Design A's resisting force is 0.04 x m x g. Design B is a 10 degree ramp, with no losses, and its length is the horizontal distance needed to climb the rise that stops the ball. Each adds only to the device length, at 1 point per centimeter (rule 5.d). Which design costs fewer Size Score points?",
        cheaper, [(other, "Its added length is larger, so it costs more points."), ("They cost the same, because both stop the same ball", "Both remove the same energy, but over very different lengths."), ("Neither costs points, because timing has ended at the Finish Line", "Rule 5.d measures the whole device, including anything past the Finish Line.")],
        f"The ball must climb h = v^2 (1 + k) / (2 g) = {ramp_height_cm(V0):.1f} cm. At 10 degrees the horizontal length is h / tan(10) = {sb:.1f} cm (along the surface {ramp_height_cm(V0) / math.sin(math.radians(THETA)):.1f} cm). Friction patch {sf:.1f} cm.", "transfer", rng, kind="F.cheaper_stop", inputs={"v_m_s": V0, "crr": CRR, "theta_deg": THETA, "k": K}, answer=cheaper, rules=["5.d", "3.h"]))
    v3, crr3, L3 = 0.60, 0.05, 45.0
    need = friction_cm(v3, crr3)
    wrongs = [(friction_cm(v3, crr3, 0.0), "no rotation"), (100 * v3 ** 2 / (2 * crr3 * G * 1.4), "inverted"), (100 * v3 ** 2 * 1.4 / (crr3 * G), "no 2")]

    def txt(x):
        return f"{'Yes' if x <= L3 else 'No'}: it needs {x:.1f} cm and the patch is {L3:.1f} cm"

    b.check(C.checkpoint(f"{SLUG}-c5", "Does it stop in time?", "A solid ball rolling without slipping (k = 2/5, kinetic energy (1/2) m v^2 x 1.4) arrives at 0.60 m/s at a level friction patch 45.0 cm long where the resisting force is 0.05 x m x g (Crr 0.05, an example value). Using g = 9.8 m/s^2, and with nothing else removing energy, compare the distance the ball needs to stop with the 45.0 cm patch. Does the ball stop on the patch?",
        txt(need), distract(txt(need), [(wrongs[0][0], "That leaves out the energy of rotation, so it underestimates the distance."), (wrongs[1][0], "Rotation adds energy to remove; it does not shorten the distance."),
                                         (wrongs[2][0], "That drops the factor of 2 in the stopping distance.")], txt),
        "d = v^2 (1 + k) / (2 Crr g) = 0.36 x 1.4 / 0.98 = 0.514 m = 51.4 cm, which is longer than the patch.", "transfer", rng, kind="F.stops_on_patch",
        inputs={"v_m_s": v3, "crr": crr3, "patch_cm": L3, "k": K}, answer=txt(need), rules=["3.h"]))
    b.check(rulefacts.fact_checkpoint(f"{SLUG}-c6", "stop", rng))
    b.summary(["The clock stops when the ball completely crosses the Finish Line (rule 4.j.i), one diameter after the front edge.", "A stop must safely stop the ball (rule 3.h). A ramp stops it at h = v^2 (1 + k) / (2 g); a friction patch needs v^2 (1 + k) / (2 Crr g).",
               "Every centimeter a stop adds to the device can cost a point of Size Score (rule 5.d).", "A ball that rolls back or off the device is a design risk to test, not a rule the manual states."], "Next: finding and fixing what goes wrong.")
    return b.done()
