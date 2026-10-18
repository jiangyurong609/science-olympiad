"""Unit 2, lesson 4: slopes, run times and why a Target Time of 30 to 60 s needs a long path (rules 3.a, 3.b, 4.c, 5.e)."""
from __future__ import annotations

import math

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course.lessons._h_c import choice_cp, num_cp

SLUG = "rc-physics-slopes-time"
SEQ = 13
TITLE = "Slopes and Time: Why Gravity Alone Needs a Long Path"
SUMMARY = ("Acceleration and time on a slope, tracks made of several segments, and the surprising result that a "
           "45 second run from one short ramp is possible on paper but impractical and extremely sensitive, so the time is better built from path length and slow sections.")
RULES = ["3.a", "3.b", "4.c", "5.e"]
CONTESTED: list[dict] = []
K = D.K_SOLID


def seg_times(segments, k=K):
    """[(t, v_end, a, s)] for segments given as (rise_cm, length_cm), entry speed carried along."""
    out, v = [], 0.0
    for rise, ln in segments:
        a = D.accel_slope(rise, ln, k)
        t = D.slope_time(ln / 100, a, v)
        out.append((t, v + a * t, a, ln / 100, v))
        v += a * t
    return out


def _fig_angle(figs):
    fig, ax = figs.new(8.0, 5.2)
    angles = [10 ** (e / 40.0) for e in range(-120, 60)]     # 0.001 to ~31 degrees
    ts = [D.slope_time(1.0, D.G * math.sin(math.radians(a)) / (1 + K)) for a in angles]
    ax.plot(angles, ts, color=C.C_BLUE, lw=2.2)
    ax.axhspan(30, 60, color=C.C_ORANGE, alpha=0.25)
    ax.text(0.03, 64, "Target Times 30 to 60 s (rule 4.c)", color=C.C_ORANGE, fontsize=9)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Slope angle (degrees, log scale)")
    ax.set_ylabel("Time to roll 1.00 m from rest (s, log scale)")
    ax.set_title("A 30 to 60 s roll on 1 m needs 0.005 to 0.02 degrees")
    return figs.save(fig, "angle", alt=f"Log-log graph of the time for a solid ball to roll 1 meter from rest against slope angle from 0.001 to 30 degrees: the time falls from about {ts[0]:.0f} seconds at 0.001 degrees to {ts[-1]:.1f} seconds at 30 degrees, and the 30 to 60 second Target Time band is crossed by the curve between about 0.005 and 0.02 degrees.",
                     label="Time on a 1 m slope against slope angle", note="Solid ball, k = 0.4, no losses. The shaded band is the Target Time range of rule 4.c.",
                     generator="derive.slope_time with a = g sin(theta)/(1+k)")


def _fig_three(figs):
    segs = [(6, 60), (0.2, 150), (3, 40)]
    rows = seg_times(segs)
    fig, ax = figs.new(8.0, 5.0)
    t0 = 0.0
    cols = [C.C_BLUE, C.C_ORANGE, C.C_GREEN]
    for (t, vend, a, s, v0), col, (rise, ln) in zip(rows, cols, segs):
        ts = [t * i / 60 for i in range(61)]
        vs = [v0 + a * x for x in ts]
        ax.plot([t0 + x for x in ts], [v * 100 for v in vs], color=col, lw=2.4, label=f"Segment: {rise:g} cm rise over {ln} cm")
        t0 += t
    ax.set_xlabel("Time since release (s)")
    ax.set_ylabel("Speed (cm/s)")
    ax.set_title(f"Three segments, one run of {t0:.1f} s")
    ax.legend(fontsize=9, loc="upper left")
    return figs.save(fig, "three", alt=f"Line graph of speed against time for a solid ball on a three-segment track (6 cm rise over 60 cm, 0.2 cm over 150 cm, 3 cm over 40 cm): speed climbs fast, then slowly on the nearly flat middle piece, then climbs again on the last piece, for a total run of {t0:.1f} seconds.",
                     label="Speed against time on a three-segment track", note="Each segment starts at the speed the last one ended with. The middle, nearly level piece takes most of the time.",
                     generator="derive.accel_slope and derive.slope_time segment by segment")


def build(figs):
    b = C.LessonBuilder(SLUG, TITLE, 2, SEQ, SUMMARY, RULES, figs, minutes=22)
    b.opening("Physics", "Time is the thing you design",
              "Rule 5.e scores the Run Time against a Target Time between 30 s and 60 s (rule 4.c). The envelope in rule 3.b is only 80 cm long, 30 cm wide and 60 cm high. "
              "You will see in this lesson that one short ramp could give such a time only with a slope too small to build or level reliably, so the time is better built into the path.", ["5.e", "3.b", "4.c"])
    b.cards("From a slope to a time",
            "Three formulas turn a track drawing into a Run Time, the quantity that rule 5.e scores. Use SI units and g = 9.8 m/s^2.", [
                ("Slope", "Rise over length", "For a straight piece with rise s_r and length L along the track, sin(theta) = rise / L. For gentle slopes the angle in radians is about rise / L."),
                ("Acceleration", "Rolling ball", "a = g sin(theta) / (1 + k), with k = 0.4 for a solid ball. It is constant on a straight piece."),
                ("Time from rest", "Constant acceleration", "t = sqrt(2 L / a). From an entry speed v0, t = (-v0 + sqrt(v0^2 + 2 a L)) / a."),
                ("A track of segments", "Carry the speed forward", "Compute each piece in turn. The end speed of one piece is the entry speed of the next, and the Run Time is the sum of the piece times."),
            ], ["5.e"])
    b.cards("The surprising result: gravity alone makes a fast run",
            "Average speed is path length divided by time. A ball that must take 45 s over a short path has to move very slowly.", [
                ("One straight ramp", "The slope the Target Time needs", "For a 45 s run on a straight ramp 80 cm long, the acceleration must be 2L/t^2 = 0.00079 m/s^2. For a solid ball that is a rise of only 0.09 mm, less than the thickness of a sheet of printer paper (about 0.1 mm)."),
                ("Rolling resistance changes the story", "Losses decide the slope", "A real ball stalls unless the slope is steeper than Crr (last lesson). With a hypothetical Crr of 0.01, that threshold alone is 8 mm over 80 cm. The leftover slope that produces motion is tiny, so the run time is extremely sensitive to small changes."),
                ("So where does 45 s come from?", "Path length and slow sections", "To fill a 30 to 60 s Target Time (rule 4.c) the ball needs a long path folded inside the 80 cm by 30 cm by 60 cm box (rule 3.b), gentle slopes, or sections that waste energy. Which ones you pick is a design choice; later lessons show how to tune it."),
                ("Run Time is what scores", "Rule 5.e", "Speed at the finish earns nothing. Only how close the Run Time lands to the Target Time earns Time Score, so the right question for any piece of track is how many seconds it adds."),
            ], ["4.c", "3.b", "5.e"])
    f1, f2 = _fig_angle(figs), _fig_three(figs)
    b.gallery("Time against slope, and a three-segment run", "In the first drawing see how far left the shaded band sits. In the second, find the piece that uses most of the time.", [f1, f2], ["4.c", "5.e"])

    T, L = 45, 80
    a = 2 * (L / 100) / T ** 2
    rise_mm = a * (1 + K) * (L / 100) / D.G * 1000
    b.worked("Worked example: the slope for a 45 s ramp",
             "Rule 4.c allows a Target Time of 45 s. A solid ball (k = 0.4) rolls from rest down one straight ramp 80 cm long, with no losses. How much must the ramp rise, so the run takes exactly 45 s?",
             [f"t = sqrt(2 L / a), so a = 2 L / t^2 = 2 x 0.80 / 45^2 = {a:.5f} m/s^2.",
              "a = g sin(theta) / (1 + k), so sin(theta) = a (1 + k) / g.",
              f"sin(theta) = {a:.5f} x 1.4 / 9.8 = {a * 1.4 / 9.8:.6f}.",
              f"Rise = sin(theta) x 0.80 m = {rise_mm:.3f} mm. Possible on paper, but too small to build or level by eye. A rise only 0.01 mm too high ({0.01 / rise_mm * 100:.0f} percent more) shortens the run by about {(1 - 1 / math.sqrt(1 + 0.01 / rise_mm)) * 100:.1f} percent, so the time is better built from path length and slow sections."],
             kind="C.req_rise", inputs={"len_cm": L, "T_s": T, "k": K}, answer=rise_mm, rules=["4.c", "5.e"])
    crr = 0.01
    lo, hi = 1e-9, 0.5
    for _ in range(200):
        mid = (lo + hi) / 2
        th = math.atan(mid)
        a_net = D.G * (math.sin(th) - crr * math.cos(th)) / (1 + K)
        if a_net < a:
            lo = mid
        else:
            hi = mid
    rise2 = (lo + hi) / 2 * (L * 10)       # tan(theta) x 80 cm in mm; gentle slope: rise ~ tan x length
    b.worked("Worked example: the same ramp with rolling resistance",
             "Suppose Crr = 0.01 (hypothetical) on the same 80 cm ramp and the same 45 s target (rule 4.c). What rise does the ball need now, and how much does the time change if the ramp is 0.1 mm too high?",
             [f"The ball needs the same net acceleration, {a:.5f} m/s^2, but now g (sin(theta) - Crr cos(theta)) / (1 + k) must equal it.",
              f"Solving gives a rise of about {rise2:.2f} mm: almost all of it is just the rise that cancels rolling resistance.",
              f"Raise the ramp by 0.1 mm. The net slope grows by {0.1 / (L * 10):.6f}; the net acceleration goes from {a:.5f} to {a + D.G * 0.1 / (L * 10) / (1 + K):.5f} m/s^2.",
              f"The time becomes sqrt(2 x 0.80 / that) = {math.sqrt(2 * 0.8 / (a + D.G * 0.1 / (L * 10) / (1 + K))):.1f} s instead of 45 s. A 0.1 mm error costs several seconds. A single gentle ramp can reach the Target Time on paper, but it is extremely sensitive to tiny errors, so path length and slow sections are the better way to build the time."],
             kind="C.req_rise_loss", inputs={"len_cm": L, "T_s": T, "k": K, "crr": crr}, answer=rise2, rules=["4.c", "5.e"])

    def c1():
        rise, ln = 2.5, 125
        key = D.accel_slope(rise, ln, K)
        wr = [(D.G * rise / ln, "Used the sliding acceleration g sin(theta) and ignored the spin."),
              (D.G * rise / ln * (1 + K), "Multiplied by (1 + k) instead of dividing."),
              (D.G * rise / ln * (1 - K), "Used (1 - k) in place of 1/(1 + k)."),
              (D.G * rise / 100, "Divided by 100 instead of the length along the track.")]
        return num_cp(b, f"{SLUG}-c1", "Acceleration on a gentle ramp", f"A solid ball (rolling without slipping, k = I/(m r^2) = 0.4) rolls downhill on a straight ramp whose top is {rise} cm higher than its bottom, over {ln} cm of track. Use g = 9.8 m/s^2. What is its acceleration?",
                      key, wr, 3, "m/s^2", f"a = g (rise / length) / (1 + k) = 9.8 x {rise / ln} / 1.4 = {key:.3f} m/s^2.", "application", "C.a_slope", {"rise_cm": rise, "len_cm": ln, "k": K}, ["5.e"])

    def c2():
        rise, ln = 2, 150
        a_ = D.accel_slope(rise, ln, K)
        key = D.slope_time(ln / 100, a_)
        wr = [(math.sqrt(ln / 100 / a_), "Dropped the 2 in t = sqrt(2 L / a)."),
              (2 * ln / 100 / a_, "Used t = 2 L / a."),
              (D.slope_time(ln / 100, D.G * rise / ln), "Used the sliding acceleration; the spin makes the ball slower."),
              (ln / 100 / a_ ** 0.5 / 2, "Used L / (2 sqrt(a)), which is not the kinematic formula.")]
        return num_cp(b, f"{SLUG}-c2", "Time down a ramp", f"A solid ball (rolling without slipping, k = I/(m r^2) = 0.4) is released from rest at the top of a straight downhill ramp {ln} cm long, measured along the track, whose top is {rise} cm higher than its bottom. Use g = 9.8 m/s^2. How long does it take to roll the whole ramp?",
                      key, wr, 2, "s", f"a = {a_:.4f} m/s^2, so t = sqrt(2 x {ln / 100} / {a_:.4f}) = {key:.2f} s.", "application", "C.t_slope", {"rise_cm": rise, "len_cm": ln, "k": K}, ["5.e"])

    def c3():
        segs = [(6, 60), (0.2, 150), (3, 40)]
        rows = seg_times(segs)
        key = sum(r[0] for r in rows)
        rest_sum = sum(D.slope_time(ln / 100, D.accel_slope(r, ln, K)) for r, ln in segs)
        total_rise, total_len = sum(r for r, _ in segs), sum(ln for _, ln in segs)
        one = D.slope_time(total_len / 100, D.accel_slope(total_rise, total_len, K))
        wr = [(rest_sum, "Restarted from rest on every segment; the ball keeps the speed it had at the end of the last piece."),
              (one, "Treated the whole track as one straight ramp of the average slope."),
              (max(r[0] for r in rows), "Took only the longest segment's time instead of the sum.")]
        return num_cp(b, f"{SLUG}-c3", "Three-piece track", "A solid ball (rolling without slipping, k = I/(m r^2) = 0.4) is released from rest at the top of a track made of three straight pieces, each of constant slope, that all run downhill, with no losses. Piece 1 drops 6 cm over 60 cm of track, piece 2 drops 0.2 cm over 150 cm, and piece 3 drops 3 cm over 40 cm (lengths measured along the track). Use g = 9.8 m/s^2. Each piece starts at the speed the last piece ended with. What is the total time from rest to the bottom of piece 3?",
                      key, wr, 1, "s", "Compute each piece with a = g (drop / length) / (1 + k) and t = (-v0 + sqrt(v0^2 + 2 a L)) / a, carrying the end speed forward. Accelerations " + ", ".join(f"{r[2]:.4f} m/s^2" for r in rows) + ". Entry speeds " + ", ".join(f"{r[4]:.2f} m/s" for r in rows) + "; piece times about " + ", ".join(f"{r[0]:.2f} s" for r in rows) + f"; total about {key:.1f} s.",
                      "transfer", "C.composite", {"segments": segs, "k": K}, ["5.e"])

    def c4():
        T_, L_ = 40, 60
        a_ = 2 * (L_ / 100) / T_ ** 2
        key = a_ * (1 + K) * (L_ / 100) / D.G * 1000
        wr = [(a_ * (L_ / 100) / D.G * 1000, "Left out the (1 + k) factor for the spin."),
              (2 * (L_ / 100) / T_ * (1 + K) * (L_ / 100) / D.G * 1000, "Used a = 2 L / t instead of 2 L / t^2."),
              ((L_ / 100) / T_ ** 2 * (1 + K) * (L_ / 100) / D.G * 1000, "Dropped the 2 in a = 2 L / t^2."),
              (key * 10, "Slipped a factor of ten converting meters to millimeters.")]
        return num_cp(b, f"{SLUG}-c4", "Rise for a target time", f"With no losses, a solid ball (rolling without slipping, k = I/(m r^2) = 0.4) is released from rest at the top of one straight downhill ramp {L_} cm long, measured along the track, and must reach the bottom in exactly {T_} s. Use g = 9.8 m/s^2. About how much must the ramp rise?",
                      key, wr, 3, "mm", f"a = 2 L / t^2 = {a_:.6f} m/s^2; rise = a (1 + k) L / g = {key:.3f} mm.", "transfer", "C.req_rise", {"len_cm": L_, "T_s": T_, "k": K}, ["4.c", "5.e"])

    def c5():
        ta = [(5, 80), (5, 80)]
        tb = [(8, 60), (2, 100)]
        sa, sb = sum(r[0] for r in seg_times(ta)), sum(r[0] for r in seg_times(tb))
        if abs(sa - sb) / max(sa, sb) < 0.05:
            raise D.Refuse("tracks too close in time")
        slower = "A" if sa > sb else "B"
        other = "B" if slower == "A" else "A"
        return choice_cp(b, f"{SLUG}-c5", "Which track is slower?",
                         "A solid ball (rolling without slipping, k = I/(m r^2) = 0.4) is released from rest at the top of each of two downhill tracks, with no losses. Each piece is a straight segment of constant slope. Track A has two pieces: a drop of 5 cm over 80 cm of track, then a drop of 5 cm over 80 cm. Track B has two pieces: a drop of 8 cm over 60 cm, then a drop of 2 cm over 100 cm. Each piece starts at the speed the last one ended with. Which track gives the longer run time?",
                         f"Track {slower} takes longer", [(f"Track {other} takes longer", "Looking at one piece is not enough; the sum of the piece times, with the speed carried forward, decides."),
                                            ("They take the same time because both drop 10 cm in total", "Equal total drops give equal end speeds, not equal times."),
                                            ("The time cannot be found without the ball's mass", "Mass cancels from the motion of a rolling ball.")],
                         "Piece times with entry speeds carried forward: Track A " + " + ".join(f"{r[0]:.2f} s" for r in seg_times(ta)) + f" = {sa:.2f} s; Track B " + " + ".join(f"{r[0]:.2f} s" for r in seg_times(tb)) + f" = {sb:.2f} s. Track {slower} takes longer.", "transfer", "C.slower_track", {"a": ta, "b": tb, "k": K}, slower, ["5.e"])

    def c6():
        v_, T_ = 3.2, 40
        key = v_ * T_
        wr = [(T_ / v_, "Divided time by speed; that gives seconds per centimeter squared, not a length."),
              (v_ * T_ / 2, "Halved the product for no reason."),
              (v_ * T_ * 10, "Slipped a factor of ten.")]
        return num_cp(b, f"{SLUG}-c6", "Path length for a speed", f"A design is expected to move the ball at an average of {v_} cm/s. The Target Time is {T_} s. How long must the path be, in centimeters, for the run to land on the Target Time?",
                      key, wr, 0, "cm", f"Path length = average speed x time = {v_} x {T_} = {key:.0f} cm. The device must fit in a 30 x 80 x 60 cm envelope (rule 3.b), so a path this long has to wind or bend within it, for example by switchbacks.", "application", "C.path_for_time", {"v_cm_s": v_, "T_s": T_}, ["3.b", "4.c"])

    for f in (c1, c2, c3, c4, c5, c6):
        b.check(f())
    b.summary([
        "On a straight piece a = g sin(theta) / (1 + k) and t = sqrt(2 L / a) from rest; for a track of pieces, carry the end speed forward and add the times.",
        "A 30 to 60 s Target Time (rule 4.c) is very slow. One short ramp would need a rise under a millimeter, and rolling resistance makes the time hypersensitive to tiny changes.",
        "The 80 cm by 30 cm by 60 cm envelope (rule 3.b) means the path must be folded: path length = average speed x time.",
        "Only Run Time scores (rule 5.e), so judge every piece of track by the seconds it adds.",
    ], "Next: curves, steps in the track and rail spacing.")
    return b.done()
