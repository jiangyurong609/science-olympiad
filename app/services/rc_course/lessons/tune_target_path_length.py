"""Unit 3, lesson 19: the Target Time is a range to design for; time = path length / average speed."""
from __future__ import annotations

import math

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course.lessons import _h_e as H

SLUG = "rc-tune-target-and-path-length"
SEQ = 19
TITLE = "Designing for a Target Time You Do Not Know Yet"
SUMMARY = ("The Target Time is revealed just before set-up, so the device is built to cover a range. Time is path "
           "length divided by average speed, and a short box needs long, slow track to reach 30 to 60 seconds.")
RULES = ["4.c", "4.c.reveal", "4.e", "3.b", "3.g", "5.d", "4.d"]
CONTESTED = []

K = D.K_SOLID


def _slope_rise_um(s_m, T, k=K):
    a = 2.0 * s_m / (T * T)
    return s_m * a * (1.0 + k) / D.G * 1e6


def _composite(segs):
    return sum(l / v for l, v, _ in segs)


def _fig_speed(figs):
    pl = C.plt()
    fig, ax = figs.new(8.0, 5.2)
    Ts = list(range(30, 61))
    cols = [C.C_BLUE, C.C_GREEN, C.C_ORANGE, C.C_PURPLE]
    for L, col in zip([200, 300, 400, 600], cols):
        ax.plot(Ts, [L / t for t in Ts], color=col, lw=2.2, label=f"path {L / 100:g} m")
    ax.set_xlabel("Target Time (s)")
    ax.set_ylabel("Required average speed (cm/s)")
    ax.set_title("Average speed needed to take the whole Target Time")
    ax.legend(title="Length of track the ball travels")
    ax.set_ylim(0, 22)
    return figs.save(fig, "speed", alt="Four curves of required average speed in centimeters per second against Target Time from 30 to 60 seconds for paths of 2, 3, 4 and 6 meters; longer paths need higher speeds and every curve falls as the Target Time grows.",
                     label="Average speed needed for a Target Time", note="Speed = path length / Target Time. A 3 m path at 45 s needs about 6.7 cm/s.",
                     generator="L / T for four path lengths over T = 30..60 s")


def _fig_budget(figs, segs, target):
    fig, ax = figs.new(8.0, 3.8)
    left = 0.0
    cols = [C.C_BLUE, C.C_ORANGE, C.C_GREEN, C.C_PURPLE, C.C_GOLD]
    for (l, v, name), col in zip(segs, cols):
        t = l / v
        ax.barh([0], [t], left=left, color=col, edgecolor="white")
        if t >= 8:
            ax.text(left + t / 2, 0, f"{name}\n{t:.1f} s", ha="center", va="center", color="white", fontsize=8.5, fontweight="bold")
        else:
            ax.annotate(f"{name}\n{t:.1f} s", (left + t / 2, -0.4 if left < 5 else -0.4), xytext=(left + t / 2, -0.52), ha="center", va="top", color=col, fontsize=8.5, fontweight="bold",
                        arrowprops={"arrowstyle": "-", "color": col})
        left += t
    ax.axvline(target, color=C.C_RED, ls="--", lw=1.8)
    ax.text(target - 0.4, 0.5, f"Target Time {target} s", color=C.C_RED, ha="right")
    ax.set_xlim(0, max(left, target) + 4)
    ax.set_ylim(-0.95, 0.65)
    ax.set_yticks([])
    ax.set_xlabel("Time since Go (s)")
    ax.set_title(f"A time budget: segments add up to {left:.1f} s")
    return figs.save(fig, "budget", alt=f"Stacked horizontal bar showing four track segments of one design (start drop, slow trough, switchbacks, run-out) adding up to {left:.1f} seconds, with a dashed line at the {target} second Target Time.",
                     label="Where the Run Time is spent", note="Each bar length is segment length divided by its average speed.",
                     generator="sum of length/speed over segments")


def build(figs: C.Figures) -> C.Lesson:
    b = C.LessonBuilder(SLUG, TITLE, 3, SEQ, SUMMARY, RULES, figs, minutes=22)
    rng = b.rng_for("cp")

    b.opening("Tuning", "A clock you cannot see until the day",
              "The Target Time is between 30 s and 60 s and is revealed just before your team sets up (rule 4.c). You cannot build for one "
              "number. You build for a range, then adjust on the day. This lesson shows why a gravity track in a box that is at most "
              "80 cm long (rule 3.b) must be built from slow track and long paths, and how to add up a time budget that you can tune.", ["4.c", "3.b"])
    b.cards("What the rules give you to plan with",
            "Three rules decide how a team plans for time. Read each one before you pick a design.", [
                ("Revealed late (rule 4.c)", "When do you learn the target?", "The exact Target Time is chosen by the Event Supervisor and revealed just before the team sets up. It is the same for all teams."),
                ("Legal values (rule 4.c)", "Which targets are possible?", "From 30 s to 60 s, in 5 s steps at Regional, 2 s at State and 1 s at National tournaments."),
                ("Change allowed (rule 4.e)", "What can change between runs?", "You may modify the track, add or remove parts of track, swap the ball and level the device before each run. You may not change the Start and Finish Lines."),
                ("Fixed lines (rule 3.g)", "What cannot move?", "The relative positions of the Start Line and the Finish Line must not change after impound."),
            ], ["4.c", "4.c.reveal", "4.e", "3.g"])
    b.cards("Time is length divided by speed",
            "Whatever the ball does, the Run Time (judged against the Target Time of rule 4.c) is the length of track it travels divided by its average speed. This is bookkeeping, not a theory, "
            "so it is always true.", [
                ("Path length L", "How far does the ball really travel?", "Measure along the track, not straight across the device. Every switchback and curve adds to L."),
                ("Average speed v", "Total distance over total time", "v = L / T, where T is the Run Time. If the ball must take 45 s over 300 cm, the average speed is about 6.7 cm/s."),
                ("Target Time T", "What you aim for", "Rearranged: the average speed a design needs is L / T. Longer paths need faster average speeds for the same T."),
            ], ["4.c"])
    figs_speed = _fig_speed(figs)
    segs = [(40, 20.0, "Start drop"), (120, 8.0, "Slow trough"), (166, 7.0, "Switchbacks"), (30, 15.0, "Run-out")]
    f_budget = _fig_budget(figs, segs, 45)
    b.gallery("Speed needed, and a time budget",
              "The first drawing shows how little speed a 30 to 60 second run allows. The second splits one design's time into segments.",
              [figs_speed, f_budget], ["4.c"])

    # worked 1: required rise of a uniform slope
    s, T = 0.8, 45
    rise = _slope_rise_um(s, T)
    a = 2 * s / T ** 2
    b.worked("Worked example: one straight slope for 45 seconds",
             "A single straight slope is 0.8 m long. A solid ball rolls from rest down it and should take 45 s, a legal Target Time under rule 4.c. How much does the slope drop? (g = 9.8 m/s^2, solid sphere.)",
             [f"Starting from rest, s = (1/2) a t^2, so a = 2 s / t^2 = 2 x 0.8 / {T}^2 = {a:.6f} m/s^2.",
              f"For a solid sphere rolling without slipping, a = g (rise/length) / (1 + 0.4), so rise/length = a x 1.4 / 9.8 = {a * 1.4 / 9.8:.3e}.",
              f"Rise = 0.8 m x {a * 1.4 / 9.8:.3e} = {rise:.1f} micrometers, less than a tenth of a millimeter.",
              "No builder can set or hold a slope that small, which is why a long straight slope is not how a 45 s run is made."],
             kind="E.slope_rise", inputs={"s_m": s, "T_s": T, "k": K}, answer=rise, rules=["4.c"])
    # worked 2: angle table
    deg = 1.0
    sin_t = math.sin(math.radians(deg))
    a2 = D.G * sin_t / (1 + K)
    t2 = D.slope_time(0.8, a2)
    b.worked("Worked example: even one degree is far too fast",
             "The same 0.8 m slope is tilted by only 1 degree. How long does the ball take compared with the 30 to 60 s of rule 4.c?",
             [f"sin(1 degree) = {sin_t:.5f}.", f"a = 9.8 x {sin_t:.5f} / 1.4 = {a2:.4f} m/s^2.",
              f"t = sqrt(2 s / a) = sqrt(2 x 0.8 / {a2:.4f}) = {t2:.2f} s.",
              "A 1 degree ramp gives about 3.6 s, so reaching 30 to 60 s needs a path that is far longer or a track that is far slower than a plain slope."],
             kind="E.slope_time", inputs={"s_m": 0.8, "deg": deg, "k": K}, answer=t2, rules=["4.c"])
    # worked 3: composite
    tot = _composite(segs)
    b.worked("Worked example: a time budget by segments",
             "A design has four segments: a start drop of 40 cm at 20 cm/s, a slow trough of 120 cm at 8 cm/s, a switchback region of 166 cm at 7 cm/s and a run-out of 30 cm at 15 cm/s (average speeds). What is the Run Time, and how far is it from a 45 s target (rule 4.c)? Rule 4.e lets you change track between runs.",
             [f"Start drop: 40 / 20 = {40 / 20:.1f} s.", f"Slow trough: 120 / 8 = {120 / 8:.1f} s.", f"Switchbacks: 166 / 7 = {166 / 7:.1f} s.",
              f"Run-out: 30 / 15 = {30 / 15:.1f} s.", f"Total = {tot:.1f} s. That is {abs(tot - 45):.1f} s {'short of' if tot < 45 else 'past'} a 45 s target, so a knob that adds or removes that much time is needed."],
             kind="E.composite", inputs={"segments": [[l, v] for l, v, _ in segs]}, answer=tot, rules=["4.c", "4.e"])
    b.cards("Building time inside the box",
            "The box is at most 30 cm wide and 80 cm long (rule 3.b). Reasoning from L = v x T: to take 45 s at a low speed, the path must be long, and the extra length has to fit in the box.", [
                ("Switchbacks", "Fold the path", "A path that crosses the 30 cm width back and forth adds about one width per pass. Five passes of 26 cm plus four turns of 9 cm is 166 cm in a footprint only 30 cm wide."),
                ("Slow sections", "Lower the speed", "A nearly level trough keeps the ball slow. The slope there is tiny, so small changes in leveling change the time a lot."),
                ("Size cost (rule 5.d)", "What does extra size cost?", "Size Score = (60 - height) + (30 - width) + (80 - length). Every extra centimeter of any dimension costs 1 point."),
                ("The trade", "Seconds versus centimeters", "A second of Run Time is worth 5 points near the target (rule 5.e), so one extra second of time is worth about 5 cm of size."),
            ], ["3.b", "5.d"])

    # checkpoints
    L, Tt = 360, 40
    v = L / Tt
    b.check(H.num_cp(f"{SLUG}-c1", "Average speed needed",
                     f"A design's ball travels 360 cm of track. The Target Time is 40 s. What average speed does the run need?",
                     v, [(L * Tt, "Multiplied length by time instead of dividing."), (Tt / L * 100, "Divided time by length, which gives seconds per centimeter."),
                         (L / (2 * Tt), "Divided by twice the Target Time, which is the time limit of rule 4.j.ii, not the target.")],
                     2, "cm/s", f"v = L / T = {L} / {Tt} = {v:.2f} cm/s.", "recall", rng, "E.avg_speed", {"L_cm": L, "T_s": Tt}, ["4.c"]))
    n, pas, turn = 6, 24, 8
    Lp = n * pas + (n - 1) * turn
    b.check(H.num_cp(f"{SLUG}-c2", "Path length of switchbacks",
                     "A switchback region has 6 passes across the device, each 24 cm of track, joined by 5 curved turns of 8 cm of track each. How long is the path?",
                     Lp, [(n * pas, "Left out the turns between the passes."), (n * pas + n * turn, "Counted six turns; six passes have only five turns between them."), (n * 30, "Used the 30 cm device width, but the track is 24 cm per pass.")],
                     0, "cm", f"{n} x {pas} + {n - 1} x {turn} = {Lp} cm.", "application", rng, "E.path_len", {"n": n, "pass_cm": pas, "turn_cm": turn}, ["3.b"]))
    seg2 = [[30, 15.0], [90, 6.0], [150, 5.0], [24, 12.0]]
    tc = sum(l / vv for l, vv in seg2)
    b.check(H.num_cp(f"{SLUG}-c3", "Composite design time",
                     "A design has segments with average speeds: 30 cm at 15 cm/s, 90 cm at 6 cm/s, 150 cm at 5 cm/s and 24 cm at 12 cm/s. What is the total Run Time?",
                     tc, [(sum(l for l, _ in seg2) / (sum(vv for _, vv in seg2) / 4), "Divided total length by the plain average of the four speeds, which weights a short fast piece as much as a long slow one."),
                          (sum(l for l, _ in seg2) / 15.0, "Used the fastest speed for the whole path."), (sum(l / vv for l, vv in seg2[:3]), "Left out the last segment.")],
                     1, "s", f"2.0 + 15.0 + 30.0 + 2.0 = {tc:.1f} s (each term is length / speed).", "application", rng, "E.composite", {"segments": seg2}, ["4.c"]))
    s2, T2 = 0.6, 40
    r2 = _slope_rise_um(s2, T2)
    b.check(H.num_cp(f"{SLUG}-c4", "Rise of a slow straight slope",
                     "A solid ball starts from rest at the top of a straight slope 0.6 m long. It should take 40 s. The ball rolls without slipping, so a = g (drop / length) / (1 + k) with k = I/(m r^2) = 0.4 for a solid sphere, and g = 9.8 m/s^2. What vertical drop must the slope have?",
                     r2, [(r2 / 1.4, "Left out the rotational energy: used a = g x slope with no 1 + k."), (r2 / 2, "Used a = s / t^2 and forgot the factor 2."), (r2 * 1.4 * 1.4, "Multiplied by 1 + k twice.")],
                     1, "micrometers", f"a = 2 s / t^2 = 2 x 0.6 / 1600 = {2 * s2 / T2 ** 2:.2e} m/s^2 (7.5e-4, not 7.5e-7). Drop/length = a x 1.4 / 9.8 = {2 * s2 / T2 ** 2 * 1.4 / 9.8:.4e}. Drop = 0.6 m x {2 * s2 / T2 ** 2 * 1.4 / 9.8:.4e} = {s2 * 2 * s2 / T2 ** 2 * 1.4 / 9.8:.4e} m = {r2:.1f} micrometers (1 m = 1,000,000 micrometers).",
                     "transfer", rng, "E.slope_rise", {"s_m": s2, "T_s": T2, "k": K}, ["4.c"]))
    Lq, vmin, vmax = 240, 5.0, 6.0
    cands = [30, 36, 44, 58]
    inside = [t for t in cands if Lq / vmax <= t <= Lq / vmin]
    if len(inside) != 1:
        raise D.Refuse("range must contain exactly one candidate")
    key_t = inside[0]
    wr = []
    for t in cands:
        if t != key_t:
            wr.append((f"{t} s", f"A {t} s run needs an average speed of {Lq / t:.2f} cm/s, outside the {vmin:g} to {vmax:g} cm/s this design can reach."))
    b.check(C.checkpoint(f"{SLUG}-c5", "Which target can it reach?",
                         f"A design has 240 cm of path and its average speed can be tuned anywhere from 5 cm/s to 6 cm/s. Which of these Target Times can it reach?",
                         f"{key_t} s", wr, f"Reachable times run from 240 / 6 = {Lq / vmax:.0f} s to 240 / 5 = {Lq / vmin:.0f} s, and only {key_t} s is inside.",
                         "application", rng, kind="E.in_range", inputs={"L_cm": Lq, "vmin": vmin, "vmax": vmax, "candidates": cands}, answer=key_t, rules=["4.c"]))
    lo, hi = 36, 52
    cnt = sum(1 for t in H.legal_targets("State") if lo <= t <= hi)
    steps = (hi - lo) // 2
    b.check(H.num_cp(f"{SLUG}-c6", "Count the legal targets",
                     "At a State tournament Target Times step by 2 s, counting from 30 s up to 60 s. A design can reach any time from 36 s to 52 s, including both ends. How many different legal Target Times can it meet?",
                     cnt, [(steps, "Counted the gaps between 36 s and 52 s, not the targets."), (hi - lo + 1, "Counted every whole second, but State targets come only every 2 s."),
                           (len(H.legal_targets("State")), "Counted every legal State target from 30 s to 60 s, not only those the design reaches.")],
                     0, "targets", f"36, 38, ..., 52 is {cnt} values.", "recall", rng, "E.count_targets", {"level": "State", "lo": lo, "hi": hi}, ["4.c"]))
    dl, dh = 12, 7
    cost = dl + dh
    b.check(H.num_cp(f"{SLUG}-c7", "What extra length costs",
                     "To fit more track, a team makes its device 12 cm longer and 7 cm taller, with the same width. Both new sizes are still inside the limits. By how many points does the Size Score fall?",
                     cost, [(dl, "Counted the length only; height is in the Size Score too."), (dl * dh, "Multiplied the two changes; rule 5.d adds them."), (2 * cost, "Counted each centimeter twice.")],
                     0, "points", f"Size Score = (60 - h) + (30 - w) + (80 - l), so each added centimeter of height or length costs 1 point: {dl} + {dh} = {cost}.",
                     "application", rng, "E.size_cost", {"base": [300, 300, 600], "new": [300 + dh * 10, 300, 600 + dl * 10]}, ["5.d"]))
    b.summary([
        "The Target Time (30 to 60 s) is revealed just before set-up (rule 4.c), so design for a range and tune on the day.",
        "Run Time = path length / average speed. A 30 to 60 s run in a box at most 80 cm long needs long, slow track.",
        "A straight slope for 45 s over 0.8 m would drop less than 0.1 mm, so path length and slow sections build the time, not slope alone.",
        "Extra size costs 1 point per centimeter (rule 5.d). Fixed Start and Finish Lines (rules 3.g, 4.e) mean time is adjusted inside the track, not by moving the lines.",
    ], "Next: the knobs rule 4.e lets you turn, and how big each step is.")
    return b.done()
