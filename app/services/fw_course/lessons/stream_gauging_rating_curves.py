"""fw-stream-gauging-rating-curves: area-velocity discharge measurement and the stage-discharge rating curve.

Scope 3.k.iii (stream gauging, discharge measurement, stage-discharge relationships). Facts are
supported by:
  * Wikipedia "Stream gauge": stage is the elevation of the water surface and is the usual surrogate
    for discharge; discharge needs many cross-sectional velocity measurements; the rating curve is made
    from repeated discharge measurements using a velocimeter plus the channel geometry for the area;
    hydrologists make special trips to measure floods and droughts; once a rating curve exists, stage
    readings give discharge.
  * Wikipedia "Rating curve": discharge versus stage at a gauge; Q = C (G - a)^beta, with a the gauge
    reading at zero discharge and beta typically 2.0 to 3.0 under section control; plotted with discharge
    on the x-axis and stage on the y-axis; a shifting control (erosion or deposition at the site) changes
    the stage-discharge relationship.
Judgement call for a human check: the mid-section panel arithmetic (panel width = half the distance
from the previous to the next vertical) is standard USGS area-velocity practice but is not spelled out
in the stored sources; every stem pins it in words.
Figures: a measured cross-section split into panels, and a rating curve with reading lines.
"""
from __future__ import annotations

from matplotlib.patches import Polygon, Rectangle

from app.services.fw_course import derive as D
from app.services.fw_course.common import (
    C_BROWN, C_GREEN, C_INK, C_ORANGE, C_PURPLE, C_RED, C_ROCK, C_SAND, C_WATER, C_WATER_LIGHT,
    BuildCtx, LessonExtras, Refuse, _plt, checkpoint, fnum, match_item, numeric_choices, worked_example,
)
from app.services.fw_course.derive import derive

SLUG = "fw-stream-gauging-rating-curves"


@derive("sg_panel_discharge")
def panel_discharge(width: float, depth: float, velocity: float) -> float:
    """One panel: q = width x depth x velocity."""
    return width * depth * velocity


def panel_widths(stations: list) -> list:
    """Mid-section widths for the interior verticals: half the distance from the vertical before to the vertical after."""
    return [(stations[i + 1] - stations[i - 1]) / 2.0 for i in range(1, len(stations) - 1)]


@derive("sg_midsection_discharge")
def midsection_discharge(stations: list, depths: list, velocities: list) -> float:
    """Total discharge: the sum of panel discharges over the interior verticals (bank stations have depth 0)."""
    ws = panel_widths(stations)
    return sum(w * depths[i + 1] * velocities[i + 1] for i, w in enumerate(ws))


@derive("sg_rating_discharge")
def rating_discharge(C: float, a: float, beta: float, stage: float) -> float:
    """Rating curve Q = C (G - a)^beta, G = stage, a = gauge reading at zero discharge."""
    return C * (stage - a) ** beta


@derive("sg_rating_stage")
def rating_stage(C: float, a: float, beta: float, Q: float) -> float:
    """Invert the rating curve: G = a + (Q / C)^(1/beta)."""
    return a + (Q / C) ** (1.0 / beta)


def _gap(key: float, wrongs: list[float], rel: float = 0.03) -> None:
    for w in wrongs:
        if abs(w - key) <= rel * max(abs(key), 1e-9):
            raise Refuse(f"distractor {w} is too close to key {key}")


GLOSSARY = [
    {"term": "Stage", "group": "gauge",
     "desc": "The elevation of the water surface at a gauge, read from a staff or a sensor."},
    {"term": "Rating curve", "group": "gauge",
     "desc": "A graph or equation relating stage to discharge at one gauging site, built from repeated discharge measurements."},
    {"term": "Streamgage", "group": "gauge",
     "desc": "A location on a river where the water level and the flow are recorded."},
    {"term": "Current meter (velocimeter)", "group": "measure",
     "desc": "An instrument that measures the speed of the water at a point in the stream."},
    {"term": "Area-velocity method", "group": "measure",
     "desc": "Finding discharge by multiplying the area of each part of the cross-section by its measured velocity and adding the results."},
]


# ----------------------------------------------------------------------------- figures
def _panels(figs, stations, depths, vels, qs, total) -> None:
    plt = _plt()
    fig, (ax, tb) = plt.subplots(2, 1, figsize=(8, 6), gridspec_kw={"height_ratios": [2.1, 1.25], "hspace": 0.38})
    n = len(stations)
    xmax = stations[-1]
    ws = panel_widths(stations)
    ax.set_xlim(-1.0, xmax + 1.0)
    ax.set_ylim(2.2, -0.75)
    ax.add_patch(Polygon([(-1.0, 0)] + [(x, d) for x, d in zip(stations, depths)] + [(xmax + 1.0, 0), (xmax + 1.0, 2.2), (-1.0, 2.2)],
                         closed=True, color=C_BROWN, zorder=1))
    for k in range(1, n - 1):
        x_l = (stations[k - 1] + stations[k]) / 2
        x_r = (stations[k] + stations[k + 1]) / 2
        ax.add_patch(Rectangle((x_l, 0), x_r - x_l, depths[k], facecolor=[C_WATER_LIGHT, "#cfe3f1"][k % 2], edgecolor=C_WATER, lw=1.0, ls="--", zorder=2))
        ax.plot([stations[k]] * 2, [0, depths[k]], color=C_INK, lw=1.6, zorder=4)
        ax.plot([stations[k]], [depths[k]], marker="v", color=C_INK, ms=6, zorder=4)
        ax.text(stations[k], depths[k] / 2, f"d = {depths[k]:g} m\nv = {vels[k]:.2f}", ha="center", va="center", fontsize=9.5,
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85), zorder=5)
        ax.text(stations[k], -0.12, f"{k}", ha="center", va="bottom", fontsize=10.5, weight="bold", color=C_ORANGE)
    ax.plot([0, xmax], [0, 0], color=C_WATER, lw=2, zorder=3)
    ax.set_xlabel("Distance from the left bank (m)")
    ax.set_ylabel("Depth (m)")
    ax.set_title("Measuring discharge: split the section into panels (numbered verticals)", pad=18)
    ax.set_xticks(stations)
    tb.axis("off")
    tb.set_xlim(0, 1)
    tb.set_ylim(0, 1)
    cols = [0.03, 0.17, 0.38, 0.58, 0.80]
    heads = ["Panel", "Width (m)", "Depth (m)", "Velocity (m/s)", "Discharge (m3/s)"]
    for x, h in zip(cols, heads):
        tb.text(x, 0.96, h, fontsize=9.5, weight="bold", va="top")
    tb.plot([0.02, 0.98], [0.83, 0.83], color=C_INK, lw=0.8)
    for i, q in enumerate(qs):
        k = i + 1
        y = 0.77 - 0.15 * i
        for x, val in zip(cols, [f"{k}", f"{ws[i]:.2f}", f"{depths[k]:.2f}", f"{vels[k]:.2f}", f"{q:.2f}"]):
            tb.text(x + (0.0 if x == cols[0] else 0.0), y, val, fontsize=10, va="top")
    tb.text(0.03, 0.77 - 0.15 * len(qs), f"Total discharge = sum of the panels = {total:.2f} m3/s", fontsize=10.5, weight="bold", va="top", color=C_ORANGE)
    figs.save(fig, "panels",
              alt=f"A stream cross-section {xmax:g} metres wide divided into {len(qs)} numbered panels, each with its measured depth and velocity, and a table showing each panel's discharge adding up to {total:.2f} cubic metres per second.",
              label="Area-velocity measurement with panels",
              note="Each panel's discharge is width x depth x velocity; the stream's discharge is the sum of the panels.",
              generator="fw_course.lessons.stream_gauging_rating_curves._panels")


def _rating(figs, C, a, beta, meas, read_stages) -> None:
    import numpy as np
    fig, ax = figs.new(8, 6)
    hs = np.linspace(a, 3.2, 200)
    qs = C * (hs - a) ** beta
    ax.plot(qs, hs, color=C_WATER, lw=2.6, label=f"rating curve  Q = {C:g} (G - {a:g})^{beta:g}")
    ax.scatter([q for q, h in meas], [h for q, h in meas], s=48, marker="o", color=C_ORANGE, edgecolor=C_INK, zorder=5, label="field discharge measurements")
    for h in read_stages:
        q = C * (h - a) ** beta
        ax.plot([0, q], [h, h], color=C_RED, ls="--", lw=1.4, zorder=3)
        ax.plot([q, q], [h, 0], color=C_RED, ls="--", lw=1.4, zorder=3)
        ax.plot([q], [h], marker="D", color=C_RED, ms=7, zorder=6)
        ax.text(q + 0.6, h - 0.08, f"stage {h:g} m\n= {q:.1f} m3/s", fontsize=9.5, weight="bold", color=C_RED, ha="left", va="top",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    ax.axhline(a, color=C_ROCK, ls=":", lw=1.3)
    ax.text(ax.get_xlim()[1] * 0.0 + 0.4, a + 0.04, f"zero-flow stage a = {a:g} m", fontsize=9.5, color=C_INK, va="bottom")
    ax.set_xlim(0, max(qs) * 1.05)
    ax.set_ylim(0, 3.4)
    ax.set_xlabel("Discharge Q (m3/s)")
    ax.set_ylabel("Stage G (m)")
    ax.set_title("A rating curve: read the stage, read off the discharge")
    ax.legend(loc="upper left", fontsize=9.5, frameon=False)
    figs.save(fig, "rating-curve",
              alt=f"Rating curve with discharge on the horizontal axis and stage on the vertical axis: a rising power-law curve through orange field measurements, with dashed red reading lines from two stages across to the curve and down to the discharge axis.",
              label="Stage-discharge rating curve",
              note="Reading lines show how a measured stage is converted into discharge; the curve is fitted to field measurements.",
              generator="fw_course.lessons.stream_gauging_rating_curves._rating")


# ----------------------------------------------------------------------------- build
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The first drawing turns one measured cross-section into panels; the second shows the rating curve that lets a gauge convert stage into discharge.")

    # ---- worked cross-section (mid-section, equal spacing)
    st = [0.0, 2.0, 4.0, 6.0, 8.0, 10.0]
    dp = [0.0, 0.5, 1.1, 1.3, 0.7, 0.0]
    vl = [0.0, 0.30, 0.65, 0.80, 0.40, 0.0]
    ws = panel_widths(st)
    qs = [panel_discharge(w, dp[i + 1], vl[i + 1]) for i, w in enumerate(ws)]
    total = midsection_discharge(st, dp, vl)
    assert abs(total - sum(qs)) < 1e-12
    area = sum(w * dp[i + 1] for i, w in enumerate(ws))
    mean_v = total / area
    _panels(ctx.figs, st, dp, vl, qs, total)

    # ---- rating curve for the figure and worked example 2
    Cw, aw, bw = 6.0, 0.4, 2.0
    jitter = ctx.rng("scatter")
    meas = []
    for h in (0.9, 1.2, 1.6, 1.9, 2.3, 2.7, 3.0):
        q = rating_discharge(Cw, aw, bw, h) * (1 + jitter.uniform(-0.04, 0.04))
        meas.append((q, h))
    read = (1.4, 2.4)
    _rating(ctx.figs, Cw, aw, bw, meas, read)
    q14 = rating_discharge(Cw, aw, bw, 1.4)
    q24 = rating_discharge(Cw, aw, bw, 2.4)
    ex.facts = {"stations": st, "depths": dp, "velocities": vl, "panel_widths": ws, "panel_q": qs, "total_q": total,
                "wetted_area": area, "mean_velocity": mean_v, "rating": {"C": Cw, "a": aw, "beta": bw},
                "q_at_1.4": q14, "q_at_2.4": q24}

    ex.worked_examples.append(worked_example(
        "Add up the panels",
        "A stream is measured at four verticals, 2, 4, 6 and 8 m from the left bank (the banks at 0 m and 10 m have zero depth). Depths are "
        f"{', '.join(f'{d:g}' for d in dp[1:-1])} m and mean velocities are {', '.join(f'{v:.2f}' for v in vl[1:-1])} m/s. Each panel's width is half the distance from the vertical before it to the vertical after it. What is the discharge?",
        [f"Panel width for each vertical is (next station - previous station) / 2. For the first vertical, (4 - 0) / 2 = {ws[0]:g} m, and all four panels are {ws[0]:g} m wide here.",
         f"Each panel's discharge is width x depth x velocity: {', '.join(f'{ws[i]:g} x {dp[i + 1]:g} x {vl[i + 1]:.2f} = {qs[i]:.2f}' for i in range(4))} m3/s.",
         f"Add the four panels: {' + '.join(f'{q:.2f}' for q in qs)} = {total:.2f} m3/s.",
         f"The cross-sectional area is the sum of width x depth: {area:.2f} m2, so the mean velocity of the whole section is Q / A = {total:.2f} / {area:.2f} = {mean_v:.2f} m/s.",
         "Hydrologists repeat this measurement at many different stages; each result gives one point on the rating curve."],
        cite_terms=["discharge measurement", "cross-section", "velocity"],
        computed={"kind": "sg_midsection_discharge", "inputs": {"stations": st, "depths": dp, "velocities": vl}, "answer": total}))
    ex.worked_examples.append(worked_example(
        "Use a rating curve",
        f"At one gauge the rating curve is Q = {Cw:g} x (G - {aw:g})^{bw:g}, with Q in m3/s and stage G in m. What discharge goes with a stage of {read[1]:g} m, and with {read[0]:g} m?",
        [f"The constant {aw:g} m is the gauge reading at zero discharge, so subtract it first: {read[1]:g} - {aw:g} = {read[1] - aw:g} m.",
         f"Raise it to the power {bw:g}: {read[1] - aw:g}^{bw:g} = {(read[1] - aw) ** bw:g}.",
         f"Multiply by the constant {Cw:g}: Q = {Cw:g} x {(read[1] - aw) ** bw:g} = {q24:.1f} m3/s at a stage of {read[1]:g} m.",
         f"For a stage of {read[0]:g} m the same steps give {Cw:g} x ({read[0]:g} - {aw:g})^{bw:g} = {Cw:g} x {(read[0] - aw) ** bw:g} = {q14:.1f} m3/s.",
         f"Raising the stage by {read[1] - read[0]:g} m multiplied the discharge by {q24 / q14:.0f}, so the curve is steep: a small rise in stage means a large rise in flow."],
        cite_terms=["rating curve", "stage", "discharge"],
        computed={"kind": "sg_rating_discharge", "inputs": {"C": Cw, "a": aw, "beta": bw, "stage": read[1]}, "answer": q24}))

    # ---- calc-1: one panel
    w1, d1, v1 = 3.0, 1.2, 0.50
    a1 = panel_discharge(w1, d1, v1)                                 # 1.80
    wr1 = [(w1 * v1, "Left out the depth; a panel's area is its width times its depth."),
           (d1 * v1, "Left out the width; a panel's area is its width times its depth."),
           (w1 * d1 / v1, "Divided by the velocity; discharge is area TIMES velocity.")]
    _gap(a1, [x for x, _ in wr1])
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-1", "One panel's discharge",
        f"In an area-velocity measurement one panel of the stream is {w1:g} m wide and {d1:g} m deep, and the current meter reads a mean velocity of {v1:.2f} m/s in it. What is the discharge of this panel?",
        a1, wr1, lambda x: f"{x:.2f} m3/s",
        f"Panel discharge = width x depth x velocity = {w1:g} x {d1:g} x {v1:.2f} = {a1:.2f} m3/s.",
        "application", rng, computed={"kind": "sg_panel_discharge", "inputs": {"width": w1, "depth": d1, "velocity": v1}, "answer": a1},
        cite_terms=["discharge measurement", "velocity"]))

    # ---- calc-2: full mid-section measurement, unequal spacing
    s2 = [0.0, 2.0, 5.0, 9.0, 12.0]
    d2 = [0.0, 0.6, 1.5, 1.0, 0.0]
    v2 = [0.0, 0.20, 0.60, 0.40, 0.0]
    a2 = midsection_discharge(s2, d2, v2)                            # 4.85
    prev_w = [s2[i] - s2[i - 1] for i in range(1, 4)]
    wrong_prev = sum(prev_w[i] * d2[i + 1] * v2[i + 1] for i in range(3))       # 4.54
    wrong_deep = s2[-1] * max(d2) * v2[d2.index(max(d2))]                        # 10.8
    wrong_nowidth = sum(d2[i] * v2[i] for i in range(5))                         # 1.42
    wr2 = [(wrong_prev, "Used the distance back to the previous vertical as the panel width; the mid-section width is HALF the distance from the vertical before to the vertical after."),
           (wrong_deep, "Applied the deepest vertical's depth and velocity to the whole stream width; each panel needs its own depth and velocity."),
           (wrong_nowidth, "Added depth x velocity for each vertical and forgot to multiply by the panel widths.")]
    _gap(a2, [x for x, _ in wr2])
    rows2 = "\n".join(f"station {s2[i]:g} m: depth {d2[i]:g} m, velocity {v2[i]:.2f} m/s" for i in range(1, 4))
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-2", "Total discharge from three verticals",
        f"A stream channel runs from the left bank at 0 m to the right bank at {s2[-1]:g} m (both banks have zero depth). Measurements were made at three verticals:\n{rows2}\n"
        "Use the mid-section method: each vertical's panel width is half the distance from the vertical before it to the vertical after it (the banks count as the first and last stations). "
        f"For example, the vertical at {s2[1]:g} m has the bank at {s2[0]:g} m before it and the vertical at {s2[2]:g} m after it, so its panel is {(s2[2] - s2[0]) / 2:g} m wide. What is the total discharge of the stream?",
        a2, wr2, lambda x: f"{x:.2f} m3/s",
        f"Panel widths are {', '.join(f'{w:g}' for w in panel_widths(s2))} m. Panel discharges are {', '.join(f'{panel_widths(s2)[i]:g} x {d2[i + 1]:g} x {v2[i + 1]:.2f} = {panel_widths(s2)[i] * d2[i + 1] * v2[i + 1]:.2f}' for i in range(3))} m3/s, and they add to {a2:.2f} m3/s.",
        "application", rng, computed={"kind": "sg_midsection_discharge", "inputs": {"stations": s2, "depths": d2, "velocities": v2}, "answer": a2},
        cite_terms=["discharge measurement", "cross-section", "velocity"]))

    # ---- calc-3: stage -> discharge
    C3, a3_, b3 = 4.0, 0.5, 2.0
    h3 = 3.5
    a3 = rating_discharge(C3, a3_, b3, h3)                           # 36
    wr3 = [(C3 * h3 ** b3, "Forgot to subtract the zero-flow stage; the curve uses (G - a), the height ABOVE the zero-flow reading."),
           (C3 * (h3 - a3_), "Did not raise (G - a) to the power; the exponent applies to the whole bracket."),
           ((h3 - a3_) ** b3, "Left out the constant C; multiply the squared bracket by C.")]
    _gap(a3, [x for x, _ in wr3])
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-3", "Read discharge from the rating curve",
        f"A gauge has the rating curve Q = {C3:g} x (G - {a3_:g})^{b3:g}, where Q is in m3/s, G is the stage in m, and {a3_:g} m is the gauge reading at zero discharge. The gauge reads a stage of {h3:g} m. What is the discharge?",
        a3, wr3, lambda x: f"{x:.1f} m3/s",
        f"G - a = {h3:g} - {a3_:g} = {h3 - a3_:g} m; squared = {(h3 - a3_) ** b3:g}; Q = {C3:g} x {(h3 - a3_) ** b3:g} = {a3:.1f} m3/s.",
        "application", rng, computed={"kind": "sg_rating_discharge", "inputs": {"C": C3, "a": a3_, "beta": b3, "stage": h3}, "answer": a3},
        cite_terms=["rating curve", "stage", "discharge"]))

    # ---- calc-4: discharge -> stage
    Q4 = 100.0
    a4 = rating_stage(C3, a3_, b3, Q4)                               # 5.5
    wr4 = [(a4 - a3_, "Forgot to add the zero-flow stage back; G = a + (Q/C)^(1/2)."),
           (Q4 / C3 + a3_, "Divided by C but did not take the square root; undo the squaring with a square root."),
           ((Q4 ** 0.5) / C3 + a3_, "Took the square root of Q alone; the square root applies to Q / C.")]
    _gap(a4, [x for x, _ in wr4])
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-4", "Find the stage for a given flow",
        f"The same gauge uses Q = {C3:g} x (G - {a3_:g})^{b3:g} (Q in m3/s, G in m). The rating applies only for stages above {a3_:g} m. A flood forecast says the discharge will reach {Q4:g} m3/s. At what stage will the gauge read?",
        a4, wr4, lambda x: f"{x:.1f} m",
        f"Q / C = {Q4:g} / {C3:g} = {Q4 / C3:g}; the square root is {(Q4 / C3) ** 0.5:g}; add the zero-flow stage {a3_:g}: G = {a4:.1f} m.",
        "transfer", rng, computed={"kind": "sg_rating_stage", "inputs": {"C": C3, "a": a3_, "beta": b3, "Q": Q4}, "answer": a4},
        cite_terms=["rating curve", "stage", "discharge"]))

    # ---- calc-5: match
    idx = {g["term"]: i for i, g in enumerate(GLOSSARY)}
    ex.checkpoints.append(match_item(f"{SLUG}-calc-5", "Name the term", GLOSSARY, idx["Rating curve"], rng,
                                     cite_terms=["rating curve"], level="recall"))

    # ---- calc-6: why a rating curve
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-6", "Why use a rating curve?",
        "Measuring discharge with a current meter means wading or boating across the stream, so it cannot be done every hour. How can a gauge still report discharge all day and night?",
        "It records stage automatically, and a rating curve converts each stage to a discharge",
        [("It records velocity automatically, because stage and discharge are the same quantity",
          "Stage is the water-surface elevation, not the discharge; a rating curve is needed to convert one to the other."),
         ("It builds the rating curve from stage readings alone, without ever measuring discharge",
          "A rating curve is built from repeated discharge measurements made at many different stages."),
         ("It measures the width of the stream each hour and multiplies it by a fixed velocity",
          "Velocity changes with stage, so a fixed velocity would be wrong; the rating curve links stage to discharge instead.")],
        "Stage is easy to record continuously. Hydrologists measure discharge by current meter at many stages, including floods and droughts, to build the rating curve; after that every stage reading converts to a discharge.",
        "transfer", rng, computed={"kind": "table:rule", "rule": "stage_surrogate_for_discharge"},
        cite_terms=["rating curve", "stage", "stream gauge"]))

    # ---- calc-7: shifting control
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-7", "A shifting control",
        "A flood deposits a bar of gravel on the channel bed just below a stream gauge. Afterwards, the same stage carries LESS discharge than it did before. What does this do to the old rating curve?",
        "It now overstates discharge at a given stage, so new discharge measurements are needed to update it",
        [("It now understates discharge at a given stage, so new discharge measurements are needed to update it",
          "Direction reversed: the old curve assigns the old, larger discharge to each stage, so it overstates the real flow."),
         ("It is still correct, because a rating curve depends only on stage and never on the channel",
          "A rating curve depends on the channel at the gauge; erosion or deposition shifts the stage-discharge relationship."),
         ("It is still correct, because deposition changes the velocity but never changes the stage-discharge relationship",
          "Deposition changes the channel control, which changes the stage-discharge relationship; the curve must be re-measured.")],
        "Erosion or deposition at the gauge site produces a shifting control: the same stage no longer means the same discharge, so the old curve reads too high after deposition and must be re-measured.",
        "transfer", rng, computed={"kind": "table:rule", "rule": "shifting_control_after_deposition"},
        cite_terms=["rating curve", "stage", "deposition"]))
    return ex
