"""fw-erosional-features-processes: knickpoints, waterfalls, V-shaped valleys, gorges, and the processes behind them.

Scope items 3.e.iii and 3.e.iv. Facts checked against the local source pages:
  * Waterfall: the most common way a waterfall forms is a river flowing over a resistant rock layer onto softer
    rock that erodes faster; the falling water retreats upstream, undercutting the ledge; a plunge pool forms at the
    base.
  * Knickpoint: a point on a stream profile with a sudden change in gradient (e.g. a waterfall or lake); it
    migrates upstream; a fall in base level triggers incision from a knickpoint; Victoria Falls shows rock
    differences controlling a knickpoint.
  * Valley and Canyon(Gorge): in the upper valley a stream erodes its bed, giving a steep-sided V-shaped valley;
    a canyon or gorge is a deep cleft cut by a river over geologic time; river valleys tend to V-shaped sections.
  * Hydraulic_action: moving water alone dislodges and transports rock particles from bed and banks; at waterfalls
    it scours a plunge pool. Abrasion_(geology): sediment carried by the stream scours the bed and banks.
  * Headward_erosion: erosion at the head of a channel lengthens the stream and enlarges its drainage basin,
    sped up by steep gradients; it can break through into a neighbouring watershed and capture its drainage.
  * Stream_capture: a stream is diverted into a neighbouring stream's bed (by headward erosion, lateral
    erosion of a meander, tectonics, damming, karst); the added water accelerates erosion of the captor; the
    now-dry valley of the original stream is a wind gap.
"Elbow of capture" and "beheaded stream" (used only in the capture diagram) are standard textbook terms that the
local pages do not define; no checkpoint depends on them.
"""
from __future__ import annotations

import numpy as np
from matplotlib.patches import Polygon, Rectangle

from app.services.fw_course import derive as D
from app.services.fw_course.derive import derive
from app.services.fw_course.common import (
    C_BROWN, C_GREEN, C_INK, C_ORANGE, C_PURPLE, C_RED, C_ROCK, C_ROCK_LIGHT, C_SAND, C_WATER, C_WATER_LIGHT,
    BuildCtx, LessonExtras, Refuse, checkpoint, fnum, match_item, numeric_choices, worked_example,
)

SLUG = "fw-erosional-features-processes"


@derive("eros_retreat_distance_km")
def retreat_distance_km(rate_m_per_yr: float, years: float) -> float:
    """Distance a knickpoint or waterfall retreats upstream (km) = rate (m/yr) x time (yr) / 1000."""
    return rate_m_per_yr * years / 1000.0


@derive("eros_retreat_years")
def retreat_years(distance_km: float, rate_m_per_yr: float) -> float:
    """Time (yr) = distance (m) / rate (m/yr)."""
    return distance_km * 1000.0 / rate_m_per_yr


@derive("eros_knick_position_km")
def knick_position_km(start_km_from_mouth: float, rate_m_per_yr: float, years: float) -> float:
    """Distance of the knickpoint from the mouth after retreating upstream."""
    return start_km_from_mouth + retreat_distance_km(rate_m_per_yr, years)


@derive("eros_width_depth_ratio")
def width_depth(width_m: float, depth_m: float) -> float:
    return width_m / depth_m


PROCESS_ROWS = [
    {"term": "Abrasion", "group": "process", "desc": "Rock fragments carried by the stream scour and grind the bed and banks, like sandpaper."},
    {"term": "Hydraulic action", "group": "process", "desc": "The force of the moving water itself dislodges and carries away rock particles from the bed and banks, without needing tools."},
    {"term": "Headward erosion", "group": "process", "desc": "Erosion at the head of a stream that lengthens its channel upslope and enlarges its drainage basin."},
    {"term": "Downcutting", "group": "process", "desc": "Erosion that deepens a stream channel by wearing down its bed."},
    {"term": "Stream capture", "group": "process", "desc": "The headwaters of one stream are diverted into the channel of a neighbouring stream."},
]
FEATURE_ROWS = [
    {"term": "Waterfall", "group": "feature", "desc": "A point where a stream drops over a vertical or very steep step, typically where resistant rock overlies softer rock that erodes faster."},
    {"term": "V-shaped valley", "group": "feature", "desc": "A steep-sided valley with a V-shaped cross-section, cut where a stream erodes mainly downward."},
    {"term": "Knickpoint", "group": "feature", "desc": "A point on a stream's profile where the gradient changes suddenly, such as a waterfall."},
    {"term": "Gorge", "group": "feature", "desc": "A deep, narrow valley with steep walls, cut by a river through its bed over a long time."},
    {"term": "Wind gap", "group": "feature", "desc": "The now-dry valley of a stream whose water was diverted by stream capture."},
    {"term": "Plunge pool", "group": "feature", "desc": "A deep basin scoured out of the stream bed at the foot of a waterfall."},
]


# ---------------------------------------------------------------- figures
def _capture_figure(figs) -> None:
    fig, axes = figs.new(8, 6, nrows=2, ncols=1)
    for ax, after in zip(axes, (False, True)):
        ax.set_xlim(0, 10)
        ax.set_ylim(-0.3, 6.3)
        ax.axis("off")
        ax.add_patch(Rectangle((0, 0), 10, 6, fc="#f4f0e4", ec="none", zorder=0))
        ax.plot([5, 5], [0, 6], color=C_ROCK, lw=2.2, ls="--", zorder=1)
        ax.text(5.1, 5.75, "drainage divide", fontsize=9.5, color="#444444", va="center")
        # stream A (captor) on the east, flowing south
        ax.plot([8.6, 8.6], [6, 0], color=C_WATER, lw=4, zorder=3)
        ax.annotate("", xy=(8.6, 0.6), xytext=(8.6, 1.4), arrowprops=dict(arrowstyle="-|>", color="#0b4f8a", lw=2.5, mutation_scale=22))
        ax.text(8.85, 5.5, "Stream A\n(steeper, lower)", fontsize=9.5, color="#0b4f8a", va="center")
        # stream B on the west, flowing south
        if not after:
            ax.plot([2.4, 2.4], [6, 0], color="#4c9fc9", lw=4, zorder=3)
            ax.plot([8.6, 5.8], [2.6, 2.6], color=C_WATER, lw=3, zorder=3)
            ax.plot([5.8], [2.6], "o", color=C_RED, ms=7, zorder=4)
            ax.text(7.2, 2.95, "tributary of A grows\nupslope (headward erosion)", ha="center", fontsize=9.5, color=C_RED)
            ax.text(2.65, 5.5, "Stream B", fontsize=9.5, color="#1b5e82", va="center")
            ax.annotate("", xy=(2.4, 1.0), xytext=(2.4, 2.0), arrowprops=dict(arrowstyle="-|>", color="#1b5e82", lw=2.5, mutation_scale=22))
            ax.set_title("Before capture", loc="left", fontsize=11)
        else:
            ax.plot([2.4, 2.4], [6, 2.6], color="#4c9fc9", lw=4, zorder=3)
            ax.plot([2.4, 8.6], [2.6, 2.6], color="#4c9fc9", lw=4, zorder=3)
            ax.plot([2.4, 2.4], [2.6, 1.6], color="#b7a98a", lw=3, ls=(0, (3, 2)), zorder=3)
            ax.plot([2.4, 2.4], [1.6, 0], color="#8fc3de", lw=2, zorder=3)
            ax.plot([2.4], [2.6], "o", color=C_RED, ms=8, zorder=5)
            ax.annotate("elbow of capture", xy=(2.4, 2.6), xytext=(0.2, 3.9), fontsize=9.5, color=C_RED, weight="bold",
                        arrowprops=dict(arrowstyle="->", color=C_RED, lw=1.6))
            ax.annotate("divide breached", xy=(5, 2.6), xytext=(4.0, 3.7), fontsize=9.5, color=C_RED, weight="bold",
                        arrowprops=dict(arrowstyle="->", color=C_RED, lw=1.6))
            ax.annotate("", xy=(2.4, 4.1), xytext=(2.4, 4.9), arrowprops=dict(arrowstyle="-|>", color="#1b5e82", lw=2.5, mutation_scale=22))
            ax.annotate("", xy=(6.6, 2.6), xytext=(4.0, 2.6), arrowprops=dict(arrowstyle="-|>", color="#0b4f8a", lw=2.5, mutation_scale=22))
            ax.text(2.65, 5.5, "Stream B (captured)", fontsize=9.5, color="#1b5e82", va="center")
            ax.text(0.2, 2.1, "dry valley\n(wind gap)", fontsize=9, color="#7a6a3a", va="center")
            ax.text(2.65, 0.8, "beheaded stream:\nsmaller flow", fontsize=9, color="#1b5e82", va="center")
            ax.set_title("After capture", loc="left", fontsize=11)
    fig.tight_layout()
    figs.save(fig, "capture",
              alt="Two plan-view panels. Before: a tributary of steep Stream A grows toward a drainage divide next to Stream B. After: the tributary has breached the divide and diverted Stream B at an elbow of capture into Stream A, leaving a dry valley and a beheaded stream below.",
              label="Stream capture before and after", note="Headward erosion by the steeper, lower stream breaches the divide and diverts the neighbouring stream's upper course.",
              generator="fw_course.lessons.erosional_features_processes._capture_figure")


def _waterfall_figure(figs, rate, years_now) -> None:
    fig, ax = figs.new(8, 6)
    L = retreat_distance_km(rate, years_now)            # total gorge length (km)
    half = retreat_distance_km(rate, years_now / 2)
    top, floor, low = 60.0, 25.0, 20.0
    # rock layers (upstream of the falls)
    ax.add_patch(Rectangle((-1.6, 48), 1.6, top - 48, fc=C_ROCK, ec=C_INK, lw=1.2, zorder=2))
    ax.add_patch(Rectangle((-1.6, 0), 1.6, 48, fc="#e6d3a6", ec=C_INK, lw=1.2, zorder=2))
    ax.text(-0.8, 54, "resistant\ncap rock", ha="center", va="center", fontsize=9.5, color="white", weight="bold", zorder=5)
    ax.text(-0.8, 24, "softer rock", ha="center", va="center", fontsize=9.5, zorder=5)
    # downstream gorge floor and walls
    gx = np.array([0, 0.5, 0.9, L, L + 1.3])
    gy = np.array([17, 17, floor, low + 0.2, low])
    ax.fill_between(gx, 0, gy, color="#e6d3a6", ec=C_INK, lw=1.2, zorder=2)
    ax.plot([0, L], [top, top], color=C_ROCK, lw=2, ls=":", zorder=3)
    ax.text(L / 2, top + 3.5, "gorge: trench left by the retreating falls", ha="center", fontsize=9.5)
    ax.annotate("", xy=(0.03, top + 1.5), xytext=(L - 0.03, top + 1.5), arrowprops=dict(arrowstyle="<->", color=C_INK, lw=1.4))
    # water: river over the lip and plunge pool
    ax.plot([-1.6, 0], [top + 1.2, top + 1.2], color=C_WATER, lw=4, zorder=4)
    ax.plot([0.0, 0.0], [top + 1.2, 22], color=C_WATER, lw=4, zorder=4)
    ax.fill_between([0.0, 0.7], [17, 17], [22, 22], color=C_WATER, zorder=3)
    ax.text(0.15, 12, "plunge pool", ha="left", va="top", fontsize=9, color="#0b4f8a", zorder=6)
    ax.plot([0.7, L + 1.3], [floor + 1.5, low + 1], color=C_WATER, lw=3, zorder=4)
    # earlier positions
    for pos, lab in ((half, f"falls {years_now // 2:,} years ago"), (L, f"falls {years_now:,} years ago")):
        ax.axvline(pos, color=C_RED, lw=1.5, ls="--", ymin=0.0, ymax=0.75, zorder=1)
        ax.text(pos, 4, f"{lab}\n({pos:g} km downstream)", ha="center", va="bottom", fontsize=9, color=C_RED,
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9))
    ax.text(0, 66, "falls today", ha="center", fontsize=9.5, color=C_INK, weight="bold")
    ax.annotate("", xy=(0.02, 70.5), xytext=(L - 0.02, 70.5), arrowprops=dict(arrowstyle="<-", color=C_RED, lw=2))
    ax.text(L / 2, 72, f"retreat = rate x time = {rate:g} m/yr x {years_now:,} yr = {L:g} km", ha="center", fontsize=9.5, color=C_RED, weight="bold")
    ax.set_xlim(-1.8, L + 1.5)
    ax.set_ylim(0, 80)
    ax.set_xlabel("Distance downstream of today's falls (km)")
    ax.set_ylabel("Elevation (m, exaggerated)")
    ax.set_title("A waterfall retreats upstream and leaves a gorge")
    figs.save(fig, "waterfall",
              alt="Side view along a river: resistant cap rock over softer rock forms a waterfall with a plunge pool at its base. Dashed lines show where the falls stood 4,000 and 8,000 years ago, and the gorge between them is the trench the retreating falls cut.",
              label="Waterfall retreat and gorge", note="Retreat distance is the retreat rate multiplied by the time; the gorge is as long as the distance the falls have retreated.",
              generator="fw_course.lessons.erosional_features_processes._waterfall_figure")


def _valley_figure(figs, stations) -> None:
    fig, axes = figs.new(8, 6, nrows=3, ncols=1)
    for ax, (name, w, d, kind, note) in zip(axes, stations):
        x = np.linspace(-w / 2, w / 2, 300)
        u = np.abs(x) / (w / 2)
        if kind == "V":
            surf = d * u
        elif kind == "gorge":
            surf = d * u ** 6
        else:
            surf = d * np.where(u < 0.7, 0.0, (np.clip(u - 0.7, 0, None) / 0.3) ** 1.4)
        ax.fill_between(x, -d * 0.3, surf, color=C_SAND, ec=C_BROWN, lw=1.5)
        ax.plot(x, surf, color=C_BROWN, lw=2.2)
        wet = (surf < 0.12 * d) & (np.abs(x) < w * 0.07)
        ax.fill_between(x, surf, 0.12 * d, where=wet, color=C_WATER, zorder=3)
        ax.set_xlim(-w * 0.62, w * 0.72)
        ax.set_ylim(-d * 0.3, d * 1.45)
        ax.axis("off")
        ax.text(-w * 0.6, d * 1.3, name, fontsize=10, weight="bold", va="center")
        ax.text(w * 0.7, d * 1.3, note, fontsize=9.5, ha="right", va="center", color=C_PURPLE)
        ax.annotate("", xy=(-w / 2, d * 1.02), xytext=(w / 2, d * 1.02), arrowprops=dict(arrowstyle="<->", color=C_INK, lw=1.2))
        ax.text(0, d * 1.1, f"width {w:g} m", ha="center", va="bottom", fontsize=9)
        ax.annotate("", xy=(w * 0.56, d), xytext=(w * 0.56, 0), arrowprops=dict(arrowstyle="<->", color=C_INK, lw=1.2))
        ax.text(w * 0.58, d * 0.5, f"depth {d:g} m", ha="left", va="center", fontsize=9)
    fig.suptitle("Valley cross-sections (each drawn to its own scale)", fontsize=11.5, weight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    figs.save(fig, "valleys",
              alt="Three cross-sections of valleys, each drawn to its own scale: a steep V-shaped valley, a deep narrow gorge with near-vertical walls, and a wide shallow valley with a flat floodplain floor, each labelled with its width and depth in metres.",
              label="V-shaped valley, gorge and wide valley", note="Strong downcutting gives narrow, deep sections; where the stream swings sideways the valley floor widens and flattens.",
              generator="fw_course.lessons.erosional_features_processes._valley_figure")


# ---------------------------------------------------------------- build
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The capture diagram shows how a divide is breached, the side view shows how a retreating waterfall leaves a gorge, and the sections compare valley shapes.")

    rate_w, years_w = 0.6, 8000
    gorge_km = retreat_distance_km(rate_w, years_w)
    more_km = 1.5
    more_yr = retreat_years(more_km, rate_w)
    stations = [("Upper valley: V-shaped", 90, 45, "V", "downcutting dominates"),
                ("Gorge", 30, 70, "gorge", "narrow, steep walls"),
                ("Lower valley", 600, 20, "flood", "stream swings sideways")]
    ex.facts = {"rate_m_per_yr": rate_w, "years": years_w, "gorge_km": gorge_km, "more_km": more_km, "more_years": more_yr,
                "width_depth_ratios": [width_depth(w, d) for _, w, d, _, _ in stations]}
    _capture_figure(ctx.figs)
    _waterfall_figure(ctx.figs, rate_w, years_w)
    _valley_figure(ctx.figs, stations)

    ex.worked_examples.append(worked_example(
        "How long a gorge takes to cut",
        f"A waterfall has retreated upstream at an average {rate_w} m per year for {years_w:,} years, cutting a gorge below it. How long is the gorge? "
        f"If the falls keep retreating at the same rate, how long will it take to move another {more_km} km upstream?",
        [f"Retreat distance = rate x time = {rate_w} m/yr x {years_w:,} yr = {fnum(rate_w * years_w)} m.",
         f"Convert to kilometres: {fnum(rate_w * years_w)} m / 1,000 = {gorge_km:g} km, so the gorge is {gorge_km:g} km long (the gorge is as long as the retreat).",
         f"For the next stretch, rearrange: time = distance / rate. The distance is {more_km} km = {fnum(more_km * 1000)} m.",
         f"Time = {fnum(more_km * 1000)} m / {rate_w} m/yr = {fnum(more_yr)} years.",
         "The waterfall persists only while resistant rock overlies softer rock; hydraulic action and abrasion in the plunge pool undercut the cap rock so the falls move upstream."],
        cite_terms=["waterfall", "knickpoint", "retreat", "gorge"],
        computed={"kind": "eros_retreat_distance_km", "inputs": {"rate_m_per_yr": rate_w, "years": years_w}, "answer": gorge_km}))

    # ---- calc-1: retreat distance with cm/yr (unit trap)
    cm, yr1 = 40, 7500
    km1 = retreat_distance_km(cm / 100, yr1)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-1", "How far has the falls retreated?",
        f"The lip of a falls retreats upstream at 40 cm per year. How far has it retreated in {yr1:,} years? (Distance = rate x time; 100 cm = 1 m and 1,000 m = 1 km.) Give the answer in kilometres.",
        km1, [(cm * yr1 / 1000, "Treated 40 cm as 40 m before converting: centimetres must be divided by 100 to get metres."),
              (cm / 10 * yr1 / 1000, "Divided centimetres by 10 instead of 100 to get metres."),
              (yr1 / (cm / 100) / 1000, "Divided time by rate; retreat distance is the rate multiplied by the time.")],
        lambda v: f"{v:g} km", f"40 cm/yr = 0.4 m/yr. Distance = 0.4 x {yr1:,} = {fnum(0.4 * yr1)} m = {km1:g} km.",
        "application", rng, computed={"kind": "eros_retreat_distance_km", "inputs": {"rate_m_per_yr": cm / 100, "years": yr1}, "answer": km1},
        cite_terms=["waterfall", "retreat", "knickpoint"]))

    # ---- calc-2: time from distance and rate (inverse)
    dkm, r2 = 4.5, 0.75
    t2 = retreat_years(dkm, r2)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-2", "How long did the gorge take?",
        f"The trench cut below a falls is {dkm} km long. The falls retreated upstream at a steady {r2} m per year to cut it. For how many years has the falls been retreating? (Time = distance / rate; 1 km = 1,000 m.)",
        t2, [(dkm * 1000 * r2, "Multiplied distance by rate; time is distance divided by rate."),
             (dkm / r2, "Divided kilometres by metres per year without converting units."),
             (dkm * 10000 / r2, "Converted kilometres to metres with the wrong factor (10,000 instead of 1,000).")],
        lambda v: f"{fnum(v)} years", f"Distance = {dkm} km = {fnum(dkm * 1000)} m. Time = {fnum(dkm * 1000)} / {r2} = {fnum(t2)} years.",
        "transfer", rng, computed={"kind": "eros_retreat_years", "inputs": {"distance_km": dkm, "rate_m_per_yr": r2}, "answer": t2},
        cite_terms=["waterfall", "gorge", "retreat"]))

    # ---- calc-3: process match (abrasion)
    pidx = {r["term"]: i for i, r in enumerate(PROCESS_ROWS)}
    ex.checkpoints.append(match_item(f"{SLUG}-calc-3", "Name the process", PROCESS_ROWS, pidx["Abrasion"], rng,
                                     lead="Which erosional process fits this description?", cite_terms=["abrasion", "hydraulic action"]))

    # ---- calc-4: feature match (waterfall)
    # a waterfall IS a knickpoint, so that row is left out of this item's choices (it would not be definitely wrong)
    frows = [r for r in FEATURE_ROWS if r["term"] != "Knickpoint"]
    fidx = {r["term"]: i for i, r in enumerate(frows)}
    ex.checkpoints.append(match_item(f"{SLUG}-calc-4", "Name the feature", frows, fidx["Waterfall"], rng,
                                     lead="Which erosional feature fits this description?", cite_terms=["waterfall", "knickpoint", "gorge"]))

    # ---- calc-5: capture consequences (transfer)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-5", "After a capture",
        "Stream A has a steeper gradient and a lower base level than its neighbour, Stream B. A tributary of A erodes headward through the divide and diverts the upper part of B into A. What change follows?",
        "A gains discharge and its drainage basin grows, while the lower part of B is left with a smaller flow.",
        [("A loses discharge, because B's water is spread across more channels.", "The diverted water now flows in A's channel, so A's discharge increases."),
         ("B's drainage basin grows, because A's tributary cuts into it.", "The captured area now drains to A, so B's basin shrinks and A's grows."),
         ("Both streams keep their old basins, because a divide cannot be breached by erosion.", "Headward erosion can break through a divide and capture a neighbouring stream.")],
        "Headward erosion by the steeper, lower stream breaches the divide and diverts the upper course of the neighbouring stream; the captor gains water and basin area, and the beheaded stream below the capture point is left with less.",
        "transfer", rng, computed={"kind": "table:capture_consequences", "answer": "captor gains discharge and basin; beheaded stream loses"},
        cite_terms=["stream capture", "headward erosion", "drainage basin"]))

    # ---- calc-6: which valley section is gorge-like (width : depth)
    secs = [("S1", 24, 12), ("S2", 60, 90), ("S3", 300, 20), ("S4", 120, 100)]
    ratios = {n: width_depth(w, d) for n, w, d in secs}
    best = min(ratios, key=ratios.get)
    narrowest = min(secs, key=lambda t: t[1])[0]
    deepest = max(secs, key=lambda t: t[2])[0]
    widest = max(secs, key=lambda t: t[1])[0]
    assert len({best, narrowest, deepest, widest}) == 4
    table = "; ".join(f"{n}: width {w} m, depth {d} m" for n, w, d in secs)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-6", "Which section is gorge-like?",
        f"Four valley cross-sections were measured: {table}. A valley is more gorge-like the smaller its width-to-depth ratio (width divided by depth). Which section is the most gorge-like?",
        best,
        [(narrowest, f"Chose the narrowest section ({secs[[s[0] for s in secs].index(narrowest)][1]} m), but it is also shallow; the ratio of width to depth matters."),
         (deepest, f"Chose the deepest section ({max(s[2] for s in secs)} m), but it is also quite wide; compare width divided by depth."),
         (widest, "Chose the widest section, which is the most flat and open, the opposite of gorge-like.")],
        "Width / depth: " + ", ".join(f"{n} = {ratios[n]:.2f}" for n, _, _ in secs) + f". {best} has the smallest ratio, so it is the most gorge-like.",
        "application", rng, computed={"kind": "table:width_depth", "inputs": {"sections": secs}, "answer": best},
        cite_terms=["gorge", "downcutting", "V-shaped valley"]))

    # ---- calc-7: position of a retreating knickpoint
    s0, r7, y7 = 12, 0.5, 8000
    pos7 = knick_position_km(s0, r7, y7)
    moved = retreat_distance_km(r7, y7)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-7", "Where is the knickpoint now?",
        f"A knickpoint is now {s0} km upstream of a river's mouth. It then retreats upstream at {r7} m per year for {y7:,} years. How far from the mouth is it after that time? (Retreat distance = rate x time; 1 km = 1,000 m.)",
        pos7, [(s0 - moved, "Moved the knickpoint toward the mouth; knickpoints retreat upstream, away from the mouth."),
               (moved, "Gave only the distance retreated, not the position measured from the mouth."),
               (s0 + r7 * y7 / 100, "Converted metres to kilometres by dividing by 100 instead of 1,000.")],
        lambda v: f"{v:g} km", f"Retreat = {r7} x {y7:,} = {fnum(r7 * y7)} m = {moved:g} km upstream. Position = {s0} + {moved:g} = {pos7:g} km from the mouth.",
        "application", rng, computed={"kind": "eros_knick_position_km", "inputs": {"start_km_from_mouth": s0, "rate_m_per_yr": r7, "years": y7}, "answer": pos7},
        cite_terms=["knickpoint", "retreat", "base level"]))
    return ex
