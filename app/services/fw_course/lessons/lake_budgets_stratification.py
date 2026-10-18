"""fw-lake-budgets-stratification: lake water budgets, closed-basin lakes and thermal stratification.

Scope 3.h.ii (lake water budgets: inflow and outflow) and 3.h.iii (physical and chemical properties and
stratification, e.g. seasonal turnover).
Sources in the event's source map: Wikipedia "Lake stratification" (id 1007: stratified lakes show an epilimnion at the
top, a thermocline (metalimnion) in the middle and a colder hypolimnion at the bottom), "Dimictic lake" (1008: mixing
occurs in spring and autumn when the lake is isothermal near 4 C, the temperature of maximum density; in winter
inverse stratification, 0 C below the ice rising to near 4 C at the base), "Thermocline" (949), USGS "Lakes and
reservoirs" (963) and "Water balance" (1005: inflows = outflows + change in storage); Great Salt Lake (1099) as a
terminal lake. The statements that cold water holds more dissolved oxygen and that decomposition in the isolated
bottom water of a stratified lake can use up its oxygen are standard limnology and are flagged for human review.
Conventions pinned in stems: level change = net stream volume / lake area + (precipitation depth - evaporation depth);
thermocline depth = midpoint of the interval between adjacent readings with the largest temperature drop per metre.
All lake numbers are invented teaching values. Water density comes from derive.water_density_kgm3.
"""
from __future__ import annotations

from matplotlib.patches import FancyArrowPatch, Rectangle

from app.services.fw_course import derive as D
from app.services.fw_course.common import (
    C_BROWN, C_GREEN, C_INK, C_ORANGE, C_PURPLE, C_RED, C_ROCK, C_WATER, C_WATER_LIGHT,
    BuildCtx, LessonExtras, Refuse, checkpoint, fnum, match_item, numeric_choices, worked_example,
)
from app.services.fw_course.derive import derive

SLUG = "fw-lake-budgets-stratification"


# ----------------------------------------------------------------------------- local formulas
@derive("lakebud_equilibrium_area")
def lakebud_equilibrium_area(inflow_m3: float, evap_m: float, precip_m: float) -> float:
    """Area (m^2) at which a lake with no outlet stops changing: inflow = (evaporation - precipitation) x area."""
    net_loss = evap_m - precip_m
    if net_loss <= 0:
        raise Refuse("evaporation must exceed precipitation for a terminal lake to settle")
    return inflow_m3 / net_loss


@derive("lakebud_volume_change")
def lakebud_volume_change(inflow: float, outflow: float, precip: float, evap: float, area: float) -> float:
    """Change in lake volume (m^3) = net stream volume + (precipitation - evaporation depth) x area."""
    return (inflow - outflow) + (precip - evap) * area


@derive("lakebud_densest_temp")
def lakebud_densest_temp(temps: list) -> float:
    """Temperature (C) of the densest sample among pure-water samples at the given temperatures."""
    dens = [(D.water_density_kgm3(t), t) for t in temps]
    dens.sort(reverse=True)
    if dens[0][0] - dens[1][0] < 1e-4:
        raise Refuse("two samples are nearly equally dense")
    return dens[0][1]


def thermocline_checked(depths: list, temps: list) -> float:
    """derive.thermocline_depth, refusing profiles whose two steepest intervals tie."""
    slopes = sorted(((temps[i] - temps[i + 1]) / (depths[i + 1] - depths[i]) for i in range(len(depths) - 1)), reverse=True)
    if slopes[0] - slopes[1] < 0.2:
        raise Refuse("two intervals have nearly the same temperature drop per metre")
    return D.thermocline_depth(depths, temps)


TERMS = [
    {"term": "Epilimnion", "group": "layer",
     "desc": "The warm, wind-mixed surface layer of a stratified lake."},
    {"term": "Thermocline (metalimnion)", "group": "layer",
     "desc": "The middle layer of a stratified lake, where temperature changes fastest with depth."},
    {"term": "Hypolimnion", "group": "layer",
     "desc": "The cold, dense bottom layer of a stratified lake, lying below the thermocline."},
    {"term": "Turnover", "group": "mixing",
     "desc": "The seasonal mixing of a lake from top to bottom when surface and deep water reach nearly the same density."},
    {"term": "Dimictic lake", "group": "mixing",
     "desc": "A lake that mixes from top to bottom twice a year, in spring and autumn, and is stratified in summer and under winter ice."},
    {"term": "Terminal lake", "group": "budget",
     "desc": "A lake in a closed basin with no outlet, whose water leaves only by evaporation or seepage."},
]

DEPTHS = [0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20]
PROFILES = {
    "Summer": [24, 24, 23.8, 23.4, 22.0, 16.0, 11.5, 9.0, 7.5, 6.5, 6.0],
    "Autumn (mixing)": [11, 11, 11, 10.9, 10.8, 10.5, 10.2, 10.0, 9.8, 9.7, 9.6],
    "Winter (under ice)": [0.2, 1.0, 1.6, 2.1, 2.5, 2.9, 3.2, 3.5, 3.7, 3.8, 3.9],
    "Spring (mixing)": [5.2, 4.9, 4.6, 4.4, 4.3, 4.2, 4.2, 4.1, 4.1, 4.1, 4.0],
}


def _nc(*args, **kw):
    answer, wrong = args[3], args[4]
    vals = [answer] + [w[0] for w in wrong]
    for i in range(len(vals)):
        for j in range(i + 1, len(vals)):
            a, b = vals[i], vals[j]
            if abs(a - b) <= 0.04 * max(abs(a), abs(b), 1e-12) or abs(a - b) < 0.05:
                raise Refuse(f"{args[0]}: choices {a} and {b} are too close")
    return numeric_choices(*args, **kw)


# ----------------------------------------------------------------------------- figures
def _profiles(figs, t_summer) -> None:
    fig, ax = figs.new(8, 6)
    styles = {"Summer": (C_RED, "o", "-"), "Autumn (mixing)": (C_ORANGE, "s", "--"),
              "Winter (under ice)": (C_WATER, "^", "-."), "Spring (mixing)": (C_GREEN, "D", ":")}
    for name, temps in PROFILES.items():
        c, m, ls = styles[name]
        ax.plot(temps, DEPTHS, color=c, marker=m, ls=ls, lw=2, ms=6, label=name)
    ax.set_ylim(21, -0.5)
    ax.set_xlim(-0.5, 29)
    ax.axhline(t_summer, color=C_INK, lw=1.2, ls=(0, (6, 3)))
    ax.text(28.7, t_summer + 0.35, f"thermocline: {t_summer:g} m", ha="right", va="top", fontsize=9.5, weight="bold")
    ax.text(28.7, 3, "epilimnion\n(warm, mixed)", ha="right", va="center", fontsize=9.5, color=C_RED)
    ax.text(28.7, 16, "hypolimnion\n(cold, still)", ha="right", va="center", fontsize=9.5, color=C_PURPLE)
    ax.set_xlabel("Water temperature (°C)")
    ax.set_ylabel("Depth (m)")
    ax.grid(color="#e4e4e4")
    ax.set_axisbelow(True)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=2, fontsize=9.5, frameon=False)
    ax.set_title("Temperature-depth profiles of a dimictic lake")
    figs.save(fig, "profiles",
              alt=f"Line graph of water temperature against depth for four seasons in one lake: a warm summer surface falling steeply near {t_summer:g} metres, near-uniform autumn and spring profiles, and a winter profile that is coldest at the top and warms to about 4 degrees at the bottom.",
              label="Temperature profiles through the year",
              note="Summer and winter are stratified (layers), spring and autumn are nearly the same temperature at every depth, which lets wind mix the whole lake.",
              generator="fw_course.lessons.lake_budgets_stratification._profiles")


def _budget_bars(figs, inflow, outflow, precip_vol, evap_vol, dV, dH, area) -> None:
    fig, ax = figs.new(8, 6)
    labels = ["Stream\ninflow", "Rain on\nlake", "Stream\noutflow", "Evaporation", "Net change\nin volume"]
    vals = [inflow, precip_vol, -outflow, -evap_vol, dV]
    cols = [C_WATER, C_WATER_LIGHT, C_ORANGE, "#f2b07a", C_GREEN]
    bars = ax.bar(labels, [v / 1e6 for v in vals], color=cols, edgecolor=C_INK, width=0.62)
    for b, v in zip(bars, vals):
        y = v / 1e6
        ax.text(b.get_x() + b.get_width() / 2, y + (0.5 if y >= 0 else -0.5), f"{y:+.1f}", ha="center",
                va="bottom" if y >= 0 else "top", fontsize=10.5, weight="bold")
    ax.axhline(0, color=C_INK, lw=1)
    ax.set_ylabel("Million m³ per year")
    ax.set_ylim(-13, 15)
    ax.text(0.98, 0.97, f"Lake area {area / 1e6:.1f} km²\nlevel change = {dV:,.0f} m³ ÷ {area:,.0f} m² = {dH:+.2f} m",
            transform=ax.transAxes, ha="right", va="top", fontsize=9.5,
            bbox=dict(boxstyle="round,pad=0.4", fc="#fff8e1", ec=C_INK))
    ax.set_title("One lake's yearly water budget, in volumes")
    figs.save(fig, "budget",
              alt=f"Bar chart of a lake's yearly water budget in million cubic metres: stream inflow and rain on the lake as gains, stream outflow and evaporation as losses, and a net gain of {dV / 1e6:.1f} million cubic metres that raises the level {dH:.2f} metres.",
              label="A lake's yearly water budget",
              note="Gains minus losses is the change in volume; dividing by the lake's surface area turns it into a change in water level.",
              generator="fw_course.lessons.lake_budgets_stratification._budget_bars")


def _layers(figs) -> None:
    fig, (a1, a2) = figs.new(8, 6, nrows=1, ncols=2)
    for ax in (a1, a2):
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 12)
        ax.axis("off")
    # summer
    a1.add_patch(Rectangle((1, 6.5), 8, 4.0, fc="#f4b183", ec=C_INK))
    a1.add_patch(Rectangle((1, 4.2), 8, 2.3, fc="#c9c2d6", ec=C_INK))
    a1.add_patch(Rectangle((1, 1.0), 8, 3.2, fc="#2e75b6", ec=C_INK))
    a1.text(5, 8.5, "EPILIMNION\nwarm, mixed by wind\n(about 24 °C)", ha="center", va="center", fontsize=9.5, weight="bold")
    a1.text(5, 5.35, "THERMOCLINE\nsteep drop", ha="center", va="center", fontsize=9.5, weight="bold")
    a1.text(5, 2.6, "HYPOLIMNION\ncold, still (about 6 °C)", ha="center", va="center", fontsize=9.5, weight="bold", color="white")
    a1.add_patch(FancyArrowPatch((0.2, 11.6), (3.2, 11.6), arrowstyle="-|>", mutation_scale=16, lw=2, color=C_INK))
    a1.text(3.6, 11.6, "wind", va="center", fontsize=9.5)
    a1.set_title("Summer: stratified", fontsize=11)
    # winter
    a2.add_patch(Rectangle((1, 10.5), 8, 0.7, fc="#e8f4fb", ec=C_INK))
    a2.add_patch(Rectangle((1, 7.2), 8, 3.3, fc="#9dc3e6", ec=C_INK))
    a2.add_patch(Rectangle((1, 4.0), 8, 3.2, fc="#5b9bd5", ec=C_INK))
    a2.add_patch(Rectangle((1, 1.0), 8, 3.0, fc="#2e75b6", ec=C_INK))
    a2.text(5, 11.55, "ice", ha="center", va="center", fontsize=9.5, weight="bold")
    a2.text(5, 8.85, "about 0 °C\n(lightest water)", ha="center", va="center", fontsize=9.5, weight="bold")
    a2.text(5, 5.6, "warming with depth", ha="center", va="center", fontsize=9.5, weight="bold", color="white")
    a2.text(5, 2.5, "about 4 °C\n(densest water)", ha="center", va="center", fontsize=9.5, weight="bold", color="white")
    a2.set_title("Winter: inverse", fontsize=11)
    fig.suptitle("Layers of a dimictic lake", fontsize=12, weight="bold")
    fig.tight_layout()
    figs.save(fig, "layers",
              alt="Two side-by-side lake cross-sections: in summer a warm wind-mixed epilimnion over a thermocline over a cold hypolimnion, and in winter an ice cover over water that is about zero degrees at the top and warms to about four degrees at the bottom.",
              label="Summer and winter layering",
              note="Layers form because water of different temperatures has different density; in a dimictic lake the layering reverses between summer and winter.",
              generator="fw_course.lessons.lake_budgets_stratification._layers")


# ----------------------------------------------------------------------------- build
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The profile graph shows how temperature changes with depth through the seasons; the budget chart shows a lake's gains and losses; the layer sketch names the zones.")

    # ---- worked example 1: a lake budget
    inflow, outflow, P, E, area = 12_000_000, 9_500_000, 0.80, 1.10, 5_000_000
    dH = D.lake_level_change(inflow, outflow, P, E, area)
    dV = lakebud_volume_change(inflow, outflow, P, E, area)
    pv, evv = P * area, E * area
    ts = thermocline_checked(DEPTHS, PROFILES["Summer"])
    ex.facts = {"inflow": inflow, "outflow": outflow, "precip_m": P, "evap_m": E, "area": area, "dH": dH, "dV": dV,
                "summer_thermocline_m": ts}
    _profiles(ctx.figs, ts)
    _budget_bars(ctx.figs, inflow, outflow, pv, evv, dV, dH, area)
    _layers(ctx.figs)

    ex.worked_examples.append(worked_example(
        "Balance a lake for a year",
        f"A lake has a surface area of {fnum(area)} m². In one year streams bring in {fnum(inflow)} m³ and the outlet carries away {fnum(outflow)} m³. "
        f"Rain adds a depth of {P:.2f} m over the lake and evaporation removes a depth of {E:.2f} m. By how much did the lake level change?",
        [f"Streams first: net stream volume = {fnum(inflow)} - {fnum(outflow)} = {fnum(inflow - outflow)} m³ gained.",
         f"Rain and evaporation are depths, so turn them into volumes with the lake area: rain = {P:.2f} × {fnum(area)} = {fnum(pv)} m³ gained, evaporation = {E:.2f} × {fnum(area)} = {fnum(evv)} m³ lost.",
         f"Add all gains and losses: {fnum(inflow - outflow)} + {fnum(pv)} - {fnum(evv)} = {fnum(dV)} m³, so the volume rose by {fnum(dV)} m³.",
         f"Convert volume to level by dividing by the surface area: {fnum(dV)} ÷ {fnum(area)} = {dH:.2f} m.",
         f"The lake level rose {dH:.2f} m, even though evaporation ({E:.2f} m) beat rainfall ({P:.2f} m) on the lake surface, because streams brought in more than left."],
        cite_terms=["lake water budget", "inflow", "outflow", "evaporation"],
        computed={"kind": "lake_level_change", "inputs": {"inflow": inflow, "outflow": outflow, "precip": P, "evap": E, "area": area}, "answer": dH}))

    slopes = [(DEPTHS[i], DEPTHS[i + 1], (PROFILES["Summer"][i] - PROFILES["Summer"][i + 1]) / (DEPTHS[i + 1] - DEPTHS[i])) for i in range(len(DEPTHS) - 1)]
    top = max(slopes, key=lambda s: s[2])
    ex.worked_examples.append(worked_example(
        "Find the thermocline",
        "Summer temperatures were measured every 2 m from the surface to 20 m: "
        + ", ".join(f"{d} m: {t:g} °C" for d, t in zip(DEPTHS, PROFILES["Summer"]))
        + ". Where is the thermocline? (Take it as the midpoint of the interval with the largest temperature drop per metre.)",
        ["For each 2 m interval, subtract the lower temperature from the upper one and divide by 2 m to get the drop per metre.",
         "The drops per metre, from the top interval down, are " + ", ".join(f"{s[2]:.2f}" for s in slopes) + " °C per metre.",
         f"The largest value is {top[2]:.2f} °C per metre, in the interval from {top[0]} m to {top[1]} m, where the temperature falls from {PROFILES['Summer'][DEPTHS.index(top[0])]:g} °C to {PROFILES['Summer'][DEPTHS.index(top[1])]:g} °C.",
         f"The midpoint of that interval is ({top[0]} + {top[1]}) ÷ 2 = {ts:g} m, so the thermocline is at about {ts:g} m.",
         "Above it lies the warm, wind-mixed epilimnion; below it lies the cold hypolimnion, which the wind cannot reach."],
        cite_terms=["thermocline", "epilimnion", "hypolimnion", "stratification"],
        computed={"kind": "thermocline_depth", "inputs": {"depths": DEPTHS, "temps": PROFILES["Summer"]}, "answer": ts}))

    # ---- checkpoints
    # 1 level change
    i1, o1, p1, e1, a_1 = 3_000_000, 2_200_000, 1.0, 0.6, 4_000_000
    a1 = D.lake_level_change(i1, o1, p1, e1, a_1)
    ex.checkpoints.append(_nc(
        f"{SLUG}-calc-1", "Change in lake level",
        f"A lake has an area of {fnum(a_1)} m². In a year, streams bring in {fnum(i1)} m³ and the outlet removes {fnum(o1)} m³. Precipitation on the lake is {p1:.1f} m deep and evaporation is {e1:.1f} m deep. "
        "Use level change = (stream inflow - stream outflow) ÷ lake area + (precipitation depth - evaporation depth). What is the change in lake level?",
        a1, [((i1 - o1) / a_1, "Left out the precipitation and evaporation depths; rain and evaporation over the lake surface count too."),
             ((i1 - o1) / a_1 - (p1 - e1), "Reversed the climate term: evaporation is a loss, so it is subtracted from precipitation, not the other way round."),
             (i1 / a_1 + (p1 - e1), "Forgot the outflow; water leaving through the outlet must be subtracted.")],
        lambda v: f"{v:+.2f} m", f"Streams: ({fnum(i1)} - {fnum(o1)}) ÷ {fnum(a_1)} = {(i1 - o1) / a_1:.2f} m. Climate: {p1:.1f} - {e1:.1f} = {p1 - e1:.1f} m. Total = {a1:+.2f} m.",
        "application", rng, computed={"kind": "lake_level_change", "inputs": {"inflow": i1, "outflow": o1, "precip": p1, "evap": e1, "area": a_1}, "answer": a1},
        cite_terms=["lake water budget", "inflow", "outflow"]))

    # 2 terminal lake area
    i2, e2, p2 = 30_000_000, 1.5, 0.3
    a2 = lakebud_equilibrium_area(i2, e2, p2) / 1e6
    ex.checkpoints.append(_nc(
        f"{SLUG}-calc-2", "A lake with no outlet",
        f"A closed-basin lake has no outlet. Streams bring in {fnum(i2)} m³ a year, evaporation removes {e2} m of depth a year and precipitation adds {p2} m. "
        "The lake stops changing size when the yearly stream inflow equals (evaporation depth - precipitation depth) × lake area. What lake area (in km²) makes the lake stable? (1 km² = 1,000,000 m².)",
        a2, [(i2 / e2 / 1e6, "Ignored the rain that falls on the lake; the net loss is evaporation minus precipitation."),
             (i2 / (e2 + p2) / 1e6, "Added precipitation to evaporation; rain on the lake offsets evaporation, so it is subtracted."),
             (i2 / p2 / 1e6, "Divided by the precipitation alone instead of the net loss of evaporation minus precipitation.")],
        lambda v: f"{fnum(v, 1)} km²", f"Net loss = {e2} - {p2} = {e2 - p2:.1f} m a year. Area = {fnum(i2)} ÷ {e2 - p2:.1f} = {fnum(a2 * 1e6)} m² = {a2:.1f} km². A larger lake would lose more by evaporation than it gains and shrink; a smaller one would grow.",
        "application", rng, computed={"kind": "lakebud_equilibrium_area", "inputs": {"inflow_m3": i2, "evap_m": e2, "precip_m": p2}, "answer": a2 * 1e6},
        cite_terms=["closed basin", "terminal lake", "evaporation"]))

    # 3 thermocline depth
    d3 = [0, 2, 4, 6, 8, 10, 12, 14, 16]
    t3 = [21, 21, 20.8, 19.5, 13, 10, 9, 8.5, 8]
    a3 = thermocline_checked(d3, t3)
    ex.checkpoints.append(_nc(
        f"{SLUG}-calc-3", "Locate the thermocline",
        "Water temperature in a lake in August is measured every 2 m. "
        + ", ".join(f"{d} m: {t:g} °C" for d, t in zip(d3, t3))
        + ". Take the thermocline depth as the midpoint of the interval, between two adjacent readings, with the largest temperature drop per metre. At what depth is the thermocline?",
        a3, [(4, "Picked the depth where the temperature first starts to fall; the thermocline is where it falls fastest, not where it first changes."),
             (6, "Gave the top of the steepest interval instead of its midpoint."),
             (16, "Gave the bottom reading; the thermocline is a layer part-way down, not the lake floor.")],
        lambda v: f"{v:g} m", f"The drop per metre is largest from 6 m to 8 m ({t3[3]:g} to {t3[4]:g} °C = {(t3[3] - t3[4]) / 2:.2f} °C per metre). The midpoint is {a3:g} m.",
        "application", rng, computed={"kind": "thermocline_depth", "inputs": {"depths": d3, "temps": t3}, "answer": a3},
        cite_terms=["thermocline", "stratification"]))

    # 4 identify the season by profile
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-4", "Read the profile",
        "In January a lake is covered by ice. Temperatures measured just below the ice are: 0 m: 0.3 °C, 3 m: 1.4 °C, 6 m: 2.6 °C, 9 m: 3.6 °C. Which description fits the lake?",
        "Winter (inverse) stratification: colder, lighter water lies above warmer, denser water",
        [("Summer stratification: a warm epilimnion lies above a cold hypolimnion", "In summer the surface is the warmest layer; here the surface is the coldest water, so the layering is reversed."),
         ("Spring turnover: the whole lake is mixing at the same temperature", "A mixing lake has nearly the same temperature at every depth; these readings change by more than 3 °C from top to bottom."),
         ("Fall turnover: the whole lake is mixing and the surface is cooling", "The lake is ice-covered and strongly layered, so it is not mixing.")],
        "Under ice the water at the surface is near 0 °C and it warms with depth toward the 4 °C of maximum density, so the cold water floats on the warmer water: inverse stratification.",
        "transfer", rng, computed={"kind": "table:season_from_profile", "profile": "surface_coldest_ice_covered", "answer": "winter_inverse"},
        cite_terms=["dimictic", "inverse stratification", "stratification"]))

    # 5 densest sample
    temps5 = [1, 4, 9, 18]
    a5 = lakebud_densest_temp(temps5)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-5", "Densest water",
        "Four samples of pure fresh water at normal atmospheric pressure are at 1 °C, 4 °C, 9 °C and 18 °C. Which sample has the greatest density (the most mass in each litre)?",
        f"The {a5:g} °C sample",
        [("The 1 °C sample", "Density does not keep rising as water cools; below about 4 °C fresh water becomes less dense as it approaches freezing."),
         ("The 9 °C sample", "Water at 9 °C is slightly less dense than water at 4 °C."),
         ("The 18 °C sample", "Warmer water expands, so the 18 °C sample is less dense than the cooler ones.")],
        "Fresh water is densest at about 4 °C: " + ", ".join(f"{t} °C = {D.water_density_kgm3(t):.1f} kg/m³" for t in temps5) + " (approximate values).",
        "application", rng, computed={"kind": "lakebud_densest_temp", "inputs": {"temps": temps5}, "answer": float(a5)},
        cite_terms=["water density", "maximum density", "4 °C"]))

    # 6 dissolved oxygen
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-6", "Oxygen at the bottom",
        "In late summer a stratified lake has 9 mg/L of dissolved oxygen above the thermocline but only 0.5 mg/L in the water near the bottom. Which explanation best fits?",
        "The thermocline blocks mixing, so oxygen that decomposers use up at the bottom is not replaced",
        [("Cold water cannot hold dissolved oxygen, so deep water is always empty", "Cold water holds MORE dissolved oxygen than warm water; the bottom water is low because it is cut off, not because it is cold."),
         ("Oxygen is made mainly by plants growing in the dark deep water", "Photosynthesis happens in the lit surface layer, not in the dark bottom water."),
         ("Wind mixes surface oxygen all the way down, where it escapes to the air", "In summer the thermocline blocks wind mixing, which is exactly why the bottom water goes low in oxygen.")],
        "A strong density difference at the thermocline blocks mixing, so the hypolimnion gets no fresh oxygen from the air while decomposition of sinking material keeps using it up.",
        "transfer", rng, computed={"kind": "table:rule", "rule": "stratification_isolates_hypolimnion", "answer": "isolated_bottom_water"},
        cite_terms=["dissolved oxygen", "hypolimnion", "stratification"]))

    # 7 vocabulary
    idx = {r["term"]: i for i, r in enumerate(TERMS)}
    ex.checkpoints.append(match_item(f"{SLUG}-calc-7", "Name the term", TERMS, idx["Dimictic lake"], rng,
                                     cite_terms=["dimictic", "turnover"]))
    ex.teaching.append({
        "type": "property_cards", "heading": 'Terminal lakes', "body": "A term the practice questions rely on.",
        "cards": [{"name": 'Terminal lake', "cue": 'A lake with no outlet to the sea', "detail": 'Lakes in endorheic (closed or terminal) basins do not flow into an ocean or sea, so they are called terminal lakes; water leaves them mainly by evaporation.'}],
        "cite_terms": ['terminal', 'endorheic']})
    return ex
