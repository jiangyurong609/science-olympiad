"""fw-wetlands-types-hydrology: bogs, fens, marshes and swamps by water source, vegetation and soil.

Scope 3.h.v (wetland types, formation and hydrology: bogs, marshes, swamps, fens).
Sources in the event's source map: Wikipedia "Wetland" (id 1013: four main kinds, marsh, swamp, bog and fen; a wetland
has a water table at or near the surface long enough each year to support aquatic plants; a concise definition is a
community of hydric soil and hydrophytes; flooding makes soils oxygen-poor; peatlands accumulate peat where slow decay
under anoxic conditions follows lush plant growth), "Bog" (1016: peat-accumulating wetland, often Sphagnum; always acidic
because precipitation lacks the dissolved minerals that buffer acidity; fens are mineral-rich), "Fen" (1017: peat-
accumulating wetland fed by mineral-rich ground or surface water, higher mineral content and a more basic pH than
bogs; as peat builds up the groundwater input can be cut off and a fen can become more acidic and turn into a bog),
"Marsh" (1014: dominated by herbaceous plants such as cattails, reeds and sedges; pH neutral to alkaline; on lake and
stream edges), "Swamp" (1015: a forested wetland; freshwater swamps form along large rivers or lakes and depend on
rainwater and seasonal flooding).
Statements marked "typically" are hedged on purpose: peat swamp forests exist, so a swamp is not defined by lacking peat.
The peat growth rate (0.8 mm per year) and the flood-storage scenario are invented teaching values stated in the stems.
"""
from __future__ import annotations

import textwrap

from matplotlib.patches import Ellipse, FancyArrowPatch, Polygon, Rectangle

from app.services.fw_course import derive as D
from app.services.fw_course.common import (
    C_BROWN, C_GREEN, C_INK, C_ORANGE, C_ROCK, C_SAND, C_WATER, C_WATER_LIGHT, C_PURPLE,
    BuildCtx, LessonExtras, Refuse, checkpoint, fnum, match_item, numeric_choices, worked_example,
)
from app.services.fw_course.derive import derive

SLUG = "fw-wetlands-types-hydrology"


# ----------------------------------------------------------------------------- local formulas
@derive("wet_years_to_build")
def wet_years_to_build(depth_m: float, rate_mm_per_yr: float) -> float:
    """Years for peat to build a given depth at a steady rate (1 m = 1,000 mm)."""
    return depth_m * 1000.0 / rate_mm_per_yr


@derive("wet_flood_volume")
def wet_flood_volume(area_ha: float, depth_m: float) -> float:
    """Volume of floodwater held (m^3) over area_ha hectares to depth_m metres (1 ha = 10,000 m^2)."""
    return area_ha * 10000.0 * depth_m


TERMS = [
    {"term": "Bog", "group": "peatland",
     "desc": "A peat-forming wetland fed mainly by rain and snow, covered by Sphagnum moss and low shrubs, with acidic, nutrient-poor water."},
    {"term": "Fen", "group": "peatland",
     "desc": "A peat-forming wetland fed by mineral-rich groundwater or surface water, with sedges and grasses and water that is slightly acidic to slightly basic."},
    {"term": "Marsh", "group": "other",
     "desc": "A wetland dominated by soft-stemmed plants such as cattails, reeds and sedges, often on the edge of a lake or stream, with neutral to alkaline water."},
    {"term": "Swamp", "group": "other",
     "desc": "A forested wetland dominated by trees and shrubs that is flooded or saturated for part or all of the year."},
    {"term": "Hydric soil", "group": "def",
     "desc": "Soil that has been flooded or saturated long enough to become low in oxygen in its upper layers."},
    {"term": "Hydrophyte", "group": "def",
     "desc": "A plant adapted to grow in water or in waterlogged, oxygen-poor soil."},
    {"term": "Peat", "group": "def",
     "desc": "Partly decayed plant material that piles up where waterlogging slows decomposition."},
]

TABLE = [
    ("Bog", "Rain and snow only", "Sphagnum moss,\nheath shrubs", "Peat; acidic,\nnutrient-poor"),
    ("Fen", "Mineral-rich groundwater or surface water", "Sedges, grasses;\nfew trees", "Peat; slightly acidic\nto slightly basic"),
    ("Marsh", "Surface water, groundwater or tides; often a lake or stream edge", "Cattails, reeds,\nsedges", "Neutral to alkaline;\ntypically not peatland"),
    ("Swamp", "Flooding from rivers or lakes, plus rain", "Trees and shrubs", "Flooded or saturated\nsoil; peat typically\nlittle"),
]


def _nc(*args, **kw):
    answer, wrong = args[3], args[4]
    vals = [answer] + [w[0] for w in wrong]
    for i in range(len(vals)):
        for j in range(i + 1, len(vals)):
            a, b = vals[i], vals[j]
            if abs(a - b) <= 0.04 * max(abs(a), abs(b), 1e-12):
                raise Refuse(f"{args[0]}: choices {a} and {b} are too close")
    return numeric_choices(*args, **kw)


# ----------------------------------------------------------------------------- figures
def _comparison(figs) -> None:
    fig, ax = figs.new(8, 6)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")
    cols = [0, 13, 42, 68]
    widths = [13, 29, 26, 32]
    heads = ["Wetland", "Water source", "Typical plants", "Soil and water"]
    for x, w, h in zip(cols, widths, heads):
        ax.add_patch(Rectangle((x, 89), w, 9, fc=C_INK, ec="white", lw=1.5))
        ax.text(x + 1.2, 93.5, h, color="white", fontsize=10.5, weight="bold", va="center")
    fills = ["#e9f1e4", "#e4eef8", "#f7f0dc", "#e6e2f0"]
    for r, row in enumerate(TABLE):
        y = 89 - (r + 1) * 21
        for c, (x, w) in enumerate(zip(cols, widths)):
            ax.add_patch(Rectangle((x, y), w, 21, fc=fills[r] if c == 0 else "white", ec="#999999", lw=1))
            txt = row[c]
            if c in (1,):
                txt = "\n".join(textwrap.wrap(txt, 21))
            ax.text(x + 1.2, y + 10.5, txt, fontsize=10 if c else 11.5, weight="bold" if c == 0 else "normal",
                    va="center", color=C_INK, linespacing=1.25)
    ax.set_title("Four kinds of wetland compared")
    figs.save(fig, "comparison",
              alt="Table comparing four wetland types. Bog: rain and snow only, Sphagnum moss, peat and acidic water. Fen: mineral-rich groundwater, sedges and grasses, peat and slightly acidic to slightly basic water. Marsh: surface water, cattails and reeds, neutral to alkaline. Swamp: river flooding, trees and shrubs.",
              label="Bog, fen, marsh and swamp compared",
              note="Two questions sort most wetlands: where does the water come from, and are the plants mostly woody, soft-stemmed, moss or sedge?",
              generator="fw_course.lessons.wetlands_types_hydrology._comparison")


def _schematic(figs) -> None:
    fig, ax = figs.new(8, 6)
    ax.set_xlim(0, 100)
    ax.set_ylim(-1.5, 13)
    ax.axis("off")
    # mineral base and groundwater band
    ax.add_patch(Rectangle((0, 0), 100, 2.2, fc=C_SAND, ec="none"))
    ax.add_patch(Rectangle((26, 0), 24, 2.2, fc=C_WATER_LIGHT, ec="none"))
    ax.text(38, 1.1, "groundwater", ha="center", va="center", fontsize=9.5, color=C_INK, weight="bold")
    # bog peat dome
    ax.add_patch(Polygon([(0, 2.2), (0, 3.0), (6, 4.2), (13, 4.7), (20, 4.2), (26, 3.0), (26, 2.2)], fc="#5b3a1e", ec=C_INK))
    # fen peat
    ax.add_patch(Polygon([(26, 2.2), (26, 3.0), (50, 3.0), (50, 2.2)], fc="#5b3a1e", ec=C_INK))
    # swamp soil, river, marsh mud and lake
    ax.add_patch(Polygon([(50, 2.2), (50, 3.0), (72, 3.0), (72, 2.2)], fc=C_BROWN, ec=C_INK))
    ax.add_patch(Polygon([(72, 2.2), (72, 2.0), (78, 2.0), (78, 2.2)], fc=C_BROWN, ec=C_INK))
    ax.add_patch(Polygon([(78, 2.2), (78, 3.0), (92, 3.0), (92, 2.2)], fc=C_BROWN, ec=C_INK))
    ax.add_patch(Rectangle((50, 3.0), 28, 0.5, fc=C_WATER, ec="none", alpha=0.75))       # seasonal flood
    ax.add_patch(Rectangle((72, 2.0), 6, 1.0, fc=C_WATER, ec="none"))                       # river
    ax.add_patch(Rectangle((78, 3.0), 14, 0.55, fc=C_WATER, ec="none", alpha=0.75))        # shallow marsh water
    ax.add_patch(Polygon([(92, 2.2), (92, 3.0), (96, 2.4), (100, 2.4), (100, 4.0), (92, 4.0)], fc=C_WATER, ec="none"))
    ax.plot([0, 100], [3.4, 3.4], color="#0b4f8a", lw=1.8, ls=(0, (4, 3)), zorder=6)
    ax.text(99.5, 4.4, "lake", ha="right", fontsize=9.5, color=C_WATER, weight="bold")
    # plants
    for x in (3, 7, 11, 15, 19, 23):
        ax.plot([x, x], [4.0 + 0.6 * (1 - abs(x - 13) / 13), 4.6 + 0.6 * (1 - abs(x - 13) / 13)], color=C_GREEN, lw=3)
    for x in (30, 33, 36, 39, 42, 45, 48):
        ax.plot([x, x - 0.5], [3.0, 4.2], color=C_GREEN, lw=1.8)
        ax.plot([x, x + 0.5], [3.0, 4.2], color=C_GREEN, lw=1.8)
    for x in (54, 61, 68):
        ax.add_patch(Rectangle((x - 0.4, 3.0), 0.8, 2.2, fc=C_BROWN, ec="none"))
        ax.add_patch(Ellipse((x, 5.9), 5.6, 1.9, fc="#2d6a2d", ec=C_INK))
    for x in (80, 82, 84, 86, 88, 90):
        ax.plot([x, x], [3.0, 5.4], color="#6b8e23", lw=2.5)
    # arrows
    for x in (6, 13, 20):
        ax.add_patch(FancyArrowPatch((x, 9.6), (x, 5.9), arrowstyle="-|>", mutation_scale=14, lw=2, color=C_WATER))
    for x in (31, 38, 45):
        ax.add_patch(FancyArrowPatch((x, 1.3), (x, 2.9), arrowstyle="-|>", mutation_scale=14, lw=2.2, color=C_WATER))
    ax.add_patch(FancyArrowPatch((76, 4.2), (63, 3.9), arrowstyle="-|>", mutation_scale=14, lw=2, color=C_WATER, connectionstyle="arc3,rad=0.3"))
    ax.text(77, 5.0, "flood", fontsize=9.5, color=C_WATER, weight="bold", ha="center")
    # labels
    heads = [(13, "BOG", "fed by rain and snow only"), (38, "FEN", "fed by mineral-rich groundwater"),
             (62, "SWAMP", "trees; river and seasonal flooding"), (88, "MARSH", "reeds; shallow edge water")]
    for x, name, sub in heads:
        ax.text(x, 12.2, name, ha="center", fontsize=11.5, weight="bold", color=C_INK)
        ax.text(x, 11.3, "\n".join(textwrap.wrap(sub, 20)), ha="center", va="top", fontsize=9.5, color=C_INK)
    ax.text(13, 1.1, "peat dome", ha="center", va="center", fontsize=9.5, color="white", weight="bold")
    ax.text(62, 1.1, "mineral soil", ha="center", va="center", fontsize=9.5, color=C_INK)
    ax.text(50.5, -0.9, "dashed line: water table at or near the surface", ha="center", fontsize=9.5, color=C_WATER)
    ax.set_title("Schematic: four wetlands, four water sources (not to scale)")
    figs.save(fig, "schematic",
              alt="Schematic cross-section of four wetlands in a row: a raised peat bog fed by rain, a flat fen with groundwater rising from below, a forested swamp beside a river that floods it, and a reedy marsh at a lake edge, with a dashed water table at the surface throughout.",
              label="Where each wetland gets its water",
              note="In every type the water table sits at or near the surface; what differs is whether the water arrives from rain, groundwater, a river or a lake.",
              generator="fw_course.lessons.wetlands_types_hydrology._schematic")


# ----------------------------------------------------------------------------- build
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The table sorts the four wetland types; the cross-section shows the water source that drives each one.")
    _comparison(ctx.figs)
    _schematic(ctx.figs)

    # worked example 1: peat build-up
    d1, r1 = 3.0, 0.5
    y1 = wet_years_to_build(d1, r1)
    ex.facts = {"peat_depth_m": d1, "peat_rate_mm": r1, "peat_years": y1}
    ex.worked_examples.append(worked_example(
        "How long does it take to build a peat bog?",
        f"A bog's peat grows upward by about {r1} mm each year. How many years does it take to build a layer of peat {d1:.0f} m thick?",
        ["Peat piles up because waterlogged, oxygen-poor conditions slow decay, so each year's dead plants add a thin layer faster than it rots away.",
         f"Put both numbers in the same unit: {d1:.0f} m × 1,000 mm per metre = {fnum(d1 * 1000)} mm.",
         f"Years = thickness ÷ growth rate = {fnum(d1 * 1000)} mm ÷ {r1} mm per year = {fnum(y1)} years.",
         f"A bog {d1:.0f} m deep therefore records about {fnum(y1)} years of accumulation, which is why many bogs date from the end of the last ice age.",
         "Draining a bog lets air into the peat, which then decays and releases its stored carbon far faster than it formed."],
        cite_terms=["peat", "bog", "peatland"],
        computed={"kind": "wet_years_to_build", "inputs": {"depth_m": d1, "rate_mm_per_yr": r1}, "answer": y1}))

    a_ha, dep = 25, 0.4
    v1 = wet_flood_volume(a_ha, dep)
    ex.facts.update({"flood_volume_m3": v1})
    ex.worked_examples.append(worked_example(
        "How much floodwater can a swamp hold?",
        f"A river floods a forested swamp of {a_ha} hectares to an average depth of {dep} m. How many cubic metres of floodwater does the swamp hold? (1 hectare = 10,000 m².)",
        [f"Change the area to square metres first: {a_ha} ha × 10,000 m² per ha = {fnum(a_ha * 10000)} m².",
         f"Volume = area × depth = {fnum(a_ha * 10000)} m² × {dep} m = {fnum(v1)} m³.",
         "That water is held back on the floodplain instead of rushing downstream, so the swamp lowers the peak of the flood.",
         "Slow release afterward is why wetlands are described as natural sponges for flood control and water-quality improvement."],
        cite_terms=["swamp", "flood", "wetland hydrology"],
        computed={"kind": "wet_flood_volume", "inputs": {"area_ha": a_ha, "depth_m": dep}, "answer": v1}))

    idx = {r["term"]: i for i, r in enumerate(TERMS)}
    # 1-3 vetted-table matches
    ex.checkpoints.append(match_item(f"{SLUG}-calc-1", "Name the wetland", TERMS, idx["Bog"], rng, cite_terms=["bog", "sphagnum", "peat"]))
    ex.checkpoints.append(match_item(f"{SLUG}-calc-2", "Name the wetland", TERMS, idx["Fen"], rng, direction="term_to_desc",
                                     cite_terms=["fen", "groundwater"]))
    ex.checkpoints.append(match_item(f"{SLUG}-calc-3", "Wetland vocabulary", TERMS, idx["Hydric soil"], rng, cite_terms=["hydric soil", "wetland"]))

    # 4 peat years
    d4, r4 = 4.0, 0.8
    a4 = wet_years_to_build(d4, r4)
    ex.checkpoints.append(_nc(
        f"{SLUG}-calc-4", "Peat accumulation",
        f"Peat in a bog builds up at a steady {r4} mm per year. How many years does it take to form a layer {d4:.0f} m thick? (1 m = 1,000 mm.)",
        a4, [(d4 / r4, "Did not convert metres to millimetres, so the 4 m was divided as if it were 4 mm."),
             (d4 * 1000 * r4, "Multiplied the thickness by the rate; years are thickness divided by rate."),
             (r4 / d4 * 1000, "Inverted the ratio: the rate divided by the thickness gives a fraction, not a number of years.")],
        lambda v: f"{fnum(v, 0 if v >= 10 else 1)} years", f"{d4:.0f} m = {fnum(d4 * 1000)} mm; years = {fnum(d4 * 1000)} ÷ {r4} = {fnum(a4)} years.",
        "application", rng, computed={"kind": "wet_years_to_build", "inputs": {"depth_m": d4, "rate_mm_per_yr": r4}, "answer": a4},
        cite_terms=["peat", "bog", "peatland"]))

    # 5 flood storage
    a5h, d5 = 40, 0.5
    v5 = wet_flood_volume(a5h, d5)
    ex.checkpoints.append(_nc(
        f"{SLUG}-calc-5", "Floodplain storage",
        f"A river floods a forested swamp covering {a5h} hectares to an average depth of {d5} m. How much floodwater is stored on the swamp? (1 hectare = 10,000 m².)",
        v5, [(a5h * 100 * d5, "Used 100 m² per hectare; a hectare is 10,000 m² (100 m by 100 m)."),
             (a5h * d5, "Forgot to convert hectares to square metres, so the answer is in the wrong unit and 10,000 times too small."),
             (a5h * 10000 * d5 * 10, "Slipped by a factor of ten in the area or depth conversion.")],
        lambda v: f"{fnum(v)} m³", f"Area = {a5h} × 10,000 = {fnum(a5h * 10000)} m²; volume = {fnum(a5h * 10000)} × {d5} = {fnum(v5)} m³.",
        "application", rng, computed={"kind": "wet_flood_volume", "inputs": {"area_ha": a5h, "depth_m": d5}, "answer": v5},
        cite_terms=["swamp", "flooding", "wetland hydrology"]))

    # 6 classify sites from data
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-6", "Classify from field data",
        "Three wetland sites were surveyed. Site 1: peat soil, water pH 3.9, covered by Sphagnum moss, no streams or springs, water comes only from rain. "
        "Site 2: peat soil, water pH 7.2, covered by sedges and grasses, with springs bringing groundwater up from limestone. "
        "Site 3: mineral soil, water pH 7.5, covered by cattails and reeds on a lake edge. Which site is a bog?",
        "Site 1, because rain is its only water source and its water is acidic",
        [("Site 2, because it has peat soil", "Both bogs and fens have peat; Site 2's mineral-rich groundwater and near-neutral pH make it a fen."),
         ("Site 3, because it holds standing water", "Site 3's cattails and reeds on a lake edge, with mineral soil and alkaline water, make it a marsh."),
         ("No site, because a bog needs trees", "Bogs are covered by mosses and low shrubs; woody trees mark a swamp.")],
        "A bog is fed by precipitation only, which lacks the minerals that buffer acidity, so the water is acidic and Sphagnum thrives; Site 2 is a fen and Site 3 is a marsh.",
        "application", rng, computed={"kind": "table:wetland_classify", "site": 1, "rule": "rain_only_acidic_sphagnum", "answer": "bog"},
        cite_terms=["bog", "fen", "marsh", "peat"]))

    # 7 succession from fen to bog
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-7", "A fen builds itself into a bog",
        "A fen has been accumulating peat for thousands of years, and its surface has risen until it sits above the groundwater that once fed it. Rain is now its main water source. What change is expected?",
        "The water becomes more acidic and the wetland can turn into a bog",
        [("The water becomes more mineral-rich and the wetland can turn into a marsh", "Cutting off mineral-rich groundwater removes minerals; it does not add them."),
         ("The water stays the same because peat has no effect on water chemistry", "Peat build-up lifts the surface away from the groundwater, which changes the water chemistry."),
         ("The wetland becomes a swamp because peat grows trees", "A swamp is defined by flooding and woody cover, not by peat growth; the loss of groundwater input points to a bog.")],
        "As peat accumulates, groundwater input can be reduced or cut off, so the wetland is fed mostly by rain, which lacks buffering minerals: it becomes more acidic and can change from a fen to a bog.",
        "transfer", rng, computed={"kind": "table:rule", "rule": "fen_to_bog_succession", "answer": "more_acidic_bog"},
        cite_terms=["fen", "bog", "peat", "groundwater"]))
    return ex
