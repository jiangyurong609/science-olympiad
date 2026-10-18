"""fw-porosity-permeability: porosity, permeability, hydraulic conductivity and specific yield.

Scope 3.g.ii (aquifers and their properties: porosity, permeability).
Supported by the local source pages Porosity, Permeability_(Earth_sciences), Hydraulic_conductivity and
Aquifer (Wikipedia):
  * porosity is void volume / total volume (a fraction 0-1 or a percentage);
  * porosity is controlled by packing and sorting, not by grain size;
  * there is no direct proportionality between porosity and hydraulic conductivity: clays can be very
    porous and still almost impermeable;
  * hydraulic conductivity values span many orders of magnitude, well-sorted gravel highest, clay lowest.
The material ranges drawn in the second figure are rounded typical textbook ranges, not site data.
Specific yield = volume that drains by gravity / total volume; specific retention = porosity - specific yield.
"""
from __future__ import annotations

import numpy as np
from matplotlib.patches import Circle, Rectangle

from app.services.fw_course.common import (
    C_BROWN, C_GREEN, C_INK, C_ORANGE, C_PURPLE, C_SAND, C_WATER, C_WATER_LIGHT, C_CLAY, C_ROCK,
    BuildCtx, LessonExtras, Refuse, fnum, match_item, numeric_choices, checkpoint, worked_example,
)
from app.services.fw_course import derive as D
from app.services.fw_course.derive import derive

SLUG = "fw-porosity-permeability"


# ----------------------------------------------------------------------------- formulas
@derive("pp_specific_yield")
def specific_yield(drained_volume: float, total_volume: float) -> float:
    """Sy = volume of water that drains by gravity / total volume of the saturated material."""
    return drained_volume / total_volume


@derive("pp_specific_retention")
def specific_retention(porosity: float, specific_yield: float) -> float:
    """Sr = n - Sy: water held against gravity in the pores."""
    return porosity - specific_yield


@derive("pp_drained_volume")
def drained_volume(specific_yield: float, area: float, drop: float) -> float:
    """Volume released from an unconfined aquifer when the water table falls: Sy * area * drop."""
    return specific_yield * area * drop


# ----------------------------------------------------------------------------- vetted tables
# Rounded typical ranges (textbook values). porosity in percent; K in metres per day.
MATERIALS = [
    {"name": "Gravel", "por": (25, 40), "k": (30, 3000)},
    {"name": "Sand", "por": (25, 50), "k": (0.1, 500)},
    {"name": "Silt", "por": (35, 50), "k": (0.0001, 2)},
    {"name": "Clay", "por": (40, 70), "k": (1e-7, 2e-4)},
    {"name": "Fractured rock", "por": (1, 10), "k": (0.001, 30)},
]

TERMS = [
    {"term": "Porosity", "group": "properties",
     "desc": "The fraction of a material's total volume that is open pore space (void volume divided by total volume)."},
    {"term": "Permeability", "group": "properties",
     "desc": "How easily fluids can pass through the connected pores of a material."},
    {"term": "Hydraulic conductivity", "group": "properties",
     "desc": "The rate at which water moves through a material under a unit hydraulic gradient, in units of length per time such as m/day."},
    {"term": "Specific yield", "group": "properties",
     "desc": "The fraction of the total volume that is water able to drain out of saturated material by gravity."},
    {"term": "Specific retention", "group": "properties",
     "desc": "The fraction of the total volume that is water held in the pores against gravity by molecular attraction and surface tension."},
]


# ----------------------------------------------------------------------------- figures
def _place_grains(rng, stages, size=10.0, gap=0.04):
    """Random sequential placement, biggest grains first; stages = [(radius, tries), ...]."""
    placed = []
    for r, tries in stages:
        for _ in range(tries):
            x, y = rng.uniform(r, size - r), rng.uniform(r, size - r)
            if all((x - a) ** 2 + (y - b) ** 2 >= (r + c + gap) ** 2 for a, b, c in placed):
                placed.append((x, y, r))
    return placed


def _packing(figs, rng) -> None:
    fig, axes = figs.new(8, 6, ncols=3)
    fig.set_size_inches(8, 6)
    specs = [("A. Well sorted,\ncoarse grains", [(1.0, 4000)]),
             ("B. Poorly sorted,\nmixed grains", [(1.0, 1500), (0.55, 2500), (0.3, 5000), (0.17, 9000), (0.09, 14000)]),
             ("C. Well sorted,\nfine grains", [(0.4, 9000)])]
    for ax, (title, stages) in zip(axes, specs):
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 10)
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_color(C_INK)
        ax.add_patch(Rectangle((0, 0), 10, 10, fc=C_WATER_LIGHT, ec="none", zorder=0))
        for x, y, r in _place_grains(rng, stages):
            ax.add_patch(Circle((x, y), r, fc=C_SAND, ec=C_BROWN, lw=0.8, zorder=2))
        ax.set_title(title, fontsize=9.5)
    fig.suptitle("Packing and sorting control the pore space (light blue)", fontsize=11.5, weight="bold", y=0.80)
    fig.text(0.5, 0.21, "Tan circles are grains in a slice of sediment; light blue is the pore space between them.\nGrains in A and C are all one size; B mixes large and small grains.",
             ha="center", fontsize=9.5)
    fig.subplots_adjust(top=0.72, bottom=0.30, wspace=0.08)
    figs.save(fig, "packing-sorting",
              alt="Three square slices of sediment: A well-sorted coarse grains, B poorly sorted grains of mixed sizes where small grains fill gaps between large ones, and C well-sorted fine grains, with the open pore space shown in light blue.",
              label="Packing and sorting", note="Poor sorting lets small grains fill the gaps between large ones; fine grains make smaller pores even when grains are all one size.",
              generator="fw_course.lessons.porosity_permeability._packing")


def _material_ranges(figs) -> None:
    fig, (a1, a2) = figs.new(8, 6, ncols=2, sharey=True)
    fig.set_size_inches(8, 6)
    names = [m["name"] for m in MATERIALS][::-1]
    mats = MATERIALS[::-1]
    ypos = np.arange(len(mats))
    cols = [C_GREEN, C_PURPLE, C_ORANGE, C_BROWN, C_WATER][::-1]
    cols = {"Gravel": C_BROWN, "Sand": C_ORANGE, "Silt": C_PURPLE, "Clay": C_ROCK, "Fractured rock": C_GREEN}
    for y, m in zip(ypos, mats):
        lo, hi = m["por"]
        a1.barh(y, hi - lo, left=lo, color=cols[m["name"]], height=0.55, hatch="//" if m["name"] in ("Clay", "Silt") else None, ec=C_INK, lw=0.7)
        a1.text(hi + 1.5, y, f"{lo}-{hi}%", va="center", fontsize=9)
        lo, hi = m["k"]
        a2.barh(y, np.log10(hi) - np.log10(lo), left=np.log10(lo), color=cols[m["name"]], height=0.55,
                hatch="//" if m["name"] in ("Clay", "Silt") else None, ec=C_INK, lw=0.7)
    a1.set_yticks(ypos)
    a1.set_yticklabels(names, fontsize=10)
    a1.set_xlim(0, 85)
    a1.set_xlabel("Porosity (% of total volume)")
    a1.set_title("Pore space", fontsize=10.5)
    a2.set_xlim(-7.6, 3.9)
    ticks = [-6, -4, -2, 0, 2]
    a2.set_xticks(ticks)
    a2.set_xticklabels([r"$10^{-6}$", r"$10^{-4}$", r"$10^{-2}$", r"$10^{0}$", r"$10^{2}$"], fontsize=10)
    a2.set_xlabel("Hydraulic conductivity K (m/day, log scale)")
    a2.set_title("How easily water flows", fontsize=10.5)
    a2.tick_params(axis="y", left=False)
    a2.spines["left"].set_visible(False)
    fig.suptitle("Typical ranges: more pore space does not mean easier flow", fontsize=11.5, weight="bold")
    fig.subplots_adjust(top=0.87, wspace=0.08, bottom=0.12)
    figs.save(fig, "material-ranges",
              alt="Two bar panels comparing gravel, sand, silt, clay and fractured rock: typical porosity ranges on the left (clay is high) and hydraulic conductivity ranges on a log scale on the right (clay is far lower than gravel and sand).",
              label="Porosity versus conductivity", note="Rounded textbook ranges, not site measurements; clay has plenty of pore space but the tiniest pores, so its conductivity is the lowest.",
              generator="fw_course.lessons.porosity_permeability._material_ranges")


# ----------------------------------------------------------------------------- lesson
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The first drawing shows how packing and sorting set the pore space; the second compares typical materials for pore space and for flow.")
    _packing(ctx.figs, ctx.rng("packing"))
    _material_ranges(ctx.figs)

    # ---- worked example: a jar-and-cylinder experiment
    VT, VW, VD = 500, 190, 130
    n = D.porosity(VW, VT)
    sy = specific_yield(VD, VT)
    sr = specific_retention(n, sy)
    ex.facts = {"total_volume": VT, "water_added": VW, "porosity": n, "specific_yield": sy, "specific_retention": sr}
    ex.worked_examples.append(worked_example(
        "Measure porosity with a cylinder",
        f"A student pours dry sand into a graduated cylinder up to the {VT} mL mark. She then adds water slowly until the water just reaches the top of the sand; it takes {VW} mL. "
        f"She opens a tap at the bottom and {VD} mL drains out by gravity. Find the porosity, the specific yield and the specific retention of the sand.",
        [f"The sand sample fills {VT} mL, so the total volume is {VT} mL. The water that filled every pore up to the sand surface is the void volume: {VW} mL.",
         f"Porosity = void volume / total volume = {VW} / {VT} = {n:.2f}, which is {n * 100:.0f}% of the sample.",
         f"Specific yield is the water that drains by gravity divided by the total volume: {VD} / {VT} = {sy:.2f}, or {sy * 100:.0f}%.",
         f"The water still held in the pores is {VW} - {VD} = {VW - VD} mL. Specific retention = {VW - VD} / {VT} = {sr:.2f}, which also equals porosity minus specific yield ({n:.2f} - {sy:.2f}).",
         f"Because only {sy * 100:.0f}% of the volume drains out of {n * 100:.0f}% available pore space, a well pumping this sand yields less water than its porosity suggests."],
        cite_terms=["porosity", "specific yield", "void"],
        computed={"kind": "porosity", "inputs": {"void_volume": VW, "total_volume": VT}, "answer": n}))

    # calc-1 porosity
    vt1, vv1 = 400, 140
    a1 = D.porosity(vv1, vt1)
    pct = lambda v: f"{v * 100:.0f}%"
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-1", "Porosity of a sample",
        f"A dry sand sample fills {vt1} mL in a cylinder. It takes {vv1} mL of water to fill all the pores up to the top of the sand. What is the porosity of the sample (void volume / total volume)?",
        a1, [(vv1 / (vt1 - vv1), "Divided by the volume of SOLIDS instead of the total volume; porosity is void volume over TOTAL volume."),
             ((vt1 - vv1) / vt1, "Calculated the solid fraction; the water fills the voids, so porosity is the void fraction."),
             (vv1 / (vt1 + vv1), "Added the water to the total; the total volume of the sample is the 400 mL of sand, already including its pores.")],
        pct, f"Porosity = void volume / total volume = {vv1} / {vt1} = {a1:.2f}, or {a1 * 100:.0f}%.",
        "application", rng, computed={"kind": "porosity", "inputs": {"void_volume": vv1, "total_volume": vt1}, "answer": a1},
        cite_terms=["porosity", "void"]))

    # calc-2 specific yield
    vt2, vv2, vd2 = 500, 200, 120
    n2 = D.porosity(vv2, vt2)
    a2 = specific_yield(vd2, vt2)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-2", "Specific yield",
        f"A saturated sand sample has a total volume of {vt2} mL and contains {vv2} mL of pore space full of water. When allowed to drain by gravity, {vd2} mL of water comes out. What is the specific yield (volume drained / total volume)?",
        a2, [(n2, "Gave the porosity; specific yield counts only the water that actually drains, not all the water in the pores."),
             (specific_retention(n2, a2), "Gave the specific retention, the water still held in the pores after draining."),
             (vd2 / vv2, "Divided by the pore volume instead of the total volume; specific yield is a fraction of the total volume.")],
        pct, f"Specific yield = {vd2} / {vt2} = {a2:.2f}, or {a2 * 100:.0f}%. The porosity is {n2 * 100:.0f}%, and the other {specific_retention(n2, a2) * 100:.0f}% stays in the pores as specific retention.",
        "application", rng, computed={"kind": "pp_specific_yield", "inputs": {"drained_volume": vd2, "total_volume": vt2}, "answer": a2},
        cite_terms=["specific yield", "porosity"]))

    # calc-3 most porous and least permeable (looked up in the table printed in the stem)
    samples = {"Gravel": (30, 500), "Fine sand": (40, 5), "Silt": (46, 0.05), "Clay": (55, 0.0001)}
    maxp = max(v[0] for v in samples.values())
    mink = min(v[1] for v in samples.values())
    key = [k for k, v in samples.items() if v[0] == maxp and v[1] == mink]
    if len(key) != 1:
        raise Refuse("no unique most-porous, least-permeable sample")
    key = key[0]
    kfmt = lambda k: "0.0001" if k == 0.0001 else ("0.05" if k == 0.05 else str(k))
    lines = "; ".join(f"{name}: porosity {p}%, K = {kfmt(k)} m/day" for name, (p, k) in samples.items())
    dist = []
    for name, (p, k) in samples.items():
        if name == key:
            continue
        if p != maxp and k != mink:
            why = f"{name} has neither the highest porosity ({p}% against {maxp}%) nor the lowest conductivity (K = {kfmt(k)} m/day)."
        elif p != maxp:
            why = f"{name} does not have the highest porosity ({p}% against {maxp}%)."
        else:
            why = f"{name} does not have the lowest conductivity (K = {kfmt(k)} m/day)."
        dist.append((name, why))
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-3", "Porous but not permeable",
        f"Four sediment samples from one drilling program have these measured values. {lines}. Which sample has the highest porosity but the lowest hydraulic conductivity?",
        key, dist,
        f"{key} has the largest porosity ({samples[key][0]}%) yet the smallest K ({kfmt(samples[key][1])} m/day): its pores are numerous but tiny, so water barely moves.",
        "application", rng, computed={"kind": "table:max_porosity_min_k", "samples": samples, "answer": key},
        cite_terms=["porosity", "hydraulic conductivity", "clay"]))

    idx = {r["term"]: i for i, r in enumerate(TERMS)}
    ex.checkpoints.append(match_item(f"{SLUG}-calc-4", "Name the property", TERMS, idx["Specific yield"], rng, cite_terms=["specific yield"]))
    ex.checkpoints.append(match_item(f"{SLUG}-calc-5", "Name the property", TERMS, idx["Hydraulic conductivity"], rng, cite_terms=["hydraulic conductivity"]))

    # calc-6 volume released when the water table falls
    sy6, area6, drop6 = 0.20, 4000, 1.5
    a6 = drained_volume(sy6, area6, drop6)
    n6 = 0.35
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-6", "Water released by a falling water table",
        f"An unconfined sand aquifer under a {fnum(area6)} m^2 field has a porosity of {n6:.2f} and a specific yield of {sy6:.2f}. Pumping lowers the water table by {drop6} m across the whole field. How much water drains from the aquifer (volume = specific yield x area x drop)?",
        a6, [(n6 * area6 * drop6, "Used the porosity; only the specific yield drains, because the rest of the water stays held in the pores."),
             (area6 * drop6, "Ignored the specific yield; that is the volume of sand dewatered, not the volume of water released."),
             (sy6 * drop6, "Left out the area; the drop must be multiplied by the area of the field to get a volume.")],
        lambda v: f"{fnum(v)} m^3" if v >= 10 else f"{v:g} m^3", f"Volume = Sy x area x drop = {sy6} x {fnum(area6)} x {drop6} = {fnum(a6)} m^3.",
        "application", rng, computed={"kind": "pp_drained_volume", "inputs": {"specific_yield": sy6, "area": area6, "drop": drop6}, "answer": a6},
        cite_terms=["specific yield", "unconfined aquifer", "water table"]))

    # calc-7 transfer: sorting and porosity (rule: small grains fill gaps in poorly sorted sediment)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-7", "Marbles and sand",
        "Jar 1 is filled to the 1 L mark with marbles that are all the same size. Jar 2 is also filled to the 1 L mark with the same marbles in the same arrangement, with fine sand now filling the gaps between them. Which statement is correct?",
        "Jar 1 has the higher porosity, because in Jar 2 sand fills space that would otherwise be pores.",
        [("Jar 2 has the higher porosity, because it contains more material.", "More solid material in the same volume means LESS pore space, so a lower porosity."),
         ("The two jars have equal porosity, because the marbles are identical in both.", "Porosity depends on how the grains are packed and sorted; the sand in Jar 2 takes up pore space."),
         ("Jar 2 has the higher permeability because it has smaller pores.", "Smaller pores make water move more slowly, so Jar 2 would be less permeable, not more.")],
        "Well-sorted grains leave open pores between them. In a poorly sorted mixture, small grains fill the gaps between large ones, so porosity drops (and so does permeability).",
        "transfer", rng, computed={"kind": "table:rule", "rule": "sorting_controls_porosity"},
        cite_terms=["porosity", "sorting", "packing"]))
    return ex
