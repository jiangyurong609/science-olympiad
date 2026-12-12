"""fw-zones-water-table-aquifers: subsurface zones, the water table and aquifer types.

Scope 3.g.i (subsurface zones) and 3.g.ii (aquifers: confined, unconfined, artesian).
Facts are supported by the local source pages Water_table, Vadose_zone, Capillary_fringe, Aquifer and
Artesian_aquifer (Wikipedia) and the USGS Water Science School aquifers and groundwater page:
  * the water table is the upper surface of the zone of saturation; the zone above holds air and water;
  * the capillary fringe is the layer just above the water table where water is drawn up by capillary
    action, and it is thicker where the pores are small and uniform;
  * an aquitard is a bed of low permeability; "perched" groundwater sits above a low-permeability unit;
  * the level to which water rises in a tightly cased well in a confined aquifer is the potentiometric
    surface, and a well flows when that level is above the land surface.
"""
from __future__ import annotations

import numpy as np
from matplotlib.patches import Polygon, Rectangle, FancyArrowPatch

from app.services.fw_course.common import (
    C_BROWN, C_CLAY, C_INK, C_PURPLE, C_RED, C_ROCK_LIGHT, C_SAND, C_WATER, C_WATER_LIGHT,
    BuildCtx, LessonExtras, Refuse, fnum, match_item, numeric_choices, checkpoint, worked_example,
)
from app.services.fw_course.derive import derive

SLUG = "fw-zones-water-table-aquifers"


# ----------------------------------------------------------------------------- formulas
@derive("zw_water_table_elevation")
def water_table_elevation(ground_elevation: float, depth_to_water: float) -> float:
    """Elevation of the water table = land-surface elevation - depth to water below the surface."""
    return ground_elevation - depth_to_water


@derive("zw_saturated_thickness")
def saturated_thickness(water_table_elev: float, base_elev: float) -> float:
    """Saturated thickness of an unconfined aquifer = water-table elevation - elevation of its base."""
    return water_table_elev - base_elev


@derive("zw_head_above_ground")
def head_above_ground(water_level_elev: float, ground_elev: float) -> float:
    """Positive when the water level in a tightly cased well stands above the land surface (flowing well)."""
    return water_level_elev - ground_elev


@derive("zw_rise_above_aquifer_top")
def rise_above_aquifer_top(water_level_elev: float, aquifer_top_elev: float) -> float:
    return water_level_elev - aquifer_top_elev


# ----------------------------------------------------------------------------- vetted tables
TERMS = [
    {"term": "Zone of aeration (vadose zone)", "group": "zones",
     "desc": "The zone between the land surface and the water table, where the pores hold both air and water."},
    {"term": "Zone of saturation", "group": "zones",
     "desc": "The zone below the water table in which the connected pores are completely filled with water."},
    {"term": "Water table", "group": "zones",
     "desc": "The upper surface of the zone of saturation, where the water pressure equals atmospheric pressure."},
    {"term": "Capillary fringe", "group": "zones",
     "desc": "The thin layer just above the water table where water is pulled up into the pores by capillary action."},
    {"term": "Aquitard", "group": "types",
     "desc": "A bed of low permeability, such as clay or shale, that slows groundwater but does not yield much water to wells."},
    {"term": "Confined aquifer", "group": "types",
     "desc": "An aquifer sandwiched between low-permeability layers, so its water is under pressure and rises above the aquifer top in a well."},
    {"term": "Unconfined aquifer", "group": "types",
     "desc": "An aquifer whose upper boundary is the water table, with permeable material above it open to the surface."},
    {"term": "Perched aquifer", "group": "types",
     "desc": "A small body of groundwater held up above the main water table by a lens of low-permeability material."},
]

# pore size ranking (smaller pores lift water higher by capillary action)
PORE_SIZE_RANK = {"gravel": 4, "coarse sand": 3, "fine sand": 2, "silt": 1}  # 1 = smallest pores


# ----------------------------------------------------------------------------- figure geometry
def _surf(x):
    return np.where(x <= 40, 66 - 0.2 * x, 58 - 0.15 * (x - 40))


def _top(x):
    return np.where(x <= 40, 72 - 0.5 * x, 52 - 0.55 * (x - 40))


def _up(x):
    return _top(np.asarray(x, dtype=float)) + 8


def _wt(x):
    u = _up(x)
    return u + 0.22 * (_surf(np.asarray(x, dtype=float)) - u)


def _block_diagram(figs) -> None:
    fig, ax = figs.new(8, 6)
    xs = np.linspace(0, 100, 401)
    s, top = _surf(xs), _top(xs)
    base, up = top - 10, top + 8
    ymin, ymax = -14, 88
    ax.set_xlim(0, 138)
    ax.set_ylim(ymin, ymax)
    ax.axis("off")
    clip = Polygon(list(zip(xs, s)) + [(100, ymin), (0, ymin)], transform=ax.transData, fc="none", ec="none")
    ax.add_patch(clip)

    def band(lo, hi, fc, hatch=None, where=None, alpha=1.0, z=1):
        coll = ax.fill_between(xs, lo, hi, where=where, facecolor=fc, edgecolor="#555555" if hatch else "none",
                               hatch=hatch, alpha=alpha, lw=0, zorder=z)
        coll.set_clip_path(clip)
        return coll

    band(ymin, base, C_CLAY, "...")                                   # lower aquitard / bedrock
    band(base, top, C_WATER_LIGHT, "ooo")                              # confined aquifer (saturated sandstone)
    band(top, up, C_CLAY, "///")                                      # upper aquitard
    band(up, s, C_SAND, None, where=s > up)                           # sand cover (unconfined aquifer)
    wt = _wt(xs)
    sand_here = (xs >= 46) & (s > up)
    band(up, wt, C_WATER, None, where=sand_here, alpha=0.45, z=2)     # saturated sand
    band(wt, wt + 1.8, C_WATER, None, where=sand_here, alpha=0.22, z=2)  # capillary fringe
    ax.plot(xs, s, color=C_BROWN, lw=2.4, zorder=6)
    ax.plot(xs[sand_here], wt[sand_here], color=C_WATER, lw=2, ls="--", zorder=6)
    ax.plot([100, 100], [ymin, float(s[-1])], color="#444444", lw=1.0, zorder=6)
    # perched water above a clay lens
    ax.add_patch(Polygon([(72, 47.0), (84, 47.0), (84, 47.9), (72, 47.9)], fc=C_CLAY, ec=C_INK, hatch="///", lw=0.8, zorder=5))
    ax.add_patch(Rectangle((72, 47.9), 12, 1.5, fc=C_WATER, alpha=0.6, ec="none", zorder=5))
    ax.plot([72, 84], [49.4, 49.4], color=C_WATER, lw=1.6, ls="--", zorder=6)
    # potentiometric surface of the confined aquifer
    px = np.array([10, 100.0])
    py = 63 - (7 / 90.0) * (px - 10)
    ax.plot(px, py, color=C_PURPLE, lw=2, ls=(0, (6, 3)), zorder=7)

    def well(x, y_top, y_bot):
        ax.plot([x - 0.9, x - 0.9], [y_top, y_bot], color=C_INK, lw=1.6, zorder=8)
        ax.plot([x + 0.9, x + 0.9], [y_top, y_bot], color=C_INK, lw=1.6, zorder=8)

    xw1, xw2 = 62, 92
    s1, s2 = float(_surf(np.array(xw1))), float(_surf(np.array(xw2)))
    u1, w1 = float(_up(xw1)), float(_wt(xw1))
    well(xw1, s1, u1 + 1.2)
    ax.add_patch(Rectangle((xw1 - 0.8, u1 + 1.2), 1.6, w1 - u1 - 1.2, fc=C_WATER, ec="none", zorder=7))
    yb2 = float(_top(np.array(xw2))) - 3.5
    well(xw2, s2, yb2)
    ax.plot([xw2, xw2], [s2, yb2], color=C_WATER, lw=1.6, zorder=7)
    t = np.linspace(0, 1, 30)
    for sgn in (1, -1):
        ax.plot(xw2 + sgn * 3.6 * t, s2 + 5.5 * 4 * t * (1 - t) * 0.8 + 0.0, color=C_WATER, lw=2.4, zorder=9)

    def arrow(p, q, color=C_WATER, lw=2.0, ms=14, z=9):
        ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=ms, lw=lw, color=color, zorder=z))

    for x0 in (3, 8, 13):                                              # recharge from rain
        arrow((x0, float(_surf(np.array(x0))) + 9), (x0, float(_surf(np.array(x0))) + 1), C_WATER)
    for xa, xb in ((26, 37), (52, 60), (72, 80)):                      # flow down the dip in the confined aquifer
        arrow((xa, float(_top(np.array(xa))) - 5), (xb, float(_top(np.array(xb))) - 5), C_RED, 2.2, 14)

    def label(text, xy, xt, ha="left", fs=9, color=C_INK):
        ax.annotate(text, xy=xy, xytext=xt, ha=ha, va="center", fontsize=fs, color=color, zorder=12,
                    bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#888888", lw=0.7),
                    arrowprops=dict(arrowstyle="-", color="#444444", lw=0.9, shrinkA=0, shrinkB=0))

    ax.text(1, 83, "Recharge area\n(rain soaks in)", fontsize=9, va="center",
            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#888888", lw=0.7))
    label("Potentiometric surface:\nwhere water rises to in cased wells", (30, 63 - 7 / 90 * 20), (24, 77.5), color=C_PURPLE)
    label("Water-table well", (xw1, s1), (58, 66), ha="right")
    label("Flowing artesian well", (xw2, s2 + 4.0), (112, 72), ha="center")
    label("Perched water\non a clay lens", (78, 48.5), (70, 67))
    xe = 100
    label("Zone of aeration", (xe, 41.0), (104, 50))
    label("Capillary fringe", (xe, float(_wt(xe)) + 1.0), (104, 40.5))
    label("Water table", (xe, float(_wt(xe))), (104, 33), color=C_WATER)
    label("Zone of saturation\n(unconfined aquifer)", (xe, float(_wt(xe)) - 3), (104, 25))
    label("Upper aquitard", (xe, float(_top(xe)) + 4), (104, 16))
    label("Confined aquifer\n(under pressure)", (xe, float(_top(xe)) - 5), (104, 6.5))
    label("Lower aquitard", (xe, -6), (104, -6))
    ax.set_title("Zones, water table and aquifer types in one cross-section")
    figs.save(fig, "block-diagram",
              alt="Labelled cross-section block diagram: sand over a dipping shale aquitard over a confined sandstone aquifer that outcrops at a recharge area on the left, with a water table, capillary fringe, perched water on a clay lens, a water-table well and a flowing artesian well.",
              label="Cross-section of the subsurface", note="Red arrows show water moving down the dip of the confined aquifer; the dashed purple line is the level to which water would rise in cased wells.",
              generator="fw_course.lessons.zones_water_table_aquifers._block_diagram")


def _well_log(figs, G, WT, BASE_SAND, AQ_TOP, AQ_BASE, LEVEL) -> None:
    """Two wells at one site drawn against elevation, from the worked example's numbers."""
    fig, ax = figs.new(8, 6)
    lo, hi = AQ_BASE - 12, LEVEL + 34
    ax.set_xlim(0, 10)
    ax.set_ylim(lo, hi)
    ax.set_ylabel("Elevation above sea level (m)")
    ax.set_xticks([])
    for sp in ("top", "right", "bottom"):
        ax.spines[sp].set_visible(False)
    layers = [(BASE_SAND, G, C_SAND, None, "Sand and gravel"),
              (AQ_TOP, BASE_SAND, C_CLAY, "///", "Clay aquitard"),
              (AQ_BASE, AQ_TOP, C_WATER_LIGHT, "ooo", "Sandstone"),
              (lo, AQ_BASE, C_ROCK_LIGHT, "...", "Shale")]
    for y0, y1, fc, h, name in layers:
        ax.add_patch(Rectangle((0, y0), 10, y1 - y0, fc=fc, ec="#555555", hatch=h, lw=0.8, zorder=1))
        if name != "Sand and gravel":
            ax.text(5, (y0 + y1) / 2, name, ha="center", va="center", fontsize=10, zorder=3,
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))
    for yy, nm in (((G + WT) / 2, "Sand and gravel: unsaturated"), ((WT + BASE_SAND) / 2, "Sand and gravel: saturated")):
        ax.text(5, yy, nm, ha="center", va="center", fontsize=10, zorder=3,
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))
    ax.add_patch(Rectangle((0, WT - (WT - BASE_SAND)), 10, WT - BASE_SAND, fc=C_WATER, alpha=0.35, ec="none", zorder=2))
    ax.plot([0, 10], [G, G], color=C_BROWN, lw=3, zorder=4)
    ax.text(0.1, G + 1.5, "Land surface", fontsize=9.5, weight="bold", color=C_BROWN)
    ax.plot([0, 10], [WT, WT], color=C_WATER, lw=2, ls="--", zorder=4)
    ax.text(9.9, WT + 1.2, "water table", fontsize=9.5, ha="right", color=C_WATER, weight="bold", zorder=5)
    # well 1 (water-table well) and well 2 (cased into the confined aquifer)
    for x, y_bot, lvl, name in ((2.0, BASE_SAND + 4, WT, "Well 1\n(in the sand)"), (7.6, AQ_TOP - 8, LEVEL, "Well 2\n(in the sandstone)")):
        ax.add_patch(Rectangle((x - 0.25, y_bot), 0.5, G - y_bot + (4 if lvl > G else 0), fc="white", ec=C_INK, lw=1.6, zorder=6))
        ax.add_patch(Rectangle((x - 0.25, y_bot), 0.5, lvl - y_bot, fc=C_WATER, ec="none", zorder=7))
        ax.plot([x - 0.9, x + 0.9], [lvl, lvl], color=C_PURPLE if lvl > G else C_WATER, lw=2.2, zorder=8)
        ax.text(x, hi - 12, name, ha="center", fontsize=9.5, weight="bold")
    ax.plot([6.0, 9.2], [LEVEL, LEVEL], color=C_PURPLE, lw=1.4, ls=":", zorder=8)
    ax.text(9.9, LEVEL + 3.5, "water level in well 2", ha="right", fontsize=9, color=C_PURPLE)
    ax.set_title("Two wells at one site, drawn against elevation")
    figs.save(fig, "well-log",
              alt=f"Elevation profile of two wells at one site: a sand layer with a water table at {WT} metres, a clay aquitard, and a sandstone aquifer; well 1 water stands at the water table while well 2 water stands at {LEVEL} metres, above the {G} metre land surface.",
              label="Two wells, one site", note="The water level in a cased well tells you the pressure in the layer it taps: well 1 sits at the water table, well 2 stands above the land surface.",
              generator="fw_course.lessons.zones_water_table_aquifers._well_log")


# ----------------------------------------------------------------------------- lesson
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The cross-section names every zone and aquifer type; the elevation drawing then reads two wells at one site.")

    # one site, used by the well-log figure and the worked example
    G, DEPTH, BASE_SAND, AQ_TOP, AQ_BASE, LEVEL = 150, 12, 110, 95, 70, 156
    WT = water_table_elevation(G, DEPTH)                 # 138
    SAT = saturated_thickness(WT, BASE_SAND)             # 28
    ABOVE = head_above_ground(LEVEL, G)                  # 6
    RISE = rise_above_aquifer_top(LEVEL, AQ_TOP)         # 61
    ex.facts = {"ground": G, "water_table": WT, "saturated_thickness": SAT, "level_above_ground": ABOVE,
                "rise_above_aquifer_top": RISE}
    _block_diagram(ctx.figs)
    _well_log(ctx.figs, G, WT, BASE_SAND, AQ_TOP, AQ_BASE, LEVEL)

    ex.worked_examples.append(worked_example(
        "Read two wells at one site",
        f"At a site the land surface is {G} m above sea level. Well 1 reaches a sand layer and its water stands {DEPTH} m below the land "
        f"surface. The sand rests on a clay aquitard whose top is at {BASE_SAND} m above sea level. Well 2 is cased into a sandstone aquifer "
        f"beneath the clay (aquifer top at {AQ_TOP} m); water in Well 2 stands at {LEVEL} m above sea level. Describe both aquifers.",
        [f"The water table is the water level in Well 1, so its elevation is the land surface minus the depth to water: {G} - {DEPTH} = {WT} m above sea level.",
         f"The sand is an unconfined aquifer, because the water table is its upper boundary. Its saturated thickness runs from the base of the sand up to the water table: {WT} - {BASE_SAND} = {SAT} m.",
         f"Well 2 taps sandstone that lies under a clay aquitard, so it is a confined aquifer. Its water is under pressure and rises {LEVEL} - {AQ_TOP} = {RISE} m above the top of the aquifer.",
         f"The water in Well 2 stands at {LEVEL} m, which is {ABOVE} m higher than the land surface at {G} m, so the well flows at the surface without pumping and is an artesian (flowing) well.",
         f"The level to which water rises in a tightly cased well is the potentiometric surface; here it is {ABOVE} m above the ground, while the water table in Well 1 is {DEPTH} m below it."],
        cite_terms=["water table", "confined aquifer", "artesian", "aquitard", "potentiometric"],
        computed={"kind": "zw_water_table_elevation", "inputs": {"ground_elevation": G, "depth_to_water": DEPTH}, "answer": WT}))

    # calc-1: water-table elevation from depth to water
    g1, d1 = 212, 9
    a1 = water_table_elevation(g1, d1)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-1", "Elevation of the water table",
        f"A well is dug at a site where the land surface is {g1} m above sea level. The water in the well stands {d1} m below the land surface. What is the elevation of the water table?",
        a1, [(g1 + d1, "Added the depth: water is BELOW the surface, so the depth is subtracted from the land elevation."),
             (d1, "Gave the depth to water; the question asks for an elevation above sea level."),
             (g1, "Gave the land-surface elevation, which ignores the depth down to the water.")],
        lambda v: f"{fnum(v)} m above sea level", f"Elevation of the water table = land-surface elevation - depth to water = {g1} - {d1} = {a1} m above sea level.",
        "application", rng, computed={"kind": "zw_water_table_elevation", "inputs": {"ground_elevation": g1, "depth_to_water": d1}, "answer": a1},
        cite_terms=["water table", "zone of saturation"]))

    # calc-2: saturated thickness of an unconfined aquifer
    g2, wt2, b2 = 188, 176, 141
    a2 = saturated_thickness(wt2, b2)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-2", "Saturated thickness",
        f"An unconfined sand aquifer rests on bedrock. At one well the land surface is {g2} m above sea level, the water table is at {wt2} m and the top of the bedrock (the base of the aquifer) is at {b2} m. What is the saturated thickness of the aquifer, measured from the base of the aquifer to the water table?",
        a2, [(g2 - b2, "Measured from the land surface instead of the water table; the unsaturated sand above the water table is not part of the saturated thickness."),
             (g2 - wt2, "Gave the depth to the water table, which is the thickness of the zone of aeration above the water."),
             (b2, "Gave the elevation of the aquifer base rather than the thickness of water-filled sand above it.")],
        lambda v: f"{fnum(v)} m", f"Saturated thickness = water-table elevation - base elevation = {wt2} - {b2} = {a2} m.",
        "application", rng, computed={"kind": "zw_saturated_thickness", "inputs": {"water_table_elev": wt2, "base_elev": b2}, "answer": a2},
        cite_terms=["unconfined aquifer", "zone of saturation", "water table"]))

    # calc-3: which cased well flows? (table lookup computed from the listed numbers)
    wells = {"A": (120, 70, 112), "B": (95, 40, 101), "C": (140, 60, 139), "D": (80, 30, 76)}   # ground, aquifer top, water level
    flows = [w for w, (g, t, lv) in wells.items() if head_above_ground(lv, g) > 0]
    if len(flows) != 1:
        raise Refuse("exactly one well must flow")
    key = flows[0]
    texts = {w: f"Well {w}" for w in wells}
    wr = lambda w: head_above_ground(wells[w][2], wells[w][0])
    rise = lambda w: rise_above_aquifer_top(wells[w][2], wells[w][1])
    lines = "; ".join(f"Well {w}: land surface {g} m, aquifer top {t} m, water level {lv} m" for w, (g, t, lv) in wells.items())
    dist = []
    for w in wells:
        if w == key:
            continue
        dist.append((texts[w], f"Water must stand ABOVE the land surface to flow. In Well {w} it stands {abs(wr(w))} m below the surface (water level {wells[w][2]} m, land surface {wells[w][0]} m); rising high above the aquifer top is not enough."))
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-3", "Which well flows?",
        f"Four tightly cased wells tap confined aquifers. Elevations are in metres above sea level. {lines}. Which well will flow at the land surface without pumping?",
        texts[key], dist,
        f"A well flows when the water level in the cased well is above the land surface. Only Well {key} qualifies: {wells[key][2]} m is {wr(key)} m above its land surface at {wells[key][0]} m.",
        "application", rng, computed={"kind": "table:artesian_flow", "wells": wells, "answer": key},
        cite_terms=["artesian", "potentiometric", "confined aquifer"]))

    idx = {r["term"]: i for i, r in enumerate(TERMS)}
    ex.checkpoints.append(match_item(f"{SLUG}-calc-4", "Name the zone", TERMS, idx["Capillary fringe"], rng, cite_terms=["capillary fringe"]))
    ex.checkpoints.append(match_item(f"{SLUG}-calc-5", "Name the aquifer", TERMS, idx["Confined aquifer"], rng, cite_terms=["confined aquifer"]))

    # calc-6: capillary fringe thickness by pore size (rule from the source: small, uniform pores lift water higher)
    mats = ["gravel", "coarse sand", "fine sand", "silt"]
    ranked = sorted(mats, key=lambda m: PORE_SIZE_RANK[m])
    keym = ranked[0]
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-6", "Thickness of the capillary fringe",
        "Four sites have the same water-table depth but different materials above it: gravel, coarse sand, fine sand and silt. All else being equal, which material has the thickest capillary fringe?",
        "Silt", [("Gravel", "Gravel has the largest pores, so capillary action lifts water only a very short distance above the water table."),
                 ("Coarse sand", "Coarse sand has fairly large pores, so water is not pulled up far; the smallest pores lift water highest."),
                 ("Fine sand", "Fine sand has smaller pores than coarse sand but larger than silt, so its fringe is thinner than silt's.")],
        "Capillary action lifts water higher in smaller pores, so the finest material listed, silt, has the thickest capillary fringe.",
        "transfer", rng, computed={"kind": "table:capillary_rise", "ranking_smallest_pore_first": ranked, "answer": keym.capitalize()},
        cite_terms=["capillary fringe", "capillary action"]))
    assert keym == "silt"

    # calc-7: reading a drilling log
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-7", "Water above a clay lens",
        "A driller logs a hillside borehole. At 5 m depth she hits a thin clay lens: the sand above it is wet and the sand directly below it is dry. The main water table is found 40 m below the surface. What best describes the water sitting on the clay lens?",
        "A perched water table: a small zone held up above the main one.",
        [("Part of the main water table, which has risen 35 m above its normal level.", "The dry sand beneath the lens shows the water is NOT connected to the main water table below."),
         ("A confined aquifer, because clay lies directly under the wet sand.", "A confined aquifer has low-permeability layers both above and below it; this water has sand above it and clay only beneath."),
         ("The capillary fringe, the wet layer directly above the main water table.", "A capillary fringe is a thin layer directly above the water table; this wet zone is 35 m higher and cut off by dry sand.")],
        "Water trapped above a low-permeability lens with unsaturated sand beneath it is perched groundwater, separate from the main water table.",
        "transfer", rng, computed={"kind": "table:rule", "rule": "perched_water_table"},
        cite_terms=["perched", "water table", "aquitard"]))
    # withdrawn after review: the capillary-fringe item needs grain size vs capillary rise, which the lesson text does not teach
    ex.checkpoints = [c for c in ex.checkpoints if c['id'] not in {'fw-zones-water-table-aquifers-calc-6'}]
    return ex
