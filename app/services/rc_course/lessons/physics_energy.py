"""Unit 2, lesson 1: potential and kinetic energy on a gravity track (rules 1, 3.a, 3.e, 6.b)."""
from __future__ import annotations

import math

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course.lessons._h_c import choice_cp, g, num_cp

SLUG = "rc-physics-energy"
SEQ = 10
TITLE = "Height Is the Fuel: Potential and Kinetic Energy"
SUMMARY = ("Gravitational potential energy mgh, kinetic energy, conservation of energy and the frictionless speed "
           "sqrt(2gh): what they predict, what they leave out, and why this event is scored on time and not speed.")
RULES = ["1", "3.a", "3.e", "6.b"]
CONTESTED: list[dict] = []


def _profile():
    xs = [0, 10, 20, 30, 40, 50, 60, 70, 80]
    hs = [40, 34, 26, 20, 22, 15, 9, 12, 5]       # track height in cm; release at 40 cm
    return xs, hs


def _fig_profile(figs):
    pl = C.plt()
    xs, hs = _profile()
    m_kg = 0.008
    h0 = hs[0]
    fine = [i * 0.5 for i in range(0, 161)]
    hf = [_interp(xs, hs, x) for x in fine]
    pe = [m_kg * D.G * h / 100 * 1000 for h in hf]
    tot = m_kg * D.G * h0 / 100 * 1000
    ke = [tot - p for p in pe]
    fig, ax = figs.new(8.0, 5.2)
    ax.plot(fine[:161], pe, color=C.C_BLUE, lw=2.2, label="Potential energy (mJ)")
    ax.plot(fine[:161], ke, color=C.C_ORANGE, lw=2.2, label="Kinetic energy (mJ)")
    ax.axhline(tot, color=C.C_INK, ls="--", lw=1.4, label=f"Total = {tot:.1f} mJ (no losses)")
    ax.set_xlim(0, 80)
    ax.set_xlabel("Position along the track (cm)")
    ax.set_ylabel("Energy of an 8 g ball (mJ)")
    ax.set_title("Energy trades back and forth, and the total stays fixed")
    ax.legend(loc="center right", fontsize=9)
    return figs.save(fig, "profile", alt="Line graph of potential, kinetic and total energy of a 0.008 kg ball along an 80 cm track that starts at 40 cm high: potential energy falls and rises with the track height while kinetic energy mirrors it and the total stays at 31.4 millijoules.",
                     label="Energy along a track", note="Hypothetical 8 g ball released from rest at 40 cm. The track rises again at 40 cm and 70 cm, and the ball never climbs above its release height.",
                     generator="m g h from the track heights; kinetic = total - potential", data={"heights": hs})


def _interp(xs, ys, x):
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            t = (x - xs[i]) / (xs[i + 1] - xs[i])
            return ys[i] + t * (ys[i + 1] - ys[i])
    return ys[-1]


def _fig_bars(figs):
    fig, ax = figs.new(8.0, 5.0)
    hs = [10, 20, 30, 40, 50, 60]
    m = 0.008
    pe = [D.pe_joules(m, h / 100) * 1000 for h in hs]
    bars = ax.bar([str(h) for h in hs], pe, color=C.C_BLUE)
    for r, h in zip(bars, hs):
        ax.text(r.get_x() + r.get_width() / 2, r.get_height() + 0.8, f"{D.v_drop(h / 100):.2f} m/s", ha="center", fontsize=9)
    ax.set_xlabel("Release height above the bottom (cm)")
    ax.set_ylabel("Stored energy of an 8 g ball (mJ)")
    ax.set_title("Twice the height, twice the energy, but only 1.41 times the speed")
    ax.set_ylim(0, max(pe) + 8)
    return figs.save(fig, "heights", alt="Bar chart of the gravitational potential energy of an 8 gram ball released from 10, 20, 30, 40, 50 and 60 centimeters, from 7.8 to 47.0 millijoules, with the frictionless sliding speed written above each bar from 1.40 to 3.43 meters per second.",
                     label="Energy and speed against release height", note="Speeds above the bars are the frictionless sliding speed sqrt(2gh), which a rolling ball does not reach (next lesson).",
                     generator="derive.pe_joules and derive.v_drop")


def build(figs):
    b = C.LessonBuilder(SLUG, TITLE, 2, SEQ, SUMMARY, RULES, figs, minutes=20)
    b.opening("Physics", "The only fuel on the track is height",
              "Rule 3.e says the ball may use only its own gravitational potential energy at the ready-to-run position. "
              "Rule 6.b defines that energy as stored energy an object has because of its position. Everything the ball does "
              "after the pencil comes off is that stored energy being spent. In this lesson you compute how much energy a ball "
              "holds, how fast it could go if nothing slowed it, and why this event is not about speed at all.", ["3.e", "6.b"])
    b.cards("The two kinds of energy",
            "Use SI units: mass in kilograms, height in meters, speed in meters per second, energy in joules. Use g = 9.8 m/s^2.", [
                ("Gravitational potential energy", "Energy of position (rule 6.b)",
                 "U = m g h, with h measured up from a level you choose. A 10 g ball (0.010 kg) held 30 cm (0.30 m) above the bottom holds 0.010 x 9.8 x 0.30 = 0.0294 J, which is 29.4 millijoules (mJ)."),
                ("Kinetic energy", "Energy of motion", "For a ball that slides without spinning, K = 1/2 m v^2. Spinning adds a second part, which the next lesson handles."),
                ("Conservation of energy", "Nothing is created", "With no losses, potential plus kinetic energy stays the same. What the ball loses in height it gains as motion. Real tracks lose some, a story for the friction lesson."),
                ("Speed from a drop", "Cancel the mass", "Set m g h = 1/2 m v^2. The mass cancels, so v = sqrt(2 g h). This is the speed of an object that slides with no friction or falls freely. It assumes no spin and no losses."),
            ], ["6.b", "3.e"])
    xs, hs = _profile()
    f1 = _fig_profile(figs)
    f2 = _fig_bars(figs)
    b.gallery("Energy along a track, and energy against height",
              "In the first drawing the total never changes: the ball can never rise above where it started. In the second, notice how slowly speed grows when height doubles.", [f1, f2], ["6.b"])
    b.cards("Height, not shape, sets the speed; shape sets the time",
            "Under the frictionless model the speed at any point depends only on how far the ball has dropped, not on the path it took. Two tracks with the same drop give the same speed at the bottom.", [
                ("Same drop, same speed", "Compare end speeds", "A short steep track and a long gentle one that both drop 30 cm give the ball the same energy at the bottom, so the same ideal speed of 2.42 m/s."),
                ("Different path, different time", "Compare run times", "The gentle track makes the ball speed up slowly, so it spends much longer on the way. Time depends on the path."),
                ("Why the event scores time", "Rules 1 and 3.a", "The goal is a ball that travels from the Start Line to the Finish Line in as close to the Target Time as possible. Since the speed gained from the drop is fixed, the design problem is spending the energy slowly, over a long path, and landing on a chosen time."),
                ("A ball never rises above its release height", "Check the track", "If the total energy is m g h0, the ball cannot reach a point higher than h0. Every hill after the start must be lower than the release point."),
            ], ["1", "3.a"])

    b.worked("Worked example: energy and ideal speed of a released ball",
             "A ball of mass 5.0 g is released from rest 30 cm above the bottom of a frictionless track. How much energy does it hold, and what speed would it reach at the bottom if it slid with no spin?",
             ["Convert to SI: m = 0.0050 kg, h = 0.30 m.",
              f"Potential energy U = m g h = 0.0050 x 9.8 x 0.30 = {D.pe_joules(0.005, 0.3) * 1000:.1f} mJ (rule 6.b).",
              "At the bottom all of it is kinetic: 1/2 m v^2 = m g h, so v = sqrt(2 g h).",
              f"v = sqrt(2 x 9.8 x 0.30) = {D.v_drop(0.30):.2f} m/s. The mass 5.0 g cancelled and never mattered for the speed."],
             kind="C.v_slide", inputs={"h_cm": 30}, answer=D.v_drop(0.30), rules=["6.b"])

    # --- checkpoints
    def c_pe():
        m_g, h_cm = 12, 25
        key = m_g / 1000 * D.G * h_cm / 100 * 1000
        wr = [(m_g / 1000 * D.G * h_cm * 1000, "Height left in centimeters instead of meters."),
              (m_g * D.G * h_cm / 100 * 1000, "Mass left in grams instead of kilograms."),
              (m_g / 1000 * h_cm / 100 * 1000, "Forgot to multiply by g."),
              (key / 2, "Used 1/2 m g h; the 1/2 belongs to kinetic energy, not to U = m g h.")]
        return num_cp(b, f"{SLUG}-c1", "Stored energy", f"A ball has mass {m_g} g and is held {h_cm} cm above the bottom of the track. Use g = 9.8 m/s^2. How much gravitational potential energy does it hold relative to the bottom?",
                      key, wr, 1, "mJ", f"U = m g h = {m_g / 1000} x 9.8 x {h_cm / 100} J = {key:.1f} mJ.", "recall", "C.pe", {"m_g": m_g, "h_cm": h_cm}, ["6.b"])

    def c_v():
        h = 40
        key = D.v_drop(h / 100)
        wr = [(math.sqrt(D.G * h / 100), "Dropped the 2: sqrt(g h) comes from 1/2 m v^2 = m g h / 2."),
              (2 * D.G * h / 100, "Forgot the square root: that is v^2, not v."),
              (math.sqrt(2 * D.G * h), "Height used in centimeters instead of meters."),
              (D.G * h / 100, "Treated m g h as a speed.")]
        return num_cp(b, f"{SLUG}-c2", "Speed from a drop", f"A ball slides, with no friction and no spin, from rest down a track that drops {h} cm. Use g = 9.8 m/s^2. What is its speed at the bottom?",
                      key, wr, 2, "m/s", f"v = sqrt(2 g h) = sqrt(2 x 9.8 x {h / 100}) = {key:.2f} m/s.", "application", "C.v_slide", {"h_cm": h}, ["6.b"])

    def c_h():
        v = 1.5
        key = v * v / (2 * D.G) * 100
        wr = [(v * v / D.G * 100, "Left out the 2 in h = v^2 / (2 g)."),
              (v / (2 * D.G) * 100, "Did not square the speed."),
              (v * v / 2 * 100, "Forgot to divide by g."),
              (v * v / (2 * D.G), "Left the answer in meters when asked for centimeters.")]
        return num_cp(b, f"{SLUG}-c3", "Height for a speed", f"With no friction and no spin, how far must a ball drop to reach a speed of {v} m/s? Use g = 9.8 m/s^2.",
                      key, wr, 1, "cm", f"h = v^2 / (2 g) = {v}^2 / (2 x 9.8) = {key / 100:.4f} m = {key:.1f} cm.", "application", "C.h_from_v", {"v": v}, ["6.b"])

    def c_frac():
        h0, h1 = 30, 12
        key = (h0 - h1) / h0 * 100
        wr = [(h1 / h0 * 100, "That is the fraction still stored as potential energy."),
              (float(h0 - h1), "Used the height difference in centimeters as a percent."),
              (h0 / h1 * 100, "Inverted the ratio.")]
        return num_cp(b, f"{SLUG}-c4", "Energy split", f"A ball is released from rest at 30 cm and has rolled down to a point 12 cm above the bottom. Assuming no losses, what percent of its total energy is now kinetic?",
                      key, wr, 0, "percent", f"Potential energy is proportional to height. It fell from 30 cm to 12 cm, so (30 - 12) / 30 = {key:.0f} percent of the energy has become kinetic.", "application", "C.energy_frac", {"h0_cm": h0, "h1_cm": h1}, ["6.b"])

    def c_path():
        drop, la, lb = 30, 60, 200
        slower = "B" if lb > la else "A"
        key = f"The speeds at the bottom are equal; Track {slower} takes longer"
        other = "A" if slower == "B" else "B"
        wr = [(f"Track {other} reaches a higher speed because it is shorter", "A shorter path does not give extra energy: speed depends on the drop, not the path length."),
              (f"Track {slower} reaches a higher speed because it has more distance to speed up", "More distance does not give more energy; the energy is set by the drop."),
              ("Both the speeds and the times are equal, because the drop is equal", "Equal drops give equal ideal speeds, but the gentler slope takes longer.")]
        return choice_cp(b, f"{SLUG}-c5", "Two tracks, one drop",
                         f"Track A is a straight ramp whose path is 60 cm long and Track B is a straight ramp whose path is 200 cm long (path lengths, not device sizes). Both drop 30 cm, both start from rest, and both are frictionless with no spin. Which statement is correct?",
                         key, wr, f"Both drops are 30 cm, so both speeds are sqrt(2 x 9.8 x 0.30) = sqrt(5.88) = {D.v_drop(0.3):.3f} m/s. The longer ramp is gentler, so the acceleration is smaller and the time is longer.",
                         "transfer", "C.path_compare", {"drop_cm": drop, "len_a_cm": la, "len_b_cm": lb}, slower, ["3.a"])

    def c_avg():
        L, T = 270, 45
        key = L / T
        wr = [(T / L, "Inverted: that is seconds per centimeter."), (L * T / 100, "Multiplied length and time."),
              (L / T / 100, "Converted to meters per second by mistake but labeled cm/s."), (L / (2 * T), "Divided by twice the time.")]
        return num_cp(b, f"{SLUG}-c6", "Speed the Target Time asks for",
                      f"A track path is {L} cm long and the Target Time is {T} s. What average speed must the ball have if it is to arrive right on the Target Time?",
                      key, wr, 1, "cm/s", f"Average speed = path length / time = {L} / {T} = {key:.1f} cm/s. The device must fit in a 30 x 80 x 60 cm envelope (rule 3.b), so a path this long has to wind or bend within it, for example by switchbacks.", "transfer", "C.avg_speed", {"L_cm": L, "T_s": T}, ["3.a"])

    for f in (c_pe, c_v, c_h, c_frac, c_path, c_avg):
        b.check(f())
    b.summary([
        "Gravitational potential energy is m g h (rule 6.b); the ball's only fuel is the energy it holds at the ready-to-run position (rule 3.e).",
        "With no losses the total energy is fixed, so the ball can never rise above its release height.",
        "A sliding object with no spin reaches sqrt(2 g h) after a drop h, independent of mass and path. A rolling ball is slower; see the next lesson.",
        "Speed at the bottom is set by the drop. Run Time is set by the path. The event scores Run Time (rule 5.e), so a design spreads the energy over time.",
    ], "Next: why a rolling ball is slower than a sliding one.")
    return b.done()
