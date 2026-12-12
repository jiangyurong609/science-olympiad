"""fw-dams-levees-pumping: dams, levees, channelization, diversion, groundwater pumping and subsidence.

Scope 3.j.ii. Source support (local DB, event 58): wikipedia Dam (sediment flow is reduced after a dam
because sediment is trapped in the reservoir; deltas can shrink for lack of replenishment; Aral Sea
largely disappeared partly because of dams and irrigation), Riparian_buffer (siltation can greatly
reduce the life span of reservoirs), Levee (levees confine flow, producing higher and faster water;
channelization and loss of floodplain amplify flood magnitudes; levees reduce overbank deposition;
silt can raise riverbeds), Aral_Sea (68,000 km2 in the 1960s; shrank after feeder rivers were
diverted for irrigation; about 10 percent of its size by 2007), Ogallala_Aquifer (water levels fall
when extraction exceeds recharge), Land_subsidence (pumping groundwater or petroleum has caused up
to 9 m of subsidence; compaction of sediments), USGS land subsidence (aquifer compaction after large
groundwater withdrawal). Downstream downcutting by sediment-starved water below a dam is standard
fluvial geomorphology (not stated on the crawled Dam page). All river, reservoir and aquifer numbers
below are example data for an imaginary system, stated as such in the stems.
"""
from __future__ import annotations

import numpy as np
from matplotlib.patches import Polygon, Rectangle

from app.services.fw_course import derive as D
from app.services.fw_course.common import (
    C_BROWN, C_CLAY, C_GREEN, C_INK, C_ORANGE, C_PURPLE, C_ROCK, C_ROCK_LIGHT, C_SAND, C_WATER, C_WATER_LIGHT,
    BuildCtx, LessonExtras, Refuse, checkpoint, fnum, match_item, numeric_choices, worked_example,
)

SLUG = "fw-dams-levees-pumping"


# --------------------------------------------------------------------------- own formulas
@D.derive("dpl_years_to_fill")
def dpl_years_to_fill(capacity_m3: float, sediment_m3_per_yr: float) -> float:
    """Years until sediment fills a reservoir: capacity / yearly sediment volume (same volume units)."""
    return capacity_m3 / sediment_m3_per_yr


@D.derive("dpl_capacity_left")
def dpl_capacity_left(capacity: float, sediment_per_yr: float, years: float) -> float:
    """Storage left after `years` of sedimentation (same volume units), never below zero."""
    return max(capacity - sediment_per_yr * years, 0.0)


@D.derive("dpl_drawdown_m")
def dpl_drawdown_m(depth_to_water_before_m: float, depth_to_water_after_m: float) -> float:
    """Fall of the water table (m): the increase in depth-to-water below the land surface."""
    return depth_to_water_after_m - depth_to_water_before_m


@D.derive("dpl_water_table_elev_m")
def dpl_water_table_elev_m(land_elev_m: float, depth_to_water_m: float) -> float:
    """Elevation of the water table (m above sea level) = land-surface elevation - depth to water."""
    return land_elev_m - depth_to_water_m


@D.derive("dpl_subsidence_rate_cm_yr")
def dpl_subsidence_rate_cm_yr(elev_start_m: float, elev_end_m: float, years: float) -> float:
    """Average subsidence rate in cm per year from two surveyed land-surface elevations."""
    return (elev_start_m - elev_end_m) * 100.0 / years


@D.derive("dpl_downcut_cm_yr")
def dpl_downcut_cm_yr(bed_before_m: float, bed_after_m: float, years: float) -> float:
    """Average bed lowering rate (cm per year) below a dam from two bed elevations."""
    return (bed_before_m - bed_after_m) * 100.0 / years


@D.derive("dpl_flood_depth_m")
def dpl_flood_depth_m(discharge_m3s: float, velocity_ms: float, width_m: float) -> float:
    """Depth of a flood in a rectangular cross-section: area = Q / v, depth = area / width."""
    return discharge_m3s / velocity_ms / width_m


@D.derive("dpl_area_lost_km2")
def dpl_area_lost_km2(area_before_km2: float, percent_remaining: float) -> float:
    return area_before_km2 * (1 - percent_remaining / 100.0)


# --------------------------------------------------------------------------- vetted table
EFFECTS = [
    {"term": "Dam", "group": "river",
     "desc": "Traps river sediment in its reservoir, so the clearer water below can cut down the channel bed."},
    {"term": "Levee", "group": "river",
     "desc": "An embankment that confines high flow to a narrow channel, so flood water is deeper and faster and the floodplain no longer stores it."},
    {"term": "Channelization", "group": "river",
     "desc": "Straightening and deepening a stream so water moves faster and the flood arrives sooner at places downstream."},
    {"term": "River diversion for irrigation", "group": "water-use",
     "desc": "Takes water out of a river for farms, so little reaches the lake at its end, as happened to the Aral Sea."},
    {"term": "Groundwater pumping", "group": "water-use",
     "desc": "Withdraws water from an aquifer faster than recharge refills it, so the water table falls."},
    {"term": "Land subsidence", "group": "water-use",
     "desc": "The ground sinks as aquifer sediments compact after large amounts of groundwater are pumped out."},
]

# example river below a dam: station (km below the dam) -> bed lowering (m)
DOWNCUT = {0: 2.8, 2: 2.0, 5: 1.6, 10: 1.0, 20: 0.4, 30: 0.1, 40: 0.0}
# example aquifer: year -> (depth to water below land surface m, land-surface elevation m)
WELL = {1960: (12, 85.00), 1970: (18, 84.55), 1980: (27, 83.90), 1990: (38, 83.05),
        2000: (50, 82.10), 2010: (62, 81.20), 2020: (71, 80.50)}


# --------------------------------------------------------------------------- figures
def _pre(x):
    return 140.0 - 0.6 * x


def _fig_profile(figs, pool=152.0):
    import matplotlib.pyplot as plt
    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(8, 6), gridspec_kw={"height_ratios": [2.2, 1]})
    xs_up = np.linspace(-22, 0, 80)
    xs_dn = np.linspace(0, 40, 200)
    st = sorted(DOWNCUT)
    dc = np.interp(xs_dn, st, [DOWNCUT[k] for k in st])
    x_pool0 = (140.0 - pool) / 0.6          # where the pool surface meets the old bed
    xr = np.linspace(x_pool0, 0, 60)
    fill = 5.0 * (1 + xr / abs(x_pool0))     # sediment thickness: 5 m at the dam, 0 at the head of the reservoir
    ax.fill_between(xr, _pre(xr), pool, color=C_WATER_LIGHT, alpha=0.8, label="Reservoir water")
    ax.fill_between(xr, _pre(xr), _pre(xr) + fill, color=C_BROWN, alpha=0.75, label="Sediment trapped in the reservoir")
    ax.plot(xs_up, _pre(xs_up), color=C_INK, lw=1.6, ls="--")
    ax.plot(xs_dn, _pre(xs_dn), color=C_INK, lw=1.6, ls="--", label="Bed before the dam")
    ax.plot(xs_dn, _pre(xs_dn) - dc, color=C_ORANGE, lw=3, label="Bed now")
    ax.fill_between(xs_dn, _pre(xs_dn) - dc, _pre(xs_dn), color=C_ORANGE, alpha=0.25)
    ax.add_patch(Rectangle((-0.5, 138.5), 1.0, pool + 2 - 138.5, fc=C_ROCK, ec=C_INK, lw=1.2, zorder=5))
    ax.text(0, pool + 3.0, "dam", ha="center", fontsize=10, weight="bold")
    for k in (2, 5, 10, 20):
        y = _pre(k) - DOWNCUT[k]
        ax.plot([k], [y], "o", color=C_ORANGE, ms=7, mec=C_INK, zorder=6)
    ax.set_xlim(-24, 41)
    ax.set_ylim(106, 164)
    fig.tight_layout()
    ax.set_ylabel("Bed elevation (m)")
    ax2.bar(st, [DOWNCUT[k] for k in st], width=1.6, color=C_ORANGE, ec=C_INK)
    for k in st:
        ax2.text(k, DOWNCUT[k] + 0.12, f"{DOWNCUT[k]:g}", ha="center", fontsize=9)
    ax2.set_xlim(-24, 41)
    ax2.set_ylim(0, 3.6)
    ax2.set_ylabel("Bed lowered\n(m)")
    ax2.set_xlabel("Distance from the dam (km; negative = upstream)")
    ax.set_xticklabels([])
    ax.set_xlim(-24, 41)
    ax.set_title("River profile before and after a dam (example river)")
    ax.legend(loc="upper right", fontsize=9, frameon=True, framealpha=0.95)
    figs.save(fig, "dam-profile", alt="Long profile of a river with a dam at distance zero: a dashed line for the bed before the dam, a brown wedge of sediment piled up behind the dam under blue reservoir water, and a solid orange line showing the bed lowered most just below the dam and less farther downstream.",
              label="River profile with a dam", note="The dam traps sediment upstream; the sediment-poor water below it lowers the bed most close to the dam and less farther away.",
              generator="fw_course.lessons.dams_levees_pumping._fig_profile")


def _fig_levee(figs, Q, v, w_open, w_lev):
    import matplotlib.pyplot as plt
    fig, (a, b) = plt.subplots(1, 2, figsize=(8, 6), sharey=True)
    d_open = D.DERIVE["dpl_flood_depth_m"](Q, v, w_open)
    d_lev = D.DERIVE["dpl_flood_depth_m"](Q, v, w_lev)
    for ax, w, d, title, lev in ((a, w_open, d_open, "No levees", False), (b, w_lev, d_lev, "With levees", True)):
        ax.set_xlim(-260, 260)
        ax.set_ylim(-1.2, 9.5)
        ax.fill_between([-260, 260], -1.2, 0, color=C_SAND)
        ax.fill_between([-w / 2, w / 2], 0, d, color=C_WATER, alpha=0.75)
        if lev:
            for sgn in (-1, 1):
                x0 = sgn * (w / 2)
                ax.add_patch(Polygon([(x0, 0), (x0 + sgn * 6, 0), (x0 + sgn * 6 + sgn * 22, 0), (x0 + sgn * 6, d + 1.4), (x0, d + 1.4)],
                                     fc=C_BROWN, ec=C_INK, lw=1))
        ax.axhline(0, color=C_INK, lw=1)
        ax.annotate("", xy=(-w / 2, d + 0.3 + (1.6 if lev else 0)), xytext=(w / 2, d + 0.3 + (1.6 if lev else 0)),
                    arrowprops=dict(arrowstyle="<|-|>", color=C_INK, lw=1.4))
        ax.text(0, d + 0.6 + (1.6 if lev else 0), f"flood width {w:g} m", ha="center", fontsize=9.5)
        ax.annotate("", xy=(w / 2 - 10 if not lev else 0, d), xytext=(w / 2 - 10 if not lev else 0, 0),
                    arrowprops=dict(arrowstyle="<|-|>", color="white", lw=1.8))
        ax.text(0 if lev else w / 2 - 14, d / 2, f"{d:g} m", ha="right" if not lev else "center", va="center", fontsize=10,
                color="white", weight="bold", bbox=dict(boxstyle="round,pad=0.15", fc=C_WATER, ec="none"))
        ax.set_title(title)
        ax.set_xlabel("Distance across the valley (m)")
    a.set_ylabel("Height above the floodplain (m)")
    fig.suptitle(f"The same flood of {fnum(Q)} m³/s at the same speed ({v:g} m/s)", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    figs.save(fig, "levee-stage", alt=f"Two valley cross-sections of the same flood: without levees the water spreads {w_open:g} metres wide and is {d_open:g} metres deep, and with levees it is squeezed to {w_lev:g} metres wide and is {d_lev:g} metres deep, with brown embankments on each side.",
              label="A flood with and without levees", note="Depth = discharge / (velocity x width): squeezing the same flow into a narrower width makes it deeper.",
              generator="fw_course.lessons.dams_levees_pumping._fig_levee")


def _fig_wells(figs):
    import matplotlib.pyplot as plt
    fig, (top, bot) = plt.subplots(2, 1, figsize=(8, 6), sharex=True)
    yrs = sorted(WELL)
    dtw = [WELL[y][0] for y in yrs]
    elev = [WELL[y][1] for y in yrs]
    top.plot(yrs, dtw, "o-", color=C_WATER, lw=2.6, ms=8)
    top.invert_yaxis()
    top.set_ylabel("Depth to water\nbelow surface (m)")
    top.set_title("Water table and land surface at one monitored well (example data)")
    top.grid(True, alpha=0.3)
    top.text(1962, 60, "deeper water =\nwater table falling", fontsize=9.5)
    bot.plot(yrs, elev, "s--", color=C_ORANGE, lw=2.6, ms=8)
    bot.set_ylabel("Land-surface\nelevation (m)")
    bot.set_xlabel("Year of survey")
    bot.grid(True, alpha=0.3)
    bot.text(1962, 81.2, "land surface sinking", fontsize=9.5)
    bot.set_ylim(79.8, 85.6)
    fig.tight_layout()
    figs.save(fig, "water-level-subsidence", alt="Two stacked line plots from 1960 to 2020 for one example well: depth to water increasing from 12 to 71 metres, and land-surface elevation decreasing from 85 to 80.5 metres.",
              label="Falling water table, sinking land", note="Both lines move together: as the water table drops and the aquifer is drained, the ground above it settles.",
              generator="fw_course.lessons.dams_levees_pumping._fig_wells")


# --------------------------------------------------------------------------- build
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The river profile shows sediment trapped and the bed cut down, the levee pair shows why the same flood gets deeper, and the well plot ties pumping to sinking land.")

    cap, sed = 120e6, 0.8e6        # reservoir capacity m3, sediment delivered m3/yr
    yrs_fill = dpl_years_to_fill(cap, sed)
    t_mid = 40
    left = dpl_capacity_left(cap, sed, t_mid)
    pct_left = left / cap * 100
    y0, y1 = 1960, 2020
    sub_total = WELL[y0][1] - WELL[y1][1]
    sub_rate = dpl_subsidence_rate_cm_yr(WELL[y0][1], WELL[y1][1], y1 - y0)
    draw = dpl_drawdown_m(WELL[y0][0], WELL[y1][0])
    wt0 = dpl_water_table_elev_m(WELL[y0][1], WELL[y0][0])
    wt1 = dpl_water_table_elev_m(WELL[y1][1], WELL[y1][0])
    wt_fall = wt0 - wt1
    if abs(wt_fall - (draw + sub_total)) > 1e-9:
        raise Refuse("water-table elevation fall must equal depth change plus subsidence")
    Qf, vf, wo, wl = 1500, 2.5, 300, 100
    ex.facts = {"years_to_fill": yrs_fill, "capacity_left_after_40yr_m3": left, "pct_left": pct_left,
                "subsidence_total_m": sub_total, "water_table_elev_1960_m": wt0, "water_table_elev_2020_m": wt1, "water_table_elev_fall_m": wt_fall, "subsidence_rate_cm_yr": sub_rate, "drawdown_m": draw,
                "flood_depth_open_m": D.DERIVE["dpl_flood_depth_m"](Qf, vf, wo),
                "flood_depth_leveed_m": D.DERIVE["dpl_flood_depth_m"](Qf, vf, wl)}

    _fig_profile(ctx.figs)
    _fig_levee(ctx.figs, Qf, vf, wo, wl)
    _fig_wells(ctx.figs)

    ex.worked_examples.append(worked_example(
        "How long until a reservoir fills with sediment?",
        f"A reservoir (example numbers) can hold {fnum(cap / 1e6)} million m³ of water. The river delivers {fnum(sed / 1e6, 1)} million m³ of sediment into it each year, and the sediment stays there. "
        "How many years until the reservoir is full of sediment, and how much storage is left after 40 years?",
        ["Sediment fills the reservoir at a steady yearly volume, so the time to fill is capacity divided by the yearly sediment volume, with both in the same units.",
         f"Years to fill = {fnum(cap / 1e6)} million m³ / {fnum(sed / 1e6, 1)} million m³ per year = {fnum(yrs_fill)} years.",
         f"After {t_mid} years the sediment volume is {fnum(sed / 1e6, 1)} x {t_mid} = {fnum(sed * t_mid / 1e6)} million m³.",
         f"Storage left = {fnum(cap / 1e6)} - {fnum(sed * t_mid / 1e6)} = {fnum(left / 1e6)} million m³, which is {pct_left:.0f}% of the original capacity.",
         "The dam works as a trap: the sediment that fills the reservoir is exactly the sediment the river below no longer receives."],
        cite_terms=["dam", "reservoir", "sediment", "siltation"],
        computed={"kind": "dpl_years_to_fill", "inputs": {"capacity_m3": cap, "sediment_m3_per_yr": sed}, "answer": yrs_fill}))

    ex.worked_examples.append(worked_example(
        "Sinking land above a pumped aquifer",
        f"A benchmark above an aquifer was surveyed at {WELL[y0][1]:.2f} m above sea level in {y0} and at {WELL[y1][1]:.2f} m in {y1}. "
        f"A monitoring well showed the water {WELL[y0][0]} m below the surface in {y0} and {WELL[y1][0]} m below the surface in {y1}. "
        "How far did the land sink, at what average rate, and how far did the water-table elevation fall?",
        [f"Subsidence is the drop in land-surface elevation: {WELL[y0][1]:.2f} - {WELL[y1][1]:.2f} = {sub_total:.2f} m.",
         f"The time span is {y1} - {y0} = {y1 - y0} years, so the average rate is {sub_total:.2f} m / {y1 - y0} years = {sub_total / (y1 - y0):.3f} m per year.",
         f"Convert to centimetres (1 m = 100 cm): {sub_total / (y1 - y0):.3f} x 100 = {sub_rate:.1f} cm per year.",
         f"The water-table elevation is the land-surface elevation minus the depth to water. In {y0}: {WELL[y0][1]:.2f} - {WELL[y0][0]} = {wt0:.2f} m. In {y1}: {WELL[y1][1]:.2f} - {WELL[y1][0]} = {wt1:.2f} m. So the water table fell by {wt0:.2f} - {wt1:.2f} = {wt_fall:.2f} m in elevation.",
         f"The depth to water grew by {WELL[y1][0]} - {WELL[y0][0]} = {draw} m, which is {draw} m measured from the land surface. That is smaller than the {wt_fall:.2f} m fall in elevation because the land surface itself sank {sub_total:.2f} m ({draw} + {sub_total:.2f} = {wt_fall:.2f}). A bigger depth-to-water number means a LOWER water table.",
         "The two changes go together: pumping removed water faster than recharge refilled it, and the drained sediments compacted, so the ground settled."],
        cite_terms=["land subsidence", "groundwater", "pumping", "compaction"],
        computed={"kind": "dpl_subsidence_rate_cm_yr", "inputs": {"elev_start_m": WELL[y0][1], "elev_end_m": WELL[y1][1], "years": y1 - y0}, "answer": sub_rate}))

    # 1: years to fill (computed, sensible distractors)
    c1, s1 = 90_000_000, 450_000
    a1 = dpl_years_to_fill(c1, s1)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-1", "Reservoir lifetime",
        f"A reservoir can store {fnum(c1)} m³. A river carries {fnum(s1)} m³ of sediment into it each year and the sediment all settles there. "
        "About how many years until the reservoir is completely filled with sediment?",
        a1, [(s1 / c1 * 100, "Gave the percent of capacity lost each year (0.5%). The question asks how many years until all of it is lost."),
             (c1 / (s1 / 10), "Misread the sediment rate as 45,000 m³ per year, a factor of ten too small, so the answer is ten times too long."),
             (s1 / c1, "Inverted the ratio. Years to fill = capacity divided by the yearly sediment volume.")],
        lambda v: f"{v:,.3g} years" if v < 100 else f"{fnum(v)} years", f"Years = {fnum(c1)} / {fnum(s1)} = {fnum(a1)} years.",
        "application", rng, computed={"kind": "dpl_years_to_fill", "inputs": {"capacity_m3": c1, "sediment_m3_per_yr": s1}, "answer": a1},
        cite_terms=["reservoir", "siltation", "sediment"]))

    # 2: bed lowering below a dam (computed, unit pinned)
    b0, b1, yy = 118.0, 116.6, 28
    a2 = dpl_downcut_cm_yr(b0, b1, yy)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-2", "Downcutting below a dam",
        f"At a gauge 5 km below a dam, the river bed was at {b0} m elevation before the dam. It is now at {b1} m, and the dam was finished {yy} years ago. "
        "What is the average rate of bed lowering in centimetres per year?",
        a2, [(dpl_downcut_cm_yr(b0, b1, 1) / 100, "Left the answer in metres of total lowering, not a rate per year in centimetres."),
             ((b0 - b1) / yy, "Left the rate in metres per year. The question asks for centimetres, so multiply by 100."),
             ((b0 - b1) * 100, "Gave the total lowering in centimetres and forgot to divide by the number of years.")],
        lambda v: f"{v:g} cm per year" if v >= 0.1 else f"{v:.2f} cm per year", f"Total lowering = {b0} - {b1} = {b0 - b1:.1f} m = {(b0 - b1) * 100:.0f} cm. Rate = {(b0 - b1) * 100:.0f} / {yy} = {a2:g} cm per year.",
        "application", rng, computed={"kind": "dpl_downcut_cm_yr", "inputs": {"bed_before_m": b0, "bed_after_m": b1, "years": yy}, "answer": a2},
        cite_terms=["dam", "downcutting", "sediment"]))

    # 3: subsidence rate (computed)
    e0, e1, n3 = 62.40, 60.15, 30
    a3 = dpl_subsidence_rate_cm_yr(e0, e1, n3)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-3", "How fast is it sinking?",
        f"A survey marker over a heavily pumped aquifer was {e0:.2f} m above sea level in 1990 and {e1:.2f} m above sea level in 2020. "
        "What was the average rate of land subsidence, in centimetres per year?",
        a3, [(a3 / 100, "Left the rate in metres per year. The question asks for centimetres, so multiply by 100."),
             ((e0 - e1) * 100, "Gave the total drop in centimetres and forgot to divide by the 30 years."),
             (a3 * 10, "Converted metres to millimetres but still called it centimetres. 1 m is 100 cm, not 1,000.")],
        lambda v: f"{v:g} cm per year", f"Drop = {e0:.2f} - {e1:.2f} = {e0 - e1:.2f} m = {(e0 - e1) * 100:.0f} cm. Rate = {(e0 - e1) * 100:.0f} / {n3} = {a3:g} cm per year.",
        "application", rng, computed={"kind": "dpl_subsidence_rate_cm_yr", "inputs": {"elev_start_m": e0, "elev_end_m": e1, "years": n3}, "answer": a3},
        cite_terms=["land subsidence", "groundwater", "pumping"]))

    # 4: drawdown direction and size (string key from computed value)
    d0, d1 = 18, 46
    dd = dpl_drawdown_m(d0, d1)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-4", "Read a well record",
        f"In a pumped area, a well record shows the depth to water below the land surface was {d0} m in 1995 and {d1} m in 2015. "
        "Assume the land surface did not move. What happened to the water table between 1995 and 2015?",
        f"It fell by {dd} m.", [
            (f"It rose by {dd} m.", "Read the bigger number as higher water. Depth to water is measured DOWN from the surface, so a bigger depth means a lower water table."),
            (f"It fell by {d0 + d1} m.", "Added the two depths. The change is the difference between them, not the sum."),
            (f"It fell by {dd / 20:g} m.", "Gave the yearly rate over the 20 years (1.4 m per year) instead of the total fall.")],
        f"Depth to water increased from {d0} m to {d1} m, so the water table dropped {d1} - {d0} = {dd} m. That is the same as {dd / 20:g} m per year.",
        "application", rng, computed={"kind": "dpl_drawdown_m", "inputs": {"depth_to_water_before_m": d0, "depth_to_water_after_m": d1}, "answer": dd},
        cite_terms=["groundwater pumping", "water table", "depletion"]))

    # 5: matching from the vetted table
    idx = {r["term"]: i for i, r in enumerate(EFFECTS)}
    ex.checkpoints.append(match_item(f"{SLUG}-calc-5", "Structure and effect", EFFECTS, idx["Dam"], rng,
                                     lead="Which structure does this describe?", cite_terms=["dam", "sediment", "downcutting"]))

    # 6: Aral Sea area lost (computed)
    a_before, pct_left6 = 68_000, 10
    a6 = dpl_area_lost_km2(a_before, pct_left6)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-6", "The Aral Sea",
        f"In the 1960s the Aral Sea covered about {fnum(a_before)} km². After the rivers that fed it were diverted for irrigation, it shrank to about {pct_left6}% of that area by 2007. "
        "About how many square kilometres of lake surface were lost?",
        a6, [(a_before * pct_left6 / 100, "Gave the area that REMAINED (10%). The question asks how much was lost."),
             (a_before - pct_left6, "Subtracted 10 km² instead of 10 percent of the area."),
             (a_before * 10, "Multiplied by 10 instead of taking 10 percent.")],
        lambda v: f"{fnum(v)} km²", f"Remaining = 68,000 x 0.10 = {fnum(a_before * pct_left6 / 100)} km². Lost = {fnum(a_before)} - {fnum(a_before * pct_left6 / 100)} = {fnum(a6)} km².",
        "application", rng, computed={"kind": "dpl_area_lost_km2", "inputs": {"area_before_km2": a_before, "percent_remaining": pct_left6}, "answer": a6},
        cite_terms=["Aral Sea", "diversion", "irrigation"]))

    # 7: levee flood depth (computed with the simplification stated)
    Q7, v7, w_open7, w_lev7 = 2000, 2.5, 400, 160
    d_lev = D.DERIVE["dpl_flood_depth_m"](Q7, v7, w_lev7)
    d_open = D.DERIVE["dpl_flood_depth_m"](Q7, v7, w_open7)
    area7 = Q7 / v7
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-7", "Between the levees",
        f"A flood carries {fnum(Q7)} m³/s at a speed of {v7} m/s. Treat the flooded cross-section as a rectangle and assume the speed stays the same. "
        f"Without levees the water spreads {w_open7} m wide. With levees it is confined to {w_lev7} m. Use area = discharge / velocity and depth = area / width. How deep is the flood between the levees?",
        d_lev, [(d_open, "Gave the depth without levees (spread over 400 m). The levees confine the water to 160 m, which is narrower and so deeper."),
                (Q7 / w_lev7, "Divided the discharge by the width and never divided by the velocity. Depth = (Q / v) / width."),
                (area7 / ((w_open7 + w_lev7) / 2), "Used the average of the two widths (280 m). The water is confined to the levee width only.")],
        lambda v: f"{v:.1f} m", f"Area = {fnum(Q7)} / {v7} = {area7:g} m². Depth = {area7:g} / {w_lev7} = {d_lev:.1f} m, compared with {d_open:.1f} m when the water could spread out.",
        "transfer", rng, computed={"kind": "dpl_flood_depth_m", "inputs": {"discharge_m3s": Q7, "velocity_ms": v7, "width_m": w_lev7}, "answer": d_lev},
        cite_terms=["levee", "flood", "confine"]))
    return ex
