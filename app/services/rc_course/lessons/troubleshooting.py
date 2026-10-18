"""Unit 4, lesson 26: symptom, measurement, cause, fix."""
from __future__ import annotations

import math

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course import legality as L
from app.services.rc_course.lessons._h_f import distract

SLUG = "rc-troubleshooting"
SEQ = 26
TITLE = "Troubleshooting: From Symptom to Cause to Fix"
SUMMARY = ("Diagnose a stalled ball, a run that is too fast, a ball that leaves a curve, a failed loop, noisy Run Times and an "
           "Elevator that scores nothing, using a measurement and a number for each.")
RULES = ["3.j.i.1", "3.j.i.2", "5.f.cond", "3.k.vi", "4.j.iv", "4.j.i", "5.e.i"]
CONTESTED: list[dict] = [
    {"id": "C8", "statement": "Loop height is the vertical distance from the POI to the highest inside point (3.k.iii); for a loop that is not a circle it is not automatically 2R.",
     "why": "The minimum-height formula in this lesson is for a circular loop. A different shape needs its own analysis.",
     "reading_used": "Only circular loops are keyed; the lesson says so."},
    {"id": "C15", "statement": "Real rolling-resistance coefficients of materials.", "why": "The manual gives none.", "reading_used": "Every Crr is a hypothetical input."}]
K = D.K_SOLID
G = D.G
TARGET = 40


def _fig_runs(figs: C.Figures):
    fig, ax = figs.new(8.2, 5.0)
    segs = [(0.6, 0.05), (0.6, 0.04), (0.6, 0.03)]
    for crr, col, lab in [(0.0, C.C_GREY, "model, no resistance"), (0.02, C.C_BLUE, "model, Crr 0.02")]:
        t, v = 0.0, 0.0
        for s, tan in segs:
            a = G * math.sin(math.atan(tan)) / (1 + K) if crr == 0 else D.net_slope_accel(tan, crr, K)
            dt = D.slope_time(s, a, v)
            v += a * dt
            t += dt
        ax.axhline(t, color=col, ls="--", label=f"Predicted {t:.1f} s ({lab})")
    measured = [7.1, 7.4, 7.0, 7.6, 7.3, 7.2]
    ax.plot(range(1, 7), measured, "o", color=C.C_ORANGE, ms=8, label="Measured Run Times (example data)")
    ax.axhspan(TARGET, TARGET + 1, color=C.C_GREEN, alpha=0.3)
    ax.text(1, TARGET + 1.2, f"Target Time {TARGET} s", color=C.C_GREEN)
    ax.set_xlabel("Run number")
    ax.set_ylabel("Run Time (s)")
    ax.set_ylim(0, 48)
    ax.set_title("A track that is far too fast for its Target Time")
    ax.legend(frameon=False, fontsize=8.5, loc="center right")
    return figs.save(fig, "runs", alt="Chart of six measured Run Times near 7 seconds above two predicted lines near 3 and 4 seconds, with a Target Time band at 40 seconds. The track is about five to six times too fast for the target.",
                     label="Measured and predicted Run Times", note="Three 60 cm segments with slopes 0.05, 0.04 and 0.03; measured values are example data.", generator="D.slope_time over three segments with D.net_slope_accel")


MARGINS = [("Stall: slope vs Crr\n(0.015 vs 0.020)", (0.015 - 0.02) / 0.02), ("Loop: drop vs minimum\n(15.0 vs 16.7 cm)", (15.0 - 16.74) / 16.74),
           ("Curve: wall force vs needed\n(50 vs 64 mN)", (50 - 64) / 64), ("Elevator: lift vs 10 cm\n(8.5 cm)", (8.5 - 10) / 10), ("Loop: drop vs minimum\n(17.5 vs 16.7 cm)", (17.5 - 16.74) / 16.74)]


def _fig_margin(figs: C.Figures):
    fig, ax = figs.new(8.4, 5.0)
    vals = [100 * m for _, m in MARGINS]
    ax.barh(range(len(vals)), vals, color=[C.C_RED if v < 0 else C.C_GREEN for v in vals])
    ax.set_yticks(range(len(vals)))
    ax.set_yticklabels([n for n, _ in MARGINS], fontsize=9)
    ax.invert_yaxis()
    ax.axvline(0, color=C.C_INK, lw=1)
    for i, v in enumerate(vals):
        ax.text(v + (1 if v >= 0 else -1), i, f"{v:+.0f}%", va="center", ha="left" if v >= 0 else "right", fontsize=9)
    ax.set_xlabel("Margin over the limit (%); negative means the limit is missed")
    ax.set_xlim(-35, 15)
    ax.set_title("Diagnosis margins for five example faults")
    return figs.save(fig, "margins", alt="Horizontal bar chart of margins relative to a limit for five example faults: a stalled slope at minus 25 percent, a loop release at minus 10 percent, a curve wall at minus 22 percent, an Elevator lift at minus 15 percent, and a second loop release at plus 5 percent.",
                     label="Diagnosis margins", note="Each bar is (value - limit) / limit using the example numbers in the lesson.", generator="(value - limit) / limit for each example fault")


def build(figs: C.Figures) -> C.Lesson:
    b = C.LessonBuilder(SLUG, TITLE, 4, SEQ, SUMMARY, RULES, figs, minutes=24)
    rng = b.rng_for("x")
    b.opening("Fix it", "Measure first, then change one thing",
              "When a run goes wrong, guessing costs time. Each fault below has a symptom you can see, a measurement you can take, and a number that tells you whether the cause is the one you suspect. "
              "By the end you can run that check for six common faults, including a ball that stalls (rule 4.j.iv).", ["4.j.iv"])
    b.cards("Symptom, measurement, cause, fix", "Use the same four questions every time.", [
        ("Ball stalls (rule 4.j.iv)", "Measure the slope and compare it with the rolling resistance", "The ball accelerates only if tan(angle) is greater than Crr. If the slope is smaller, resistance wins. Fix: raise the slope or smooth the surface. Timing stops if the ball does not move within 3 seconds."),
        ("Run far too fast", "Measure the path length and Run Time", "Average speed = path length / time. The Target Time needs an average speed of path length / Target Time. Fix: lengthen the path, lower the slope or add resistance."),
        ("Ball leaves a curve", "Compute the sideways force needed", "A wall or bank must supply m v^2 / R. If the wall cannot, the ball leaves. Fix: slow the ball before the curve or widen the radius."),
        ("Loop fails (rule 3.k.vi)", "Compare the release drop with the minimum", "For a circular loop of center-path radius Rc and a solid sphere, the drop must be at least 2.7 Rc, ideally. Fix: start higher or shrink the loop. Losses mean the real minimum is higher."),
        ("Run Times scatter", "Compute the sample standard deviation", "A spread above the 1 s scoring step (5 points a second, rule 5.e.i) means the next change you test is hidden in noise. Fix repeatability first."),
        ("Elevator scores nothing (rules 3.j.i, 5.f)", "Measure the lift and watch the ball", "The lift must be at least 10 cm, and the ball must reach the top track and keep traveling. Fix the lift height or the hand-off to the track."),
    ], ["4.j.iv", "3.k.vi", "5.e.i", "3.j.i.1", "3.j.i.2", "5.f.cond"])
    b.cards("Honest limits of the numbers", "These checks use simple models with example inputs. A real track is rougher than any model.", [
        ("Models", "What do they give?", "A threshold to test against. Passing the check is not proof the device works; failing it is a strong hint."),
        ("Loop shape", "Which loops are covered?", "The 2.7 Rc minimum is for a circular loop. Other shapes need their own analysis."),
        ("Coefficients", "Where do Crr numbers come from?", "From your own tests. Every Crr here is an example."),
    ])
    f1, f2 = _fig_runs(figs), _fig_margin(figs)
    b.gallery("Compare data with the model", "The left chart shows a track that is far too fast. The right chart shows how far each example fault is from its limit.", [f1, f2], ["4.j.i"])

    tan, crr = 0.08, 0.02
    acc = 100 * D.net_slope_accel(tan, crr, K)
    b.worked("Worked example: will it accelerate?", "A track section has tan(angle) = 0.08, the ball is a solid sphere and the example rolling resistance coefficient is 0.02. What is the acceleration along the track?",
             [f"The slope 0.08 is greater than Crr 0.02, so the ball speeds up.", "a = g (sin(angle) - Crr cos(angle)) / (1 + k) = 9.8 x (0.0797 - 0.0199) / 1.4.", f"a = {acc / 100:.3f} m/s^2, which is {acc:.1f} cm/s^2."],
             kind="F.net_accel", inputs={"tan": tan, "crr": crr, "k": K}, answer=acc)

    # c1 stall
    ts, cs = 6 / 400, 0.02
    stalls = ts <= cs
    key = "It does not start to roll: the slope (0.015) is less than the rolling resistance coefficient (0.020)"
    b.check(C.checkpoint(f"{SLUG}-c1", "Stall or roll", "A solid ball is released from rest on a section of track that drops 6 mm over a horizontal run of 400 mm. In a simple model, rolling resistance is a force equal to Crr times the normal force from the track, and suppose Crr is 0.020 (an example value). Which statement is correct?",
        key if stalls else "It rolls", [("It rolls away slowly, because any downhill slope makes a ball released from rest accelerate", "Gravity along the slope must beat rolling resistance, which needs tan(angle) greater than Crr."),
                                       ("It stalls, because the ball is too light for the track", "Mass cancels out of the check; only the slope and Crr matter."),
                                       ("It rolls away, because the drop is positive and resistance only matters at high speed", "Rolling resistance acts at every speed.")],
        "tan(angle) = 6 / 400 = 0.015, which is less than Crr = 0.020, so the net force down the slope is not positive and a ball released from rest does not move (it stalls).", "application", rng, kind="F.stall", inputs={"drop_mm": 6, "run_mm": 400, "crr": cs}, answer="stalls", rules=["4.j.iv"]))
    fmt = lambda v: f"{v:.1f} cm/s^2"
    b.check(C.numeric_checkpoint(f"{SLUG}-c2", "Acceleration with resistance", "A solid ball (k = 0.4, so 1 + k = 1.4) rolls down a section with tan(angle) = 0.08 and an example rolling resistance coefficient of 0.02 (resisting force = Crr times the normal force) and rolls without slipping. Using g = 9.8 m/s^2, what is its acceleration along the track?",
        acc, [(100 * G * math.sin(math.atan(tan)) / 1.4, "That leaves out rolling resistance."), (100 * G * (math.sin(math.atan(tan)) - crr * math.cos(math.atan(tan))), "That leaves out the energy that goes into rotation."),
              (100 * G * (math.sin(math.atan(tan)) - crr * math.cos(math.atan(tan))) * 1.4, "Rotation divides the acceleration by 1.4; it does not multiply.")], fmt,
        "a = g (sin - Crr cos) / (1 + k) = 9.8 x 0.0598 / 1.4 = 0.419 m/s^2 = 41.9 cm/s^2.", "application", rng, kind="F.net_accel", inputs={"tan": tan, "crr": crr, "k": K}))
    Lp, T = 240.0, 45
    req = Lp / T
    b.check(C.numeric_checkpoint(f"{SLUG}-c3", "Speed the target needs", "A track's path is 240 cm long and the Target Time is 45 s. The last run took 8.0 s. What average speed does the Target Time require?",
        req, [(Lp / 8.0, "That is the speed of the last run, not the speed the target needs."), (Lp / (2 * T), "Twice the Target Time is only when timing ends (rule 4.j.ii); the target is the goal."), (T / Lp, "That is time divided by length, the reverse of speed.")],
        lambda v: f"{v:.1f} cm/s", "Required average speed = 240 cm / 45 s = 5.3 cm/s. The last run averaged 30.0 cm/s, almost six times too fast.", "application", rng, kind="F.required_speed", inputs={"path_cm": Lp, "target_s": T}, rules=["4.j.ii"]))
    m, R_, Fw = 0.008, 0.18, 0.05
    vmax = 100 * math.sqrt(Fw * R_ / m)
    b.check(C.numeric_checkpoint(f"{SLUG}-c4", "Curve speed limit", "A ball of mass 8 g rounds a curve of radius 18 cm. Suppose the wall can supply at most 50 mN of sideways force (an example value). The force needed is m v^2 / R. What is the highest speed at which the ball stays on the curve?",
        vmax, [(100 * Fw * R_ / m, "The square root was left out."), (100 * math.sqrt(Fw * R_ * m), "Mass divides in m v^2 / R, so it must divide when solving."), (100 * math.sqrt(Fw / (m * R_)), "Radius multiplies in v^2 = F R / m.")],
        lambda v: f"{v:.1f} cm/s", "F = m v^2 / R, so v = sqrt(F R / m) = sqrt(0.05 x 0.18 / 0.008) = 1.06 m/s = 106.1 cm/s.", "application", rng, kind="F.curve_speed_limit", inputs={"mass_kg": m, "radius_m": R_, "force_n": Fw}))
    Rin, r = 7.0, 0.8
    Rc = Rin - r
    Hmin = 100 * D.loop_min_drop(Rc / 100, K)
    drop = 15.0
    short = Hmin - drop
    b.check(C.numeric_checkpoint(f"{SLUG}-c5", "How much higher", "A circular loop has an inner radius of 7.0 cm and the solid ball has radius 0.8 cm and rolls without slipping (k = 2/5), so its center travels on a circle of radius 6.2 cm. The ball's center is released 15.0 cm above where the ball's center is when the ball is at the loop bottom. Ideal energy conservation says it needs a drop of 2.7 times the center-path radius. How much higher must it start to stay on the loop?",
        short, [(2.7 * Rin - drop, "The ball's center moves on a radius 0.8 cm smaller than the track surface."), (2.5 * Rc - drop, "That is the sliding-ball value; rolling adds rotational energy."), (Hmin, "That is the minimum drop itself, not how much higher than 15.0 cm it must be.")],
        lambda v: f"{v:.1f} cm", "Minimum drop = 2.7 x 6.2 = 16.7 cm. Shortfall = 16.7 - 15.0 = 1.7 cm. Real losses mean the true shortfall is larger; this is the least possible.", "application", rng, kind="F.loop_shortfall",
        inputs={"R_cm": Rin, "r_cm": r, "drop_cm": drop, "k": K}, rules=["3.k.vi"]))
    runs = [42.6, 42.2, 42.4, 42.8, 42.0]
    mean = sum(runs) / 5
    sd = D.sample_sd(runs)
    if abs(sd - 1.0) < 0.2 or abs(abs(mean - TARGET) - 1.0) < 0.2:
        raise D.Refuse("symptom data near a heuristic threshold")
    lab = {"i": "Inconsistent runs: fix repeatability first", "o": "Consistent but off target: re-tune the knob", "t": "On target: leave the setting alone", "s": "Stalling: the ball is not finishing"}
    sym = "i" if sd > 1.0 else ("o" if abs(mean - TARGET) >= 1.0 else "t")
    b.check(C.checkpoint(f"{SLUG}-c6", "Which symptom", "The Target Time is 40 s and five finishing runs took 42.6, 42.2, 42.4, 42.8 and 42.0 s. Use this rule of thumb: if the sample standard deviation is above 1.0 s, call the runs inconsistent; otherwise, if the mean is at least 1.0 s from the Target Time, call them consistent but off target; otherwise on target. Which description fits?",
        lab[sym], [(lab[k], "That does not match the data under the stated rule of thumb.") for k in "iots" if k != sym][:3], f"Mean {mean:.2f} s. Squared deviations from the mean: 0.04, 0.04, 0.00, 0.16, 0.16, which sum to 0.40; divided by 4 and square-rooted, the sample standard deviation is {sd:.2f} s. The spread is under 1.0 s but the mean is {mean - TARGET:.1f} s from the target.", "transfer", rng,
        kind="F.symptom", inputs={"runs": runs, "target_s": TARGET}, answer=sym))
    data = [44.2, 45.9, 43.1, 46.0, 44.8]
    sdd = D.sample_sd(data)
    pop = math.sqrt(sum((x - sum(data) / 5) ** 2 for x in data) / 5)
    b.check(C.numeric_checkpoint(f"{SLUG}-c7", "Noise against the scoring step", "Five Run Times are 44.2, 45.9, 43.1, 46.0 and 44.8 s. What is the sample standard deviation (divide by n - 1)? Compare it with the 1 s scoring step of rule 5.e.i.",
        sdd, [(pop, "That divides by n instead of n - 1."), (max(data) - min(data), "That is the range, not the standard deviation."), (sum(abs(x - sum(data) / 5) for x in data) / 5, "That is the mean absolute deviation.")],
        lambda v: f"{v:.2f} s", f"Mean 44.80 s. Sum of squared deviations 5.90, divided by 4 = 1.475, square root = {sdd:.2f} s. That is larger than one scoring step, worth 5 points a second.", "application", rng, kind="F.sd", inputs={"runs": data}, rules=["5.e.i"]))
    e = {"labeled": True, "lift_cm": 8.5, "ball_continues": True}
    ok, why = L.elevator_counts(e)
    texts = {"3.j.i": "The lift is only 8.5 cm, but rule 3.j.i needs at least 10 cm"}
    b.check(C.checkpoint(f"{SLUG}-c8", "Why no Elevator points", "An Elevator is labeled, lifts the ball vertically 8.5 cm, and the ball then continues on the track. It scores nothing. What is the reason?",
        texts[why[0]], [("It has a counterweight, and counterweights are not allowed", "Rule 3.j.ii says counterweights are allowed in the operation of the Elevator."),
                        ("It is a Type 1 Elevator, and only Type 2 earns points", "Both types can earn 50 points, each once."), ("The ball continued on the track, which voids the Elevator points", "Rule 5.f requires the ball to continue traveling on the track.")],
        "Rules 3.j.i.1 and 3.j.i.2 need a lift of at least 10 cm.", "application", rng, kind="F.elevator_counts", inputs=e, answer=why[0], rules=["3.j.i.1", "3.j.i.2", "5.f.cond"]))
    b.summary(["Stall: the ball accelerates only if tan(angle) is greater than Crr.", "Too fast: compare path length / Target Time with the speed you measure.",
               "A curve needs sideways force m v^2 / R from the wall. A circular loop needs a drop of about 2.7 times the center-path radius, at least.",
               "Noise above the 1 s scoring step hides your changes. An Elevator needs a 10 cm lift and a ball that keeps traveling."], "Next: competition day.")
    return b.done()
