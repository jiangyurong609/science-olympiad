"""fw-water-table-maps-monitoring: water-table contour maps from well data, flow lines, and monitoring methods.

Scope items 3.k.ii and 3.k.iv. Facts supported by the lesson sources: Wikipedia "Water table" (the water table is
rarely horizontal and reflects the surface relief; groundwater flows from higher to lower hydraulic head; the slope
of the water table is the hydraulic gradient) and "Hydraulic head" (head is the water-level elevation, and the
head difference between two points gives a hydraulic gradient), Wikipedia "Gravity Recovery and Climate
Experiment" (GRACE uses precise measurements of the motions of two spacecraft to track changes in Earth's mass
distribution; it has revealed groundwater depletion in India and California and in many large aquifers).
Observation wells (a well used to measure the water level over time) and dye tracer tests (a dye released in the
ground and watched for at downstream wells or springs) are described in general terms only.

Convention (pinned in every stem): hydraulic gradient = (difference in hydraulic head) / (straight-line
horizontal distance between the two wells), head measured as water-level elevation above the same datum.
"""
from __future__ import annotations

import math

import numpy as np
from matplotlib import tri as mtri
from matplotlib.patches import Ellipse, FancyArrowPatch, Polygon, Rectangle

from app.services.fw_course import derive as D
from app.services.fw_course.common import (
    C_BROWN, C_GREEN, C_INK, C_ORANGE, C_RED, C_ROCK, C_ROCK_LIGHT, C_SAND, C_WATER, C_WATER_LIGHT,
    BuildCtx, LessonExtras, Refuse, _plt, checkpoint, fnum, match_item, numeric_choices, worked_example,
)
from app.services.fw_course.derive import derive

SLUG = "fw-water-table-maps-monitoring"

# fixed well data: name -> (x_km east, y_km north, head_m above the common datum)
WELLS = {
    "A": (1.0, 6.0, 99), "B": (3.0, 7.0, 94), "C": (6.0, 6.0, 84), "D": (2.0, 3.0, 90),
    "E": (4.0, 4.0, 87), "F": (5.0, 3.0, 81), "G": (1.0, 1.0, 89), "H": (3.0, 1.0, 83), "I": (6.0, 1.0, 74),
}

TERMS = [
    {"term": "Observation well", "group": "field",
     "desc": "A well used mainly to measure the water level in the ground, repeatedly over time, not to supply water."},
    {"term": "Dye tracer test", "group": "field",
     "desc": "Releasing a harmless dye into the ground and timing when it appears at wells or springs down the flow path."},
    {"term": "Remote sensing", "group": "remote",
     "desc": "Collecting information about the land and water from a distance, for example from aircraft or satellites."},
    {"term": "GRACE satellites", "group": "remote",
     "desc": "A pair of satellites whose motion is tracked to find changes in Earth's gravity, which reveal changes in stored water."},
    {"term": "Water-table contour map", "group": "map",
     "desc": "A map whose lines join points of equal water-table elevation, drawn from the water levels measured in wells."},
    {"term": "Flow line", "group": "map",
     "desc": "A line drawn at right angles to the water-table contours, from high head to low head, showing the direction groundwater moves."},
]


@derive("wtm_flow_bearing")
def flow_bearing(h_north: float, h_south: float, h_east: float, h_west: float) -> float:
    """Compass bearing (degrees clockwise from north) toward which groundwater flows, from four wells
    at equal distances north, south, east and west of a point. Flow is DOWN the head gradient."""
    fx = h_west - h_east            # eastward component of flow
    fy = h_south - h_north          # northward component of flow
    if fx == 0 and fy == 0:
        raise Refuse("no gradient")
    return (math.degrees(math.atan2(fx, fy)) + 360.0) % 360.0


@derive("wtm_contour_position")
def contour_position(h_from: float, h_to: float, distance: float, contour: float) -> float:
    """Distance from the first well, along the straight line to the second, at which the given contour crosses
    (straight-line interpolation of head between the two wells)."""
    return (h_from - contour) / (h_from - h_to) * distance


@derive("wtm_tracer_velocity")
def tracer_velocity(distance: float, days: float) -> float:
    """Average groundwater velocity between the dye release point and the place where it was first detected."""
    return distance / days


BEARING_NAME = {0: "north", 45: "north-east", 90: "east", 135: "south-east", 180: "south", 225: "south-west", 270: "west", 315: "north-west"}


# ----------------------------------------------------------------------------- figures
def _flow_lines(interp, triang, seeds, step=0.06, iters=240):
    lines = []
    for sx, sy in seeds:
        pts = [(sx, sy)]
        x, y = sx, sy
        for _ in range(iters):
            gx, gy = interp.gradient(np.array([x]), np.array([y]))
            if np.ma.is_masked(gx[0]) or np.ma.is_masked(gy[0]):
                break
            g = math.hypot(float(gx[0]), float(gy[0]))
            if g < 1e-9:
                break
            x -= step * float(gx[0]) / g
            y -= step * float(gy[0]) / g
            pts.append((x, y))
        if len(pts) > 5:
            lines.append(np.array(pts))
    return lines


def _fig_map(figs):
    fig, ax = figs.new(8, 6)
    names = list(WELLS)
    xs = np.array([WELLS[n][0] for n in names])
    ys = np.array([WELLS[n][1] for n in names])
    hs = np.array([WELLS[n][2] for n in names], float)
    tr = mtri.Triangulation(xs, ys)
    interp = mtri.LinearTriInterpolator(tr, hs)
    levels = np.arange(72, 102, 2)
    cs = ax.tricontour(tr, hs, levels=levels, colors=[C_BROWN], linewidths=1.5, zorder=3)
    ax.clabel(cs, fmt="%d m", fontsize=8.5, inline=True, inline_spacing=3)
    # flow lines from up-gradient seeds
    seeds = [(1.1, 6.3), (2.2, 6.9), (3.3, 6.7), (4.4, 6.5), (5.6, 6.2), (1.3, 4.3), (2.6, 4.7), (1.2, 2.4), (2.4, 2.1)]
    for ln in _flow_lines(interp, tr, seeds):
        ax.plot(ln[:, 0], ln[:, 1], color=C_WATER, lw=1.5, zorder=4)
        k = len(ln) // 2
        ax.add_patch(FancyArrowPatch(tuple(ln[k]), tuple(ln[min(k + 4, len(ln) - 1)]), arrowstyle="-|>", mutation_scale=15, color=C_WATER, lw=0, zorder=5))
    ax.triplot(tr, color="#bbbbbb", lw=0.5, ls=(0, (2, 3)), zorder=1)
    for n, (x, y, h) in WELLS.items():
        ax.scatter([x], [y], s=62, color=C_ORANGE, edgecolor=C_INK, zorder=7)
        ax.text(x + 0.12, y + 0.14, f"{n}  {h} m", fontsize=9.3, weight="bold", zorder=8,
                bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.85))
    ax.set_xlim(0, 7)
    ax.set_ylim(0, 8)
    ax.set_aspect("equal")
    ax.set_xticks(range(0, 8))
    ax.set_yticks(range(0, 9))
    ax.tick_params(labelsize=8.5)
    ax.set_xlabel("East (km)", fontsize=9.5)
    ax.set_ylabel("North (km)", fontsize=9.5)
    for sp in ax.spines.values():
        sp.set_visible(True)
    ax.plot([0.4, 0.4], [7.0, 7.7], color=C_INK, lw=2)
    ax.text(0.4, 7.82, "N", ha="center", fontsize=10, weight="bold")
    ax.set_title("Water-table map from nine wells (head in metres)")
    ax.text(6.9, 0.2, "Brown lines: water-table contours, 2 m apart\nBlue arrows: flow lines (high head to low head)", fontsize=8.8,
            ha="right", va="bottom", bbox=dict(fc="white", ec=C_ROCK, pad=3), zorder=9)
    figs.save(fig, "map", alt="Map of nine labelled wells, each with its measured water-table elevation, with brown water-table contour lines drawn between them by straight-line interpolation and blue flow-line arrows crossing the contours at right angles toward the south-east.",
              label="A water-table map from well data", note="Contours join equal water-table elevation; flow lines cross them at right angles and point from high head to low head.",
              generator="fw_course.lessons.water_table_maps_monitoring._fig_map")


def _fig_monitoring(figs):
    plt = _plt()
    fig = plt.figure(figsize=(8, 6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.15, 1.0], hspace=0.28, wspace=0.12)
    # (a) observation well cross-section
    ax = fig.add_subplot(gs[0, :])
    x = np.linspace(0, 10, 200)
    ground = 6.2 + 0.5 * np.sin(x * 0.8) + 0.15 * x
    table = 4.3 + 0.25 * np.sin(x * 0.8) + 0.12 * x
    ax.fill_between(x, 0, table, color=C_WATER_LIGHT, zorder=1)
    ax.fill_between(x, table, ground, color=C_SAND, zorder=1)
    ax.fill_between(x, ground, ground + 0.02, color=C_GREEN, zorder=2)
    ax.plot(x, table, color=C_WATER, lw=2, ls=(0, (6, 3)), zorder=3)
    xw = 5.6
    gw = float(np.interp(xw, x, ground))
    tw = float(np.interp(xw, x, table))
    ax.add_patch(Rectangle((xw - 0.16, 0.9), 0.32, gw + 0.9 - 0.9 + 0.0, fc="white", ec=C_INK, lw=1.6, zorder=5))
    ax.add_patch(Rectangle((xw - 0.14, 0.9), 0.28, tw - 0.9, fc=C_WATER, ec="none", zorder=6))
    ax.plot([xw - 0.34, xw + 0.34], [1.15, 1.15], color=C_INK, lw=3, zorder=7)
    ax.text(xw + 0.55, 1.15, "screen (water enters here)", fontsize=9, va="center")
    ax.annotate("", (xw - 1.1, gw), (xw - 1.1, tw), arrowprops=dict(arrowstyle="<->", color=C_INK, lw=1.4), zorder=8)
    ax.text(xw - 1.25, (gw + tw) / 2, "depth\nto water", fontsize=9, ha="right", va="center")
    ax.text(0.2, 0.35, "Zone of saturation: pores full of water", fontsize=9.5, weight="bold", color="#0b4f8a")
    ax.text(0.2, (tw + ground[0]) / 2 - 0.1, "Zone of aeration", fontsize=9.5, weight="bold", color=C_BROWN)
    ax.text(8.9, float(np.interp(8.9, x, table)) + 0.12, "water table", fontsize=9.5, color="#0b4f8a", weight="bold", ha="center")
    ax.annotate("Observation well: the water level in the pipe\nis the water-table elevation at that spot", (xw, gw + 0.05), (0.3, gw + 0.9), fontsize=9.3,
                weight="bold", arrowprops=dict(arrowstyle="-|>", color=C_INK), ha="left", va="bottom")
    ax.set_xlim(0, 10)
    ax.set_ylim(0, gw + 2.6)
    ax.axis("off")
    ax.set_title("Observation well: measure the water level again and again", fontsize=10.5)
    # (b) tracer test plan view
    bx = fig.add_subplot(gs[1, 0])
    bx.set_xlim(0, 10)
    bx.set_ylim(0, 8)
    bx.set_aspect("equal")
    bx.set_xticks([])
    bx.set_yticks([])
    for sp in bx.spines.values():
        sp.set_color(C_ROCK)
    for yv in (2.2, 4.0, 5.8):
        bx.plot([0.5, 9.5], [yv + 0.9, yv - 0.9], color=C_BROWN, lw=0.9, ls=(0, (3, 3)))
    bx.add_patch(Ellipse((4.2, 4.6), 5.6, 1.9, angle=-17, fc="#f4a6c8", ec="#c2185b", alpha=0.55, zorder=2))
    bx.scatter([1.7], [5.5], s=90, color=C_ORANGE, edgecolor=C_INK, zorder=5)
    bx.text(1.7, 6.5, "dye put in", ha="center", fontsize=9, weight="bold")
    bx.scatter([8.3], [3.0], s=90, color=C_WATER, edgecolor=C_INK, zorder=5)
    bx.text(8.3, 2.0, "dye first seen\nin this well", ha="center", va="top", fontsize=9, weight="bold", bbox=dict(fc="white", ec="none", pad=1.5, alpha=0.9), zorder=6)
    bx.add_patch(FancyArrowPatch((2.2, 5.3), (7.7, 3.2), arrowstyle="-|>", mutation_scale=18, color=C_INK, lw=1.6, zorder=6))
    bx.text(0.4, 0.3, "time to arrive and\ndistance travelled\ngive the speed", ha="left", va="bottom", fontsize=8.8)
    bx.set_title("Dye tracer test (map view)", fontsize=10.5)
    # (c) GRACE schematic
    cx = fig.add_subplot(gs[1, 1])
    cx.set_xlim(0, 10)
    cx.set_ylim(0, 8)
    cx.set_aspect("equal")
    cx.axis("off")
    t = np.linspace(math.radians(35), math.radians(145), 80)
    cx.fill_between(5 + 9 * np.cos(t), -4.2 + 9 * np.sin(t), -10, color=C_ROCK_LIGHT, zorder=1)
    cx.plot(5 + 9 * np.cos(t), -4.2 + 9 * np.sin(t), color=C_ROCK, lw=1.5)
    cx.add_patch(Ellipse((5, 4.2), 2.9, 0.75, fc=C_WATER_LIGHT, ec=C_WATER, zorder=3))
    cx.text(5, 3.55, "aquifer holding\nmore or less water", ha="center", va="top", fontsize=8.8)
    t2 = np.linspace(math.radians(40), math.radians(140), 80)
    cx.plot(5 + 10.4 * np.cos(t2), -4.2 + 10.4 * np.sin(t2), color="#666666", lw=1, ls=(0, (2, 3)))
    for ang in (74, 98):
        px = 5 + 10.4 * math.cos(math.radians(ang))
        py = -4.2 + 10.4 * math.sin(math.radians(ang))
        cx.scatter([px], [py], marker="s", s=70, color=C_RED, edgecolor=C_INK, zorder=6)
    cx.annotate("", (5 + 10.4 * math.cos(math.radians(98)), -4.2 + 10.4 * math.sin(math.radians(98))),
                (5 + 10.4 * math.cos(math.radians(74)), -4.2 + 10.4 * math.sin(math.radians(74))), arrowprops=dict(arrowstyle="<->", color=C_INK, lw=1.3))
    cx.text(5, 0.2, "two satellites: a change in gravity\nchanges the gap between them", ha="center", va="bottom", fontsize=9, weight="bold")
    cx.text(5, 7.5, "satellites", ha="center", fontsize=9)
    cx.set_title("GRACE satellites (side view, not to scale)", fontsize=10.5)
    figs.save(fig, "monitoring", alt="Three teaching sketches: an observation well pipe in an aquifer with the water table and depth to water labelled, a map-view dye tracer test with dye put in at one well and detected at another, and two satellites orbiting above an aquifer to show how GRACE senses gravity changes.",
              label="Ways to monitor groundwater", note="Wells, tracers and satellites answer different questions: how high, how fast and how much, at local to continental scales.",
              generator="fw_course.lessons.water_table_maps_monitoring._fig_monitoring")


# ----------------------------------------------------------------------------- build
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The first drawing is a water-table map made from nine wells; the second sketches three ways of monitoring groundwater.")
    _fig_map(ctx.figs)
    _fig_monitoring(ctx.figs)

    # worked example from the map: wells A and F (3-4-5 triangle, 5.0 km apart)
    (xa, ya, ha), (xf, yf, hf) = WELLS["A"], WELLS["F"]
    L_km = math.hypot(xa - xf, ya - yf)
    L_m = L_km * 1000
    i_ = D.hydraulic_gradient(ha, hf, L_m)
    i_per_km = D.hydraulic_gradient(ha, hf, L_km)
    pos = contour_position(ha, hf, L_km, 90)
    bearing_AF = (math.degrees(math.atan2(xf - xa, yf - ya)) + 360) % 360
    if abs(L_km - 5.0) > 1e-9:
        raise Refuse("A-F should be 5 km apart")
    ex.facts = {"head_A": ha, "head_F": hf, "distance_km": L_km, "gradient": round(i_, 6), "gradient_m_per_km": round(i_per_km, 4),
                "contour90_from_A_km": round(pos, 4)}
    ex.worked_examples.append(worked_example(
        "Gradient and a contour from two wells",
        f"On the map, well A has a hydraulic head of {ha} m and well F has a head of {hf} m. The two wells are {fnum(L_km, 1)} km apart in a straight line "
        f"(A is {abs(xa - xf):.0f} km west and {abs(ya - yf):.0f} km north of F). Find the hydraulic gradient from A to F, and say where the 90 m water-table contour crosses the straight line from A to F.",
        [f"Hydraulic gradient is the difference in hydraulic head divided by the straight-line horizontal distance, using head (water-level elevation), not pressure. The head difference is {ha} m - {hf} m = {ha - hf} m.",
         f"Put the distance in the same units as the head: {fnum(L_km, 1)} km = {fnum(L_m)} m. Gradient = {ha - hf} m / {fnum(L_m)} m = {fnum(i_, 4)}, which is {fnum(i_per_km, 1)} m of head lost per kilometre.",
         f"Groundwater flows from high head to low head, so water moves from A toward F, to the south-east on this map.",
         f"To place the 90 m contour, assume head falls evenly along the line: A is {ha - 90} m above 90 m out of a total drop of {ha - hf} m, so the contour is {ha - 90}/{ha - hf} of the way from A: {ha - 90}/{ha - hf} x {fnum(L_km, 1)} km = {fnum(pos, 2)} km from A.",
         "Every point on that 90 m contour has the same head, and the flow lines cross it at right angles."],
        cite_terms=["water table", "hydraulic gradient", "hydraulic head", "groundwater flow"],
        computed={"kind": "hydraulic_gradient", "inputs": {"h_high": ha, "h_low": hf, "distance": L_m}, "answer": i_}))

    cp = ex.checkpoints
    # 1: gradient
    h1, h2, L1 = 52.0, 46.0, 1200.0
    a1 = D.hydraulic_gradient(h1, h2, L1)
    cp.append(numeric_choices(
        f"{SLUG}-calc-1", "Hydraulic gradient",
        f"The water-table elevation (hydraulic head) is {h1:.0f} m in well X and {h2:.0f} m in well Y, measured from the same datum. The wells are {fnum(L1)} m apart in a straight line. "
        "Hydraulic gradient = (difference in head) / (horizontal distance). What is the hydraulic gradient from X to Y?",
        a1, [((h1 - h2) / (L1 / 1000), "Divided metres of head by kilometres of distance, so the unit does not match; both lengths must be in metres to give a plain ratio."),
             (L1 / (h1 - h2), "Inverted the ratio: head difference goes on top and distance on the bottom."),
             ((h1 - h2) / h1, "Divided the head difference by the head in X; the divisor is the distance between the wells.")],
        lambda v: f"{v:.3f}" if v < 1 else f"{v:.0f}", f"The head drops {h1:.0f} - {h2:.0f} = {h1 - h2:.0f} m over {fnum(L1)} m, so the gradient is {h1 - h2:.0f} / {fnum(L1)} = {a1:.3f}.",
        "application", rng, computed={"kind": "hydraulic_gradient", "inputs": {"h_high": h1, "h_low": h2, "distance": L1}, "answer": a1},
        cite_terms=["hydraulic gradient", "hydraulic head", "water table"]))

    # 2: flow direction from four wells
    hN, hS, hE, hW = 84, 80, 80, 84
    b2 = flow_bearing(hN, hS, hE, hW)
    name2 = BEARING_NAME[int(round(b2))]
    if name2 != "south-east":
        raise Refuse("calc-2 bearing changed")
    cp.append(numeric_choices(
        f"{SLUG}-calc-2", "Which way does it flow?",
        f"Four wells are the same distance from a point: one to the north, one south, one east and one west. Their water-table elevations are north {hN} m, south {hS} m, east {hE} m and west {hW} m. "
        "Wells with the same water-table elevation lie on the same contour line. Groundwater flows from high head to low head, at right angles to the water-table contours. Toward which compass direction does groundwater flow at the point?",
        b2, [((b2 + 180) % 360, "Pointed the arrow UP the head gradient (toward the highest head) instead of down it."),
             (45.0, "Chose north-east, which runs ALONG the contours (the north and west wells have equal head); flow crosses the contours at right angles."),
             (225.0, "Chose south-west, which also runs ALONG the contours (equal head at the north and west wells) instead of across them.")],
        lambda v: {0: "North", 45: "North-east", 90: "East", 135: "South-east", 180: "South", 225: "South-west", 270: "West", 315: "North-west"}[int(round(v)) % 360],
        f"The highest heads are north and west ({hN} m) and the lowest are south and east ({hS} m), so the contours run south-west to north-east and water flows from the north-west corner toward the south-east.",
        "application", rng, computed={"kind": "wtm_flow_bearing", "inputs": {"h_north": hN, "h_south": hS, "h_east": hE, "h_west": hW}, "answer": b2},
        cite_terms=["water table", "groundwater flow", "contour"]))

    # 3: position of a contour between two wells (straight-line interpolation)
    p_from, p_to, Lp, c = 100, 88, 6.0, 97
    a3 = contour_position(p_from, p_to, Lp, c)
    cp.append(numeric_choices(
        f"{SLUG}-calc-3", "Place the contour",
        f"Well R has a water-table elevation of {p_from} m and well S, {fnum(Lp, 1)} km due east of it, has {p_to} m. Assuming the water table falls at an even rate along the straight line between the wells, "
        f"how far east of well R does the {c} m water-table contour cross that line?",
        a3, [(Lp - a3, "Measured from the wrong well: the distance from S to the contour, not from R."),
             (Lp / 2, "Put the contour halfway between the wells; the 97 m contour is not at the midpoint of a 100 m to 88 m drop."),
             ((p_from - c) / Lp, "Divided the head difference by the distance, which gives a gradient, not a position.")],
        lambda v: f"{fnum(v, 2)} km", f"The head falls {p_from - p_to} m over {Lp:.0f} km. The contour is {p_from - c} m below R, which is {p_from - c}/{p_from - p_to} of the way: {(p_from - c)}/{p_from - p_to} x {Lp:.0f} = {a3:.2f} km.",
        "application", rng, computed={"kind": "wtm_contour_position", "inputs": {"h_from": p_from, "h_to": p_to, "distance": Lp, "contour": c}, "answer": a3},
        cite_terms=["water table", "contour", "hydraulic head"]))

    # 4: tracer velocity
    dist4, days4 = 480.0, 12.0
    a4 = tracer_velocity(dist4, days4)
    cp.append(numeric_choices(
        f"{SLUG}-calc-4", "Dye tracer speed",
        f"A harmless dye is put into one well. It is first detected {fnum(dist4)} m away in a down-gradient well after {days4:.0f} days. "
        "Taking the straight-line distance and the time to first detection, what is the average groundwater speed in metres per day?",
        a4, [(days4 / dist4, "Divided time by distance; speed is distance divided by time."),
             (dist4 * days4, "Multiplied distance by time; that is not a speed."),
             (dist4 / (days4 * 24), "Converted the days to hours but still reported the answer as metres per day.")],
        lambda v: f"{v:.2f}".rstrip("0").rstrip(".") + " m per day", f"Speed = distance / time = {fnum(dist4)} m / {days4:.0f} days = {a4:.0f} m per day.",
        "application", rng, computed={"kind": "wtm_tracer_velocity", "inputs": {"distance": dist4, "days": days4}, "answer": a4},
        cite_terms=["tracer", "groundwater", "monitoring"]))

    # 5: vocabulary
    idx = {r["term"]: i for i, r in enumerate(TERMS)}
    cp.append(match_item(f"{SLUG}-calc-5", "Name the method", TERMS, idx["Observation well"], rng, level="recall",
                         lead="Which term matches this description?", cite_terms=["observation well", "groundwater monitoring"]))

    # 6: how GRACE sees groundwater
    cp.append(checkpoint(
        f"{SLUG}-calc-6", "Seen from space",
        "Over several years a large region pumps far more groundwater than is replaced by rain. Satellites such as the GRACE pair circle Earth and measure small changes in their motion. "
        "How can such satellites detect the loss of groundwater?",
        "Less groundwater means less mass there, so gravity weakens slightly and the satellites' motion changes.",
        [("Their cameras photograph the water table directly through the soil and rock.", "Satellite cameras see the surface only; GRACE does not take pictures of the water table."),
         ("They drop sensors into wells on the ground to read the water level directly.", "GRACE satellites stay in orbit; wells are measured on the ground by observation wells."),
         ("They watch the dye released into aquifers and measure how fast it moves.", "Dye tracing is a ground-based test; GRACE does not track dye.")],
        "GRACE tracks changes in Earth's gravity field from the precise motion of two spacecraft. A region that loses groundwater loses mass, which changes the local gravity pull and so the satellites' motion. This has shown groundwater depletion in places such as India and California.",
        "transfer", rng, computed={"kind": "table:rule", "rule": "grace_senses_mass_change"},
        cite_terms=["GRACE", "groundwater", "gravity", "remote sensing"]))

    # 7: choose the method for a local question
    cp.append(checkpoint(
        f"{SLUG}-calc-7", "Pick the method",
        "A town wants to know whether a leak from a landfill could reach its water-supply well 800 m away, and roughly how long the water would take to travel there. "
        "Which method is the best fit for this local question?",
        "A dye tracer test, in which dye is released near the landfill and timed at the town well.",
        [("GRACE satellite data, which map changes in total water storage over regions hundreds of kilometres across.", "True of GRACE, but that is far too coarse for one landfill and one well 800 m apart."),
         ("A single observation well at the landfill, which records the water level at that one spot over time.", "True of an observation well, but one well does not show where water travels or how fast."),
         ("A topographic map of the town, which shows the shape and elevation of the land surface.", "True of a topographic map, but a land-surface map does not show the flow of groundwater underground.")],
        "A tracer test follows water along the flow path from source to well and gives a travel time. A water-table map would show direction from well data, but GRACE is too coarse, one observation well cannot show the path, and a topographic map shows only the land surface.",
        "transfer", rng, computed={"kind": "table:rule", "rule": "tracer_for_local_travel_time"},
        cite_terms=["tracer", "monitoring", "groundwater"]))
    return ex
