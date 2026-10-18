"""fw-recharge-discharge-surface-interaction: recharge and discharge, springs, capillarity, gaining and
losing streams, cones of depression, interference between wells and saltwater intrusion.

Scope 3.g.iv (recharge, discharge, capillarity) and 3.g.v (surface-water/groundwater interaction,
saltwater intrusion). Supported by the local source pages Losing_stream, Spring_(hydrology),
Groundwater_recharge, Cone_of_depression, Saltwater_intrusion, Capillary_action, Capillary_fringe and the
USGS interaction-of-ground-water-and-surface-water page (hyporheic zones):
  * a losing stream loses water because the water table is below the stream; a gaining stream gains it
    from the aquifer when the water table is above the stream surface;
  * a spring forms where the water table meets the land surface;
  * a pumped well creates a cone of depression; drawdown = fall in water level caused by pumping;
  * saltwater is denser than fresh water, so fresh water floats above salt water; pumping that lowers the
    freshwater head lets the saltwater wedge move inland and upward (Ghyben-Herzberg relation).
The Ghyben-Herzberg ratio is pinned in each stem as 40 m of fresh water below sea level for every 1 m
the water table stands above sea level (fresh/seawater density approximation). Where cones of depression
overlap, drawdowns are added (superposition), stated as an assumption in the stem.
"""
from __future__ import annotations

import numpy as np
from matplotlib.patches import Polygon, Rectangle, FancyArrowPatch

from app.services.fw_course import derive as D
from app.services.fw_course.common import (
    C_BROWN, C_CLAY, C_INK, C_ORANGE, C_PURPLE, C_RED, C_ROCK_LIGHT, C_SAND, C_WATER, C_WATER_LIGHT,
    BuildCtx, LessonExtras, Refuse, fnum, match_item, numeric_choices, checkpoint, worked_example,
)
from app.services.fw_course.derive import derive

SLUG = "fw-recharge-discharge-surface-interaction"
GH_RATIO = 40   # metres of fresh water below sea level per metre of water table above sea level


# ----------------------------------------------------------------------------- formulas
@derive("rd_stream_exchange")
def stream_exchange(stage: float, groundwater_head: float) -> str:
    """'gaining' when the groundwater head beside the stream is above the stream surface, else 'losing'."""
    if stage == groundwater_head:
        raise ValueError("equal levels: no exchange")
    return "gaining" if groundwater_head > stage else "losing"


@derive("rd_drawdown")
def drawdown(static_depth: float, pumping_depth: float) -> float:
    """Drawdown = pumping water level - static water level, both as depths below the land surface."""
    return pumping_depth - static_depth


@derive("rd_superposed_drawdown")
def superposed_drawdown(s1: float, s2: float) -> float:
    """Where two cones of depression overlap, drawdowns add (superposition)."""
    return s1 + s2


@derive("rd_fresh_depth")
def fresh_depth(h_above_sea_level: float, ratio: float = GH_RATIO) -> float:
    """Ghyben-Herzberg: depth of the fresh/salt interface below sea level = ratio * water-table height."""
    return ratio * h_above_sea_level


@derive("rd_vertical_direction")
def vertical_direction(shallow_head: float, deep_head: float) -> str:
    """Water moves from the higher head to the lower: 'up' when the deep head is higher."""
    if shallow_head == deep_head:
        raise ValueError("equal heads: no vertical flow")
    return "up" if deep_head > shallow_head else "down"


# ----------------------------------------------------------------------------- vetted tables
TERMS = [
    {"term": "Spring", "group": "discharge",
     "desc": "A place where groundwater flows naturally out onto the land surface because the water table meets the surface."},
    {"term": "Recharge area", "group": "discharge",
     "desc": "An area where water soaks down from the surface and adds to the groundwater."},
    {"term": "Discharge area", "group": "discharge",
     "desc": "An area where groundwater flows out to the surface, as at springs, streams, lakes and wetlands."},
    {"term": "Capillary action", "group": "soil",
     "desc": "The rise of water in narrow pores against gravity, caused by adhesion to the grains and surface tension; the smaller the pores, the stronger the pull."},
    {"term": "Cone of depression", "group": "wells",
     "desc": "The cone-shaped lowering of the water table or potentiometric surface around a pumped well."},
    {"term": "Saltwater intrusion", "group": "wells",
     "desc": "The movement of salty water into a fresh-water aquifer, often after pumping lowers the fresh-water head near a coast."},
    {"term": "Hyporheic zone", "group": "stream",
     "desc": "The saturated zone beneath and beside a stream where stream water and groundwater mix."},
    {"term": "Gaining stream", "group": "stream",
     "desc": "A stream that receives groundwater because the water table beside it is above the stream surface."},
    {"term": "Losing stream", "group": "stream",
     "desc": "A stream that leaks water into the ground because the water table beside it is below the stream surface."},
]


# ----------------------------------------------------------------------------- figures
def _stream_exchange(figs, stage, headA, headB, bed, dist) -> None:
    fig, axes = figs.new(8, 6, nrows=2, sharex=True)
    fig.set_size_inches(8, 6)
    cfg = [(axes[0], headA, "A. Water table beside the stream is high"), (axes[1], headB, "B. Water table beside the stream is low")]
    for ax, head, title in cfg:
        ax.set_xlim(0, 100)
        ax.set_ylim(89, 112)
        ground = 107
        xs = np.array([0, 40, 60, 100.0])
        ax.add_patch(Polygon([(0, 89), (100, 89), (100, ground), (60, ground), (60, bed), (40, bed), (40, ground), (0, ground)],
                             fc=C_SAND, ec="none", zorder=1))
        ax.add_patch(Polygon([(0, ground), (40, ground), (40, bed), (60, bed), (60, ground), (100, ground)], fc="none", ec=C_BROWN, lw=2.4, zorder=5, closed=False))
        ax.add_patch(Rectangle((40, bed), 20, stage - bed, fc=C_WATER, alpha=0.8, ec="none", zorder=3))
        ax.plot([40, 60], [stage, stage], color=C_WATER, lw=2.4, zorder=6)
        # water table: smooth between the two observation wells and the stream
        if head > stage:
            wt = lambda x: np.where(x < 40, stage + (head - stage) * (40 - x) / 20, np.where(x > 60, stage + (head - stage) * (x - 60) / 20, stage))
            wt_x = np.concatenate([np.linspace(0, 40, 30), np.linspace(60, 100, 30)])
            ax.fill_between(wt_x[:30], 89, wt(wt_x[:30]), color=C_WATER_LIGHT, alpha=0.55, zorder=2)
            ax.fill_between(wt_x[30:], 89, wt(wt_x[30:]), color=C_WATER_LIGHT, alpha=0.55, zorder=2)
            ax.plot(wt_x[:30], wt(wt_x[:30]), color=C_WATER, lw=2, ls="--", zorder=6)
            ax.plot(wt_x[30:], wt(wt_x[30:]), color=C_WATER, lw=2, ls="--", zorder=6)
            ax.add_patch(Rectangle((40, 89), 20, bed - 89, fc=C_WATER_LIGHT, alpha=0.55, ec="none", zorder=2))
            for xa, xb in ((10, 33), (90, 67)):
                ax.add_patch(FancyArrowPatch((xa, stage + 1.2), (xb, stage + 0.2), arrowstyle="-|>", mutation_scale=16, lw=2.4, color=C_RED, zorder=8))
        else:
            wt = lambda x: head + 0 * x + 0.015 * (50 - np.abs(x - 50)) * 0
            ax.fill_between([0, 100], 89, [head, head], color=C_WATER_LIGHT, alpha=0.55, zorder=2)
            ax.plot([0, 100], [head, head], color=C_WATER, lw=2, ls="--", zorder=6)
            for xc in (44, 50, 56):
                ax.add_patch(FancyArrowPatch((xc, bed - 0.2), (xc, bed - 3.8), arrowstyle="-|>", mutation_scale=16, lw=2.4, color=C_RED, zorder=8))
        for xw in (40 - dist, 60 + dist):
            ax.add_patch(Rectangle((xw - 1.2, head - 3), 2.4, ground + 3 - (head - 3), fc="white", ec=C_INK, lw=1.4, zorder=7))
            ax.add_patch(Rectangle((xw - 1.2, head - 3), 2.4, 3, fc=C_WATER, ec="none", zorder=8))
            ax.plot([xw - 3, xw + 3], [head, head], color=C_PURPLE, lw=2, zorder=9)
            if head > stage:
                ax.text(xw, head - 4.5, f"well head\n{head} m", ha="center", va="top", fontsize=9, zorder=10,
                        bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))
            else:
                ax.text(xw + 3.5, head + 5, f"well head\n{head} m", ha="left", va="center", fontsize=9, zorder=10,
                        bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))
        ax.text(50, stage + 3.0, f"stream surface {stage} m", ha="center", fontsize=9.5, color=C_WATER, weight="bold",
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85), zorder=10)
        ax.set_title(title, fontsize=10.5, loc="left")
        ax.set_ylabel("Elevation (m)")
        ax.spines["bottom"].set_visible(False)
        ax.set_xticks([])
    axes[0].text(99, 90.5, "red arrows: groundwater flow", ha="right", fontsize=9, color=C_RED, weight="bold")
    axes[1].set_xticks([0, 20, 40, 60, 80, 100])
    axes[1].spines["bottom"].set_visible(True)
    axes[1].set_xlabel("Distance across the valley (m); observation wells are 20 m from the channel edge")
    fig.suptitle("Gaining and losing streams: water level beside the stream vs the stream surface", fontsize=10.5, weight="bold")
    fig.subplots_adjust(top=0.90, hspace=0.22)
    figs.save(fig, "gaining-losing",
              alt=f"Two valley cross-sections: in A the groundwater head of {headA} metres beside the stream is above the {stage} metre stream surface and arrows point into the channel; in B the head of {headB} metres is below the stream and arrows point down out of the channel bed.",
              label="Two reaches of a stream", note="Groundwater flows from the higher water level to the lower one: into the stream in A, out of the stream in B.",
              generator="fw_course.lessons.recharge_discharge_surface_interaction._stream_exchange")


def _cone(figs, static, pumping, R, rw) -> None:
    s_w = drawdown(static, pumping)
    fig, ax = figs.new(8, 6)
    ax.set_xlim(-R * 1.05, R * 1.05)
    ax.set_ylim(-32, 8)
    r = np.linspace(rw, R, 400)
    s = s_w * np.log(R / r) / np.log(R / rw)
    xs = np.concatenate([-r[::-1], r])
    ys = -static - np.concatenate([s[::-1], s])
    ax.add_patch(Rectangle((-R * 1.05, -32), R * 2.1, 32, fc=C_SAND, ec="none", zorder=1))
    ax.fill_between(xs, -32, ys, color=C_WATER_LIGHT, alpha=0.9, zorder=2)
    ax.plot([-R * 1.05, R * 1.05], [0, 0], color=C_BROWN, lw=3, zorder=6)
    ax.plot([-R, R], [-static, -static], color=C_WATER, lw=1.6, ls=":", zorder=7)
    ax.plot(xs, ys, color=C_WATER, lw=2.6, ls="--", zorder=7)
    ax.add_patch(Rectangle((-6, -26), 12, 29, fc="white", ec=C_INK, lw=1.6, zorder=8))
    ax.add_patch(Rectangle((-6, -26), 12, 26 - pumping, fc=C_WATER, ec="none", zorder=9))
    ax.plot([-9, 9], [-pumping, -pumping], color=C_PURPLE, lw=2.4, zorder=10)

    def lab(text, xy, xt, ha="left", color=C_INK):
        ax.annotate(text, xy=xy, xytext=xt, ha=ha, va="center", fontsize=9.5, color=color, zorder=12, weight="bold",
                    bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#888888", lw=0.7),
                    arrowprops=dict(arrowstyle="-", color="#444444", lw=0.9))
    lab(f"Static water table:\n{static} m below ground", (R * 0.85, -static), (R * 0.35, -4.5), "center", C_WATER)
    lab(f"Water level in the pumped well:\n{pumping} m below ground", (9, -pumping), (R * 0.32, -26), "center", C_PURPLE)
    lab("Cone of depression", (-R * 0.28, float(-static - s_w * np.log(R / (R * 0.28)) / np.log(R / rw))), (-R * 0.72, -22), "center")
    ax.annotate("", xy=(R * 0.06, -pumping), xytext=(R * 0.06, -static), arrowprops=dict(arrowstyle="<->", color=C_RED, lw=2.2), zorder=11)
    ax.text(R * 0.09, -(static + pumping) / 2, f"drawdown = {s_w} m", color=C_RED, fontsize=9.5, weight="bold", va="center", zorder=12,
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9))
    ax.set_xlabel("Distance from the pumped well (m)")
    ax.set_ylabel("Elevation relative to the land surface (m)")
    ax.set_title("A pumped well draws down the water table around it")
    figs.save(fig, "cone-of-depression",
              alt=f"Cross-section of a pumped well in an unconfined aquifer: the water table falls from {static} metres below ground far from the well to {pumping} metres in the well, forming a cone of depression with a drawdown of {s_w} metres.",
              label="Cone of depression and drawdown", note="The water level is lowest at the well and rises with distance until it meets the undisturbed water table.",
              generator="fw_course.lessons.recharge_discharge_surface_interaction._cone")


def _saltwater(figs, x_well, well_bottom, lower, slope) -> dict:
    fig, ax = figs.new(8, 6)
    xs = np.linspace(0, 600, 300)
    h = slope * xs
    z = -GH_RATIO * h
    h2 = np.clip(slope * xs - lower, 0, None)
    z2 = -GH_RATIO * h2
    ax.set_xlim(-130, 600)
    ax.set_ylim(-140, 22)
    ax.add_patch(Rectangle((-130, -140), 130, 140, fc=C_WATER, alpha=0.5, ec="none", zorder=1))
    ax.add_patch(Rectangle((-130, -140), 130, 140, fc="none", ec="none"))
    ax.text(-65, -70, "Sea", ha="center", fontsize=11, weight="bold", color=C_INK, zorder=3)
    ax.fill_between(xs, -140, z, color="#f2c9a0", zorder=1)                    # salt water below the interface
    ax.fill_between(xs, z, h, color="#d6ecf8", zorder=2)         # fresh water lens
    ax.plot(xs, z, color=C_ORANGE, lw=2.4, zorder=5)
    ax.plot(xs, z2, color=C_RED, lw=2.4, ls="--", zorder=5)
    ax.plot(xs, h, color=C_WATER, lw=2.4, zorder=5)
    ax.plot(xs, h2, color=C_PURPLE, lw=2.4, ls="--", zorder=5)
    ax.plot([0, 600], [6, 6], color=C_BROWN, lw=3, zorder=6)
    ax.plot([-130, 0], [0, 0], color=C_WATER, lw=2.4, zorder=6)
    ax.axhline(0, color=C_INK, lw=0.8, ls=":", zorder=4)
    ax.text(-126, 2.5, "sea level", ha="left", fontsize=8.5, zorder=8, va="bottom")
    # pumped well
    ax.add_patch(Rectangle((x_well - 4, -well_bottom), 8, well_bottom + 9, fc="white", ec=C_INK, lw=1.6, zorder=8))
    ax.plot([x_well - 4, x_well + 4], [-well_bottom, -well_bottom], color=C_INK, lw=4, zorder=9)
    h_w, h_w2 = float(slope * x_well), float(max(slope * x_well - lower, 0))
    z_w, z_w2 = -GH_RATIO * h_w, -GH_RATIO * h_w2

    def lab(text, xy, xt, color=C_INK, ha="center"):
        ax.annotate(text, xy=xy, xytext=xt, ha=ha, va="center", fontsize=9, color=color, zorder=12,
                    bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#888888", lw=0.7),
                    arrowprops=dict(arrowstyle="-", color="#444444", lw=0.9))
    lab("Fresh water floats on\nsalt water (denser)", (400, z[200] / 2 + h[200] / 2 - 4), (430, 14 + 0), C_WATER)
    lab("Salt water", (430, -105), (430, -125), C_ORANGE)
    lab(f"Fresh/salt interface\nbefore pumping", (x_well + 150, float(np.interp(x_well + 150, xs, z))), (505, -50), C_ORANGE)
    lab(f"Interface after the water\ntable falls {lower:g} m", (x_well - 100, float(np.interp(x_well - 100, xs, z2))), (135, -105), C_RED)
    lab("Water well", (x_well, 2), (x_well - 90, 17), C_INK)
    ax.set_xlabel("Distance inland from the coast (m)")
    ax.set_ylabel("Elevation relative to sea level (m)")
    ax.set_title("A coastal fresh-water lens, before and after pumping")
    figs.save(fig, "saltwater-lens",
              alt="Cross-section of a coastal aquifer: a thin fresh-water lens floats above denser salt water, with the fresh/salt interface about forty times deeper below sea level than the water table is above it, drawn before and after the water table is lowered by pumping.",
              label="Fresh water over salt water", note=f"Solid lines are the water table and interface before pumping; dashed lines are after the water table falls {lower:g} m, which moves the interface up and the salt wedge inland.",
              generator="fw_course.lessons.recharge_discharge_surface_interaction._saltwater")
    return {"h_well": h_w, "z_well": z_w, "h_well_after": h_w2, "z_well_after": z_w2}


# ----------------------------------------------------------------------------- lesson
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The first drawing compares two stream reaches, the second shows a pumped well's cone of depression, and the third puts fresh water over salt water on a coast.")

    # ---------------- figures + worked examples share these numbers
    stage, headA, headB, bed, dist = 100, 103, 96, 98, 20
    sA = stream_exchange(stage, headA)
    sB = stream_exchange(stage, headB)
    iA = D.hydraulic_gradient(headA, stage, dist)
    iB = D.hydraulic_gradient(stage, headB, dist)
    _stream_exchange(ctx.figs, stage, headA, headB, bed, dist)
    static, pumping, R, rw = 10, 16, 400, 0.2
    s_w = drawdown(static, pumping)
    _cone(ctx.figs, static, pumping, R, rw)
    slope, x_well, well_bottom, lower = 0.005, 300, 50, 0.5
    lens = _saltwater(ctx.figs, x_well, well_bottom, lower, slope)
    h_w, h_w2 = lens["h_well"], lens["h_well_after"]
    z_w, z_w2 = fresh_depth(h_w), fresh_depth(h_w2)
    rise = z_w - z_w2
    ex.facts = {"gradient_A": iA, "gradient_B": iB, "stream_A": sA, "stream_B": sB, "drawdown": s_w,
                "h_well": h_w, "interface_before": z_w, "interface_after": z_w2, "interface_rise": rise}

    ex.worked_examples.append(worked_example(
        "Gaining or losing?",
        f"On two reaches of a stream the surface of the water is {stage} m above sea level. An observation well 20 m from the channel on Reach A has a water level of {headA} m; one on Reach B has a water level of {headB} m. "
        "Decide which reach gains and which loses water, and find the hydraulic gradient between each well and the stream.",
        [f"Compare the groundwater level beside the stream with the stream surface. Reach A: {headA} m is higher than {stage} m. Reach B: {headB} m is lower than {stage} m.",
         f"On Reach A the groundwater is higher than the stream, so water flows from the aquifer into the channel: a gaining stream. On Reach B the stream is higher, so water leaks from the channel into the ground: a losing stream.",
         f"Gradient on Reach A: i = ({headA} - {stage}) / {dist} = {iA:.2f}, directed toward the stream.",
         f"Gradient on Reach B: i = ({stage} - {headB}) / {dist} = {iB:.2f}, directed away from the stream.",
         f"On Reach B the groundwater level ({headB} m) is {stage - headB} m below the stream surface ({stage} m), so the water in the stream stands above the water table and leaks downward into the ground."],
        cite_terms=["gaining stream", "losing stream", "water table"],
        computed={"kind": "rd_stream_exchange", "inputs": {"stage": stage, "groundwater_head": headA}, "answer": sA}))

    s_other, s_third = 1.8, 1.2
    s_tot = superposed_drawdown(s_other, s_third)
    ex.worked_examples.append(worked_example(
        "Drawdown and interference",
        f"A well pumps water from an aquifer. Before pumping, the water in it stands {static} m below the land surface. After pumping for a day it stands {pumping} m below the land surface. "
        f"At a neighbour's well 100 m away, the first well alone lowers the water level by {s_other} m and the neighbour's own pump lowers it by another {s_third} m. Find the drawdown in the first well and the total at the neighbour's well.",
        [f"Drawdown is how far the water level falls because of pumping. Both levels are depths below the land surface, so subtract the starting depth from the pumping depth.",
         f"In the pumped well: {pumping} - {static} = {s_w} m of drawdown.",
         f"The lowered water surface forms a cone of depression: it is deepest at the well and rises with distance until it meets the undisturbed water table.",
         f"Where two cones overlap, the drawdowns add. At the neighbour's well: {s_other} + {s_third} = {s_tot:.1f} m (assuming simple addition).",
         f"This is well interference: the more wells pumping close together, the deeper each one's water level falls."],
        cite_terms=["cone of depression", "drawdown", "well"],
        computed={"kind": "rd_drawdown", "inputs": {"static_depth": static, "pumping_depth": pumping}, "answer": s_w}))

    ex.worked_examples.append(worked_example(
        "Fresh water over salt water",
        f"On a coastal plain the water table is {h_w:g} m above sea level at a point {x_well} m inland. Use 40 m of fresh water below sea level for every 1 m the water table stands above sea level. "
        f"A well there is drilled to {well_bottom} m below sea level. Heavy pumping lowers the water table by {lower:g} m. Is the well affected?",
        [f"Fresh water is less dense than salt water, so it floats as a lens on top of the salt water.",
         f"Before pumping, the fresh-water lens extends 40 x {h_w:g} = {z_w:g} m below sea level, so the {well_bottom} m deep well ends inside fresh water.",
         f"After the water table falls by {lower:g} m it stands {h_w2:g} m above sea level, and the lens is only 40 x {h_w2:g} = {z_w2:g} m deep.",
         f"The interface has risen {z_w:g} - {z_w2:g} = {rise:g} m, which is now {well_bottom - z_w2:g} m ABOVE the bottom of the well, so the well reaches salt water.",
         "Pumping that lowers the fresh-water head lets the denser salt water move upward and inland: saltwater intrusion."],
        cite_terms=["saltwater intrusion", "fresh water", "water table"],
        computed={"kind": "rd_fresh_depth", "inputs": {"h_above_sea_level": h_w}, "answer": z_w}))

    # ---- calc-1: gaining or losing for two reaches
    st1, hA1, hB1 = 100, 103, 96     # reach 1 and reach 2 observed heads; stage differs per reach
    r1 = ("Reach 1", 100.0, 103.0)
    r2 = ("Reach 2", 85.0, 82.0)
    k1, k2 = stream_exchange(r1[1], r1[2]), stream_exchange(r2[1], r2[2])
    combos = {("gaining", "gaining"): "Both reaches are gaining streams.",
              ("losing", "losing"): "Both reaches are losing streams.",
              ("gaining", "losing"): "Reach 1 is gaining and Reach 2 is losing.",
              ("losing", "gaining"): "Reach 1 is losing and Reach 2 is gaining."}
    key = combos[(k1, k2)]
    dist1 = []
    for combo, text in combos.items():
        if combo == (k1, k2):
            continue
        if combo[0] != k1 and combo[1] != k2:
            why = "Both reaches are reversed: a stream gains only where the water level in the ground beside it is ABOVE the stream surface."
        elif combo[0] != k1:
            why = f"Reach 1 is mislabelled: the groundwater level ({r1[2]:g} m) is {'above' if r1[2] > r1[1] else 'below'} the stream surface ({r1[1]:g} m), which means {k1}."
        else:
            why = f"Reach 2 is mislabelled: the groundwater level ({r2[2]:g} m) is {'above' if r2[2] > r2[1] else 'below'} the stream surface ({r2[1]:g} m), which means {k2}."
        dist1.append((text, why))
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-1", "Gaining or losing?",
        f"Observation wells beside a stream give these levels (metres above sea level). Reach 1: stream surface {r1[1]:g} m, groundwater level in the well {r1[2]:g} m. Reach 2: stream surface {r2[1]:g} m, groundwater level in the well {r2[2]:g} m. Which statement is correct?",
        key, dist1,
        f"A stream gains water when the groundwater level beside it is above the stream surface and loses water when it is below. Reach 1: {r1[2]:g} vs {r1[1]:g} gives {k1}. Reach 2: {r2[2]:g} vs {r2[1]:g} gives {k2}.",
        "application", rng, computed={"kind": "rd_stream_exchange", "inputs": {"stage": r1[1], "groundwater_head": r1[2]}, "answer": k1, "reach2": k2},
        cite_terms=["gaining stream", "losing stream"]))

    # ---- calc-2: drawdown
    sd2, pd2 = 8.5, 15.0
    a = drawdown(sd2, pd2)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-2", "Drawdown",
        f"Before pumping, the water level in a well is {sd2} m below the land surface. After several hours of pumping it is {pd2} m below the land surface. What is the drawdown in the well?",
        a, [(sd2 + pd2, "Added the two depths; drawdown is the CHANGE in water level, so subtract."),
            (pd2, "Gave the pumping depth below the ground; the drawdown is only the extra fall from the starting level."),
            (sd2, "Gave the starting depth to water, which is the level before pumping, not the fall caused by pumping.")],
        lambda v: f"{v:.1f} m", f"Drawdown = pumping depth - static depth = {pd2} - {sd2} = {a:.1f} m.",
        "application", rng, computed={"kind": "rd_drawdown", "inputs": {"static_depth": sd2, "pumping_depth": pd2}, "answer": a},
        cite_terms=["drawdown", "cone of depression", "well"]))

    # ---- calc-3: interference
    s1, s2 = 2.5, 1.5
    a = superposed_drawdown(s1, s2)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-3", "Interference between wells",
        f"Two production wells pump from the same aquifer. At an observation well between them, pumping Well 1 alone would lower the water level by {s1} m and pumping Well 2 alone would lower it by {s2} m. Assume the drawdowns simply add where the cones of depression overlap. How far does the water level fall when both wells pump?",
        a, [((s1 + s2) / 2, "Averaged the two drawdowns; overlapping cones ADD their effects, they do not average."),
            (max(s1, s2), "Took only the larger drawdown; the second well's cone deepens the level further."),
            (s1 * s2, "Multiplied the drawdowns; overlapping cones are combined by adding.")],
        lambda v: f"{v:g} m", f"Total drawdown = {s1} + {s2} = {a:g} m.",
        "application", rng, computed={"kind": "rd_superposed_drawdown", "inputs": {"s1": s1, "s2": s2}, "answer": a},
        cite_terms=["cone of depression", "drawdown", "interference"]))

    # ---- calc-4: Ghyben-Herzberg depth
    h4 = 3
    a = fresh_depth(h4)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-4", "Depth of the fresh-water lens",
        f"On a coastal island the water table is {h4} m above sea level. Use the rule that fresh water extends {GH_RATIO} m below sea level for every 1 m the water table stands above sea level. How far below sea level does the fresh water extend at this point?",
        a, [(h4 / GH_RATIO, "Divided by 40; the interface is 40 TIMES deeper than the water table is high, so multiply."),
            (GH_RATIO + h4, "Added 40 and the height; the rule is a ratio, so the height is multiplied by 40."),
            (GH_RATIO - h4, "Subtracted the height from 40; the rule is a ratio, so the height is multiplied by 40.")],
        lambda v: f"{v:.3g} m", f"Depth = {GH_RATIO} x {h4} = {a} m below sea level.",
        "application", rng, computed={"kind": "rd_fresh_depth", "inputs": {"h_above_sea_level": h4}, "answer": a},
        cite_terms=["saltwater intrusion", "fresh water", "water table"]))

    idx = {r["term"]: i for i, r in enumerate(TERMS)}
    ex.checkpoints.append(match_item(f"{SLUG}-calc-5", "Name the feature", TERMS, idx["Spring"], rng, cite_terms=["spring"]))
    ex.checkpoints.append(match_item(f"{SLUG}-calc-6", "Name the process", TERMS, idx["Capillary action"], rng, cite_terms=["capillary action"]))

    # ---- calc-7: recharge or discharge from nested piezometers
    sh, dp = 314, 318
    direction = vertical_direction(sh, dp)
    if direction != "up":
        raise Refuse("item is keyed for upward flow")
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-7", "Recharge or discharge?",
        f"Two piezometers are installed side by side in a valley bottom where the ground surface is 313 m above sea level. The shallow one is open at 4 m depth and its water stands {sh} m above sea level. The deep one is open at 45 m depth and its water stands {dp} m above sea level. Which statement describes the site?",
        "Groundwater moves upward here, so the site is a discharge area.",
        [("Groundwater moves downward here, so the site is a recharge area.", "Water moves from higher head to lower head; the deeper piezometer has the HIGHER head, so water moves upward."),
         ("Groundwater moves upward here, so the site is a recharge area.", "The direction is right, but upward flow means water is leaving the ground: that is a discharge area."),
         ("Groundwater moves downward here, so the site is a discharge area.", "Water moves from higher head to lower head, which here is upward, and downward flow would mark a recharge area.")],
        f"The head in the deep piezometer ({dp} m) is higher than in the shallow one ({sh} m), so water flows upward toward the surface. Both heads are above the 313 m ground surface, and the deeper one is higher, so groundwater here is moving up toward the surface. Upward flow toward and out of the ground marks a discharge area (springs, seeps, streams and wetlands).",
        "transfer", rng, computed={"kind": "rd_vertical_direction", "inputs": {"shallow_head": sh, "deep_head": dp}, "answer": direction},
        cite_terms=["discharge area", "recharge", "spring"]))
    ex.teaching.append({
        "type": "property_cards", "heading": "Springs and capillary action", "body": "Two terms the practice questions use.",
        "cards": [{"name": "Spring", "cue": "Groundwater reaching the surface",
                   "detail": "A spring is a place where water moving underground finds an opening to the land surface and emerges, sometimes as a trickle and sometimes as a continuous flow."},
                  {"name": "Capillary action", "cue": "Water pulled up through small pores",
                   "detail": "Above the water table, capillary action pulls water upward through small pores in the soil, saturating a thin zone called the capillary fringe; the smaller the pores, the stronger the pull."}],
        "cite_terms": ["spring", "capillary action"]})
    # withdrawn after review: needs a piezometer/vertical-gradient method the lesson does not teach
    ex.checkpoints = [c for c in ex.checkpoints if c['id'] not in {'fw-recharge-discharge-surface-interaction-calc-7'}]
    return ex
