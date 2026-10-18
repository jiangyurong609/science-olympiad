"""fw-precipitation-climatic-controls: rainfall, snowfall, seasonality and the topographic/geographic controls.

Scope 3.b.i (precipitation and atmospheric inputs: rainfall, snowfall, seasonality, intensity) and 3.b.ii
(orographic lift and rain shadow, continentality, lake effect, elevation).
Sources in the event's source map: Wikipedia "Orographic lift" (id 1000: air forced upward over rising terrain
cools adiabatically, can reach 100 percent humidity, form cloud and precipitation), "Rain shadow" (999: moist air
driven upslope expands, cools and precipitates; descending leeward air is compressed and heated; the Tibetan
Plateau, Atlas Mountains and Cantabrian Mountains are examples), "Continental climate" (1011: precipitation tends
to be moderate and concentrated mostly in the warmer months) and "Lake-effect snow" (1012: cold air crosses
long stretches of warmer lake water, picks up vapor, and snow falls on the leeward (downwind) shores).
The cooling and warming rates (6 and 10 degrees C per 1,000 m) are SIMPLIFIED classroom values, stated as
assumptions in every stem that uses them; they stand in for the moist and dry adiabatic lapse rates.
All stations, monthly values and towns are invented teaching data.
"""
from __future__ import annotations

from matplotlib.patches import Ellipse, FancyArrowPatch, Polygon

from app.services.fw_course import derive as D
from app.services.fw_course.common import (
    C_BROWN, C_GREEN, C_INK, C_ORANGE, C_ROCK, C_ROCK_LIGHT, C_WATER, C_WATER_LIGHT, C_PURPLE,
    BuildCtx, LessonExtras, Refuse, checkpoint, fnum, match_item, numeric_choices, worked_example,
)
from app.services.fw_course.derive import derive

SLUG = "fw-precipitation-climatic-controls"

COOL, WARM = 6, 10        # simplified degrees C per 1,000 m, stated in every stem that uses them


# ----------------------------------------------------------------------------- local formulas
@derive("precip_crest_temp")
def precip_crest_temp(T0: float, z0: float, z_crest: float, cool_per_km: float) -> float:
    """Temperature at the crest of air that rises from elevation z0 (m) at T0 (C) and cools cool_per_km per 1,000 m."""
    return T0 - cool_per_km * (z_crest - z0) / 1000.0


@derive("precip_lee_temp")
def precip_lee_temp(T0: float, z0: float, z_crest: float, z_end: float, cool_per_km: float,
                    warm_per_km: float) -> float:
    """Temperature after rising to the crest (cooling) and sinking to z_end (warming)."""
    t_crest = precip_crest_temp(T0, z0, z_crest, cool_per_km)
    return t_crest + warm_per_km * (z_crest - z_end) / 1000.0


@derive("precip_pct_of")
def precip_pct_of(part: float, whole: float) -> float:
    return part / whole * 100.0


@derive("precip_downwind_bearing")
def precip_downwind_bearing(wind_from_deg: float) -> float:
    """Compass bearing toward which the wind blows (the downwind direction)."""
    return (wind_from_deg + 180.0) % 360.0


COMPASS = {0: "north", 45: "northeast", 90: "east", 135: "southeast", 180: "south", 225: "southwest",
           270: "west", 315: "northwest"}


TERMS = [
    {"term": "Orographic lift", "group": "mountain",
     "desc": "Air forced upward as it moves over rising terrain, which cools it, can condense its vapor and can produce precipitation."},
    {"term": "Rain shadow", "group": "mountain",
     "desc": "An area of much lower precipitation on the side of a mountain range facing away from the prevailing wind."},
    {"term": "Windward side", "group": "mountain",
     "desc": "The side of a mountain range that faces the prevailing wind, where rising air often brings the most precipitation."},
    {"term": "Continentality", "group": "climate",
     "desc": "A measure of how continental a place's climate is: large seasonal temperature swings and moderate precipitation that falls mostly in the warmer months."},
    {"term": "Lake-effect snow", "group": "climate",
     "desc": "Snow made when cold air crosses a wide stretch of warmer, ice-free lake water and drops its picked-up moisture on the downwind shore."},
    {"term": "Seasonality of precipitation", "group": "climate",
     "desc": "How precipitation varies through the year, such as a distinct wet season and dry season."},
]

MONTHS = ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"]
STA_A = [250, 210, 190, 120, 70, 30, 15, 20, 60, 120, 200, 260]   # windward slope, wet winters
STA_B = [60, 50, 45, 35, 25, 15, 8, 10, 20, 35, 55, 65]           # leeward valley


def _nc(*args, **kw):
    answer, wrong = args[3], args[4]
    vals = [answer] + [w[0] for w in wrong]
    for i in range(len(vals)):
        for j in range(i + 1, len(vals)):
            a, b = vals[i], vals[j]
            if abs(a - b) <= 0.04 * max(abs(a), abs(b), 1e-12) and abs(a - b) < 1.5:
                raise Refuse(f"{args[0]}: choices {a} and {b} are too close")
    return numeric_choices(*args, **kw)


# ----------------------------------------------------------------------------- figures
def _cross_section(figs, T0, z_crest_m, z_lee_m, Tc, Tl) -> None:
    z_crest, z_lee = z_crest_m / 1000.0, z_lee_m / 1000.0      # plot in km
    fig, ax = figs.new(8, 6)
    ax.set_xlim(0, 100)
    ax.set_ylim(-0.6, 5.9)
    ax.axis("off")
    ax.add_patch(Polygon([(0, 0), (12, 0), (50, z_crest), (85, z_lee), (100, z_lee), (100, -0.6), (0, -0.6)],
                         fc=C_BROWN, ec=C_INK, lw=1.5, zorder=2))
    ax.add_patch(Polygon([(0, 0), (12, 0), (12, -0.6), (0, -0.6)], fc=C_WATER, ec="none", zorder=3))
    ax.plot([0, 12], [0, 0], color=C_WATER, lw=3, zorder=4)
    ax.text(6, -0.3, "Ocean", color="white", ha="center", va="center", fontsize=10, weight="bold", zorder=5)
    # clouds on the windward side, none on the lee side
    for cx, cy, w in ((25, 3.9, 12), (34, 4.2, 13), (43, 3.9, 11)):
        ax.add_patch(Ellipse((cx, cy), w, 0.8, fc="#f2f2f2", ec="#aaaaaa", zorder=4))
    for x in (24, 28, 32, 36, 40):
        zs = (x - 12) / 38 * z_crest
        ax.plot([x, x - 0.6], [3.5, zs + 0.12], color=C_WATER, lw=2, ls=(0, (4, 2)), zorder=4)
    ax.add_patch(FancyArrowPatch((2, 1.5), (47, 3.0), arrowstyle="-|>", mutation_scale=18, lw=2.5,
                                 color=C_WATER, connectionstyle="arc3,rad=-0.25", zorder=3))
    ax.add_patch(FancyArrowPatch((54, 3.0), (84, 1.5), arrowstyle="-|>", mutation_scale=18, lw=2.5,
                                 color=C_ORANGE, connectionstyle="arc3,rad=-0.2", zorder=6))
    ax.text(1, 1.7, "Prevailing wind,\nmoist air in", fontsize=9.5, color=C_WATER, weight="bold", va="bottom")
    ax.text(72, 2.5, "Sinking air warms\nand dries", fontsize=9.5, color=C_ORANGE, weight="bold", ha="left")
    for (x, z, t, dx, dy, ha, lab) in ((12, 0, T0, -1, 0.5, "right", ""), (50, z_crest, Tc, 0, 0.45, "center", ""),
                                       (85, z_lee, Tl, 1, 0.45, "left", "")):
        ax.plot([x], [z], "o", color=C_INK, ms=7, zorder=7)
        ax.text(x + dx, z + dy, f"{t:g} °C", fontsize=11, weight="bold", ha=ha, color=C_INK, zorder=8,
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=C_INK))
    ax.text(50, 1.5, f"crest\n{z_crest_m:,} m", ha="center", fontsize=9.5, color="white", weight="bold", zorder=8)
    ax.text(26, 5.15, "WINDWARD side\ncloud and heavy precipitation", ha="center", fontsize=10.5, weight="bold", color=C_WATER)
    ax.text(78, 5.15, "LEEWARD side\nRAIN SHADOW (dry)", ha="center", fontsize=10.5, weight="bold", color=C_ORANGE)
    ax.set_title("Orographic lift and the rain shadow")
    figs.save(fig, "rain-shadow",
              alt=f"Cross-section of an ocean, a mountain range with a {z_crest_m:,} metre crest and a dry valley, showing moist air rising on the windward side with cloud and rain, cooling to {Tc:g} degrees at the crest, then sinking and warming to {Tl:g} degrees on the leeward rain-shadow side.",
              label="How a mountain range makes a rain shadow",
              note=f"Air that rises, cools and loses its moisture arrives on the leeward side warmer ({Tl:g} °C) and drier than it began ({T0:g} °C).",
              generator="fw_course.lessons.precipitation_climatic_controls._cross_section")


def _monthly(figs, totA, totB) -> None:
    import numpy as np
    fig, ax = figs.new(8, 6)
    x = np.arange(12)
    ax.bar(x - 0.2, STA_A, width=0.4, color=C_WATER, edgecolor=C_INK, lw=0.6,
           label=f"Station A, windward slope (year: {fnum(totA)} mm)")
    ax.bar(x + 0.2, STA_B, width=0.4, color=C_ORANGE, edgecolor=C_INK, lw=0.6, hatch="//",
           label=f"Station B, leeward valley (year: {fnum(totB)} mm)")
    ax.set_xticks(x)
    ax.set_xticklabels(MONTHS)
    ax.set_xlabel("Month (J = January ... D = December)")
    ax.set_ylabel("Monthly precipitation (mm)")
    ax.set_ylim(0, 340)
    ax.legend(loc="upper center", fontsize=9.5, frameon=False)
    ax.grid(axis="y", color="#e0e0e0")
    ax.set_axisbelow(True)
    ax.set_title("Seasonality on both sides of a range")
    figs.save(fig, "monthly",
              alt=f"Grouped bar chart of monthly precipitation for a windward station and a leeward station, both wettest in winter and driest in summer, with the windward station receiving about {fnum(totA)} millimetres a year and the leeward station about {fnum(totB)}.",
              label="Monthly precipitation, windward and leeward",
              note="Both stations share the same wet-winter, dry-summer pattern (seasonality), but the leeward station gets only a fraction of the amount.",
              generator="fw_course.lessons.precipitation_climatic_controls._monthly")


# ----------------------------------------------------------------------------- build
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The cross-section follows one parcel of air over a range; the monthly chart shows what that does to rainfall through the year.")

    # worked example 1 numbers (also in the figure)
    T0, z0, zc, zl = 18, 0, 2500, 500
    Tc = precip_crest_temp(T0, z0, zc, COOL)
    Tl = precip_lee_temp(T0, z0, zc, zl, COOL, WARM)
    totA, totB = sum(STA_A), sum(STA_B)
    ex.facts = {"T0": T0, "crest_m": zc, "lee_m": zl, "T_crest": Tc, "T_lee": Tl, "annual_A": totA, "annual_B": totB,
                "pct_B_of_A": precip_pct_of(totB, totA)}
    _cross_section(ctx.figs, T0, zc, zl, Tc, Tl)
    _monthly(ctx.figs, totA, totB)

    ex.worked_examples.append(worked_example(
        "Follow the air over the range",
        f"Moist air at {T0} °C blows off the ocean at sea level and climbs to a {fnum(zc)} m crest. On the far side it sinks to a valley floor at {fnum(zl)} m. "
        f"Assume the air cools {COOL} °C for every 1,000 m it rises and, after losing its moisture, warms {WARM} °C for every 1,000 m it sinks. What is its temperature at the valley floor?",
        [f"Rising air expands and cools, so find the rise: {fnum(zc)} m - {fnum(z0)} m = {fnum(zc - z0)} m, which is {(zc - z0) / 1000:.1f} thousand metres.",
         f"Cooling on the way up = {COOL} °C per 1,000 m × {(zc - z0) / 1000:.1f} = {COOL * (zc - z0) / 1000:.0f} °C, so the crest temperature is {T0} - {COOL * (zc - z0) / 1000:.0f} = {Tc:g} °C.",
         f"Sinking air is compressed and warms. The drop from crest to valley floor is {fnum(zc)} - {fnum(zl)} = {fnum(zc - zl)} m, or {(zc - zl) / 1000:.1f} thousand metres.",
         f"Warming on the way down = {WARM} °C per 1,000 m × {(zc - zl) / 1000:.1f} = {WARM * (zc - zl) / 1000:.0f} °C, so the valley-floor temperature is {Tc:g} + {WARM * (zc - zl) / 1000:.0f} = {Tl:g} °C.",
         f"The air is {Tl - T0:g} °C warmer than it started and has lost much of its water as rain and snow on the windward side, which is why the leeward valley is warm and dry: a rain shadow."],
        cite_terms=["orographic lift", "rain shadow", "adiabatic", "leeward"],
        computed={"kind": "precip_lee_temp", "inputs": {"T0": T0, "z0": z0, "z_crest": zc, "z_end": zl, "cool_per_km": COOL, "warm_per_km": WARM}, "answer": Tl}))

    pctB = precip_pct_of(totB, totA)
    wet_A = sum(STA_A[i] for i in (10, 11, 0, 1, 2))
    ex.worked_examples.append(worked_example(
        "Compare two stations through the year",
        "Station A sits on the windward slope and Station B in the leeward valley. Their monthly precipitation is plotted in the second figure. "
        "How does the annual total at B compare with A, and is the pattern the same in both?",
        [f"Add the twelve monthly values at A: the annual total is {fnum(totA)} mm. Add the twelve at B: the annual total is {fnum(totB)} mm.",
         f"Compare by dividing the leeward total by the windward total: {fnum(totB)} ÷ {fnum(totA)} = {totB / totA:.2f}, so B receives about {pctB:.0f}% as much as A.",
         f"At A, November through March (five months) bring {fnum(wet_A)} mm, which is {precip_pct_of(wet_A, totA):.0f}% of its year.",
         "At both stations the wettest months are in winter and the driest are in summer, so the seasonality is the same; only the amount changes.",
         "That pairing is what orographic lift and a rain shadow predict: the same weather systems cross the range, but the windward slope wrings out most of the moisture."],
        cite_terms=["precipitation", "seasonality", "rain shadow", "windward"],
        computed={"kind": "precip_pct_of", "inputs": {"part": totB, "whole": totA}, "answer": pctB}))

    # ---- checkpoints
    # 1 crest temperature
    T1, z1, c1 = 22, 200, 2200
    a1 = precip_crest_temp(T1, z1, c1, COOL)
    rise = (c1 - z1) / 1000
    ex.checkpoints.append(_nc(
        f"{SLUG}-calc-1", "Cooling on the way up",
        f"Air at {T1} °C starts at an elevation of {fnum(z1)} m and is forced up a mountain slope to a crest at {fnum(c1)} m. Assume it cools {COOL} °C for every 1,000 m of rise. What is its temperature at the crest?",
        a1, [(T1 - COOL * c1 / 1000, "Measured the climb from sea level instead of from the starting elevation; only the rise from 200 m to the crest counts."),
             (T1 + COOL * rise, "Warmed the air as it rose; rising air expands and cools."),
             (T1 - rise, "Used the rise in thousands of metres as the number of degrees without multiplying by the cooling rate.")],
        lambda v: f"{v:g} °C", f"Rise = {fnum(c1)} - {fnum(z1)} = {fnum(c1 - z1)} m = {rise:.1f} thousand metres; cooling = {COOL} × {rise:.1f} = {COOL * rise:.0f} °C; crest temperature = {T1} - {COOL * rise:.0f} = {a1:g} °C.",
        "application", rng, computed={"kind": "precip_crest_temp", "inputs": {"T0": T1, "z0": z1, "z_crest": c1, "cool_per_km": COOL}, "answer": a1},
        cite_terms=["orographic lift", "elevation"]))

    # 2 over the whole range
    T2, z2, c2, l2 = 15, 0, 3000, 500
    a2 = precip_lee_temp(T2, z2, c2, l2, COOL, WARM)
    ex.checkpoints.append(_nc(
        f"{SLUG}-calc-2", "Down the leeward side",
        f"Moist air at {T2} °C at sea level (0 m) rises to a {fnum(c2)} m crest, then sinks to a valley floor at {fnum(l2)} m on the other side. "
        f"Assume it cools {COOL} °C per 1,000 m while rising and, having lost its moisture, warms {WARM} °C per 1,000 m while sinking. What is its temperature on the valley floor?",
        a2, [(T2, "Assumed the air returns to its starting temperature; it cooled at a different rate than it warmed, and it also ends at a different elevation."),
             (precip_crest_temp(T2, z2, c2, COOL) + COOL * (c2 - l2) / 1000, f"Used the rising (cooling) rate of {COOL} °C per 1,000 m on the way down; the dry sinking air warms faster."),
             (precip_crest_temp(T2, z2, c2, COOL) + WARM * c2 / 1000, "Sank the full crest height of 3,000 m, but the valley floor is 500 m above sea level, so the air sinks only 2,500 m.")],
        lambda v: f"{v:g} °C", f"Crest: {T2} - {COOL} × 3.0 = {precip_crest_temp(T2, z2, c2, COOL):g} °C. Sinking 2,500 m: {precip_crest_temp(T2, z2, c2, COOL):g} + {WARM} × 2.5 = {a2:g} °C.",
        "application", rng, computed={"kind": "precip_lee_temp", "inputs": {"T0": T2, "z0": z2, "z_crest": c2, "z_end": l2, "cool_per_km": COOL, "warm_per_km": WARM}, "answer": a2},
        cite_terms=["rain shadow", "foehn", "leeward"]))

    # 3 shadow ratio
    wA, wB = 1500, 600
    a3 = precip_pct_of(wB, wA)
    ex.checkpoints.append(_nc(
        f"{SLUG}-calc-3", "How dry is the shadow?",
        f"A windward station receives {fnum(wA)} mm of precipitation per year and a leeward station across the same range receives {wB} mm per year. "
        "The leeward station receives what percentage of the windward station's total?",
        a3, [(precip_pct_of(wA, wB), "Divided the windward total by the leeward total; the question asks for leeward as a share of windward."),
             (100 - a3, "Gave the shortfall (how much LESS the leeward side gets) instead of the share it receives."),
             (precip_pct_of(wB, wA + wB), "Divided by the sum of both stations; the share is relative to the windward total alone.")],
        lambda v: f"{v:.0f}%", f"{wB} ÷ {fnum(wA)} = {a3 / 100:.2f}, so the leeward station receives {a3:.0f}% of the windward total.",
        "application", rng, computed={"kind": "precip_pct_of", "inputs": {"part": wB, "whole": wA}, "answer": a3},
        cite_terms=["rain shadow", "precipitation"]))

    # 4 seasonality share
    cont = [30, 25, 35, 60, 90, 120, 130, 110, 70, 45, 35, 30]
    tot = sum(cont)
    jja = cont[5] + cont[6] + cont[7]
    a4 = precip_pct_of(jja, tot)
    mayaug = sum(cont[4:8])
    names = "January February March April May June July August September October November December".split()
    line = ", ".join(f"{n[:3]} {v}" for n, v in zip(names, cont))
    ex.checkpoints.append(_nc(
        f"{SLUG}-calc-4", "Seasonality",
        f"Monthly precipitation (mm) at a station in the middle of a continent: {line}. "
        "What percentage of the year's precipitation falls in June, July and August combined? Round to the nearest whole percent.",
        round(a4), [(25, "Assumed precipitation is spread evenly, so three of twelve months would give 25%; this station has a strong warm-season peak."),
                    (round(precip_pct_of(jja, tot - jja)), "Divided the summer total by the rest of the year instead of by the annual total."),
                    (round(precip_pct_of(mayaug, tot)), "Included May by mistake; the summer months are June, July and August only.")],
        lambda v: f"{v:.0f}%", f"Annual total = {tot} mm. June + July + August = {cont[5]} + {cont[6]} + {cont[7]} = {jja} mm, and {jja} ÷ {tot} = {a4 / 100:.3f}, or {a4:.0f}%. This warm-season concentration is typical of continental climates.",
        "application", rng, computed={"kind": "precip_pct_of", "inputs": {"part": jja, "whole": tot}, "answer": a4},
        cite_terms=["seasonality", "continental climate", "precipitation"]))

    # 5 lake-effect: downwind shore
    wind_from = 315
    down = precip_downwind_bearing(wind_from)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-5", "Which shore gets the snow?",
        "In early winter a cold, dry wind blows from the northwest across the full length of a large lake whose water is still much warmer than the air and not yet frozen. "
        "Which shore of the lake is most likely to get heavy lake-effect snow?",
        "The southeast shore, which is downwind of the lake",
        [("The northwest shore, where the cold air first meets the lake", "Confused upwind with downwind: the air has not yet picked up moisture at the upwind shore."),
         ("The northeast shore, along the side of the lake", "Air moving northwest to southeast leaves the lake at the southeast shore, not along the sides."),
         ("All shores get the same amount, because the lake is the moisture source", "The moisture is carried by the wind, so the downwind shore receives the most.")],
        f"The wind from the northwest blows toward the {COMPASS[int(down)]} (bearing {int(down)} degrees). It picks up heat and vapor over the lake and drops snow, often boosted by rising ground, on the downwind (southeast) shore.",
        "transfer", rng, computed={"kind": "precip_downwind_bearing", "inputs": {"wind_from_deg": wind_from}, "answer": float(down)},
        cite_terms=["lake-effect snow", "downwind", "leeward"]))

    # 6 rain shadow location
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-6", "Where is the rain shadow?",
        "Prevailing winds blow from the west, off an ocean, toward a north-south mountain range. Three towns lie on a west-to-east line: "
        "Town P is 30 km west of the crest at 600 m, Town Q is on the crest at 2,400 m, and Town R is 30 km east of the crest at 600 m. "
        "Which town is most likely to have the lowest annual precipitation?",
        "Town R, which lies east of the crest",
        [("Town P, which lies west of the crest", "West of the crest is the windward side, where moist air is lifted and cooled, so P is wet rather than in the shadow."),
         ("Town Q, which lies on the crest", "The crest is where the air has just been lifted and cooled the most, so it is typically one of the wettest places, not the driest."),
         ("All three, because the same wind reaches each town", "The same wind reaches them, but air is lifted and drained of moisture before it reaches the leeward side.")],
        "Air from the west rises on the west (windward) side, cools and loses moisture; by the time it descends and warms on the east side, it is dry. Town R lies in that rain shadow.",
        "transfer", rng, computed={"kind": "table:rule", "rule": "leeward_is_rain_shadow", "wind_from": "west", "answer": "R"},
        cite_terms=["rain shadow", "leeward", "windward"]))

    # 7 vocabulary
    idx = {r["term"]: i for i, r in enumerate(TERMS)}
    ex.checkpoints.append(match_item(f"{SLUG}-calc-7", "Name the control", TERMS, idx["Continentality"], rng,
                                     cite_terms=["continental climate", "continentality"]))
    ex.teaching.append({
        "type": "property_cards", "heading": "Continentality", "body": "One more geographic control to know before the practice questions.",
        "cards": [{"name": "Continentality", "cue": "How strongly a climate shows distance from the ocean",
                   "detail": "Continentality is a measure of the degree to which a region has a continental climate. Far from the ocean's moderating effect the seasons swing widely, and precipitation tends to be moderate in amount and to fall mostly in the warmer months."}],
        "cite_terms": ["continentality", "continental climate"]})
    ex.teaching.append({
        "type": "property_cards", "heading": 'Rain, snow and storm intensity', "body": "A term the practice questions rely on.",
        "cards": [{"name": 'Rainfall, snowfall and intensity', "cue": 'What falls, and how hard', "detail": 'Precipitation reaches the ground as rain or as snowfall. Rainfall intensity (how much falls per unit of time), the amount and the duration of a storm are among the meteorological factors that decide how much water runs off a basin.'}],
        "cite_terms": ['rainfall intensity', 'snowfall']})
    return ex
