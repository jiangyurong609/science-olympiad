"""fw-topographic-maps-freshwater: reading rivers, relief and gradient from contour maps.

Scope item 3.k.i (and the divide/relief link to 3.c.i). Facts supported by the lesson sources: USGS "What is a
topographic map?" (contours are lines of equal elevation above a reference such as sea level; they show the height
and shape of land and the steepness of slopes) and Wikipedia "Contour line" (the rule of Vs: sharp-pointed vees are
usually in stream valleys with the channel through the point of the vee and the vee pointing UPSTREAM; the rule of
Os: closed loops are uphill on the inside and the innermost loop is the highest area; hachures point toward a
depression; close contours mean a steep slope and distant contours a shallow one). Map scale conversion and
gradient use derive.map_distance and derive.gradient_per_km.

The map is a synthetic landscape defined by a formula, so every elevation printed on it, and the position of the
points A and B, is computed exactly rather than read by eye.
"""
from __future__ import annotations

import math

import numpy as np
from matplotlib.patches import FancyArrowPatch

from app.services.fw_course import derive as D
from app.services.fw_course.common import (
    C_BROWN, C_INK, C_ORANGE, C_RED, C_ROCK, C_WATER, BuildCtx, LessonExtras, Refuse, _plt,
    checkpoint, fnum, match_item, numeric_choices, worked_example,
)
from app.services.fw_course.derive import derive

SLUG = "fw-topographic-maps-freshwater"

THETA = math.radians(33.0)
ORIGIN = (0.6, 0.8)              # downstream end of the valley axis (km)
INTERVAL = 20


def surface(X, Y):
    """Elevation in metres of the synthetic landscape; X, Y in km. Valley floor: 100 + 12 w + 1.5 w^2."""
    c, s = math.cos(THETA), math.sin(THETA)
    w = (X - ORIGIN[0]) * c + (Y - ORIGIN[1]) * s            # distance up the valley from its downstream end
    u = -(X - ORIGIN[0]) * s + (Y - ORIGIN[1]) * c            # distance across the valley
    um = u - 0.25 * np.sin(1.5 * w)                           # the stream meanders
    z = 100.0 + 12.0 * w + 1.5 * w ** 2 + 70.0 * (np.sqrt(um * um + 0.09) - 0.3)
    z = z + 95.0 * np.exp(-((X - 2.1) ** 2 + (Y - 4.9) ** 2) / (2 * 0.62 ** 2))        # a hill on the north side
    return z


def thalweg(w):
    c, s = math.cos(THETA), math.sin(THETA)
    u = 0.25 * np.sin(1.5 * w)
    return ORIGIN[0] + w * c - u * s, ORIGIN[1] + w * s + u * c


def _floor_elev(w):
    return 100.0 + 12.0 * w + 1.5 * w ** 2


def _w_for(elev):
    """Position up the valley where the stream floor is at `elev` (m)."""
    return (-12.0 + math.sqrt(144.0 + 6.0 * (elev - 100.0))) / 3.0


@derive("tmf_contour_interval")
def contour_interval(index_gap: float, lines_between: int) -> float:
    """Contour interval from two neighbouring index contours and the number of ordinary lines between them."""
    return index_gap / (lines_between + 1)


@derive("tmf_interpolate")
def interpolate(z_low: float, z_high: float, fraction_from_low: float) -> float:
    """Elevation of a point that lies `fraction_from_low` of the way from the lower to the higher contour."""
    return z_low + fraction_from_low * (z_high - z_low)


@derive("tmf_steepness_ratio")
def steepness_ratio(interval: float, cm_close: float, cm_wide: float) -> float:
    """How many times steeper the slope where the contours are `cm_close` apart is than where they are `cm_wide` apart."""
    return (interval / cm_close) / (interval / cm_wide)


# ----------------------------------------------------------------------------- figures
def _grid(n=260):
    xs = np.linspace(0, 8, n)
    ys = np.linspace(0, 6, int(n * 0.75))
    X, Y = np.meshgrid(xs, ys)
    return X, Y, surface(X, Y)


def _base_map(ax, X, Y, Z, label_idx=True):
    levels = np.arange(100, 700, INTERVAL)
    ax.contour(X, Y, Z, levels=levels, colors=[C_BROWN], linewidths=0.8, zorder=2)
    cs = ax.contour(X, Y, Z, levels=np.arange(100, 700, 100), colors=[C_BROWN], linewidths=1.7, zorder=3)
    if label_idx:
        ax.clabel(cs, fmt="%d m", fontsize=8.5, inline=True, inline_spacing=4)
    w = np.linspace(0, 10.2, 300)
    sx, sy = thalweg(w)
    keep = (sx > 0) & (sx < 8) & (sy > 0) & (sy < 6)
    ax.plot(sx[keep], sy[keep], color=C_WATER, lw=2.6, zorder=4, solid_capstyle="round")
    ax.set_xlim(0, 8)
    ax.set_ylim(0, 6)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(True)
    return sx[keep], sy[keep]


def _fig_features(figs):
    fig, ax = figs.new(8, 6)
    X, Y, Z = _grid()
    sx, sy = _base_map(ax, X, Y, Z)
    box = dict(boxstyle="round,pad=0.25", fc="white", ec=C_INK, lw=0.9)

    def callout(txt, xy, xytext, **kw):
        ax.annotate(txt, xy, xytext, fontsize=9.3, weight="bold", arrowprops=dict(arrowstyle="-|>", color=C_INK, lw=1.3),
                    bbox=box, zorder=9, **kw)

    wv = 4.3
    vx, vy = thalweg(wv)
    callout("V-shaped contours\npoint UPSTREAM", (vx, vy), (4.9, 0.7))
    callout("Contours close together:\nsteep slope", (7.0, 3.1), (4.6, 5.3))
    callout("Contours far apart:\ngentle slope", (1.8, 0.95), (2.7, 0.35))
    callout("Closed loops: hill,\ninnermost is highest", (2.0, 4.8), (0.15, 3.5))
    k0, k1 = 25, 70
    ax.add_patch(FancyArrowPatch((sx[k1], sy[k1]), (sx[k0], sy[k0]), arrowstyle="-|>", mutation_scale=20, color="#0b4f8a", lw=0, zorder=9))
    ax.text(sx[k1] + 0.1, sy[k1] - 0.55, "Stream flows\ndownhill", fontsize=9.3, weight="bold", color="#0b4f8a", zorder=9,
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9))
    ax.set_title("Reading a contour map of a river valley")
    ax.set_xlabel("Contour interval 20 m. Heavier contours are every 100 m. Blue line: the stream.", fontsize=9.3)
    figs.save(fig, "features", alt="Contour map of a stream valley with callouts showing V-shaped contours pointing upstream, closely spaced contours for steep ground, widely spaced contours for gentle ground, closed loops for a hill, and an arrow for the direction the stream flows.",
              label="Features of a contour map", note="Contours bend upstream where they cross a valley, bunch together on steep ground and spread out on gentle ground.",
              generator="fw_course.lessons.topographic_maps_freshwater._fig_features")


def _fig_points(figs, A, B, zA, zB, dist_km):
    fig, ax = figs.new(8, 6)
    X, Y, Z = _grid()
    _base_map(ax, X, Y, Z)
    ax.plot([A[0], B[0]], [A[1], B[1]], color=C_RED, lw=2.0, ls=(0, (5, 3)), zorder=6)
    for P, name, zz, dx, dy in ((A, "A", zA, 0.25, 0.3), (B, "B", zB, -1.55, -0.55)):
        ax.scatter([P[0]], [P[1]], s=70, color=C_ORANGE, edgecolor=C_INK, zorder=8)
        ax.text(P[0] + dx, P[1] + dy, f"{name}  {zz:.0f} m", fontsize=10.5, weight="bold", zorder=9,
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=C_INK))
    ax.plot([0.35, 2.35], [0.3, 0.3], color=C_INK, lw=3, zorder=8)
    ax.text(1.35, 0.52, "2 km on the ground", ha="center", fontsize=9, weight="bold", zorder=9,
            bbox=dict(fc="white", ec="none", pad=0.4, alpha=0.9))
    ax.set_title("Two points on a 1:62,500 topographic map")
    ax.set_xlabel("Contour interval 20 m. Heavier contours are every 100 m. A and B lie exactly on contour lines.", fontsize=9.3)
    figs.save(fig, "points", alt="Contour map with a blue stream, two orange points A and B joined by a dashed red straight line, each labelled with its elevation, plus a 2 kilometre scale bar and a heavier contour line every 100 metres.",
              label="Points A and B on a map", note="Both points sit on contour lines, so their elevations are exact and the dashed line is the straight path between them.",
              generator="fw_course.lessons.topographic_maps_freshwater._fig_points")


# ----------------------------------------------------------------------------- build
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The first map labels the features to look for; the second marks two points whose elevations and distance you can work with.")
    _fig_features(ctx.figs)

    # points A and B: on the stream where it crosses the 280 m and 180 m contours (exact, from the formula)
    zA, zB = 300, 200
    wA, wB = _w_for(zA), _w_for(zB)
    A = tuple(float(v) for v in thalweg(wA))
    B = tuple(float(v) for v in thalweg(wB))
    zA_s, zB_s = float(surface(np.array(A[0]), np.array(A[1]))), float(surface(np.array(B[0]), np.array(B[1])))
    if abs(zA_s - zA) > 1.5 or abs(zB_s - zB) > 1.5:
        raise Refuse(f"A/B are off their contours: {zA_s:.2f} {zB_s:.2f}")
    d_km = math.hypot(A[0] - B[0], A[1] - B[1])
    scale = 62500
    cm = round(d_km * 100000.0 / scale, 1)               # what a student would measure with a ruler
    ground = D.map_distance(cm, scale)
    grad = D.gradient_per_km(zA, zB, ground)
    _fig_points(ctx.figs, A, B, zA, zB, d_km)
    # flow direction: from A (280 m) down to B (180 m): which way is the stream going on the map?
    flow_dir = "south-west"          # THETA 33 deg: downstream is toward the south-west
    ex.facts = {"zA": zA, "zB": zB, "map_cm": cm, "scale": scale, "ground_km": round(ground, 4), "gradient_m_per_km": round(grad, 4)}

    ex.worked_examples.append(worked_example(
        "Gradient between two points on a map",
        f"On a 1:{fnum(scale)} topographic map, point A is on the {zA} m contour and point B is on the {zB} m contour. A ruler measures {cm:.1f} cm from A in a straight line to B. "
        "What is the straight-line ground distance between them, and what is the gradient from A to B in metres per kilometre?",
        [f"A scale of 1:{fnum(scale)} means 1 cm on the map is {fnum(scale)} cm on the ground, which is {fnum(scale / 100000, 3)} km.",
         f"Convert the measured distance: {cm:.1f} cm x {fnum(scale / 100000, 3)} km per cm = {fnum(ground, 3)} km.",
         f"Find the drop in elevation: {zA} m - {zB} m = {zA - zB} m.",
         f"Gradient = drop / distance = {zA - zB} m / {fnum(ground, 3)} km = {fnum(grad, 1)} m per km.",
         "A stream always flows downhill, so water at A moves toward B: the V-shaped contours around the stream point back up the valley toward A, the higher end."],
        cite_terms=["contour line", "topographic map", "map scale", "gradient"],
        computed={"kind": "gradient_per_km", "inputs": {"elev_a": zA, "elev_b": zB, "distance_km": ground}, "answer": grad}))

    cp = ex.checkpoints
    # 1: contour interval from index contours
    gap, between = 100, 4
    a1 = contour_interval(gap, between)
    cp.append(numeric_choices(
        f"{SLUG}-calc-1", "Find the contour interval",
        f"On a topographic map the heavier index contours are labelled 400 m and 500 m. Counting the lines between them, there are {between} thinner contour lines "
        "between the 400 m and 500 m lines. What is the contour interval?",
        a1, [(gap / between, f"Divided by the {between} thin lines; but {between} lines make {between + 1} gaps, and the interval is the elevation change per gap."),
             (gap / (between + 2), "Counted the two index lines as extra thin lines; they are the ends of the 100 m span, not extra gaps."),
             (gap * 1.0, "Gave the whole difference between the index contours; the interval is the change from one contour line to the next.")],
        lambda v: f"{v:.0f} m" if abs(v - round(v)) < 1e-9 else f"{v:.2f} m",
        f"{between} thin lines split the 100 m between the index contours into {between + 1} equal steps, so the interval is {gap} / {between + 1} = {a1:.0f} m.",
        "application", rng, computed={"kind": "tmf_contour_interval", "inputs": {"index_gap": gap, "lines_between": between}, "answer": a1},
        cite_terms=["contour line", "contour interval", "topographic map"]))

    # 2: gradient with map scale
    zP, zQ, cmPQ, sc = 240, 160, 6.4, 25000
    gnd = D.map_distance(cmPQ, sc)
    a2 = D.gradient_per_km(zP, zQ, gnd)
    cp.append(numeric_choices(
        f"{SLUG}-calc-2", "Gradient from a map",
        f"Point P is on the {zP} m contour and point Q is on the {zQ} m contour of a 1:{fnum(sc)} map. They are {cmPQ} cm apart on the map. "
        "Gradient = (difference in elevation) / (ground distance between the points), in metres per kilometre. What is the gradient from P to Q?",
        a2, [((zP - zQ) / cmPQ, "Divided by the distance in map centimetres; the distance must first be converted to ground kilometres using the scale."),
             ((zP - zQ) / (cmPQ * sc / 10000), "Used 10,000 instead of 100,000 cm per km, so the ground distance came out ten times too long."),
             (zP / gnd, "Used the elevation of P by itself instead of the DIFFERENCE between the two elevations.")],
        lambda v: f"{fnum(v, 1)} m per km", f"1 cm = {sc / 100000:.2f} km, so {cmPQ} cm = {gnd:.2f} km. Gradient = ({zP} - {zQ}) / {gnd:.2f} = {a2:.1f} m per km.",
        "application", rng, computed={"kind": "gradient_per_km", "inputs": {"elev_a": zP, "elev_b": zQ, "distance_km": gnd}, "answer": a2},
        cite_terms=["map scale", "gradient", "contour line"]))

    # 3: flow direction from the V rule (table)
    cp.append(checkpoint(
        f"{SLUG}-calc-3", "Which way does it flow?",
        "On a topographic map a stream valley shows V-shaped contour lines. The points of the V shapes all aim toward the north-east, and the elevation labels on the V's increase toward the north-east. "
        "In which direction does the stream flow?",
        "Toward the south-west, because the Vs point upstream.",
        [("Toward the north-east, because the Vs point the way the water goes.", "Reversed the rule: the points of the Vs aim UPSTREAM, so the water flows away from them."),
         ("Toward the north-west, because streams run across contour lines at an angle.", "A stream runs straight down the valley axis through the points of the Vs; it does not cross them sideways."),
         ("Toward the south-east, because it is perpendicular to the Vs.", "The stream runs along the valley through the tip of each V, not at right angles to the axis of the Vs.")],
        "The rule of Vs: sharp-pointed Vs lie in stream valleys, the channel runs through the point of each V, and the Vs point upstream. Upstream is north-east, so the stream flows south-west.",
        "application", rng, computed={"kind": "table:rule", "rule": "v_points_upstream"},
        cite_terms=["contour line", "V-shaped", "upstream"]))

    # 4: interpolate an elevation between two contours
    zl, zh, frac = 300, 320, 0.25
    a4 = interpolate(zl, zh, frac)
    cp.append(numeric_choices(
        f"{SLUG}-calc-4", "Between two contours",
        f"A point lies on a straight line between the {zl} m contour and the {zh} m contour, one quarter of the way from the {zl} m line to the {zh} m line. "
        "Assuming the slope is even, what is the elevation of the point?",
        a4, [(interpolate(zl, zh, 1 - frac), "Measured the quarter from the HIGHER contour instead of the lower one."),
             (interpolate(zl, zh, 0.5), "Took the midpoint; one quarter is not halfway."),
             (zl + frac * 100, "Used 100 m as the gap between the contours; the gap here is the 20 m between the two lines.")],
        lambda v: f"{fnum(v, 0)} m", f"The two contours are {zh - zl} m apart. One quarter of {zh - zl} m is {frac * (zh - zl):.0f} m, so the point is {zl} + {frac * (zh - zl):.0f} = {a4:.0f} m.",
        "application", rng, computed={"kind": "tmf_interpolate", "inputs": {"z_low": zl, "z_high": zh, "fraction_from_low": frac}, "answer": a4},
        cite_terms=["contour line", "contour interval"]))

    # 5: steepness ratio from contour spacing
    interval5, cm_close, cm_wide = 20, 0.5, 2.0
    a5 = steepness_ratio(interval5, cm_close, cm_wide)
    cp.append(numeric_choices(
        f"{SLUG}-calc-5", "Compare two slopes",
        f"On the same map (contour interval {interval5} m), two neighbouring contours are {cm_close} cm apart on the map along slope S1 and {cm_wide} cm apart along slope S2. "
        "Both gaps drop the land by one contour interval. How many times steeper is S1 than S2?",
        a5, [(cm_close / cm_wide, "Inverted the comparison: the slope with the closer contours is the steeper one, so it is the larger number."),
             ((cm_wide / cm_close) ** 2, "Squared the ratio; steepness changes in direct proportion to the spacing, not its square."),
             (cm_wide - cm_close, "Subtracted the spacings in cm; steepness is compared by dividing, not subtracting.")],
        lambda v: f"{v:.2f}".rstrip("0").rstrip(".") + (" times" if v != 1 else " time"), f"The same {interval5} m drop happens over {cm_close} cm on S1 and {cm_wide} cm on S2, so S1's gradient is {cm_wide / cm_close:.0f} times larger.",
        "application", rng, computed={"kind": "tmf_steepness_ratio", "inputs": {"interval": interval5, "cm_close": cm_close, "cm_wide": cm_wide}, "answer": a5},
        cite_terms=["contour line", "steep", "gradient"]))

    return ex
