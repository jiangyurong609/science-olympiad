"""fw-discharge-velocity-regimes: discharge Q = A * v, flow regimes, baseflow, stream load.

Scope 3.f.i (flow regimes: perennial, intermittent, ephemeral) and 3.f.ii (discharge, velocity and
load: water and sediment). Facts are supported by:
  * Wikipedia "Discharge (hydrology)": Q = A * mean velocity, units m^3/s or ft^3/s; larger flows
    transport more sediment and larger particles.
  * Wikipedia "Stream" (the ephemeral/intermittent/perennial sections): a perennial stream flows
    continuously all year; intermittent streams have water in a well-defined channel for part of the
    year; ephemeral streams rely mainly on storm runoff and have a bed above the water table; the
    stream load is the solid matter carried, and capacity and competence depend on velocity.
  * Wikipedia "Baseflow": the part of streamflow sustained between precipitation events by delayed
    pathways such as groundwater.
Figures: a labelled cross-section with depth readings, and a daily-flow comparison of the three regimes.
"""
from __future__ import annotations

from matplotlib.patches import Rectangle, FancyArrowPatch

from app.services.fw_course import derive as D
from app.services.fw_course.common import (
    C_BROWN, C_GREEN, C_INK, C_ORANGE, C_RED, C_ROCK_LIGHT, C_SAND, C_WATER, C_WATER_LIGHT, C_PURPLE,
    BuildCtx, LessonExtras, Refuse, fnum, match_item, numeric_choices, checkpoint, worked_example,
)
from app.services.fw_course.derive import derive

SLUG = "fw-discharge-velocity-regimes"


# ----------------------------------------------------------------------------- formulas
@derive("fwdv_mean_depth")
def mean_depth(readings: list) -> float:
    """Mean of depth readings taken at the centre of equal-width strips (m or ft)."""
    return sum(readings) / len(readings)


@derive("fwdv_area_from_readings")
def area_from_readings(width: float, readings: list) -> float:
    """A = width x mean depth, for readings at the centres of equal-width strips."""
    return width * mean_depth(readings)


@derive("fwdv_discharge_from_readings")
def discharge_from_readings(width: float, readings: list, velocity: float) -> float:
    """Q = A * v with A built from depth readings."""
    return D.discharge(area_from_readings(width, readings), velocity)


@derive("fwdv_regime")
def regime(flow_days: int, total_days: int, storm_only: bool) -> str:
    """Flow regime from a year's record.

    perennial: flows every day; ephemeral: flows only in direct response to storms (all flow days are
    storm-linked); intermittent: flows for part of the year but not only in storm response.
    """
    if flow_days >= total_days:
        return "perennial"
    if storm_only:
        return "ephemeral"
    return "intermittent"


def _gap(key: float, wrongs: list[float], rel: float = 0.03) -> None:
    for w in wrongs:
        if abs(w - key) <= rel * max(abs(key), 1e-9):
            raise Refuse(f"distractor {w} is too close to key {key}")


GLOSSARY = [
    {"term": "Perennial stream", "group": "regime", "desc": "A stream that flows continuously all year."},
    {"term": "Intermittent stream", "group": "regime",
     "desc": "A stream with a well-defined channel that carries water for only part of the year, usually a wet season."},
    {"term": "Ephemeral stream", "group": "regime",
     "desc": "A stream that flows only briefly, in direct response to storm runoff."},
    {"term": "Baseflow", "group": "water",
     "desc": "The part of streamflow sustained between storms by slow, delayed pathways such as groundwater."},
    {"term": "Discharge", "group": "water",
     "desc": "The volume of water passing a cross-section of a stream per unit of time, such as m3/s or cfs."},
    {"term": "Stream load", "group": "water",
     "desc": "The solid matter, mostly sediment, that a stream carries."},
]


# ----------------------------------------------------------------------------- figures
def _cross_section(figs, W, readings, v, A, Q) -> None:
    fig, ax = figs.new(8, 6)
    n = len(readings)
    strip = W / n
    bank_top = -0.55
    ax.set_xlim(-2.2, W + 2.2)
    ax.set_ylim(2.55, -1.55)
    # ground
    ax.add_patch(Rectangle((-2.2, bank_top), 2.2, 4.0, color=C_SAND, zorder=1))
    ax.add_patch(Rectangle((W, bank_top), 2.2, 4.0, color=C_SAND, zorder=1))
    for i, d in enumerate(readings):
        x0 = i * strip
        ax.add_patch(Rectangle((x0, 0), strip, d, facecolor=C_WATER_LIGHT, edgecolor=C_WATER, lw=1.2, zorder=2))
        ax.plot([x0 + strip / 2] * 2, [0, d], color=C_INK, lw=1.3, zorder=4)
        ax.plot([x0 + strip / 2], [d], marker="v", color=C_INK, ms=6, zorder=4)
        ax.text(x0 + strip / 2, d / 2, f"{d:.1f} m", ha="center", va="center", fontsize=10, weight="bold",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85), zorder=5)
    ax.plot([0, W], [0, 0], color=C_WATER, lw=2, zorder=3)
    ax.text(W + 0.15, 0.0, "water surface", fontsize=9, va="bottom", ha="left", color="#0b4f8a")
    ax.add_patch(Rectangle((-2.2, 2.0), W + 4.4, 0.55, color=C_BROWN, zorder=1))
    ax.text(W / 2, 2.3, "streambed", ha="center", va="center", color="white", fontsize=9.5, weight="bold", zorder=5)
    ax.add_patch(FancyArrowPatch((0, -0.95), (W, -0.95), arrowstyle="<|-|>", mutation_scale=14, lw=1.6, color=C_ORANGE))
    ax.text(W / 2, -1.12, f"width W = {W:g} m", ha="center", va="bottom", fontsize=11, weight="bold", color=C_ORANGE)
    ax.text(W / 2, 1.78, f"mean depth = {mean_depth(readings):.2f} m", ha="center", va="center", fontsize=10.5)
    ax.text(W / 2, -1.45, f"A = W x mean depth = {A:.1f} m2     v = {v:.2f} m/s     Q = A x v = {Q:.2f} m3/s",
            ha="center", va="bottom", fontsize=10.5, weight="bold", color=C_INK)
    ax.text(0.1, 1.55, "Depth is read at the centre\nof each of 5 equal strips", fontsize=9, color=C_INK, ha="left", va="center")
    ax.axis("off")
    ax.set_title("Measuring a cross-section: width and depth readings", pad=14)
    figs.save(fig, "cross-section",
              alt=f"Cross-section of a stream {W:g} metres wide divided into five equal strips with depth readings of {', '.join(f'{d:.1f}' for d in readings)} metres, giving an area of {A:.1f} square metres and a discharge of {Q:.2f} cubic metres per second.",
              label="Cross-sectional area from depth readings",
              note="Area is width times mean depth; multiplying by the mean velocity gives discharge.",
              generator="fw_course.lessons.discharge_velocity_regimes._cross_section")


def _regime_year(rng):
    """Daily discharge (m3/s) for one year for three streams, plus counts of flow days."""
    import math
    days = list(range(365))
    per = [round(3.0 + 1.6 * math.sin(2 * math.pi * (d - 60) / 365), 3) for d in days]
    # a few storm bumps on the perennial stream
    for d0, h in ((95, 2.2), (150, 1.5), (300, 1.8)):
        for t in range(8):
            per[(d0 + t) % 365] += h * math.exp(-t / 2.0)
    inter = []
    for d in days:
        k = (d + 65) % 365
        inter.append(round(6.0 * math.sin(math.pi * k / 210), 3) if k < 210 else 0.0)
    eph = [0.0] * 365
    starts = [192 + 15 * i + rng.randint(0, 5) for i in range(5)]
    for s, peak in zip(starts, (14.0, 9.0, 18.0, 6.0, 11.0)):
        for t in range(3):
            eph[s + t] = round(peak * math.exp(-1.1 * t), 3)
    counts = {"perennial": sum(1 for q in per if q > 0), "intermittent": sum(1 for q in inter if q > 0),
              "ephemeral": sum(1 for q in eph if q > 0)}
    return days, per, inter, eph, counts


def _regimes(figs, rng) -> dict:
    days, per, inter, eph, counts = _regime_year(rng)
    import matplotlib.pyplot as plt
    plt.rcParams["font.size"] = 10
    fig, axes = plt.subplots(3, 1, figsize=(8, 6), sharex=True)
    spec = [(per, C_WATER, "-", "Perennial stream", f"flow on {counts['perennial']} of 365 days"),
            (inter, C_GREEN, "--", "Intermittent stream", f"flow on {counts['intermittent']} of 365 days, one wet season"),
            (eph, C_ORANGE, "-", "Ephemeral stream", f"flow on {counts['ephemeral']} days, each right after a storm")]
    for ax, (series, col, ls, name, tag) in zip(axes, spec):
        ax.fill_between(days, series, step="mid", color=col, alpha=0.25)
        ax.plot(days, series, color=col, lw=1.8, ls=ls)
        ax.set_ylim(0, max(series) * 1.35)
        ax.set_ylabel("Q (m3/s)")
        ax.set_title(f"{name}: {tag}", loc="left", fontsize=10.5)
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    axes[-1].set_xticks([15 + 30.4 * i for i in range(12)])
    axes[-1].set_xticklabels(months)
    axes[-1].set_xlim(0, 365)
    axes[-1].set_xlabel("Day of the year")
    fig.tight_layout()
    figs.save(fig, "regimes",
              alt="Three stacked daily discharge graphs for one year: a perennial stream that never dries, an intermittent stream that flows through one long wet season and is dry for months, and an ephemeral stream with a few short spikes right after storms.",
              label="Three flow regimes in one year",
              note="Perennial water never stops; intermittent water comes in a season; ephemeral water comes only with storms.",
              generator="fw_course.lessons.discharge_velocity_regimes._regimes")
    return counts


# ----------------------------------------------------------------------------- build
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The cross-section shows how width and depth readings become discharge; the year of daily flow shows how the three regimes differ.")

    # ---- worked-example channel (also drawn in the figure)
    W, readings, v = 12.0, [0.5, 1.0, 1.5, 1.0, 0.5], 0.50
    md = mean_depth(readings)
    A = D.channel_area(W, md)
    Q = D.discharge(A, v)
    cfs = Q / 0.028316846592
    counts = _regimes(ctx.figs, ctx.rng("regimes"))
    _cross_section(ctx.figs, W, readings, v, A, Q)
    ex.facts = {"W": W, "readings": readings, "v": v, "mean_depth": md, "A": A, "Q": Q,
                "flow_days": counts, "Q_cfs": cfs}

    ex.worked_examples.append(worked_example(
        "From depth readings to discharge",
        f"A stream is {W:g} m wide. Its depth is read at the centre of five equal-width strips: "
        f"{', '.join(f'{d:.1f}' for d in readings)} m. The mean velocity is {v:.2f} m/s. What is the discharge?",
        [f"Find the mean depth by adding the five readings and dividing by 5: ({' + '.join(f'{d:.1f}' for d in readings)}) / 5 = {md:.2f} m.",
         f"The cross-sectional area is width times mean depth: A = {W:g} m x {md:.2f} m = {A:.1f} m2.",
         f"Discharge is area times mean velocity: Q = A x v = {A:.1f} m2 x {v:.2f} m/s = {Q:.2f} m3/s.",
         f"The unit is a volume per time: {Q:.2f} cubic metres of water pass this cross-section every second.",
         f"In U.S. units that is about {cfs:,.0f} cubic feet per second (cfs), because 1 cfs is about 0.0283 m3/s."],
        cite_terms=["discharge", "cross-sectional area", "velocity"],
        computed={"kind": "fwdv_discharge_from_readings", "inputs": {"width": W, "readings": readings, "velocity": v},
                  "answer": Q}))

    # ---- calc-1: Q from readings (new numbers)
    W1, R1, v1 = 9.0, [0.4, 0.9, 1.4, 0.9, 0.4], 0.65
    a1 = discharge_from_readings(W1, R1, v1)                      # 4.68
    deepest = D.discharge(W1 * max(R1), v1)                       # 8.19
    summed = D.discharge(W1 * sum(R1), v1)                        # 23.40
    nodepth = W1 * v1                                             # 5.85
    _gap(a1, [deepest, summed, nodepth])
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-1", "Discharge from depth readings",
        f"A stream is {W1:g} m wide. Its depth is read at the centre of five equal-width strips: "
        f"{', '.join(f'{d:.1f}' for d in R1)} m. The mean velocity is {v1:.2f} m/s. Use A = width x mean depth and Q = A x v. What is the discharge, in m3/s (2 decimals)?",
        a1, [(deepest, "Used only the deepest reading as the depth for the whole width; the area needs the MEAN of all the readings."),
             (summed, "Added the readings instead of averaging them; the five readings must be divided by five."),
             (nodepth, "Multiplied width by velocity and left out depth; area needs both width and depth.")],
        lambda x: f"{x:.2f} m3/s",
        f"Mean depth = {mean_depth(R1):.2f} m, A = {W1:g} x {mean_depth(R1):.2f} = {W1 * mean_depth(R1):.2f} m2, Q = {W1 * mean_depth(R1):.2f} x {v1:.2f} = {a1:.2f} m3/s.",
        "application", rng,
        computed={"kind": "fwdv_discharge_from_readings", "inputs": {"width": W1, "readings": R1, "velocity": v1}, "answer": a1},
        cite_terms=["discharge", "cross-sectional area"]))

    # ---- calc-2: Q in cfs
    w2, d2, v2 = 20.0, 2.5, 3.0
    A2 = D.channel_area(w2, d2)
    a2 = D.discharge(A2, v2)                                      # 150 cfs
    wrong2 = [(A2 + v2, "Added the area and the velocity; discharge is their PRODUCT."),
              (w2 * v2, "Left out the depth: area is width times depth, not width alone."),
              (d2 * v2, "Left out the width: area is width times depth, not depth alone.")]
    _gap(a2, [x for x, _ in wrong2])
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-2", "Discharge in cubic feet per second",
        f"A rectangular channel is {w2:g} ft wide with a mean depth of {d2:g} ft. The mean velocity is {v2:g} ft/s. What is the discharge in cubic feet per second (cfs)?",
        a2, wrong2, lambda x: f"{fnum(x, 1)} cfs",
        f"A = {w2:g} ft x {d2:g} ft = {A2:g} ft2, and Q = A x v = {A2:g} x {v2:g} = {a2:g} ft3/s = {a2:g} cfs.",
        "application", rng, computed={"kind": "discharge", "inputs": {"area": A2, "velocity": v2}, "answer": a2},
        cite_terms=["cubic feet per second", "discharge"]))

    # ---- calc-3: cfs -> m3/s
    c3 = 200.0
    a3 = D.cfs_to_m3s(c3)                                          # 5.663
    a3_text = round(c3 * 0.0283, 2)
    if f"{a3:.2f}" != f"{a3_text:.2f}":
        raise Refuse("rounded conversion factor changes the keyed answer")
    wrong3 = [(c3 / 0.0283, "Divided by 0.0283 instead of multiplying; one cfs is a SMALL flow in m3/s, so the number must get smaller."),
              (c3 * 0.3048, "Used the length conversion (0.3048 m per ft) once; a volume per second needs the factor cubed."),
              (c3 * 3.2808, "Multiplied by the number of feet in a metre, converting in the wrong direction and only once.")]
    _gap(a3, [x for x, _ in wrong3])
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-3", "Convert cfs to m3/s",
        f"A stream gage reports a discharge of {c3:g} cubic feet per second (cfs). Use 1 cfs = 0.0283 m3/s. What is the discharge in m3/s (2 decimals)?",
        a3, wrong3, lambda x: f"{fnum(x, 2)} m3/s",
        f"{c3:g} cfs x 0.0283 m3/s per cfs = {a3:.2f} m3/s.",
        "application", rng, computed={"kind": "unit_convert_cfs_to_m3s", "inputs": {"cfs": c3}, "answer": a3},
        cite_terms=["cubic feet per second", "discharge"]))

    # ---- calc-4: back-solve velocity
    Q4, w4, d4 = 12.0, 10.0, 1.5
    A4 = D.channel_area(w4, d4)
    a4 = D.velocity_from_q(Q4, A4)                                  # 0.80
    wrong4 = [(Q4 * A4, "Multiplied Q by the area; to find velocity DIVIDE discharge by area."),
              (Q4 / w4, "Divided by the width only; the area uses width times depth."),
              (A4 / Q4, "Inverted the division: velocity is discharge divided by area, not area divided by discharge.")]
    _gap(a4, [x for x, _ in wrong4])
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-4", "Find the mean velocity",
        f"A stream carries a discharge of {Q4:g} m3/s through a rectangular cross-section {w4:g} m wide and {d4:g} m deep. What is the mean velocity (2 decimals)?",
        a4, wrong4, lambda x: f"{x:.2f} m/s",
        f"A = {w4:g} x {d4:g} = {A4:g} m2, and v = Q / A = {Q4:g} / {A4:g} = {a4:.2f} m/s.",
        "application", rng, computed={"kind": "velocity_from_q", "inputs": {"Q": Q4, "area": A4}, "answer": a4},
        cite_terms=["velocity", "discharge"]))

    # ---- calc-5: classify intermittent from a year's record
    fd5, td5 = 205, 365
    k5 = regime(fd5, td5, False)
    assert k5 == "intermittent"
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-5", "Classify the stream",
        f"Creek A has a well-defined channel. Over one year it carried water on {fd5} of {td5} days, all in one unbroken wet season from November through May, "
        "including many days with no rain at all. It was dry from June through October. How should Creek A be classified?",
        "Intermittent: it flows for part of the year, in a seasonal wet period",
        [("Perennial: it flows continuously all year",
          "Perennial streams never stop flowing; Creek A was dry for five months."),
         ("Ephemeral: it flows only briefly after individual storms",
          "Ephemeral flow lasts only a short time after storms; Creek A flowed for a whole season, even on days without rain."),
         ("Perennial: its channel is well defined, so it must flow all year",
          "A well-defined channel does not guarantee year-round flow; Creek A was dry from June through October.")],
        f"Creek A flowed on {fd5} of {td5} days in one wet season and not only after storms, so it is intermittent. Perennial streams flow all year; ephemeral streams flow only in direct response to storm runoff.",
        "application", rng, computed={"kind": "fwdv_regime", "inputs": {"flow_days": fd5, "total_days": td5, "storm_only": False}, "answer": k5},
        cite_terms=["intermittent", "perennial", "ephemeral"]))

    # ---- calc-6: match (ephemeral)
    idx = {r["term"]: i for i, r in enumerate(GLOSSARY)}
    ex.checkpoints.append(match_item(f"{SLUG}-calc-6", "Name the stream type", GLOSSARY, idx["Ephemeral stream"], rng,
                                     cite_terms=["ephemeral"], level="recall"))

    # ---- calc-7: load rule
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-7", "Floods and sediment load",
        "A heavy storm raises a stream's discharge and makes its water move much faster than at low flow. Compared with low flow, what should happen to the sediment the stream can carry?",
        "It can carry more and larger particles, because faster flow has more force",
        [("It carries less sediment, because the extra water dilutes the load",
          "Extra water does not dilute sediment away; a faster, larger flow has more force to pick up and move particles."),
         ("It carries the same sediment, because load depends only on the rock type",
          "Rock type affects what is available, but the amount and size of particles a stream can move depend on its velocity and discharge."),
         ("It carries only fine particles, because fast water cannot move large ones",
          "It is the reverse: faster water can move LARGER particles, not only fine ones.")],
        "Both the amount a stream can carry (capacity) and the largest particle it can move (competence) increase with velocity, so larger flows transport more sediment and larger particles.",
        "transfer", rng, computed={"kind": "table:rule", "rule": "load_increases_with_velocity"},
        cite_terms=["sediment", "load", "velocity"]))
    # withdrawn after review: the sediment-carrying-capacity item tests content the lesson text does not teach
    ex.checkpoints = [c for c in ex.checkpoints if c['id'] not in {'fw-discharge-velocity-regimes-calc-7'}]
    return ex
