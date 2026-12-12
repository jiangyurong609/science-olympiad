"""fw-arid-semiarid-humid-landscapes: the aridity spectrum and its hydrologic and geomorphic expression.

Scope 3.b.iii (arid-semiarid-humid spectrum; perennial vs ephemeral streams, playas, evaporite deposits),
also touching 3.f.i (flow regimes) and 3.e.v (alluvial fans).
Sources in the event's source map: Wikipedia "Aridity index" (id 1112: UNEP classes by P/PET; hyperarid < 0.05,
arid 0.05 to 0.20, semi-arid 0.20 to 0.50, dry subhumid 0.50 to 0.65; the humid class is above 0.65, the standard
UNEP bound), "Dry lake" (1002: a playa is a basin that formerly held standing water, which disappears when
evaporation exceeds recharge; salt-covered ones are salt flats; found in semi-arid to arid regions), "Evaporite"
(1003: deposit from concentration and crystallization as water evaporates), "Alluvial fan" (980: fan-shaped
sediment from a concentrated source such as a narrow canyon, characteristic of arid to semiarid mountain terrain
but also found in humid areas with intense rain; steepest near the apex) and "Stream" (1001).
Convention pinned in every stem: aridity index = annual precipitation P / annual potential evapotranspiration PET
(not the Budyko radiative index also described in 1112).
Stations and basins are invented teaching data. Definitions of intermittent and ephemeral streams are the usual
textbook ones (intermittent: flows seasonally while the water table is high; ephemeral: only after rain or melt).
"""
from __future__ import annotations

from matplotlib.patches import FancyArrowPatch, Polygon, Rectangle

from app.services.fw_course import derive as D
from app.services.fw_course.common import (
    C_BROWN, C_GREEN, C_INK, C_ORANGE, C_PURPLE, C_ROCK, C_ROCK_LIGHT, C_SAND, C_WATER, C_WATER_LIGHT,
    BuildCtx, LessonExtras, Refuse, checkpoint, fnum, match_item, numeric_choices, worked_example,
)
from app.services.fw_course.derive import derive

SLUG = "fw-arid-semiarid-humid-landscapes"

BOUNDS = [(0.05, "Hyperarid"), (0.20, "Arid"), (0.50, "Semi-arid"), (0.65, "Dry subhumid")]


# ----------------------------------------------------------------------------- local formulas
@derive("arid_index")
def arid_index(P: float, PET: float) -> float:
    """Aridity index = annual precipitation / annual potential evapotranspiration."""
    return P / PET


@derive("arid_class_code")
def arid_class_code(P: float, PET: float) -> int:
    """0 hyperarid, 1 arid, 2 semi-arid, 3 dry subhumid, 4 humid. Refuses values within 0.015 of a class bound."""
    ai = P / PET
    for b, _ in BOUNDS:
        if abs(ai - b) < 0.015:
            raise Refuse(f"aridity index {ai:.3f} is too close to the class bound {b}")
    return sum(ai > b for b, _ in BOUNDS)


CLASS_NAMES = ["Hyperarid", "Arid", "Semi-arid", "Dry subhumid", "Humid"]


@derive("arid_salt_tonnes")
def arid_salt_tonnes(volume_m3_per_yr: float, conc_mg_per_l: float, years: float) -> float:
    """Dissolved salt delivered (tonnes): 1 mg/L = 1 g/m3, 1 tonne = 1,000,000 g."""
    return volume_m3_per_yr * conc_mg_per_l * years / 1e6


TERMS = [
    {"term": "Perennial stream", "group": "flow",
     "desc": "A stream that flows all year because groundwater keeps feeding it, even in the dry season."},
    {"term": "Intermittent stream", "group": "flow",
     "desc": "A stream that flows for part of the year, usually the wet season, when the water table rises above its bed."},
    {"term": "Ephemeral stream", "group": "flow",
     "desc": "A channel that carries water only during and shortly after rain or snowmelt events and is dry the rest of the time."},
    {"term": "Playa", "group": "closed",
     "desc": "A flat, dry lake bed in a closed desert basin that holds shallow water only after heavy rain."},
    {"term": "Evaporite", "group": "closed",
     "desc": "A mineral deposit, such as halite or gypsum, left behind when water evaporates and its dissolved salts crystallize."},
    {"term": "Alluvial fan", "group": "landform",
     "desc": "A fan-shaped pile of sediment spread out where a steep mountain channel opens onto a flat plain."},
    {"term": "Bajada", "group": "landform",
     "desc": "A gentle slope at a mountain base made where neighbouring alluvial fans grow together and merge."},
    {"term": "Endorheic basin", "group": "closed",
     "desc": "A drainage basin with no outlet to the sea, so its water leaves only by evaporation or seepage."},
    {"term": "Aridity index", "group": "index",
     "desc": "A ratio of annual precipitation to annual potential evapotranspiration; smaller values mean a drier climate."},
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
def _spectrum(figs, stations) -> None:
    import numpy as np
    fig, ax = figs.new(8, 6)
    ax.set_xscale("log")
    edges = [0.004, 0.05, 0.20, 0.50, 0.65, 8.0]
    names = ["Hyper-\narid", "Arid", "Semi-arid", "Dry sub-\nhumid\n0.5-0.65", "Humid"]
    cols = ["#f3dfa2", "#ecd08a", "#d9e8b0", "#bddcae", "#9bcbd6"]
    hatches = ["", "..", "", "//", ""]
    for i in range(5):
        ax.axvspan(edges[i], edges[i + 1], color=cols[i], alpha=0.9, hatch=hatches[i], ec="#999999", lw=0.5)
        mid = (edges[i] * edges[i + 1]) ** 0.5
        ax.text(mid, 7.9 if i == 3 else 9.0, names[i], ha="center", va="top", fontsize=9.5, weight="bold", color=C_INK)
    ys = np.linspace(1.5, 6.2, len(stations))
    for (name, P, PET, ai), y in zip(stations, ys):
        ax.plot([ai], [y], "o", ms=9, color=C_PURPLE, mec=C_INK, zorder=5)
        ax.text(ai * 1.25, y, f"{name}: {P:,} ÷ {PET:,} = {ai:.2f}", va="center", ha="left", fontsize=9.5,
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#bbbbbb"), zorder=6)
    ax.set_ylim(0, 9.2)
    ax.set_yticks([])
    ax.set_xlim(0.004, 8.0)
    ax.set_xticks([0.01, 0.05, 0.2, 0.5, 1.0, 2.0])
    ax.set_xticklabels(["0.01", "0.05", "0.2", "0.5", "1", "2"], fontsize=9.5)
    ax.minorticks_off()
    ax.set_xlabel("Aridity index = precipitation ÷ potential evapotranspiration\n(log scale; smaller = drier)")
    ax.xaxis.label.set_fontsize(9.5)
    ax.spines["left"].set_visible(False)
    ax.set_title("The aridity spectrum and five stations")
    figs.save(fig, "spectrum",
              alt="Chart of the aridity index on a logarithmic axis, shaded in five climate classes from hyperarid to humid, with five example stations plotted and labelled with their precipitation, potential evapotranspiration and index values.",
              label="Aridity index classes with example stations",
              note="Each station's index is its annual precipitation divided by its annual potential evapotranspiration; classes change at 0.05, 0.20, 0.50 and 0.65.",
              generator="fw_course.lessons.arid_semiarid_humid_landscapes._spectrum")


def _basin(figs) -> None:
    fig, ax = figs.new(8, 6)
    ax.set_xlim(0, 100)
    ax.set_ylim(-1.6, 8.4)
    ax.axis("off")
    ax.add_patch(Polygon([(0, 0), (0, 6), (8, 6.8), (22, 2.4), (22, 0)], fc=C_ROCK, ec=C_INK, zorder=2))
    ax.add_patch(Polygon([(90, 0), (90, 1.2), (100, 3.2), (100, 0)], fc=C_ROCK, ec=C_INK, zorder=2))
    ax.add_patch(Polygon([(22, 0), (22, 2.4), (35, 1.5), (48, 0.85), (58, 0.45), (82, 0.45), (90, 1.2), (90, 0)],
                         fc=C_SAND, ec=C_INK, zorder=2))
    ax.add_patch(Rectangle((58, 0.45), 24, 0.22, fc="white", ec=C_INK, zorder=3))
    ax.plot([22, 35, 48, 58], [2.4, 1.5, 0.85, 0.45], color=C_WATER, lw=2.5, ls=(0, (4, 2)), zorder=4)
    ax.text(11, 3.2, "Mountain\nfront", ha="center", fontsize=10, color="white", weight="bold", zorder=5)
    ax.annotate("Alluvial fan:\ncoarse sediment spreads\nout below the canyon mouth", xy=(29, 2.0), xytext=(24, 6.6),
                fontsize=9.5, weight="bold", color=C_BROWN, ha="left",
                arrowprops=dict(arrowstyle="-|>", color=C_BROWN, lw=1.8))
    ax.annotate("Bajada: fans merge\ninto one gentle slope", xy=(46, 0.95), xytext=(40, 4.4), fontsize=9.5,
                weight="bold", color=C_BROWN, ha="left", arrowprops=dict(arrowstyle="-|>", color=C_BROWN, lw=1.8))
    ax.annotate("Playa: flat dry lake bed\nwith a white salt crust\n(evaporite)", xy=(70, 0.7), xytext=(66, 3.0), fontsize=9.5,
                weight="bold", color=C_INK, ha="left", arrowprops=dict(arrowstyle="-|>", color=C_INK, lw=1.8))
    ax.text(40, -0.35, "ephemeral channel (dashed): flows only after storms", fontsize=9.5, color=C_WATER, weight="bold", ha="center", va="top")
    ax.add_patch(FancyArrowPatch((22, -1.2), (82, -1.2), arrowstyle="-|>", mutation_scale=16, lw=2, color=C_INK))
    ax.text(52, -1.55, "steep and coarse (gravel)  →  gentle and fine (silt, clay, salts)", ha="center", fontsize=9.5, va="top")
    ax.set_title("A closed desert basin, mountain front to playa")
    figs.save(fig, "basin",
              alt="Cross-section of a closed desert basin: a mountain front on the left, an alluvial fan and a merged bajada sloping down to a flat playa with a white salt crust, an ephemeral channel crossing the fan, and a mountain front on the right.",
              label="Landforms of an arid closed basin",
              note="Sediment gets finer and the slope gentler from the canyon mouth to the playa, where evaporation leaves salts behind.",
              generator="fw_course.lessons.arid_semiarid_humid_landscapes._basin")


# ----------------------------------------------------------------------------- build
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The spectrum chart puts numbers on dryness; the basin section shows what dry climates build on the ground.")

    stations = [("Station V", 20, 2000), ("Station W", 120, 1200), ("Station X", 350, 1000),
                ("Station Y", 550, 1000), ("Station Z", 1300, 1000)]
    stations = [(n, P, PET, arid_index(P, PET)) for n, P, PET in stations]
    names = [CLASS_NAMES[arid_class_code(P, PET)] for _, P, PET, _ in stations]
    ex.facts = {n: {"P": P, "PET": PET, "AI": ai, "class": c} for (n, P, PET, ai), c in zip(stations, names)}
    _spectrum(ctx.figs, stations)
    _basin(ctx.figs)

    Pw, PETw, aiw = stations[2][1], stations[2][2], stations[2][3]
    ex.worked_examples.append(worked_example(
        "Place a station on the spectrum",
        f"Station X receives {Pw} mm of precipitation in a year, and the air could evaporate {fnum(PETw)} mm from a well-watered surface in that time (potential evapotranspiration). "
        "Find its aridity index (P ÷ PET) and classify its climate with these bounds: hyperarid below 0.05, arid 0.05 to 0.20, semi-arid 0.20 to 0.50, dry subhumid 0.50 to 0.65, humid above 0.65.",
        ["The aridity index compares water supply with atmospheric demand: aridity index = annual precipitation ÷ annual potential evapotranspiration, both in millimetres per year so the units cancel.",
         f"Substitute: {Pw} ÷ {fnum(PETw)} = {aiw:.2f}.",
         f"Compare with the bounds: {aiw:.2f} is above 0.20 and below 0.50, so Station X is semi-arid.",
         f"A value below 1 means the air could evaporate more water than falls, so on average there is a water deficit; at {aiw:.2f} Station X supplies about {aiw * 100:.0f}% of the demand.",
         "In a semi-arid region, expect streams that are intermittent or ephemeral, fans and shallow dry lake beds, and little groundwater to sustain flow."],
        cite_terms=["aridity index", "semi-arid", "potential evapotranspiration"],
        computed={"kind": "arid_index", "inputs": {"P": Pw, "PET": PETw}, "answer": aiw}))

    V6, C6, Y6 = 1_200_000, 250, 40
    S6 = arid_salt_tonnes(V6, C6, Y6)
    ex.facts["salt_example_t"] = S6
    ex.worked_examples.append(worked_example(
        "How a salt flat gets its salt",
        f"A small stream carries {fnum(V6)} m³ of water a year into a closed basin with no outlet. The water holds {C6} mg/L of dissolved salts. "
        f"All of the water evaporates and all of the salt stays. How many tonnes of salt arrive in {Y6} years? (1 mg/L = 1 g/m³ and 1 tonne = 1,000,000 g.)",
        [f"Convert the concentration: {C6} mg/L is {C6} g per m³ of water.",
         f"Salt per year = {fnum(V6)} m³ × {C6} g/m³ = {fnum(V6 * C6)} g, which is {V6 * C6 / 1e6:,.0f} tonnes per year.",
         f"Over {Y6} years the total is {V6 * C6 / 1e6:,.0f} × {Y6} = {fnum(S6)} tonnes.",
         "Because the basin has no outlet, the water leaves only as vapor and the dissolved salts have nowhere to go, so they stay and crystallize.",
         "This is how playas gain evaporite crusts: evaporation exceeding water input concentrates the salts left behind."],
        cite_terms=["playa", "evaporite", "endorheic", "evaporation"],
        computed={"kind": "arid_salt_tonnes", "inputs": {"volume_m3_per_yr": V6, "conc_mg_per_l": C6, "years": Y6}, "answer": S6}))

    bounds_text = "hyperarid below 0.05, arid 0.05 to 0.20, semi-arid 0.20 to 0.50, dry subhumid 0.50 to 0.65, humid above 0.65"

    # 1 compute AI
    P1, E1 = 450, 1500
    a1 = arid_index(P1, E1)
    ex.checkpoints.append(_nc(
        f"{SLUG}-calc-1", "Aridity index",
        f"A station receives {P1} mm of precipitation a year and has a potential evapotranspiration (PET) of {fnum(E1)} mm a year. "
        "Using aridity index = precipitation ÷ PET, what is its aridity index?",
        a1, [(E1 / P1, "Inverted the ratio: the index is precipitation divided by PET, so a value below 1 means PET exceeds precipitation."),
             ((E1 - P1) / E1, "Calculated the water deficit as a share of PET instead of the ratio P ÷ PET."),
             (P1 / (P1 + E1), "Divided by the sum of precipitation and PET; the denominator is PET alone.")],
        lambda v: f"{v:.2f}", f"{P1} ÷ {fnum(E1)} = {a1:.2f}.",
        "application", rng, computed={"kind": "arid_index", "inputs": {"P": P1, "PET": E1}, "answer": a1},
        cite_terms=["aridity index", "potential evapotranspiration"]))

    # 2 classify
    P2, E2 = 120, 1800
    c2 = arid_class_code(P2, E2)
    ai2 = arid_index(P2, E2)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-2", "Classify the climate",
        f"A station has an annual precipitation of {P2} mm and an annual potential evapotranspiration of {fnum(E2)} mm. Using aridity index = precipitation ÷ PET and the classes {bounds_text}, "
        "which class is this station?",
        f"{CLASS_NAMES[c2]} (index 0.05 to 0.20)",
        [("Hyperarid (index below 0.05)", f"Hyperarid needs an index below 0.05; this station's index of {ai2:.2f} is above that."),
         ("Semi-arid (index 0.20 to 0.50)", f"Semi-arid needs an index of 0.20 to 0.50; {ai2:.2f} is below 0.20."),
         ("Humid (index above 0.65)", "Inverted the ratio (PET ÷ precipitation = 15) and read a big number as wet; for this index, larger means wetter, and this value is small.")],
        f"Index = {P2} ÷ {fnum(E2)} = {ai2:.3f}, which lies between 0.05 and 0.20: arid.",
        "application", rng, computed={"kind": "arid_class_code", "inputs": {"P": P2, "PET": E2}, "answer": c2},
        cite_terms=["arid", "aridity index"]))

    # 3 driest by index (not least rain)
    st = [("A", 420, 1600), ("B", 190, 1250), ("C", 900, 1000), ("D", 140, 250)]
    ai = {n: arid_index(P, E) for n, P, E in st}
    key = min(ai, key=ai.get)
    ordered = sorted(ai.values())
    if ordered[1] - ordered[0] < 0.03:
        raise Refuse("two stations nearly tie on aridity index")
    lines = "; ".join(f"Station {n}: P = {P} mm, PET = {fnum(E)} mm" for n, P, E in st)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-3", "Which is driest?",
        f"Four stations have these annual values. {lines}. Using aridity index = precipitation ÷ PET, which station has the most arid climate?",
        f"Station {key}, with an index of {ai[key]:.2f}",
        [("Station D, because it has the least precipitation", f"Station D has the least precipitation, but its PET is also low, so its index ({ai['D']:.2f}) is higher; aridity compares supply with demand."),
         ("Station A, because it has the highest PET", f"A high PET alone does not decide it; Station A's index ({ai['A']:.2f}) is higher than B's because it also receives more rain."),
         ("Station C, because it has the highest index", "The index rises as the climate gets wetter, so the highest value is the wettest station, not the driest.")],
        "Compute each index: " + ", ".join(f"{n} = {ai[n]:.2f}" for n in ai) + f". The smallest index is Station {key}.",
        "transfer", rng, computed={"kind": "arid_index", "inputs": {"P": dict((n, P) for n, P, E in st)[key], "PET": dict((n, E) for n, P, E in st)[key]}, "answer": ai[key]},
        cite_terms=["aridity index", "arid"]))

    # 4 stream type scenario
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-4", "Name the stream",
        "A channel in a semiarid region carries water for about five months each spring and early summer, when a seasonally high water table lies above the stream bed. "
        "For the rest of the year the bed is dry. Which type of stream is it?",
        "An intermittent stream",
        [("A perennial stream", "A perennial stream flows all year; this one is dry for about seven months."),
         ("An ephemeral stream", "An ephemeral stream flows only for hours to days after individual storms or melt events, not for a whole season."),
         ("A braided stream", "Braided describes a channel pattern, not how often the stream flows.")],
        "Seasonal flow tied to a high water table is the mark of an intermittent stream; a perennial stream flows all year and an ephemeral stream flows only briefly after a rain or melt event.",
        "application", rng, computed={"kind": "table:stream_regime", "rule": "seasonal_flow_with_high_water_table", "answer": "intermittent"},
        cite_terms=["intermittent", "ephemeral", "perennial"]))

    # 5 match alluvial fan
    idx = {r["term"]: i for i, r in enumerate(TERMS)}
    ex.checkpoints.append(match_item(f"{SLUG}-calc-5", "Name the landform", TERMS, idx["Alluvial fan"], rng,
                                     cite_terms=["alluvial fan"]))

    # 6 salt load
    V6b, C6b, Y6b = 2_500_000, 400, 30
    a6 = arid_salt_tonnes(V6b, C6b, Y6b)
    ex.checkpoints.append(_nc(
        f"{SLUG}-calc-6", "Salt on the playa",
        f"A stream brings {fnum(V6b)} m³ of water a year into a closed basin, with {C6b} mg/L of dissolved salts. All of the water evaporates and all of the salt stays on the playa. "
        f"How many tonnes of salt accumulate in {Y6b} years? (1 mg/L = 1 g/m³; 1 tonne = 1,000,000 g.)",
        a6, [(arid_salt_tonnes(V6b, C6b, 1), "Gave one year's salt; the question asks for the whole period."),
             (a6 * 1000, "Slipped by a factor of 1,000 converting grams to tonnes (1 tonne is 1,000,000 g, not 1,000 g)."),
             (a6 / 1000, "Converted grams to tonnes and then divided by 1,000 again.")],
        lambda v: f"{fnum(v)} tonnes", f"{fnum(V6b)} m³ × {C6b} g/m³ = {fnum(V6b * C6b)} g per year = {V6b * C6b / 1e6:,.0f} tonnes per year; × {Y6b} years = {fnum(a6)} tonnes.",
        "application", rng, computed={"kind": "arid_salt_tonnes", "inputs": {"volume_m3_per_yr": V6b, "conc_mg_per_l": C6b, "years": Y6b}, "answer": a6},
        cite_terms=["evaporite", "playa", "evaporation"]))

    # 7 sediment trend down a fan
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-7", "Down the fan",
        "A geologist walks from the mouth of a mountain canyon across an alluvial fan and its merged bajada to the center of a closed desert basin. "
        "Which change in the surface does she most likely observe?",
        "The slope flattens and the sediment gets finer, ending in clay and salt crust on the playa",
        [("The slope steepens and the sediment gets coarser toward the basin center", "Reversed: the steepest, coarsest deposits are at the fan apex by the canyon mouth, where the flow loses energy first."),
         ("The slope stays the same but the sediment gets coarser", "Fan surfaces flatten away from the apex, and a spreading, slowing flow can carry only finer material."),
         ("The sediment stays the same and the surface becomes steeper", "Both slope and grain size change downslope on a fan.")],
        "Water spreads out and slows where the channel leaves the mountains, dropping gravel first near the apex; finer sand, silt and clay travel farther, and salts remain where the last water evaporates on the playa.",
        "transfer", rng, computed={"kind": "table:rule", "rule": "fan_grain_size_decreases_downslope", "answer": "flatter_and_finer"},
        cite_terms=["alluvial fan", "playa", "sediment"]))
    return ex
