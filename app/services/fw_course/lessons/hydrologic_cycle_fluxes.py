"""fw-hydrologic-cycle-fluxes: components and fluxes of the hydrologic cycle, the critical zone.

Scope 3.a.i. Figures: a labelled cycle schematic and a bar chart of a computed basin budget.
"""
from __future__ import annotations

from matplotlib.patches import Polygon, Rectangle, FancyArrowPatch

from app.services.fw_course import derive as D
from app.services.fw_course.common import (
    C_BROWN, C_GREEN, C_INK, C_ORANGE, C_ROCK_LIGHT, C_SAND, C_WATER, C_WATER_LIGHT,
    BuildCtx, LessonExtras, Refuse, fnum, match_item, numeric_choices, checkpoint, worked_example,
)

SLUG = "fw-hydrologic-cycle-fluxes"

FLUXES = [
    {"term": "Precipitation", "group": "atmosphere-land",
     "desc": "Water falling from the atmosphere to the surface as rain, snow, sleet or hail."},
    {"term": "Evaporation", "group": "to-atmosphere",
     "desc": "Liquid water at a surface (ocean, lake, wet soil) changing to vapor and entering the air."},
    {"term": "Transpiration", "group": "to-atmosphere",
     "desc": "Water taken up by plant roots and released as vapor through leaf pores."},
    {"term": "Evapotranspiration", "group": "to-atmosphere",
     "desc": "The combined return of water to the air by evaporation from surfaces and transpiration from plants."},
    {"term": "Infiltration", "group": "land-ground",
     "desc": "Water entering the soil at the land surface, where it soaks in from the ground surface."},
    {"term": "Surface runoff", "group": "land-ground",
     "desc": "Water that flows over the land surface toward streams because it cannot soak in or the soil is full."},
    {"term": "Condensation", "group": "atmosphere-land",
     "desc": "Water vapor cooling and changing to liquid droplets, forming clouds and dew."},
    {"term": "Percolation", "group": "land-ground",
     "desc": "Water that has already entered the ground moving further down through the soil and rock layers below the surface toward the water table."},
]


def _cycle_schematic(figs) -> None:
    fig, ax = figs.new(8, 6)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 75)
    ax.axis("off")
    ax.add_patch(Rectangle((0, 0), 100, 75, color="#eaf4fb", zorder=0))
    # ocean
    ax.add_patch(Rectangle((0, 8), 38, 14, color=C_WATER, zorder=1))
    ax.text(19, 14, "Ocean / lake", color="white", ha="center", va="center", fontsize=10, weight="bold")
    # land with mountain and soil layers
    ax.add_patch(Polygon([(38, 22), (55, 22), (70, 46), (82, 22), (100, 22), (100, 8), (38, 8)],
                         color=C_GREEN, zorder=1))
    ax.add_patch(Rectangle((38, 8), 62, 6, color=C_BROWN, zorder=2))
    ax.add_patch(Rectangle((38, 0), 62, 8, color=C_WATER_LIGHT, zorder=2))
    ax.text(80, 4, "Zone of saturation (groundwater)", ha="center", va="center", fontsize=8.5, color=C_INK)
    ax.text(80, 11, "Soil (zone of aeration)", ha="center", va="center", fontsize=8.5, color="white")
    ax.plot([38, 100], [8, 8], color=C_WATER, lw=1.5, ls="--", zorder=3)
    ax.text(99, 8.5, "water table", ha="right", va="bottom", fontsize=8, color="#0b4f8a", zorder=4)
    # river down the mountain to the ocean
    ax.plot([66, 60, 50, 40], [40, 31, 24.5, 22], color=C_WATER, lw=3.5, zorder=3, solid_capstyle="round")
    ax.text(47, 28.5, "River", fontsize=9, color="white", weight="bold", rotation=22, zorder=4)
    # tree
    ax.add_patch(Rectangle((88.5, 22), 1.5, 5, color=C_BROWN, zorder=3))
    ax.add_patch(Polygon([(85, 27), (93, 27), (89.2, 36)], color="#1b5e20", zorder=3))
    # cloud
    for cx, cy, r in ((52, 62, 5), (58, 64, 6.5), (65, 62, 5.5)):
        ax.add_patch(plt_circle(cx, cy, r))

    def arrow(p, q, color, text, tp, ha="center", rad=0.0):
        ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=16, lw=2,
                                     color=color, connectionstyle=f"arc3,rad={rad}", zorder=5))
        ax.text(tp[0], tp[1], text, color=color, fontsize=9.5, weight="bold", ha=ha, va="center",
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9), zorder=6)

    arrow((15, 24), (30, 54), C_ORANGE, "Evaporation", (12, 42))
    arrow((89, 38), (80, 55), C_ORANGE, "Transpiration", (90, 49))
    arrow((36, 56), (46, 62), "#555555", "Condensation", (30, 62))
    arrow((60, 55), (60, 40), C_WATER, "Precipitation", (70, 50))
    arrow((82, 22), (82, 15), C_WATER, "", (82, 18))
    ax.text(92, 18, "Infiltration", fontsize=9.5, weight="bold", color=C_WATER, ha="center",
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9), zorder=6)
    arrow((74, 38), (64, 30), "#0b4f8a", "Surface runoff", (80, 34), ha="left")
    arrow((60, 5), (42, 11), C_WATER, "Groundwater flow", (50, 2.5))
    ax.set_title("The hydrologic cycle: stores and fluxes")
    figs.save(fig, "cycle", alt="Labelled diagram of the hydrologic cycle showing evaporation, transpiration, condensation, precipitation, infiltration, surface runoff and groundwater flow between ocean, atmosphere, land and groundwater.",
              label="The hydrologic cycle", note="Arrows are fluxes (water on the move); boxes and layers are stores. Evapotranspiration is evaporation plus transpiration.",
              generator="fw_course.lessons.hydrologic_cycle_fluxes._cycle_schematic")


def plt_circle(cx, cy, r):
    from matplotlib.patches import Circle
    return Circle((cx, cy), r, color="#f5f5f5", ec="#bbbbbb", zorder=4)


def _budget_bars(figs, P, ET, Q, dS) -> None:
    fig, ax = figs.new(8, 6)
    labels = ["Precipitation\n(in)", "Evapotranspiration\n(out)", "Streamflow\n(out)", "Change in\nstorage"]
    vals = [P, -ET, -Q, dS]
    colors = [C_WATER, C_ORANGE, "#0b4f8a", C_GREEN]
    bars = ax.bar(labels, vals, color=colors, width=0.6)
    ax.axhline(0, color=C_INK, lw=1)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + (25 if v >= 0 else -25), f"{abs(v):,.0f} mm",
                ha="center", va="bottom" if v >= 0 else "top", fontsize=10, weight="bold")
    ax.set_ylabel("Water depth over the basin, mm per year")
    ax.set_ylim(-max(ET, Q) - 140, P + 160)
    ax.set_title(f"Annual water budget of a basin: P = ET + Q + ΔS")
    figs.save(fig, "budget", alt=f"Bar chart of one basin's annual water budget: precipitation {P} millimetres in, evapotranspiration {ET} out, streamflow {Q} out, storage change {dS}.",
              label="A basin's annual budget", note=f"Inputs minus outputs equals the change in storage: {P} - {ET} - {Q} = {dS} mm.",
              generator="fw_course.lessons.hydrologic_cycle_fluxes._budget_bars")


def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The schematic names every flux; the bar chart then puts numbers on three of them.")

    # ---- one basin, numbers fixed here and used by figure, example and checkpoints alike
    P, ET, Q = 1050, 640, 380
    dS = D.storage_change(P, ET, Q)            # 30 mm
    ratio = D.runoff_ratio(Q, P)                # 0.362
    et_frac = D.evap_fraction(ET, P)            # 0.610
    ex.facts = {"P": P, "ET": ET, "Q": Q, "dS": dS, "runoff_ratio": ratio, "et_fraction": et_frac}
    _cycle_schematic(ctx.figs)
    _budget_bars(ctx.figs, P, ET, Q, dS)

    ex.worked_examples.append(worked_example(
        "Balance one basin for one year",
        f"Over a year a basin receives {fnum(P)} mm of precipitation. Evapotranspiration returns {fnum(ET)} mm to the "
        f"air and streams carry {fnum(Q)} mm (as depth over the basin) out through the outlet. How much did storage change, "
        "and what share of the rain became streamflow?",
        [f"Write the budget with every flux in the same units: ΔS = P - ET - Q, here in millimetres of depth over the basin.",
         f"Substitute: ΔS = {fnum(P)} - {fnum(ET)} - {fnum(Q)} = {fnum(dS)} mm.",
         f"The sign is positive, so the basin gained {fnum(dS)} mm of water into soil moisture and groundwater.",
         f"Runoff ratio = Q / P = {fnum(Q)} / {fnum(P)} = {ratio:.3f}, so about {ratio * 100:.0f}% of precipitation left as streamflow.",
         f"Evapotranspiration took {et_frac * 100:.0f}% of the precipitation ({fnum(ET)} / {fnum(P)}), which is why ET is usually the largest outflow from a humid land basin."],
        cite_terms=["evapotranspiration", "runoff", "precipitation", "water budget"],
        computed={"kind": "storage_change", "inputs": {"P": P, "ET": ET, "Q": Q}, "answer": dS}))

    # ---- checkpoints
    # 1: storage change for new data (computed)
    P1, ET1, Q1 = 820, 590, 240
    a1 = D.storage_change(P1, ET1, Q1)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-1", "Balance the basin",
        f"A basin receives {P1} mm of precipitation in a year. Evapotranspiration is {ET1} mm and streamflow out of the basin is {Q1} mm (both as depth over the basin). What is the change in storage?",
        a1, [(P1 - ET1 + Q1, "Added streamflow instead of subtracting it: streamflow is an output."),
             (P1 - ET1, "Forgot streamflow: leaving through the outlet also removes water from the basin."),
             (ET1 + Q1 - P1, "Reversed the sign: storage change is inputs minus outputs, so a surplus of rain is positive.")],
        lambda v: f"{fnum(v)} mm", f"ΔS = P - ET - Q = {P1} - {ET1} - {Q1} = {a1} mm. Positive storage change means the basin gained water.",
        "application", rng, computed={"kind": "storage_change", "inputs": {"P": P1, "ET": ET1, "Q": Q1}, "answer": a1},
        cite_terms=["water budget", "precipitation", "runoff"]))

    # 2: back-solve evapotranspiration when storage is stable
    P2, Q2, dS2 = 760, 210, 0
    a2 = P2 - Q2 - dS2
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-2", "Find the missing flux",
        f"Over many years a basin shows no net change in storage. It receives {P2} mm of precipitation per year and its streamflow, the water that LEAVES the basin through its outlet, is {Q2} mm per year. What is its evapotranspiration?",
        a2, [(P2 + Q2, "Added the two: with no storage change, ET is what is LEFT of precipitation after runoff."),
             (Q2, "Gave the streamflow: streamflow is runoff, not evapotranspiration."),
             (P2, "Assumed all precipitation evaporates and ignored the water that leaves as streamflow.")],
        lambda v: f"{fnum(v)} mm per year", f"With ΔS = 0, P = ET + Q, so ET = {P2} - {Q2} = {a2} mm per year.",
        "application", rng, computed={"kind": "storage_change", "inputs": {"P": P2, "ET": a2, "Q": Q2}, "answer": 0},
        cite_terms=["evapotranspiration", "water budget"]))

    # 3: runoff ratio
    P3, Q3 = 1250, 450
    a3 = D.runoff_ratio(Q3, P3)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-3", "Runoff ratio",
        f"A watershed receives {fnum(P3)} mm of precipitation and discharges {Q3} mm as streamflow in a year. What fraction of the precipitation became streamflow (runoff ratio)?",
        a3, [(P3 / Q3, "Inverted the ratio: streamflow divided by precipitation, not the other way round."),
             ((P3 - Q3) / P3, "Calculated the share that did NOT leave as streamflow (it went to ET and storage)."),
             (Q3 / (P3 + Q3), "Divided by the sum of both: the denominator is precipitation alone.")],
        lambda v: f"{v:.2f}", f"Runoff ratio = Q / P = {Q3} / {fnum(P3)} = {a3:.2f}.",
        "application", rng, computed={"kind": "runoff_ratio", "inputs": {"Q": Q3, "P": P3}, "answer": a3},
        cite_terms=["runoff", "precipitation"]))

    # 4-6: term matching from the vetted table
    idx = {r["term"]: i for i, r in enumerate(FLUXES)}
    ex.checkpoints.append(match_item(f"{SLUG}-calc-4", "Name the flux", FLUXES, idx["Transpiration"], rng,
                                     cite_terms=["transpiration"]))
    ex.checkpoints.append(match_item(f"{SLUG}-calc-5", "Name the flux", FLUXES, idx["Infiltration"], rng,
                                     cite_terms=["infiltration"], level="recall"))
    ex.checkpoints.append(match_item(f"{SLUG}-calc-6", "Name the flux", FLUXES, idx["Evapotranspiration"], rng,
                                     cite_terms=["evapotranspiration"], level="recall"))

    # 7: reasoning about a paved surface (rule from the cycle: impervious -> infiltration down, runoff up)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-7", "Pave a meadow",
        "A meadow is replaced by a parking lot of the same area under the same rainstorm. Which change in the water's pathways is expected?",
        "Infiltration decreases and surface runoff increases.",
        [("Infiltration increases and surface runoff decreases.", "Reversed: pavement is impervious, so less water can soak in and more runs off."),
         ("Evapotranspiration increases because the surface is warmer and drier.", "Pavement has no plants to transpire and little stored water to evaporate, so ET generally falls."),
         ("Precipitation decreases because paved land cannot receive rain.", "Precipitation comes from the atmosphere and is not controlled by the ground cover.")],
        "Pavement is impervious, so rain that would have soaked into the meadow soil runs over the surface instead: infiltration falls and runoff rises.",
        "transfer", rng, computed={"kind": "table:rule", "rule": "impervious_surface"},
        cite_terms=["infiltration", "runoff", "impervious"]))
    return ex
