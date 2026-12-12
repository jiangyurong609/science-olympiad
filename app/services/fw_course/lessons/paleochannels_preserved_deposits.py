"""fw-paleochannels-preserved-deposits: paleochannels and preserved fluvial and lacustrine deposits.

Scope 3.i.ii. Source support (local DB, event 58): wikipedia Paleochannel (an old channel that no
longer carries flow; abandoned at the surface or infilled and buried; avulsion; a hard sandstone
fill can stand as a ridge once softer mudstone erodes), Point_bar / Meander (scroll-bar sediments
show cross-bedding and fining upward), Floodplain (overbank flow, natural levees), River_terrace
(terraces are remnants of earlier, higher floodplains left when the river cut down; tread and
riser), Lacustrine_deposits (fine, well sorted, laminated silts and clays on a lake bed), Varve
(one coarse+fine couplet per year, fresh or brackish water, glacial lakes), Alluvium (loose clay,
silt, sand or gravel deposited by running water; sediment laid down in lakes or seas is not
alluvium). Rate and discharge arithmetic uses the pinned Q = A v convention from derive.py.
"""
from __future__ import annotations

import numpy as np
from matplotlib.patches import Circle, Polygon, Rectangle

from app.services.fw_course import derive as D
from app.services.fw_course.common import (
    C_BROWN, C_CLAY, C_GREEN, C_INK, C_ORANGE, C_ROCK, C_ROCK_LIGHT, C_SAND, C_WATER, C_WATER_LIGHT,
    BuildCtx, LessonExtras, Refuse, checkpoint, fnum, match_item, numeric_choices, worked_example,
)

SLUG = "fw-paleochannels-preserved-deposits"


# --------------------------------------------------------------------------- own formulas
@D.derive("ppd_varve_years")
def ppd_varve_years(core_mm: float, mean_varve_mm: float) -> float:
    """Years recorded by a varved core: one varve per year, so core thickness / mean varve thickness."""
    return core_mm / mean_varve_mm


@D.derive("ppd_incision_rate_mm_yr")
def ppd_incision_rate_mm_yr(height_m: float, age_yr: float) -> float:
    """Average river downcutting rate (mm per year) from a terrace's height above the river and its age."""
    return height_m * 1000.0 / age_yr


@D.derive("ppd_rect_paleodischarge")
def ppd_rect_paleodischarge(width_m: float, depth_m: float, velocity_ms: float) -> float:
    """Discharge (m^3/s) of a rectangular channel: Q = (width x depth) x velocity."""
    return D.discharge(D.channel_area(width_m, depth_m), velocity_ms)


@D.derive("ppd_oldest_terrace")
def ppd_oldest_terrace(heights_by_name: dict) -> str:
    """Name of the highest terrace: the river cut down through time, so the highest surface is the oldest."""
    top = max(heights_by_name.values())
    if list(heights_by_name.values()).count(top) != 1:
        raise Refuse("two terraces share the greatest height")
    return next(k for k, v in heights_by_name.items() if v == top)


# --------------------------------------------------------------------------- vetted table
DEPOSITS = [
    {"term": "Alluvium", "group": "water-laid",
     "desc": "Loose clay, silt, sand or gravel laid down by running water in a stream bed, on a floodplain or in an alluvial fan."},
    {"term": "Lacustrine deposit", "group": "water-laid",
     "desc": "Sediment laid down on the bed of a lake; it is often fine, well-sorted, finely layered silt and clay."},
    {"term": "Varve", "group": "water-laid",
     "desc": "One year's pair of layers in lake sediment, a coarser layer and a finer layer (in many glacial lakes, a paler summer melt-season layer and a darker winter layer), so counting pairs counts years."},
    {"term": "Paleochannel", "group": "channel",
     "desc": "An old river channel that no longer carries flow, either left open on the surface or filled and buried."},
    {"term": "Fluvial terrace", "group": "channel",
     "desc": "A flat step along a valley side, the remnant of an older floodplain left high above the river after it cut down."},
    {"term": "Overbank deposit", "group": "channel",
     "desc": "Fine silt and clay spread across the floodplain when floodwater spills over the river banks."},
    {"term": "Inverted channel", "group": "channel",
     "desc": "A ridge of hard channel-fill sandstone left standing after the softer rock around it eroded away."},
]


# --------------------------------------------------------------------------- figures
def _dots(ax, rng, x0, x1, y0, y1, r, n, color=C_ROCK):
    for _ in range(n):
        x = x0 + r + rng.random() * (x1 - x0 - 2 * r)
        y = y0 + r + rng.random() * (y1 - y0 - 2 * r)
        ax.add_patch(Circle((x, y), r, fc="white", ec=color, lw=0.7, zorder=5))


def _fig_cross_section(figs, rng):
    fig, ax = figs.new(8, 6)
    ax.set_xlim(0, 100)
    ax.set_ylim(-26, 14)
    ax.axis("off")
    # old deposits / bedrock
    ax.add_patch(Rectangle((0, -26), 100, 8, fc=C_ROCK_LIGHT, ec="none"))
    ax.text(50, -22, "older bedrock", ha="center", va="center", fontsize=9.5, color=C_INK)
    # terrace (older floodplain) at left, sloping riser, modern floodplain
    ground = Polygon([(0, 8), (16, 8), (24, 0), (100, 0), (100, -18), (0, -18)], fc="#d8cfa8", ec="none")
    ax.add_patch(ground)
    ax.plot([0, 16, 24, 100], [8, 8, 0, 0], color=C_GREEN, lw=3, solid_capstyle="round")
    ax.text(8, 10.0, "terrace tread", ha="center", fontsize=9.5, color=C_INK)
    ax.text(19.0, 5.2, "riser", ha="left", fontsize=9.5, color=C_INK)
    ax.text(62, 2.2, "modern floodplain surface", ha="center", fontsize=9.5, color=C_INK)
    # overbank fines layer: silt/clay under the floodplain
    ax.add_patch(Polygon([(24, 0), (100, 0), (100, -5), (24, -5)], fc=C_CLAY, ec="none", alpha=0.9))
    # buried channel lens
    xs = np.linspace(30, 66, 60)
    base = -5 - 9 * (1 - ((xs - 48) / 18) ** 2) ** 0.7
    for lo, hi, col in ((-20, -11.4, "#c8b383"), (-11.4, -7.4, C_SAND), (-7.4, -5, "#cfc4a8")):
        ax.fill_between(xs, np.maximum(base, lo), np.where(base < hi, hi, base), where=base < hi,
                        fc=col, ec="none", zorder=3)
    ax.plot(xs, base, color=C_BROWN, lw=2.2, zorder=4)
    for yy in (-7.4, -11.4):
        ax.plot([48 - 18 * (1 - ((yy + 5) / -9) ** (1 / 0.7)) ** 0.5, 48 + 18 * (1 - ((yy + 5) / -9) ** (1 / 0.7)) ** 0.5],
                [yy, yy], color=C_BROWN, lw=0.8, ls=":", zorder=4)
    _dots(ax, rng, 40.6, 44.6, -13.0, -11.7, 0.42, 3)
    _dots(ax, rng, 51.4, 55.4, -13.0, -11.7, 0.42, 3)
    ax.text(48, -12.4, "gravel", ha="center", va="center", fontsize=8.5, color=C_INK, zorder=6)
    ax.text(48, -9.4, "sand", ha="center", va="center", fontsize=9, color=C_INK, zorder=6)
    ax.text(48, -6.2, "silt, clay", ha="center", va="center", fontsize=8.5, color=C_INK, zorder=6)
    ax.annotate("", xy=(70, -5.3), xytext=(70, -13.5), arrowprops=dict(arrowstyle="-|>", color=C_INK, lw=2))
    ax.text(72, -9.4, "channel fill\nfines upward", fontsize=9.5, va="center", color=C_INK)
    ax.annotate("buried channel\n(paleochannel)", xy=(34.5, -8.5), xytext=(8, -12.5), fontsize=9.5, ha="left",
                arrowprops=dict(arrowstyle="->", color=C_INK), color=C_INK)
    ax.text(76, -2.5, "overbank\nsilt and clay", ha="center", va="center", fontsize=9.5, color=C_INK)
    # modern river
    ax.add_patch(Polygon([(88, 0), (98, 0), (96.5, -1.8), (89.5, -1.8)], fc=C_WATER, ec="none", zorder=4))
    ax.text(93, 1.5, "river", ha="center", fontsize=9.5, color=C_WATER, weight="bold")
    ax.set_title("A valley fill in cross-section: what a buried channel looks like")
    figs.save(fig, "buried-channel", alt="Cross-section of a river valley: a terrace step at the left, a flat modern floodplain with a river at the right, and under the floodplain a lens-shaped buried channel filled with gravel at the base, sand above and silt and clay at the top, surrounded by overbank silt and clay.",
              label="A buried channel in cross-section", note="The lens shape and the coarse-to-fine fill identify a channel; the flat fine layers around it are floodplain deposits.",
              generator="fw_course.lessons.paleochannels_preserved_deposits._fig_cross_section")


def _fig_varves(figs, thick, rng):
    import matplotlib.pyplot as plt
    fig, (a, b) = plt.subplots(1, 2, figsize=(8, 6), gridspec_kw={"width_ratios": [1, 1.5]})
    n = len(thick)
    total = sum(thick)
    # left: drawn core, oldest at the bottom, each varve = coarse layer (60%) + fine layer (40%)
    y = 0.0
    a.set_xlim(0, 10)
    a.set_ylim(-5.0, total + 1.5)
    a.axis("off")
    for i, t in enumerate(thick):
        a.add_patch(Rectangle((2, y), 5, 0.62 * t, fc="#e6d9b5", ec=C_INK, lw=0.6))
        a.add_patch(Rectangle((2, y + 0.62 * t), 5, 0.38 * t, fc="#6f6350", ec=C_INK, lw=0.6))
        y += t
    a.annotate("", xy=(8.6, total), xytext=(8.6, 0), arrowprops=dict(arrowstyle="-|>", color=C_INK, lw=2))
    a.text(9.2, total / 2, "younger", rotation=90, va="center", ha="center", fontsize=9.5)
    a.text(1.7, 0.4, "oldest", ha="right", fontsize=9.5)
    a.text(1.7, total - 0.6, "youngest", ha="right", fontsize=9.5)
    a.text(4.5, -0.8, "in many lakes: pale = coarser, dark = finer\none pair = one varve (one year)", ha="center", va="top", fontsize=9.5)
    a.set_title("Core, drawn to scale", loc="center")
    # right: thickness per varve
    nums = np.arange(1, n + 1)
    b.barh(nums, thick, color="#a68d5a", ec=C_INK, lw=0.6, height=0.75)
    b.set_yticks(nums)
    b.set_ylabel("Varve number (1 = oldest)")
    b.set_xlabel("Thickness of the varve (mm)")
    b.set_xlim(0, max(thick) + 1)
    for k, t in zip(nums, thick):
        b.text(t + 0.08, k, f"{t:.1f}", va="center", fontsize=9)
    b.set_title("Thickness of each varve")
    fig.tight_layout()
    figs.save(fig, "varve-column", alt=f"Left: a drawn core of {n} stacked varves, each a pale coarse layer under a dark fine layer. Right: horizontal bar chart of the thickness in millimetres of each of the {n} varves, numbered from the oldest.",
              label="A varved lake core", note="Each pale-plus-dark pair is one year; the bars show that thickness changes from year to year while the count stays one pair per year.",
              generator="fw_course.lessons.paleochannels_preserved_deposits._fig_varves")


def _fig_terraces(figs, terraces):
    import matplotlib.pyplot as plt
    fig, (top, bot) = plt.subplots(2, 1, figsize=(8, 6), gridspec_kw={"height_ratios": [1.1, 1]})
    top.set_xlim(0, 100)
    top.set_ylim(-3, 32)
    top.axis("off")
    # staircase: highest terrace on the left, river at the right bottom
    heights = [h for _, h, _ in terraces]
    # build polygon along the steps
    steps = []
    rev = list(reversed(terraces))
    for k, (name, h, age) in enumerate(rev):
        x0 = k * 18
        nxt = rev[k + 1][1] if k + 1 < len(rev) else 0
        steps += [(x0, h), (x0 + 12, h), (x0 + 18, nxt)]
    steps += [(100, 0)]
    poly = [(0, -3)] + steps + [(100, -3)]
    top.add_patch(Polygon(poly, fc="#d8cfa8", ec="none"))
    top.plot([p[0] for p in steps], [p[1] for p in steps], color=C_GREEN, lw=3)
    for k, (name, h, age) in enumerate(rev):
        top.text(k * 18 + 0.8, h + 1.3, f"{name}: {h:g} m", ha="left", fontsize=9.5, color=C_INK)
    top.add_patch(Polygon([(72, 0.2), (100, 0.2), (98, -1.6), (74, -1.6)], fc=C_WATER, ec="none", zorder=3))
    top.text(86, 1.5, "river and active floodplain", ha="center", fontsize=9.5, color=C_WATER)
    top.set_title("A staircase of terraces (side view of a valley)")
    ages = [a for _, _, a in terraces]
    bot.scatter([a / 1000 for a in ages], heights, s=70, color=C_ORANGE, zorder=3)
    for name, h, a in terraces:
        bot.annotate(name, (a / 1000, h), xytext=(6, -12), textcoords="offset points", fontsize=9.5)
    bot.set_xlabel("Age of the terrace surface (thousand years)")
    bot.set_ylabel("Height above\nriver (m)")
    bot.set_xlim(0, max(ages) / 1000 * 1.2)
    bot.set_ylim(0, max(heights) * 1.2)
    bot.grid(True, alpha=0.3)
    bot.set_title("Higher terraces are older")
    fig.tight_layout()
    figs.save(fig, "terrace-ages", alt="Top: valley cross-section with three terrace steps stepping down to a river. Bottom: scatter plot of each terrace's height above the river against its age in thousand years, with higher terraces plotted at greater ages.",
              label="Terrace staircase and ages", note="Each flat step is a former floodplain; the river cut down below it and left it higher and older.",
              generator="fw_course.lessons.paleochannels_preserved_deposits._fig_terraces")


# --------------------------------------------------------------------------- build
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The cross-section shows where each deposit sits, the varve core shows how a lake keeps time, and the terrace plot shows how a river cuts down.")

    thick = [1.8, 2.4, 2.1, 3.0, 2.6, 2.2, 2.9, 3.3, 2.0, 2.5, 2.7, 1.9, 3.1, 2.5]   # mm, oldest first
    n_v = len(thick)
    total_mm = sum(thick)
    mean_mm = total_mm / n_v
    core_mm = 1200.0
    span = ppd_varve_years(core_mm, mean_mm)
    terraces = [("T1", 6, 12000), ("T2", 15, 30000), ("T3", 24, 48000)]
    rates = [ppd_incision_rate_mm_yr(h, a) for _, h, a in terraces]
    ex.facts = {"n_varves": n_v, "total_mm": total_mm, "mean_varve_mm": mean_mm, "span_years": span,
                "terrace_rates_mm_yr": rates}
    if abs(mean_mm - 2.5) > 1e-9 or abs(span - 480) > 1e-9:
        raise Refuse("worked-example varve numbers changed; recheck the narrative")

    _fig_cross_section(ctx.figs, ctx.rng("fig-section"))
    _fig_varves(ctx.figs, thick, ctx.rng("fig-varve"))
    _fig_terraces(ctx.figs, terraces)

    ex.worked_examples.append(worked_example(
        "How many years does a varved core record?",
        f"A lake core contains {n_v} complete varves in its bottom stretch; their thicknesses, in millimetres, are "
        f"{', '.join(f'{t:g}' for t in thick)}. The whole core from the same lake is {fnum(core_mm)} mm long. "
        "Assuming the rest of the core has the same average varve thickness, how many years does the whole core record?",
        ["A varve is one coarse layer plus one fine layer, and a lake lays down exactly one varve per year. So the number of varves is the number of years.",
         f"The measured stretch holds {n_v} varves, so it records {n_v} years.",
         f"Add the thicknesses: {fnum(total_mm, 1)} mm in {n_v} varves. The mean varve thickness is {fnum(total_mm, 1)} / {n_v} = {fnum(mean_mm, 1)} mm per year.",
         f"The whole core is {fnum(core_mm)} mm long, so the number of varves is {fnum(core_mm)} mm / {fnum(mean_mm, 1)} mm per year = {fnum(span)} years.",
         f"Answer: the core records about {fnum(span)} years of the lake's history. The estimate is only as good as the assumption that thickness stayed about the same, which is why geologists count varves directly where they can."],
        cite_terms=["varve", "annual", "couplet"],
        computed={"kind": "ppd_varve_years", "inputs": {"core_mm": core_mm, "mean_varve_mm": mean_mm}, "answer": span}))

    # 1: count of layers -> years (computed)
    layers = 1600
    yrs = layers / 2
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-1", "Count the years",
        f"In a lake-sediment core a geologist counts {fnum(layers)} thin layers, alternating between a coarse layer and a fine layer. "
        "One coarse layer plus the fine layer above it make one annual varve. How many years does the core record?",
        yrs, [(layers, "Counted every layer as one year. A varve is a pair of layers, so two layers make only one year."),
              (layers * 2, "Doubled the layer count. Each year gives one pair, which means fewer years than layers, not more."),
              (layers / 4, "Divided by four. A varve is two layers (one coarse, one fine), so divide by two.")],
        lambda v: f"{fnum(v)} years", f"One varve = two layers = one year, so {fnum(layers)} layers / 2 = {fnum(yrs)} years.",
        "application", rng, computed={"kind": "table:varve_pairs", "layers": layers, "answer": yrs}, cite_terms=["varve", "couplet", "annual"]))

    # 2: thickness-based span (computed, unit conversion)
    core_m, mean_v = 3.6, 4.0
    a2 = ppd_varve_years(core_m * 1000, mean_v)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-2", "Time from thickness",
        f"A {core_m} m core of varved lake clay has an average varve thickness of {mean_v} mm. Assuming that average holds for the whole core, about how many years does it record?",
        a2, [(core_m / mean_v, f"Divided metres by millimetres without converting. {core_m} m is {fnum(core_m * 1000)} mm."),
             (core_m * 1000 * mean_v, "Multiplied the length by the varve thickness. Years = total thickness / thickness per year."),
             (core_m * 100 / mean_v, "Converted metres to centimetres (240) instead of millimetres. Varve thickness is in mm, so the core must be in mm too.")],
        lambda v: f"{fnum(v, 1 if v < 10 else 0)} years", f"Core length = {core_m} m = {fnum(core_m * 1000)} mm. Years = {fnum(core_m * 1000)} / {mean_v} = {fnum(a2)}.",
        "application", rng, computed={"kind": "ppd_varve_years", "inputs": {"core_mm": core_m * 1000, "mean_varve_mm": mean_v}, "answer": a2},
        cite_terms=["varve", "annual"]))

    # 3: terrace incision rate (computed)
    h3, age3 = 18, 60000
    a3 = ppd_incision_rate_mm_yr(h3, age3)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-3", "How fast did the river cut down?",
        f"A flat terrace surface is {h3} m above a river. Dating shows the river abandoned this surface as a floodplain {fnum(age3)} years ago, "
        "and the river has cut steadily down since. What is the average downcutting rate in millimetres per year?",
        a3, [(h3 / age3, "Left the height in metres. The answer must be in millimetres, so multiply metres by 1,000."),
             (age3 / h3, "Inverted the ratio. That is years per metre; the rate is height divided by time."),
             (h3 * 100 / age3, "Converted metres to centimetres, not millimetres. There are 1,000 mm in a metre.")],
        lambda v: f"{v:.4g} mm per year",
        f"Rate = height / age = {h3} m x 1,000 mm/m / {fnum(age3)} years = {a3:.2f} mm per year.",
        "application", rng, computed={"kind": "ppd_incision_rate_mm_yr", "inputs": {"height_m": h3, "age_yr": age3}, "answer": a3},
        cite_terms=["terrace", "downcut", "floodplain"]))

    # 4: paleodischarge (computed), rectangle assumption stated
    w4, d4, v4 = 30, 2.0, 1.5
    a4 = ppd_rect_paleodischarge(w4, d4, v4)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-4", "Size a vanished river",
        f"A buried sand-filled channel is {w4} m wide and {d4:g} m deep. Treat its cross-section as a rectangle. "
        f"Evidence from the sand grains suggests the water moved at {v4} m/s. Using Q = area x velocity, what discharge did the river carry?",
        a4, [(w4 * v4, "Multiplied width by velocity and skipped the depth. Area is width times depth."),
             (w4 * d4, f"Stopped at the cross-section area ({w4 * d4:g} m^2). Discharge also needs the velocity."),
             ((w4 + 2 * d4) * v4, "Used the wetted perimeter instead of the area. Q = A x v uses area.")],
        lambda v: f"{fnum(v)} m^3/s", f"Area = {w4} x {d4:g} = {w4 * d4:g} m^2. Q = {w4 * d4:g} x {v4} = {fnum(a4)} m^3/s.",
        "application", rng, computed={"kind": "ppd_rect_paleodischarge", "inputs": {"width_m": w4, "depth_m": d4, "velocity_ms": v4}, "answer": a4},
        cite_terms=["paleochannel", "discharge", "channel"]))

    # 5: matching from the vetted table
    idx = {r["term"]: i for i, r in enumerate(DEPOSITS)}
    ex.checkpoints.append(match_item(f"{SLUG}-calc-5", "Name the deposit", DEPOSITS, idx["Fluvial terrace"], rng,
                                     lead="Which term matches this description?", cite_terms=["terrace", "floodplain"]))

    # 7: borehole interpretation (transfer)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-6", "Read a borehole",
        "A borehole through non-marine sediment shows, from bottom to top: gravel above a scoured surface, then cross-bedded coarse sand, then rippled fine sand, "
        "then laminated silt and clay with plant roots. What does this vertical sequence most likely record?",
        "A river channel that filled and fined upward, capped by floodplain mud.", [
            ("A delta front growing into a lake, with sediment getting coarser upward.", "Reversed the trend. Here grains get FINER upward, the pattern of a filling channel, not a coarsening delta."),
            ("A glacial lake in which one thin pair of layers formed each year.", "Varves are thin, fine, regular pairs. Gravel with a scoured base and cross-bedded sand are channel features."),
            ("A single dry-land landslide that dropped all grain sizes at once.", "A slide would leave mixed, unsorted debris. This sequence is orderly and sorted, and it fines upward as flow weakens.")],
        "Gravel on a scoured base, then cross-bedded sand, then rippled fine sand, then silt and clay: a fining-upward channel fill (like a point bar) with floodplain fines on top.",
        "transfer", rng, computed={"kind": "table:fining_upward_sequence", "answer": "channel_fill_floodplain_cap"},
        cite_terms=["fining upward", "point bar", "channel", "floodplain"]))

    # 7: oldest terrace (computed) as the transfer-level reasoning item
    th = {"Terrace A": 4, "Terrace B": 11, "Terrace C": 27}
    old = ppd_oldest_terrace(th)
    others = [k for k in th if k != old]
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-7", "Which terrace is oldest?",
        "A valley has three flat terrace surfaces above the river, at " + ", ".join(f"{k} = {v} m" for k, v in th.items())
        + ". Each terrace is a former floodplain that the river abandoned as it cut downward. Which terrace surface is the oldest?",
        f"{old} (highest)", [
            (f"{others[0]} (lowest)", "Assumed the lowest step is oldest. The river cut down through time, so the lowest surface is the youngest."),
            (f"{others[1]} (middle)", "Picked the middle step with no reason. Age increases steadily with height above the river."),
            ("All three are the same age, because they are all alluvium.", "Being alluvium says what the sediment is, not when the surface formed. Each step marks a different time the river stood at that level.")],
        f"The river cut down, leaving each abandoned floodplain higher than the next one formed. The highest step ({th[old]} m) was left first, so it is the oldest.",
        "transfer", rng, computed={"kind": "ppd_oldest_terrace", "inputs": {"heights_by_name": th}, "answer": old},
        cite_terms=["terrace", "floodplain", "downcut"]))
    ex.teaching.append({
        "type": "property_cards", "heading": 'What fills a paleochannel', "body": "A term the practice questions rely on.",
        "cards": [{"name": 'Fossils and dateable material', "cue": 'Clues stored in the fill', "detail": 'Sediment and sedimentary rock filling a paleochannel often contain dateable material, fossils and other paleoenvironmental clues that show how the river and climate changed.'}],
        "cite_terms": ['fossils', 'paleochannel']})
    return ex
