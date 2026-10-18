"""fw-land-use-change: land-use change and fresh water.

Scope 3.j.i (altered runoff, sedimentation, ecological change). Source support (local DB, event 58):
wikipedia Impervious_surface (pavement seals the soil surface, eliminating infiltration and
groundwater recharge and causing urban flooding; warm runoff lowers dissolved oxygen), Urban_runoff
(stormwater channeled to streams increases flow and velocity; stormwater best practices reduce
velocity and flow), Riparian_buffer (vegetated streamside strip that shades the stream, stabilises
banks and reduces sediment and nutrient pollution; one multi-year study found at least 60 percent of
nitrogen and 65 percent of phosphorus removed), Agricultural_pollution (fertilizer nitrogen and
phosphorus lost as runoff cause eutrophication), Wetland (draining and dredging damage wetlands).
Runoff coefficients (C) in the figures and items are EXAMPLE values stated in each stem; they are
not presented as measured data. Lag time = peak rainfall to peak discharge (derive.lag_time).
"""
from __future__ import annotations

import numpy as np
from matplotlib.patches import FancyArrowPatch, Polygon, Rectangle

from app.services.fw_course import derive as D
from app.services.fw_course.common import (
    C_BROWN, C_CLAY, C_GREEN, C_INK, C_ORANGE, C_PURPLE, C_ROCK, C_ROCK_LIGHT, C_SAND, C_WATER, C_WATER_LIGHT,
    BuildCtx, LessonExtras, Refuse, checkpoint, fnum, match_item, numeric_choices, worked_example,
)

SLUG = "fw-land-use-change"


# --------------------------------------------------------------------------- own formulas
@D.derive("luc_runoff_volume_m3")
def luc_runoff_volume_m3(rain_mm: float, C: float, area_km2: float) -> float:
    """Runoff volume (m^3) = rain depth (m) x runoff coefficient x area (m^2)."""
    return rain_mm / 1000.0 * C * area_km2 * 1e6


@D.derive("luc_extra_runoff_m3")
def luc_extra_runoff_m3(rain_mm: float, c_before: float, c_after: float, area_km2: float) -> float:
    """Extra runoff volume (m^3) caused by raising the runoff coefficient for the same storm."""
    return luc_runoff_volume_m3(rain_mm, c_after, area_km2) - luc_runoff_volume_m3(rain_mm, c_before, area_km2)


@D.derive("luc_mass_kg")
def luc_mass_kg(conc_mg_l: float, volume_m3: float) -> float:
    """Mass (kg) = concentration (mg/L = g/m^3) x volume (m^3) / 1000."""
    return conc_mg_l * volume_m3 / 1000.0


@D.derive("luc_remaining_after_buffer_kg")
def luc_remaining_after_buffer_kg(conc_mg_l: float, volume_m3: float, removal_percent: float) -> float:
    """Mass (kg) still in the water after a buffer removes `removal_percent` percent of it."""
    return luc_mass_kg(conc_mg_l, volume_m3) * (1 - removal_percent / 100.0)


# --------------------------------------------------------------------------- vetted table
EFFECTS = [
    {"term": "Impervious surfaces", "group": "runoff",
     "desc": "Seal the ground so rain cannot soak in: more runoff, higher flood peaks and a shorter lag time."},
    {"term": "Detention basin", "group": "runoff",
     "desc": "Holds back stormwater and releases it slowly, so the flood peak is lower and later."},
    {"term": "Deforestation", "group": "sediment",
     "desc": "Removes canopy and roots that shield and hold the soil, so more sediment washes into streams."},
    {"term": "Fertilized cropland", "group": "sediment",
     "desc": "Lets nitrogen and phosphorus wash into streams, where they can feed algal blooms."},
    {"term": "Riparian buffer", "group": "protect",
     "desc": "A strip of streamside plants that shades the water, holds the bank and traps sediment and nutrients."},
    {"term": "Wetland drainage", "group": "protect",
     "desc": "Removes a natural sponge that stored floodwater and filtered runoff, so both pass downstream faster."},
]


# --------------------------------------------------------------------------- figures
def _hydro(t, t0, tp, qp, base):
    s = np.clip((t - t0) / (tp - t0), 0, None)
    return base + (qp - base) * s * np.exp(1 - s)


def _fig_hydrograph(figs, rain_peak, pre, post, base):
    import matplotlib.pyplot as plt
    fig, (top, bot) = plt.subplots(2, 1, figsize=(8, 6), sharex=True, gridspec_kw={"height_ratios": [1, 3.2]})
    hours = [2, 3, 4]
    amounts = [4, 10, 4]
    top.bar([h + 0.5 for h in hours], amounts, width=0.9, color=C_WATER_LIGHT, ec=C_WATER)
    top.set_ylim(12, 0)
    top.set_ylabel("Rain\n(mm/h)")
    top.set_title("The same storm on the same basin, before and after urbanization")
    t = np.linspace(0, 24, 400)
    for (name, tp, qp, color, ls) in (("Before (woodland and fields)", pre[0], pre[1], C_GREEN, "-"),
                                      ("After (paved and roofed)", post[0], post[1], C_ORANGE, "--")):
        q = _hydro(t, 2.0, tp, qp, base)
        bot.plot(t, q, color=color, lw=2.8, ls=ls, label=name)
        bot.plot([tp], [qp], "o" if ls == "-" else "s", color=color, ms=9, zorder=5)
        bot.plot([tp, tp], [0, qp], color=color, lw=1, ls=":")
        bot.annotate(f"peak {qp:g} m³/s\nat hour {tp:g}", xy=(tp, qp), xytext=(tp + 0.8, qp + 3 if ls == "--" else qp - 5), fontsize=9.5, color=C_INK,
                     va="bottom" if ls == "--" else "top")
    bot.axvline(rain_peak, color=C_WATER, lw=1.5, ls="-.")
    top.axvline(rain_peak, color=C_WATER, lw=1.5, ls="-.")
    bot.text(rain_peak - 0.3, post[1] * 1.22, f"rain peaks at hour {rain_peak:g}", rotation=90, fontsize=9.5, color=C_WATER, va="top", ha="right")
    bot.set_xlim(0, 24)
    bot.set_ylim(0, post[1] * 1.25)
    bot.set_xlabel("Time since midnight (hours)")
    bot.set_ylabel("Stream discharge (m³/s)")
    bot.legend(loc="upper right", fontsize=9.5, frameon=False)
    fig.tight_layout()
    figs.save(fig, "hydrographs", alt=f"Top: bars of rainfall peaking at hour {rain_peak:g}. Bottom: two hydrographs of the same storm, a low late peak of {pre[1]:g} cubic metres per second before urbanization and a higher earlier peak of {post[1]:g} after, with markers at each peak.",
              label="Before and after: the same storm", note="Pavement raises the peak and moves it closer to the rain peak; lag time is the gap between the dotted rain-peak line and each flow peak.",
              generator="fw_course.lessons.land_use_change._fig_hydrograph")


def _fig_runoff_bars(figs, rain_mm, area_km2, covers):
    fig, ax = figs.new(8, 6)
    names = [c[0] for c in covers]
    vols = [D.DERIVE["luc_runoff_volume_m3"](rain_mm, c[1], area_km2) for c in covers]
    colors = [C_GREEN, "#b59b3c", C_PURPLE, C_ROCK]
    hatches = ["", "//", "xx", "\\\\"]
    bars = ax.bar(names, [v / 1000 for v in vols], color=colors, ec=C_INK, width=0.62)
    for b, h in zip(bars, hatches):
        b.set_hatch(h)
        b.set_edgecolor("white") if h else None
    for b, v, c in zip(bars, vols, covers):
        ax.text(b.get_x() + b.get_width() / 2, v / 1000 + 4, f"{v / 1000:,.0f}\nthousand m³", ha="center", fontsize=9.5)
        ax.text(b.get_x() + b.get_width() / 2, max(v / 2000, 5), f"C = {c[1]:g}", ha="center", va="center", fontsize=9.5, color=C_INK,
                weight="bold", bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=C_INK, lw=0.8))
    ax.set_ylim(0, max(vols) / 1000 * 1.25)
    ax.set_ylabel("Runoff volume (thousand m³)")
    ax.set_title(f"Runoff from a {rain_mm:g} mm storm over {area_km2:g} km² of each land cover")
    ax.tick_params(axis="x", labelsize=9.5)
    figs.save(fig, "runoff-by-cover", alt=f"Bar chart of runoff volume from one {rain_mm:g} millimetre storm over {area_km2:g} square kilometres for four land covers, rising from woodland to cropland to suburb to downtown, each bar labelled with its example runoff coefficient.",
              label="Same storm, four land covers", note="Example runoff coefficients: C is the fraction of rain that runs off; the rest soaks in or is held by plants.",
              generator="fw_course.lessons.land_use_change._fig_runoff_bars")


def _fig_basin(figs):
    fig, ax = figs.new(8, 6)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 75)
    ax.axis("off")
    # land-use patches (plan view)
    ax.add_patch(Polygon([(0, 38), (36, 38), (36, 72), (0, 72)], fc="#cfe5c9", ec=C_INK, lw=1))
    ax.add_patch(Polygon([(36, 44), (100, 44), (100, 72), (36, 72)], fc="#ead9a5", ec=C_INK, lw=1))
    ax.add_patch(Polygon([(0, 0), (48, 0), (48, 30), (0, 30)], fc="#d6d6d6", ec=C_INK, lw=1))
    ax.add_patch(Polygon([(62, 0), (100, 0), (100, 24), (62, 24)], fc="#b9dcd6", ec=C_INK, lw=1))
    # stream with buffer strip through the middle
    ax.plot([0, 30, 55, 80, 100], [34, 36, 36, 33, 34], color=C_WATER, lw=6, solid_capstyle="round", zorder=3)
    ax.plot([36, 55, 80, 100], [40, 40, 38, 38], color="#2a7f3f", lw=5, zorder=2)
    ax.text(18, 56, "Forest\nroots and leaf litter\nhold the soil", ha="center", va="center", fontsize=9.5)
    ax.text(68, 62, "Cropland\nbare soil + fertilizer", ha="center", va="center", fontsize=9.5)
    ax.text(24, 14, "Town: roofs, roads,\nparking (impervious)", ha="center", va="center", fontsize=9.5)
    ax.text(81, 12, "Wetland\n(drained fields would\nlose this storage)", ha="center", va="center", fontsize=9.5)
    ax.text(70, 41.4, "streamside buffer strip", ha="center", fontsize=9.5, color="#1b5e20", weight="bold",
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85), zorder=6)
    ax.text(14, 31.7, "stream", ha="center", fontsize=9.5, color="white", weight="bold", zorder=6)

    def arr(p, q, color, ls="-", lw=2.4):
        ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=15, lw=lw, color=color, ls=ls, zorder=5))

    arr((70, 56), (70, 44.5), C_BROWN, lw=3)            # soil and nutrients toward the buffer
    ax.text(73, 50, "sediment +\nnutrients", fontsize=9.5, color=C_BROWN, va="center")
    arr((26, 28), (26, 33), C_ORANGE, lw=3.2)           # fast runoff from pavement
    ax.text(30, 27, "fast runoff", fontsize=9.5, color=C_ORANGE)
    arr((18, 44), (18, 36.5), C_GREEN, ls="--", lw=1.6)  # slow seepage from forest
    ax.text(21, 41, "seepage", fontsize=9.5, color=C_GREEN)
    ax.set_title("A basin with four land covers (plan view)")
    figs.save(fig, "basin-land-uses", alt="Plan view of a basin with forest in the northwest, cropland in the northeast, a town in the southwest and a wetland in the southeast, a stream running across the middle with a green buffer strip along the cropland side, and arrows showing fast runoff from the town and sediment and nutrients from the fields.",
              label="Four land covers and one stream", note="Each patch changes the water that reaches the stream in a different way; the buffer strip sits between the field and the stream.",
              generator="fw_course.lessons.land_use_change._fig_basin")


# --------------------------------------------------------------------------- build
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The hydrograph pair shows the timing change, the bars put volumes on four land covers, and the plan view shows where each change enters the stream.")

    rain_peak = 3.5
    pre, post, base = (9.5, 40.0), (6.5, 90.0), 5.0
    lag_pre = D.lag_time(rain_peak, pre[0])
    lag_post = D.lag_time(rain_peak, post[0])
    pc = D.percent_change(pre[1], post[1])
    covers = [("Woodland", 0.10), ("Cropland", 0.30), ("Suburb", 0.45), ("Downtown", 0.85)]
    storm_mm, basin_km2 = 40, 5
    vols = {n: D.DERIVE["luc_runoff_volume_m3"](storm_mm, c, basin_km2) for n, c in covers}
    ex.facts = {"rain_peak": rain_peak, "pre_peak": pre[1], "post_peak": post[1], "lag_pre": lag_pre,
                "lag_post": lag_post, "peak_percent_change": pc, "runoff_volumes_m3": vols}

    _fig_hydrograph(ctx.figs, rain_peak, pre, post, base)
    _fig_runoff_bars(ctx.figs, storm_mm, basin_km2, covers)
    _fig_basin(ctx.figs)

    x = vols["Woodland"]
    y = vols["Downtown"]
    ex.worked_examples.append(worked_example(
        "Measure what a city did to a storm response",
        f"One storm falls on a basin. Rain peaks at hour {rain_peak:g}. Before development the stream peaks at {pre[1]:g} m³/s at hour {pre[0]:g}; "
        f"after development the same kind of storm peaks at {post[1]:g} m³/s at hour {post[0]:g}. By what percent did the peak flow change, and how did the lag time change?",
        [f"Lag time is the time from the peak of the rain to the peak of the stream flow. Before: {pre[0]:g} - {rain_peak:g} = {lag_pre:g} hours.",
         f"After: {post[0]:g} - {rain_peak:g} = {lag_post:g} hours, so the lag time shortened by {lag_pre - lag_post:g} hours. Water now reaches the stream faster because it runs over hard surfaces instead of soaking in.",
         f"Percent change = (new - old) / old x 100. Here the old value is the peak before development: ({post[1]:g} - {pre[1]:g}) / {pre[1]:g} x 100 = {fnum(pc)}%.",
         f"The positive sign means the peak rose: it is now {fnum(pc)}% higher, so floods are bigger and arrive sooner.",
         f"Volume check with the example runoff coefficients: a {storm_mm} mm storm on {basin_km2} km² gives {fnum(x)} m³ of runoff from woodland (C = 0.10) but {fnum(y)} m³ from downtown (C = 0.85), because "
         f"{storm_mm} mm = {storm_mm / 1000:g} m and {basin_km2} km² = {fnum(basin_km2 * 1e6)} m²."],
        cite_terms=["impervious", "runoff", "urban", "peak"],
        computed={"kind": "percent_change", "inputs": {"old": pre[1], "new": post[1]}, "answer": pc}))

    # 1: percent change of peak (computed; denominators pinned in stem)
    o1, n1 = 36.0, 63.0
    a1 = D.percent_change(o1, n1)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-1", "Peak flow change",
        f"Before a subdivision was built, a stream peaked at {o1:g} m³/s in a storm. After the subdivision, a similar storm peaked at {n1:g} m³/s. "
        "Percent change = (new - old) / old x 100. What is the percent change in the peak?",
        a1, [(D.percent_change(n1, o1) * -1, "Divided by the new value instead of the old one. Percent change is measured against the starting (old) value."),
             (n1 / o1 * 100, "Gave the new peak as a percent of the old one (175%). That includes the original 100%; the change is only the extra."),
             (n1 - o1, "Left the difference in m³/s. A percent change must be divided by the old value and multiplied by 100.")],
        lambda v: f"{v:.0f}%", f"({n1:g} - {o1:g}) / {o1:g} x 100 = {a1:.0f}%. The peak rose by three quarters.",
        "application", rng, computed={"kind": "percent_change", "inputs": {"old": o1, "new": n1}, "answer": a1},
        cite_terms=["impervious", "peak", "urban runoff"]))

    # 2: lag time shortened (computed from clock readings)
    rp, p_before, p_after = 13, 20, 15
    lb, la = D.lag_time(rp, p_before), D.lag_time(rp, p_after)
    a2 = lb - la
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-2", "Lag time shortened",
        f"Rainfall in a storm peaks at 13:00 (1 pm). Before the basin was paved, the stream peaked at 20:00. After paving, a similar storm made the stream peak at 15:00. "
        "Lag time is the time from the rain peak to the stream peak. By how many hours did paving shorten the lag time?",
        a2, [(lb, f"Gave the old lag time ({lb} hours). The question asks how much shorter the lag became."),
             (la, f"Gave the new lag time ({la} hours). The answer is the difference between the old and new lag."),
             (lb + la, "Added the two lag times. A shortening is the old lag MINUS the new lag.")],
        lambda v: f"{v:g} hours", f"Old lag = 20 - 13 = {lb} h. New lag = 15 - 13 = {la} h. Shortened by {lb} - {la} = {a2} h.",
        "application", rng, computed={"kind": "lag_time", "inputs": {"t_peak_rain": rp, "t_peak_flow": p_before}, "answer": lb},
        cite_terms=["lag time", "impervious", "runoff"]))

    # 3: extra runoff volume (computed, unit conversion pinned)
    mm3, a_km2, cb, ca = 30, 4, 0.15, 0.55
    a3 = luc_extra_runoff_m3(mm3, cb, ca, a_km2)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-3", "Extra storm runoff",
        f"A storm drops {mm3} mm of rain on a {a_km2} km² basin. Runoff volume = rain depth (in m) x runoff coefficient C x area (in m²). "
        f"Before development C was {cb}; after development C is {ca}. How many more cubic metres of runoff does the same storm now produce? (1 km² = 1,000,000 m²)",
        a3, [(luc_runoff_volume_m3(mm3, ca, a_km2), "Gave only the runoff after development. The question asks for the INCREASE, so subtract the runoff before development."),
             (luc_runoff_volume_m3(mm3, cb, a_km2), "Gave only the runoff before development. The increase is the after-volume minus the before-volume."),
             (a3 * 1000, "Used the rain depth in millimetres instead of metres. 30 mm is 0.030 m, so the volume is 1,000 times too big.")],
        lambda v: f"{fnum(v)} m³", f"Extra = 0.030 m x ({ca} - {cb}) x {fnum(a_km2 * 1e6)} m² = {fnum(a3)} m³.",
        "application", rng, computed={"kind": "luc_extra_runoff_m3", "inputs": {"rain_mm": mm3, "c_before": cb, "c_after": ca, "area_km2": a_km2}, "answer": a3},
        cite_terms=["runoff", "impervious", "urban flooding"]))

    # 4: nutrient mass with buffer (computed)
    conc, vol, rem = 8, 5000, 60
    total = luc_mass_kg(conc, vol)
    a4 = luc_remaining_after_buffer_kg(conc, vol, rem)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-4", "What gets past the buffer",
        f"Runoff from a fertilized field carries nitrate at {conc} mg/L, and {fnum(vol)} m³ of runoff flows toward a stream in a storm. "
        f"A streamside buffer strip removes {rem}% of the nitrate. Use mass in kg = concentration (mg/L) x volume (m³) / 1,000. How many kilograms of nitrate reach the stream?",
        a4, [(total * rem / 100, "Gave the amount the buffer REMOVED (60%). The question asks what still reaches the stream (40%)."),
             (total, "Ignored the buffer and gave the whole nitrate load."),
             (conc * vol * (1 - rem / 100), "Forgot to divide by 1,000. mg/L times m³ gives grams, and there are 1,000 g in a kilogram.")],
        lambda v: f"{fnum(v)} kg", f"Load = {conc} x {fnum(vol)} / 1,000 = {fnum(total)} kg. The buffer leaves {100 - rem}%: {fnum(total)} x 0.40 = {fnum(a4)} kg.",
        "application", rng, computed={"kind": "luc_remaining_after_buffer_kg", "inputs": {"conc_mg_l": conc, "volume_m3": vol, "removal_percent": rem}, "answer": a4},
        cite_terms=["riparian buffer", "nitrogen", "nutrient", "fertilizer"]))

    # 5: matching from the vetted table
    idx = {r["term"]: i for i, r in enumerate(EFFECTS)}
    ex.checkpoints.append(match_item(f"{SLUG}-calc-5", "Match the practice or change", EFFECTS, idx["Riparian buffer"], rng,
                                     lead="Which term fits this description?", cite_terms=["riparian buffer", "streamside"]))

    # 6: transfer, prediction (table-based)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-6", "Predict the stream",
        "A hillside forest draining to a stream is cleared for cropland, and the fields are fertilized and drained with ditches that empty straight into the stream. "
        "Compared with before the clearing, which set of changes is expected in the stream?",
        "More sediment and nutrients, a higher flood peak and a shorter lag time.", [
            ("Less sediment, a lower flood peak and a longer lag time.", "Reversed all three. Bare soil erodes more, and ditches and lost roots deliver water to the stream faster."),
            ("More sediment, but a lower flood peak because crops hold water like trees do.", "Crops and ditches do not slow and store rain as forest litter, roots and wetlands do, so the peak does not drop."),
            ("No change in flood timing, because the same rain still falls on the basin.", "Rainfall is the same, but the path it takes changes. Ditches and bare soil speed the water to the stream, shortening the lag time.")],
        "Clearing exposes soil to erosion, fertilizer adds nutrients, and ditches carry water to the stream quickly. Faster delivery means a higher peak and a shorter lag.",
        "transfer", rng, computed={"kind": "table:land_use_prediction", "answer": "more_sediment_higher_peak_shorter_lag"},
        cite_terms=["deforestation", "agriculture", "erosion", "sedimentation"]))

    # 7: percent decrease after a detention basin (computed, sign tested)
    o7, n7 = 80.0, 56.0
    a7 = D.percent_change(o7, n7)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-7", "Did the pond help?",
        f"A city builds a detention basin that releases stormwater slowly. A storm that used to peak at {o7:g} m³/s now peaks at {n7:g} m³/s. "
        "Percent change = (new - old) / old x 100, where a drop is a negative number. What is the percent change in the peak?",
        a7, [(-a7, "Dropped the sign. The peak fell, so the change is negative."),
             (D.percent_change(n7, o7) * -1, "Divided by the new peak. The base for a percent change is the old (starting) value."),
             (o7 - n7, "Left the difference as 24 m³/s and as a positive number. Divide by the old peak, multiply by 100, and keep the negative sign.")],
        lambda v: f"{v:+.0f}%", f"({n7:g} - {o7:g}) / {o7:g} x 100 = {a7:.0f}%. A detention basin lowers the peak.",
        "transfer", rng, computed={"kind": "percent_change", "inputs": {"old": o7, "new": n7}, "answer": a7},
        cite_terms=["stormwater", "detention", "peak flow"]))
    return ex
