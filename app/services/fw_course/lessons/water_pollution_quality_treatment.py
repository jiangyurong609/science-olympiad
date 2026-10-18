"""fw-water-pollution-quality-treatment: sources, quality indicators and treatment of fresh water.

Scope 3.j.iii (water pollution: types, sources, transport). Source support (local DB, event 58):
wikipedia Eutrophication (nutrient pollution from sewage, fertilizer runoff and other sources causes
algal blooms and bacterial growth that deplete dissolved oxygen; freshwater bodies are usually
phosphorus-limited), Nonpoint_source_pollution and Agricultural_pollution (diffuse runoff; fertilizer
nitrogen and phosphorus lost as runoff), EPA CADDIS Dissolved_oxygen (oxygen enters by absorption and
by photosynthesis; warm water holds less dissolved oxygen; nutrient-driven plant growth raises oxygen
by day and increases oxygen demand by respiration at night; decomposition of dead plants consumes
oxygen), Turbidity (cloudiness from suspended particles, measured in NTU), Water_treatment and
Coagulation_(water_treatment) (coagulation and flocculation clump fine particles so they can be
removed by sedimentation and filtration; disinfection kills microbes), Groundwater_pollution.
The oxygen-saturation values (freshwater, sea-level pressure, 10 C = 11.3 and 30 C = 7.6 mg/L) are
standard reference values NOT stated on the crawled pages and are flagged for a human check. All
river and lake measurements are example data stated as such. Load uses derive.mass_load
(kg/day = mg/L x m3/s x 86.4) and the flow-weighted mixing uses derive.dilution_mix.
"""
from __future__ import annotations

import numpy as np
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle

from app.services.fw_course import derive as D
from app.services.fw_course.common import (
    C_BROWN, C_CLAY, C_GREEN, C_INK, C_ORANGE, C_PURPLE, C_RED, C_ROCK, C_ROCK_LIGHT, C_SAND, C_WATER,
    C_WATER_LIGHT, BuildCtx, LessonExtras, Refuse, checkpoint, fnum, match_item, numeric_choices, worked_example,
)

SLUG = "fw-water-pollution-quality-treatment"

# standard freshwater saturation (mg/L at sea-level pressure) by water temperature (deg C); flagged for human check
O2_SAT = {0: 14.6, 5: 12.8, 10: 11.3, 15: 10.1, 20: 9.1, 25: 8.3, 30: 7.6}


# --------------------------------------------------------------------------- own formulas
@D.derive("wpq_o2_capacity_drop")
def wpq_o2_capacity_drop(t_cool_c: float, t_warm_c: float) -> float:
    """Fall in the oxygen the water can hold (mg/L) when it warms from t_cool to t_warm (table values)."""
    return O2_SAT[int(t_cool_c)] - O2_SAT[int(t_warm_c)]


@D.derive("wpq_day_night_swing")
def wpq_day_night_swing(do_by_hour: dict) -> float:
    """Largest minus smallest dissolved-oxygen reading over a day (mg/L)."""
    vals = list(do_by_hour.values())
    return max(vals) - min(vals)


# --------------------------------------------------------------------------- vetted table
TERMS = [
    {"term": "Point source", "group": "source",
     "desc": "Pollution that enters from one identifiable place, such as a discharge pipe from a factory or sewage plant."},
    {"term": "Nonpoint source", "group": "source",
     "desc": "Pollution that washes in from many scattered places, such as fertilizer and soil running off fields and streets."},
    {"term": "Eutrophication", "group": "process",
     "desc": "Nutrient enrichment that feeds algal growth, followed by decay that uses up the dissolved oxygen."},
    {"term": "Coagulation", "group": "treatment",
     "desc": "A chemical is added so tiny suspended particles stick together into larger clumps."},
    {"term": "Sedimentation", "group": "treatment",
     "desc": "Water sits in a tank so heavy clumps settle to the bottom."},
    {"term": "Filtration", "group": "treatment",
     "desc": "Water passes through sand or other media that traps the remaining small particles."},
    {"term": "Disinfection", "group": "treatment",
     "desc": "Chlorine, ultraviolet light or another agent kills the remaining disease-causing microbes."},
]


# --------------------------------------------------------------------------- figures
def _box(ax, x, y, w, h, title, sub, glyph, rng):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.5,rounding_size=2", fc="#f4f8fb", ec=C_INK, lw=1.4))
    ax.text(x + w / 2, y + h - 3.2, title, ha="center", va="center", fontsize=10.5, weight="bold", color=C_INK)
    ax.text(x + w / 2, y + h - 8.6, sub, ha="center", va="center", fontsize=9, color=C_INK)
    gx0, gx1, gy0, gy1 = x + 3, x + w - 3, y + 2.2, y + 8.6
    ax.add_patch(Rectangle((gx0, gy0), gx1 - gx0, gy1 - gy0, fc=C_WATER_LIGHT, ec="none", alpha=0.6))
    if glyph == "dots":
        for _ in range(26):
            ax.add_patch(Circle((gx0 + 0.8 + rng.random() * (gx1 - gx0 - 1.6), gy0 + 0.8 + rng.random() * (gy1 - gy0 - 1.6)), 0.38, fc=C_BROWN, ec="none"))
    elif glyph == "clumps":
        for cx in np.linspace(gx0 + 3, gx1 - 3, 4):
            cy = gy0 + 1.6 + rng.random() * (gy1 - gy0 - 3.2)
            for dx, dy in ((0, 0), (0.7, 0.3), (-0.6, 0.4), (0.2, -0.6)):
                ax.add_patch(Circle((cx + dx, cy + dy), 0.62, fc=C_BROWN, ec="none"))
    elif glyph == "settled":
        for cx in np.linspace(gx0 + 2, gx1 - 2, 9):
            ax.add_patch(Circle((cx, gy0 + 0.8 + rng.random() * 0.6), 0.7, fc=C_BROWN, ec="none"))
    elif glyph == "filter":
        ax.add_patch(Rectangle((gx0, gy0), gx1 - gx0, 2.2, fc=C_SAND, ec=C_BROWN, lw=0.8, hatch="..."))
        for cx in np.linspace(gx0 + 2, gx1 - 2, 6):
            ax.add_patch(Circle((cx, gy1 - 1.2), 0.35, fc=C_BROWN, ec="none"))
    elif glyph == "microbes":
        for cx in np.linspace(gx0 + 2, gx1 - 2, 5):
            cy = gy0 + 1.2 + rng.random() * (gy1 - gy0 - 2.4)
            ax.plot([cx - 0.6, cx + 0.6], [cy - 0.6, cy + 0.6], color=C_RED, lw=1.6)
            ax.plot([cx - 0.6, cx + 0.6], [cy + 0.6, cy - 0.6], color=C_RED, lw=1.6)


def _fig_train(figs, rng):
    fig, ax = figs.new(8, 6)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 75)
    ax.axis("off")
    w, h = 27, 25
    row1, row2 = 44, 8
    xs = [3, 37, 71]
    _box(ax, xs[0], row1, w, h, "1 Raw water", "muddy, with microbes", "dots", rng)
    _box(ax, xs[1], row1, w, h, "2 Coagulation", "chemical makes clumps", "clumps", rng)
    _box(ax, xs[2], row1, w, h, "3 Sedimentation", "clumps settle out", "settled", rng)
    _box(ax, xs[0], row2, w, h, "4 Filtration", "sand traps what is left", "filter", rng)
    _box(ax, xs[1], row2, w, h, "5 Disinfection", "kills disease microbes", "microbes", rng)
    _box(ax, xs[2], row2, w, h, "6 Clean water", "to storage and taps", "none", rng)

    def arrow(p, q, rad=0.0):
        ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=18, lw=2.4, color=C_INK,
                                     connectionstyle=f"arc3,rad={rad}", zorder=6))

    arrow((xs[0] + w + 1.2, row1 + h / 2), (xs[1] - 1.2, row1 + h / 2))
    arrow((xs[1] + w + 1.2, row1 + h / 2), (xs[2] - 1.2, row1 + h / 2))
    arrow((xs[2] + w / 2, row1 - 1.2), (xs[0] + w / 2, row2 + h + 1.2), rad=0.0)
    arrow((xs[0] + w + 1.2, row2 + h / 2), (xs[1] - 1.2, row2 + h / 2))
    arrow((xs[1] + w + 1.2, row2 + h / 2), (xs[2] - 1.2, row2 + h / 2))
    ax.set_title("A conventional drinking-water treatment train")
    figs.save(fig, "treatment-train", alt="Flow diagram of six boxes in order: raw muddy water, coagulation where particles clump, sedimentation where clumps settle, filtration through sand, disinfection that kills microbes, and clean water to storage, joined by arrows.",
              label="Water treatment steps in order", note="Each step removes what the one before cannot: clump the particles, settle them, filter the rest, then kill microbes.",
              generator="fw_course.lessons.water_pollution_quality_treatment._fig_train")


def _do_curve(t, mean, amp):
    return mean + amp * np.sin(2 * np.pi * (t - 9) / 24)


def _fig_oxygen(figs):
    import matplotlib.pyplot as plt
    fig, (top, bot) = plt.subplots(2, 1, figsize=(8, 6), gridspec_kw={"height_ratios": [1.5, 1]})
    t = np.linspace(0, 24, 241)
    top.plot(t, _do_curve(t, 8.5, 1.2), color=C_GREEN, lw=2.8, ls="-", label="Clear pond, few nutrients")
    top.plot(t, _do_curve(t, 6.0, 4.0), color=C_ORANGE, lw=2.8, ls="--", label="Nutrient-rich pond, heavy algae")
    top.axhline(5, color=C_RED, lw=1.4, ls=":")
    top.text(8.8, 4.85, "5 mg/L: example minimum for fish", fontsize=9.5, color=C_RED, va="top")
    top.axvspan(0, 6, color="#e7e7ef", alpha=0.7)
    top.axvspan(18, 24, color="#e7e7ef", alpha=0.7)
    top.text(3, 11.0, "night", ha="center", fontsize=9.5)
    top.text(21, 11.0, "night", ha="center", fontsize=9.5)
    top.text(12, 11.0, "day", ha="center", fontsize=9.5)
    top.set_xlim(0, 24)
    top.set_ylim(1, 12)
    top.set_xticks(range(0, 25, 3))
    top.set_xlabel("Hour of day")
    top.set_ylabel("Dissolved oxygen (mg/L)")
    top.set_title("Dissolved oxygen over one day (example data)")
    top.legend(loc="lower center", fontsize=9, frameon=True, ncol=1, bbox_to_anchor=(0.5, 0.0))
    temps = sorted(O2_SAT)
    bot.plot(temps, [O2_SAT[k] for k in temps], "o-", color=C_WATER, lw=2.6, ms=7)
    bot.set_xlabel("Water temperature (°C)")
    bot.set_ylabel("Most oxygen the\nwater can hold (mg/L)")
    bot.set_ylim(6, 16)
    bot.set_title("Warmer water holds less oxygen")
    bot.grid(True, alpha=0.3)
    fig.tight_layout()
    figs.save(fig, "oxygen", alt="Top: two curves of dissolved oxygen over 24 hours, a steady clear pond and a nutrient-rich pond that swings from high in the afternoon to below the 5 milligrams-per-litre line before dawn. Bottom: the most oxygen water can hold falling as temperature rises from 0 to 30 degrees Celsius.",
              label="Oxygen by day and by temperature", note="Algae add oxygen by day and use it at night; and warm water can hold less oxygen than cold water at any hour.",
              generator="fw_course.lessons.water_pollution_quality_treatment._fig_oxygen")


def _fig_loads(figs, up, eff):
    import matplotlib.pyplot as plt
    (c1, q1), (c2, q2) = up, eff
    cm = D.dilution_mix(c1, q1, c2, q2)
    load = [D.mass_load(c1, q1), D.mass_load(c2, q2), D.mass_load(cm, q1 + q2)]
    fig, (top, bot) = plt.subplots(2, 1, figsize=(8, 6), gridspec_kw={"height_ratios": [1.25, 1]})
    top.set_xlim(0, 100)
    top.set_ylim(0, 50)
    top.axis("off")
    top.add_patch(Polygon([(0, 17), (100, 17), (100, 27), (0, 27)], fc=C_WATER, ec="none"))
    top.text(50, 22, "river flows to the right", color="white", fontsize=9.5, ha="center", va="center", weight="bold")
    top.add_patch(Rectangle((52, 37), 16, 9, fc=C_ROCK_LIGHT, ec=C_INK, lw=1.2))
    top.text(60, 41.5, "treatment\nplant", ha="center", va="center", fontsize=9.5)
    top.add_patch(FancyArrowPatch((60, 37), (60, 27.5), arrowstyle="-|>", mutation_scale=18, lw=3, color=C_ORANGE))
    top.text(62.5, 32, f"pipe: {q2:g} m³/s at {c2:g} mg/L", fontsize=9.5, color=C_ORANGE, va="center", weight="bold")
    top.text(4, 10.5, f"Upstream\n{q1:g} m³/s at {c1:g} mg/L", fontsize=9.5, va="center")
    top.text(70, 10.5, f"Downstream (after mixing)\n{q1 + q2:g} m³/s at {cm:.2f} mg/L", fontsize=9.5, va="center")
    for x in (16, 28, 40):
        top.add_patch(FancyArrowPatch((x, 40), (x, 28), arrowstyle="-|>", mutation_scale=10, lw=1.3, color=C_BROWN, ls="--"))
    top.text(28, 43.5, "runoff from fields: many small inputs", ha="center", fontsize=9.5, color=C_BROWN)
    top.set_title("Phosphorus in a river: one pipe and a field (example data)")
    names = ["Upstream", "Pipe", "Downstream"]
    cols = [C_WATER, C_ORANGE, C_PURPLE]
    hat = ["", "//", "xx"]
    bars = bot.barh(names, load, color=cols, ec=C_INK, height=0.6)
    for b, hh in zip(bars, hat):
        b.set_hatch(hh)
    for b, v in zip(bars, load):
        bot.text(v + 5, b.get_y() + b.get_height() / 2, f"{v:,.1f} kg/day", va="center", fontsize=9.5)
    bot.invert_yaxis()
    bot.set_xlim(0, max(load) * 1.35)
    bot.set_xlabel("Phosphorus load (kg/day)")
    bot.set_title("Loads add; concentrations are flow-weighted")
    fig.tight_layout()
    figs.save(fig, "mixing-loads", alt=f"Top: plan view of a river with a sewage treatment plant pipe adding {q2:g} cubic metre per second at {c2:g} milligrams per litre to a river carrying {q1:g} at {c1:g}, and dashed arrows of field runoff. Bottom: bars of phosphorus load in kilograms per day upstream, from the pipe, and downstream.",
              label="One pipe, one river: loads and mixing", note="Loads (kg/day) simply add up; the downstream concentration is the total load divided by the total flow.",
              generator="fw_course.lessons.water_pollution_quality_treatment._fig_loads")


# --------------------------------------------------------------------------- build
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The loads figure puts numbers on one pipe, the oxygen plot shows why nutrients and warmth hurt fish, and the flow diagram lists the treatment steps in order.")

    up, eff = (0.2, 9.0), (2.0, 1.0)                  # (mg/L, m3/s)
    cm = D.dilution_mix(up[0], up[1], eff[0], eff[1])
    l_up, l_eff, l_down = D.mass_load(*up), D.mass_load(*eff), D.mass_load(cm, up[1] + eff[1])
    if abs(l_up + l_eff - l_down) > 1e-9:
        raise Refuse("load does not balance")
    ex.facts = {"mix_mg_l": cm, "load_up": l_up, "load_eff": l_eff, "load_down": l_down}

    _fig_train(ctx.figs, ctx.rng("fig-train"))
    _fig_oxygen(ctx.figs)
    _fig_loads(ctx.figs, up, eff)

    ex.worked_examples.append(worked_example(
        "One pipe, one river: load and mixing",
        f"A river carries {up[1]:g} m³/s with {up[0]:g} mg/L of phosphorus. A sewage treatment plant discharges {eff[1]:g} m³/s with {eff[0]:g} mg/L of phosphorus into it. "
        "Find the phosphorus load of each flow in kg/day, and the concentration in the river after the two mix. Use load (kg/day) = concentration (mg/L) x flow (m³/s) x 86.4.",
        [f"The factor 86.4 turns mg/L x m³/s into kg per day (1 mg/L x 1 m³/s = 1 g/s, and there are 86,400 seconds in a day with 1,000 g per kg).",
         f"River above the pipe: {up[0]:g} x {up[1]:g} x 86.4 = {fnum(l_up, 1)} kg/day.",
         f"Pipe: {eff[0]:g} x {eff[1]:g} x 86.4 = {fnum(l_eff, 1)} kg/day. Loads add, so below the pipe the river carries {fnum(l_up, 1)} + {fnum(l_eff, 1)} = {fnum(l_down, 1)} kg/day.",
         f"The total flow is {up[1]:g} + {eff[1]:g} = {up[1] + eff[1]:g} m³/s. The mixed concentration is the flow-weighted average: ({up[0]:g} x {up[1]:g} + {eff[0]:g} x {eff[1]:g}) / {up[1] + eff[1]:g} = {cm:.2f} mg/L.",
         f"Check: {cm:.2f} x {up[1] + eff[1]:g} x 86.4 = {fnum(l_down, 1)} kg/day, the same as the sum of the two loads. The pipe carries only {eff[1] / (up[1] + eff[1]) * 100:.0f}% of the flow but more than half of the load."],
        cite_terms=["point source", "nutrient", "phosphorus", "water pollution"],
        computed={"kind": "dilution_mix", "inputs": {"c1": up[0], "q1": up[1], "c2": eff[0], "q2": eff[1]}, "answer": cm}))

    # 1: mass load (computed; conversion factor pinned)
    c1, q1 = 2.5, 4.0
    a1 = D.mass_load(c1, q1)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-1", "Nitrate load",
        f"A stream carries {c1} mg/L of nitrate-nitrogen at a discharge of {q1:g} m³/s. Use load (kg/day) = concentration (mg/L) x discharge (m³/s) x 86.4. "
        "What is the nitrate load in kilograms per day?",
        a1, [(c1 * q1, "Multiplied only the concentration and the discharge. The 86.4 factor is what converts to kilograms per day."),
             (c1 * q1 * 86400, "Used the number of seconds in a day (86,400) instead of 86.4. The 1,000 g per kg is already in the 86.4."),
             (c1 * q1 * 3.6, "Used the per-hour factor 3.6 instead of the per-day factor 86.4.")],
        lambda v: f"{fnum(v)} kg per day", f"Load = {c1} x {q1:g} x 86.4 = {fnum(a1)} kg per day.",
        "application", rng, computed={"kind": "mass_load", "inputs": {"concentration_mg_l": c1, "discharge_m3s": q1}, "answer": a1},
        cite_terms=["nutrient", "nitrogen", "load"]))

    # 2: flow-weighted mixing (computed)
    cu, qu, ce, qe = 0.5, 12.0, 3.0, 3.0
    a2 = D.dilution_mix(cu, qu, ce, qe)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-2", "After the pipe",
        f"A river carries {qu:g} m³/s with {cu} mg/L of phosphorus. A factory pipe adds {qe:g} m³/s with {ce} mg/L of phosphorus. "
        "Assuming the two flows mix completely and phosphorus is neither added nor lost, what is the concentration just downstream? "
        "(Use the flow-weighted average: total load divided by total flow.)",
        a2, [((cu + ce) / 2, "Took the simple average of the two concentrations. The river carries four times more water, so it must count four times more."),
             (cu + ce, "Added the two concentrations. Mixing dilutes: the result lies between the two values, not above both."),
             ((cu * qe + ce * qu) / (qu + qe), "Swapped the flows: weighted each concentration by the OTHER stream's discharge.")],
        lambda v: f"{v:.2f} mg/L", f"({cu} x {qu:g} + {ce} x {qe:g}) / ({qu:g} + {qe:g}) = {cu * qu + ce * qe:g} / {qu + qe:g} = {a2:.2f} mg/L.",
        "application", rng, computed={"kind": "dilution_mix", "inputs": {"c1": cu, "q1": qu, "c2": ce, "q2": qe}, "answer": a2},
        cite_terms=["point source", "phosphorus", "dilution"]))

    # 3: oxygen capacity drop with warming (table value)
    t_c, t_w = 10, 30
    a3 = wpq_o2_capacity_drop(t_c, t_w)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-3", "Warm water, less oxygen",
        f"Clear fresh water at {t_c} °C can hold at most {O2_SAT[t_c]} mg/L of dissolved oxygen. At {t_w} °C it can hold at most {O2_SAT[t_w]} mg/L. "
        f"A shaded stream loses its trees and warms from {t_c} °C to {t_w} °C. By how many mg/L does the most oxygen the water can hold change (as a drop)?",
        a3, [(O2_SAT[t_c] + O2_SAT[t_w], "Added the two values. The change is the difference between the cold and the warm values."),
             (O2_SAT[t_w], "Gave the warm-water value itself, not the amount lost."),
             (O2_SAT[t_c], "Gave the cold-water value itself, not the amount lost.")],
        lambda v: f"{v:.1f} mg/L", f"Drop = {O2_SAT[t_c]} - {O2_SAT[t_w]} = {a3:.1f} mg/L. Warm water holds less dissolved oxygen, which is why removing shade can stress fish.",
        "application", rng, computed={"kind": "wpq_o2_capacity_drop", "inputs": {"t_cool_c": t_c, "t_warm_c": t_w}, "answer": a3},
        cite_terms=["dissolved oxygen", "temperature", "riparian"]))

    # 4: eutrophication chain (transfer)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-4", "Why did the fish die?",
        "After a heavy rain washes fertilizer from fields into a pond, the pond turns green with algae. A week later many fish are found dead near the bottom. "
        "Which step in the chain from nutrients to fish kill explains the low oxygen?",
        "The algae die and sink, and bacteria that decompose them use up the dissolved oxygen.", [
            ("The algae release large amounts of oxygen into the deep water as they die.", "Dying algae stop making oxygen. Decay uses oxygen, so the deep water ends up with less."),
            ("The nutrients dissolve into the water and make it too thick for fish to breathe.", "Fish do not suffocate on nutrients themselves. The harm comes from what the extra algae do to the oxygen."),
            ("The algae block the sun, which warms the deep water and makes it hold more oxygen.", "Warmer water holds LESS oxygen, and blocked sunlight cools the deep water; neither explains a fish kill.")],
        "Nutrients feed an algal bloom. When the algae die, bacteria decompose them and use up dissolved oxygen. Fish in the low-oxygen water suffocate.",
        "transfer", rng, computed={"kind": "table:eutrophication_chain", "answer": "decomposition_uses_oxygen"},
        cite_terms=["eutrophication", "algal bloom", "dissolved oxygen", "decomposition"]))

    # 5: matching - sources (vetted table)
    idx = {r["term"]: i for i, r in enumerate(TERMS)}
    ex.checkpoints.append(match_item(f"{SLUG}-calc-5", "Types of source", TERMS, idx["Nonpoint source"], rng,
                                     lead="Which term fits this description?", cite_terms=["nonpoint source", "runoff"]))

    # 6: treatment order (table-based key)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-6", "Order of treatment",
        "A town's drinking-water plant takes muddy river water. Which list gives the usual order of the main steps in a conventional plant?",
        "Coagulation, sedimentation, filtration, disinfection", [
            ("Sedimentation, coagulation, filtration, disinfection", "Tiny particles will not settle until a coagulant has clumped them, so coagulation must come before sedimentation."),
            ("Coagulation, filtration, sedimentation, disinfection", "Filters clog if the heavy clumps are not allowed to settle out first; sedimentation comes before filtration."),
            ("Coagulation, sedimentation, disinfection, filtration", "Microbes hide on leftover particles, so the particles are filtered out first and disinfection is the final safeguard.")],
        "Conventional treatment clumps particles (coagulation), lets the clumps settle (sedimentation), filters what remains, and finally disinfects.",
        "application", rng, computed={"kind": "table:treatment_order", "answer": "coagulation>sedimentation>filtration>disinfection"},
        cite_terms=["coagulation", "sedimentation", "filtration", "disinfection", "water treatment"]))

    # 7: turbidity percent change (computed)
    o7, n7 = 5, 85
    a7 = D.percent_change(o7, n7)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-7", "A muddy storm",
        f"Turbidity (cloudiness caused by suspended particles) in a stream is {o7} NTU on a dry day and {n7} NTU after a storm. "
        "Percent change = (new - old) / old x 100. By what percent did the turbidity increase?",
        a7, [(n7 / o7 * 100, "Gave the new reading as a percent of the old one (1,700%). That includes the original 100%; the increase is the extra."),
             ((n7 - o7) / n7 * 100, "Divided by the new reading. A percent change uses the old (starting) reading as the base."),
             (n7 - o7, "Left the difference in NTU as 80 and called it a percent. Divide by the old reading and multiply by 100.")],
        lambda v: f"{fnum(v)}%", f"({n7} - {o7}) / {o7} x 100 = {fnum(a7)}%. Runoff after storms carries lots of sediment, so turbidity jumps.",
        "application", rng, computed={"kind": "percent_change", "inputs": {"old": o7, "new": n7}, "answer": a7},
        cite_terms=["turbidity", "sediment", "runoff"]))
    ex.teaching.append({
        "type": "property_cards", "heading": 'Pathogens', "body": "A term the practice questions rely on.",
        "cards": [{"name": 'Pathogen', "cue": 'Disease-causing microbes', "detail": 'Pathogens are disease-causing microbes such as bacteria, viruses and protozoa. They reach water from human or animal feces, for example when a leaking pit latrine pollutes a shallow well, and removing or destroying them is essential in drinking-water treatment.'}],
        "cite_terms": ['pathogens', 'pathogenic']})
    return ex
