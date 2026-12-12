"""fw-sediment-transport: bed, suspended and dissolved load; competence and capacity; a simplified Hjulstrom relation.

Scope item 3.d.iii. Facts checked against the local source pages:
  * Hjulstrom_curve: the upper curve is the critical EROSION velocity versus grain size, the lower curve
    the DEPOSITION velocity; both axes logarithmic; for cohesive sediment (clay, also silt) the erosion
    velocity rises as grain size falls, while the deposition velocity falls with falling grain size; sand
    near 0.1 mm needs the lowest velocity to erode; for coarse grains the two curves lie close together and
    the required velocity rises with grain size. (Hjulstrom is described there as of historical value;
    the lesson uses it as a teaching model, with simplified boundaries defined below.)
  * Sediment_transport: bed load moves by rolling, sliding and hopping (saltating) along the bed;
    suspended load is carried within the flow; dissolved load is not sediment but ions moving with the flow.
  * Ephemeral_stream (stream load): capacity = how much load a stream can carry; competence = the largest
    object it can carry; both depend on velocity.
  * USGS Sediment and Suspended Sediment: faster water picks up and carries larger particles; sediment
    settles where water slows (reservoirs).
  * derive.mass_load: load (kg/day) = concentration (mg/L) x discharge (m^3/s) x 86.4.
THE SIMPLIFIED HJULSTROM TABLE below is OUR OWN teaching model (explicit boundary values that are printed
in every stem that uses them); it is not a transcription of Hjulstrom's measured curves.
"""
from __future__ import annotations

import math

import numpy as np
from matplotlib.patches import Rectangle, FancyArrowPatch, Circle

from app.services.fw_course import derive as D
from app.services.fw_course.derive import derive
from app.services.fw_course.common import (
    C_BROWN, C_CLAY, C_INK, C_ORANGE, C_PURPLE, C_RED, C_ROCK, C_SAND, C_WATER, C_WATER_LIGHT,
    BuildCtx, LessonExtras, Refuse, checkpoint, fnum, match_item, numeric_choices, worked_example,
)

SLUG = "fw-sediment-transport"

# grain size (mm) : speed (cm/s) needed to ERODE a resting grain : speed (cm/s) below which a moving grain is DEPOSITED
HJ = [(0.002, 100, 0.1), (0.01, 50, 0.5), (0.1, 20, 3), (1, 30, 10), (10, 100, 60), (100, 300, 200)]
HJ_TEXT = ("Simplified erosion/deposition table (grain size: speed above which a resting grain is ERODED / speed below which "
           "a moving grain is DEPOSITED): "
           + "; ".join(f"{g:g} mm: {e:g} / {s:g} cm/s" for g, e, s in HJ)
           + ". Rule: faster than the erosion speed, grains on the bed are picked up; slower than the deposition speed, moving grains settle out; "
           "in between, grains already moving stay in transport and resting grains stay put.")


def _row(size: float):
    for g, e, s in HJ:
        if abs(g - size) < 1e-12:
            return e, s
    raise Refuse(f"{size} mm is not a listed size")


@derive("sedt_hjul_region")
def hjul_region(size_mm: float, v_cms: float, moving: bool) -> str:
    """'erosion' / 'transport' / 'deposition' for a listed grain size and a flow speed (cm/s)."""
    e, s = _row(size_mm)
    if abs(v_cms - e) < 1e-9 or abs(v_cms - s) < 1e-9:
        raise Refuse("speed sits on a boundary of the table")
    if v_cms > e:
        return "erosion"
    if v_cms < s:
        return "deposition"
    return "transport"


@derive("sedt_largest_erodible")
def largest_erodible(v_cms: float) -> float:
    """Competence in table terms: the largest listed size whose erosion speed is below v."""
    ok = [g for g, e, _ in HJ if v_cms > e]
    for g, e, _ in HJ:
        if abs(v_cms - e) < 1e-9:
            raise Refuse("speed sits on an erosion boundary")
    if not ok:
        raise Refuse("nothing erodible")
    return max(ok)


@derive("sedt_settling_sizes")
def settling_sizes(v_cms: float) -> list:
    """Listed sizes whose deposition speed is above v, i.e. moving grains of that size settle out."""
    for _, _, s in HJ:
        if abs(v_cms - s) < 1e-9:
            raise Refuse("speed sits on a deposition boundary")
    return [g for g, _, s in HJ if v_cms < s]


@derive("sedt_tonnes_per_day")
def tonnes_per_day(concentration_mg_l: float, discharge_m3s: float) -> float:
    """Suspended load in tonnes/day = C (mg/L) x Q (m^3/s) x 86.4 / 1000."""
    return D.mass_load(concentration_mg_l, discharge_m3s) / 1000.0


@derive("sedt_bed_share")
def bed_share(bed: float, suspended: float) -> float:
    """Percent of the SEDIMENT load (bed + suspended; dissolved ions are not sediment) that is bed load."""
    return bed / (bed + suspended) * 100.0


LOAD_ROWS = [
    {"term": "Bed load", "group": "load", "desc": "Sediment that rolls, slides or hops along the stream bed instead of floating in the flow."},
    {"term": "Suspended load", "group": "load", "desc": "Fine sediment held up within the flowing water by turbulence."},
    {"term": "Dissolved load", "group": "load", "desc": "Material carried as ions in solution; it is not solid sediment."},
    {"term": "Saltation", "group": "motion", "desc": "Hopping motion in which grains are briefly lifted from the bed and then fall back."},
    {"term": "Competence", "group": "limit", "desc": "The size of the largest particle a stream can move at a given velocity."},
    {"term": "Capacity", "group": "limit", "desc": "The total amount of sediment a stream can carry."},
]


# ---------------------------------------------------------------- figures
def _interp_log(sizes, vals, x):
    return 10 ** np.interp(np.log10(x), np.log10(sizes), np.log10(vals))


def _hjulstrom_figure(figs) -> None:
    fig, ax = figs.new(8, 6)
    ax.set_xscale("log")
    ax.set_yscale("log")
    sizes = [g for g, _, _ in HJ]
    ero = [e for _, e, _ in HJ]
    dep = [s for _, _, s in HJ]
    xs = np.logspace(math.log10(0.002), math.log10(100), 200)
    e_line = _interp_log(sizes, ero, xs)
    s_line = _interp_log(sizes, dep, xs)
    ax.fill_between(xs, e_line, 1000, color="#f4cfb3", lw=0)
    ax.fill_between(xs, s_line, e_line, color="#cfe3f1", lw=0)
    ax.fill_between(xs, 0.03, s_line, color="#e7e0c9", lw=0)
    ax.plot(sizes, ero, color=C_ORANGE, lw=2.6, marker="o", label="Erosion boundary")
    ax.plot(sizes, dep, color=C_BROWN, lw=2.6, ls="--", marker="s", label="Deposition boundary")
    ax.text(0.0028, 450, "EROSION\nresting grains are picked up", fontsize=10, weight="bold", color="#7a3300", va="center")
    ax.text(0.003, 7, "TRANSPORT\nmoving grains stay moving", fontsize=10, weight="bold", color="#0b4f8a", va="center", ha="left",
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.75))
    ax.text(0.0028, 0.07, "DEPOSITION\nmoving grains settle out", fontsize=10, weight="bold", color="#5c4a1a", va="center")
    ax.set_xlim(0.002, 100)
    ax.set_ylim(0.03, 1000)
    ax.set_xlabel("Grain diameter (mm), logarithmic axis")
    ax.set_ylabel("Flow speed (cm/s), logarithmic axis")
    ax.set_xticks([0.002, 0.01, 0.1, 1, 10, 100])
    ax.set_xticklabels(["0.002", "0.01", "0.1", "1", "10", "100"])
    ax.set_yticks([0.1, 1, 10, 100, 1000])
    ax.set_yticklabels(["0.1", "1", "10", "100", "1000"])
    ax.minorticks_off()
    ax.legend(loc="lower right", fontsize=9.5, frameon=True, framealpha=0.9)
    ax.set_title("A simplified Hjulstrom diagram (straight segments between marked points)")
    ax.title.set_fontsize(10.5)
    figs.save(fig, "hjulstrom",
              alt="Log-log diagram of flow speed against grain size with an erosion boundary curve above a deposition boundary curve, dividing erosion at the top, transport in the middle and deposition at the bottom. The erosion speed is lowest near 0.1 millimetres and rises for both finer clay and coarser gravel.",
              label="Simplified erosion-transport-deposition diagram", note="The erosion boundary is lowest for sand near 0.1 mm and rises toward clay (cohesion) and toward gravel (weight); the deposition boundary falls steadily with smaller grains.",
              generator="fw_course.lessons.sediment_transport._hjulstrom_figure")


def _load_figure(figs, ctx) -> None:
    rng = ctx.rng("load")
    fig, ax = figs.new(8, 6)
    ax.set_xlim(0, 20)
    ax.set_ylim(0, 15)
    ax.axis("off")
    ax.add_patch(Rectangle((0, 3.2), 20, 8.3, color="#d9ecf7", zorder=0))
    ax.add_patch(Rectangle((0, 0), 20, 3.2, color=C_BROWN, alpha=0.55, zorder=1))
    ax.plot([0, 20], [11.5, 11.5], color=C_WATER, lw=2)
    ax.text(0.2, 12.0, "water surface", fontsize=9.5, color="#0b4f8a")
    ax.add_patch(FancyArrowPatch((1, 13.7), (7, 13.7), arrowstyle="-|>", mutation_scale=18, lw=2.2, color=C_INK))
    ax.text(8, 13.7, "flow direction", fontsize=10, va="center")
    # bed grains
    for gx in np.arange(0.6, 20, 0.9):
        ax.add_patch(Circle((gx, 3.2 + rng.uniform(-0.05, 0.1)), 0.45, fc=C_CLAY, ec=C_INK, lw=0.8, zorder=2))
    # bed load: rolling grain with arrow and a saltating grain with computed parabolic hops
    ax.add_patch(Circle((3.2, 4.05), 0.62, fc=C_ROCK, ec=C_INK, lw=1.2, zorder=3))
    ax.add_patch(FancyArrowPatch((3.9, 4.3), (5.4, 4.3), arrowstyle="-|>", mutation_scale=14, lw=2, color=C_INK, zorder=4))
    t = np.linspace(0, 1, 30)
    for x0 in (6.5, 11.0):
        hx = x0 + 3.6 * t
        hy = 3.9 + 4.2 * 4 * t * (1 - t)
        ax.plot(hx, hy, color=C_PURPLE, lw=2, ls=(0, (4, 2)), zorder=4)
        ax.add_patch(Circle((hx[0], hy[0]), 0.42, fc=C_ROCK, ec=C_INK, lw=1, zorder=5))
    ax.text(3.0, 2.3, "rolling and sliding", fontsize=9.5, ha="center", color="white", weight="bold", zorder=6)
    ax.text(10.0, 2.3, "saltation (hopping)", fontsize=9.5, ha="center", color="white", weight="bold", zorder=6)
    ax.text(10, 0.8, "BED LOAD: grains travel on or just above the bed", fontsize=10.5, ha="center", color="white", weight="bold", zorder=6)
    # suspended particles
    px = [rng.uniform(1, 19) for _ in range(55)]
    py = [rng.uniform(6.2, 10.6) for _ in range(55)]
    ax.scatter(px, py, s=14, color=C_BROWN, zorder=3)
    ax.text(14.6, 9.3, "SUSPENDED LOAD:\nfine grains held\nup by turbulence", fontsize=10, weight="bold", color="#5c3a12",
            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="none", alpha=0.9), zorder=6)
    # dissolved ions
    for _ in range(14):
        x = rng.uniform(1, 19)
        y = rng.uniform(4.8, 11)
        ax.text(x, y, rng.choice(["+", "−"]), color=C_RED, fontsize=11, weight="bold", ha="center", va="center", zorder=3)
    ax.text(1.0, 9.6, "DISSOLVED LOAD: ions\n(+ and −) in solution, not sediment", fontsize=10, weight="bold", color=C_RED,
            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="none", alpha=0.9), zorder=6)
    ax.set_title("How a stream carries its load (side view)")
    figs.save(fig, "load",
              alt="Side view of a stream carrying bed load as rolling and hopping grains on the bed, suspended load as small particles throughout the water, and dissolved load as plus and minus ions in the water.",
              label="Three ways a stream carries its load", note="Solid grains travel as bed load or suspended load; dissolved load is ions in solution and is not counted as sediment.",
              generator="fw_course.lessons.sediment_transport._load_figure")


def _budget_figure(figs, bed, susp, diss) -> None:
    fig, ax = figs.new(8, 6)
    items = [("Bed load", bed, C_BROWN, ""), ("Suspended load", susp, C_SAND, "//"), ("Dissolved load", diss, C_WATER_LIGHT, "xx")]
    left = 0
    for name, val, col, hatch in items:
        ax.barh([0], [val], left=left, color=col, edgecolor=C_INK, hatch=hatch, height=0.5, lw=1.2)
        if val > 60:
            ax.text(left + val / 2, 0, f"{name}\n{val:g} t/day", ha="center", va="center", fontsize=9.5, weight="bold",
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))
        else:
            ax.annotate(f"{name}\n{val:g} t/day", xy=(left + val / 2, -0.25), xytext=(left + val / 2 + 18, -0.62),
                        ha="left", va="center", fontsize=9.5, weight="bold", arrowprops=dict(arrowstyle="-", color=C_INK, lw=1.2))
        left += val
    ax.annotate("", xy=(0, 0.55), xytext=(bed + susp, 0.55), arrowprops=dict(arrowstyle="<->", color=C_INK, lw=1.5))
    ax.text((bed + susp) / 2, 0.62, f"sediment load = {bed + susp:g} t/day (solid grains only)", ha="center", va="bottom", fontsize=10)
    ax.annotate("", xy=(bed + susp, -0.55), xytext=(left, -0.55), arrowprops=dict(arrowstyle="<->", color=C_INK, lw=1.5))
    ax.text(bed + susp + diss / 2, -0.62, "not sediment", ha="center", va="top", fontsize=10)
    ax.set_ylim(-1.0, 1.1)
    ax.set_xlim(0, left * 1.02)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Mass carried past a gauging station (tonnes per day)")
    ax.set_title("One river's daily load, by type")
    figs.save(fig, "daily-load",
              alt="A single horizontal stacked bar of one river's daily load in tonnes: bed load, suspended load and dissolved load, with a bracket showing that only bed plus suspended load counts as sediment.",
              label="A river's daily load", note="Bed load and suspended load together are the sediment load; the dissolved load is carried as ions.",
              generator="fw_course.lessons.sediment_transport._budget_figure")


# ---------------------------------------------------------------- build
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The diagram sets out the three ways grains and ions travel, the Hjulstrom-style chart shows when a flow erodes, carries or drops a grain, and the bar shows one river's daily load.")

    # ---- worked example numbers (all computed)
    Cw, Qw, bed_w = 125, 20, 24
    susp_w = D.mass_load(Cw, Qw) / 1000.0        # t/day
    diss_w = 90
    sed_w = bed_w + susp_w
    share_w = bed_share(bed_w, susp_w)
    ex.facts = {"susp_t_day": susp_w, "bed_t_day": bed_w, "dissolved_t_day": diss_w, "sediment_t_day": sed_w,
                "bed_share_pct": share_w, "hjulstrom_table": HJ}
    _hjulstrom_figure(ctx.figs)
    _load_figure(ctx.figs, ctx)
    _budget_figure(ctx.figs, bed_w, susp_w, diss_w)

    ex.worked_examples.append(worked_example(
        "Split a river's load into its three types",
        f"A gauging station finds {Cw} mg/L of suspended sediment in a flow of {Qw} m^3/s. Traps on the bed catch {bed_w} tonnes per day of bed load, "
        f"and a water analysis gives {diss_w} tonnes per day of dissolved ions. Use: load in kg/day = concentration (mg/L) x discharge (m^3/s) x 86.4. "
        "What share of the sediment load is bed load?",
        [f"Suspended load in kg/day = {Cw} x {Qw} x 86.4 = {fnum(D.mass_load(Cw, Qw))} kg/day.",
         f"Divide by 1,000 kg per tonne: {fnum(D.mass_load(Cw, Qw))} / 1,000 = {fnum(susp_w, 0)} tonnes per day of suspended load.",
         f"Dissolved ions are not sediment, so the sediment load is only bed plus suspended: {bed_w} + {fnum(susp_w, 0)} = {fnum(sed_w, 0)} tonnes per day.",
         f"Bed share = {bed_w} / {fnum(sed_w, 0)} x 100 = {share_w:.1f}% of the sediment load.",
         f"The total load carried is {fnum(sed_w + diss_w, 0)} tonnes per day, but the {diss_w} tonnes of dissolved load stay out of the sediment percentage."],
        cite_terms=["bed load", "suspended load", "dissolved load"],
        computed={"kind": "sedt_bed_share", "inputs": {"bed": bed_w, "suspended": susp_w}, "answer": share_w}))

    # ---- calc-1: the in-between zone (moving grains)
    size1, v1 = 10, 80
    r1 = hjul_region(size1, v1, True)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-1", "Between the two boundaries",
        f"{HJ_TEXT} Water flows at {v1} cm/s over gravel. Grains of {size1} mm are already being carried in the flow. What happens to them?",
        "They stay in transport and are neither deposited nor newly eroded.",
        [("They are deposited, because 80 cm/s is below the erosion speed of 100 cm/s.", "The erosion speed only decides when RESTING grains are picked up; deposition happens below the deposition speed (60 cm/s)."),
         ("They are deposited because the flow is slower than the 300 cm/s needed for cobbles.", "Used the row for a different grain size; the table row for 10 mm applies here."),
         ("They are eroded again and the bed is lowered, because any flow above 60 cm/s erodes.", "60 cm/s is the DEPOSITION speed; erosion of resting grains needs more than 100 cm/s.")],
        f"For {size1} mm the erosion speed is 100 cm/s and the deposition speed is 60 cm/s. At {v1} cm/s the flow is between them, so moving grains keep moving and resting grains stay put.",
        "application", rng, computed={"kind": "sedt_hjul_region", "inputs": {"size_mm": size1, "v_cms": v1, "moving": True}, "answer": r1},
        cite_terms=["Hjulstrom", "deposition", "erosion", "velocity"]))

    # ---- calc-2: cohesion (transfer)
    v2 = 40
    assert 40 > 20 and 40 < 100  # sand erodes (needs >20), clay does not (needs >100)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-2", "Mud is harder to pick up than sand",
        f"{HJ_TEXT} A flood flows at {v2} cm/s over a stream bed that has one resting patch of 0.1 mm sand and one resting patch of 0.002 mm clay. What does the flow do?",
        "It erodes the sand patch but leaves the clay patch in place.",
        [("It erodes both patches, because smaller grains are always easier to move.", "For clay the particles stick together (cohesion), so the erosion speed RISES for the finest grains."),
         ("It erodes the clay patch but leaves the sand patch in place.", "Reversed: sand needs 20 cm/s to erode while clay needs 100 cm/s."),
         ("It erodes neither patch, because the flow is below the 100 cm/s that muds need.", "That applies to clay only; sand (0.1 mm) erodes above 20 cm/s, and the flow is at 40 cm/s.")],
        f"Sand of 0.1 mm erodes above 20 cm/s, so {v2} cm/s erodes it. Clay of 0.002 mm needs more than 100 cm/s because cohesive forces hold the particles together, so the clay patch stays in place.",
        "transfer", rng, computed={"kind": "table:hjulstrom", "inputs": {"v_cms": v2}, "answer": "sand eroded, clay not eroded"},
        cite_terms=["Hjulstrom", "clay", "cohesive", "erosion"]))

    # ---- calc-3: competence in table terms
    v3 = 70
    a3 = largest_erodible(v3)
    wrong_dep = max(g for g, _, s in HJ if v3 > s)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-3", "How big a grain can it pick up?",
        f"{HJ_TEXT} A stream flows at {v3} cm/s. What is the largest listed grain size that this flow can erode (pick up) from a resting bed?",
        a3, [(wrong_dep, "Used the deposition speeds: a 10 mm grain can keep moving above 60 cm/s, but picking it up from rest needs more than 100 cm/s."),
             (0.1, "Picked the size with the lowest erosion speed; that is the easiest grain to erode, not the largest one."),
             (100, "Picked the largest size in the table without checking its 300 cm/s erosion speed against 70 cm/s.")],
        lambda v: f"{v:g} mm", f"Erosion speeds below {v3} cm/s occur for 0.01, 0.1 and 1 mm; 1 mm is the largest, so the largest listed size it can pick up is {a3:g} mm.",
        "application", rng, computed={"kind": "sedt_largest_erodible", "inputs": {"v_cms": v3}, "answer": a3},
        cite_terms=["competence", "velocity", "Hjulstrom"]))

    # ---- calc-4: bed share of sediment load
    b4, s4, d4 = 20, 140, 70
    a4 = bed_share(b4, s4)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-4", "Bed load share",
        f"A stream carries {b4} tonnes per day of bed load, {s4} tonnes per day of suspended load and {d4} tonnes per day of dissolved load. What percent of the SEDIMENT load is bed load? (Sediment means solid grains only; round to 0.1%.)",
        a4, [(b4 / (b4 + s4 + d4) * 100, "Included the dissolved ions in the denominator, but ions are not sediment."),
             (b4 / s4 * 100, "Compared bed load only with suspended load instead of with the whole sediment load (bed + suspended)."),
             (b4 / d4 * 100, "Divided by the dissolved load, which is not part of the sediment load.")],
        lambda v: f"{v:.1f}%", f"Sediment load = {b4} + {s4} = {b4 + s4} tonnes per day; bed share = {b4} / {b4 + s4} x 100 = {a4:.1f}%.",
        "application", rng, computed={"kind": "sedt_bed_share", "inputs": {"bed": b4, "suspended": s4}, "answer": a4},
        cite_terms=["bed load", "suspended load", "dissolved load"]))

    # ---- calc-5: mass load in tonnes per day
    C5, Q5 = 250, 40
    kg5 = D.mass_load(C5, Q5)
    a5 = kg5 / 1000.0
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-5", "Tonnes of mud per day",
        f"A river at {Q5} m^3/s carries {C5} mg/L of suspended sediment. Use: kg per day = concentration (mg/L) x discharge (m^3/s) x 86.4. How many tonnes of suspended sediment pass per day? (1 tonne = 1,000 kg.)",
        a5, [(kg5, "Gave the answer in kilograms per day; the question asks for tonnes."),
             (C5 * Q5, "Multiplied only concentration by discharge and skipped the 86.4 factor that converts to kg per day."),
             (C5 * 86.4 / 1000, "Left out the discharge: the load depends on how much water passes as well as how muddy it is.")],
        lambda v: f"{fnum(v, 1)} tonnes per day" if v < 100 else f"{fnum(v)} tonnes per day",
        f"{C5} x {Q5} x 86.4 = {fnum(kg5)} kg/day = {fnum(a5)} tonnes per day.",
        "application", rng, computed={"kind": "sedt_tonnes_per_day", "inputs": {"concentration_mg_l": C5, "discharge_m3s": Q5}, "answer": a5},
        cite_terms=["suspended load", "sediment transport", "discharge"]))

    # ---- calc-6: competence vs capacity (vetted table)
    idx = {r["term"]: i for i, r in enumerate(LOAD_ROWS)}
    ex.checkpoints.append(match_item(f"{SLUG}-calc-6", "Name the limit", LOAD_ROWS, idx["Competence"], rng,
                                     lead="Which term from stream-load vocabulary matches this description?",
                                     level="recall", cite_terms=["competence", "capacity"]))

    # ---- calc-7: entering a reservoir
    v7 = 5
    set7 = settling_sizes(v7)
    fmt = lambda xs: ", ".join(f"{x:g} mm" for x in xs)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-7", "Water slows in a reservoir",
        f"{HJ_TEXT} A stream carrying grains of every listed size enters a reservoir, where the flow slows to {v7} cm/s. A size is deposited when {v7} cm/s is BELOW that size's deposition speed (the second number in its pair). Which listed sizes are deposited?",
        f"{fmt(set7)} only",
        [(f"{fmt([g for g, _, s in HJ if g not in set7])} only", "Reversed: the finest grains have the lowest deposition speeds and stay in suspension longest."),
         ("All six listed sizes", "The 0.1 mm grains settle only below 3 cm/s, so they keep moving at 5 cm/s."),
         ("100 mm only", "Every size whose deposition speed is above 5 cm/s settles, not just the largest.")],
        f"Moving grains settle when the flow is slower than their deposition speed. At {v7} cm/s that applies to {fmt(set7)}; the finer grains stay in suspension.",
        "transfer", rng, computed={"kind": "sedt_settling_sizes", "inputs": {"v_cms": v7}, "answer": set7},
        cite_terms=["deposition", "reservoir", "suspended"]))
    return ex
