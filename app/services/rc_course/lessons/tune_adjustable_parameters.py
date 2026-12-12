"""Unit 3, lesson 20: the knobs rule 4.e allows, how big a step each one is, and coarse plus fine tuning."""
from __future__ import annotations

import math

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course.lessons import _h_e as H

SLUG = "rc-tune-adjustable-parameters"
SEQ = 20
TITLE = "Knobs You May Turn: Coarse and Fine Adjustment"
SUMMARY = ("Rule 4.e lists what may change before each run. Each change moves the Run Time by a different amount, "
           "so a tunable design pairs a coarse knob that sets the neighborhood with a fine knob that trims.")
RULES = ["4.e", "3.g", "4.c", "5.d", "4.a", "2.a"]
CONTESTED = [
    {"id": "C9", "statement": "The effective-rolling-radius model for a ball on two rails (rho = sqrt(r^2 - (d/2)^2)) is standard physics for a sphere on two parallel rails, but real tracks, grooves and rail shapes may differ.",
     "why": "The manual says nothing about rail geometry; the course uses the model only with stated, hypothetical dimensions.", "reading_used": "Used as a model with given numbers, never as a measured fact about a track."},
    {"id": "C15", "statement": "Rolling-resistance coefficients (for example 0.010) are hypothetical inputs.",
     "why": "Real values depend on the materials and have not been measured for this course.", "reading_used": "Every Crr in a stem is supposed, and the lesson says to measure your own."},
]

# The segment model used in every example: a slow trough 0.6 m long, hypothetical Crr 0.010, solid sphere.
S_M, CRR, K = 0.6, 0.010, D.K_SOLID
FAST_S, PASS_S = 3.0, 5.0          # a fixed fast part, and 35 cm of switchback pass at 7 cm/s
RAIL_R_CM = 0.8


MODEL = ("Model used: a solid ball (k = I/(m r^2) = 0.4) is released from rest and rolls without slipping down a trough of length s = 0.6 m with tan(theta) = rise / 600 mm; "
         "its acceleration is a = g (sin(theta) - Crr cos(theta)) / (1 + k) with g = 9.8 m/s^2 and a supposed Crr = 0.010, and the trough time is sqrt(2 s / a). ")


def tt(rise_mm, crr=CRR, k=K):
    return H.trough_time(S_M, rise_mm / 600.0, crr, k)


def tt_rail(d_cm, tan=0.02):
    return H.trough_time(S_M, tan, CRR, D.k_rail(RAIL_R_CM, d_cm))


def reach(coarse, r_lo, steps, step, tol, level="State"):
    rs = [r_lo + step * j for j in range(steps + 1)]
    times = [tt(r) for r in rs]
    ok = []
    for t in H.legal_targets(level):
        err = min(abs(FAST_S + n * PASS_S + x - t) for n in coarse for x in times)
        ok.append((t, err))
    return ok


def _fig_knobs(figs):
    fig, axs = figs.new(11.0, 3.8, ncols=3)
    xs = [6.3 + 0.02 * i for i in range(51)]
    axs[0].plot(xs, [tt(x) for x in xs], color=C.C_BLUE, lw=2.2)
    axs[0].set_xlabel("Leveling: rise over 600 mm (mm)")
    axs[0].set_ylabel("Trough time (s)")
    axs[0].set_title("Leveling screw")
    ds = [0.5 + 0.02 * i for i in range(36)]
    axs[1].plot(ds, [tt_rail(d) for d in ds], color=C.C_GREEN, lw=2.2)
    axs[1].set_xlabel("Rail spacing (cm)")
    axs[1].set_ylabel("Trough time (s)")
    axs[1].set_title("Rail spacing")
    ns = list(range(0, 7))
    axs[2].step(ns, [FAST_S + n * PASS_S for n in ns], where="mid", color=C.C_ORANGE, lw=2.2)
    axs[2].plot(ns, [FAST_S + n * PASS_S for n in ns], "o", color=C.C_ORANGE)
    axs[2].set_xlabel("Extra switchback passes (count)")
    axs[2].set_ylabel("Time of fast part + passes (s)")
    axs[2].set_title("Passes")
    fig.tight_layout()
    return figs.save(fig, "knobs", alt="Three side-by-side graphs of time against a knob: leveling rise falls steeply from about 22 seconds to about 8 seconds, rail spacing rises gently from 4 to 5 seconds, and extra passes climb in 5-second steps from 3 to 33 seconds.",
                     label="How far each knob moves the time", note="Computed from the segment model with a hypothetical rolling resistance of 0.010 and a solid ball.",
                     generator="trough_time and rail model over each knob range")


def _fig_cover(figs):
    pl = C.plt()
    fig, axs = figs.new(10.0, 4.2, ncols=2, sharey=True)
    sets = [("Coarse: 0, 2, 4 or 6 passes", [0, 2, 4, 6]), ("Coarse: 0, 1, 2, ... 6 passes", [0, 1, 2, 3, 4, 5, 6])]
    for ax, (name, coarse) in zip(axs, sets):
        data = reach(coarse, 6.5, 60, 0.01, 0.5)
        ts = [t for t, _ in data]
        errs = [e for _, e in data]
        ax.bar(ts, [min(e, 5) for e in errs], width=1.4, color=[C.C_GREEN if e <= 0.5 else C.C_RED for e in errs])
        ax.axhline(0.5, color=C.C_INK, ls="--", lw=1.2)
        ax.set_xlabel("State Target Time (s)")
        ax.set_title(name, fontsize=10)
    axs[0].set_ylabel("Closest reachable time, error (s, capped at 5)")
    axs[0].text(30.5, 0.62, "0.5 s limit", fontsize=8.5)
    fig.tight_layout()
    return figs.save(fig, "coverage", alt="Two bar charts of the miss distance for each State Target Time from 30 to 60 seconds; with coarse steps of two passes only a few targets fall under the 0.5 second line, while one-pass steps bring every target from 30 to 46 seconds under it; targets above about 48 seconds need more passes.",
                     label="Which Target Times the knobs can reach", note="Green bars are within 0.5 s. A fine knob cannot cover a gap bigger than its own range, and no fine setting reaches targets beyond the longest coarse option.",
                     generator="min over coarse x fine settings of |time - target| for each State target")


def build(figs: C.Figures) -> C.Lesson:
    b = C.LessonBuilder(SLUG, TITLE, 3, SEQ, SUMMARY, RULES, figs, minutes=22)
    rng = b.rng_for("cp")
    b.opening("Tuning", "What can you change in eight minutes?",
              "Rule 4.e lets you adjust the Roller Coaster before each run: modify the track, add or remove parts of track, swap the ball, or level it. "
              "You may not change the Start and Finish Lines (rules 3.g, 4.e). Each of these changes moves the Run Time, but by very different amounts. "
              "This lesson puts numbers on the knobs so you can pick one to set the neighborhood and another to trim.", ["4.e", "3.g"])
    b.cards("The menu in rule 4.e",
            "The rule names four kinds of change. Each one becomes a knob once you can say how much time one step of it buys.", [
                ("Modify the track (rule 4.e)", "Change a slope, a curve or a surface", "Leveling a slow trough, changing rail spacing or adding a rougher patch changes the speed on that section."),
                ("Add or remove track (rule 4.e)", "Change the path length", "Each extra switchback pass adds distance at a low speed, so it adds a large, fixed chunk of time."),
                ("Swap the ball (rule 4.e)", "Change the rolling inertia", "A solid ball (k = 0.4) and a thin hollow ball (k about 0.67) accelerate differently on the same slope."),
                ("Leveling (rule 4.e)", "Tilt the whole device", "On a nearly level trough, a hair of tilt is a large fraction of the useful slope."),
                ("Not allowed (rules 3.g, 4.e)", "Start and Finish Lines", "The lines are fixed after impound, so time cannot be changed by moving them."),
            ], ["4.e", "3.g"])
    b.cards("A model to compare knobs",
            "To compare knobs fairly, use one segment model. A trough 0.6 m long is rolled by a solid ball from rest. With a hypothetical rolling resistance Crr = 0.010 "
            "the acceleration is a = g (sin(theta) - Crr cos(theta)) / (1 + k), and the time is sqrt(2 s / a). These numbers are supposed for teaching; measure your own track.", [
                ("Net slope", "What matters on a slow trough", "Only the part of the slope above the rolling-resistance angle accelerates the ball. At tan(theta) = 0.0112 the net is only 0.0012."),
                ("Sensitivity", "Seconds per unit of knob", "Sensitivity = change in time / change in setting. A big sensitivity is a coarse knob; a small one is a fine knob."),
                ("Resolution", "The smallest step you can make", "A screw with fine threads can move 0.01 mm; adding a pass is a whole 5 s step. Step size times sensitivity is the real adjustment."),
                ("Cost (rule 5.d)", "Does the knob change size?", "A knob that makes the device longer or taller costs 1 Size Score point per centimeter."),
            ], ["4.e", "5.d"])
    f1 = _fig_knobs(figs)
    b.gallery("Three knobs, three scales", "Look at the vertical scale of each curve. The leveling curve is steep, the rail curve is gentle and the passes move in jumps.", [f1], ["4.e"])
    f2 = _fig_cover(figs)
    b.gallery("Coarse plus fine: which targets can you hit?", "Green bars are targets the design can reach within 0.5 s. A coarse knob with big steps leaves gaps that a short fine knob cannot fill.", [f2], ["4.c", "4.e"])

    # worked 1: leveling step sensitivity
    r0, st = 6.4, 0.01
    dt1 = tt(r0) - tt(r0 + st)
    b.worked("Worked example: one click of the leveling screw",
             "A trough is leveled by a screw that changes the rise over the 600 mm trough. At a rise of 6.4 mm the time is the model's value. How much shorter does the trough time become when the rise goes up by 0.01 mm? (Crr 0.010, solid ball.)",
             [f"At 6.40 mm: tan = 6.40 / 600 = {6.4 / 600:.5f}; time = {tt(r0):.3f} s.", f"At 6.41 mm: tan = {6.41 / 600:.5f}; time = {tt(r0 + st):.3f} s.",
              f"Change = {dt1:.3f} s shorter for a 0.01 mm step, so the sensitivity is about {dt1 / st:.1f} s per mm.",
              "This is the knob to trim with (rule 4.e), because a step you can really make moves the time by only a few hundredths to tenths of a second."],
             kind="E.level_dt", inputs={"rise_mm": r0, "step_mm": st, "s_m": S_M, "crr": CRR, "k": K}, answer=dt1, rules=["4.e"])
    # worked 2: fine setting for a target
    tgt, npass = 36, 4
    need = tgt - FAST_S - npass * PASS_S
    lo, hi = 6.2, 7.6
    for _ in range(60):
        mid = (lo + hi) / 2
        if tt(mid) > need:
            lo = mid
        else:
            hi = mid
    rise_need = (lo + hi) / 2
    b.worked("Worked example: coarse sets the neighborhood, fine finishes it",
             "A design has a fixed fast part of 3.0 s and each switchback pass adds 5.0 s. The Target Time is 36 s. A team adds 4 passes, then trims the trough with the leveling screw. What trough time is needed, and what rise gives it?",
             [f"Fixed part and passes: 3.0 + 4 x 5.0 = {FAST_S + npass * PASS_S:.1f} s.", f"Trough time needed: {tgt} - {FAST_S + npass * PASS_S:.1f} = {need:.1f} s.",
              f"Searching the model for a trough time of {need:.1f} s gives a rise of about {rise_need:.3f} mm (rule 4.e leveling).",
              "The coarse choice (4 passes) used a big step. The fine choice (the screw) closes the last second."],
             kind="E.fine_setting", inputs={"target_s": tgt, "n_pass": npass, "fast_s": FAST_S, "pass_s": PASS_S, "s_m": S_M, "crr": CRR, "k": K},
             answer=rise_need, rules=["4.e", "4.c"])

    # checkpoints
    r1 = 6.8
    d1 = tt(r1) - tt(r1 + st)
    no_crr = H.trough_time(S_M, r1 / 600, 0.0, K) - H.trough_time(S_M, (r1 + st) / 600, 0.0, K)
    b.check(H.num_cp(f"{SLUG}-c1", "One leveling step",
                     MODEL + "At a rise of 6.80 mm the trough time is about 11.34 s. By how many seconds does the trough time become shorter when the screw raises the rise by 0.01 mm?",
                     d1, [(tt(r1) - tt(r1 + 0.1), "Used a step of 0.1 mm instead of 0.01 mm."), (tt(r1) * 0.01 / r1, "Assumed the time falls in proportion to the rise, but the net slope above the resistance angle sets the time."),
                          (no_crr, "Ignored rolling resistance, so the net slope was too large.")],
                     3, "s", f"Time at 6.81 mm is {tt(r1 + st):.3f} s, so the change is {d1:.3f} s.", "application", rng, "E.level_dt",
                     {"rise_mm": r1, "step_mm": st, "s_m": S_M, "crr": CRR, "k": K}, ["4.e"]))

    knobs = {"leveling": (tt(6.8) - tt(6.81)), "rails": (tt_rail(1.1) - tt_rail(1.0)), "patch": (tt(7.0, 0.011) - tt(7.0, 0.010)), "pass": PASS_S}
    mags = {k: abs(v) for k, v in knobs.items()}
    order = sorted(mags, key=mags.get)
    if mags[order[1]] < 1.5 * mags[order[0]]:
        raise D.Refuse("finest knob not clearly finest")
    names = {"leveling": "Leveling screw, 0.01 mm per step", "rails": "Rail spacing, 0.1 cm per step", "patch": "Rougher patch, Crr 0.001 per step", "pass": "Adding one switchback pass"}
    key = order[0]
    data_txt = (f"Leveling screw (rise 6.80 mm to 6.81 mm over 600 mm): trough time {tt(6.8):.3f} s to {tt(6.81):.3f} s. "
                f"Rail spacing (0.8 cm radius ball, spacing 1.0 cm to 1.1 cm, slope 0.02): {tt_rail(1.0):.3f} s to {tt_rail(1.1):.3f} s. "
                f"Rougher patch (rise 7.00 mm, Crr 0.010 to 0.011): {tt(7.0):.3f} s to {tt(7.0, 0.011):.3f} s. "
                f"One extra switchback pass adds 5.0 s.")
    b.check(C.checkpoint(f"{SLUG}-c2", "The finest knob",
                         "Four knobs each have a smallest step. " + MODEL + "Rails: a ball of radius 0.8 cm on two rails has effective k = 0.4 (r / rho)^2 with rho = sqrt(r^2 - (d/2)^2), d the rail spacing. Here is the model time before and after one step of each. " + data_txt + " Which knob changes the Run Time least per step?",
                         names[key], [(names[k], f"One step of this knob changes the time by about {mags[k]:.2f} s, more than the leveling screw's {mags[key]:.3f} s.") for k in order[1:]],
                         "Smallest time change per step: " + ", ".join(f"{k} {mags[k]:.3f} s" for k in order) + ".", "application", rng, kind="E.finest_knob",
                         inputs={"s_m": S_M, "crr": CRR, "k": K, "level_rise": 6.8, "level_step": 0.01, "rail_r_cm": RAIL_R_CM, "rail_d_cm": 1.0, "rail_step_cm": 0.1,
                                 "patch_rise": 7.0, "patch_step": 0.001, "pass_s": PASS_S}, answer=names[key], rules=["4.e"]))

    ok = reach([0, 2, 4, 6], 6.5, 60, 0.01, 0.5)
    for t, e in ok:
        if abs(e - 0.5) < 0.02:
            raise D.Refuse("a target sits on the 0.5 s limit")
    cnt = sum(1 for _, e in ok if e <= 0.5)
    tol1 = sum(1 for _, e in ok if e <= 1.0)
    nofine = reach([0, 2, 4, 6], 6.8, 0, 0.01, 0.5)
    cnt_nofine = sum(1 for _, e in nofine if e <= 0.5)
    b.check(H.num_cp(f"{SLUG}-c3", "Count the reachable targets",
                     "A design's Run Time = 3.0 s + 5.0 s per switchback pass + the trough time. The coarse knob adds 0, 2, 4 or 6 passes. " + MODEL + "The fine knob sets the rise anywhere from 6.50 to 7.10 mm in 0.01 mm steps "
                     "(trough times run from about 14.3 s down to about 9.7 s, and every value in between can be set). So the reachable Run Times are 3.0 + 5.0 n + trough: 12.7 to 17.3 s with 0 passes, 22.7 to 27.3 s with 2, 32.7 to 37.3 s with 4 and 42.7 to 47.3 s with 6, and a target is met if it lies within 0.5 s of one of these windows. Only State targets 30, 32, ..., 60 s count (16 targets). For how many of them can the design get within 0.5 s?",
                     cnt, [(tol1, "Allowed a 1.0 s miss instead of 0.5 s."), (cnt_nofine, "Counted only the fixed 6.80 mm setting, without using the fine knob."), (len(ok), "Counted every State target.")],
                     0, "targets", f"Total time = 3.0 + 5.0 n + trough time, with trough times from 14.3 s (6.50 mm) to 9.7 s (7.10 mm), so n = 0 gives 12.7 to 17.3 s, n = 2 gives 22.7 to 27.3 s, n = 4 gives 32.7 to 37.3 s and n = 6 gives 42.7 to 47.3 s (within 0.5 s the windows widen by 0.5 each side). Only the State targets {[t for t, e in ok if e <= 0.5]} fall inside them.", "transfer", rng, "E.coverage",
                     {"coarse": [0, 2, 4, 6], "r_lo": 6.5, "steps": 60, "step": 0.01, "tol": 0.5, "level": "State", "fast_s": FAST_S, "pass_s": PASS_S, "s_m": S_M, "crr": CRR, "k": K}, ["4.c", "4.e"]))

    t0 = 20.0
    ratio = math.sqrt((1 + 2 / 3) / (1 + K))
    b.check(H.num_cp(f"{SLUG}-c4", "Swap the ball",
                     "On a fixed slow trough a solid ball (k = I/(m r^2) = 0.4) released from rest takes 20.0 s. The team swaps it for a thin hollow ball of the same size on the same track (k = 2/3, same rolling-resistance coefficient). Both balls roll without slipping, so the acceleration is proportional to 1 / (1 + k). What time should it expect?",
                     t0 * ratio, [(t0 / ratio, "Put the ratio upside down: a hollow ball has more rotational inertia, so it is slower, not faster."), (t0 * (1 + 2 / 3) / (1 + K), "Forgot the square root: time goes as sqrt(2s/a)."),
                                  (t0, "Assumed the ball type does not matter for a rolling ball.")],
                     1, "s", f"a is proportional to 1 / (1 + k), and t to sqrt(1 + k): 20.0 x sqrt(1.667 / 1.4) = {t0 * ratio:.1f} s (rule 4.e allows swapping the ball).",
                     "application", rng, "E.ball_swap", {"t0": t0, "k_from": K, "k_to": 2 / 3}, ["4.e"]))

    swaps = [(2 / 3, 0.4, "Swap a thin hollow ball for a solid ball"), (0.4, 2 / 3, "Swap a solid ball for a thin hollow ball"),
             (0.4, 0.4, "Swap a solid ball for a bigger solid ball of the same material"), (0.4, 0.3, "Swap a solid ball for a ball with k = 0.3")]
    longer = [s for s in swaps if math.sqrt((1 + s[1]) / (1 + s[0])) > 1.0 + 1e-9]
    if len(longer) != 1:
        raise D.Refuse("exactly one swap must lengthen the run")
    ks = longer[0]
    wr = []
    for s in swaps:
        if s is ks:
            continue
        rr = math.sqrt((1 + s[1]) / (1 + s[0]))
        wr.append((s[2], f"This changes the time by a factor of {rr:.2f} on a slope, which does not lengthen it."))
    b.check(C.checkpoint(f"{SLUG}-c5", "Which swap lengthens the run?",
                         "Balls are released from rest on the same slope and surface and roll without slipping, so the acceleration is proportional to 1 / (1 + k), where k = I/(m r^2). Which ball swap makes the Run Time longer?",
                         ks[2], wr, "Acceleration on a slope is proportional to 1 / (1 + k), so a larger k means a longer time.", "recall", rng, kind="E.ball_dir",
                         inputs={"swaps": [[a, c, lab] for a, c, lab in swaps]}, answer=ks[2], rules=["4.e"]))

    d = 1.0
    t_key = tt_rail(d)
    rho_bad = RAIL_R_CM - d / 2
    t_bad = H.trough_time(S_M, 0.02, CRR, K * (RAIL_R_CM / rho_bad) ** 2)
    b.check(H.num_cp(f"{SLUG}-c6", "Time on rails",
                     "A ball of radius 0.8 cm rides on two parallel rails 1.0 cm apart, so it rolls on an effective radius rho = sqrt(r^2 - (d/2)^2) and has an effective k = 0.4 (r / rho)^2. "
                     "It is released from rest and rolls without slipping down a 0.6 m trough with tan(theta) = 0.02. Its acceleration is a = g (sin(theta) - Crr cos(theta)) / (1 + k) with g = 9.8 m/s^2 and a supposed Crr = 0.010, and the time is sqrt(2 s / a). What is the time?",
                     t_key, [(tt(0.02 * 600, CRR, K), "Used k = 0.4 as if the ball rolled on its full radius, ignoring the rails."), (tt_rail(1.2), "Used a rail spacing of 1.2 cm."),
                             (t_bad, "Took the rolling radius as r - d/2 instead of sqrt(r^2 - (d/2)^2).")],
                     2, "s", f"rho = sqrt(0.64 - 0.25) = {D.rail_rho(0.8, 1.0):.3f} cm; k = {D.k_rail(0.8, 1.0):.3f}; time = {t_key:.2f} s. In this model wider rails give a larger effective k and so a slower ball. Rule 4.e lets you modify or add or remove track, swap the ball and level the device; the slowing comes from the rail model, not from the rule.",
                     "application", rng, "E.rail_time", {"r_cm": RAIL_R_CM, "d_cm": d, "tan": 0.02, "s_m": S_M, "crr": CRR}, ["4.e"]))
    b.summary([
        "Rule 4.e allows modifying track, adding or removing track, swapping the ball and leveling between runs; the Start and Finish Lines stay fixed (rules 3.g, 4.e).",
        "Sensitivity (seconds per unit) and resolution (smallest step) together decide a knob's real adjustment. Fine knobs trim, coarse knobs set the neighborhood.",
        "A solid ball (k = 0.4) is faster on a slope than a thin hollow ball (k = 2/3) of the same size; a larger k always means a longer time.",
        "Check the reachable targets for the tournament level (rule 4.c). A coarse knob with big steps can leave Target Times that no fine setting can reach.",
    ], "Next: measuring the knobs in a calibration table.")
    return b.done()
