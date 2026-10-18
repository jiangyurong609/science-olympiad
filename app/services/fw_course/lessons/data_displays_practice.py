"""fw-data-displays-practice: reading a hydrograph, a rating curve, a flood-frequency plot and a longitudinal profile.

Scope item 3.k (mixed data displays: 3.k.i-3.k.iii). Facts supported by the lesson sources: Wikipedia "Rating curve"
(a graph of discharge versus stage at a gauging station, usually plotted with discharge on the x axis and stage on
the y axis), Wikipedia "Hydrograph", USGS "Floods and Recurrence Intervals" (recurrence interval T = (n + 1) / m,
with m = 1 for the largest peak on record; the chance of a flow being equalled or exceeded in any one year is 1 / T),
USGS "Impervious Surfaces and Flooding" (rain on pavement runs quickly into creeks and raises flood risk) and
Wikipedia "Base level". Conventions pinned in the stems: lag time = time from the peak of rainfall to the peak of
discharge; straight-line interpolation between tabulated rating-curve points; gradient = elevation drop divided by
the distance between the two points.

Every figure is drawn from the fixed data below, and every reading is computed from derive.py functions or the
helpers defined here, so the drawings and the worked example can never disagree.
"""
from __future__ import annotations

import math

import numpy as np

from app.services.fw_course import derive as D
from app.services.fw_course.common import (
    C_BROWN, C_GREEN, C_INK, C_ORANGE, C_PURPLE, C_RED, C_ROCK, C_ROCK_LIGHT, C_WATER, C_WATER_LIGHT,
    BuildCtx, LessonExtras, Refuse, _plt, checkpoint, fnum, match_item, numeric_choices, worked_example,
)
from app.services.fw_course.derive import derive

SLUG = "fw-data-displays-practice"

# ---------------------------------------------------------------- fixed data for the figures and the worked example
HOURS = list(range(0, 25))
RAIN = [0, 0, 0, 0, 0, 2, 14, 8, 3, 1] + [0] * 15                       # mm per hour; the rainfall peak is at hour 6
BASEFLOW = 8
FLOW = [BASEFLOW if t <= 6 else BASEFLOW + round(42 * ((t - 6) / 4) * math.exp(1 - (t - 6) / 4)) for t in HOURS]   # m3/s
STAGE = [0.4, 0.8, 1.2, 1.6, 2.0, 2.4, 2.8, 3.2]                         # m
RATING_Q = [2, 8, 20, 36, 56, 80, 108, 140]                               # m3/s at those stages
PEAKS = [980, 850, 770, 690, 640, 590, 540, 500, 470, 430, 400, 370, 340, 310, 280, 250, 220, 200, 170, 140]  # m3/s, 20 years, largest first
DIST = list(range(0, 101, 10))                                            # km downstream
ELEV = [900, 600, 420, 300, 220, 160, 115, 80, 50, 25, 0]                 # m above sea level; the mouth is at sea level

TERMS = [
    {"term": "Hydrograph", "group": "time",
     "desc": "A graph of river discharge (or stage) against time at one place, often with the rainfall that caused it."},
    {"term": "Rating curve", "group": "gauge",
     "desc": "A graph of discharge against stage at a gauging station, used to turn a measured stage into a discharge."},
    {"term": "Flood-frequency plot", "group": "recurrence",
     "desc": "A graph of annual peak flows against their recurrence intervals, used to say how often a flow is equalled or exceeded."},
    {"term": "Longitudinal profile", "group": "space",
     "desc": "A graph of the elevation of a river's bed against the distance downstream along its course."},
]


@derive("ddp_interpolate")
def interpolate(x0: float, y0: float, x1: float, y1: float, x: float) -> float:
    """Straight-line interpolation of y at x between the points (x0, y0) and (x1, y1)."""
    return y0 + (x - x0) / (x1 - x0) * (y1 - y0)


def _check_data():
    if len(RAIN) != 25 or len(FLOW) != 25:
        raise Refuse("hydrograph arrays must have 25 hourly values")
    if RAIN.count(max(RAIN)) != 1 or FLOW.count(max(FLOW)) != 1:
        raise Refuse("hydrograph peaks must be unique")
    if sorted(PEAKS, reverse=True) != PEAKS or len(set(PEAKS)) != len(PEAKS):
        raise Refuse("annual peaks must be strictly decreasing")
    if any(b <= a for a, b in zip(RATING_Q, RATING_Q[1:])):
        raise Refuse("rating curve must rise")
    if any(b >= a for a, b in zip(ELEV, ELEV[1:])):
        raise Refuse("profile must fall downstream")


# ----------------------------------------------------------------------------- figures
def _draw(axes, read=None):
    """Draw the four displays. `read` is a dict of computed readings to annotate (None = plain displays)."""
    a, b, c, d = axes
    # A: hydrograph with rainfall bars hanging from the top
    a2 = a.twinx()
    a2.bar(HOURS, RAIN, width=0.8, color=C_ROCK_LIGHT, edgecolor=C_ROCK, lw=0.6, zorder=1)
    a2.set_ylim(40, 0)
    a2.set_ylabel("Rain (mm per hour)", fontsize=8.8)
    a2.tick_params(labelsize=8.5)
    a.set_zorder(a2.get_zorder() + 1)
    a.patch.set_visible(False)
    a.plot(HOURS, FLOW, color=C_WATER, lw=2.2, marker="o", ms=3.2, zorder=4)
    a.set_ylim(0, 80)
    a.set_xlim(-0.5, 24.5)
    a.set_xlabel("Time (hours)", fontsize=9)
    a.set_ylabel("Discharge (m³/s)", fontsize=8.8)
    a.set_title("A  Hydrograph with rainfall", fontsize=10)
    if read:
        tr, tp = read["t_rain"], read["t_flow"]
        a.axvline(tr, color=C_ORANGE, lw=1.4, ls=(0, (4, 3)), zorder=3)
        a.axvline(tp, color=C_RED, lw=1.4, ls=(0, (4, 3)), zorder=3)
        a.annotate("", (tp, 4), (tr, 4), arrowprops=dict(arrowstyle="<->", color=C_INK, lw=1.4), zorder=6)
        a.text((tr + tp) / 2 + 0.3, 11, f"lag {read['lag']:.0f} h", ha="left", fontsize=9.3, weight="bold", zorder=6, bbox=dict(fc="white", ec="none", pad=0.6, alpha=0.9))
    # B: rating curve (discharge on x, stage on y)
    b.plot(RATING_Q, STAGE, color=C_GREEN, lw=2.0, marker="s", ms=4.5)
    b.set_xlabel("Discharge (m³/s)", fontsize=9)
    b.set_ylabel("Stage (m)", fontsize=9)
    b.set_xlim(0, 150)
    b.set_ylim(0, 3.5)
    b.set_title("B  Rating curve", fontsize=10)
    if read:
        sq, st = read["rating_q"], read["rating_stage"]
        b.plot([0, sq, sq], [st, st, 0], color=C_RED, lw=1.3, ls=(0, (4, 3)))
        b.scatter([sq], [st], s=60, color=C_RED, zorder=6)
        b.text(sq + 4, st - 0.3, f"{read['rating_q']:.0f} m³/s at {st:.1f} m", fontsize=9, weight="bold",
               bbox=dict(fc="white", ec="none", pad=0.8, alpha=0.9))
    # C: flood-frequency plot
    n = len(PEAKS)
    T = [D.recurrence_interval(n, m) for m in range(1, n + 1)]
    c.semilogx(T, PEAKS, color=C_PURPLE, lw=1.2, marker="o", ms=4.5)
    c.set_xlabel("Recurrence interval (years, log scale)", fontsize=9)
    c.set_ylabel("Annual peak flow (m³/s)", fontsize=8.8)
    c.set_xlim(1, 30)
    c.set_xticks([1, 2, 5, 10, 20])
    c.set_xticklabels(["1", "2", "5", "10", "20"])
    c.set_ylim(0, 1100)
    c.set_title("C  Flood-frequency plot (20 years)", fontsize=10)
    if read:
        r = read["rank"]
        tt, qq = T[r - 1], PEAKS[r - 1]
        c.plot([1, tt, tt], [qq, qq, 0], color=C_RED, lw=1.3, ls=(0, (4, 3)))
        c.scatter([tt], [qq], s=60, color=C_RED, zorder=6)
        c.text(tt * 1.12, qq + 40, f"{qq} m³/s: T = {tt:.0f} yr", fontsize=9, weight="bold",
               bbox=dict(fc="white", ec="none", pad=0.8, alpha=0.9))
    # D: longitudinal profile
    d.plot(DIST, ELEV, color=C_BROWN, lw=2.2, marker="o", ms=4)
    d.fill_between(DIST, 0, ELEV, color="#efe3cc", zorder=0)
    d.axhline(0, color=C_WATER, lw=2)
    d.text(98, -62, "sea level = base level", fontsize=8.8, ha="right", color="#0b4f8a", weight="bold")
    d.set_xlabel("Distance downstream (km)", fontsize=9)
    d.set_ylabel("Elevation (m)", fontsize=9)
    d.set_xlim(0, 100)
    d.set_ylim(-80, 950)
    d.set_title("D  Longitudinal profile", fontsize=10)
    if read:
        i0, i1 = DIST.index(read["km_a"]), DIST.index(read["km_b"])
        d.scatter([DIST[i0], DIST[i1]], [ELEV[i0], ELEV[i1]], s=60, color=C_RED, zorder=6)
        d.plot([DIST[i0], DIST[i1], DIST[i1]], [ELEV[i0], ELEV[i0], ELEV[i1]], color=C_RED, lw=1.3, ls=(0, (4, 3)))
        d.text(DIST[i1] + 3, ELEV[i0] + 50, f"km {DIST[i0]} to km {DIST[i1]}", fontsize=9, weight="bold",
               bbox=dict(fc="white", ec="none", pad=0.8, alpha=0.9))
    for ax in (a, b, c, d):
        ax.tick_params(labelsize=8.5)



def _fig_displays(figs, read, name, title, alt, label, note):
    plt = _plt()
    fig, axes = plt.subplots(2, 2, figsize=(8, 6))
    _draw(list(axes.ravel()), read)
    fig.suptitle(title, fontsize=11.5, weight="bold", y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    figs.save(fig, name, alt=alt, label=label, note=note, generator=f"fw_course.lessons.data_displays_practice._fig_displays:{name}")


# ----------------------------------------------------------------------------- build
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    _check_data()
    ex = LessonExtras(figure_intro="Four everyday freshwater graphs on one page: first as plain displays, then with each reading marked.")

    # ---- readings from the fixed data
    t_rain = HOURS[RAIN.index(max(RAIN))]
    t_flow = HOURS[FLOW.index(max(FLOW))]
    lag = D.lag_time(t_rain, t_flow)
    q_peak = max(FLOW)
    stage_read = 2.2
    i = max(k for k, s in enumerate(STAGE) if s <= stage_read)
    q_read = round(interpolate(STAGE[i], RATING_Q[i], STAGE[i + 1], RATING_Q[i + 1], stage_read), 6)
    n = len(PEAKS)
    rank = 3
    T_read = D.recurrence_interval(n, rank)
    p_read = D.exceedance_probability(T_read)
    km_a, km_b = 20, 40
    gA, gB = ELEV[DIST.index(km_a)], ELEV[DIST.index(km_b)]
    grad = D.gradient_per_km(gA, gB, km_b - km_a)
    read = {"t_rain": t_rain, "t_flow": t_flow, "lag": lag, "rating_q": q_read, "rating_stage": stage_read,
            "rank": rank, "km_a": km_a, "km_b": km_b}
    ex.facts = {"t_rain": t_rain, "t_flow": t_flow, "lag_h": lag, "peak_q": q_peak, "q_at_stage_2.2": q_read, "T_rank3": T_read,
                "p_rank3": round(p_read, 6), "gradient_km20_40": grad}
    q_read = round(q_read, 6)
    if (lag, q_read, T_read, grad) != (4, 68.0, 7.0, 10.0):
        raise Refuse(f"worked readings changed: {(lag, q_read, T_read, grad)}")
    _fig_displays(ctx.figs, None, "displays", "Four freshwater data displays",
                  "Four graphs in a two by two grid: a hydrograph of discharge with hanging rainfall bars, a rating curve of stage against discharge, a flood-frequency plot of annual peak flow against recurrence interval on a log axis, and a longitudinal profile falling to sea level.",
                  "Four data displays", "Each graph answers a different question: when (A), how high (B), how often (C) and how steep (D).")
    _fig_displays(ctx.figs, read, "readings", "The same displays with one reading marked on each",
                  "The same four graphs with dashed red guides: the lag between the rainfall peak and the discharge peak on the hydrograph, a discharge read from a stage on the rating curve, a flow located on the flood-frequency plot by its rank, and two points marked on the longitudinal profile.",
                  "Readings marked on the displays", "Each dashed guide shows where a single quantity is read from its graph.")

    ex.worked_examples.append(worked_example(
        "Four readings from four displays",
        "Use the four displays: (A) the lag time between the rainfall peak and the discharge peak, (B) the discharge when the stage is 2.2 m (assume a straight line between the table points), "
        f"(C) the recurrence interval of the {PEAKS[rank - 1]} m³/s flow, which is the third largest of {n} annual peaks, and (D) the gradient of the river between km {km_a} and km {km_b}.",
        [f"A: The rainfall peaks at hour {t_rain} ({max(RAIN)} mm per hour) and the discharge peaks at hour {t_flow} ({q_peak} m³/s), so lag time = {t_flow} - {t_rain} = {lag} hours.",
         f"B: A stage of 2.2 m lies between the points ({STAGE[i]} m, {RATING_Q[i]} m³/s) and ({STAGE[i + 1]} m, {RATING_Q[i + 1]} m³/s). It is {fnum((stage_read - STAGE[i]) / (STAGE[i + 1] - STAGE[i]), 2)} of the way up, so Q = {RATING_Q[i]} + {fnum((stage_read - STAGE[i]) / (STAGE[i + 1] - STAGE[i]), 2)} x ({RATING_Q[i + 1]} - {RATING_Q[i]}) = {fnum(q_read, 0)} m³/s.",
         f"C: Recurrence interval T = (n + 1) / m, where m = 1 is the largest flow. With n = {n} years and rank m = {rank}: T = {n + 1} / {rank} = {fnum(T_read, 1)} years, so this flow has about a 1 in {fnum(T_read, 0)} chance, or {p_read * 100:.0f}%, of being equalled or exceeded in any year.",
         f"D: The bed is {gA} m high at km {km_a} and {gB} m high at km {km_b}, a drop of {gA - gB} m over {km_b - km_a} km, so the gradient = {gA - gB} / {km_b - km_a} = {fnum(grad, 0)} m per km.",
         "Each display answers a different question: when something happens (A), how a stage converts to a flow (B), how often a flow occurs (C) and how steeply the river falls (D), so always read the axes and units before you read the line."],
        cite_terms=["hydrograph", "rating curve", "recurrence interval", "longitudinal profile", "discharge"],
        computed={"kind": "recurrence_interval", "inputs": {"n_years": n, "rank": rank}, "answer": T_read}))

    cp = ex.checkpoints
    # 1: lag time from two small tables (one quantity)
    rain_tab = {2: 1, 3: 6, 4: 15, 5: 9, 6: 2}
    flow_tab = {3: 10, 4: 14, 5: 26, 6: 41, 7: 52, 8: 44, 9: 30}
    t_r1 = max(rain_tab, key=rain_tab.get)
    t_f1 = max(flow_tab, key=flow_tab.get)
    a1 = D.lag_time(t_r1, t_f1)
    cp.append(numeric_choices(
        f"{SLUG}-calc-1", "Lag time",
        "A hydrograph shows rainfall (mm per hour) and river discharge (m³/s) at the hours below.\n"
        "Rain: " + ", ".join(f"hour {h}: {v}" for h, v in rain_tab.items()) + ".\n"
        "Discharge: " + ", ".join(f"hour {h}: {v}" for h, v in flow_tab.items()) + ".\n"
        "Lag time is the time from the peak of the rainfall to the peak of the discharge. What is the lag time?",
        float(a1), [(float(t_f1), "Gave the time of the discharge peak itself; the lag is the gap between the two peaks."),
                    (float(t_f1 - min(rain_tab)), "Measured from the START of the rain instead of the peak of the rain."),
                    (float(t_r1), "Gave the time of the rainfall peak; the lag also needs the discharge peak.")],
        lambda v: f"{v:.0f} hours", f"Rainfall peaks at hour {t_r1} (the largest value, {rain_tab[t_r1]}) and discharge peaks at hour {t_f1} ({flow_tab[t_f1]}), so lag = {t_f1} - {t_r1} = {a1} hours.",
        "application", rng, computed={"kind": "lag_time", "inputs": {"t_peak_rain": t_r1, "t_peak_flow": t_f1}, "answer": a1},
        cite_terms=["hydrograph", "lag time", "discharge"]))

    # 2: rating curve interpolation
    x0, y0, x1, y1, st = 2.0, 40, 3.0, 90, 2.4
    a2 = interpolate(x0, y0, x1, y1, st)
    cp.append(numeric_choices(
        f"{SLUG}-calc-2", "Read the rating curve",
        f"A rating curve for a gauging station gives these points of (stage, discharge): ({x0} m, {y0} m³/s) and ({x1} m, {y1} m³/s). "
        f"Assuming a straight line between the two points, what is the discharge when the stage is {st} m?",
        a2, [(y0 * st / x0, "Scaled the discharge in direct proportion to stage from zero; a rating curve is not a straight line through the origin."),
             ((y0 + y1) / 2, "Took the midpoint of the two discharges; a stage of 2.4 m is only 40% of the way from 2.0 m to 3.0 m."),
             (y1 * st / x1, "Scaled the upper discharge in proportion to stage; the interpolation must start from the lower point.")],
        lambda v: f"{fnum(v, 0)} m³/s", f"The stage is ({st} - {x0}) / ({x1} - {x0}) = {(st - x0) / (x1 - x0):.1f} of the way between the points, so Q = {y0} + {(st - x0) / (x1 - x0):.1f} x ({y1} - {y0}) = {a2:.0f} m³/s.",
        "application", rng, computed={"kind": "ddp_interpolate", "inputs": {"x0": x0, "y0": y0, "x1": x1, "y1": y1, "x": st}, "answer": a2},
        cite_terms=["rating curve", "stage", "discharge"]))

    # 3: recurrence interval
    n3, m3 = 25, 5
    a3 = D.recurrence_interval(n3, m3)
    cp.append(numeric_choices(
        f"{SLUG}-calc-3", "Recurrence interval",
        f"A river has {n3} years of annual peak flows. A peak of 2,600 cfs is the {m3}th largest of the {n3} peaks (rank m = {m3}, where m = 1 is the largest). "
        "Use recurrence interval T = (n + 1) / m, with n the number of years of record. What is the recurrence interval of this flow?",
        a3, [(n3 / m3, "Used n / m; the pinned convention adds one to the number of years first."),
             (m3 / (n3 + 1), "Inverted the ratio; the years of record go on top."),
             ((n3 + 1) / (m3 + 1), "Added one to the rank as well; only the number of years of record gets the +1.")],
        lambda v: f"{v:.1f} years" if v >= 1 else f"{v:.2f} years", f"T = ({n3} + 1) / {m3} = {a3:.1f} years.",
        "application", rng, computed={"kind": "recurrence_interval", "inputs": {"n_years": n3, "rank": m3}, "answer": a3},
        cite_terms=["recurrence interval", "flood", "flood frequency"]))

    # 4: annual exceedance probability
    T4 = 20.0
    a4 = D.exceedance_probability(T4) * 100
    cp.append(numeric_choices(
        f"{SLUG}-calc-4", "Chance in any year",
        f"The flood-frequency plot for a river shows that a flow of 1,800 m³/s has a recurrence interval of {T4:.0f} years. "
        "The chance that a flow is equalled or exceeded in any one year is 1 / T. What is that chance as a percentage?",
        a4, [(T4, "Gave the recurrence interval as a percentage; the chance is the reciprocal of T."),
             (100 - a4, "Gave the chance that the flow is NOT reached in a year."),
             (a4 / 10, "Moved the decimal the wrong way: 1/20 is 0.05, which is 5%, not 0.5%.")],
        lambda v: f"{v:.1f}%".replace(".0%", "%"), f"Chance per year = 1 / {T4:.0f} = {a4 / 100:.2f}, which is {a4:.0f}%.",
        "application", rng, computed={"kind": "exceedance_probability", "inputs": {"T": T4}, "answer": a4 / 100},
        cite_terms=["recurrence interval", "flood", "probability"]))
    # computed record answer for numeric_choices holds percent; keep the derive-compatible record exact
    cp[-1]["computed"] = {"kind": "exceedance_probability", "inputs": {"T": T4}, "answer": D.exceedance_probability(T4)}

    # 5: gradient from a longitudinal profile table
    d_a, d_b, z_a, z_b = 10, 30, 640, 400
    a5 = D.gradient_per_km(z_a, z_b, d_b - d_a)
    cp.append(numeric_choices(
        f"{SLUG}-calc-5", "Gradient on a profile",
        f"A longitudinal profile gives the bed elevation of a river: {z_a} m at {d_a} km and {z_b} m at {d_b} km, both measured downstream from the river's head. "
        "Gradient = (drop in elevation) / (distance along the river between the points). What is the gradient between the two points, in metres per kilometre?",
        a5, [(z_a - z_b, "Gave the drop only; the gradient divides it by the distance."),
             ((z_a - z_b) / d_b, "Divided by the distance from the river's head to the lower point instead of the distance BETWEEN the two points."),
             ((d_b - d_a) / (z_a - z_b), "Inverted the ratio: the drop goes on top.")],
        lambda v: f"{v:.2f} m per km" if v < 1 else f"{v:.0f} m per km", f"Drop = {z_a} - {z_b} = {z_a - z_b} m over {d_b - d_a} km, so gradient = {a5:.0f} m per km.",
        "application", rng, computed={"kind": "gradient_per_km", "inputs": {"elev_a": z_a, "elev_b": z_b, "distance_km": d_b - d_a}, "answer": a5},
        cite_terms=["longitudinal profile", "gradient"]))

    # 6: vocabulary of displays
    idx = {r["term"]: i for i, r in enumerate(TERMS)}
    cp.append(match_item(f"{SLUG}-calc-6", "Name the display", TERMS, idx["Rating curve"], rng, level="recall",
                         lead="Which data display matches this description?", cite_terms=["rating curve", "stage", "discharge"]))

    # 7: transfer, urbanisation and the hydrograph
    cp.append(checkpoint(
        f"{SLUG}-calc-7", "Predict the hydrograph",
        "A meadow in a river basin is replaced by roofs, roads and parking lots. A storm of the same size and shape falls before and after the change. "
        "Compared with the hydrograph before the change, what change is expected in the hydrograph after it?",
        "A higher peak discharge and a shorter lag time, because rain runs off quickly instead of soaking in.",
        [("A lower peak discharge and a longer lag time, because the water now takes more time to reach the river.", "Pavement does the opposite: water runs off fast over smooth surfaces and storm drains."),
         ("The same peak and lag, because the same amount of rain fell.", "The amount of rain is only part of the story; how fast it runs off depends on the surface, so the shape changes."),
         ("A lower peak discharge and a shorter lag time, because less water reaches the river.", "Less infiltration means MORE and faster runoff, so the peak rises rather than falls.")],
        "Impervious surfaces stop infiltration and send water quickly into storm sewers and creeks, so more water arrives sooner: a higher peak and a shorter lag time, and more risk of local flooding.",
        "transfer", rng, computed={"kind": "table:rule", "rule": "impervious -> higher peak, shorter lag"},
        cite_terms=["hydrograph", "impervious", "flood", "runoff"]))
    # withdrawn after review: needs impervious-cover effects this lesson does not present
    ex.checkpoints = [c for c in ex.checkpoints if c['id'] not in {'fw-data-displays-practice-calc-7'}]
    return ex
