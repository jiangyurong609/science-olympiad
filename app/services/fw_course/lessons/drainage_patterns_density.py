"""fw-drainage-patterns-density: drainage patterns, what they say about rock and structure, drainage density, texture.

Scope item 3.c.iii. Facts supported by the lesson sources: Wikipedia "Drainage system (geomorphology)" (dendritic: a
tree-like network that follows the overriding gradient; parallel: swift straight streams on long uniform slopes or
along faults, with few tributaries; trellis: long streams with short tributaries entering about perpendicular, where
hard and soft formations alternate, characteristic of folded mountains such as the Appalachians; rectangular: rock of
about uniform resistance with two joint sets near 90 degrees, straight segments with right-angle bends; radial:
streams radiate outward from a central high point such as a volcano or dome) and Wikipedia "Drainage density"
(Dd = total channel length / basin area; impermeable ground or exposed bedrock gives more runoff and more frequent
streams; rugged, high-relief basins have a higher density; perennial AND ephemeral channels both count).
Texture here means how closely the channels are spaced: fine texture = high density, coarse = low density. No
numerical texture class limits are used because the lesson sources do not give them.
"""
from __future__ import annotations

import math

import numpy as np

from app.services.fw_course import derive as D
from app.services.fw_course.common import (
    C_BROWN, C_INK, C_ORANGE, C_RED, C_ROCK, C_ROCK_LIGHT, C_WATER, BuildCtx, LessonExtras, Refuse, _plt,
    checkpoint, fnum, match_item, numeric_choices, worked_example,
)
from app.services.fw_course.derive import derive

SLUG = "fw-drainage-patterns-density"

PATTERNS = [
    {"term": "Dendritic", "group": "pattern",
     "desc": "A branching, tree-like network whose tributaries join at acute angles; it forms where the rock is fairly uniform in resistance and the streams simply follow the downhill slope."},
    {"term": "Trellis", "group": "pattern",
     "desc": "Long main streams with short tributaries that join them at about right angles; it forms where hard and soft rock layers alternate, as in folded mountains such as the Appalachians."},
    {"term": "Radial", "group": "pattern",
     "desc": "Streams flow outward in all directions from a central high point such as a volcano or a dome."},
    {"term": "Rectangular", "group": "pattern",
     "desc": "Straight stream segments with right-angle bends, following two sets of joints or faults that meet at about 90 degrees in rock of fairly uniform hardness."},
    {"term": "Parallel", "group": "pattern",
     "desc": "Long, nearly straight streams that run side by side in the same direction with few tributaries, on a long uniform slope or along fault-controlled bands of rock."},
]


@derive("dpd_max_density")
def max_density(length_x: float, area_x: float, length_y: float, area_y: float) -> float:
    """Higher of the two drainage densities (km per km^2)."""
    return max(D.drainage_density(length_x, area_x), D.drainage_density(length_y, area_y))


# ----------------------------------------------------------------------------- stream generators
def _grow(rng, p0, heading, length, step, branch_p, depth, box, out, wobble=0.18, spread=(35, 62)):
    """Grow one stream (and tributaries) as a polyline; stop at the box edge. Appends arrays to `out`."""
    x, y = p0
    h = heading
    pts = [(x, y)]
    travelled = 0.0
    side = 1 if rng.random() < 0.5 else -1
    while travelled < length:
        h += rng.uniform(-wobble, wobble)
        nx, ny = x + step * math.cos(h), y + step * math.sin(h)
        if not (box[0] < nx < box[1] and box[2] < ny < box[3]):
            break
        x, y = nx, ny
        pts.append((x, y))
        travelled += step
        if depth > 0 and rng.random() < branch_p:
            ang = math.radians(rng.uniform(*spread)) * side
            side = -side
            _grow(rng, (x, y), h + ang, length * rng.uniform(0.35, 0.6), step, branch_p, depth - 1, box, out, wobble, spread)
    if len(pts) > 2:
        out.append(np.array(pts))


def _length(lines) -> float:
    return float(sum(np.hypot(np.diff(l[:, 0]), np.diff(l[:, 1])).sum() for l in lines))


def _crossings(lines) -> int:
    """Count strict crossings between different polylines (junctions at a tributary's own start are ignored)."""
    n = 0
    for i in range(len(lines)):
        for j in range(i + 1, len(lines)):
            a, b = lines[i], lines[j]
            p, r = a[:-1][:, None, :], (a[1:] - a[:-1])[:, None, :]
            q, sv = b[:-1][None, :, :], (b[1:] - b[:-1])[None, :, :]
            den = r[..., 0] * sv[..., 1] - r[..., 1] * sv[..., 0]
            qp = q - p
            with np.errstate(divide="ignore", invalid="ignore"):
                t = (qp[..., 0] * sv[..., 1] - qp[..., 1] * sv[..., 0]) / den
                u = (qp[..., 0] * r[..., 1] - qp[..., 1] * r[..., 0]) / den
            hit = (np.abs(den) > 1e-12) & (t > 0) & (t < 1) & (u > 0) & (u < 1)
            if hit.any():
                ti, ui = np.where(hit)
                for x, y in zip(ti, ui):
                    pt = a[x] + t[x, y] * (a[x + 1] - a[x])
                    if min(np.hypot(*(pt - a[0])), np.hypot(*(pt - b[0])), np.hypot(*(pt - a[-1])), np.hypot(*(pt - b[-1]))) > 0.25:
                        n += 1
    return n


def _network(seed_base: str, ctx: BuildCtx, target_km: float, branch_p: float, depth: int, w=4.0, h=5.0, tol=0.35):
    """Deterministically search salted seeds for a dendritic network of the target total length in a w x h km basin."""
    for k in range(1500):
        rng = ctx.rng(f"{seed_base}-{k}")
        out: list = []
        for x0 in (w / 2,):
            _grow(rng, (x0, 0.05), math.pi / 2, 6.0, 0.12, branch_p, depth, (0, w, 0, h), out)
        L = _length(out)
        if abs(L - target_km) <= tol and _crossings(out) == 0:
            return out, L
    raise Refuse(f"no network near {target_km} km for {seed_base}")


# ----------------------------------------------------------------------------- figures
def _tree(ax, rng, p0, heading, length, depth, lw, side=1):
    t = np.linspace(0, 1, 40)
    wig = 0.12 * np.sin(t * 7 + rng.uniform(0, 6)) * length * 0.15
    dx, dy = math.cos(heading), math.sin(heading)
    x = p0[0] + dx * length * t - dy * wig
    y = p0[1] + dy * length * t + dx * wig
    keep = (x > 0.1) & (x < 9.9) & (y > 0.1) & (y < 9.9)
    n = int(np.argmin(keep)) if not keep.all() else len(t)
    if n < 3:
        return
    ax.plot(x[:n], y[:n], color=C_WATER, lw=lw, solid_capstyle="round")
    if depth > 0:
        sd = side
        for f in (0.28, 0.5, 0.72):
            k = int(f * n)
            _tree(ax, rng, (x[k], y[k]), heading + sd * math.radians(rng.uniform(34, 48)), length * rng.uniform(0.42, 0.55), depth - 1, max(lw * 0.62, 0.9), -sd)
            sd = -sd


def _panel_dendritic(ax, rng):
    _tree(ax, rng, (5.0, 0.3), math.pi / 2, 9.2, 3, 2.6)


def _panel_trellis(ax, rng):
    ax.plot([0.4, 9.6], [1.0, 1.0], color=C_WATER, lw=3.2)
    for x in (1.8, 4.2, 6.6, 9.0):
        ax.plot([x, x], [9.4, 1.0], color=C_WATER, lw=2.2)
        for y in (3.0, 4.6, 6.2, 7.8):
            for sgn in (-1, 1):
                if rng.random() < 0.85:
                    ln = rng.uniform(0.7, 1.0)
                    ax.plot([x, x + sgn * ln], [y, y], color=C_WATER, lw=1.2)


def _panel_radial(ax, rng):
    for r in (1.2, 2.2, 3.2):
        t = np.linspace(0, 2 * math.pi, 120)
        ax.plot(5 + r * np.cos(t), 5 + r * np.sin(t), color=C_BROWN, lw=0.9, ls=(0, (3, 3)), alpha=0.8)
    for k in range(9):
        a = 2 * math.pi * k / 9 + rng.uniform(-0.1, 0.1)
        rr = np.linspace(0.3, 4.6, 40)
        bend = 0.12 * np.sin(rr * 1.3 + k)
        ax.plot(5 + rr * np.cos(a + bend), 5 + rr * np.sin(a + bend), color=C_WATER, lw=1.7)
        # fork near the end
        for s in (-1, 1):
            r2 = np.linspace(3.2, 4.6, 12)
            a2 = a + s * np.linspace(0, 0.25, 12)
            ax.plot(5 + r2 * np.cos(a2), 5 + r2 * np.sin(a2), color=C_WATER, lw=1.1)
    ax.scatter([5], [5], marker="^", s=110, color=C_RED, edgecolor=C_INK, zorder=5)
    ax.text(5.0, 5.55, "high point", ha="center", fontsize=8.5, bbox=dict(fc="white", ec="none", pad=0.4, alpha=0.85))


def _panel_rect(ax, rng):
    main = [(8.8, 9.6), (8.8, 7.8), (5.6, 7.8), (5.6, 5.2), (3.2, 5.2), (3.2, 2.8), (3.2, 0.3)]
    ax.plot(*zip(*main), color=C_WATER, lw=2.6, solid_joinstyle="miter")
    tribs = [[(1.2, 7.8), (1.2, 6.4), (5.6, 6.4)], [(8.8, 6.0), (7.2, 6.0), (7.2, 5.2), (5.6, 5.2)],
             [(0.8, 3.8), (3.2, 3.8)], [(6.2, 3.4), (6.2, 2.0), (3.2, 2.0)], [(1.2, 9.4), (1.2, 7.8)],
             [(9.4, 3.4), (9.4, 2.0), (6.2, 2.0)], [(8.8, 9.6), (8.8, 9.6)]]
    for t in tribs:
        if len(t) > 1 and t[0] != t[-1]:
            ax.plot(*zip(*t), color=C_WATER, lw=1.5, solid_joinstyle="miter")


def _panel_parallel(ax, rng):
    for k, x in enumerate(np.linspace(1.2, 8.8, 7)):
        t = np.linspace(9.5, 0.3, 40)
        xx = x + 0.15 * np.sin(t * 0.8 + k) + (5 - x) * (9.5 - t) * 0.025
        ax.plot(xx, t, color=C_WATER, lw=1.8)
        if k in (1, 3, 5):
            ax.plot([xx[22], xx[22] + 0.55], [t[22], t[22] + 0.5], color=C_WATER, lw=1.1)


def _figure_patterns(figs, ctx):
    plt = _plt()
    fig, axes = plt.subplots(2, 3, figsize=(8, 6))
    fns = [("Dendritic", _panel_dendritic), ("Trellis", _panel_trellis), ("Radial", _panel_radial),
           ("Rectangular", _panel_rect), ("Parallel", _panel_parallel)]
    for ax, (name, fn) in zip(axes.ravel(), fns):
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 10)
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_color(C_ROCK)
        fn(ax, ctx.rng(f"pattern-{name}"))
        ax.set_title(name, fontsize=11)
    last = axes.ravel()[5]
    last.axis("off")
    last.text(0.0, 0.95, "What to look at in a map:", fontsize=10, weight="bold", va="top")
    last.text(0.0, 0.78, "• the angle at which tributaries\n   join the main stream\n• whether streams are straight,\n   curved or bent at right angles\n"
                         "• whether they fan out, run side\n   by side, or branch like a tree", fontsize=9.3, va="top", linespacing=1.5)
    fig.suptitle("Five drainage patterns drawn as plan views (flow is toward the bottom or the edge)", fontsize=10.5, weight="bold", y=0.99)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    figs.save(fig, "patterns", alt="Five small plan-view maps of stream networks: dendritic (tree-like branching), trellis (long parallel streams with short right-angle tributaries), radial (streams fanning out from a central high point), rectangular (right-angle bends) and parallel (side-by-side straight streams).",
              label="Five drainage patterns", note="Pattern names are the same in every region; what changes is the rock and structure underneath.",
              generator="fw_course.lessons.drainage_patterns_density._figure_patterns")


def _figure_density(figs, netA, LA, netB, LB, area):
    plt = _plt()
    fig, axes = plt.subplots(1, 2, figsize=(8, 6))
    for ax, net, L, title, soil in ((axes[0], netA, LA, "Basin P", "sandy, permeable soil, gentle relief"),
                                    (axes[1], netB, LB, "Basin Q", "clay soil and bare rock, steep relief")):
        ax.set_xlim(0, 4)
        ax.set_ylim(0, 5)
        ax.set_aspect("equal")
        ax.fill_between([0, 4], 0, 5, color="#f2f2f2", zorder=0)
        for l in net:
            ax.plot(l[:, 0], l[:, 1], color=C_WATER, lw=1.5, zorder=3)
        ax.scatter([2], [0.05], marker="v", s=70, color=C_ORANGE, edgecolor=C_INK, zorder=5)
        ax.set_xticks([0, 1, 2, 3, 4])
        ax.set_yticks([0, 1, 2, 3, 4, 5])
        ax.tick_params(labelsize=8.5)
        ax.set_xlabel(f"Axes in km. Basin area {area} km\u00b2\nTotal channel length {int(round(L))} km", fontsize=10, weight="bold")
        for sp in ax.spines.values():
            sp.set_visible(True)
        ax.set_title(f"{title}\n{soil}", fontsize=10)
    fig.suptitle("Same size, same climate, different channel spacing", fontsize=11.5, weight="bold", y=0.98)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    figs.save(fig, "density", alt="Two equal-sized basin maps drawn on a kilometre grid; Basin P has few widely spaced channels and Basin Q has many closely spaced channels, with each basin's area and total channel length printed beneath.",
              label="Two basins of equal area", note="The measured channel lengths let you compute and compare each basin's drainage density.",
              generator="fw_course.lessons.drainage_patterns_density._figure_density")


# ----------------------------------------------------------------------------- build
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The first drawing shows what each pattern looks like; the second compares two same-size basins whose channel lengths you can measure.")
    area = 20
    netP, LP = _network("dens-P", ctx, 14.0, 0.07, 2, tol=0.4)
    netQ, LQ = _network("dens-Q", ctx, 30.0, 0.12, 3, tol=0.4)
    LPi, LQi = int(round(LP)), int(round(LQ))
    ddP = D.drainage_density(LPi, area)
    ddQ = D.drainage_density(LQi, area)
    ex.facts = {"area_km2": area, "L_P_km": LPi, "L_Q_km": LQi, "Dd_P": round(ddP, 4), "Dd_Q": round(ddQ, 4)}
    _figure_patterns(ctx.figs, ctx)
    _figure_density(ctx.figs, netP, LP, netQ, LQ, area)

    ex.worked_examples.append(worked_example(
        "Compare two basins by drainage density",
        f"Two basins each cover {area} km². Basin P has {LPi} km of channels in total and Basin Q has {LQi} km (see the second drawing). Find the drainage density of each, "
        "and say which basin has the finer texture and what that suggests about its ground.",
        ["Drainage density is the total length of all the channels in a basin divided by the basin area, so its unit is kilometres of channel per square kilometre of land.",
         f"Basin P: {LPi} km / {area} km² = {fnum(ddP, 2)} km per km².",
         f"Basin Q: {LQi} km / {area} km² = {fnum(ddQ, 2)} km per km².",
         f"Basin Q has the larger density ({fnum(ddQ, 2)} compared with {fnum(ddP, 2)}), so its channels are packed more closely together: it has the finer texture. Basin P is the coarser textured basin.",
         "A high density usually means that more of the rain runs off over the surface instead of soaking in, as happens on impermeable ground or exposed bedrock and in rugged, high-relief land, so Basin Q is more likely to have clay or bare rock and steeper slopes."],
        cite_terms=["drainage density", "impermeable", "runoff", "texture"],
        computed={"kind": "drainage_density", "inputs": {"total_stream_length": LQi, "basin_area": area}, "answer": ddQ}))

    cp = ex.checkpoints
    # 1: compute density
    L1, A1 = 84, 40
    a1 = D.drainage_density(L1, A1)
    cp.append(numeric_choices(
        f"{SLUG}-calc-1", "Compute drainage density",
        f"A drainage basin has an area of {A1} km². If all of its stream channels are laid end to end they measure {L1} km. "
        "Drainage density = total channel length / basin area. What is the drainage density?",
        a1, [(A1 / L1, "Inverted the ratio: channel length goes on top and area on the bottom."),
             (L1 * A1, "Multiplied length by area; density is a division."),
             (L1 - A1, "Subtracted the area from the length; km and km² cannot be subtracted, density is a ratio.")],
        lambda v: f"{fnum(v, 2)} km per km²", f"Dd = {L1} km / {A1} km² = {fnum(a1, 2)} km per km².",
        "application", rng, computed={"kind": "drainage_density", "inputs": {"total_stream_length": L1, "basin_area": A1}, "answer": a1},
        cite_terms=["drainage density", "channel"]))

    # 2: compare two basins where the longer-channel basin is NOT the denser
    Lx, Ax, Ly, Ay = 150, 60, 96, 32
    dx, dy = D.drainage_density(Lx, Ax), D.drainage_density(Ly, Ay)
    top = max_density(Lx, Ax, Ly, Ay)
    cp.append(checkpoint(
        f"{SLUG}-calc-2", "Which is denser?",
        f"Basin X has {Lx} km of channels in a {Ax} km² area. Basin Y has {Ly} km of channels in a {Ay} km² area. "
        "Drainage density = total channel length / basin area. Work out the density of each basin and compare them. Which basin has the HIGHER drainage density, and what is the value of that higher density?",
        f"Basin Y, {fnum(dy, 2)} km per km².",
        [(f"Basin X, {fnum(dx, 2)} km per km².", "Chose X because it has more total channel length; density compares length to area, and X's area is nearly twice as big."),
         (f"Basin X, {fnum(Ax / Lx, 2)} km per km².", "Divided area by length for both basins; the channel length goes on top, and the inverted values make X look denser."),
         (f"Basin Y, {fnum((Lx + Ly) / (Ax + Ay), 2)} km per km².", "Added the two basins together before dividing; each basin has its own density.")],
        f"Dd(X) = {Lx}/{Ax} = {fnum(dx, 2)} and Dd(Y) = {Ly}/{Ay} = {fnum(dy, 2)} km per km². Y has the higher density even though X has more channel in total.",
        "application", rng, computed={"kind": "dpd_max_density", "inputs": {"length_x": Lx, "area_x": Ax, "length_y": Ly, "area_y": Ay}, "answer": top},
        cite_terms=["drainage density"]))
    if not (dy > dx and abs(dy - dx) > 0.3):
        raise Refuse("calc-2 densities too close")

    # 3-4: pattern table
    idx = {r["term"]: i for i, r in enumerate(PATTERNS)}
    cp.append(match_item(f"{SLUG}-calc-3", "Name the pattern", PATTERNS, idx["Trellis"], rng, level="recall",
                         lead="Which drainage pattern matches this description?", cite_terms=["trellis", "drainage pattern"]))
    cp.append(match_item(f"{SLUG}-calc-4", "What does the pattern mean?", PATTERNS, idx["Radial"], rng, direction="term_to_desc",
                         lead="Which description matches the drainage pattern", level="recall", cite_terms=["radial", "drainage pattern"]))

    # 5: rectangular from setting
    cp.append(checkpoint(
        f"{SLUG}-calc-5", "Read the rock from the map",
        "A map of a granite region shows streams made of straight stretches that turn sharply at right angles, and small tributaries that also join the main streams at right angles. "
        "The granite is about equally hard everywhere but is cracked by two sets of joints that cross at about 90 degrees. Which drainage pattern is this?",
        "Rectangular, because the streams follow the two joint sets.",
        [("Trellis, because tributaries join the main streams at right angles.", "Right-angle joins alone do not make a trellis pattern; trellis needs alternating hard and soft rock layers, and here the rock is uniform and jointed."),
         ("Dendritic, because the rock is the same hardness everywhere.", "A dendritic pattern branches like a tree at acute angles; here the right-angle bends show the streams are following the joints."),
         ("Radial, because the granite may form a dome.", "A radial pattern fans out from a central high point; nothing in this map points outward from a centre.")],
        "Streams that follow two joint sets about 90 degrees apart in rock of uniform hardness make straight segments with right-angle bends: a rectangular pattern.",
        "application", rng, computed={"kind": "table:pattern", "rule": "joints_at_90_uniform_rock -> Rectangular"},
        cite_terms=["rectangular", "joint", "drainage pattern"]))

    # 6: include ephemeral channels
    perennial, ephemeral, A6 = 30, 20, 25
    a6 = D.drainage_density(perennial + ephemeral, A6)
    cp.append(numeric_choices(
        f"{SLUG}-calc-6", "Count every channel",
        f"A {A6} km² basin has {perennial} km of streams that flow all year and {ephemeral} km of dry channels that carry water only after storms. "
        "Drainage density = total channel length / basin area, and a channel counts whether it flows all year or only after storms. What is the drainage density?",
        a6, [(D.drainage_density(perennial, A6), "Counted only the streams that flow all year; channels that flow only after storms also carry runoff and are included."),
             (D.drainage_density(ephemeral, A6), "Counted only the storm channels; the all-year streams are channels too."),
             (D.drainage_density(perennial + ephemeral, A6) * 2, "Counted the channel length twice; each channel is counted once.")],
        lambda v: f"{fnum(v, 2)} km per km²", f"Total channel length = {perennial} + {ephemeral} = {perennial + ephemeral} km, so Dd = {perennial + ephemeral} / {A6} = {fnum(a6, 2)} km per km².",
        "application", rng, computed={"kind": "drainage_density", "inputs": {"total_stream_length": perennial + ephemeral, "basin_area": A6}, "answer": a6},
        cite_terms=["drainage density", "ephemeral", "perennial"]))

    # 7: permeability, density, texture
    cp.append(checkpoint(
        f"{SLUG}-calc-7", "Ground and density",
        "Two basins of equal size get the same rain. Basin S is covered by deep, sandy soil that lets water soak in easily. Basin B is mostly bare, impermeable rock. "
        "Fine texture means the channels are packed closely together. Which basin is expected to have the higher drainage density and the finer texture, and why?",
        "Basin B, because water cannot soak in, so more runs over the surface and channels form more often.",
        [("Basin S, because deep soil holds water and feeds many streams.", "Soil that absorbs rain reduces surface runoff, so fewer surface channels form."),
         ("Basin S, because sand can be washed into many small channels.", "Sand is permeable, so rain mostly infiltrates; it is the impermeable basin that sheds water over the surface."),
         ("Neither, because drainage density depends only on basin area.", "Drainage density is channel length divided by area and also depends on the ground: impermeable or rugged ground gives more channels per square kilometre.")],
        "Impermeable ground or exposed bedrock sends more water over the surface as runoff, which supports more frequent streams: a higher drainage density, and so a finer texture.",
        "transfer", rng, computed={"kind": "table:rule", "rule": "impermeable -> higher drainage density"},
        cite_terms=["drainage density", "impermeable", "runoff"]))
    return ex
