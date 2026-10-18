"""fw-karst-hydrology: sinking streams, conduit and diffuse flow, karst springs, dye tracing, vulnerability.

Scope 3.g.vi (karst hydrology, disappearing streams, springs) and 3.k.iv (tracer studies).
Supported by the local source pages Karst, Karst_spring, Losing_stream, Dye_tracing, Sinkhole and
Aquifer (Wikipedia):
  * water in karst aquifers flows through open conduits as underground streams;
  * a main feature of karst springs is that water is carried rapidly by caverns, so there is minimal
    filtering, and springs respond quickly to storms (emerging within days of precipitation);
  * a losing (disappearing) stream sinks into the ground and may rise again further down-valley;
  * dye tracing follows a flow path by putting dye in at one point and timing its arrival at another;
  * a 2027-season practice paper asks why karst wells can be unsafe: water runs unimpeded through
    cavernous, highly permeable rock, so contaminants are not filtered.
Dye-trace conventions: velocity = straight-line distance / time since injection; "first arrival" is the first
sample with dye, "peak" the sample with the highest concentration. Lag time = peak of rainfall to peak of flow.
"""
from __future__ import annotations

import numpy as np
from matplotlib.patches import Polygon, FancyArrowPatch

from app.services.fw_course import derive as D
from app.services.fw_course.common import (
    C_BROWN, C_GREEN, C_INK, C_ORANGE, C_PURPLE, C_RED, C_ROCK, C_ROCK_LIGHT, C_SAND, C_WATER, C_WATER_LIGHT,
    BuildCtx, LessonExtras, Refuse, fnum, match_item, numeric_choices, checkpoint, worked_example,
)
from app.services.fw_course.derive import derive

SLUG = "fw-karst-hydrology"


# ----------------------------------------------------------------------------- formulas
@derive("kh_velocity_m_per_h")
def velocity_m_per_h(distance_km: float, time_h: float) -> float:
    """Straight-line distance (km converted to m) divided by time (hours)."""
    return distance_km * 1000.0 / time_h


@derive("kh_travel_time_h")
def travel_time_h(distance_km: float, velocity_m_per_h: float) -> float:
    return distance_km * 1000.0 / velocity_m_per_h


@derive("kh_clock_lag_h")
def clock_lag_h(day1: int, hour1: float, day2: int, hour2: float) -> float:
    """Hours from (day1, hour1) to (day2, hour2): lag from the peak of rainfall to the peak of flow."""
    return (day2 * 24 + hour2) - (day1 * 24 + hour1)


@derive("kh_peak_time")
def peak_time(times: list, conc: list) -> float:
    """Time of the highest concentration; refuses if two samples tie for the maximum."""
    m = max(conc)
    if conc.count(m) != 1:
        raise ValueError("tie for peak")
    return times[conc.index(m)]


@derive("kh_first_arrival")
def first_arrival(times: list, conc: list) -> float:
    for t, c in zip(times, conc):
        if c > 0:
            return t
    raise ValueError("no dye detected")


@derive("kh_sand_travel_days")
def sand_travel_days(distance_m: float, K: float, i: float, n: float) -> float:
    """Days to travel a distance at the seepage velocity v = K i / n of a granular aquifer."""
    return distance_m / (K * i / n)


TERMS = [
    {"term": "Swallow hole (ponor)", "group": "surface",
     "desc": "An opening in a karst area where a surface stream sinks underground."},
    {"term": "Karst spring", "group": "surface",
     "desc": "A spring where water that has travelled through a karst system emerges, often from a cave or conduit, after rapid underground flow."},
    {"term": "Losing stream", "group": "surface",
     "desc": "A stream that loses water to the ground as it flows downstream and may disappear completely underground."},
    {"term": "Conduit flow", "group": "flow",
     "desc": "Fast groundwater flow through open cave passages and enlarged fractures, like an underground stream."},
    {"term": "Diffuse flow", "group": "flow",
     "desc": "Slow groundwater flow through the tiny pores and narrow fractures of the rock itself."},
    {"term": "Dye tracing", "group": "flow",
     "desc": "Adding a harmless dye at a sinking stream or sinkhole and timing when it appears at springs or wells to map underground flow paths."},
]


# ----------------------------------------------------------------------------- figures
def _trace_map(figs, swallow, spring, dist_km) -> None:
    fig, ax = figs.new(8, 6)
    ax.set_xlim(0, 6)
    ax.set_ylim(0, 6)
    ax.set_aspect("equal")
    ax.add_patch(Polygon([(0, 0), (6, 0), (6, 1.0), (4.6, 1.15), (3.4, 1.05), (2.0, 0.8), (0, 0.9)], fc=C_ROCK_LIGHT, ec="none", zorder=1))
    ax.add_patch(Polygon([(0, 0.9), (2.0, 0.8), (3.4, 1.05), (4.6, 1.15), (6, 1.0), (6, 6), (0, 6)], fc="#f1ead6", ec="none", zorder=1))
    ax.text(5.9, 0.35, "Shale (not karst)", ha="right", fontsize=9.5, color=C_INK, zorder=3)
    ax.text(0.15, 5.78, "Limestone (karst)", ha="left", fontsize=9.5, color=C_INK, weight="bold", zorder=3)
    # sinking stream and dry valley
    ax.plot([0, 0.4, 0.7, swallow[0]], [5.6, 5.2, 4.9, swallow[1]], color=C_WATER, lw=3.2, zorder=4, solid_capstyle="round")
    ax.plot([swallow[0], 1.1, 1.5, 2.1, 2.9], [swallow[1], 3.6, 2.5, 1.8, 1.25], color=C_WATER, lw=1.8, ls=(0, (2, 3)), zorder=3)
    ax.text(0.75, 5.35, "Surface stream\n(flowing)", fontsize=9.5, color=C_WATER, weight="bold", ha="left", zorder=6,
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    ax.text(0.12, 2.55, "Dry valley:\nstream is now\nunderground", fontsize=9, color=C_WATER, ha="left", va="center", zorder=6,
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    # sinkholes
    for x, y in ((1.8, 5.1), (2.4, 4.6), (3.9, 4.3), (4.7, 3.2), (3.5, 2.9), (2.2, 2.1), (4.9, 4.9)):
        ax.add_patch(plt_circle(x, y, 0.07))
    # dye trace
    ax.add_patch(FancyArrowPatch(swallow, spring, arrowstyle="-|>", mutation_scale=18, lw=2.8, color=C_RED, zorder=7, linestyle=(0, (5, 2))))
    ax.plot(*swallow, marker="v", ms=13, color=C_INK, mfc=C_ORANGE, zorder=9)
    ax.plot(*spring, marker="o", ms=13, color=C_INK, mfc=C_WATER, zorder=9)
    ax.text(swallow[0] + 0.15, swallow[1] + 0.18, "Swallow hole\n(dye put in here)", fontsize=9.5, weight="bold", ha="left", zorder=10,
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#888888", lw=0.6))
    ax.text(spring[0] + 0.2, spring[1] + 0.1, "Karst spring\n(dye sampled here)", fontsize=9.5, weight="bold", ha="left", zorder=10,
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#888888", lw=0.6))
    mx, my = (swallow[0] + spring[0]) / 2, (swallow[1] + spring[1]) / 2
    ax.text(mx + 0.3, my + 0.35, f"dye trace\n{dist_km:g} km straight line", color=C_RED, fontsize=9.5, weight="bold", rotation=0, ha="left", zorder=10,
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9))
    # spring run and river
    ax.plot([spring[0], 4.2, 5.0, 6.0], [spring[1], 0.9, 0.7, 0.55], color=C_WATER, lw=3.2, zorder=4, solid_capstyle="round")
    ax.text(5.9, 0.7, "River", fontsize=9, color=C_WATER, ha="right", weight="bold", zorder=6)
    ax.plot([0.4, 1.4], [0.35, 0.35], color=C_INK, lw=3)
    ax.text(0.9, 0.5, "1 km", ha="center", fontsize=9)
    ax.add_patch(FancyArrowPatch((5.55, 5.0), (5.55, 5.6), arrowstyle="-|>", mutation_scale=15, lw=2, color=C_INK))
    ax.text(5.55, 5.7, "N", ha="center", fontsize=11, weight="bold")
    ax.set_xlabel("East (km)")
    ax.set_ylabel("North (km)")
    ax.set_title("A sinking stream, a dye trace and a karst spring")
    figs.save(fig, "trace-map",
              alt=f"Map of a limestone area: a surface stream sinks at a swallow hole, a dry valley continues downstream, sinkholes dot the plateau, and a red dashed arrow marks a {dist_km:g} kilometre dye trace from the swallow hole to a karst spring at the limestone and shale contact, where a stream runs to a river.",
              label="Map of a dye trace", note="Dye put into the sinking stream was timed at the spring; the dashed arrow is the straight line between the two points, not the winding cave path.",
              generator="fw_course.lessons.karst_hydrology._trace_map")


def plt_circle(x, y, r):
    from matplotlib.patches import Circle
    return Circle((x, y), r, fc="#8d7b68", ec=C_INK, lw=1, zorder=5)


def _breakthrough(figs, times, conc, dist_km) -> tuple[float, float]:
    t1 = first_arrival(times, conc)
    tp = peak_time(times, conc)
    fig, ax = figs.new(8, 6)
    ax.plot(times, conc, marker="o", color=C_PURPLE, lw=2.4, ms=7, zorder=4)
    ax.fill_between(times, 0, conc, color=C_PURPLE, alpha=0.12)
    ax.axvline(t1, color=C_ORANGE, lw=1.8, ls="--")
    ax.axvline(tp, color=C_RED, lw=1.8, ls=":")
    ax.text(t1 - 0.8, max(conc) * 0.88, f"first arrival\n{t1:g} h", color=C_ORANGE, fontsize=9.5, weight="bold", ha="right")
    ax.text(tp + 1.5, max(conc) * 1.0, f"peak\n{tp:g} h", color=C_RED, fontsize=9.5, weight="bold", ha="left", va="top")
    ax.set_xlabel("Time since the dye was put in (hours)")
    ax.set_ylabel("Dye concentration at the spring (ppb)")
    ax.set_xlim(0, max(times) + 2)
    ax.set_ylim(0, max(conc) * 1.15)
    ax.set_title("Dye arriving at the spring (breakthrough curve)")
    figs.save(fig, "breakthrough-curve",
              alt=f"Line chart of dye concentration at a spring against hours since injection: no dye until {t1:g} hours, a peak at {tp:g} hours, then a long tail as the dye clears over about two days.",
              label="Dye breakthrough curve", note="The first sample with dye marks the fastest path; the highest sample marks where most of the dye travelled.",
              generator="fw_course.lessons.karst_hydrology._breakthrough")
    return t1, tp


def _gamma_curve(t, t0, tp, base, amp):
    x = np.clip(t - t0, 0, None)
    return base + amp * (x / tp) * np.exp(1 - x / tp)


def _hydrographs(figs, t0, tp_k, tp_d) -> tuple[float, float]:
    t = np.arange(0, 97, 1.0)
    karst = _gamma_curve(t, t0, tp_k, 8, 50)
    diffuse = _gamma_curve(t, t0, tp_d, 12, 10)
    rain_h = np.where((t >= 0) & (t <= 4), np.array([4, 7, 9, 7, 4] + [0] * 92)[:len(t)], 0)
    rain_peak = float(t[int(np.argmax(rain_h))])
    kp = float(t[int(np.argmax(karst))])
    dp = float(t[int(np.argmax(diffuse))])
    lag_k = kp - rain_peak
    lag_d = dp - rain_peak
    fig, (axr, ax) = figs.new(8, 6, nrows=2, sharex=True, gridspec_kw={"height_ratios": [1, 3]})
    fig.set_size_inches(8, 6)
    axr.bar(t, rain_h, width=0.9, color=C_WATER)
    axr.invert_yaxis()
    axr.set_ylabel("Rain\n(mm/h)")
    axr.spines["bottom"].set_visible(False)
    axr.tick_params(bottom=False)
    ax.plot(t, karst, color=C_RED, lw=2.6, label="Spring A (conduit flow)")
    ax.plot(t, diffuse, color=C_GREEN, lw=2.6, ls="--", label="Spring B (diffuse flow)")
    ax.plot([kp], [karst.max()], "o", color=C_RED, ms=8)
    ax.plot([dp], [diffuse.max()], "o", color=C_GREEN, ms=8)
    ax.axvline(rain_peak, color=C_WATER, lw=1.2, ls=":")
    ax.text(rain_peak + 1, 66, "peak of rainfall", fontsize=9, color=C_WATER, va="center")
    ax.annotate(f"lag = {lag_k:g} h", xy=(kp, karst.max()), xytext=(kp + 8, karst.max() - 2), fontsize=9.5, weight="bold", color=C_RED,
                arrowprops=dict(arrowstyle="-", color=C_RED))
    ax.annotate(f"lag = {lag_d:g} h", xy=(dp, diffuse.max()), xytext=(dp + 6, diffuse.max() + 9), fontsize=9.5, weight="bold", color=C_GREEN,
                arrowprops=dict(arrowstyle="-", color=C_GREEN))
    ax.set_xlabel("Hours since the storm began")
    ax.set_ylabel("Spring discharge (L/s)")
    ax.set_xlim(0, 96)
    ax.set_ylim(0, 70)
    ax.legend(loc="upper right", fontsize=9)
    fig.suptitle("Two springs answer the same storm: example hydrographs", fontsize=11.5, weight="bold")
    fig.subplots_adjust(top=0.90, hspace=0.06)
    figs.save(fig, "spring-hydrographs",
              alt=f"Rainfall bars above two spring hydrographs: a conduit-flow spring that jumps to a high sharp peak {lag_k:g} hours after the rain peak, and a diffuse-flow spring with a small broad rise peaking {lag_d:g} hours after.",
              label="Two spring hydrographs", note="Example curves, not measurements: lag time is measured from the peak of rainfall to the peak of spring discharge.",
              generator="fw_course.lessons.karst_hydrology._hydrographs")
    return lag_k, lag_d


# ----------------------------------------------------------------------------- lesson
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The map follows a stream into the ground and out at a spring, the breakthrough curve turns the dye trace into speeds, and the hydrographs show how fast conduit springs react to rain.")

    # one dye trace: 4.0 km, 3-4-5 geometry
    swallow, spring = (1.0, 4.4), (3.4, 1.2)
    dist_km = float(np.hypot(spring[0] - swallow[0], spring[1] - swallow[1]))
    times = [0, 4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 44, 48]
    conc = [0, 0, 0, 0, 3.0, 11.0, 8.0, 5.0, 3.0, 1.5, 0.6, 0.2, 0]
    _trace_map(ctx.figs, swallow, spring, dist_km)
    t1, tp = _breakthrough(ctx.figs, times, conc, dist_km)
    lag_k, lag_d = _hydrographs(ctx.figs, 2, 9, 48)
    v1 = velocity_m_per_h(dist_km, t1)
    vp = velocity_m_per_h(dist_km, tp)
    sand_v = 0.5
    ratio = v1 * 24 / sand_v
    ex.facts = {"distance_km": dist_km, "first_arrival_h": t1, "peak_h": tp, "v_first_m_per_h": v1, "v_peak_m_per_h": vp,
                "lag_conduit_h": lag_k, "lag_diffuse_h": lag_d, "ratio_vs_sand": ratio}

    ex.worked_examples.append(worked_example(
        "Time a dye trace",
        f"A stream sinks into a swallow hole. A harmless dye is put into the hole and sampled every 4 hours at a karst spring {dist_km:.1f} km away in a straight line. No dye is found until hour {t1:g}, and the highest concentration is at hour {tp:g}. "
        "Find the groundwater velocity from the first arrival and from the peak, and compare it with a sand aquifer in which water moves 0.5 m per day.",
        [f"Velocity is distance divided by time. First convert the distance to metres: {dist_km:.1f} km = {dist_km * 1000:.0f} m.",
         f"First-arrival velocity: {dist_km * 1000:.0f} m / {t1:g} h = {v1:.0f} m per hour. This is the speed of the fastest dye, along the most direct open passages.",
         f"Peak velocity: {dist_km * 1000:.0f} m / {tp:g} h = {vp:.0f} m per hour. This is the speed of the main body of dye.",
         f"As a distance per day the first-arrival speed is {v1:.0f} x 24 = {v1 * 24:,.0f} m per day, which is {ratio:,.0f} times faster than the 0.5 m per day of the sand aquifer.",
         "Such speeds are only possible in open conduits, which is why karst water gets little chance to be filtered and why a spill can reach a spring in a day."],
        cite_terms=["dye tracing", "conduit", "karst spring", "swallow hole"],
        computed={"kind": "kh_velocity_m_per_h", "inputs": {"distance_km": dist_km, "time_h": t1}, "answer": v1}))

    ex.worked_examples.append(worked_example(
        "Compare two spring hydrographs",
        f"A storm has its peak rainfall at hour {2:g} of the record. Spring A (conduit flow) reaches its peak discharge at hour {2 + 9:g}; Spring B (diffuse flow) peaks at hour {2 + 48:g}. Find each lag time and say what it shows.",
        [f"Lag time is the time from the peak of rainfall to the peak of discharge.",
         f"Spring A: {2 + 9:g} - {2:g} = {lag_k:g} hours.",
         f"Spring B: {2 + 48:g} - {2:g} = {lag_d:g} hours.",
         f"Spring A responds {lag_d / lag_k:.1f} times faster, because storm water reaches it through open conduits within hours.",
         "Spring B's water seeps through tiny pores and fractures, so the storm signal arrives late and is spread out; this is why a karst spring is quick to pick up a contaminant too."],
        cite_terms=["karst spring", "lag", "conduit flow"],
        computed={"kind": "kh_clock_lag_h", "inputs": {"day1": 0, "hour1": 2, "day2": 0, "hour2": 11}, "answer": lag_k}))

    # calc-1 leading-edge velocity
    d1, tf, tpk = 3.0, 15, 24
    a = velocity_m_per_h(d1, tf)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-1", "Dye velocity (first arrival)",
        f"Dye is put into a sinkhole. The straight-line distance to a spring is {d1} km. Dye is first detected at the spring {tf} hours after injection and reaches its peak concentration {tpk} hours after injection. What is the velocity of the leading edge of the dye (distance / time to first arrival), in metres per hour?",
        a, [(d1 / tf, "Did not convert kilometres to metres; the answer is asked in metres per hour."),
            (velocity_m_per_h(d1, tpk), "Used the time of PEAK concentration; the leading edge is timed by the FIRST arrival."),
            (tf / d1, "Divided time by distance (hours per km); velocity is distance divided by time.")],
        lambda v: f"{v:.3g} m/h", f"{d1} km = {d1 * 1000:.0f} m. Velocity = {d1 * 1000:.0f} / {tf} = {a:.0f} m per hour.",
        "application", rng, computed={"kind": "kh_velocity_m_per_h", "inputs": {"distance_km": d1, "time_h": tf}, "answer": a},
        cite_terms=["dye tracing", "karst spring"]))

    # calc-2 time for a spill to reach a spring
    d2, v2 = 6.0, 300
    a = travel_time_h(d2, v2)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-2", "Time for a spill to arrive",
        f"A chemical spill enters a sinking stream a town spring, and the travel distance along the stream route to the spring is {d2} km. Earlier dye tests on this route showed the main body of dye moves at {v2} m per hour. If the spill travels at the same speed, how many hours until it reaches the spring?",
        a, [(d2 / v2, "Did not convert kilometres to metres before dividing by metres per hour."),
            (d2 * 1000 * v2, "Multiplied distance by speed; time is distance divided by speed."),
            (d2 * 1000 / v2 * 24, "Treated 300 m per HOUR as 300 m per DAY (20 days = 480 hours); the speed is per hour.")],
        lambda v: f"{v:.3g} hours" if v < 1 else f"{fnum(v)} hours", f"{d2} km = {d2 * 1000:.0f} m. Time = {d2 * 1000:.0f} / {v2} = {a:.0f} hours.",
        "application", rng, computed={"kind": "kh_travel_time_h", "inputs": {"distance_km": d2, "velocity_m_per_h": v2}, "answer": a},
        cite_terms=["conduit flow", "swallow hole", "karst spring"]))

    # calc-3 same distance in a sand aquifer
    dm, K3, i3, n3 = 3000, 50, 0.003, 0.30
    a = sand_travel_days(dm, K3, i3, n3)
    v_sand = K3 * i3 / n3
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-3", "Karst versus sand",
        f"In a karst conduit, dye covers {fnum(dm)} m in about 15 hours. In a sand aquifer the seepage velocity is v = K x i / n, with K = {K3} m/day, hydraulic gradient i = {i3} and porosity n = {n3}. How many days would water need to travel the same {fnum(dm)} m through the sand?",
        a, [(dm * v_sand, "Multiplied distance by velocity; time is distance divided by velocity."),
            (dm / 1000 / v_sand, "Used kilometres for the distance but metres per day for the velocity."),
            (dm / v_sand / 24, "Divided by 24 as if the answer were in hours; the velocity is in metres per DAY.")],
        lambda v: f"{fnum(v)} days" if v >= 1 else f"{v:.2f} days", f"v = {K3} x {i3} / {n3} = {v_sand:.1f} m per day. Time = {fnum(dm)} / {v_sand:.1f} = {fnum(a)} days, about {a / 365:.0f} years, against 15 hours in the conduit.",
        "application", rng, computed={"kind": "kh_sand_travel_days", "inputs": {"distance_m": dm, "K": K3, "i": i3, "n": n3}, "answer": a},
        cite_terms=["conduit flow", "diffuse flow", "karst aquifer"]))

    # calc-4 lag across midnight
    d_r, h_r, d_s, h_s = 2, 22, 3, 7
    a = clock_lag_h(d_r, h_r, d_s, h_s)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-4", "Lag time at a spring",
        f"Rainfall from a storm peaks on Day {d_r} at {h_r}:00 (10 pm). The discharge of a karst spring peaks on Day {d_s} at 0{h_s}:00 (7 am). Taking lag time as the time from the peak of rainfall to the peak of spring discharge, what is the lag time in hours?",
        a, [(h_r - h_s, "Subtracted the clock times without allowing for the change of day."),
            ((d_s - d_r) * 24, "Counted whole days only (one day = 24 hours) and ignored the clock times."),
            (a + 24, "Added an extra 24 hours; the peaks are only one midnight apart.")],
        lambda v: f"{v:g} hours", f"From {h_r}:00 on Day {d_r} to midnight is 2 hours; midnight to {h_s}:00 on Day {d_s} is {h_s} hours. Lag = 2 + {h_s} = {a:g} hours.",
        "application", rng, computed={"kind": "kh_clock_lag_h", "inputs": {"day1": d_r, "hour1": h_r, "day2": d_s, "hour2": h_s}, "answer": a},
        cite_terms=["karst spring", "lag", "hydrograph"]))

    idx = {r["term"]: i for i, r in enumerate(TERMS)}
    ex.checkpoints.append(match_item(f"{SLUG}-calc-5", "Name the flow type", TERMS, idx["Conduit flow"], rng, cite_terms=["conduit flow"]))

    # calc-6 vulnerability (transfer; reasoning from conduit flow and little filtering)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-6", "Why karst wells are vulnerable",
        "A pesticide is spilled into a sinkhole in a pasture. Within two days it is found in a well 2 km away that draws from a limestone karst aquifer. A well the same distance from a similar spill in a sand aquifer stays clean for years. What best explains the difference?",
        "Karst water races through open conduits, so soil and rock have little chance to filter the pesticide.",
        [("Limestone makes pesticides more toxic, so smaller amounts reach the well.", "Toxicity is not changed by the rock; the difference is how fast and how directly the water travels."),
         ("Karst water moves slowly through tiny pores, so the pesticide has more time to spread.", "Karst water moves quickly through open passages; slow movement through tiny pores describes diffuse flow in sand."),
         ("The soil above karst is always thicker, so it filters out more of the pesticide.", "Sinkholes and swallow holes let water pass through the soil quickly, so karst gets LESS filtering, not more.")],
        "Sinkholes and caves carry surface water straight into the aquifer along open conduits, bypassing the filtering that slow flow through the small pores of sand provides.",
        "transfer", rng, computed={"kind": "table:rule", "rule": "karst_little_filtering"},
        cite_terms=["karst aquifer", "conduit flow", "sinkhole"]))

    # calc-7 peak velocity from a sampled breakthrough table
    d7 = 3.6
    t7 = [0, 6, 12, 18, 24, 30, 36]
    c7 = [0.0, 0.0, 1.2, 6.5, 4.0, 1.5, 0.3]
    tp7 = peak_time(t7, c7)
    a = velocity_m_per_h(d7, tp7)
    f7 = first_arrival(t7, c7)
    tbl = ", ".join(f"{t} h: {c:g}" for t, c in zip(t7, c7))
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-7", "Velocity of the main dye mass",
        f"A dye trace covers a straight-line distance of {d7} km from a swallow hole to a spring. Dye concentrations (ppb) at the spring, by hours after injection, were: {tbl}. Using the time of PEAK concentration, what was the velocity of the main body of dye in metres per hour?",
        a, [(velocity_m_per_h(d7, f7), "Used the first sample with dye (the leading edge) instead of the time of peak concentration."),
            (velocity_m_per_h(d7, t7[-1]), "Used the last sample time, when almost all the dye had already passed."),
            (velocity_m_per_h(d7, (f7 + t7[-1]) / 2), "Averaged the first and last detection times; the question asks for the time of the highest concentration.")],
        lambda v: f"{v:.3g} m/h", f"The highest concentration ({max(c7):g} ppb) is at {tp7} h. Velocity = {d7 * 1000:.0f} m / {tp7} h = {a:.0f} m per hour.",
        "transfer", rng, computed={"kind": "kh_velocity_m_per_h", "inputs": {"distance_km": d7, "time_h": tp7}, "answer": a},
        cite_terms=["dye tracing", "karst spring"]))
    return ex
