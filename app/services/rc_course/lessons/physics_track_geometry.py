"""Unit 2, lesson 5: curves, banking, joints and rail spacing (rules 3.a, 3.c, 3.e)."""
from __future__ import annotations

import math

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course.lessons._h_c import choice_cp, num_cp

SLUG = "rc-physics-track-geometry"
SEQ = 14
TITLE = "Track Geometry: Curves, Banking, Joints and Rail Spacing"
SUMMARY = ("Centripetal acceleration on a turn, the banking angle for a given speed and radius, the bump a step at a joint "
           "gives a ball, and the model that says wider rails slow a ball.")
RULES = ["3.a", "3.c", "3.e"]
CONTESTED = [{"id": "C9", "statement": "The effective rolling radius model for a ball on two rails.",
              "why": "rho = sqrt(r^2 - (d/2)^2) and k_eff = k (r/rho)^2 is the standard marble-on-rails model, but it assumes point contact on two parallel straight rails and rolling without slipping. The manual does not discuss it, and a real track will differ.",
              "reading_used": "The lesson presents it as a model to be checked by a timing test on the team's own track, never as a measured fact."}]
K = D.K_SOLID
R_MM = 8.0     # a 16 mm ball


def _fig_rails(figs):
    fig, ax = figs.new(7.2, 5.4)
    r, d = R_MM, 10.0
    rho = D.rail_rho(r, d)
    th = [i * 2 * math.pi / 200 for i in range(201)]
    ax.plot([r * math.cos(t) for t in th], [r * math.sin(t) for t in th], color=C.C_BLUE, lw=2.4)
    ax.plot([-d / 2, d / 2], [-rho, -rho], "o", color=C.C_RED, ms=9)
    ax.plot([0, 0], [0, -rho], color=C.C_GREEN, lw=2.2)
    ax.plot([0, d / 2], [0, -rho], color=C.C_GREY, lw=1.4, ls=":")
    ax.plot([-d / 2, d / 2], [-rho, -rho], color=C.C_RED, lw=1.5)
    ax.annotate("", xy=(-d / 2, -rho - 1.5), xytext=(d / 2, -rho - 1.5), arrowprops={"arrowstyle": "<->", "color": C.C_INK})
    ax.text(0, -rho - 2.9, f"d = {d:g} mm (rail spacing)", ha="center", color=C.C_INK)
    ax.text(-0.4, -rho / 2, f"rho = {rho:.2f} mm", color=C.C_GREEN, fontsize=10, ha="right")
    ax.text(0.6, 0.6, f"r = {r:g} mm", color=C.C_BLUE, fontsize=10)
    ax.plot([0, r * math.cos(0.6)], [0, r * math.sin(0.6)], color=C.C_BLUE, lw=1.2)
    ax.set_xlim(-11, 11)
    ax.set_ylim(-14, 10)
    ax.set_aspect("equal")
    ax.set_xlabel("Across the track (mm)")
    ax.set_ylabel("Height (mm)")
    ax.set_title("End view of a 16 mm ball on two rails")
    return figs.save(fig, "rails", alt=f"End view drawn to scale of a ball of radius 8 millimeters resting on two rails 10 millimeters apart: the contact points are 5 millimeters either side of the center and {rho:.2f} millimeters below it, so the ball rolls as if its axle had radius {rho:.2f} millimeters.",
                     label="Ball on two rails, drawn to scale", note="rho is the vertical distance from the center to the rails. The ball spins as if it rolled on an axle of radius rho, so it turns faster per meter of travel.",
                     generator="rho = sqrt(r^2 - (d/2)^2)")


def _fig_accel(figs):
    fig, ax = figs.new(8.0, 5.0)
    ds = [0.5 + i * 0.05 for i in range(0, 291)]
    ds = [d for d in ds if d < 2 * R_MM * 0.97]
    acc = [D.G * (3 / 100) / (1 + D.k_rail(R_MM, d)) for d in ds]
    ax.plot(ds, acc, color=C.C_BLUE, lw=2.2)
    ax.axhline(D.G * 0.03 / (1 + K), color=C.C_GREY, ls="--", lw=1.4)
    ax.text(0.7, D.G * 0.03 / (1 + K) + 0.004, "single-contact solid ball (k = 0.4)", color=C.C_GREY, fontsize=9)
    ax.set_xlabel("Rail spacing d (mm), ball of radius 8 mm")
    ax.set_ylabel("Acceleration on a 3 percent slope (m/s^2)")
    ax.set_title("Wider rails, smaller acceleration (model)")
    return figs.save(fig, "accel", alt=f"Graph of the model acceleration of an 8 millimeter radius solid ball on a 3 percent slope against rail spacing from 0.5 to 15 millimeters: acceleration falls from about {acc[0]:.2f} meters per second squared at narrow spacing to {acc[-1]:.2f} at the widest spacing.",
                     label="Model acceleration against rail spacing", note="Standard marble-on-rails model, flagged as a model to check by test. The dashed line is a solid ball on a single contact line.",
                     generator="derive.k_rail with a = g sin(theta)/(1 + k_eff)")


def build(figs):
    b = C.LessonBuilder(SLUG, TITLE, 2, SEQ, SUMMARY, RULES, figs, minutes=22)
    b.opening("Physics", "Small shapes change the time",
              "Rule 3.a asks for a Run Time close to the Target Time, and rule 3.c lets the ball be any visible ball at least 1 cm across. "
              "Because the goal is a precise time, the details of the track matter: how tightly it curves, how smooth a joint is and how far apart the rails are. "
              "Here you compute each one. The rail-spacing model is the least certain part, and you will see why it is flagged for a test on your own track.", ["3.a", "3.c"])
    b.cards("Curves: centripetal acceleration and banking",
            "A ball that turns needs a net force toward the center of the turn. It comes from the track pushing on the ball, from the wall on a flat turn or from the tilted surface on a banked one.", [
                ("Centripetal acceleration", "How hard the turn pulls", "a_c = v^2 / r, with v the speed and r the radius of the turn, in meters. A ball at 0.80 m/s on a turn of radius 15 cm has a_c = 0.64 / 0.15 = 4.3 m/s^2."),
                ("Flat turn", "The wall does the work", "On a flat turn, the track wall must push the ball inward. A faster ball needs a bigger push, and a bigger push means more friction with the wall and more lost energy."),
                ("Banked turn", "Tilt the road, not the ball", "On a frictionless bank tilted at angle theta, the normal force from the track tilts inward. Its inward part supplies the centripetal force and its vertical part balances gravity. Dividing the two gives tan(theta) = v^2 / (g r), so no wall push is needed. Faster or tighter turns need a steeper bank."),
                ("Why it matters here", "Rule 3.e", "Rule 3.e leaves only the energy from the drop, so a design that rubs on every wall wastes it. Fewer, gentler, banked turns keep losses small and predictable."),
            ], ["3.e"])
    b.cards("Joints and rail spacing",
            "A step where two track pieces meet is a bump. Rail spacing changes how fast a ball can roll, and rule 3.c leaves the ball size, and so the rail spacing it suits, to the team.", [
                ("A step at a joint", "Bump geometry", "A ball of radius r meets a step of height s at an angle phi measured at its center, where cos(phi) = 1 - s/r. The bigger s/r, the more steeply the ball is pushed up and the more speed it loses. For s = 1 mm and r = 8 mm, phi is about 29 degrees."),
                ("A gap or lip", "Keep it smooth", "A step that is a small fraction of the radius makes a gentle bump; one that is a large fraction nearly stops the ball. Sand or file a joint until a fingertip cannot feel it."),
                ("Ball on two rails", "Effective radius", "If the rails are a distance d apart, the ball touches them at points a vertical distance rho = sqrt(r^2 - (d/2)^2) below its center. It rolls as if on an axle of radius rho, so its spin energy factor is k_eff = k (r / rho)^2."),
                ("Rails and time", "A model to test", "A bigger spacing gives a smaller rho, a bigger k_eff and so a smaller acceleration a = g sin(theta) / (1 + k_eff). This is the standard marble-on-rails model. It assumes two straight parallel rails and rolling without slipping, so treat it as a prediction to check by timing runs on your own track."),
            ], ["3.c"])
    f1, f2 = _fig_rails(figs), _fig_accel(figs)
    b.gallery("A ball on rails, and what spacing does", "The first drawing is to scale. In the second, see how quickly acceleration drops as the rails open toward the ball's diameter.", [f1, f2], ["3.c"])

    r, d, rise, ln = R_MM, 10.0, 3, 100
    rho = D.rail_rho(r, d)
    ke = D.k_rail(r, d)
    a_r = D.G * rise / ln / (1 + ke)
    b.worked("Worked example: a 16 mm solid ball on rails 10 mm apart",
             "A solid ball of radius 8.0 mm (diameter 16 mm, allowed by rule 3.c) rides two rails 10.0 mm apart on a track that rises 3 cm over 100 cm. What acceleration does the rail model predict?",
             [f"The contact points are d/2 = 5.0 mm from the center line, so rho = sqrt(8.0^2 - 5.0^2) = sqrt(39) = {rho:.2f} mm.",
              f"k_eff = 0.4 x (8.0 / {rho:.2f})^2 = {ke:.2f}.",
              f"sin(theta) = 3 / 100 = 0.03, so a = 9.8 x 0.03 / (1 + {ke:.2f}) = {a_r:.3f} m/s^2.",
              f"On a single contact line (k = 0.4) the same slope gives {D.G * 0.03 / 1.4:.3f} m/s^2, so these rails make the run take {math.sqrt((1 + ke) / 1.4):.2f} times as long."],
             kind="C.a_rail", inputs={"r_mm": r, "d_mm": d, "rise_cm": rise, "len_cm": ln, "k_ball": K}, answer=a_r, rules=["3.c"])

    def c1():
        r_, d_ = 8.0, 6.0
        key = D.rail_rho(r_, d_)
        wr = [(r_ - d_ / 2, "Subtracted half the spacing from the radius instead of using Pythagoras."),
              (math.sqrt(r_ ** 2 - d_ ** 2), "Used the full spacing d instead of d/2 in the right triangle."),
              (math.sqrt(r_ ** 2 + (d_ / 2) ** 2), "Added the squares; the center-to-rail distance r is the hypotenuse, so rho is a leg."),
              (r_ * d_ / (2 * r_), "Used d/2 itself as rho.")]
        return num_cp(b, f"{SLUG}-c1", "Effective radius", f"A ball of radius {r_:g} mm rides on two parallel rails {d_:g} mm apart. What is the effective rolling radius rho = sqrt(r^2 - (d/2)^2)?",
                      key, wr, 2, "mm", f"rho = sqrt({r_:g}^2 - {d_ / 2:g}^2) = sqrt({r_ ** 2 - (d_ / 2) ** 2:g}) = {key:.2f} mm.", "application", "C.rho", {"r_mm": r_, "d_mm": d_}, ["3.c"])

    def c2():
        r_, d_, rise_, ln_ = 8.0, 8.0, 2.5, 100
        key = D.G * (rise_ / ln_) / (1 + D.k_rail(r_, d_))
        wr = [(D.G * (rise_ / ln_) / (1 + K), "Used k = 0.4 and ignored the rails."),
              (D.G * (rise_ / ln_), "Used the sliding value, with no spin at all."),
              (D.G * (rise_ / ln_) / (1 + K * (d_ / 2 / r_) ** 2), "Put d/2 over r in place of r over rho."),
              (D.G * (rise_ / ln_) * (1 + D.k_rail(r_, d_)), "Multiplied by (1 + k_eff) instead of dividing.")]
        return num_cp(b, f"{SLUG}-c2", "Acceleration on rails", f"A solid ball of radius {r_:g} mm is released from rest and rolls downhill without slipping on two parallel rails {d_:g} mm apart. The track drops {rise_} cm over {ln_} cm of track, and there are no losses. Use g = 9.8 m/s^2 and the rail model: rho = sqrt(r^2 - (d/2)^2), k_eff = 0.4 (r / rho)^2, a = g (drop / length) / (1 + k_eff). What is its acceleration along the track?",
                      key, wr, 3, "m/s^2", f"rho = {D.rail_rho(r_, d_):.3f} mm, k_eff = {D.k_rail(r_, d_):.3f}, a = 9.8 x {rise_ / ln_} / (1 + k_eff) = {key:.3f} m/s^2.", "application", "C.a_rail",
                      {"r_mm": r_, "d_mm": d_, "rise_cm": rise_, "len_cm": ln_, "k_ball": K}, ["3.c"])

    def c3():
        r_, d1, d2 = 8.0, 6.0, 11.0
        a1 = D.G * 0.03 / (1 + D.k_rail(r_, d1))
        a2 = D.G * 0.03 / (1 + D.k_rail(r_, d2))
        slower = d1 if a1 < a2 else d2
        faster = d2 if slower == d1 else d1
        key = f"The rails {slower:g} mm apart"
        return choice_cp(b, f"{SLUG}-c3", "Which spacing is slower?",
                         f"The same solid ball of radius {r_:g} mm is released from rest and rolls downhill without slipping, with no losses, on a straight track that drops 3 cm over 100 cm of track. It is run once on rails {d1:g} mm apart and once on rails {d2:g} mm apart. Use the rail model: rho = sqrt(r^2 - (d/2)^2), k_eff = 0.4 (r / rho)^2, a = g (drop / length) / (1 + k_eff). Which rail spacing gives the longer Run Time over the same track length?",
                         key, [(f"The rails {faster:g} mm apart", "Wider rails make rho smaller, k_eff larger and the acceleration smaller; that is the slower set."),
                               ("They are the same, because the slope is the same", "The rolling radius rho depends on the spacing, so the energy that goes into spin does too."),
                               ("They are the same, because the ball is the same", "The same ball rolls differently when its contact points move.")],
                         f"a = {a1:.3f} m/s^2 at d = {d1:g} mm and {a2:.3f} m/s^2 at d = {d2:g} mm. The smaller acceleration is the slower run.", "transfer", "C.slower_spacing",
                         {"r_mm": r_, "d1_mm": d1, "d2_mm": d2, "rise_cm": 3, "len_cm": 100, "k_ball": K}, slower, ["3.c"])

    def c4():
        v_, r_ = 0.80, 15
        key = v_ * v_ / (r_ / 100)
        wr = [(v_ * v_ * r_, "Multiplied by the radius instead of dividing."),
              (v_ * v_ / r_, "Used the radius in centimeters instead of meters."),
              (v_ / (r_ / 100), "Forgot to square the speed.")]
        return num_cp(b, f"{SLUG}-c4", "Centripetal acceleration", f"A ball moves at {v_} m/s around a turn of radius {r_} cm. What is its centripetal acceleration v^2 / r?",
                      key, wr, 2, "m/s^2", f"a_c = {v_}^2 / {r_ / 100} = {key:.2f} m/s^2, which is {key / D.G:.2f} times g.", "application", "C.a_c", {"v": v_, "r_cm": r_}, ["3.e"])

    def c5():
        v_, r_ = 0.80, 0.25
        key = math.degrees(math.atan(v_ * v_ / (D.G * r_)))
        wr = [(math.degrees(math.asin(min(1, v_ * v_ / (D.G * r_)))), "Used sin instead of tan for the banking relation."),
              (math.degrees(math.atan(v_ / (D.G * r_))), "Forgot to square the speed."),
              (math.degrees(math.atan(D.G * r_ / (v_ * v_))), "Inverted the ratio v^2 / (g r).")]
        return num_cp(b, f"{SLUG}-c5", "Banking angle", f"A ball moves at {v_} m/s around a frictionless banked turn of radius {r_} m. Use g = 9.8 m/s^2. At what banking angle does the normal force from the banked surface alone supply the needed centripetal force, so that no friction and no side wall are needed? (tan(theta) = v^2 / (g r))",
                      key, wr, 1, "degrees", f"tan(theta) = {v_}^2 / (9.8 x {r_}) = {v_ * v_ / (D.G * r_):.4f}, so theta = {key:.1f} degrees.", "application", "C.bank_angle", {"v": v_, "r_m": r_}, ["3.e"])

    def c6():
        s_, r_ = 1.0, 8.0
        key = math.degrees(math.acos(1 - s_ / r_))
        wr = [(math.degrees(math.asin(s_ / r_)), "Used sin(phi) = s / r instead of cos(phi) = 1 - s / r."),
              (math.degrees(math.acos(s_ / r_)), "Used cos(phi) = s / r."),
              (math.degrees(math.atan(s_ / r_)), "Used tan(phi) = s / r.")]
        return num_cp(b, f"{SLUG}-c6", "A step at a joint", f"A step of height {s_:g} mm sits where two pieces of track meet, and the ball has radius {r_:g} mm. At what angle phi from the vertical does the ball meet the step? (cos(phi) = 1 - s / r)",
                      key, wr, 1, "degrees", f"cos(phi) = 1 - {s_:g}/{r_:g} = {1 - s_ / r_:.3f}, so phi = {key:.1f} degrees. A smaller step gives a gentler bump.", "transfer", "C.step_angle", {"s_mm": s_, "r_mm": r_}, ["3.c"])

    for f in (c1, c2, c3, c4, c5, c6):
        b.check(f())
    b.summary([
        "On a turn a_c = v^2 / r; a frictionless bank needs tan(theta) = v^2 / (g r). Gentle, banked turns lose less energy than wall-rubbing ones (rule 3.e leaves no other supply).",
        "A step of height s meets a ball of radius r at cos(phi) = 1 - s / r; keep joints smooth.",
        "Rail model: rho = sqrt(r^2 - (d/2)^2), k_eff = 0.4 (r / rho)^2, so wider rails slow the ball. It is a model, flagged for a timing test on your own track.",
        "Rule 3.c only sets a 1 cm minimum diameter and requires the ball to stay visible; ball and rail choice are yours to tune.",
    ], "Next: loops, and how high the ball must start to get over the top.")
    return b.done()
