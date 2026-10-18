"""fw-hydrographs-stormflow: reading a hydrograph with its hyetograph; urban versus rural response.

Scope 3.k.iii (hydrographs: baseflow vs. stormflow, peak discharge, lag time) with 3.f.i context.
Facts are supported by:
  * Wikipedia "Hydrograph": a graph of discharge versus time (m3/s or cfs); "Lag time: the time
    interval from the maximum rainfall to the peak discharge"; hydrographs relate precipitation changes
    to discharge changes; the gradual decay after a peak reflects diminishing groundwater supply;
    baseflow separation distinguishes groundwater return flow from direct runoff.
  * Wikipedia "Baseflow": streamflow sustained between precipitation events by delayed pathways.
  * Wikipedia "Drainage density": a higher, more compact peak is often called "flashy"; the timing of
    the hydrograph relative to the peak of the hyetograph (a graph of rainfall over time).
  * EPA CADDIS "Flow alteration": impervious surfaces create a flashy system with higher peak flows
    and reduced baseflow.  USGS: urbanization and impervious surfaces change flood response.
Figures: a labelled rain-and-flow diagram (hyetograph above hydrograph) and an urban versus rural pair.
Both hydrographs are COMPUTED from one rainfall series by convolution with a unit response, so the
figure, worked example and the stated peaks can never disagree.
"""
from __future__ import annotations

from app.services.fw_course import derive as D
from app.services.fw_course.common import (
    C_GREEN, C_INK, C_ORANGE, C_RED, C_ROCK, C_WATER, C_WATER_LIGHT,
    BuildCtx, LessonExtras, Refuse, _plt, checkpoint, fnum, match_item, numeric_choices, worked_example,
)
from app.services.fw_course.derive import derive

SLUG = "fw-hydrographs-stormflow"

RAIN = [0, 2, 6, 12, 5, 1]                       # mm in each hour, hours 0..5 (peak at hour 3)
RURAL_UH = [0, 0.02, 0.07, 0.13, 0.18, 0.20, 0.15, 0.11, 0.07, 0.04, 0.02, 0.01]
URBAN_UH = [0, 0.12, 0.30, 0.25, 0.15, 0.08, 0.05, 0.03, 0.02]
BASEFLOW = 5.0
HOURS = 24


@derive("hyd_peak_lag_from_series")
def lag_from_series(hours: list, rain: list, flow: list) -> float:
    """Lag time = clock time of the PEAK discharge minus clock time of the PEAK rainfall (both unique)."""
    if rain.count(max(rain)) != 1 or flow.count(max(flow)) != 1:
        raise ValueError("peak not unique")
    return hours[flow.index(max(flow))] - hours[rain.index(max(rain))]


@derive("hyd_rise_rate")
def rise_rate(base: float, peak: float, t_start: float, t_peak: float) -> float:
    """Average rate of rise of the rising limb, m3/s per hour."""
    return (peak - base) / (t_peak - t_start)


@derive("hyd_total_rain")
def total_rain(per_hour: list) -> float:
    return float(sum(per_hour))


def _response(uh: list, share: float, scale: float = 10.0) -> list:
    """Hourly discharge (m3/s): baseflow plus rain x share that runs off x unit response x scale."""
    q = [BASEFLOW] * HOURS
    for j, r in enumerate(RAIN):
        for k, w in enumerate(uh):
            if j + k < HOURS:
                q[j + k] += r * share * w * scale
    return q


def _peak(q: list) -> tuple[int, float]:
    top = max(q)
    if sorted(q)[-2] > top - 1e-9:
        raise Refuse("hydrograph peak is not unique")
    return q.index(top), top


def _gap(key: float, wrongs: list[float], rel: float = 0.03) -> None:
    for w in wrongs:
        if abs(w - key) <= rel * max(abs(key), 1e-9):
            raise Refuse(f"distractor {w} is too close to key {key}")


GLOSSARY = [
    {"term": "Baseflow", "group": "flow",
     "desc": "The part of streamflow sustained between storms by slow, delayed pathways such as groundwater."},
    {"term": "Stormflow", "group": "flow",
     "desc": "The extra flow above baseflow that comes from rain running quickly into the stream during and after a storm."},
    {"term": "Rising limb", "group": "shape",
     "desc": "The part of a hydrograph where discharge climbs from baseflow up to the peak."},
    {"term": "Recession limb", "group": "shape",
     "desc": "The part of a hydrograph after the peak where discharge gradually falls back toward baseflow."},
    {"term": "Lag time", "group": "shape",
     "desc": "The time from the peak of rainfall to the peak of discharge."},
    {"term": "Hyetograph", "group": "graph",
     "desc": "A graph of rainfall over time, often drawn upside down above a hydrograph."},
]


# ----------------------------------------------------------------------------- figures
def _hyeto(ax, hours, rain, ymax=None):
    rain = list(rain) + [0] * (len(hours) - len(rain))
    ax.bar(hours, rain, width=0.8, color=C_WATER_LIGHT, edgecolor=C_WATER, lw=1.0)
    ax.set_ylim((ymax or max(rain) * 1.35), 0)           # inverted: rain falls from the top
    ax.set_ylabel("Rain\n(mm per h)")
    ax.spines["bottom"].set_visible(False)
    ax.spines["top"].set_visible(True)
    ax.tick_params(bottom=False, labelbottom=False)


def _anatomy(figs, q, t_pk, q_pk, t_rain_pk, lag, t_rise, t_end) -> None:
    plt = _plt()
    fig, (axr, axq) = plt.subplots(2, 1, figsize=(8, 6), sharex=True, gridspec_kw={"height_ratios": [1, 2.6], "hspace": 0.04})
    hours = list(range(HOURS))
    _hyeto(axr, hours, RAIN)
    axr.set_title("Rainfall (hyetograph, above) and streamflow (hydrograph, below)")
    axr.annotate("peak rainfall", xy=(t_rain_pk, RAIN[t_rain_pk]), xytext=(t_rain_pk + 3.0, RAIN[t_rain_pk] * 0.55),
                 fontsize=9.5, arrowprops=dict(arrowstyle="-", color=C_INK), va="center")
    axq.plot(hours, q, color=C_WATER, lw=2.6, marker="o", ms=4, zorder=3)
    axq.fill_between(hours, [BASEFLOW] * HOURS, q, color=C_WATER_LIGHT, alpha=0.8, zorder=2, label="stormflow")
    axq.fill_between(hours, 0, [BASEFLOW] * HOURS, color="#e9eef5", zorder=1, label="baseflow")
    axq.axhline(BASEFLOW, color=C_ROCK, ls="--", lw=1.4, zorder=2)
    axq.text(HOURS - 0.3, BASEFLOW / 2, "baseflow", ha="right", va="center", fontsize=10, color=C_INK, weight="bold")
    axq.text(HOURS - 0.3, BASEFLOW + (q_pk - BASEFLOW) * 0.09, "stormflow above it", ha="right", va="center", fontsize=9, color="#0b4f8a")
    axq.plot([t_pk], [q_pk], marker="*", ms=16, color=C_ORANGE, zorder=5)
    axq.annotate(f"peak discharge\n{q_pk:.1f} m3/s at hour {t_pk}", xy=(t_pk, q_pk), xytext=(t_pk + 3.2, q_pk * 0.93),
                 fontsize=10, weight="bold", color=C_ORANGE, arrowprops=dict(arrowstyle="->", color=C_ORANGE), va="center")
    mid_r = (t_rise + t_pk) / 2
    axq.annotate("rising limb", xy=(mid_r, q[round(mid_r)]), xytext=(mid_r - 5.2, q_pk * 0.62), fontsize=10, weight="bold",
                 arrowprops=dict(arrowstyle="->", color=C_INK), va="center", ha="center")
    mid_c = (t_pk + t_end) / 2
    axq.annotate("recession limb", xy=(mid_c + 0.5, q[round(mid_c + 0.5)]), xytext=(mid_c + 5.0, q_pk * 0.5), fontsize=10, weight="bold",
                 arrowprops=dict(arrowstyle="->", color=C_INK), va="center", ha="center")
    ylag = q_pk * 1.08
    axq.annotate("", xy=(t_pk, ylag), xytext=(t_rain_pk, ylag), arrowprops=dict(arrowstyle="<|-|>", color=C_RED, lw=2))
    axq.plot([t_rain_pk, t_rain_pk], [BASEFLOW, ylag], color=C_RED, lw=1, ls=":")
    axq.plot([t_pk, t_pk], [q_pk, ylag], color=C_RED, lw=1, ls=":")
    axq.text((t_pk + t_rain_pk) / 2, ylag + q_pk * 0.03, f"lag time = {lag} h", ha="center", va="bottom", fontsize=10.5, weight="bold", color=C_RED)
    axq.set_ylim(0, q_pk * 1.28)
    axq.set_xlim(-0.8, HOURS - 0.2)
    axq.set_xlabel("Time (hours)")
    axq.set_ylabel("Discharge (m3/s)")
    figs.save(fig, "anatomy",
              alt=f"Hyetograph of a three-hour storm drawn upside down above a hydrograph that rises from a baseflow of {BASEFLOW:g} cubic metres per second to a peak of {q_pk:.1f}, then recedes; the rising limb, recession limb, peak discharge, baseflow and lag time are labelled.",
              label="Anatomy of a storm hydrograph",
              note="Lag time runs from the peak of the rainfall bars to the peak of the discharge curve.",
              generator="fw_course.lessons.hydrographs_stormflow._anatomy")


def _urban_rural(figs, qr, qu, pr, pu) -> None:
    plt = _plt()
    fig, (axr, axq) = plt.subplots(2, 1, figsize=(8, 6), sharex=True, gridspec_kw={"height_ratios": [1, 2.6], "hspace": 0.04})
    hours = list(range(HOURS))
    _hyeto(axr, hours, RAIN)
    axr.set_title("The same storm on a rural basin and an urban basin")
    axq.plot(hours, qr, color=C_GREEN, lw=2.6, marker="o", ms=4, label="Rural basin (soil soaks up much of the rain)")
    axq.plot(hours, qu, color=C_ORANGE, lw=2.6, marker="s", ms=4, ls="--", label="Urban basin (paved, drains fast)")
    axq.axhline(BASEFLOW, color=C_ROCK, ls=":", lw=1.3)
    axq.text(HOURS - 0.3, BASEFLOW - 1.8, "baseflow", ha="right", fontsize=9.5)
    for (t, q), col, dy in ((pr, C_GREEN, 3.5), (pu, C_ORANGE, 3.0)):
        axq.plot([t], [q], marker="*", ms=15, color=col, zorder=5)
        axq.text(t + 0.5, q + dy, f"peak {q:.1f} m3/s\nat hour {t}", fontsize=9.5, weight="bold", color=col, ha="left", va="center")
    axq.set_ylim(0, max(qu) * 1.3)
    axq.set_xlim(-0.8, HOURS - 0.2)
    axq.legend(loc="upper right", fontsize=9.5, frameon=False)
    axq.set_xlabel("Time (hours)")
    axq.set_ylabel("Discharge (m3/s)")
    figs.save(fig, "urban-rural",
              alt=f"Two hydrographs for one storm: the urban basin's curve rises sooner and higher, peaking at {pu[1]:.1f} cubic metres per second at hour {pu[0]}, while the rural basin's curve peaks later and lower at {pr[1]:.1f} at hour {pr[0]}.",
              label="Urbanization makes a flashier hydrograph",
              note="Pavement sends more rain to the stream faster: a higher peak, a shorter lag and a quicker return to baseflow.",
              generator="fw_course.lessons.hydrographs_stormflow._urban_rural")


# ----------------------------------------------------------------------------- build
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The first drawing names the parts of a hydrograph; the second runs the same storm over a rural and an urban basin.")

    qr = _response(RURAL_UH, 0.20)
    qu = _response(URBAN_UH, 0.60)
    t_rain_pk = RAIN.index(max(RAIN))
    pr = _peak(qr)
    pu = _peak(qu)
    hours = list(range(HOURS))
    lag_r = int(D.lag_time(t_rain_pk, pr[0]))
    lag_u = int(D.lag_time(t_rain_pk, pu[0]))
    assert lag_r == lag_from_series(hours, [float(x) for x in RAIN] + [0.0] * (HOURS - len(RAIN)), qr)
    t_rise = next(i for i, x in enumerate(qr) if x > BASEFLOW + 1e-9)
    t_end = next(i for i in range(pr[0], HOURS) if qr[i] < BASEFLOW + 0.3)
    stormflow_pk = pr[1] - BASEFLOW
    rain_total = total_rain(RAIN)
    _anatomy(ctx.figs, qr, pr[0], pr[1], t_rain_pk, lag_r, t_rise, t_end)
    _urban_rural(ctx.figs, qr, qu, pr, pu)
    ex.facts = {"baseflow": BASEFLOW, "rural_peak": pr[1], "rural_peak_hour": pr[0], "rural_lag": lag_r,
                "urban_peak": pu[1], "urban_peak_hour": pu[0], "urban_lag": lag_u, "rain_total_mm": rain_total,
                "rain_peak_hour": t_rain_pk, "rural_rise_start": t_rise, "rural_back_near_base": t_end}
    assert lag_u < lag_r and pu[1] > pr[1]

    ex.worked_examples.append(worked_example(
        "Read a storm hydrograph",
        f"A stream carries a steady baseflow of {BASEFLOW:g} m3/s. A storm drops {', '.join(str(x) for x in RAIN[1:])} mm in hours 1 to {len(RAIN) - 1}, "
        f"with the heaviest rain in hour {t_rain_pk}. The stream's discharge peaks at {pr[1]:.1f} m3/s in hour {pr[0]}. Find the lag time and the stormflow at the peak.",
        [f"Read the rainfall bars (the hyetograph): the tallest bar, {max(RAIN)} mm, is in hour {t_rain_pk}, so the peak of the rainfall is at hour {t_rain_pk}.",
         f"Read the discharge curve (the hydrograph): its highest point is {pr[1]:.1f} m3/s at hour {pr[0]}, which is the peak discharge.",
         f"Lag time runs from the peak of rainfall to the peak of discharge: {pr[0]} - {t_rain_pk} = {lag_r} hours.",
         f"The rising limb is the climb from the baseflow of {BASEFLOW:g} m3/s, which begins at hour {t_rise}, up to the peak; after the peak the recession limb falls back toward baseflow, coming within 0.3 m3/s of it by hour {t_end}.",
         f"Stormflow at the peak is the total minus baseflow: {pr[1]:.1f} - {BASEFLOW:g} = {stormflow_pk:.1f} m3/s.",
         f"The storm's total rainfall is the sum of the hourly bars: {' + '.join(str(x) for x in RAIN)} = {fnum(rain_total)} mm."],
        cite_terms=["hydrograph", "lag time", "baseflow", "peak discharge", "hyetograph"],
        computed={"kind": "lag_time", "inputs": {"t_peak_rain": t_rain_pk, "t_peak_flow": pr[0]}, "answer": lag_r}))
    ex.worked_examples.append(worked_example(
        "Compare an urban basin with a rural one",
        f"The same storm falls on a rural basin and a paved urban basin. The rural hydrograph peaks at {pr[1]:.1f} m3/s in hour {pr[0]}; the urban one peaks at {pu[1]:.1f} m3/s in hour {pu[0]}. How does pavement change the response?",
        [f"The rain peaked in hour {t_rain_pk} for both basins, so lag time = peak-flow hour minus {t_rain_pk}.",
         f"Rural lag = {pr[0]} - {t_rain_pk} = {lag_r} hours; urban lag = {pu[0]} - {t_rain_pk} = {lag_u} hours.",
         f"The urban peak is {D.percent_change(pr[1], pu[1]):.0f}% higher than the rural peak: ({pu[1]:.1f} - {pr[1]:.1f}) / {pr[1]:.1f} x 100.",
         "Pavement and storm drains stop rain soaking in and carry it quickly to the stream, so more water arrives sooner and all at once.",
         "A hydrograph with a higher peak, a shorter lag time and a steeper rise is called flashy, and it raises the flood risk."],
        cite_terms=["urbanization", "impervious surface", "flashy", "lag time"],
        computed={"kind": "percent_change", "inputs": {"old": pr[1], "new": pu[1]}, "answer": D.percent_change(pr[1], pu[1])}))

    # ---- calc-1: lag time from a table
    H = list(range(1, 10))
    R1 = [1, 3, 8, 4, 1, 0, 0, 0, 0]
    Q1 = [4, 5, 7, 12, 19, 24, 18, 13, 9]
    a1 = lag_from_series(H, R1, Q1)                          # 3
    t_start_rain = H[next(i for i, x in enumerate(R1) if x > 0)]
    t_first_rise = H[next(i for i, x in enumerate(Q1) if x > Q1[0])]
    t_pk1 = H[Q1.index(max(Q1))]
    wrongs1 = [(t_pk1 - t_start_rain, "Measured from the START of the rain; lag time starts at the PEAK of the rainfall."),
               (t_pk1 - t_first_rise, "Measured from the first rise in discharge; lag time starts at the peak of the rainfall."),
               (t_pk1, "Gave the clock time of the discharge peak; lag time is a time DIFFERENCE between two peaks.")]
    if len({a1, *[w for w, _ in wrongs1]}) != 4:
        raise Refuse("lag distractors collide")
    rows1 = "\n".join(f"hour {h}: rain {r} mm, discharge {q} m3/s" for h, r, q in zip(H, R1, Q1))
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-1", "Lag time from data",
        "A gauge and a rain gauge record these hourly values after a storm (lag time = time from the peak of the rainfall to the peak of the discharge).\n" + rows1 +
        "\nWhat is the lag time?",
        a1, wrongs1, lambda x: f"{int(x)} hours",
        f"Rain peaks (8 mm) in hour {H[R1.index(max(R1))]}; discharge peaks ({max(Q1)} m3/s) in hour {t_pk1}. Lag time = {t_pk1} - {H[R1.index(max(R1))]} = {a1:g} hours.",
        "application", rng,
        computed={"kind": "hyd_peak_lag_from_series", "inputs": {"hours": H, "rain": [float(x) for x in R1], "flow": [float(x) for x in Q1]}, "answer": a1},
        cite_terms=["lag time", "hydrograph", "hyetograph"]))

    # ---- calc-2: stormflow at the peak
    base2, peak2 = 6.0, 38.0
    a2 = peak2 - base2                                        # 32
    w2 = [(peak2 + base2, "Added baseflow to the peak; the peak is already the TOTAL flow, so subtract the baseflow."),
          (peak2, "Gave the total discharge at the peak; stormflow is only the part ABOVE baseflow."),
          (base2, "Gave the baseflow; stormflow is the extra flow above it.")]
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-2", "Stormflow at the peak",
        f"Before a storm a river carries a baseflow of {base2:g} m3/s. At the storm's peak the total discharge is {peak2:g} m3/s. How much of the discharge at the peak is stormflow?",
        a2, w2, lambda x: f"{x:.1f} m3/s",
        f"Stormflow is total minus baseflow: {peak2:g} - {base2:g} = {a2:g} m3/s.",
        "application", rng, computed={"answer": a2, "kind": "table:difference", "inputs": {"peak": peak2, "base": base2}},
        cite_terms=["stormflow", "baseflow", "peak discharge"]))

    # ---- calc-3: rate of rise
    b3, p3, ts3, tp3 = 4.0, 34.0, 2, 5
    a3 = rise_rate(b3, p3, ts3, tp3)                          # 10
    w3 = [((p3 - b3) / tp3, "Divided by the time since hour 0; the rising limb starts when the discharge first rises, at hour 2."),
          (p3 / tp3, "Used the total peak and the time since hour 0; subtract baseflow from the peak and measure time from when the rise began."),
          (p3 - b3, "Gave the rise in discharge without dividing by the time it took.")]
    _gap(a3, [x for x, _ in w3])
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-3", "Steepness of the rising limb",
        f"A stream's discharge stays at its baseflow of {b3:g} m3/s until hour {ts3}, then rises to a peak of {p3:g} m3/s at hour {tp3}. What is the average rate of rise of the rising limb, in m3/s per hour?",
        a3, w3, lambda x: f"{x:.1f} m3/s per hour",
        f"Rise = {p3:g} - {b3:g} = {p3 - b3:g} m3/s over {tp3 - ts3} hours, so {a3:g} m3/s per hour.",
        "application", rng, computed={"kind": "hyd_rise_rate", "inputs": {"base": b3, "peak": p3, "t_start": ts3, "t_peak": tp3}, "answer": a3},
        cite_terms=["rising limb", "peak discharge", "hydrograph"]))

    # ---- calc-4: which basin is urban (table rule, computed comparison)
    P_lag, P_peak = 2, 48.0
    Q_lag, Q_peak = 6, 20.0
    if not (P_lag < Q_lag and P_peak > Q_peak):
        raise Refuse("basins must differ on both measures")
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-4", "Spot the paved basin",
        f"The same storm falls on two basins of equal size. Basin P: peak discharge {P_peak:g} m3/s, lag time {P_lag} hours. Basin Q: peak discharge {Q_peak:g} m3/s, lag time {Q_lag} hours. One basin is mostly paved and one is mostly forest and fields. Which is the paved basin, and why?",
        "Basin P: pavement sends the rain quickly to the stream, giving a higher peak and a shorter lag",
        [("Basin Q: pavement holds the rain back, giving a longer lag and a lower peak",
          "Pavement does the opposite: it cannot absorb water, so runoff reaches the stream sooner and in a larger pulse."),
         ("Basin Q: pavement soaks up rain, so the stream rises more slowly",
          "Pavement is impervious and does not soak up rain; slow, low response is typical of soil and vegetation."),
         ("Basin P: a short lag time shows that water soaked into the ground and reached the stream as baseflow",
          "Water that soaks in reaches a stream slowly through groundwater; a short lag with a high peak comes from fast surface runoff.")],
        f"Basin P has the higher peak ({P_peak:g} vs {Q_peak:g} m3/s) and the shorter lag ({P_lag} vs {Q_lag} h): a flashy response, which is what impervious surfaces produce.",
        "transfer", rng, computed={"kind": "table:urban_vs_rural", "inputs": {"P": [P_lag, P_peak], "Q": [Q_lag, Q_peak]}, "answer": "P"},
        cite_terms=["urbanization", "impervious surface", "lag time", "flashy"]))

    # ---- calc-5: match
    idx = {g["term"]: i for i, g in enumerate(GLOSSARY)}
    ex.checkpoints.append(match_item(f"{SLUG}-calc-5", "Name the part", GLOSSARY, idx["Recession limb"], rng,
                                     cite_terms=["recession"], level="recall"))

    # ---- calc-6: percent increase in peak after urbanization
    old6, new6 = 20.0, 48.0
    a6 = D.percent_change(old6, new6)                         # 140
    w6 = [((new6 - old6) / new6 * 100, "Divided the change by the NEW peak; a percent change is measured against the original (old) value."),
          (new6 / old6 * 100, "Gave the new peak as a percent of the old; that includes the original 100%, not just the increase."),
          (new6 - old6, "Gave the raw difference in m3/s without turning it into a percent of the original peak.")]
    _gap(a6, [x for x, _ in w6])
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-6", "Urbanization and the peak",
        f"After a watershed is paved over, the peak discharge for the same design storm rises from {old6:g} m3/s to {new6:g} m3/s. By what percent did the peak discharge increase? (percent change = change / original x 100, nearest whole number)",
        a6, w6, lambda x: f"{x:.0f}%",
        f"Change = {new6:g} - {old6:g} = {new6 - old6:g} m3/s; {new6 - old6:g} / {old6:g} x 100 = {a6:.0f}%.",
        "application", rng, computed={"kind": "percent_change", "inputs": {"old": old6, "new": new6}, "answer": a6},
        cite_terms=["urbanization", "peak discharge", "impervious surface"]))

    # ---- calc-7: total rainfall from a hyetograph
    R7 = [2, 5, 11, 6, 3, 1]
    a7 = total_rain(R7)                                       # 28
    w7 = [(max(R7), "Gave only the heaviest hour; total rainfall adds every hour's bar."),
          (a7 / len(R7), "Gave the AVERAGE hourly rainfall; the total is the sum of all the bars."),
          (max(R7) * len(R7), "Multiplied the peak hour by the number of hours, as if the heaviest rain lasted the whole storm.")]
    _gap(a7, [x for x, _ in w7])
    rows7 = ", ".join(f"hour {i + 1}: {r} mm" for i, r in enumerate(R7))
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-7", "Total rainfall from a hyetograph",
        f"A hyetograph shows the rainfall in each hour of a storm: {rows7}. What was the total rainfall depth of the storm?",
        a7, w7, lambda x: f"{x:.1f} mm" if x != int(x) else f"{int(x)} mm",
        f"Add the six bars: {' + '.join(str(x) for x in R7)} = {int(a7)} mm.",
        "application", rng, computed={"kind": "hyd_total_rain", "inputs": {"per_hour": R7}, "answer": a7},
        cite_terms=["hyetograph", "rainfall"]))
    return ex
