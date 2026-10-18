"""fw-reservoirs-residence-time-budgets: storage reservoirs, residence times and water budgets.

Scope 3.a.ii (Storage reservoirs, residence times, and water budgets).
Sources in the event's source map: Wikipedia "Water cycle" (id 1175: reservoir residence-time table, ocean
volume 1,338,000,000 km3 of 1,386,000,000 km3, ice 24,064,000 km3, "residence time = volume / rate of flow"),
Wikipedia "Precipitation" (1170: 505,000 km3 per year, 398,000 over oceans, 107,000 over land), Wikipedia
"Water balance" (1005: inflow = outflow + change in storage) and USGS "Groundwater storage" (956:
23,400,000 km3 of groundwater, 10,530,000 km3 fresh). Ocean evaporation 434,000 km3 per year is from 1175.
The residence times in the first figure are the 1175 table values verbatim. The lake, aquifer and
comparison scenarios are invented teaching numbers and are labelled as such.
Convention: residence time = volume stored / flux through it, both in the same volume units and
the same time unit; for a reservoir in steady state the inflow and the outflow are equal.
"""
from __future__ import annotations

import math

from matplotlib.patches import FancyArrowPatch, Rectangle

from app.services.fw_course import derive as D
from app.services.fw_course.common import (
    C_INK, C_ORANGE, C_PURPLE, C_ROCK, C_WATER, C_WATER_LIGHT, C_GREEN,
    BuildCtx, LessonExtras, Refuse, checkpoint, fnum, match_item, numeric_choices, worked_example,
)
from app.services.fw_course.derive import derive

SLUG = "fw-reservoirs-residence-time-budgets"


# ----------------------------------------------------------------------------- local formulas
@derive("resv_flux_from_residence")
def resv_flux_from_residence(storage: float, residence: float) -> float:
    """Steady-state throughflow = storage / residence time."""
    return storage / residence


@derive("resv_net_change")
def resv_net_change(inflow: float, outflow: float) -> float:
    """Change in storage over a period = total inflow - total outflow (same units)."""
    return inflow - outflow


# ----------------------------------------------------------------------------- vetted tables
# Residence times verbatim from the Water cycle article's table (id 1175): name, low, high (years), label.
RES_TABLE = [
    ("Atmosphere", 9 / 365, 9 / 365, "9 days"),
    ("Soil moisture", 1 / 12, 2 / 12, "1 to 2 months"),
    ("Rivers", 2 / 12, 6 / 12, "2 to 6 months"),
    ("Seasonal snow cover", 2 / 12, 6 / 12, "2 to 6 months"),
    ("Glaciers", 20, 100, "20 to 100 years"),
    ("Lakes", 50, 100, "50 to 100 years"),
    ("Groundwater, shallow", 100, 200, "100 to 200 years"),
    ("Oceans", 3200, 3200, "3,200 years"),
    ("Groundwater, deep", 10000, 10000, "10,000 years"),
    ("Antarctica (ice)", 20000, 20000, "20,000 years"),
]

TERMS = [
    {"term": "Reservoir (store)", "group": "budget",
     "desc": "A place where water is held, such as an ocean, a lake, an ice sheet, an aquifer or the atmosphere."},
    {"term": "Flux", "group": "budget",
     "desc": "The amount of water moving into or out of a reservoir per unit of time, such as cubic kilometres per year."},
    {"term": "Residence time", "group": "budget",
     "desc": "The average time a unit of water spends in a reservoir, found by dividing the volume stored by the rate of flow through it."},
    {"term": "Steady state", "group": "budget",
     "desc": "A condition in which a reservoir's inflow equals its outflow, so the volume stored stays the same."},
    {"term": "Change in storage", "group": "budget",
     "desc": "Total inflow minus total outflow over a period; a positive value means the reservoir gained water."},
    {"term": "Water budget", "group": "budget",
     "desc": "An accounting of all the water entering, leaving and being stored in a defined area or water body over a period."},
]


def _fmt(v: float) -> str:
    return fnum(v, 1) if abs(v) >= 1 else fnum(v, 2)


def _nc(*args, **kw):
    """numeric_choices plus a guard: no distractor may sit within 4 percent of the key or of each other."""
    answer, wrong = args[3], args[4]
    vals = [answer] + [w[0] for w in wrong]
    for i in range(len(vals)):
        for j in range(i + 1, len(vals)):
            a, b = vals[i], vals[j]
            if abs(a - b) <= 0.04 * max(abs(a), abs(b), 1e-12):
                raise Refuse(f"{args[0]}: choices {a} and {b} are too close")
    return numeric_choices(*args, **kw)


# ----------------------------------------------------------------------------- figures
def _residence_ranges(figs) -> None:
    fig, ax = figs.new(8, 6)
    rows = sorted(RES_TABLE, key=lambda r: (r[1] * r[2]) ** 0.5)
    ax.set_xscale("log")
    for i, (name, lo, hi, label) in enumerate(rows):
        if hi > lo * 1.0001:
            ax.barh(i, hi - lo, left=lo, height=0.5, color=C_WATER, edgecolor=C_INK, lw=0.8)
        else:
            ax.plot([lo], [i], marker="D", ms=9, color=C_ORANGE, mec=C_INK)
        ax.text(max(hi, lo) * 1.35, i, label, va="center", ha="left", fontsize=9.5, color=C_INK)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows], fontsize=10)
    ticks = [1 / 365, 1 / 12, 1, 10, 100, 1000, 10000]
    ax.set_xticks(ticks)
    ax.set_xticklabels(["1 day", "1 month", "1 year", "10 yr", "100 yr", "1,000 yr", "10,000 yr"], fontsize=9, rotation=30)
    ax.minorticks_off()
    ax.set_xlim(0.01, 1.2e6)
    ax.set_xlabel("Average residence time (log scale)")
    ax.grid(axis="x", color="#dddddd", lw=0.8)
    ax.set_axisbelow(True)
    ax.set_title("How long water stays in each reservoir")
    figs.save(fig, "residence-times",
              alt="Horizontal log-scale chart of average residence times: atmosphere 9 days, soil moisture and rivers a few months, glaciers and lakes decades, groundwater centuries to 10,000 years, oceans 3,200 years and Antarctic ice 20,000 years.",
              label="Residence times of the main reservoirs",
              note="Bars are ranges and diamonds are single estimates; the scale is logarithmic, so each step to the right is ten times longer.",
              generator="fw_course.lessons.reservoirs_residence_time_budgets._residence_ranges")


def _tank(figs, V, Q_in, Q_out, T) -> None:
    fig, ax = figs.new(8, 6)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 75)
    ax.axis("off")
    ax.add_patch(Rectangle((30, 18), 40, 34, fc=C_WATER_LIGHT, ec=C_INK, lw=2.5))
    ax.add_patch(Rectangle((30, 18), 40, 24, fc=C_WATER, ec="none", alpha=0.85))
    ax.text(50, 30, f"Reservoir\nstorage S = {V} km³", ha="center", va="center", color="white",
            fontsize=12, weight="bold")

    def arrow(p, q, color):
        ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=28, lw=4, color=color))

    arrow((4, 35), (29, 35), C_GREEN)
    ax.text(15, 41, f"Inflow\n{Q_in} km³/yr", ha="center", va="bottom", fontsize=11, weight="bold", color=C_GREEN)
    arrow((71, 35), (96, 35), C_ORANGE)
    ax.text(85, 41, f"Outflow\n{Q_out} km³/yr", ha="center", va="bottom", fontsize=11, weight="bold", color=C_ORANGE)
    ax.text(50, 62, "Residence time  =  storage ÷ flux", ha="center", fontsize=13, weight="bold", color=C_INK)
    ax.text(50, 8, f"T = {V} ÷ {Q_out} = {T:.1f} years", ha="center", fontsize=13, color=C_INK,
            bbox=dict(boxstyle="round,pad=0.4", fc="#fff8e1", ec=C_INK))
    ax.text(50, 56, "(steady state: inflow = outflow)", ha="center", fontsize=10, color=C_ROCK)
    ax.set_title("A reservoir as a tank with a flow through it")
    figs.save(fig, "tank",
              alt=f"Diagram of a lake drawn as a tank holding {V} cubic kilometres, with an inflow arrow and an outflow arrow of {Q_out} cubic kilometres per year each and the residence time equation.",
              label="Storage, flux and residence time",
              note="A reservoir that fills as fast as it empties is in steady state, and its residence time is the volume divided by either flow.",
              generator="fw_course.lessons.reservoirs_residence_time_budgets._tank")


# ----------------------------------------------------------------------------- build
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The first chart ranks real reservoirs by how long water stays; the second shows the storage-over-flux rule on one lake.")

    # ---- worked-example numbers (also drawn in the tank figure)
    V, Qin = 4.8, 1.6
    T = D.residence_time(V, Qin)
    dS_ex = resv_net_change(Qin, Qin)
    ex.facts = {"lake_V_km3": V, "lake_Q_km3yr": Qin, "lake_T_yr": T}
    _residence_ranges(ctx.figs)
    _tank(ctx.figs, V, Qin, Qin, T)

    ex.worked_examples.append(worked_example(
        "Residence time of a lake",
        f"A lake holds {V} km³ of water. A river brings in {Qin} km³ per year and the lake outflow is also {Qin} km³ per year, "
        "so the lake stays at the same level. What is the average residence time of the water?",
        [f"Residence time is the volume stored divided by the flux through the reservoir: T = S ÷ Q, with both in the same volume unit.",
         f"The inflow equals the outflow ({Qin} km³ per year each), so the change in storage is {fnum(dS_ex, 1)} km³ and the lake is in steady state; either flow can be used as the flux.",
         f"Substitute: T = {V} km³ ÷ {Qin} km³ per year = {T:.1f} years.",
         f"The units work out because km³ divided by km³ per year leaves years.",
         f"So an average drop of water spends about {T:.0f} years in this lake before leaving, which is the same as saying the lake's volume is replaced about once every {T:.0f} years."],
        cite_terms=["residence time", "reservoir", "volume"],
        computed={"kind": "residence_time", "inputs": {"storage": V, "flux": Qin}, "answer": T}))

    # second example: an aquifer budget with three terms
    rech, pump, disc = 80, 55, 20            # million m3 per year (teaching numbers)
    out_total = pump + disc
    dS2 = resv_net_change(rech, out_total)
    ex.facts.update({"aq_recharge": rech, "aq_pumping": pump, "aq_discharge": disc, "aq_dS": dS2})
    ex.worked_examples.append(worked_example(
        "Budget for an aquifer",
        f"In one year an aquifer receives {rech} million m³ of recharge. People pump out {pump} million m³ and springs and seeps "
        f"discharge another {disc} million m³ to streams. How did the water stored in the aquifer change?",
        ["List every input and every output with the same units and the same year: the only input is recharge; the outputs are pumping and natural discharge.",
         f"Total inflow = {rech} million m³. Total outflow = {pump} + {disc} = {out_total} million m³.",
         f"Change in storage = inflow - outflow = {rech} - {out_total} = {fnum(dS2)} million m³.",
         f"The result is positive, so the aquifer gained {fnum(dS2)} million m³ of stored water that year.",
         "If the answer had been negative, the aquifer would be shrinking and its water table would be falling."],
        cite_terms=["water budget", "groundwater", "change in storage", "inflow", "outflow"],
        computed={"kind": "resv_net_change", "inputs": {"inflow": rech, "outflow": out_total}, "answer": dS2}))

    # ---- checkpoints
    # 1: residence time of a lake
    V1, Q1 = 9.0, 1.5
    a1 = D.residence_time(V1, Q1)
    ex.checkpoints.append(_nc(
        f"{SLUG}-calc-1", "Residence time",
        f"A lake in steady state holds {V1} km³ of water and the river flowing out of it carries {Q1} km³ per year. "
        "Use residence time = volume stored ÷ flux. What is the average residence time of the water in the lake?",
        a1, [(Q1 / V1, "Inverted the ratio: residence time is storage divided by flux, not flux divided by storage."),
             (V1 * Q1, "Multiplied volume and flux; residence time is volume divided by flux, and km³ times km³ per year is not a time."),
             (V1 - Q1, "Subtracted the flux from the volume; the units (km³ minus km³ per year) do not match and the result is not a time.")],
        lambda v: f"{_fmt(v)} years", f"T = V ÷ Q = {V1} km³ ÷ {Q1} km³ per year = {a1:.1f} years.",
        "application", rng, computed={"kind": "residence_time", "inputs": {"storage": V1, "flux": Q1}, "answer": a1},
        cite_terms=["residence time", "lake"]))

    # 2: ocean residence time from real volumes and fluxes
    Vo, Evap, PrecO, PrecL = 1_338_000_000, 434_000, 398_000, 107_000
    a2 = D.residence_time(Vo, Evap)
    r2 = lambda v: round(v, -2)
    ex.facts.update({"ocean_T_yr": a2})
    ex.checkpoints.append(_nc(
        f"{SLUG}-calc-2", "The ocean reservoir",
        f"The ocean stores about {fnum(Vo)} km³ of water. Each year about {fnum(Evap)} km³ evaporates from the ocean, "
        f"{fnum(PrecO)} km³ of precipitation falls on the ocean and {fnum(PrecL)} km³ falls on land. "
        "Treat the ocean as being in steady state with water leaving it only by evaporation, and use residence time = volume stored ÷ flux. "
        "What is the residence time, rounded to the nearest 100 years?",
        r2(a2), [(r2(D.residence_time(Vo, PrecO)), "Used the precipitation falling on the ocean as the flux; the water LEAVES the ocean by evaporation, so that is the outflow to use."),
                 (r2(D.residence_time(Vo, PrecL)), "Used the precipitation falling on land, which is not a flux through the ocean at all."),
                 (r2(D.residence_time(Vo, Evap + PrecO)), "Added the inflow and the outflow; in steady state they are the same flow counted twice, so only one is used.")],
        lambda v: f"about {fnum(v)} years",
        f"T = {fnum(Vo)} ÷ {fnum(Evap)} = {a2:,.0f} years, or about {fnum(r2(a2))} years. Published tables give about 3,200 years because they use slightly different flux estimates; both say the oceans hold water for thousands of years.",
        "application", rng, computed={"kind": "residence_time", "inputs": {"storage": Vo, "flux": Evap}, "answer": a2},
        cite_terms=["ocean", "evaporation", "residence time"]))

    # 3: vocabulary from the vetted table
    idx = {r["term"]: i for i, r in enumerate(TERMS)}
    ex.checkpoints.append(match_item(f"{SLUG}-calc-3", "Name the idea", TERMS, idx["Steady state"], rng,
                                     cite_terms=["steady state", "inflow", "outflow"]))

    # 4: aquifer budget
    r4, p4, d4 = 120, 150, 40
    a4 = resv_net_change(r4, p4 + d4)
    wording = lambda v: (f"Storage falls by {fnum(abs(v))} million m³" if v < 0 else f"Storage rises by {fnum(v)} million m³")
    ex.checkpoints.append(_nc(
        f"{SLUG}-calc-4", "Balance the aquifer",
        f"In a year an aquifer receives {r4} million m³ of recharge. Pumping removes {p4} million m³ and natural discharge to streams removes {d4} million m³. "
        "Using change in storage = total inflow - total outflow, what happens to the water stored in the aquifer?",
        a4, [(r4 - p4, "Left out the natural discharge; every output must be subtracted, not just pumping."),
             (-a4, "Reversed the sign: more leaving than entering means storage falls."),
             (r4 + p4 - d4, "Treated pumping as an input; water pumped out of the ground is an output.")],
        wording, f"Outflow = {p4} + {d4} = {p4 + d4} million m³, so the change is {r4} - {p4 + d4} = {a4} million m³: the aquifer lost water.",
        "application", rng, computed={"kind": "resv_net_change", "inputs": {"inflow": r4, "outflow": p4 + d4}, "answer": a4},
        cite_terms=["groundwater", "recharge", "water budget"]))

    # 5: back-solve the flux
    V5, T5 = 240, 8
    a5 = resv_flux_from_residence(V5, T5)
    ex.checkpoints.append(_nc(
        f"{SLUG}-calc-5", "Find the flux",
        f"A reservoir in steady state stores {V5} km³ and the average residence time of its water is {T5} years. "
        "Using residence time = volume stored ÷ flux, how much water flows through the reservoir each year?",
        a5, [(V5 * T5, "Multiplied storage by residence time; the flux is storage divided by residence time."),
             (T5 / V5, "Inverted the rearrangement: flux = storage ÷ residence time, not residence time ÷ storage."),
             (V5 - T5, "Subtracted years from km³; the units do not match.")],
        lambda v: f"{_fmt(v)} km³ per year", f"Flux = S ÷ T = {V5} ÷ {T5} = {a5:.0f} km³ per year.",
        "application", rng, computed={"kind": "resv_flux_from_residence", "inputs": {"storage": V5, "residence": T5}, "answer": a5},
        cite_terms=["residence time", "flux"]))

    # 6: compare two reservoirs (storage is not residence time)
    SA, FA, SB, FB = 500, 100, 40, 4
    tA, tB = D.residence_time(SA, FA), D.residence_time(SB, FB)
    if abs(tA - tB) < 1:
        raise Refuse("reservoir comparison would tie")
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-6", "Which holds water longer?",
        f"Reservoir A stores {SA} km³ and has a flux of {FA} km³ per year. Reservoir B stores {SB} km³ and has a flux of {FB} km³ per year. "
        "Both are in steady state. Using residence time = volume stored ÷ flux, in which reservoir does water stay longer on average?",
        f"Reservoir B, about {tB:.0f} years compared with {tA:.0f} years in A",
        [(f"Reservoir A, because it holds more water", "Confused storage with residence time: a big reservoir with a big flux can still turn over fast."),
         (f"Reservoir A, because its flux is larger", "A larger flux shortens residence time when storage is fixed; the two must be divided, not judged one at a time."),
         (f"Neither, because both are in steady state", "Steady state only means inflow equals outflow; the residence times still differ when the ratios differ.")],
        f"Residence time of A = {SA} ÷ {FA} = {tA:.0f} years; of B = {SB} ÷ {FB} = {tB:.0f} years. Water stays twice as long in the smaller reservoir B.",
        "transfer", rng, computed={"kind": "residence_time", "inputs": {"storage": SB, "flux": FB}, "answer": tB},
        cite_terms=["residence time", "reservoir"]))

    # 7: drought lengthens residence time
    V7, Qb, Qa = 3.6, 1.2, 0.9
    a7 = D.residence_time(V7, Qa)
    ex.checkpoints.append(_nc(
        f"{SLUG}-calc-7", "A drought year",
        f"A lake holds {V7} km³. Before a drought its outflow was {Qb} km³ per year. During the drought the outflow falls to {Qa} km³ per year while the volume stays at {V7} km³. "
        "Using residence time = volume stored ÷ flux, what is the new residence time?",
        a7, [(D.residence_time(V7, Qb), "Used the outflow from before the drought instead of the new, smaller flux."),
             (D.residence_time(V7, Qb - Qa), "Divided by the DROP in flow (the difference) instead of the new flow itself."),
             (Qa / V7, "Inverted the ratio: residence time is volume divided by flux.")],
        lambda v: f"{_fmt(v)} years",
        f"T = {V7} ÷ {Qa} = {a7:.1f} years, up from {D.residence_time(V7, Qb):.1f} years: slower flow through the same volume means water stays longer.",
        "transfer", rng, computed={"kind": "residence_time", "inputs": {"storage": V7, "flux": Qa}, "answer": a7},
        cite_terms=["residence time", "lake", "outflow"]))
    return ex
