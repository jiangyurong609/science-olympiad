"""fw-floods-recurrence-intervals: annual peaks, ranking, recurrence interval and flood probability.

Scope 3.f.iv (floods, flood frequency and recurrence intervals). Facts are supported by:
  * USGS Water Science School "Floods and Recurrence Intervals": the 100-year flood is the 1-percent
    annual exceedance probability (AEP) flood, a 1 in 100 chance of being equaled or exceeded in any
    one year, with an average recurrence interval of 100 years; probabilities come from all the annual
    peak streamflow values at a streamgage; a home in the 1-percent AEP floodplain has a 26-percent
    chance of flooding at least once in 30 years; each year begins with the same chance; estimates
    change with new data, land use, impervious surface and climate.
  * Wikipedia "Return period": recurrence interval = (n + 1) / m, n years of record, m the rank with
    the largest event ranked 1.
  * Wikipedia "Flash flood": rapid flooding of low-lying areas (washes, rivers, dry lakes) from heavy
    rain, melt or dam failure; sudden and fast-moving.
Judgement call for a human check: the glossary wording for "flood stage" (the stage at which flooding
begins to threaten lives or property) is the standard National Weather Service meaning but is not
quoted in the stored sources.
The annual-peak record is invented (a fixed Gumbel-like sample), labelled as an example river.
Figures: a flood-frequency plot (log recurrence axis, exceedance probability on top), the same record
as bars against a flood-stage discharge, and the chance of at least one flood over a span of years.
"""
from __future__ import annotations

import math

import numpy as np

from app.services.fw_course import derive as D
from app.services.fw_course.common import (
    C_GREEN, C_INK, C_ORANGE, C_PURPLE, C_RED, C_ROCK, C_WATER, C_WATER_LIGHT,
    BuildCtx, LessonExtras, Refuse, _plt, checkpoint, fnum, match_item, numeric_choices, worked_example,
)
from app.services.fw_course.derive import derive

SLUG = "fw-floods-recurrence-intervals"
N_YEARS = 25
FIRST_YEAR = 2000


@derive("fl_rank_of_value")
def rank_of_value(values: list, target: float) -> int:
    """Rank of `target` in `values`, 1 = largest. The target must appear exactly once."""
    if values.count(target) != 1:
        raise ValueError("target must appear exactly once")
    return 1 + sum(1 for v in values if v > target)


@derive("fl_recurrence_of_value")
def recurrence_of_value(values: list, target: float) -> float:
    """T = (n + 1) / m for `target` in a record of n = len(values) annual peaks."""
    return D.recurrence_interval(len(values), rank_of_value(values, target))


def _fmt_years(x: float) -> str:
    s = f"{x:.2f}".rstrip("0").rstrip(".")
    return f"{s} year" if s == "1" else f"{s} years"


def _gap(key: float, wrongs: list[float], rel: float = 0.03) -> None:
    for w in wrongs:
        if abs(w - key) <= rel * max(abs(key), 1e-9):
            raise Refuse(f"distractor {w} is too close to key {key}")


GLOSSARY = [
    {"term": "Annual peak flow", "group": "record",
     "desc": "The largest discharge recorded at a streamgage during one year."},
    {"term": "Recurrence interval", "group": "stats",
     "desc": "The average time between floods of a given size or larger, found from the ranked annual peaks."},
    {"term": "Annual exceedance probability", "group": "stats",
     "desc": "The chance, in any one year, that a flood of a given size will be equaled or exceeded."},
    {"term": "Flood stage", "group": "record",
     "desc": "The stage (water level) at which a river's flooding begins to threaten lives or property."},
    {"term": "Flash flood", "group": "event",
     "desc": "A rapid flooding of low-lying areas such as washes and small rivers, usually from heavy rain."},
    {"term": "Floodplain", "group": "event",
     "desc": "The flat land next to a river that is covered with water when the river overflows its banks."},
]


def _record(rng) -> list[int]:
    """25 annual peaks (cfs): a fixed Gumbel-style sample rounded to 10 cfs, all distinct."""
    vals: list[int] = []
    while len(vals) < N_YEARS:
        u = rng.random()
        x = 3000 - 900 * math.log(-math.log(min(max(u, 1e-6), 1 - 1e-6)))
        v = int(round(x / 10.0) * 10)
        if v >= 800 and v not in vals:
            vals.append(v)
    return vals


# ----------------------------------------------------------------------------- figures
def _frequency_plot(figs, peaks, ranked, T, fit) -> None:
    fig, ax = figs.new(8, 6)
    ax.set_xscale("log")
    xs = np.array([1.0, 1.5, 2, 3, 5, 10, 20, 30, 50])
    ax.scatter(T, ranked, s=50, color=C_WATER, edgecolor=C_INK, zorder=4, label=f"annual peaks, {len(peaks)} years (ranked)")
    slope, icpt = fit
    xl = np.linspace(1.04, N_YEARS + 1, 100)
    ax.plot(xl, icpt + slope * np.log10(xl), color=C_ORANGE, lw=2.4, label="fitted line")
    xe = np.linspace(N_YEARS + 1, 50, 50)
    ax.plot(xe, icpt + slope * np.log10(xe), color=C_ORANGE, lw=2.2, ls=":", label="extended beyond the record (uncertain)")
    ax.set_xlim(1.0, 60)
    ax.set_xticks([1.1, 2, 5, 10, 20, 50])
    ax.set_xticklabels(["1.1", "2", "5", "10", "20", "50"])
    ax.set_xlabel("Recurrence interval T = (n + 1) / m  (years, log scale)")
    ax.set_ylabel("Annual peak discharge (cfs)")
    ax2 = ax.twiny()
    ax2.set_xscale("log")
    ax2.set_xlim(ax.get_xlim())
    tick_T = [1.1, 2, 5, 10, 20, 50]
    ax2.set_xticks(tick_T)
    ax2.set_xticklabels([f"{100 / t:.0f}%" if 100 / t >= 1 else f"{100 / t:g}%" for t in tick_T])
    ax2.set_xlabel("Chance of being equaled or exceeded in any one year (1 / T)")
    ax2.spines["top"].set_visible(True)
    ax2.minorticks_off()
    ax.minorticks_off()
    ax.legend(loc="upper left", fontsize=9.5, frameon=False)
    figs.save(fig, "frequency",
              alt=f"Flood-frequency plot of a {len(peaks)}-year record: ranked annual peak discharges against recurrence interval on a logarithmic axis, with a fitted rising line, a dotted extension beyond the record, and a top axis converting recurrence interval into yearly chance.",
              label="Flood-frequency plot",
              note="Bigger floods are rarer: the higher a peak sits on the plot, the longer its recurrence interval and the smaller its yearly chance.",
              generator="fw_course.lessons.floods_recurrence_intervals._frequency_plot")


def _bars(figs, peaks, flood_q, exceed_ranks) -> None:
    fig, ax = figs.new(8, 6)
    years = [FIRST_YEAR + i for i in range(len(peaks))]
    for y, q in zip(years, peaks):
        over = q > flood_q
        ax.bar(y, q, width=0.75, color=C_ORANGE if over else C_WATER_LIGHT, edgecolor=C_INK if over else C_WATER,
               hatch="//" if over else None, lw=1.0)
        if over:
            ax.text(y, q + 90, f"#{exceed_ranks[q]}", ha="center", va="bottom", fontsize=10, weight="bold", color=C_RED)
    ax.axhline(flood_q, color=C_RED, ls="--", lw=2)
    ax.text(years[0] - 0.4, max(peaks) * 1.10, f"red dashed line = discharge at flood stage ({flood_q:,} cfs)", fontsize=10, weight="bold", color=C_RED, va="center")
    ax.set_xticks(years[::2])
    ax.set_xticklabels([str(y) for y in years[::2]], rotation=90, fontsize=9.5)
    ax.set_ylim(0, max(peaks) * 1.18)
    ax.set_ylabel("Annual peak discharge (cfs)")
    ax.set_xlabel("Year")
    ax.set_title("Which years reached flood stage? (orange, hatched; # = rank, 1 = largest)")
    figs.save(fig, "peaks",
              alt=f"Bar chart of {len(peaks)} annual peak discharges by year with a dashed red line at the flood-stage discharge of {flood_q:,} cfs; the {len(exceed_ranks)} years above the line are orange with diagonal hatching and labelled by rank.",
              label="The annual peak series and flood stage",
              note="Only the years above the dashed line reached flood stage; ranking them from the largest gives each its rank m.",
              generator="fw_course.lessons.floods_recurrence_intervals._bars")


def _k_years(figs, ks, curves, mark) -> None:
    fig, ax = figs.new(8, 6)
    styles = [(C_GREEN, "o", "-"), (C_PURPLE, "s", "--"), (C_ORANGE, "^", "-.")]
    for (T, ys), (col, mk, ls) in zip(curves, styles):
        ax.plot(ks, [100 * y for y in ys], color=col, marker=mk, ms=4.5, ls=ls, lw=2.2, label=f"{T}-year flood")
    k0, T0, p0 = mark
    ax.plot([k0], [100 * p0], marker="o", ms=11, mfc="none", mec=C_RED, mew=2.4, zorder=6)
    ax.annotate(f"{T0}-year flood over {k0} years:\n{100 * p0:.0f}% chance of at least one", xy=(k0, 100 * p0), xytext=(k0 - 20, 100 * p0 + 22),
                fontsize=10, weight="bold", color=C_RED, arrowprops=dict(arrowstyle="->", color=C_RED), va="center")
    ax.set_ylim(0, 105)
    ax.set_xlim(0, max(ks) + 1)
    ax.set_xlabel("Span of years, k")
    ax.set_ylabel("Chance of at least one such flood (%)")
    ax.set_title("1 - (1 - 1/T)^k: rare floods still add up over time")
    ax.legend(loc="lower right", fontsize=10, frameon=False)
    figs.save(fig, "chance",
              alt=f"Line graph of the chance of at least one flood against the number of years for 10-year, 50-year and 100-year floods; the curves climb with time and the 100-year flood reaches {100 * p0:.0f} percent over {k0} years.",
              label="Rare floods add up over time",
              note="Each year has the same small chance, but over many years the chance of at least one flood grows steadily.",
              generator="fw_course.lessons.floods_recurrence_intervals._k_years")


# ----------------------------------------------------------------------------- build
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The record of 25 annual peaks is ranked on the frequency plot, compared with flood stage year by year, and then used to ask how likely a flood is over a span of years.")

    # ---- the fixed record
    peaks = _record(ctx.rng("peaks"))
    n = len(peaks)
    ranked = sorted(peaks, reverse=True)
    ranks = {q: rank_of_value(peaks, q) for q in peaks}
    T = [D.recurrence_interval(n, ranks[q]) for q in ranked]
    slope, icpt = np.polyfit(np.log10(T), ranked, 1)
    flood_q = int(round((ranked[3] + ranked[4]) / 2 / 10) * 10)
    if not ranked[4] < flood_q < ranked[3]:
        raise Refuse("flood-stage discharge ties with a recorded peak")
    exceed = [q for q in peaks if q > flood_q]
    assert len(exceed) == 4
    _frequency_plot(ctx.figs, peaks, ranked, T, (slope, icpt))
    _bars(ctx.figs, peaks, flood_q, {q: ranks[q] for q in exceed})
    ks = list(range(1, 51))
    curves = [(Tv, [D.prob_at_least_one(Tv, k) for k in ks]) for Tv in (10, 50, 100)]
    p30 = D.prob_at_least_one(100, 30)
    _k_years(ctx.figs, ks, curves, (30, 100, p30))

    third = ranked[2]
    T3 = D.recurrence_interval(n, 3)
    p3 = D.exceedance_probability(T3)
    k3 = 10
    pk3 = D.prob_at_least_one(T3, k3)
    ex.facts = {"n": n, "peaks": peaks, "ranked": ranked, "flood_stage_q": flood_q, "years_over_flood_stage": len(exceed),
                "T_largest": T[0], "T_third": T3, "p_third": p3, "p_third_10yr": pk3, "p_100yr_30yr": p30,
                "fit_slope_per_log10T": float(slope), "fit_intercept": float(icpt)}
    assert abs(p30 - 0.26) < 0.005                       # matches the USGS 26-percent statement

    ex.worked_examples.append(worked_example(
        "Rank a record and read the risk",
        f"A gauge on Example River has {n} years of annual peak discharges. The three largest are {fnum(ranked[0])}, {fnum(ranked[1])} and {fnum(ranked[2])} cfs. "
        f"What is the recurrence interval of the {fnum(third)} cfs flood, its chance in any one year, and the chance of at least one flood that large in the next {k3} years?",
        [f"Rank the annual peaks from largest to smallest with 1 for the largest. The {fnum(third)} cfs flood is the 3rd largest, so m = 3.",
         f"Recurrence interval T = (n + 1) / m = ({n} + 1) / 3 = {T3:.2f} years.",
         f"The chance in any one year is 1 / T = 1 / {T3:.2f} = {p3:.3f}, about {100 * p3:.1f}%.",
         f"Chance of at least one in {k3} years = 1 - (1 - 1/T)^{k3} = 1 - (1 - {p3:.3f})^{k3} = {pk3:.3f}, about {100 * pk3:.0f}%.",
         f"The largest peak, {fnum(ranked[0])} cfs, has m = 1, so T = {n + 1} / 1 = {n + 1} years: the record is only {n} years long, so this is an estimate, not a promise.",
         f"If flood stage is reached at a discharge of {fnum(flood_q)} cfs, {len(exceed)} of the {n} years in this record reached it."],
        cite_terms=["recurrence interval", "annual peak", "exceedance probability", "flood stage"],
        computed={"kind": "prob_at_least_one", "inputs": {"T": T3, "years": k3}, "answer": pk3}))

    # ---- calc-1: T from a list of 12 peaks
    rec1 = [1800, 2600, 1200, 3100, 2200, 900, 1500, 2900, 1700, 2000, 2500, 1300]
    tgt = 2500
    m1 = rank_of_value(rec1, tgt)                                    # 4
    a1 = recurrence_of_value(rec1, tgt)                              # 3.25
    asc_rank = 1 + sum(1 for v in rec1 if v < tgt)
    wr1 = [(len(rec1) / m1, "Used n / m; the recurrence interval is (n + 1) / m."),
           ((len(rec1) + 1) / asc_rank, "Ranked from the smallest flow; rank 1 must be the LARGEST flood."),
           (m1 / (len(rec1) + 1), "Inverted the formula; that is closer to a probability, and the interval is (n + 1) divided by the rank.")]
    _gap(a1, [x for x, _ in wr1])
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-1", "Recurrence interval from a record",
        f"A gauge has {len(rec1)} years of annual peak flows (cfs): {', '.join(str(v) for v in rec1)}. Use T = (n + 1) / m, where n is the number of years of record and m is the rank with m = 1 for the largest flow. What is the recurrence interval of the {tgt:,} cfs flow (2 decimals)?",
        a1, wr1, _fmt_years,
        f"Ranked from largest: {', '.join(f'{v:,} ({i + 1})' for i, v in enumerate(sorted(rec1, reverse=True)[:m1]))}. So m = {m1} and T = ({len(rec1)} + 1) / {m1} = {a1:.2f} years.",
        "application", rng, computed={"kind": "fl_recurrence_of_value", "inputs": {"values": [float(v) for v in rec1], "target": float(tgt)}, "answer": a1},
        cite_terms=["recurrence interval", "annual peak"]))

    # ---- calc-2: exceedance probability
    T2 = 25.0
    a2 = 100 * D.exceedance_probability(T2)                          # 4
    wr2 = [(T2, "Treated the recurrence interval in years as if it were a percent; the chance is 1 / T."),
           (100 - a2, "Gave the chance that the flood does NOT happen in a year (100% minus the exceedance chance)."),
           (a2 / 100, "Wrote the probability 0.04 as if it were already a percent; as a percent it is 4%.")]
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-2", "Yearly chance of a flood",
        f"A flood on a river has a recurrence interval of {T2:g} years. What is the chance (annual exceedance probability) that a flood of at least this size occurs in any one year?",
        a2, wr2, lambda x: f"{x:g}%",
        f"Chance = 1 / T = 1 / {T2:g} = {a2 / 100:g}, which is {a2:g}%.",
        "application", rng, computed={"kind": "exceedance_probability", "inputs": {"T": T2}, "answer": a2 / 100},
        cite_terms=["exceedance probability", "recurrence interval"]))
    # the stored record compares the probability (a fraction) so the validator can re-derive it
    ex.checkpoints[-1]["computed"]["answer"] = D.exceedance_probability(T2)

    # ---- calc-3: at least one in k years
    T3c, k3c = 10.0, 5
    a3 = 100 * D.prob_at_least_one(T3c, k3c)                         # 40.95
    wr3 = [(100 * k3c / T3c, "Added the yearly chances (5 x 10%); the chances overlap, so the correct formula is 1 - (1 - 1/T)^k."),
           (100 / T3c, "Gave the chance for ONE year; the question asks about five years."),
           (100 * (1 - 1 / T3c) ** k3c, "Gave the chance of NO flood in five years; subtract it from 1 to get at least one.")]
    _gap(a3, [x for x, _ in wr3])
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-3", "At least one flood in several years",
        f"A 10-year flood has a 1-in-10 chance of being equaled or exceeded in any year, and years are independent. Use chance of at least one = 1 - (1 - 1/T)^k. What is the chance of at least one 10-year flood in the next 5 years (nearest whole percent)?",
        a3, wr3, lambda x: f"{x:.0f}%",
        f"1 - (1 - 0.1)^5 = 1 - 0.9^5 = 1 - {0.9 ** 5:.4f} = {a3 / 100:.4f}, about {a3:.0f}%.",
        "application", rng, computed={"kind": "prob_at_least_one", "inputs": {"T": T3c, "years": k3c}, "answer": a3 / 100},
        cite_terms=["recurrence interval", "exceedance probability", "flood"]))

    # ---- calc-4: no "due" floods
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-4", "After a 100-year flood",
        "A flood as large as the 100-year flood happens this year. Assuming flood chances are the same and independent from year to year, what is the chance that a flood at least that large happens next year?",
        "1 in 100 (1%), the same as in any other year",
        [("0%, because a flood this big cannot happen again for another 100 years",
          "A recurrence interval is an AVERAGE gap, not a schedule; each year starts with the same 1-in-100 chance."),
         ("Less than 1%, because the river has just released its flood water",
          "A flood does not use up future floods; the chance next year is unchanged."),
         ("About 50%, because a flood either happens or it does not",
          "Two possible outcomes are not equally likely; the chance is 1 in 100, not 1 in 2.")],
        f"The 100-year flood is the 1-percent annual exceedance probability flood: {100 * D.exceedance_probability(100):g}% in every year, whatever happened last year.",
        "transfer", rng, computed={"kind": "exceedance_probability", "inputs": {"T": 100}, "answer": D.exceedance_probability(100)},
        cite_terms=["100-year flood", "exceedance probability", "recurrence interval"]))

    # ---- calc-5: largest of a 30-year record
    n5 = 30
    a5 = D.recurrence_interval(n5, 1)                                # 31
    wr5 = [(n5 / 1, "Used n / m; the recurrence interval is (n + 1) / m."),
           (1.0, "Gave the rank itself; the interval is (n + 1) divided by the rank."),
           (1 / a5, "Gave the yearly chance as a fraction (1/31); the question asks for the recurrence interval in years.")]
    _gap(a5, [x for x, _ in wr5])
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-5", "The largest flood on record",
        f"A gauge has {n5} years of annual peak flows. Using T = (n + 1) / m, with m = 1 for the largest flow, what recurrence interval is assigned to the largest peak in the record?",
        a5, wr5, _fmt_years,
        f"The largest flow has m = 1, so T = ({n5} + 1) / 1 = {a5:g} years.",
        "application", rng, computed={"kind": "recurrence_interval", "inputs": {"n_years": n5, "rank": 1}, "answer": a5},
        cite_terms=["recurrence interval", "annual peak"]))

    # ---- calc-6: match
    idx = {g["term"]: i for i, g in enumerate(GLOSSARY)}
    ex.checkpoints.append(match_item(f"{SLUG}-calc-6", "Name the term", GLOSSARY, idx["Annual exceedance probability"], rng,
                                     cite_terms=["exceedance probability"], level="recall"))

    # ---- calc-7: the record changes the estimate
    n7a, m7a = 40, 2
    n7b, m7b = 45, 4
    a7 = D.recurrence_interval(n7b, m7b)                             # 11.5
    wr7 = [(D.recurrence_interval(n7a, m7a), "Kept the old 40-year result; the interval must be recalculated with the new record length and rank."),
           (D.recurrence_interval(n7b, m7a), "Updated the record length but kept rank 2; two larger floods came along, so the flood is now 4th largest."),
           (D.recurrence_interval(n7a, m7b), "Updated the rank but kept n = 40; the record is now 45 years long.")]
    _gap(a7, [x for x, _ in wr7])
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-7", "A longer record changes the estimate",
        "In a 40-year record, an 8,000 cfs flood was the 2nd largest peak. In the next 5 years, two floods larger than 8,000 cfs occur. Using T = (n + 1) / m for the whole 45-year record, with m = 1 for the largest, what is the recurrence interval of the 8,000 cfs flood now?",
        a7, wr7, _fmt_years,
        f"Two larger floods were added, so the 8,000 cfs flood is now 4th largest: m = {m7b} and T = ({n7b} + 1) / {m7b} = {a7:.2f} years. Estimates change as the record grows.",
        "transfer", rng, computed={"kind": "recurrence_interval", "inputs": {"n_years": n7b, "rank": m7b}, "answer": a7},
        cite_terms=["recurrence interval", "annual peak", "flood frequency"]))
    ex.teaching.append({
        "type": "property_cards", "heading": 'Return period', "body": "A term the practice questions rely on.",
        "cards": [{"name": 'Return period', "cue": 'Another name for recurrence interval', "detail": 'A return period, also called a recurrence interval, is the estimated average time between events such as floods. A flood with a 1-percent annual exceedance probability is the 100-year flood.'}],
        "cite_terms": ['return period', 'exceedance probability']})
    return ex
