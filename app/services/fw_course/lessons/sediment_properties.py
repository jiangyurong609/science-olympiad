"""fw-sediment-properties: grain size (Wentworth), sorting, rounding and sphericity.

Scope item 3.d.ii. Facts checked against the local source pages:
  * Grain_size (Wikipedia, Wentworth chart): boulder > 256 mm; cobble 64-256; pebble 4-64;
    granule 2-4; sand 62.5 um - 2 mm; silt 3.9-62.5 um; clay < 3.9 um (1/256 mm). The phi scale is
    phi = -log2(D / 1 mm).
  * Sorting_(sediment): sorting describes the spread of grain sizes; well sorted = similar sizes,
    poorly sorted = mixed sizes; well sorted deposits are commonly porous and permeable, poorly sorted
    ones have low porosity and permeability.
  * Roundness_(geology): roundness is the smoothing of corners by abrasion; six visual categories
    (very angular ... well-rounded); rounding can indicate distance/time of transport; alluvium of major
    rivers tends to be well rounded, ephemeral streams leave angular clasts.
Sorting is classified with the source's own inclusive graphic standard deviation
sigma = (phi84 - phi16)/4 + (phi95 - phi5)/6.6 and its thresholds (<0.35 very well, 0.35-0.50 well, 0.50-1.00
moderately, 1.00-2.00 poorly, 2.00-4.00 very poorly, >4.00 extremely poorly sorted), printed in every stem that uses
them. phiN = grain size in phi units at which N% of the sample mass is coarser (Folk and Ward percentile).
"""
from __future__ import annotations

import math

import numpy as np
from matplotlib.patches import Polygon, Rectangle

from app.services.fw_course.derive import derive
from app.services.fw_course.common import (
    C_BROWN, C_CLAY, C_INK, C_ORANGE, C_PURPLE, C_ROCK, C_ROCK_LIGHT, C_SAND, C_WATER,
    BuildCtx, LessonExtras, Refuse, checkpoint, fnum, match_item, numeric_choices, worked_example,
)

SLUG = "fw-sediment-properties"

# (upper bound in mm, name); a grain exactly on a bound is refused (boundary case).
WENTWORTH = [(0.004, "clay"), (0.0625, "silt"), (2.0, "sand"), (4.0, "granule"),
             (64.0, "pebble"), (256.0, "cobble"), (math.inf, "boulder")]
WENT_TEXT = ("Wentworth classes (diameter): clay below 0.004 mm; silt 0.004 to 0.0625 mm; sand 0.0625 to 2 mm; "
             "granule 2 to 4 mm; pebble 4 to 64 mm; cobble 64 to 256 mm; boulder above 256 mm.")
SORT_TEXT = ("Sorting is measured by sigma = (phi84 - phi16) / 4 + (phi95 - phi5) / 6.6, where phi5, phi16, phi84 and phi95 are the 5th, 16th, 84th and 95th percentile grain sizes of the sample, read from its cumulative curve in phi units (phi = -log2 of the diameter in mm). "
             "Classes: sigma below 0.35 is very well sorted; 0.35 to 0.50 well sorted; 0.50 to 1.00 moderately sorted; "
             "1.00 to 2.00 poorly sorted; 2.00 to 4.00 very poorly sorted; above 4.00 extremely poorly sorted.")


@derive("sed_wentworth_class")
def wentworth_class(d_mm: float) -> str:
    for hi, name in WENTWORTH:
        if abs(d_mm - hi) < 1e-12:
            raise Refuse(f"{d_mm} mm sits on a Wentworth class boundary")
        if d_mm < hi:
            return name
    raise AssertionError


@derive("sed_um_to_mm")
def um_to_mm(um: float) -> float:
    return um / 1000.0


@derive("sed_interval_percent")
def interval_percent(finer_upper: float, finer_lower: float) -> float:
    """Percent of sample mass between two sieves = (% finer than the upper sieve) - (% finer than the lower)."""
    return finer_upper - finer_lower


@derive("sed_phi_to_mm")
def phi_to_mm(phi: float) -> float:
    """D (mm) = 2 ** (-phi), from phi = -log2(D / 1 mm)."""
    return 2.0 ** (-phi)


@derive("sed_phi_percentile")
def phi_percentile(finer: list, sieves_mm: list, n_coarser: float) -> float:
    """phiN: phi at which N% of the mass is coarser, by straight-line interpolation of the cumulative
    percent-finer values (listed coarse -> fine) against phi."""
    target = 100.0 - n_coarser
    phis = [-math.log2(x) for x in sieves_mm]
    for i in range(len(finer) - 1):
        hi, lo = finer[i], finer[i + 1]
        if lo <= target <= hi and hi != lo:
            return phis[i] + (hi - target) / (hi - lo) * (phis[i + 1] - phis[i])
    raise Refuse(f"{n_coarser}% coarser lies outside the sieve data")


@derive("sed_sigma")
def sigma_i(phi5: float, phi16: float, phi84: float, phi95: float) -> float:
    """Inclusive graphic standard deviation (phi units): (phi84 - phi16)/4 + (phi95 - phi5)/6.6."""
    return (phi84 - phi16) / 4.0 + (phi95 - phi5) / 6.6


SIGMA_CLASSES = [(0.35, "very well sorted"), (0.50, "well sorted"), (1.00, "moderately sorted"),
                 (2.00, "poorly sorted"), (4.00, "very poorly sorted"), (math.inf, "extremely poorly sorted")]


def sigma_class(sigma: float) -> str:
    for hi, name in SIGMA_CLASSES:
        if abs(sigma - hi) < 0.03:
            raise Refuse(f"sigma {sigma:.3f} sits within 0.03 of the {hi} threshold")
        if sigma < hi:
            return name
    raise AssertionError


@derive("sed_sorting_class")
def sorting_class(phi5: float, phi16: float, phi84: float, phi95: float) -> str:
    return sigma_class(sigma_i(phi5, phi16, phi84, phi95))


# ---------------------------------------------------------------- data used by figures and examples
SIEVES = [2.0, 1.0, 0.5, 0.25, 0.125, 0.0625]             # mm, each interval is a factor of two
SAMPLE_A = [100, 97, 85, 35, 5, 1]                          # beach sand: % finer than each sieve (worked example)
SAMPLE_B_SIEVES = [64.0, 32.0, 16.0, 8.0, 4.0, 2.0, 1.0, 0.5, 0.25, 0.125, 0.0625]
SAMPLE_B = [100, 86, 72, 60, 50, 40, 31, 22, 14, 8, 4]      # glacial till: wide spread, no dominant interval



# ---------------------------------------------------------------- figures
def _wentworth_figure(figs) -> None:
    fig, ax = figs.new(8, 6)
    ax.set_xscale("log")
    ax.set_xlim(0.001, 4000)
    ax.set_ylim(0, 10)
    colors = {"clay": C_CLAY, "silt": "#c9b79c", "sand": C_SAND, "granule": "#d8c27a",
              "pebble": "#b88a55", "cobble": "#8f8f8f", "boulder": "#5a5a5a"}
    lo = 0.001
    for hi, name in WENTWORTH:
        top = 4000 if math.isinf(hi) else hi
        ax.add_patch(Rectangle((lo, 4), top - lo, 3, facecolor=colors[name], edgecolor=C_INK, lw=1.2))
        mid = math.sqrt(lo * top)
        light = name in {"boulder", "cobble"}
        if name == "granule":
            ax.text(mid, 5.5, "granule", rotation=90, ha="center", va="center", fontsize=9.5,
                    weight="bold", color=C_INK)
        else:
            ax.text(mid, 5.5, name, ha="center", va="center", fontsize=11, weight="bold",
                    color="white" if light else C_INK)
        lo = top
    for hi, _ in WENTWORTH[:-1]:
        ax.plot([hi, hi], [3.4, 4], color=C_INK, lw=1)
        label = f"{hi:g}"
        ax.text(hi, 3.0, label, ha="center", va="top", fontsize=9.5)
        phi = round(-math.log2(hi), 1)
        ax.text(hi, 1.2, f"{phi:g}", ha="center", va="top", fontsize=9.5, color=C_PURPLE)
    ax.text(-0.01, 3.0, "mm", ha="right", va="top", fontsize=9.5, transform=ax.get_yaxis_transform())
    ax.text(-0.01, 1.2, "phi", ha="right", va="top", fontsize=9.5, color=C_PURPLE, transform=ax.get_yaxis_transform())
    ax.annotate("", xy=(2500, 8.6), xytext=(0.0015, 8.6),
                arrowprops=dict(arrowstyle="-|>", color=C_INK, lw=1.8))
    ax.text(0.0015, 9.2, "grain diameter increases", fontsize=10, va="bottom")
    ax.text(2, 0.2, "Every boundary is a power of 2 mm, so the axis is logarithmic.",
            ha="center", va="top", fontsize=9)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_visible(False)
    ax.set_yticks([])
    ax.set_xticks([])
    ax.minorticks_off()
    ax.set_title("The Wentworth grain-size scale")
    figs.save(fig, "wentworth",
              alt="Horizontal logarithmic scale of grain diameter from 0.001 to 1000 millimetres split into clay, silt, sand, granule, pebble, cobble and boulder bands, with boundary sizes in millimetres and in phi units.",
              label="The Wentworth scale", note="Class boundaries in millimetres (black) and phi units (purple, phi = -log2 of the diameter in mm).",
              generator="fw_course.lessons.sediment_properties._wentworth_figure")


def _curves_figure(figs) -> None:
    fig, ax = figs.new(8, 6)
    ax.set_xscale("log")
    ax.plot(SIEVES + [0.03], SAMPLE_A + [0], marker="o", color=C_WATER, lw=2.4, label="Sample A: beach sand")
    ax.plot(SAMPLE_B_SIEVES + [0.03], SAMPLE_B + [0], marker="s", color=C_ORANGE, lw=2.4, ls="--",
            label="Sample B: glacial till")
    ax.set_xlim(0.03, 100)
    ax.set_ylim(0, 105)
    ax.set_xticks([0.0625, 0.25, 1, 4, 16, 64])
    ax.set_xticklabels(["0.0625", "0.25", "1", "4", "16", "64"])
    ax.minorticks_off()
    ax.set_xlabel("Sieve size (mm), logarithmic axis")
    ax.set_ylabel("Cumulative percent of mass finer than the sieve size")
    ax.grid(True, axis="y", color="#dddddd", lw=0.8)
    ax.annotate("steeper climb:\nmost grains fall in\na narrow size range", xy=(0.3, 58), xytext=(0.04, 80),
                fontsize=9.5, color=C_WATER, arrowprops=dict(arrowstyle="-|>", color=C_WATER))
    ax.annotate("gradual climb:\ngrains spread over\nmany sizes", xy=(5.5, 46), xytext=(8, 12),
                fontsize=9.5, color=C_ORANGE, arrowprops=dict(arrowstyle="-|>", color=C_ORANGE))
    ax.legend(loc="upper left", bbox_to_anchor=(0.02, 0.99), fontsize=9.5, frameon=False)
    ax.set_title("Grain-size distributions as cumulative curves")
    figs.save(fig, "curves",
              alt="Cumulative percent-finer curves against sieve size on a logarithmic axis: Sample A beach sand rises steeply between 0.125 and 0.5 millimetres while Sample B glacial till rises gradually from 0.06 to 64 millimetres.",
              label="Two cumulative grain-size curves", note="A steeper cumulative curve means the grains are closer in size (better sorted); a gradual curve means a wider mix (more poorly sorted).",
              generator="fw_course.lessons.sediment_properties._curves_figure")


def _chaikin(pts: np.ndarray, t: float) -> np.ndarray:
    out = []
    n = len(pts)
    for i in range(n):
        p, q = pts[i], pts[(i + 1) % n]
        out.append((1 - t) * p + t * q)
        out.append(t * p + (1 - t) * q)
    return np.array(out)


def _grain(rng, n: int, rough: float, rounding: int, flat: bool) -> np.ndarray:
    ang = np.linspace(0, 2 * math.pi, n, endpoint=False) + rng.uniform(-0.15, 0.15)
    rad = 1 + np.array([rng.uniform(-rough, rough) for _ in range(n)])
    pts = np.column_stack([rad * np.cos(ang), rad * np.sin(ang)])
    if flat:
        pts = pts * np.array([1.25, 0.45])
    plan = {0: [], 1: [0.1], 2: [0.22], 3: [0.3, 0.18], 4: [0.25, 0.25], 5: [0.25, 0.25, 0.25, 0.25]}[rounding]
    for t in plan:
        pts = _chaikin(pts, t)
    return pts


def _shape_figure(figs, ctx: BuildCtx) -> None:
    rng = ctx.rng("shapes")
    fig, ax = figs.new(8, 6)
    ax.set_xlim(0, 6)
    ax.set_ylim(-0.1, 2.5)
    ax.set_aspect("equal")
    names = ["Very\nangular", "Angular", "Sub-\nangular", "Sub-\nrounded", "Rounded", "Well-\nrounded"]
    for col in range(6):
        for row, flat in enumerate((False, True)):
            seed_rng = ctx.rng(f"shape{col}{row}")
            pts = _grain(seed_rng, 8 if col < 2 else 7, 0.28 if col < 3 else 0.12, col, flat)
            scale = 0.38
            y = 1.7 - 1.05 * row
            pts = pts * scale + np.array([col + 0.5, y])
            ax.add_patch(Polygon(pts, closed=True, facecolor=C_SAND if row == 0 else "#d9bf8c",
                                 edgecolor=C_INK, lw=1.6))
        ax.text(col + 0.5, 0.0, names[col], ha="center", va="top", fontsize=9.5)
    ax.text(-0.05, 1.7, "High\nsphericity", ha="right", va="center", fontsize=9.5)
    ax.text(-0.05, 0.65, "Low\nsphericity", ha="right", va="center", fontsize=9.5)
    ax.annotate("", xy=(5.9, 2.4), xytext=(0.1, 2.4), arrowprops=dict(arrowstyle="-|>", color=C_INK, lw=1.6))
    ax.text(3, 2.45, "rounding increases (corners smoother)", ha="center", va="bottom", fontsize=10)
    ax.axis("off")
    ax.set_title("Rounding and sphericity are separate properties", pad=22)
    figs.save(fig, "shapes",
              alt="A grid of twelve grain outlines. Columns run from very angular to well-rounded; the top row has high sphericity (nearly equidimensional grains) and the bottom row low sphericity (flat elongated grains).",
              label="Rounding versus sphericity", note="Across: rounding of corners. Down: overall form. A flat grain can be well rounded, and a blocky grain can be very angular.",
              generator="fw_course.lessons.sediment_properties._shape_figure")


# ---------------------------------------------------------------- build
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The scale fixes the class names, the curves show what sorting looks like in data, and the grid separates rounding from sphericity.")

    intervals_a = [SAMPLE_A[i] - SAMPLE_A[i + 1] for i in range(len(SAMPLE_A) - 1)] + [SAMPLE_A[-1]]
    phis_s = [-math.log2(x) + 0.0 for x in SIEVES]
    pa = {n: round(phi_percentile(SAMPLE_A, SIEVES, n), 2) for n in (5, 16, 84, 95)}
    sig_a = round(sigma_i(pa[5], pa[16], pa[84], pa[95]), 2)
    verdict_a = sigma_class(sig_a)
    ex.facts = {"sample_a_finer": SAMPLE_A, "sample_a_intervals": intervals_a, "sample_a_phi_percentiles": pa,
                "sample_a_sigma": sig_a, "verdict_a": verdict_a, "wentworth_upper_bounds_mm": [b for b, _ in WENTWORTH[:-1]]}
    _wentworth_figure(ctx.figs)
    _curves_figure(ctx.figs)
    _shape_figure(ctx.figs, ctx)

    # one hand-followable interpolation for the example: phi16 sits between the 0.5 mm and 0.25 mm sieves
    i16 = next(i for i in range(len(SAMPLE_A) - 1) if SAMPLE_A[i + 1] <= 84 <= SAMPLE_A[i])
    fmt_sieves = ", ".join(f"{fnum(s_, 4).rstrip('0').rstrip('.')} mm: {p}%" for s_, p in zip(SIEVES, SAMPLE_A))
    ex.worked_examples.append(worked_example(
        "From a sieve test to a sorting class",
        f"A sample of beach sand is shaken through a stack of sieves, each with openings half the size of the one above. "
        f"The cumulative percent of the sample mass that is finer than each sieve size is: {fmt_sieves}. "
        f"{SORT_TEXT} How well sorted is the sample?",
        [f"Each sieve size is a whole number of phi units because phi = -log2(D): 2 mm is {phis_s[0]:g}, 1 mm is {phis_s[1]:g}, 0.5 mm is {phis_s[2]:g}, 0.25 mm is {phis_s[3]:g}, 0.125 mm is {phis_s[4]:g} and 0.0625 mm is {phis_s[5]:g} phi.",
         f"The mass between two neighbouring sieves is the percent finer than the upper sieve minus the percent finer than the lower sieve; for example 0.5 mm to 0.25 mm holds {SAMPLE_A[2]} - {SAMPLE_A[3]} = {SAMPLE_A[2] - SAMPLE_A[3]}% of the sample.",
         f"phi16 is where 16% is coarser, which means 84% is finer. That lies between {SAMPLE_A[i16 + 1]}% at {phis_s[i16 + 1]:g} phi and {SAMPLE_A[i16]}% at {phis_s[i16]:g} phi, so phi16 = {phis_s[i16 + 1]:g} - (84 - {SAMPLE_A[i16 + 1]}) / ({SAMPLE_A[i16]} - {SAMPLE_A[i16 + 1]}) x 1 = {pa[16]:.2f}.",
         f"The same interpolation gives phi5 = {pa[5]:.2f}, phi84 = {pa[84]:.2f} and phi95 = {pa[95]:.2f} (rounded to 2 decimals).",
         f"sigma = ({pa[84]:.2f} - {pa[16]:.2f}) / 4 + ({pa[95]:.2f} - {pa[5]:.2f}) / 6.6 = {(pa[84] - pa[16]) / 4:.2f} + {(pa[95] - pa[5]) / 6.6:.2f} = {sig_a:.2f}.",
         f"A sigma of {sig_a:.2f} lies between 0.50 and 1.00, so the sample is {verdict_a}. Its steep cumulative curve shows most grains share a narrow size range, but the spread is not small enough to call it well sorted."],
        cite_terms=["sorting", "grain size", "sieve"],
        computed={"kind": "sed_sorting_class", "inputs": {"phi5": pa[5], "phi16": pa[16], "phi84": pa[84], "phi95": pa[95]}, "answer": verdict_a}))

    # ---- calc-1: micrometres -> mm -> class (unit conversion)
    um = 250
    mm = um_to_mm(um)
    right = wentworth_class(mm)
    wrongs = []
    for factor, why in ((1.0, "Read 250 micrometres as 250 mm: a micrometre is a thousandth of a millimetre, not a millimetre."),
                        (1 / 100, "Divided by 100 instead of 1000 when converting micrometres to millimetres."),
                        (1 / 10, "Divided by 10 instead of 1000 when converting micrometres to millimetres.")):
        wrongs.append((wentworth_class(um * factor), why))
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-1", "Convert, then classify",
        f"A sieve analysis reports a grain diameter of {um} micrometres (1 micrometre = 0.001 mm). {WENT_TEXT} Which class does this grain belong to?",
        right.capitalize(), [(w.capitalize(), m) for w, m in wrongs],
        f"{um} micrometres = {um} x 0.001 = {fnum(mm, 2)} mm, which lies between 0.0625 and 2 mm, so the grain is {right}.",
        "application", rng, computed={"kind": "sed_wentworth_class", "inputs": {"d_mm": mm}, "answer": right},
        cite_terms=["Wentworth", "sand", "grain size"]))

    # ---- calc-2: phi -> mm
    phi2 = 3
    a2 = phi_to_mm(phi2)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-2", "Phi to millimetres",
        f"Grain size is often given in phi units, where phi = -log2(D / 1 mm), so D = 2 raised to the power of minus phi, in mm. A sediment has a mean grain size of {phi2} phi. What is its mean diameter?",
        a2, [(2.0 ** phi2, "Dropped the minus sign: a positive phi means a grain smaller than 1 mm, so the diameter is a fraction of a millimetre."),
             (1.0 / phi2, "Divided 1 by phi; the relation is a power of 2, not a simple reciprocal."),
             (10.0 ** (-phi2), "Used 10 as the base instead of 2.")],
        lambda v: f"{v:.3g} mm", f"D = 2^(-{phi2}) = 1 / {2 ** phi2} = {a2:g} mm, which is in the sand range (0.0625 to 2 mm).",
        "application", rng, computed={"kind": "sed_phi_to_mm", "inputs": {"phi": phi2}, "answer": a2},
        cite_terms=["phi scale", "Krumbein", "grain size"]))

    # ---- calc-3: percent between two sieves
    f_up, f_low = 88, 31
    a3 = interval_percent(f_up, f_low)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-3", "Mass between two sieves",
        f"In a sieve test, {f_up}% of the sample mass is finer than 0.5 mm and {f_low}% of the sample mass is finer than 0.25 mm. What percent of the sample mass lies between 0.25 mm and 0.5 mm?",
        a3, [(f_up, f"Used the percent finer than 0.5 mm directly, which includes every grain smaller than 0.25 mm as well."),
             (f_low, "Used the percent finer than 0.25 mm, which counts only the grains smaller than the lower sieve."),
             (100 - f_low, "Took the percent coarser than 0.25 mm, which also includes everything larger than 0.5 mm.")],
        lambda v: f"{fnum(v)}%", f"Between the sieves: {f_up} - {f_low} = {a3}% of the mass.",
        "application", rng, computed={"kind": "sed_interval_percent", "inputs": {"finer_upper": f_up, "finer_lower": f_low}, "answer": a3},
        cite_terms=["grain size", "sorting"]))

    # ---- calc-4: sorting class from the source's sigma
    p4 = dict(phi5=1.2, phi16=1.5, phi84=2.3, phi95=2.9)
    sig4 = sigma_i(**p4)
    k4 = sigma_class(sig4)
    only_first = sigma_class((p4["phi84"] - p4["phi16"]) / 4.0)
    halved = sigma_class((p4["phi84"] - p4["phi16"]) / 2.0 + (p4["phi95"] - p4["phi5"]) / 3.3)
    no_div = sigma_class((p4["phi84"] - p4["phi16"]) + (p4["phi95"] - p4["phi5"]) / 6.6)
    assert len({k4, only_first, halved, no_div}) == 4
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-4", "Sorting class from phi percentiles",
        f"A river-bar sand has phi5 = {p4['phi5']}, phi16 = {p4['phi16']}, phi84 = {p4['phi84']} and phi95 = {p4['phi95']}. {SORT_TEXT} How is the sand classed?",
        k4.capitalize(),
        [(only_first.capitalize(), "Used only the first term, (phi84 - phi16) / 4, and left out the (phi95 - phi5) / 6.6 term."),
         (halved.capitalize(), "Divided by 2 and 3.3 instead of 4 and 6.6, which doubles sigma."),
         (no_div.capitalize(), "Left the first term undivided; (phi84 - phi16) must be divided by 4.")],
        f"sigma = ({p4['phi84']} - {p4['phi16']}) / 4 + ({p4['phi95']} - {p4['phi5']}) / 6.6 = {(p4['phi84'] - p4['phi16']) / 4:.2f} + {(p4['phi95'] - p4['phi5']) / 6.6:.2f} = {sig4:.2f}, which is between 0.35 and 0.50, so the sand is {k4}.",
        "application", rng, computed={"kind": "sed_sorting_class", "inputs": p4, "answer": k4},
        cite_terms=["sorting", "well sorted", "phi"]))

    # ---- calc-5: rounding as evidence of transport (transfer)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-5", "Reading transport history",
        "Two gravel deposits are made of the same rock type. Deposit P was sampled just below a steep mountain gully and its pebbles have sharp, jagged corners. Deposit Q was sampled 150 km downstream in a large river and its pebbles have smooth, curved corners. Which conclusion is best supported?",
        "Q's pebbles have been abraded over a longer distance or time of transport than P's pebbles.",
        [("P's pebbles travelled farther, because sharp corners show a long journey.", "Reversed: abrasion during transport wears corners away, so long journeys give smoother pebbles."),
         ("Q's pebbles are better rounded only because they are larger than P's pebbles.", "Size alone does not set rounding; for the same rock, more abrasion during transport gives smoother corners."),
         ("The two deposits are equally travelled, since rounding is set by rock colour.", "Rounding is the degree of smoothing by abrasion, not a matter of colour.")],
        "Rounding is the smoothing of corners by abrasion, so well-rounded pebbles of the same rock have generally travelled farther or longer than angular ones.",
        "transfer", rng, computed={"kind": "table:rounding_vs_transport", "answer": "longer transport"},
        cite_terms=["rounding", "abrasion", "angular"]))

    # ---- calc-6: sphericity vs rounding
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-6", "Shape words",
        "Sphericity describes how close a grain's overall form is to a sphere (a flat slab has low sphericity). Roundness describes how smooth its corners and edges are. A flat, slab-shaped pebble has smoothly curved edges and corners. How is it best described?",
        "Low sphericity and high roundness",
        [("High sphericity and high roundness", "A flat slab is far from a sphere, so its sphericity is low even if its edges are smooth."),
         ("Low sphericity and low roundness", "The curved, smooth edges mean the corners are rounded, so roundness is high."),
         ("High sphericity and low roundness", "Both properties are reversed: the form is flat and the corners are smooth.")],
        "Overall form (flat) gives low sphericity; smooth corners give high roundness. The two properties vary independently.",
        "application", rng, computed={"kind": "table:shape", "sphericity": "low", "roundness": "high", "answer": "low sphericity, high roundness"},
        cite_terms=["sphericity", "rounding", "roundness"]))

    # ---- calc-7: sorting and pore space (transfer)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-7", "Sorting and pore space",
        "Sample X is a well-sorted medium sand. Sample Y is a poorly sorted mix of gravel, sand and mud. Equal volumes are compared. Which statement about pore space is best supported?",
        "X generally has more pore space, because no smaller grains fill the gaps between its grains.",
        [("Y generally has more pore space, because a variety of grain sizes creates more gaps.", "Mixed sizes let small grains pack into the gaps between large ones, which reduces pore space."),
         ("X and Y have the same pore space, because porosity depends only on the total mass.", "Porosity depends on how grains pack, which sorting changes."),
         ("X generally has less pore space, because uniform grains pack together without gaps.", "Uniform grains leave gaps between them; only a mix of sizes can fill those gaps.")],
        "Well-sorted deposits are commonly porous and permeable; in poorly sorted deposits the fine grains fill spaces between the coarse grains, lowering porosity and permeability.",
        "transfer", rng, computed={"kind": "table:sorting_porosity", "answer": "well sorted has more pore space"},
        cite_terms=["sorting", "porosity", "well sorted"]))
    # withdrawn after review: the pore-space / grain-packing item tests porosity effects the lesson text does not teach
    ex.checkpoints = [c for c in ex.checkpoints if c['id'] not in {'fw-sediment-properties-calc-7'}]
    return ex
