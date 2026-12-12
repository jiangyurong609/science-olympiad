"""Unit 2, lesson 2: a rolling ball spins, so it is slower than a sliding one (rules 3.a, 3.c, 3.e)."""
from __future__ import annotations

import math

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course.lessons._h_c import choice_cp, g, num_cp

SLUG = "rc-physics-rolling-ball"
SEQ = 11
TITLE = "Rolling, Not Sliding: Why a Ball Is Slower Than sqrt(2gh)"
SUMMARY = ("Rotational energy, the factor k = I/(m r^2) for a solid ball and a hollow one, the real speed "
           "sqrt(2gh/(1+k)) and the slope acceleration g sin(theta)/(1+k).")
RULES = ["3.a", "3.c", "3.e"]
CONTESTED = [{"id": "C13", "statement": "Maximum ball mass or diameter.",
              "why": "Rule 3.c gives only a minimum diameter of 1 cm and says the ball must stay visible; the manual states no maximum size or mass.",
              "reading_used": "The lesson uses hypothetical ball sizes and masses and does not say which balls are allowed beyond 3.c."}]
K_SOLID, K_SHELL = D.K_SOLID, D.K_SHELL


def _fig_speed(figs):
    fig, ax = figs.new(8.0, 5.2)
    hs = [i / 100 for i in range(0, 61)]
    for k, name, col, ls in [(0.0, "Sliding, no spin (sqrt(2gh))", C.C_GREY, "--"), (K_SHELL, "Hollow shell (k = 2/3)", C.C_ORANGE, "-"),
                             (K_SOLID, "Solid ball (k = 2/5)", C.C_BLUE, "-")]:
        ax.plot([h * 100 for h in hs], [D.v_drop(h, k) if h else 0 for h in hs], color=col, ls=ls, lw=2.2, label=name)
    ax.axvline(60, color=C.C_INK, ls=":", lw=1.2)
    ax.text(59, 0.15, "60 cm drop", ha="right", fontsize=9)
    ax.set_xlabel("Drop height (cm)")
    ax.set_ylabel("Speed at the bottom (m/s)")
    ax.set_title("A spinning ball keeps some energy as rotation")
    ax.legend(loc="lower right", fontsize=9)
    return figs.save(fig, "speed", alt=f"Graph of speed against drop height from 0 to 60 centimeters for three cases, with a dotted line marking the 60 centimeter drop: a sliding object with no spin reaches {D.v_drop(0.6):.2f} meters per second there, a hollow shell {D.v_drop(0.6, K_SHELL):.2f} and a solid ball {D.v_drop(0.6, K_SOLID):.2f}, so the solid ball reaches 84.5 percent of the sliding speed.",
                     label="Speed against drop height for three kinds of ball", note="Solid ball: sqrt(10gh/7). Hollow shell: sqrt(6gh/5). Sliding: sqrt(2gh). g = 9.8 m/s^2.",
                     generator="derive.v_drop with k = 0, 2/3, 2/5")


def _fig_time(figs):
    fig, ax = figs.new(8.0, 5.2)
    angles = [0.5 + 0.25 * i for i in range(0, 59)]
    for k, name, col in [(K_SHELL, "Hollow shell", C.C_ORANGE), (K_SOLID, "Solid ball", C.C_BLUE)]:
        ts = []
        for a in angles:
            sin = math.sin(math.radians(a))
            ts.append(D.slope_time(1.0, D.G * sin / (1 + k)))
        ax.plot(angles, ts, color=col, lw=2.2, label=name)
    ax.set_yscale("log")
    ax.set_xlabel("Slope angle (degrees)")
    ax.set_ylabel("Time to roll 1.00 m from rest (s, log scale)")
    ax.set_title("The hollow ball is always slower on the same slope")
    ax.legend(fontsize=9)
    ax.set_ylim(0.5, 20)
    return figs.save(fig, "times", alt="Graph on a log scale of the time to roll 1 meter from rest against slope angle from 0.5 to 15 degrees: both curves fall as the slope steepens, and the hollow shell curve lies about 9 percent above the solid ball curve at every angle.",
                     label="Time to roll 1 m for solid and hollow balls", note="The two curves keep a constant ratio of about 1.09: the shell takes 9 percent longer at any slope.",
                     generator="derive.slope_time with derive.accel_slope-style acceleration")


def build(figs):
    b = C.LessonBuilder(SLUG, TITLE, 2, SEQ, SUMMARY, RULES, figs, minutes=22)
    b.opening("Physics", "A rolling ball spends energy twice",
              "A ball that slides down a ramp turns all its lost height into forward speed. A ball that rolls also spins, and the spin "
              "needs energy too. So a rolling ball reaches the bottom more slowly than the speed sqrt(2gh) from the last lesson. "
              "A solid ball reaches only sqrt(10gh/7), which is about 84.5 percent of sqrt(2gh). Rule 3.c says the ball must be at least 1 cm "
              "across, so every ball in this event is a rolling sphere. Here is how to predict its motion.", ["3.c", "3.e"])
    b.cards("Rotational energy and the factor k",
            "Rule 3.e lets the ball use only its own potential energy, so spin is paid for out of the same supply. Rolling without slipping, a ball of radius r moving at speed v spins at v/r radians per second.", [
                ("Rotational kinetic energy", "Energy of spin", "K_rot = 1/2 I w^2, where I is the moment of inertia and w = v/r. With I = k m r^2, K_rot = 1/2 k m v^2."),
                ("Total kinetic energy", "Forward plus spin", "K = 1/2 m v^2 + 1/2 k m v^2 = 1/2 (1 + k) m v^2. The factor (1 + k) is the whole difference from sliding."),
                ("k for common shapes", "How the mass is spread", "A solid sphere has k = 2/5 = 0.4. A thin hollow shell, such as a ping-pong ball, has k = 2/3. A hollow shell has more of its mass far from the center, so more energy goes into spin."),
                ("Speed after a drop", "Energy balance", "m g h = 1/2 (1 + k) m v^2, so v = sqrt(2 g h / (1 + k)). Solid: sqrt(10 g h / 7). Mass and radius cancel."),
            ], ["3.e"])
    b.cards("Acceleration down a slope",
            "The same factor slows the acceleration. For a slope with rise s_r over a length L along the track, sin(theta) = rise / length.", [
                ("Acceleration", "Rolling on a straight slope", "a = g sin(theta) / (1 + k). For a solid ball that is (5/7) g sin(theta), about 71 percent of the frictionless sliding value g sin(theta)."),
                ("Mass and size drop out", "Two solid balls", "A big solid ball and a small solid ball both have k = 0.4, so they roll down the same slope together. Only the shape of the mass distribution matters."),
                ("Hollow versus solid", "Which arrives first?", "On the same slope the hollow shell has the larger k, so the smaller acceleration. It arrives later. The time ratio is sqrt((1 + 2/3) / (1 + 2/5)), about 1.09."),
                ("The model's assumption", "Rolling without slipping", "These formulas assume the ball rolls without slipping and that nothing else removes energy. Friction losses come next. For this event, where the goal is a Target Time (rule 3.a), the useful result is that you can predict the speed and acceleration from a height and a ball type."),
            ], ["3.a"])
    f1, f2 = _fig_speed(figs), _fig_time(figs)
    b.gallery("Speed against height, and time against slope", "In the first drawing compare the three curves at the marked 60 cm drop. In the second, see that the gap between the two balls stays proportional at every slope.", [f1, f2], ["3.e"])

    ans = D.v_drop(0.30, K_SOLID)
    b.worked("Worked example: a solid ball rolls down 30 cm",
             "Under rule 3.e the ball has only its own stored energy. A solid ball is released from rest 30 cm above the bottom of a track and rolls without slipping. Compare its speed to the sliding speed.",
             ["For a solid ball k = 0.4, so 1 + k = 1.4 and v = sqrt(2 x 9.8 x 0.30 / 1.4).",
              f"v = sqrt(4.2) = {ans:.2f} m/s.",
              f"A sliding object would reach sqrt(2 x 9.8 x 0.30) = {D.v_drop(0.3):.2f} m/s.",
              f"Ratio = {ans / D.v_drop(0.3) * 100:.1f} percent: the spin took k/(1 + k) = 0.4/1.4 = 28.6 percent of the energy and forward motion kept 1/(1 + k) = 71.4 percent."],
             kind="C.v_roll", inputs={"h_cm": 30, "k": K_SOLID}, answer=ans, rules=["3.e"])

    def c1():
        h = 25
        key = D.v_drop(h / 100, K_SOLID)
        wr = [(D.v_drop(h / 100), "Used the sliding speed sqrt(2gh); that ignores the energy in the spin."),
              (D.v_drop(h / 100, K_SHELL), "Used k = 2/3, which is a hollow shell, not a solid ball."),
              (math.sqrt(2 * D.G * h / 100 * K_SOLID), "Put k in place of 1/(1 + k)."),
              (math.sqrt(2 * D.G * h / 100 * (1 + K_SOLID)), "Multiplied by (1 + k) instead of dividing: spin cannot add speed.")]
        return num_cp(b, f"{SLUG}-c1", "Speed of a solid ball", f"A solid ball rolls without slipping from rest down a track that drops {h} cm. Use g = 9.8 m/s^2 and k = 0.4. What is its speed at the bottom?",
                      key, wr, 2, "m/s", f"v = sqrt(2 g h / (1 + k)) = sqrt(2 x 9.8 x {h / 100} / 1.4) = {key:.2f} m/s.", "application", "C.v_roll", {"h_cm": h, "k": K_SOLID}, ["3.e"])

    def c2():
        key = 100 / math.sqrt(1 + K_SOLID)
        wr = [(100 / (1 + K_SOLID), "Used 1/(1 + k) for the speed; that ratio is for the energy in motion, the speed ratio needs a square root."),
              (100 * (1 - K_SOLID), "Subtracted k from 1."),
              (100 * math.sqrt(1 + K_SOLID), "Inverted: a rolling ball cannot be faster than a sliding one.")]
        return num_cp(b, f"{SLUG}-c2", "Rolling compared with sliding", "A solid ball (k = I/(m r^2) = 0.4) is released from rest and rolls without slipping, with no losses, down a drop. What percent of the frictionless sliding speed sqrt(2gh) does it reach at the bottom?",
                      key, wr, 1, "percent", f"v_roll / v_slide = 1 / sqrt(1 + k) = 1 / sqrt(1.4) = {key / 100:.4f}, which is {key:.1f} percent.", "application", "C.v_ratio", {"k": K_SOLID}, ["3.e"])

    def c3():
        rise, ln = 4, 80
        key = D.accel_slope(rise, ln, K_SOLID)
        wr = [(D.G * rise / ln, "Used the sliding acceleration g sin(theta) and ignored the spin."),
              (D.G * rise / ln * (1 + K_SOLID), "Multiplied by (1 + k) instead of dividing."),
              (D.G * rise / ln * (1 - K_SOLID), "Used (1 - k) instead of 1 / (1 + k)."),
              (D.G * rise / ln / (1 + K_SHELL), "Used k = 2/3 for a solid ball.")]
        return num_cp(b, f"{SLUG}-c3", "Acceleration on a slope", f"A solid ball (k = 0.4) rolls down a straight track that rises {rise} cm over a length of {ln} cm measured along the track. Use g = 9.8 m/s^2. What is its acceleration along the track?",
                      key, wr, 2, "m/s^2", f"sin(theta) = {rise}/{ln} = {rise / ln}. a = g sin(theta) / (1 + k) = 9.8 x {rise / ln} / 1.4 = {key:.2f} m/s^2.", "application", "C.a_slope", {"rise_cm": rise, "len_cm": ln, "k": K_SOLID}, ["3.e"])

    def c4():
        rise, ln, k1, k2 = 4, 80, K_SOLID, K_SHELL
        key = (math.sqrt((1 + k2) / (1 + k1)) - 1) * 100
        wr = [(((1 + k2) / (1 + k1) - 1) * 100, "Forgot that time depends on the square root of 1/a, so the percent is smaller."),
              ((k2 - k1) * 100, "Subtracted the two k values as if they were percents."),
              ((1 - math.sqrt((1 + k1) / (1 + k2))) * 100, "Found how much SHORTER the solid ball is, not how much longer the shell takes.")]
        return num_cp(b, f"{SLUG}-c4", "How much slower is the hollow ball?", f"A solid ball (k = 2/5) and a hollow shell (k = 2/3) roll from rest down the same slope. By about what percent longer does the hollow shell take to reach the bottom?",
                      key, wr, 1, "percent", f"Time goes as sqrt(1 + k). sqrt(1.667) / sqrt(1.4) = {key / 100 + 1:.3f}, so the shell takes about {key:.1f} percent longer.", "application", "C.time_ratio",
                      {"rise_cm": rise, "len_cm": ln, "k1": k1, "k2": k2}, ["3.e"])

    def c5():
        stem = ("Two solid balls are released from rest at the same point on the same straight slope at the same moment and roll down it without slipping. Ball P has a diameter of 16 mm and Ball Q has a diameter of 25 mm, and Q has the greater mass. "
                "Both roll without slipping and nothing else removes energy. Which ball arrives first?")
        return choice_cp(b, f"{SLUG}-c5", "Big ball, small ball", stem, "They arrive together", [
            ("Ball Q, because it is heavier", "Mass cancels from the energy equation; a heavier ball is not pulled faster."),
            ("Ball P, because it is smaller and has less to spin", "A solid ball has k = 0.4 whatever its radius, so size does not change the acceleration."),
            ("Ball Q, because it is larger and covers more track per turn", "Both balls roll at the speed the energy allows; k is the same for both.")],
            "Both have k = 0.4, so a = g sin(theta) / 1.4 for each, independent of mass and radius. They arrive together.", "transfer", "C.first_arrive",
            {"rise_cm": 4, "len_cm": 80, "k1": K_SOLID, "k2": K_SOLID}, "tie", ["3.c"])

    def c6():
        rise, ln = 3, 100
        a = D.accel_slope(rise, ln, K_SOLID)
        key = D.slope_time(ln / 100, a)
        wr = [(D.slope_time(1.0, D.G * rise / ln), "Used the sliding acceleration; the spin makes a rolling ball slower."),
              (math.sqrt(2 * 1.0 / a) * 0.5, "Halved the time, forgetting the square root in t = sqrt(2 s / a)."),
              (2 * 1.0 / a, "Used t = 2 s / a, which is not dimensionally a time."),
              (math.sqrt(1.0 / a), "Dropped the 2 in t = sqrt(2 s / a).")]
        return num_cp(b, f"{SLUG}-c6", "Time to roll one meter", f"A solid ball is released from rest at the top (higher end) of a straight track 100 cm long, measured along the track, whose lower end is {rise} cm below the top. The ball rolls downhill without slipping, with no losses, and k = I/(m r^2) = 0.4. Use g = 9.8 m/s^2. How long does it take to roll the 100 cm?",
                      key, wr, 2, "s", f"a = 9.8 x 0.03 / 1.4 = {a:.3f} m/s^2. t = sqrt(2 x 1.00 / a) = {key:.2f} s.", "transfer", "C.t_slope", {"rise_cm": rise, "len_cm": ln, "k": K_SOLID}, ["3.a"])

    for f in (c1, c2, c3, c4, c5, c6):
        b.check(f())
    b.summary([
        "A rolling ball also spins, so its kinetic energy is 1/2 (1 + k) m v^2 and its speed after a drop is sqrt(2 g h / (1 + k)).",
        "A solid ball has k = 0.4 and reaches about 84.5 percent of sqrt(2gh); a thin hollow shell has k = 2/3 and is slower still.",
        "On a straight slope a = g sin(theta) / (1 + k) with sin(theta) = rise / length along the track.",
        "For the same shape, mass and radius cancel: big and small solid balls roll together. Hollow arrives after solid.",
    ], "Next: where the rest of the energy goes, friction and rolling resistance.")
    return b.done()
