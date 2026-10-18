"""Unit 2, lesson 15: how high the ball must start to get around a Loop (rules 3.k, 5.g)."""
from __future__ import annotations

import math

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course import rulefacts
from app.services.rc_course.lessons._h_d import numcp

SLUG = "rc-physics-loop-min-height"
SEQ = 15
TITLE = "Getting Around the Loop: Minimum Release Height"
SUMMARY = ("How high the ball must start, measured against the loop radius, so that it stays on the track at the "
           "top of a Loop (rule 3.k), and what a taller Loop costs.")
RULES = ["3.k", "3.k.ii", "3.k.iii", "3.k.vi", "5.g", "3.e", "6.b"]
CONTESTED = [
    {"id": "C8", "statement": "Loop height (POI to the highest inside point, rule 3.k.iii) is 2R only for a circular loop whose POI is at the bottom.",
     "why": "Rule 3.k allows any continuously concave section that appears to cross itself; the manual gives no shape.",
     "reading_used": "Every example here is a circular loop with the POI at the bottom; other shapes are only flagged."},
    {"id": "C9", "statement": "A spin factor k above 0.4 (for example from a ball riding two rails) is used as a hypothetical input.",
     "why": "The effective-rolling-radius model for two rails is not in the manual.",
     "reading_used": "k is always given in the stem; no claim about any real track."},
]


def _fig_loop(figs: C.Figures, R=10.0, r=0.8):
    pl = C.plt()
    from matplotlib.patches import Circle
    fig, ax = figs.new(7.4, 7.0)
    rc = R - r
    ax.add_patch(Circle((0, R), R, fill=False, ec=C.C_INK, lw=2.6))
    ax.add_patch(Circle((0, R), rc, fill=False, ec=C.C_BLUE, lw=1.4, ls="--"))
    ax.add_patch(Circle((0, r), r, fc=C.C_ORANGE, ec=C.C_INK))
    ax.plot([-R * 1.35, 0], [R * 0.55, 0], color=C.C_INK, lw=2.6)
    ax.plot([0, R * 1.35], [0, R * 0.55], color=C.C_INK, lw=2.6)
    ax.plot([0], [0], "o", color=C.C_RED, ms=8)
    ax.annotate("POI (where the track crosses itself)", (0, 0), xytext=(-R * 1.4, -2.6), color=C.C_RED,
                arrowprops={"arrowstyle": "->", "color": C.C_RED})
    ax.annotate("", (R * 1.15, 0), (R * 1.15, 2 * R), arrowprops={"arrowstyle": "<->", "color": C.C_GREEN, "lw": 1.8})
    ax.text(R * 1.2, R, f"Loop height\n2R = {2 * R:.0f} cm\n(POI to top)", color=C.C_GREEN, va="center")
    ax.plot([0, R * math.cos(math.radians(40))], [R, R + R * math.sin(math.radians(40))], color=C.C_GREY, lw=1.2)
    ax.text(R * 0.12, R + R * 0.34, f"R = {R:.1f} cm", color=C.C_GREY)
    ax.text(0, R * 0.52, f"ball path (center)\nRc = R - r = {rc:.1f} cm", color=C.C_BLUE, ha="center", fontsize=9)
    ax.text(2.2, -1.6, f"ball r = {r} cm", color=C.C_ORANGE, fontsize=9)
    ax.set_aspect("equal")
    ax.set_xlim(-R * 1.6, R * 2.2)
    ax.set_ylim(-4, 2 * R + 2.5)
    ax.set_xlabel("Horizontal position (cm)")
    ax.set_ylabel("Height above the POI (cm)")
    ax.set_title("A circular Loop drawn to scale (ball rides the inside)")
    return figs.save(fig, "loop", alt=(f"To-scale drawing of a circular loop of inside radius {R} cm with the POI at the bottom, a dashed circle for the path of the ball's center of radius {rc:.1f} cm, "
                                        f"a small ball of radius {r} cm at the bottom, and a green arrow showing the loop height of {2 * R:.0f} cm from the POI to the top."),
                     label="A circular Loop with its measurements", note="The loop height of rule 3.k.iii is 2R only because this loop is circular with the POI at the bottom.",
                     generator="matplotlib patches from R and r", data={"R": R, "r": r})


def _fig_height(figs: C.Figures, r=0.8):
    fig, ax = figs.new(8.0, 5.4)
    rcs = [3 + 0.25 * i for i in range(0, 37)]
    for k, col, lab in [(0.0, C.C_GREY, "k = 0 (slides, no spin)"), (0.4, C.C_BLUE, "k = 0.4 (solid sphere)"), (0.7, C.C_ORANGE, "k = 0.7 (hypothetical, more spin)")]:
        ax.plot(rcs, [D.loop_min_drop(x / 100, k) * 100 for x in rcs], color=col, lw=2.2, label=lab)
    ax.set_xlabel("Center-path radius Rc = R - r (cm)")
    ax.set_ylabel("Minimum release drop of the ball's center (cm)")
    ax.set_title("Minimum release drop grows in proportion to the loop radius")
    ax.legend(frameon=False, loc="upper left")
    ax.set_xlim(3, 12)
    ax.set_ylim(0, 40)
    return figs.save(fig, "min-drop", alt=("Three straight lines of minimum release drop against loop center-path radius from 3 to 12 centimeters, for spin factors k of 0, 0.4 and 0.7; "
                                            "the line for k = 0.4 reaches about 32 centimeters at 12 centimeters of radius."),
                     label="Minimum release drop against loop radius", note="Each line is H = Rc x (2 + (1 + k) / 2), measured from the ball's center at release to its center at the bottom of the loop.",
                     generator="derive.loop_min_drop for three k values")


def build(figs: C.Figures) -> C.Lesson:
    b = C.LessonBuilder(SLUG, TITLE, 2, SEQ, SUMMARY, RULES, figs, minutes=22)
    rng = b.rng_for("x")
    b.opening("Physics of the track", "How high must the ball start?",
              "A Loop earns 3 points for every whole centimeter of its height (rule 5.g), but only if the ball completes it and stays in contact with the track "
              "the whole way round (rule 3.k.vi). Ball and track have no motor and no spring (rule 3.e), so the only fuel is the height at release. "
              "By the end you can compute the least release height for a circular loop, test whether a given design clears it, and see why a taller Loop is not free.",
              ["5.g", "3.k.vi", "3.e"])
    b.cards("What the rules say about a Loop",
            "The manual describes the Loop in words. The physics below applies to the most common case, a circle ridden on the inside.", [
                ("A Loop (rule 3.k)", "What counts?", "A continuously concave section of track that appears to self-intersect at a Point of Intersection (POI). It begins and ends when the ball reaches the POI."),
                ("Not enclosed (rule 3.k.ii)", "Can the ball be trapped?", "The track must not be fully enclosed at any point in the Loop, so the Event Supervisor could easily remove the ball."),
                ("Loop height (rule 3.k.iii)", "What is measured?", "The vertical distance from the POI to the highest inside point of the Loop."),
                ("Contact (rule 3.k.vi)", "What must the ball do?", "Stay in contact with the track all the way round. At the highest point it must be completely unsupported from below, so it rides the inside of the loop."),
            ], ["3.k", "3.k.ii", "3.k.iii", "3.k.vi"])
    b.steps("Where the minimum release height comes from",
            body="Take a circular loop. The ball is small compared with the loop, so its center follows a circle of radius Rc = R - r, where R is the inside radius of the track and r is the ball radius. "
            "H is the drop of the ball's center from release to the bottom of the loop. Mass cancels in every step, so a heavier ball needs no more height.", steps=[
                ("1. Contact at the top", "At the top gravity points toward the center of the circle. The track pushes only if the ball needs more than gravity supplies. The limit is when the track pushes with zero force: m g = m v^2 / Rc, so v^2 = g Rc."),
                ("2. Energy from release to the top", "Release height gives m g H. At the top the center is 2 Rc higher and the ball moves and spins: m g H = m g (2 Rc) + (1/2)(1 + k) m v^2, where k = I / (m r^2) is the spin factor (0.4 for a solid sphere, 0 for a ball that only slides)."),
                ("3. Put the two together", "Replace v^2 by g Rc: H = 2 Rc + (1 + k) Rc / 2 = Rc (2 + (1 + k) / 2)."),
                ("4. The numbers", "Solid sphere (k = 0.4): H = 2.7 Rc. A ball that slid without spinning (k = 0) would need 2.5 Rc. More spin means more of the energy is locked in rotation, so the release must be higher."),
                ("5. What this leaves out", "Friction and rolling resistance take energy along the way (they come out of the potential energy of rule 6.b), so a real device needs more than H. By how much depends on the track, so find it by testing."),
            ], rules=["3.k.vi", "6.b"])
    f1 = _fig_loop(figs)
    f2 = _fig_height(figs)
    b.gallery("A Loop to scale, and the height it demands", "Read off R, Rc and the loop height first, then see how the minimum release drop climbs with radius for three spin factors.", [f1, f2], ["3.k.iii"])
    b.cards("Reading the result",
            "These are consequences of H = Rc (2 + (1 + k) / 2), read as rules of thumb about the model, not promises about a real track.", [
                ("Proportional to the radius", "Double Rc", "Doubling the center-path radius doubles the minimum drop. A loop twice as tall (for the same ball) needs about twice the release drop."),
                ("Not the loop height itself", "Loop height vs release", "A circular loop of inside radius R is 2R tall (rule 3.k.iii, circular loop with the POI at the bottom), but the ball's center must be released 2.7 x Rc above its bottom. For a small ball (Rc close to R) that is about 1.35 times the loop height, so the release is higher than the top of the loop."),
                ("Ball radius matters a little", "R vs Rc", "The ball's own radius shrinks Rc = R - r. Use Rc, not R, in the formula."),
                ("Points against height", "5.g trade-off", "Each whole centimeter of loop height is worth 3 points (rule 5.g), and the release drop is 2.7 x Rc, about 1.35 times the loop height for a small ball, so it grows in step with the loop: each extra centimeter of loop height needs about 1.35 extra centimeters of release height."),
            ], ["3.k.iii", "5.g"])
    R_, r_, k_ = 6.0, 0.8, 0.4
    rc = R_ - r_
    H = D.loop_min_drop(rc / 100, k_) * 100
    b.worked("Worked example: the least release for a small loop",
             f"A solid sphere (k = {k_}) of radius {r_} cm rides the inside of a circular Loop of inside radius R = {R_} cm. What is the least drop of the ball's center, and how many Loop points does the loop earn?",
             [f"Center-path radius: Rc = R - r = {R_} - {r_} = {rc:.1f} cm.",
              f"Minimum drop: H = Rc (2 + (1 + k) / 2) = {rc:.1f} x (2 + {(1 + k_) / 2:.2f}) = {H:.2f} cm.",
              f"The loop height is 2R = {2 * R_:.0f} cm (circular loop, POI at the bottom), so the Loop Score is 3 x {int(2 * R_)} = {D.loop_score(int(2 * R_ * 10))} points (rule 5.g).",
              f"The release has to be at least {H:.1f} cm above the bottom of the loop, which is {H / (2 * R_):.2f} times the loop height (2.7 x Rc; about 1.35 times for a very small ball, less here because the ball's radius makes Rc smaller than R)."],
             kind="D.loop_min_drop_Rr", inputs={"R_cm": R_, "r_cm": r_, "k": k_, "d": None}, answer=H, rules=["3.k.iii", "5.g"])

    # c1 H_min numeric
    R1, r1, k1 = 10.0, 0.8, 0.4
    rc1 = R1 - r1
    h1 = D.loop_min_drop(rc1 / 100, k1) * 100
    b.check(numcp(f"{SLUG}-c1", "Least release drop",
                  f"A solid sphere of radius {r1} cm is released from rest and rolls without slipping inside a circular Loop of inside radius {R1} cm (spin factor k = I / (m r^2) = 0.4). Ignore rolling resistance and air drag. What is the least drop of the ball's center, from its center at release down to its center at the bottom of the Loop, that keeps the ball in contact at the top?",
                  h1, [(R1 * 2.7, "Used the inside radius R instead of the center-path radius R - r."),
                       (D.loop_min_drop(rc1 / 100, 0.0) * 100, "Left out the energy in the ball's spin (k = 0)."),
                       (2 * R1, "Used only the loop height 2R; the ball also needs speed at the top."),
                       (rc1 * 2.0, "Used only the 2 Rc rise and forgot the speed needed at the top.")],
                  1, "cm", f"Rc = {rc1:.1f} cm; H = Rc x (2 + (1 + 0.4)/2) = 2.7 x {rc1:.1f} = {h1:.2f} cm.", "application", rng,
                  kind="D.loop_min_drop_Rr", inputs={"R_cm": R1, "r_cm": r1, "k": k1}, rules=["3.k.vi"]))

    # c2 will it complete (compare)
    R2, r2, k2, drop2 = 8.0, 0.6, 0.4, 20.8
    rc2 = R2 - r2
    hm = D.loop_min_drop(rc2 / 100, k2) * 100
    if abs(drop2 - hm) / hm < 0.03:
        raise D.Refuse("margin under 3 percent")
    wrongR = D.loop_min_drop(R2 / 100, k2) * 100
    wrong0 = D.loop_min_drop(rc2 / 100, 0.0) * 100
    wrong3 = 3.0 * R2

    def txt(verdict, need):
        return f"{verdict}: it needs a drop of about {need:.1f} cm and is released from {drop2:.1f} cm."
    ok = hm <= drop2
    b.check(C.checkpoint(
        f"{SLUG}-c2", "Does it get round?",
        f"A solid sphere of radius {r2} cm is released from rest and rolls without slipping inside a circular Loop of inside radius {R2:.0f} cm (spin factor k = I / (m r^2) = 0.4). Ignore rolling resistance and air drag. The ball's center starts {drop2:.1f} cm above its own position at the bottom of the Loop (a drop of {drop2:.1f} cm). Which statement is right?",
        txt("Yes" if ok else "No", hm),
        [(txt("Yes" if wrong0 <= drop2 else "No", wrong0), "Counted no energy in the spin (k = 0), so the minimum looks too small."),
         (txt("Yes" if wrongR <= drop2 else "No", wrongR), "Used R instead of R - r for the path of the ball's center."),
         (txt("Yes" if wrong3 <= drop2 else "No", wrong3), "Used a made-up 3R rule instead of the energy calculation.")],
        f"Rc = {rc2:.1f} cm, minimum drop {hm:.2f} cm; the release drop is {drop2:.1f} cm, which is {'above' if ok else 'below'} it.", "application", rng,
        kind="D.loop_completes", inputs={"R_cm": R2, "r_cm": r2, "k": k2, "drop_cm": drop2}, answer="yes" if ok else "no", rules=["3.k.vi"]))

    # c3 top speed
    drop3, rc3 = 0.30, 0.092
    vt = D.loop_top_speed(drop3, rc3, 0.4)
    b.check(numcp(f"{SLUG}-c3", "Speed at the top",
                  f"Use g = 9.8 m/s^2. A solid sphere is released from rest and rolls without slipping (spin factor k = I / (m r^2) = 0.4). Its center starts 30.0 cm above its own position at the bottom of a circular loop whose center-path radius is 9.2 cm. Ignoring rolling resistance and air drag, how fast is the ball moving at the top?",
                  vt, [(D.loop_top_speed(drop3, rc3, 0.0), "Ignored the spin (k = 0), so the speed comes out too large."),
                       (math.sqrt(2 * D.G * drop3 / 1.4), "Used the whole drop instead of subtracting the 2 Rc the ball has climbed."),
                       (math.sqrt(D.G * rc3), "Gave the least speed that keeps contact, not the speed this ball actually has.")],
                  2, "m/s", "v^2 = 2 g (H - 2 Rc) / (1 + k) = 2 x 9.8 x (0.300 - 0.184) / 1.4, so v is about 1.27 m/s.", "application", rng,
                  kind="D.loop_top_speed", inputs={"drop_m": drop3, "rc_m": rc3, "k": 0.4}, rules=["3.k.vi"]))

    # c4 scaling with Rc
    rc_a, rc_b = 4.0, 10.0
    ha = D.loop_min_drop(rc_a / 100, 0.4) * 100
    hb = D.loop_min_drop(rc_b / 100, 0.4) * 100
    b.check(numcp(f"{SLUG}-c4", "A bigger loop",
                  f"For a solid sphere (k = 0.4), a circular loop with center-path radius {rc_a:.1f} cm needs a release drop of at least {ha:.1f} cm. What is the least drop for a loop with center-path radius {rc_b:.1f} cm?",
                  hb, [(ha * (rc_b / rc_a) ** 2, "Squared the ratio of the radii; the minimum drop is proportional to the radius, not its square."),
                       (ha + (rc_b - rc_a), "Added the extra radius to the drop instead of scaling it."),
                       (2 * rc_b, "Used only the loop's rise of 2 Rc.")],
                  1, "cm", f"H is proportional to Rc: {ha:.1f} x ({rc_b:.0f}/{rc_a:.0f}) = {hb:.1f} cm.", "transfer", rng,
                  kind="D.loop_min_drop", inputs={"rc_cm": rc_b, "k": 0.4}, rules=["3.k.vi"]))

    # c5 compare two loops
    A = {"R": 10.0, "r": 0.8, "k": 0.4}
    B = {"R": 9.5, "r": 0.8, "k": 1.0}
    hA = D.loop_min_drop((A["R"] - A["r"]) / 100, A["k"]) * 100
    hB = D.loop_min_drop((B["R"] - B["r"]) / 100, B["k"]) * 100
    if abs(hA - hB) / min(hA, hB) < 0.03:
        raise D.Refuse("loops too close")
    key = "Loop B" if hB > hA else "Loop A"
    b.check(C.checkpoint(
        f"{SLUG}-c5", "Which needs the higher release?",
        "Each ball is released from rest and rolls without slipping, with rolling resistance and air drag ignored; k = I / (m r^2) is its spin factor. Two circular loops are ridden by balls of radius 0.8 cm. Loop A has inside radius 10.0 cm and the ball has spin factor k = 0.4. Loop B has inside radius 9.5 cm and the ball has spin factor k = 1.0 (a hypothetical ball with more of its mass far from its center). Which loop needs the higher release, ignoring friction?",
        key,
        [("Loop A" if key == "Loop B" else "Loop B", "Compared only the radii; the spin factor changes the multiplier on Rc."),
         ("Both need the same drop, because both are circular loops", "The minimum drop depends on both the radius and the spin factor."),
         ("It cannot be told without the mass of each ball", "Mass cancels out of the energy equation, so it does not matter.")],
        f"Loop A: Rc = 9.2 cm, H = 9.2 x 2.7 = {hA:.1f} cm. Loop B: Rc = 8.7 cm, H = 8.7 x 3.0 = {hB:.1f} cm.", "transfer", rng,
        kind="D.loop_compare", inputs={"A": A, "B": B}, answer=key, rules=["3.k.vi"]))
    b.check(rulefacts.fact_checkpoint(f"{SLUG}-c6", "loop_contact", rng, level="recall", heading="What the rule demands at the top"))
    b.summary([
        "A Loop earns 3 points per whole centimeter of height (rule 5.g), and only if the ball completes it in contact with the track (rule 3.k.vi).",
        "For a circular loop ridden on the inside, the ball's center needs a release drop of at least Rc (2 + (1 + k) / 2): 2.7 Rc for a solid sphere. Use Rc = R - r.",
        "Mass cancels, the minimum is proportional to the radius, and more spin (larger k) means a higher release.",
        "Friction raises the real requirement; the formula is a floor, and testing finds the true one. A loop that is not circular has a height that is not 2R.",
    ], "Next: the forces the track must provide as the ball goes round.")
    return b.done()
