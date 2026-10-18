"""Unit 2, lesson 16: forces on the ball in a Loop (rules 3.k.vi, 3.k.ii)."""
from __future__ import annotations

import math

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course.lessons._h_d import normal_g, numcp

SLUG = "rc-physics-forces-g"
SEQ = 16
TITLE = "Centripetal Force and G-Forces on the Ball"
SUMMARY = ("How hard the track pushes on the ball at each point of a circular Loop, why the bottom is loaded most and the top "
           "least, and how that links to the minimum release height (rule 3.k.vi).")
RULES = ["3.k.vi", "3.k.ii", "3.k.iii", "3.e", "3.k"]
CONTESTED = [
    {"id": "C8", "statement": "A circular loop with the POI at the bottom is assumed; a non-circular Loop has different forces.",
     "why": "Rule 3.k allows any continuously concave self-intersecting shape.",
     "reading_used": "All forces here are for a circle."},
    {"id": "C9", "statement": "The spin factor k is a stated input (0.4 for a solid sphere).",
     "why": "The model for a ball on two rails is not in the manual.",
     "reading_used": "k is given in every stem."},
]
RC, K = 0.092, 0.4


def _fig_angle(figs: C.Figures):
    fig, ax = figs.new(8.0, 5.4)
    hmin = D.loop_min_drop(RC, K)
    angs = [a / 2 for a in range(0, 361)]
    for mult, col in [(1.1, C.C_ORANGE), (1.5, C.C_BLUE), (2.0, C.C_GREEN)]:
        H = mult * hmin
        ax.plot(angs, [normal_g(H, RC, K, a) for a in angs], color=col, lw=2.2, label=f"release drop {H * 100:.1f} cm ({mult} x minimum)")
    ax.axhline(0, color=C.C_RED, ls="--", lw=1.4)
    ax.text(3, 0.15, "below this line the ball would leave the track", color=C.C_RED, fontsize=9)
    ax.set_xlabel("Angle from the bottom of the loop (degrees)")
    ax.set_ylabel("Track force / ball weight (N / m g)")
    ax.set_title("Track force on a solid sphere around a loop (Rc = 9.2 cm)")
    ax.set_xlim(0, 180)
    ax.set_xticks([0, 45, 90, 135, 180])
    ax.legend(frameon=False, loc="upper right")
    return figs.save(fig, "around", alt=("Three curves of track force divided by ball weight against angle from the bottom of a loop, from 0 to 180 degrees, for release drops of 1.1, 1.5 and 2.0 times the minimum; "
                                          "every curve falls steadily from its highest value at the bottom to its lowest value at the top, and the red dashed line at zero marks losing contact."),
                     label="Track force around the loop", note="Computed angle by angle from energy conservation with k = 0.4. The lowest curve stays just above zero at the top.",
                     generator="N/(m g) = 2 (H/Rc - (1 - cos a))/(1 + k) + cos a")


def _fig_bottom(figs: C.Figures):
    fig, ax = figs.new(8.0, 5.0)
    hmin = D.loop_min_drop(RC, K)
    hs = [hmin + 0.002 * i for i in range(0, 80)]
    ax.plot([h * 100 for h in hs], [D.bottom_g(h, RC, K) for h in hs], color=C.C_BLUE, lw=2.4)
    ax.plot([hmin * 100], [D.bottom_g(hmin, RC, K)], "o", color=C.C_RED)
    ax.annotate(f"least release that clears the top\n({hmin * 100:.1f} cm): {D.bottom_g(hmin, RC, K):.1f} x weight at the bottom",
                (hmin * 100, D.bottom_g(hmin, RC, K)), xytext=(hmin * 100 + 3, D.bottom_g(hmin, RC, K) + 2.2),
                arrowprops={"arrowstyle": "->", "color": C.C_INK}, fontsize=9)
    ax.set_xlabel("Release drop of the ball's center (cm)")
    ax.set_ylabel("Track force at the bottom / ball weight")
    ax.set_title("Loading at the bottom of the loop rises with release height")
    ax.set_ylim(0, 12)
    return figs.save(fig, "bottom", alt=("Line graph of the bottom-of-loop track force in multiples of the ball's weight against release drop from 24.8 to 40.6 centimeters; "
                                          "the line rises from 4.9 times the weight at the minimum release to about 7.3 times at the largest drop."),
                     label="Bottom-of-loop g-load against release drop", note="Rc = 9.2 cm and k = 0.4. A higher start loads the bottom of the loop more.",
                     generator="derive.bottom_g over release drops from the minimum upward")


def build(figs: C.Figures) -> C.Lesson:
    b = C.LessonBuilder(SLUG, TITLE, 2, SEQ, SUMMARY, RULES, figs, minutes=22)
    rng = b.rng_for("x")
    b.opening("Physics of the track", "How hard does the track push?",
              "To keep the ball in contact with the track through the Loop (rule 3.k.vi) the net force on the ball must point toward the center of the circle. "
              "That net inward force is the centripetal force: the track's push plus the inward part of gravity. By the end you can compute it at the bottom, explain why the top is where contact is lost first, "
              "and connect it to the minimum release height of the last lesson.", ["3.k.vi"])
    b.cards("Centripetal acceleration and the normal force",
            "Any ball on a circular path of radius R at speed v is accelerating toward the center at a = v^2 / R. The force that supplies it is the net inward force (the track's push plus any inward part of gravity); it is not a separate third force.", [
                ("Centripetal acceleration", "What points inward?", "a = v^2 / Rc, where Rc is the radius of the path of the ball's center. Doubling the speed makes it four times as big."),
                ("Normal force", "What does the track do?", "The track pushes on the ball at a right angle to its surface. Around the inside of a loop that push points toward the center."),
                ("G-load", "How do we compare?", "Divide the track force by the ball's weight m g. A g-load of 3 means the track pushes with three times the weight. It is a ratio, so mass cancels."),
                ("Where contact is lost", "What the rule cares about", "Rule 3.k.vi requires contact all the way round. Contact is lost where the g-load would drop to zero. On a circle that happens first at the top."),
            ], ["3.k.vi"])
    b.steps("The track force at every point",
            body="Measure the angle a from the bottom of the circle (0 degrees at the bottom, 180 degrees at the top). H is the drop of the ball's center from release to the bottom level. For a ball with spin factor k (0.4 for a solid sphere) energy gives the speed at every angle.",
            steps=[
                ("1. Speed from energy", "v^2 = 2 g (H - Rc (1 - cos a)) / (1 + k). The ball has climbed Rc (1 - cos a) by angle a."),
                ("2. Toward the center", "Take inward as positive. The track pushes inward with N, and gravity has the inward part -m g cos a. Newton's second law along the radius gives N - m g cos a = m v^2 / Rc."),
                ("3. The result", "N / (m g) = v^2 / (g Rc) + cos a. At the bottom (a = 0): N / m g = 1 + 2H / ((1 + k) Rc). At the top (a = 180 degrees): N / m g = v^2 / (g Rc) - 1."),
                ("4. What follows", "Since cos a falls as the ball climbs and the speed falls too, the track force is largest at the bottom and smallest at the top. Contact at the top (rule 3.k.vi) needs N >= 0, which brings back H >= Rc (2 + (1 + k) / 2)."),
            ], rules=["3.k.vi"])
    f1 = _fig_angle(figs)
    f2 = _fig_bottom(figs)
    b.gallery("Track force around the loop", "Find the highest and lowest point of each curve, then see how the bottom load grows when the ball is released higher.", [f1, f2], ["3.k.vi"])
    b.cards("What the results mean for a design",
            "These are consequences of the model above. How stiff a real track must be is for your own testing to settle.", [
                ("Bottom is loaded most", "Largest push", "A ball released higher arrives faster and presses harder on the bottom of the loop. At the least release that clears the top, the bottom still carries 4.9 times the weight for a solid sphere, whatever the loop size."),
                ("Top is lightest", "Least push", "Near the top the push can be small; if it reaches zero the ball is about to leave the track (rule 3.k.vi). A ball with extra release height keeps some push at the top."),
                ("Track stiffness and joints", "Qualitative only", "A thin or flexible track may flex where the push is largest. Check that the loop does not deform and that its joints are smooth."),
                ("Not enclosed", "Rule 3.k.ii", "The track must not be fully enclosed in the Loop (rule 3.k.ii), so keeping the ball on is a matter of speed, not of a lid."),
            ], ["3.k.ii", "3.k.vi"])
    H0 = 0.30
    v_b = math.sqrt(2 * D.G * H0 / (1 + K))
    g_b = D.bottom_g(H0, RC, K)
    vt = D.loop_top_speed(H0, RC, K)
    gt = normal_g(H0, RC, K, 180)
    b.worked("Worked example: loads at the bottom and the top",
             "Use g = 9.8 m/s^2. A solid sphere is released from rest and rolls without slipping (spin factor k = I / (m r^2) = 0.4). Ignore rolling resistance and air drag. Its center starts 30.0 cm above its own position at the bottom of a circular loop whose center-path radius is 9.2 cm. How big is the g-load at the bottom, and is contact kept at the top?",
             [f"Speed at the bottom: v^2 = 2 g H / (1 + k) = 2 x 9.8 x 0.300 / 1.4 = {v_b ** 2:.2f}, so v = {v_b:.2f} m/s.",
              f"Centripetal acceleration: v^2 / Rc = {v_b ** 2:.2f} / 0.092 = {D.centripetal_accel(v_b, RC):.1f} m/s^2, which is {D.centripetal_accel(v_b, RC) / D.G:.2f} times g.",
              f"G-load at the bottom: 1 + 2 H / ((1 + k) Rc) = 1 + 0.600 / (1.4 x 0.092) = {g_b:.2f} times the weight.",
              f"At the top the speed is v = {vt:.2f} m/s, so N / m g = v^2 / (g Rc) - 1 = {gt:.2f}. It is above zero, so the ball keeps contact (rule 3.k.vi)."],
             kind="D.bottom_g", inputs={"drop_m": H0, "rc_m": RC, "k": K, "d": None}, answer=g_b, rules=["3.k.vi"])

    v1, rc1 = 1.8, 0.12
    a1 = D.centripetal_accel(v1, rc1)
    b.check(numcp(f"{SLUG}-c1", "Inward acceleration",
                  f"A ball moves at {v1} m/s around part of a loop where its center follows a circle of radius {rc1 * 100:.0f} cm. What is its centripetal acceleration?",
                  a1, [(v1 / rc1, "Divided v by R instead of v squared by R."),
                       (v1 ** 2 / (2 * rc1), "Put a factor of 2 in the denominator, as in the kinetic-energy formula."),
                       (v1 ** 2 * rc1, "Multiplied by the radius instead of dividing.")],
                  1, "m/s^2", f"a = v^2 / Rc = {v1} x {v1} / {rc1} = {a1:.1f} m/s^2.", "recall", rng,
                  kind="D.centripetal", inputs={"v_ms": v1, "rc_m": rc1}, rules=["3.k.vi"]))
    g2 = D.bottom_g(H0, RC, K)
    b.check(numcp(f"{SLUG}-c2", "G-load at the bottom",
                  "A solid sphere is released from rest and rolls without slipping (spin factor k = I / (m r^2) = 0.4). Ignore rolling resistance and air drag. Its center starts 30.0 cm above its own position at the bottom of a circular loop whose center-path radius is 9.2 cm. How many times its weight does the track push on it at the bottom?",
                  g2, [(D.bottom_g(H0, RC, 0.0), "Left out the energy in the spin (k = 0), so the speed and the push come out too large."),
                       (g2 - 1.0, "Counted only the centripetal part and forgot that the track also supports the weight."),
                       (normal_g(H0, RC, K, 180), "Used the formula for the top, where cos a = -1.")],
                  1, "times its weight", "N / m g = 1 + 2H / ((1 + k) Rc) = 1 + 0.600 / (1.4 x 0.092) = 5.66, about 5.7.", "application", rng,
                  kind="D.bottom_g", inputs={"drop_m": H0, "rc_m": RC, "k": K}, rules=["3.k.vi"]))
    m3 = 5.0
    f3 = g2 * m3 / 1000 * D.G * 1000
    b.check(numcp(f"{SLUG}-c3", "Force in millinewtons",
                  f"Use g = 9.8 m/s^2. A solid sphere of mass {m3} g is released from rest and rolls without slipping (spin factor k = I / (m r^2) = 0.4). Ignore rolling resistance and air drag. Its center starts 30.0 cm above its own position at the bottom of a circular loop whose center-path radius is 9.2 cm. About how hard does the track push on it at the bottom, in millinewtons?",
                  f3, [(m3 / 1000 * D.G * 1000, "Gave only the weight, not the g-load times the weight."),
                       ((g2 - 1.0) * m3 / 1000 * D.G * 1000, "Left the weight out of the push."),
                       (D.bottom_g(H0, RC, 0.0) * m3 / 1000 * D.G * 1000, "Used k = 0 for the spin.")],
                  0, "mN", f"At the bottom N / m g = 1 + 2H / ((1 + k) Rc) = 1 + 0.600 / (1.4 x 0.092) = {g2:.2f}; N = {g2:.2f} x 0.005 kg x 9.8 m/s^2 = {f3 / 1000:.3f} N, about {f3:.0f} mN.", "application", rng,
                  kind="D.bottom_force_mn", inputs={"drop_m": H0, "rc_m": RC, "k": K, "m_g": m3}, rules=["3.k.vi"]))
    pts = ["the bottom of the loop", "the side, level with the center", "the top of the loop"]
    vals = {pts[0]: normal_g(H0, RC, K, 0), pts[1]: normal_g(H0, RC, K, 90), pts[2]: normal_g(H0, RC, K, 180)}
    key = max(vals, key=vals.get)
    if sorted(vals.values())[-1] - sorted(vals.values())[-2] < 1e-6:
        raise D.Refuse("tie for the largest push")
    b.check(C.checkpoint(
        f"{SLUG}-c4", "Where is the push largest?",
        "A solid sphere is released from rest and rolls without slipping (spin factor k = I / (m r^2) = 0.4). Ignore rolling resistance and air drag. Its center starts 30.0 cm above its own position at the bottom of a circular loop of center-path radius 9.2 cm. Where does the track push hardest on the ball: at the bottom, level with the center, or at the top?",
        key, [(p, "The push changes with both the speed and the direction of gravity, and both favor the bottom.") for p in pts if p != key] +
        [("It is the same everywhere, because the loop is a circle", "The ball slows as it climbs and gravity's direction changes, so the push varies.")],
        "G-loads: bottom " + f"{vals[pts[0]]:.2f}, side {vals[pts[1]]:.2f}, top {vals[pts[2]]:.2f}.", "application", rng,
        kind="D.max_normal_point", inputs={"drop_m": H0, "rc_m": RC, "k": K}, answer=key, rules=["3.k.vi"]))
    rc5 = 7.0
    h5 = D.loop_min_drop(rc5 / 100, 0.4) * 100
    b.check(numcp(f"{SLUG}-c5", "Contact just lost at the top",
                  f"A solid sphere is released from rest and rolls without slipping (spin factor k = I / (m r^2) = 0.4). Ignore rolling resistance and air drag. It rides a circular loop whose center-path radius is {rc5:.1f} cm. At what drop of its center (above its own position at the bottom of the loop) does the track force at the top just reach zero?",
                  h5, [(2 * rc5, "Used only the rise to the top, 2 Rc."),
                       (D.loop_min_drop(rc5 / 100, 0.0) * 100, "Ignored the spin (k = 0)."),
                       (3 * rc5, "Used a rounded 3 Rc instead of the energy calculation.")],
                  1, "cm", f"At the top v^2 = g Rc, so H = Rc (2 + (1 + 0.4)/2) = 2.7 x {rc5:.1f} = {h5:.1f} cm.", "transfer", rng,
                  kind="D.loop_min_drop", inputs={"rc_cm": rc5, "k": 0.4}, rules=["3.k.vi"]))
    rc6, H6a, H6b = 0.08, 0.20, 0.40
    g6a, g6b = D.bottom_g(H6a, rc6, K), D.bottom_g(H6b, rc6, K)
    b.check(numcp(f"{SLUG}-c6", "Release twice as high",
                  f"A solid sphere is released from rest and rolls without slipping (spin factor k = I / (m r^2) = 0.4). Ignore rolling resistance and air drag. Released with its center {H6a * 100:.0f} cm above its own position at the bottom of a loop with center-path radius {rc6 * 100:.0f} cm, the bottom g-load is {g6a:.2f}. If it is released {H6b * 100:.0f} cm above that position instead, what is the bottom g-load?",
                  g6b, [(2 * g6a, "Doubled the whole g-load, but the weight part (the 1) does not double."),
                        (g6a, "Assumed the load does not depend on release height."),
                        (g6a + 2 * (g6a - 1), "Added twice the speed-dependent part instead of doubling it once.")],
                  1, "times its weight", f"The bottom speed squared is proportional to the drop, so it doubles, and so does the v^2 / (g Rc) part of the load; the weight part (the 1) does not: 1 + 2 x {g6a - 1:.3f} = {g6b:.2f}.", "transfer", rng,
                  kind="D.bottom_g_doubled", inputs={"drop_m": H6b, "rc_m": rc6, "k": K}, rules=["3.k.vi"]))
    b.summary([
        "Centripetal acceleration is v^2 / Rc and points to the center; the net inward force (track push plus the inward part of gravity) supplies it. At the top the track's push can be zero while gravity alone supplies v^2 / Rc (rule 3.k.vi asks for contact all the way round).",
        "Around a circular loop N / (m g) = v^2 / (g Rc) + cos a. It is largest at the bottom (1 + 2H / ((1 + k) Rc)) and smallest at the top.",
        "The ball just keeps contact at the top when its release drop is Rc (2 + (1 + k) / 2).",
        "Only the v^2 / (g Rc) part of the bottom load grows with release height (v^2 is proportional to the drop). Mass never matters for g-loads.",
    ], "Next: the lever, wheel-and-axle and pulley machines behind the Elevators.")
    return b.done()
