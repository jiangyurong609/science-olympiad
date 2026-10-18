"""fw-channel-planform-bedforms: channel planform, sinuosity and fluvial bedforms.

Scope items 3.d.i and 3.d.iv. Facts checked against the local source pages:
  * Braided_river: braided channels form where sediment load is high or grain size coarse, slopes are steep,
    discharge is flashy and banks are weak/erodible; many shallow channels split and rejoin around temporary
    bars. An ANASTOMOSING river has several semi-permanent channels separated by floodplain (vegetated
    islands) rather than channel bars. Cohesive, erosion-resistant banks favour a narrow, deep meandering
    channel; more suspended load relative to bed load can shift a braided river toward meandering.
  * Meander_cutoff: rivers with sinuosity below 1.1 are "straight", above 1.5 "meandering", and between
    those values "sinuous" (this is the convention used in every stem here; Sinuosity gives a four-class
    variant, 1.05/1.25/1.5, which is NOT used). Sinuosity = channel length / downvalley length.
  * Bedform and Sand_wave: with increasing flow speed over sand the usual sequence is lower plane bed,
    ripples, sand waves/dunes, upper plane bed, antidunes; ripples and dunes migrate downstream.
  * Antidune: forms in fast, shallow, supercritical flow; the water surface is in phase with the bed;
    antidunes migrate UPSTREAM; for dunes the water surface is low over the crest.
  * Bar_(river_morphology): braid (mid-channel) bars in braided rivers; point bars on the inside of
    meander bends in the slowest, shallowest flow.
"""
from __future__ import annotations

import math

import numpy as np
from matplotlib.patches import Polygon

from app.services.fw_course import derive as D
from app.services.fw_course.derive import derive
from app.services.fw_course.common import (
    C_BROWN, C_GREEN, C_INK, C_ORANGE, C_PURPLE, C_RED, C_SAND, C_WATER, C_WATER_LIGHT,
    BuildCtx, LessonExtras, Refuse, checkpoint, fnum, match_item, numeric_choices, worked_example,
)

SLUG = "fw-channel-planform-bedforms"

SIN_TEXT = ("Sinuosity = channel length / straight-line valley length. Classes used here: sinuosity below 1.1 is straight; "
            "from 1.1 to 1.5 is sinuous; above 1.5 is meandering.")


@derive("chan_sinuosity_class")
def sinuosity_class(channel_length: float, valley_length: float) -> str:
    s = D.sinuosity(channel_length, valley_length)
    if abs(s - 1.1) < 1e-9 or abs(s - 1.5) < 1e-9:
        raise Refuse("sinuosity sits on a class boundary")
    if s < 1.1:
        return "straight"
    if s > 1.5:
        return "meandering"
    return "sinuous"


SEQUENCE = ["ripples", "dunes", "upper plane bed", "antidunes"]     # increasing flow speed, sand bed

FORM_ROWS = [
    {"term": "Braided", "group": "planform", "desc": "A network of shallow channels that split and rejoin around temporary bars, common with abundant bed load, steep slope and weak banks."},
    {"term": "Anastomosing", "group": "planform", "desc": "Several semi-permanent channels separated by vegetated floodplain islands rather than by temporary bars."},
    {"term": "Meandering", "group": "planform", "desc": "A single winding channel (sinuosity above 1.5) with erosion on the outer bank and deposition on the inner bank of each bend."},
    {"term": "Straight", "group": "planform", "desc": "A single channel whose sinuosity is below 1.1."},
]
BED_ROWS = [
    {"term": "Ripples", "group": "bedform", "desc": "Small, centimetre-scale bedforms in slower flow that migrate downstream."},
    {"term": "Dunes", "group": "bedform", "desc": "Larger, metre-scale bedforms in slower flow that migrate downstream, with the water surface lowest above each crest."},
    {"term": "Antidunes", "group": "bedform", "desc": "Bedforms of fast, shallow flow that migrate upstream, with water-surface waves in phase with the bed."},
    {"term": "Mid-channel (braid) bar", "group": "bar", "desc": "A raised deposit of sand or gravel that splits a channel in two, typical of braided rivers."},
    {"term": "Point bar", "group": "bar", "desc": "A crescent-shaped deposit on the inside of a meander bend, where the flow is slowest and shallowest."},
]


# ---------------------------------------------------------------- geometry helpers
def sine_generated(omega_deg: float, n: int = 400, cycles: float = 2.0):
    """Meandering centreline from the direction angle theta(s) = omega * sin(2 pi s / L)."""
    s = np.linspace(0, cycles, n)
    theta = math.radians(omega_deg) * np.sin(2 * math.pi * s)
    ds = s[1] - s[0]
    x = np.concatenate([[0], np.cumsum(np.cos(theta[:-1]) * ds)])
    y = np.concatenate([[0], np.cumsum(np.sin(theta[:-1]) * ds)])
    return x, y


def path_length(x, y) -> float:
    return float(np.sum(np.hypot(np.diff(x), np.diff(y))))


def _sinu(x, y) -> float:
    return path_length(x, y) / math.hypot(x[-1] - x[0], y[-1] - y[0])


def _catmull_rom(pts: np.ndarray, per: int = 20) -> np.ndarray:
    """Smooth curve THROUGH every marked point (display only)."""
    p = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]])
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for t in np.linspace(0, 1, per, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(pts[-1])
    return np.array(out)


# ---------------------------------------------------------------- figures
def _planform_figure(figs, ctx) -> dict:
    fig, axes = figs.new(8, 6, nrows=2, ncols=2)
    info = {}
    xs = np.linspace(0, 10, 300)

    # straight
    ax = axes[0, 0]
    y = 0.05 * np.sin(2 * np.pi * xs / 5)
    info["straight"] = _sinu(xs, y)
    ax.plot(xs, y, color=C_WATER, lw=4)
    ax.set_title("Straight", fontsize=11)
    ax.text(5, -0.6, f"sinuosity {info['straight']:.2f}\nsingle channel, low load", ha="center", va="top", fontsize=9.5)

    # meandering
    ax = axes[0, 1]
    mx, my = sine_generated(75, cycles=2)
    k = 10.0 / mx[-1]
    mx, my = mx * k, my * k
    my = my - (my.max() + my.min()) / 2
    info["meandering"] = _sinu(mx, my)
    ax.plot(mx, my, color=C_WATER, lw=4)
    ax.set_title("Meandering", fontsize=11)
    ax.text(5, my.min() - 0.3, f"sinuosity {info['meandering']:.2f}\nsingle winding channel", ha="center", va="top", fontsize=9.5)

    # braided: one wide, shallow channel crowded with temporary bars
    ax = axes[1, 0]
    ax.add_patch(Polygon([(0, -0.95), (10, -0.95), (10, 0.95), (0, 0.95)], closed=True, fc=C_WATER_LIGHT, ec="none", zorder=1))
    ax.plot([0, 10], [0.95, 0.95], color=C_BROWN, lw=2, zorder=2)
    ax.plot([0, 10], [-0.95, -0.95], color=C_BROWN, lw=2, zorder=2)
    bars = [(1.6, 0.2, 1.0, 0.32), (3.4, -0.35, 1.3, 0.38), (5.0, 0.35, 0.9, 0.3), (6.7, -0.1, 1.4, 0.4), (8.5, 0.3, 1.0, 0.33)]
    for cx, cy, half_len, half_w in bars:
        bx = np.linspace(-half_len, half_len, 40)
        top = cy + half_w * (1 - (bx / half_len) ** 2)
        bot = cy - half_w * (1 - (bx / half_len) ** 2)
        ax.fill(np.concatenate([cx + bx, (cx + bx)[::-1]]), np.concatenate([top, bot[::-1]]), fc=C_SAND, ec=C_BROWN, lw=1.5, zorder=3)
    ax.text(3.4, -0.35, "bar", ha="center", va="center", fontsize=9.5, zorder=4)
    ax.set_title("Braided", fontsize=11)
    ax.text(5, -1.15, "channels split and rejoin around temporary bars\nsteep slope, coarse bed load, weak banks", ha="center", va="top", fontsize=9.5)

    # anastomosing: few narrow channels, large vegetated islands
    ax = axes[1, 1]
    top = 0.9 + 0.12 * np.sin(2 * np.pi * xs / 6)
    mid_a = 0.0 + 0.1 * np.sin(2 * np.pi * xs / 5 + 1)
    low = -0.9 + 0.12 * np.sin(2 * np.pi * xs / 7 + 2)
    ax.fill_between(xs, mid_a + 0.12, top - 0.12, color="#9fc79a", ec="none")
    ax.fill_between(xs, low + 0.12, mid_a - 0.12, color="#9fc79a", ec="none")
    for ln in (top, mid_a, low):
        ax.plot(xs, ln, color=C_WATER, lw=3)
    ax.text(5, 0.5, "vegetated island", ha="center", va="center", fontsize=9, color="#17421f")
    ax.text(5, -0.5, "vegetated island", ha="center", va="center", fontsize=9, color="#17421f")
    ax.set_title("Anastomosing", fontsize=11)
    ax.text(5, -1.3, "channels separated by floodplain\nislands, low slope, cohesive banks", ha="center", va="top", fontsize=9.5)

    for a in axes.ravel():
        a.set_xlim(-0.2, 10.2)
        a.set_ylim(-3.4, 2.7)
        a.axis("off")
    # flow arrows
    for a in axes.ravel():
        a.annotate("", xy=(9.8, 2.3), xytext=(8.2, 2.3), arrowprops=dict(arrowstyle="-|>", color=C_INK, lw=1.4))
        a.text(8.2, 2.4, "flow", fontsize=9, va="bottom")
    fig.suptitle("Four channel planforms seen from above", fontsize=12, weight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    figs.save(fig, "planforms",
              alt="Four plan-view sketches of a river: a nearly straight single channel, a single meandering channel, a braided network of channels around sand bars, and an anastomosing set of channels separated by vegetated islands.",
              label="Straight, meandering, braided and anastomosing channels", note="Each panel is drawn from computed coordinates; the sinuosity printed for the straight and meandering panels is channel length divided by straight-line length.",
              generator="fw_course.lessons.channel_planform_bedforms._planform_figure")
    return info


def _sinuosity_figure(figs, steps_km, vx, valley_km) -> None:
    fig, ax = figs.new(8, 6)
    verts = np.array(vx, dtype=float)
    smooth = _catmull_rom(verts)
    ax.plot(smooth[:, 0], smooth[:, 1], color=C_WATER, lw=4, label="Channel centreline")
    ax.plot(verts[:, 0], verts[:, 1], color=C_INK, lw=1.8, ls=(0, (2, 2)), zorder=4, label="Measured straight steps")
    ax.plot(verts[:, 0], verts[:, 1], "o", color=C_INK, ms=7, zorder=5)
    ax.plot([verts[0, 0], verts[-1, 0]], [0, 0], color=C_RED, lw=2.5, ls="--", label="Straight-line valley length")
    for (p, q), L in zip(zip(verts[:-1], verts[1:]), steps_km):
        mx, my = (p + q) / 2
        side = 1 if my > 0 else -1
        nx, ny = -(q[1] - p[1]), (q[0] - p[0])
        norm = math.hypot(nx, ny)
        nx, ny = nx / norm, ny / norm
        if ny * side < 0:
            nx, ny = -nx, -ny
        ax.text(mx + nx * 1.1, my + ny * 1.1, f"{L:g} km", ha="center", va="center", fontsize=9.5,
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    ax.annotate("", xy=(verts[0, 0], -5.6), xytext=(verts[-1, 0], -5.6), arrowprops=dict(arrowstyle="<->", color=C_RED, lw=1.8))
    ax.text(verts[-1, 0] / 2, -6.1, f"valley length {valley_km:g} km", ha="center", va="top", fontsize=10.5, color=C_RED, weight="bold")
    ax.text(verts[-1, 0] / 2, 5.9, f"channel length = {len(steps_km)} steps of {steps_km[0]:g} km = {sum(steps_km):g} km",
            ha="center", va="bottom", fontsize=10.5, color="#0b4f8a", weight="bold")
    ax.set_xlim(-1, verts[-1, 0] + 1)
    ax.set_ylim(-7, 7)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.05), ncol=3, fontsize=9, frameon=False)
    ax.set_title("Measuring sinuosity: channel length against valley length")
    figs.save(fig, "sinuosity",
              alt="Plan view of one meandering reach: a blue centreline winding back and forth, with four 5 km steps marked between points, and a red dashed straight line along the valley that is 12 km long.",
              label="Measuring sinuosity on one reach", note="The blue centreline passes through the marked points; channel length is the sum of the four straight steps between them (dotted), and valley length is the straight line between the reach ends.",
              generator="fw_course.lessons.channel_planform_bedforms._sinuosity_figure")


def _sawtooth(x, wavelength, amp, stoss=0.78):
    u = (x / wavelength) % 1.0
    y = np.where(u < stoss, u / stoss, (1 - u) / (1 - stoss))
    k = np.ones(15) / 15
    y = np.convolve(np.pad(y, 7, mode="wrap"), k, mode="valid")
    return amp * (y - 0.5)


def _bedform_figure(figs) -> None:
    fig, axes = figs.new(8, 6, nrows=4, ncols=1, sharex=True)
    x = np.linspace(0, 12, 600)
    specs = [
        ("Ripples", _sawtooth(x, 1.0, 0.3), lambda b: 3.0 + 0 * b, "migrate downstream", ">"),
        ("Dunes", _sawtooth(x, 4.0, 0.9), lambda b: 3.0 - 0.18 * b, "migrate downstream", ">"),
        ("Upper plane bed", 0 * x, lambda b: 3.0 + 0 * b, "flat bed, fast flow", None),
        ("Antidunes", 0.35 * np.sin(2 * np.pi * x / 3.5), lambda b: 3.0 + 0.8 * b, "migrate upstream", "<"),
    ]
    for ax, (name, bed, surf, note, mig) in zip(axes, specs):
        bed = bed + 1.0
        ax.fill_between(x, 0, bed, color=C_SAND, ec=C_BROWN, lw=1.8)
        s = surf(bed - 1.0)
        ax.fill_between(x, bed, s, color=C_WATER_LIGHT, alpha=0.8)
        ax.plot(x, s, color=C_WATER, lw=2)
        ax.set_ylim(0, 4.6)
        ax.set_xlim(0, 12)
        ax.axis("off")
        ax.text(-0.15, 2.3, name, ha="right", va="center", fontsize=10.5, weight="bold")
        ax.annotate("", xy=(11.8, 4.2), xytext=(10.2, 4.2), arrowprops=dict(arrowstyle="-|>", color=C_INK, lw=1.4))
        ax.text(0.2, 4.0, note, fontsize=9.5, va="center", color=C_PURPLE, weight="bold")
        if mig:
            a, b = (7.0, 8.4) if mig == ">" else (8.4, 7.0)
            ax.annotate("", xy=(b, 0.35), xytext=(a, 0.35), arrowprops=dict(arrowstyle="-|>", color=C_PURPLE, lw=2))
    fig.subplots_adjust(left=0.2, right=0.98, hspace=0.12, top=0.9, bottom=0.12)
    fig.suptitle("Sand bedforms in side view, in order of increasing flow speed", fontsize=11.5, weight="bold")
    fig.text(0.58, 0.04, "flow speed increases from top to bottom; black arrows show flow direction, purple arrows show bedform migration",
             ha="center", fontsize=9)
    figs.save(fig, "bedforms",
              alt="Four stacked side views of a sand bed under flowing water: small asymmetric ripples, large asymmetric dunes with the water surface lowest over the crests, a flat upper plane bed, and symmetric antidunes with a water-surface wave in phase with the bed.",
              label="Ripples, dunes, plane bed and antidunes", note="Ripples and dunes migrate downstream; antidunes form in fast, shallow flow, are in phase with surface waves and migrate upstream.",
              generator="fw_course.lessons.channel_planform_bedforms._bedform_figure")


# ---------------------------------------------------------------- build
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="Four plan views name the planforms, one reach shows how sinuosity is measured, and the side views order the sand bedforms by flow speed.")

    # worked example reach: four straight 5 km steps along a zig-zag centreline over a 12 km valley (3-4-5 triangles)
    verts = [(0, 0), (3, 4), (6, 0), (9, -4), (12, 0)]
    steps = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(verts[:-1], verts[1:])]
    chan_w = sum(steps)
    valley_w = math.hypot(verts[-1][0] - verts[0][0], verts[-1][1] - verts[0][1])
    s_w = D.sinuosity(chan_w, valley_w)
    cls_w = sinuosity_class(chan_w, valley_w)
    drop_m = 24
    valley_grad = D.gradient_per_km(drop_m, 0, valley_w)
    chan_grad = D.gradient_per_km(drop_m, 0, chan_w)
    info = _planform_figure(ctx.figs, ctx)
    _sinuosity_figure(ctx.figs, steps, verts, valley_w)
    _bedform_figure(ctx.figs)
    ex.facts = {"channel_km": chan_w, "valley_km": valley_w, "sinuosity": s_w, "class": cls_w,
                "valley_gradient_m_per_km": valley_grad, "channel_gradient_m_per_km": chan_grad,
                "bedform_sequence": SEQUENCE}

    ex.worked_examples.append(worked_example(
        "Measure the sinuosity of a reach",
        f"A river reach is measured along its centreline in four straight steps of {steps[0]:g} km each. The two ends of the reach are {valley_w:g} km apart in a straight line along the valley, "
        f"and the water drops {drop_m} m between them. {SIN_TEXT} Find the sinuosity, classify the reach, and compare the channel gradient with the valley gradient.",
        [f"Channel length = {len(steps)} x {steps[0]:g} km = {fnum(chan_w, 0)} km, measured along the winding centreline.",
         f"Valley length is the straight-line distance between the ends: {fnum(valley_w, 0)} km.",
         f"Sinuosity = channel length / valley length = {fnum(chan_w, 0)} / {fnum(valley_w, 0)} = {s_w:.2f}.",
         f"{s_w:.2f} is above 1.5, so the reach is classed as meandering.",
         f"Valley gradient = {drop_m} m / {fnum(valley_w, 0)} km = {fnum(valley_grad, 1)} m/km, but the water must travel {fnum(chan_w, 0)} km, so the channel gradient is only {drop_m} m / {fnum(chan_w, 0)} km = {fnum(chan_grad, 1)} m/km. Winding makes the channel flatter than the valley."],
        cite_terms=["sinuosity", "meandering", "channel"],
        computed={"kind": "sinuosity", "inputs": {"channel_length": chan_w, "valley_length": valley_w}, "answer": s_w}))

    # ---- calc-1: class from two lengths
    c1, v1 = 22.0, 16.0
    s1 = D.sinuosity(c1, v1)
    k1 = sinuosity_class(c1, v1)
    inv_cls = sinuosity_class(v1, c1)
    diff_cls = "meandering" if (c1 - v1) > 1.5 else "sinuous"
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-1", "Classify the reach",
        f"A river reach is {c1:g} km long measured along its centreline, and the straight-line distance between its two ends is {v1:g} km. {SIN_TEXT} How is this reach classified?",
        k1.capitalize(),
        [(inv_cls.capitalize(), f"Divided valley length by channel length ({v1 / c1:.2f}); sinuosity is always channel length over valley length and is at least 1."),
         (diff_cls.capitalize(), f"Subtracted the lengths ({c1 - v1:g}) instead of dividing; sinuosity is a ratio, so it is compared with 1.1 and 1.5 only after dividing."),
         ("Braided", "Braided is a pattern of many channels, not a sinuosity class; this reach is a single channel classified by its ratio.")],
        f"Sinuosity = {c1:g} / {v1:g} = {s1:.2f}, which is between 1.1 and 1.5, so the reach is {k1}.",
        "application", rng, computed={"kind": "chan_sinuosity_class", "inputs": {"channel_length": c1, "valley_length": v1}, "answer": k1},
        cite_terms=["sinuosity", "meandering", "straight"]))

    # ---- calc-2: sinuosity from two measured reaches
    r1, r2, v2 = 4.1, 5.5, 6.0
    c2 = r1 + r2
    a2 = D.sinuosity(c2, v2)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-2", "Add the reaches, then divide",
        f"A river's centreline is measured in two parts: {r1} km and then {r2} km. The straight-line distance from the start to the end of the whole stretch is {v2} km. What is the sinuosity (channel length / straight-line valley length)? Round to 2 decimals.",
        a2, [(v2 / c2, "Inverted the ratio; sinuosity puts the channel length on top."),
             (r2 / v2, "Used only the second reach as the channel length instead of the whole stretch."),
             (c2 - v2, "Subtracted the lengths; the extra distance is not the sinuosity, which is a ratio.")],
        lambda v: f"{v:.2f}", f"Channel length = {r1} + {r2} = {c2:.1f} km; sinuosity = {c2:.1f} / {v2} = {a2:.2f}.",
        "application", rng, computed={"kind": "sinuosity", "inputs": {"channel_length": c2, "valley_length": v2}, "answer": a2},
        cite_terms=["sinuosity", "channel length"]))

    # ---- calc-3: map scale cancels
    cm_c, cm_v = 31, 24
    a3 = D.sinuosity(cm_c, cm_v)
    km_c = D.map_distance(cm_c, 50000)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-3", "Sinuosity from a map",
        f"On a 1:50,000 map (1 cm on the map = 0.5 km on the ground), a river measures {cm_c} cm along its centreline between two points, and the straight line between the same two points measures {cm_v} cm. What is the sinuosity? Round to 2 decimals.",
        a3, [(km_c / cm_v, "Converted only the channel length to kilometres and left the valley length in centimetres; both must be in the same unit."),
             (cm_v / cm_c, "Inverted the ratio; channel length is the numerator."),
             (cm_c - cm_v, "Subtracted the map lengths; sinuosity is a ratio, not a difference.")],
        lambda v: f"{v:.2f}", f"Both lengths use the same scale, so it cancels: {cm_c} / {cm_v} = {a3:.2f}. (Ground lengths are {cm_c * 0.5:.1f} km and {cm_v * 0.5:.1f} km, which give the same ratio.)",
        "application", rng, computed={"kind": "sinuosity", "inputs": {"channel_length": cm_c, "valley_length": cm_v}, "answer": a3},
        cite_terms=["sinuosity", "map scale"]))

    # ---- calc-4: planform match (anastomosing)
    idx = {r["term"]: i for i, r in enumerate(FORM_ROWS)}
    ex.checkpoints.append(match_item(f"{SLUG}-calc-4", "Name the planform", FORM_ROWS, idx["Anastomosing"], rng,
                                     lead="Which channel pattern fits this description?", cite_terms=["anastomosing", "braided"]))

    # ---- calc-5: change of controls (transfer)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-5", "When the controls change",
        "A wide, braided gravel-bed river loses much of its coarse bed-load supply, riverbank vegetation becomes established, and the river now carries mostly fine suspended sediment that settles on the inside of its bends. Which change in channel pattern is most likely over time?",
        "Toward a single, narrower, more sinuous channel.",
        [("Toward even more braiding, because stable banks create more bars.", "Braiding needs abundant bed load and erodible banks; stable banks and fine deposits favour a single channel."),
         ("Toward a perfectly straight channel with no bars at all.", "Fine sediment building on the inside of bends exaggerates the bends, so sinuosity grows, not shrinks to 1."),
         ("No change, because channel pattern depends only on the discharge.", "Pattern also depends on sediment load, grain size, slope and bank strength, all of which changed here.")],
        "Less bed load, stronger banks and more fine suspended sediment all favour a narrow single channel whose bends are built up on the inside, so the river shifts from braided toward meandering.",
        "transfer", rng, computed={"kind": "table:planform_controls", "answer": "braided to meandering"},
        cite_terms=["braided river", "meandering", "bed load", "suspended load"]))

    # ---- calc-6: sequence of bedforms
    key = ", ".join(SEQUENCE)
    wrong_a = ", ".join(reversed(SEQUENCE))
    wrong_b = ", ".join([SEQUENCE[1], SEQUENCE[0], SEQUENCE[3], SEQUENCE[2]])
    wrong_c = ", ".join([SEQUENCE[0], SEQUENCE[3], SEQUENCE[2], SEQUENCE[1]])
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-6", "Bedforms by flow speed",
        "Water flows over a sand bed and its speed is raised step by step. Which list gives the usual order of bedforms from the slowest flow to the fastest flow?",
        key.capitalize(),
        [(wrong_a.capitalize(), "Reversed: antidunes belong to the fastest, shallow flow, ripples to the slowest."),
         (wrong_b.capitalize(), "Swapped neighbouring pairs; dunes form after ripples, and antidunes after the upper plane bed."),
         (wrong_c.capitalize(), "Antidunes need faster flow than dunes or a plane bed, so they come last.")],
        f"With increasing speed over sand the usual order is {key}.",
        "application", rng, computed={"kind": "table:bedform_sequence", "answer": SEQUENCE},
        cite_terms=["ripple", "dune", "antidune", "bedform"]))

    # ---- calc-7: bedform match (antidunes)
    bidx = {r["term"]: i for i, r in enumerate(BED_ROWS)}
    ex.checkpoints.append(match_item(f"{SLUG}-calc-7", "Name the bedform", BED_ROWS, bidx["Antidunes"], rng,
                                     lead="Which bedform or bar fits this description?",
                                     cite_terms=["antidune", "bedform", "bar"]))
    # withdrawn after review: tests causal controls (sediment supply, vegetation) the lesson text does not present
    ex.checkpoints = [c for c in ex.checkpoints if c['id'] not in {'fw-channel-planform-bedforms-calc-5'}]
    return ex
