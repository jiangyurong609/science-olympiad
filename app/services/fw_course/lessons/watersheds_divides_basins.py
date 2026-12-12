"""fw-watersheds-divides-basins: watersheds, drainage divides, basin area, relief, relief ratio, shape.

Scope item 3.c.i. Facts supported by the lesson sources: USGS "Watersheds and Drainage Basins" (a watershed is all
the land that drains to one outflow point; ridges and hills that separate two watersheds are the drainage
divide; larger watersheds contain smaller ones; "watershed", "drainage basin" and "catchment" are used
interchangeably) and Wikipedia "Drainage basin" (finding a drainage boundary is watershed delineation) and
"Drainage density" (rugged, high-relief basins drain more densely). Basin relief and relief ratio are defined
here by the pinned conventions in derive.py. The map is a synthetic terrain; its basin is found by routing water
downhill over the grid, so the divide follows the ridges of the contours exactly.
"""
from __future__ import annotations

import math

import numpy as np
from matplotlib.patches import FancyArrowPatch, Polygon

from app.services.fw_course import derive as D
from app.services.fw_course.common import (
    C_BROWN, C_GREEN, C_INK, C_ORANGE, C_RED, C_ROCK, C_ROCK_LIGHT, C_WATER, C_WATER_LIGHT,
    BuildCtx, LessonExtras, _plt, Refuse, checkpoint, fnum, match_item, numeric_choices, worked_example,
)

SLUG = "fw-watersheds-divides-basins"

TERMS = [
    {"term": "Drainage divide", "group": "boundary",
     "desc": "The ridge or high ground that separates one watershed from the next."},
    {"term": "Watershed", "group": "area",
     "desc": "All of the land that drains to one chosen outflow point."},
    {"term": "Outlet", "group": "point",
     "desc": "The single point where the water of a basin leaves it, usually the lowest point on its boundary."},
    {"term": "Basin relief", "group": "measure",
     "desc": "The elevation of the highest point in the basin minus the elevation of its outlet."},
    {"term": "Relief ratio", "group": "measure",
     "desc": "Basin relief divided by basin length, a measure of how steeply the basin falls from head to outlet."},
    {"term": "Tributary", "group": "stream",
     "desc": "A smaller stream that flows into a larger stream or river."},
    {"term": "Basin area", "group": "measure",
     "desc": "The size of the land surface enclosed by the divide, measured in square kilometres."},
]


# ----------------------------------------------------------------------------- synthetic terrain
def _surface(X, Y):
    """Hand-tuned synthetic landscape (metres): parallel V-shaped valleys draining south between ridges,
    closed on the north by a rim near y = 9 km whose position varies with the valley-fixed coordinate u."""
    u = X - 0.6 * np.sin(Y / 2.0) - 0.3 * np.sin(Y / 0.9 + 1.0)
    yr = 9.2 + 0.7 * np.sin(u * 1.1 + 0.4)
    yeff = 10.5 - np.sqrt((Y - yr) ** 2 + 0.25)
    return 200.0 + 22.0 * yeff + 34.0 * (1 - np.cos(2 * math.pi * u / 6.0)) + 30.0 * (np.sqrt(u * u + 0.05) - 0.22)


def _terrain(n: int = 100, size: float = 12.0):
    cell = size / n
    xs = (np.arange(n) + 0.5) * cell
    X, Y = np.meshgrid(xs, xs)          # row 0 is the SOUTH edge (y small)
    return xs, X, Y, _surface(X, Y), cell


def _descend(X0, Y0, target, radius=0.3, step=0.04, iters=900, h=0.02):
    """Follow the steepest-descent path from every start point; True where it passes within `radius` of target."""
    x, y = X0.copy(), Y0.copy()
    hit = np.zeros(x.shape, bool)
    visited = []
    for _ in range(iters):
        gx = (_surface(x + h, y) - _surface(x - h, y)) / (2 * h)
        gy = (_surface(x, y + h) - _surface(x, y - h)) / (2 * h)
        g = np.hypot(gx, gy) + 1e-9
        x = np.clip(x - step * gx / g, 0, 12)
        y = np.clip(y - step * gy / g, 0, 12)
        hit |= np.hypot(x - target[0], y - target[1]) <= radius
        visited.append((x.copy(), y.copy()))
    return hit, visited


def _stream_lines(acc, n, mask, xs):
    """Channel polylines: steepest-descent paths from well-spread seeds (inside the basin and outside),
    drawn after the first kilometre, and stopped where they join a channel already drawn."""
    ii, jj = np.where(mask)
    cand = [(xs[j], xs[i]) for i, j in zip(ii, jj)]
    seeds = []
    for _ in range(9):          # greedy farthest-point sampling inside the basin
        if not seeds:
            seeds.append(max(cand, key=lambda c: c[1]))
        else:
            seeds.append(max(cand, key=lambda c: min(math.hypot(c[0] - s[0], c[1] - s[1]) for s in seeds)))
    out = [(x, y) for x in np.arange(1.2, 12, 2.6) for y in np.arange(1.0, 12, 2.6)
           if not mask[int(y / (12 / n)), int(x / (12 / n))]]
    pts_all = np.array(seeds + out)
    _, vis = _descend(pts_all[:, 0], pts_all[:, 1], (-9, -9), iters=600)
    px = np.array([v[0] for v in vis])
    py = np.array([v[1] for v in vis])
    cs = 12 / n
    drawn = set()
    lines = []
    for k in range(px.shape[1]):
        xs_, ys_ = px[:, k], py[:, k]
        travelled = np.concatenate([[0], np.cumsum(np.hypot(np.diff(xs_), np.diff(ys_)))])
        start = int(np.argmax(travelled >= 1.0))
        pts, own = [], set()
        for t in range(start, len(xs_)):
            if xs_[t] <= 0.05 or xs_[t] >= 11.95 or ys_[t] <= 0.05 or ys_[t] >= 11.95:
                break
            ci, cj = int(ys_[t] / cs), int(xs_[t] / cs)
            key = (ci, cj)
            if key in drawn and key not in own:
                pts.append((xs_[t], ys_[t]))
                break
            own.add(key)
            pts.append((xs_[t], ys_[t]))
        drawn |= own
        if len(pts) > 6:
            lines.append((np.array(pts), float(acc[int(pts[-1][1] / cs), int(pts[-1][0] / cs)])))
    return lines


def _scenario():
    xs, X, Y, z, cell = _terrain(100)
    n = len(xs)
    # the outlet: where the steepest-descent path from a seed on the middle valley first reaches y = 3.2 km
    _, vis = _descend(np.array([6.2]), np.array([6.5]), (0.0, 0.0), iters=400)
    px = np.array([v[0][0] for v in vis])
    py = np.array([v[1][0] for v in vis])
    k = int(np.argmax(py <= 3.2))
    ox, oy = float(px[k]), float(py[k])
    hit, visited = _descend(X, Y, (ox, oy))
    mask = hit.copy()
    ii, jj = np.where(mask)
    if not (ii.min() >= 3 and jj.min() >= 3 and ii.max() <= n - 4 and jj.max() <= n - 4):
        raise Refuse("the basin touches the map edge")
    acc = np.zeros((n, n), int)
    for vx, vy in visited[::3]:
        inside = (vx > 0.05) & (vx < 11.95) & (vy > 0.05) & (vy < 11.95)
        vx, vy = vx[inside], vy[inside]
        ci = np.clip((vy / (12 / n)).astype(int), 0, n - 1)
        cj = np.clip((vx / (12 / n)).astype(int), 0, n - 1)
        flat = np.unique(ci * n + cj)
        acc.ravel()[flat] += 1
    oi, oj = int(oy / cell), int(ox / cell)
    # shift so the outlet sits at a round 300 m
    z = z + (300.0 - z[oi, oj])
    area = mask.sum() * cell * cell
    zmax_cell = np.unravel_index(np.argmax(np.where(mask, z, -1e9)), z.shape)
    ox, oy = xs[oj], xs[oi]
    farthest = max(math.hypot(xs[j] - ox, xs[i] - oy) for i in range(n) for j in range(n) if mask[i, j])
    lines = _stream_lines(acc, n, mask, xs)
    return dict(lines=lines, xs=xs, X=X, Y=Y, z=z, cell=cell, mask=mask, outlet=(oi, oj), ox=ox, oy=oy, acc=acc,
                area=area, zmax=float(z[zmax_cell]), zmax_xy=(xs[zmax_cell[1]], xs[zmax_cell[0]]),
                length=farthest)


# ----------------------------------------------------------------------------- figures
def _schematic(figs):
    """Teaching diagram: plan view of a basin with its divide, plus a profile for relief."""
    plt = _plt()
    fig, (ax, bx) = plt.subplots(2, 1, figsize=(8, 6), gridspec_kw={"height_ratios": [3.1, 1.5]})
    t = np.linspace(0, 2 * math.pi, 200)
    # neighbouring basins (grey) and ours
    ours = np.array([(5.0, 0.6), (7.2, 1.6), (8.6, 3.4), (8.3, 5.6), (6.8, 7.1), (4.6, 7.5), (2.6, 6.6),
                     (1.6, 4.6), (2.2, 2.6), (3.6, 1.2), (5.0, 0.6)])
    ax.add_patch(Polygon([(0, 0), (4.6, 0), (3.6, 1.2), (2.2, 2.6), (1.6, 4.6), (2.6, 6.6), (4.6, 7.5), (4, 9), (0, 9)],
                         closed=True, fc=C_ROCK_LIGHT, ec="none", zorder=1))
    ax.add_patch(Polygon([(10, 0), (5.4, 0), (7.2, 1.6), (8.6, 3.4), (8.3, 5.6), (6.8, 7.1), (4.6, 7.5), (5.2, 9), (10, 9)],
                         closed=True, fc=C_ROCK_LIGHT, ec="none", zorder=1))
    ax.add_patch(Polygon(ours[:-1], closed=True, fc="#dcebf7", ec="none", zorder=2))
    ax.plot(ours[:, 0], ours[:, 1], color=C_RED, lw=2.8, ls=(0, (6, 3)), zorder=5)
    # streams
    main = np.array([(4.6, 7.0), (4.4, 5.6), (5.2, 4.4), (4.8, 3.0), (5.2, 1.8), (5.0, 0.6), (5.0, -0.8)])
    ax.plot(main[:, 0], main[:, 1], color=C_WATER, lw=3.4, zorder=4, solid_capstyle="round")
    for pts in ([(2.6, 5.4), (3.6, 5.0), (4.4, 5.6)], [(2.9, 3.4), (4.0, 3.5), (4.8, 3.0)],
                [(7.4, 5.4), (6.2, 5.0), (5.2, 4.4)], [(7.8, 3.0), (6.4, 2.7), (5.2, 1.8)]):
        p = np.array(pts)
        ax.plot(p[:, 0], p[:, 1], color=C_WATER, lw=2.0, zorder=4)
    ax.scatter([5.0], [0.6], s=110, color=C_ORANGE, edgecolor=C_INK, zorder=6)
    ax.annotate("Outlet", (5.0, 0.6), (5.9, -0.55), fontsize=10.5, weight="bold",
                arrowprops=dict(arrowstyle="-", color=C_INK), zorder=7)
    ax.text(6.75, 6.0, "Our\nwatershed", fontsize=10, ha="center", va="center", weight="bold", color="#0b4f8a")
    ax.text(0.3, 8.4, "Next watershed", fontsize=10, color="#444", ha="left")
    ax.text(9.8, 8.4, "Next watershed", fontsize=10, color="#444", ha="right")
    ax.annotate("Drainage divide\n(ridge line)", (8.5, 4.5), (9.1, 5.7), fontsize=10, color=C_RED, weight="bold",
                ha="left", arrowprops=dict(arrowstyle="-|>", color=C_RED), zorder=7)
    ax.annotate("Tributary", (3.3, 5.0), (0.5, 3.2), fontsize=10, color="#0b4f8a", weight="bold",
                arrowprops=dict(arrowstyle="-|>", color="#0b4f8a"), zorder=7)
    ax.annotate("", (5.0, 0.6), (4.6, 7.5), arrowprops=dict(arrowstyle="<->", color=C_INK, lw=1.4,
                                                                      shrinkA=2, shrinkB=2), zorder=3)
    ax.text(7.3, 0.3, "Double arrow = basin length:\nstraight line from the outlet\nto the farthest divide point", fontsize=9, ha="left", va="center")
    ax.set_xlim(0, 11.8)
    ax.set_ylim(-1.0, 9)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Map view of a drainage basin (watershed)")
    # profile along the basin length
    s = np.linspace(0, 1, 100)
    prof = 20 + 55 * s ** 0.8
    bx.fill_between(s, 0, prof, color=C_BROWN, alpha=0.55)
    bx.plot(s, prof, color=C_INK, lw=1.8)
    bx.scatter([0], [prof[0]], s=70, color=C_ORANGE, edgecolor=C_INK, zorder=5)
    bx.scatter([1], [prof[-1]], s=70, color=C_RED, edgecolor=C_INK, zorder=5)
    bx.annotate("", (1.03, prof[-1]), (1.03, prof[0]), arrowprops=dict(arrowstyle="<->", color=C_INK, lw=1.6))
    bx.text(1.05, (prof[0] + prof[-1]) / 2, "basin\nrelief", fontsize=9.5, va="center")
    bx.text(0.0, prof[0] - 14, "outlet\n(lowest)", fontsize=9, ha="center", va="top")
    bx.text(1.0, prof[-1] + 6, "highest point\non the divide", fontsize=9, ha="right")
    bx.set_xlim(-0.08, 1.2)
    bx.set_ylim(-35, 105)
    bx.set_yticks([])
    bx.set_xticks([])
    bx.set_xlabel("Side view along the basin length, outlet on the left")
    for sp in ("left", "bottom"):
        bx.spines[sp].set_visible(False)
    fig.tight_layout()
    figs.save(fig, "anatomy", alt="Labelled diagram: a shaded watershed outlined by a dashed drainage divide, with a main stream, tributaries, the outlet at the bottom, neighbouring watersheds in grey, and a side profile showing basin relief from outlet to highest point.",
              label="Parts of a drainage basin", note="Rain that falls inside the dashed divide drains to the outlet; rain just outside drains to a neighbouring watershed.",
              generator="fw_course.lessons.watersheds_divides_basins._schematic")


def _contour_map(figs, S, area, length):
    fig, ax = figs.new(8, 6)
    X, Y, z, mask = S["X"], S["Y"], S["z"], S["mask"]
    ax.set_facecolor("white")
    sm = mask.astype(float)
    for _ in range(2):
        pad = np.pad(sm, 1, mode="edge")
        sm = sum(pad[1 + a:pad.shape[0] - 1 + a, 1 + b:pad.shape[1] - 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)) / 9.0
    ax.contourf(X, Y, sm, levels=[0.5, 1.5], colors=["#dcebf7"], zorder=1)
    levels = np.arange(220, 1000, 20)
    cs = ax.contour(X, Y, z, levels=levels, colors=[C_BROWN], linewidths=0.8, zorder=2)
    idx = np.arange(200, 1000, 100)
    cs2 = ax.contour(X, Y, z, levels=idx, colors=[C_BROWN], linewidths=1.6, zorder=3)
    ax.clabel(cs2, fmt="%d", fontsize=8.5, inline=True, inline_spacing=3)
    ax.contour(X, Y, sm, levels=[0.5], colors=[C_RED], linewidths=2.8, linestyles=[(0, (5, 2.5))], zorder=5)
    # streams: cells with large accumulation
    for pts, amax in S["lines"]:
        ax.plot(pts[::4, 0], pts[::4, 1], color=C_WATER, lw=1.4 + 1.8 * min(1.0, amax / 110), zorder=4,
                solid_capstyle="round")
    ax.scatter([S["ox"]], [S["oy"]], s=130, color=C_ORANGE, edgecolor=C_INK, zorder=7)
    ax.annotate(f"Outlet\n300 m", (S["ox"], S["oy"]), (S["ox"] + 1.3, S["oy"] - 1.5), fontsize=10, weight="bold",
                arrowprops=dict(arrowstyle="-", color=C_INK), zorder=8,
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=C_INK))
    hx, hy = S["zmax_xy"]
    ax.scatter([hx], [hy], marker="^", s=130, color=C_RED, edgecolor=C_INK, zorder=7)
    ax.annotate(f"Highest point\nin basin: {S['zmax']:.0f} m", (hx, hy), (hx - 3.1, hy + 0.9), fontsize=10, weight="bold",
                arrowprops=dict(arrowstyle="-", color=C_INK), zorder=8,
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=C_INK))
    ax.plot([0.5, 2.5], [0.4, 0.4], color=C_INK, lw=3, zorder=8)
    ax.text(1.5, 0.75, "2 km", ha="center", fontsize=9.5, weight="bold", zorder=8,
            bbox=dict(fc="white", ec="none", pad=0.5))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 12)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(True)
    ax.set_title("Topographic map: the watershed above the outlet", pad=12)
    ax.set_xlabel(f"Contour interval 20 m; every fifth contour is heavier and labelled.\nBlue lines are streams; the dashed red line is the drainage divide.\nMeasured on the outlined basin: area about {area} km\u00b2,\nbasin length (outlet to farthest divide point) {length:.1f} km.", fontsize=9)
    figs.save(fig, "contour-basin", alt="Contour map with a dashed red line marking the drainage divide of one watershed, shaded pale blue, with its outlet at 300 metres, the highest point in the basin, blue dots for streams and a 2 kilometre scale bar.",
              label="A basin delineated on contours", note="The divide crosses contour lines at right angles along ridges and closes at the outlet.",
              generator="fw_course.lessons.watersheds_divides_basins._contour_map")


# ----------------------------------------------------------------------------- build
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="First the parts of a basin in a labelled diagram, then a real contour map with one basin outlined so you can measure it.")
    S = _scenario()
    # the numbers we print on the map: round to values a student could read from contours
    area = int(round(S["area"]))
    zmax = int(round(S["zmax"] / 10.0) * 10)
    S["zmax"] = float(zmax)
    length = round(S["length"] * 2) / 2            # nearest half km
    zout = 300
    relief = D.basin_relief(zmax, zout)
    rr = D.relief_ratio(relief, length)
    ex.facts = {"area_km2": area, "outlet_m": zout, "max_m": zmax, "length_km": length, "relief_m": relief,
                "relief_ratio_m_per_km": round(rr, 2)}
    if not (15 <= area <= 80) or relief < 100:
        raise Refuse(f"unexpected scenario area={area} relief={relief}")
    _schematic(ctx.figs)
    _contour_map(ctx.figs, S, area, length)

    ex.worked_examples.append(worked_example(
        "Measure a basin from its map",
        f"The map shows one watershed outlined by its drainage divide. Its outlet is at {zout} m and the highest point inside the divide is "
        f"{zmax} m (both printed on the map). Measuring the outlined basin gives an area of about {area} km² and a straight-line distance from the outlet to the farthest point on the divide of {fnum(length, 1)} km. "
        "Find the basin relief and the relief ratio.",
        [f"Basin relief is the highest elevation in the basin minus the elevation of the outlet, so use {zmax} m and {zout} m.",
         f"Subtract: relief = {zmax} m - {zout} m = {fnum(relief)} m.",
         f"Relief ratio is relief divided by basin length: {fnum(relief)} m / {fnum(length, 1)} km = {fnum(rr, 2)} m per km, which is about {fnum(rr, 0)} m per km.",
         f"This means that on average the land rises about {fnum(rr, 0)} m for every kilometre you walk from the outlet toward the farthest part of the divide.",
         f"The area of {area} km² tells you how big the catchment is, but it does not change the relief or the relief ratio: size and steepness are separate basin characteristics."],
        cite_terms=["drainage divide", "watershed", "drainage basin", "outlet"],
        computed={"kind": "relief_ratio", "inputs": {"relief": relief, "basin_length": length}, "answer": rr}))

    cp = ex.checkpoints
    # 1 relief from a list of spot elevations (find max and min)
    pts = [("Outlet", 420), ("Hill north of outlet", 760), ("Ridge on east divide", 905), ("Saddle on west divide", 640), ("Peak on south divide", 835)]
    pts_sorted = sorted(pts, key=lambda p: p[1])
    zmin1, zmax1 = pts_sorted[0][1], pts_sorted[-1][1]
    a1 = D.basin_relief(zmax1, zmin1)
    lines = "; ".join(f"{n} {e} m" for n, e in pts)
    cp.append(numeric_choices(
        f"{SLUG}-calc-1", "Find the relief",
        f"A surveyor lists spot elevations for one watershed: {lines}. These five are the only spot elevations in the survey. The outlet is the lowest point, and the highest of the listed points is the highest point in the basin. "
        "Basin relief is the highest point in the basin minus the elevation of the outlet. What is the basin relief?",
        a1, [(pts[-1][1] - pts[0][1], "Used the last point listed instead of the highest: relief needs the HIGHEST elevation, wherever it is in the list."),
             (pts[2][1], "Gave the highest elevation itself: relief is a difference, so the outlet elevation must be subtracted."),
             (sum(p[1] for p in pts) / len(pts) - pts[0][1], "Subtracted the outlet from the AVERAGE elevation: relief uses the highest point, not the mean.")],
        lambda v: f"{fnum(v)} m", f"The highest listed point is {zmax1} m and the outlet is {zmin1} m, so relief = {zmax1} - {zmin1} = {a1} m.",
        "application", rng, computed={"kind": "basin_relief", "inputs": {"max_elev": zmax1, "min_elev": zmin1}, "answer": a1},
        cite_terms=["drainage basin", "relief"]))

    # 2 relief ratio with unit conversion: relief m, length km -> m per km
    r2, L2 = 360, 8
    a2 = D.relief_ratio(r2, L2)
    cp.append(numeric_choices(
        f"{SLUG}-calc-2", "Relief ratio",
        f"A watershed has a basin relief of {r2} m. The straight-line distance from its outlet to the farthest point on its divide (the basin length) is {L2} km. "
        "Relief ratio = basin relief / basin length. What is the relief ratio in metres per kilometre?",
        a2, [(L2 / r2, "Inverted the ratio: relief goes on top and length on the bottom."),
             (r2 * L2, "Multiplied instead of dividing: a ratio compares relief to length."),
             (r2 - L2, "Subtracted the length from the relief: a ratio is a division, and subtracting kilometres from metres mixes units.")],
        lambda v: f"{v:.2f} m per km" if v < 1 else f"{fnum(v)} m per km", f"Relief ratio = {r2} m / {L2} km = {fnum(a2)} m per km.",
        "application", rng, computed={"kind": "relief_ratio", "inputs": {"relief": r2, "basin_length": L2}, "answer": a2},
        cite_terms=["drainage basin", "relief"]))

    # 3 area from grid squares (each square 2 km x 2 km)
    full, half = 17, 6
    side = 2
    a3 = (full + half / 2) * side * side
    cp.append(numeric_choices(
        f"{SLUG}-calc-3", "Area from a grid",
        f"A watershed is outlined on a map ruled in squares that are {side} km on each side. The outline encloses {full} whole squares and {half} half-squares (count each half-square as 0.5). "
        "What is the basin area?",
        a3, [(full + half / 2, "Counted squares but forgot that each square is 4 km² (2 km x 2 km): the count must be multiplied by the area of one square."),
             ((full + half / 2) * side, "Multiplied by the side length (2 km) instead of the square's area (2 km x 2 km = 4 km²)."),
             ((full + half) * side * side, "Counted each half-square as a whole square.")],
        lambda v: f"{fnum(v)} km²", f"Squares = {full} + {half} x 0.5 = {full + half / 2}. Each square is {side} x {side} = {side * side} km², so area = {full + half / 2} x {side * side} = {fnum(a3)} km².",
        "application", rng, computed={"kind": "table:grid_area", "inputs": {"full": full, "half": half, "side_km": side}, "answer": a3},
        cite_terms=["drainage basin", "watershed"]))

    # 4-5 vocabulary from the vetted table
    idx = {r["term"]: i for i, r in enumerate(TERMS)}
    cp.append(match_item(f"{SLUG}-calc-4", "Name the feature", TERMS, idx["Drainage divide"], rng, cite_terms=["drainage divide", "watershed"]))
    cp.append(match_item(f"{SLUG}-calc-5", "Define the measure", TERMS, idx["Relief ratio"], rng, direction="term_to_desc",
                         lead="Which description matches the term", cite_terms=["drainage basin", "relief"]))

    # 6 transfer: which river gets the raindrop
    cp.append(checkpoint(
        f"{SLUG}-calc-6", "Which river?",
        "A long north-south ridge is the drainage divide between the Alder Creek watershed on its west side and the Birch River watershed on its east side. "
        "A raindrop lands on the ground 100 m EAST of the ridge crest and runs downhill without soaking in. Which stream does it reach?",
        "Birch River, because ground east of the divide lies in the Birch River watershed.",
        [("Alder Creek, because the ridge crest is closer to Alder Creek than to the Birch River.", "Distance to a stream does not matter: the divide decides, and the drop is on the Birch side of it."),
         ("Either one with equal chance, because the drop is very near the divide.", "Water that falls on one side of a divide belongs to that side's watershed; being close to the crest does not make it random."),
         ("Neither, because water on a ridge must stay on the ridge.", "Water does not stay put on the ridge: it runs downhill and is received by whichever watershed it fell in.")],
        "A drainage divide separates two watersheds. Water that falls on the east side of the crest belongs to the Birch River watershed, so the drop reaches the Birch River.",
        "transfer", rng, computed={"kind": "table:rule", "rule": "divide_assigns_watershed"},
        cite_terms=["drainage divide", "watershed"]))

    # 7 transfer: shape and response
    cp.append(checkpoint(
        f"{SLUG}-calc-7", "Round or long",
        "Two watersheds have the same area, the same soils and the same land cover. Watershed R is roughly round with its outlet at one edge. Watershed L is long and narrow with its outlet at one end. "
        "The same storm rains evenly on both. Which watershed's flood peak tends to be higher and to arrive sooner, and why?",
        "R, because in a round basin water from different parts tends to arrive together.",
        [("L, because the narrow basin squeezes the water into a smaller area.", "Both basins have the same area; shape changes how long water takes to arrive, not how much land there is."),
         ("L, because the water has farther to travel and so arrives all at once.", "Long, narrow basins tend to spread arrivals out over time, which tends to flatten the peak instead of sharpening it."),
         ("Neither, because only area controls the flood peak.", "Area is only one factor: with the same area, a rounder shape tends to bring water to the outlet closer together in time.")],
        "In a round basin the flow paths from different parts of the basin tend to be more similar in length, so water tends to arrive at the outlet together and the peak tends to be taller and earlier. In a long, narrow basin the arrivals tend to be spread out in time, so the peak tends to be lower and later.",
        "transfer", rng, computed={"kind": "table:rule", "rule": "round_basin_peakier"},
        cite_terms=["drainage basin", "shape"]))
    return ex
