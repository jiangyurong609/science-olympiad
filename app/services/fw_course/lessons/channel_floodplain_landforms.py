"""fw-channel-floodplain-landforms: point bar, cut bank, oxbow lake, levee, crevasse splay, backswamp, delta, fan, terrace.

Scope item 3.e.v. Facts checked against the local source pages:
  * Meander, Cut_bank, Point_bar, Thalweg, Bar_(river_morphology): at a bend, flow is fastest and deepest on the
    outside (concave) bank, which is eroded as a steep cut bank; the inner (convex) bank is slowest and shallow and
    receives sediment, forming a crescent-shaped, gently sloping point bar; the thalweg (line of lowest points) lies
    nearer the cut bank, and the point bar lies farthest from the thalweg; point bars are well sorted sediment.
  * Oxbow_lake / Meander_cutoff: bends grow, the neck between two bends narrows, a flood or lateral erosion breaks
    through (neck cutoff), a shorter channel results with a steeper gradient, and deposition seals the abandoned loop,
    leaving a U-shaped lake. Sinuosity = channel length / downvalley length; >1.5 meandering, <1.1 straight.
  * Levee, Crevasse_splay, Backswamp, Floodplain: during floods coarser load drops beside the channel, building a
    natural levee, with progressively finer sediment further out; a breach of the levee spreads sediment as a
    crevasse splay (like a small alluvial fan); fine silt and clay settle in the poorly drained low backswamp behind
    the levees.
  * River_delta: deposition where a river meets slow or standing water; typically triangular; distributaries.
  * Alluvial_fan: fan-shaped deposit where a steep channel leaves a confined valley (e.g. mountain front) onto a flat
    area; the reduced flow lowers carrying capacity so sediment is deposited; apex at the source.
  * River_terrace (fluvial terrace): remnants of earlier floodplains left when the channel downcut to a lower level
    (base-level fall or change in discharge/sediment).
"""
from __future__ import annotations

import math

import numpy as np
from matplotlib.patches import Polygon, Wedge, Rectangle

from app.services.fw_course import derive as D
from app.services.fw_course.derive import derive
from app.services.fw_course.common import (
    C_BROWN, C_GREEN, C_INK, C_ORANGE, C_PURPLE, C_RED, C_ROCK, C_SAND, C_WATER, C_WATER_LIGHT,
    BuildCtx, LessonExtras, Refuse, checkpoint, fnum, match_item, numeric_choices, worked_example,
)
from app.services.fw_course.lessons.channel_planform_bedforms import sine_generated  # geometry helper only

SLUG = "fw-channel-floodplain-landforms"


@derive("flood_cut_bank_side")
def cut_bank_side(positions_m: list, depths_m: list) -> str:
    """The bank nearer the deepest sounding (the thalweg) is the cut bank. Positions are measured from the left bank."""
    width = positions_m[-1] - positions_m[0]
    k = int(np.argmax(depths_m))
    if sorted(depths_m, reverse=True)[0] == sorted(depths_m, reverse=True)[1]:
        raise Refuse("two soundings tie for deepest")
    d_left = positions_m[k] - positions_m[0]
    d_right = positions_m[-1] - positions_m[k]
    if abs(d_left - d_right) < 0.15 * width:
        raise Refuse("thalweg too close to mid-channel to name a cut bank")
    return "left" if d_left < d_right else "right"


@derive("flood_sinuosity_after_cutoff")
def sinuosity_after_cutoff(channel_km: float, valley_km: float, removed_km: float) -> float:
    return D.sinuosity(channel_km - removed_km, valley_km)


LAND_ROWS = [
    {"term": "Point bar", "group": "bend", "desc": "A crescent-shaped deposit of sand and gravel on the inside of a meander bend, where the flow is slowest and shallowest."},
    {"term": "Cut bank", "group": "bend", "desc": "A steep, often near-vertical bank on the outside of a meander bend, eroded by the fastest, deepest flow."},
    {"term": "Oxbow lake", "group": "bend", "desc": "A U-shaped lake that remains when a cut-off meander loop is sealed off from the river by deposition."},
    {"term": "Natural levee", "group": "overbank", "desc": "A low ridge beside the channel built from the coarser sediment dropped when floodwater first slows on leaving the channel."},
    {"term": "Crevasse splay", "group": "overbank", "desc": "A fan-shaped sheet of sediment spread over the floodplain where a flood breaks through a levee."},
    {"term": "Backswamp", "group": "overbank", "desc": "A low, poorly drained marshy area behind the levees where fine silt and clay settle after floods."},
    {"term": "Delta", "group": "mouth", "desc": "A typically triangular deposit built where a river enters slow or standing water, such as a lake or the sea, and drops its sediment."},
    {"term": "Alluvial fan", "group": "mouth", "desc": "A fan-shaped deposit built where a steep stream leaves a confined valley and spreads onto a flat plain."},
    {"term": "River terrace", "group": "valley", "desc": "A flat strip of land above the present floodplain that is the remnant of an older floodplain, left when the river cut down to a lower level."},
]


# ---------------------------------------------------------------- figures
def _bend_figure(figs, width_m, d_max, x_thalweg) -> None:
    fig, axes = figs.new(8, 6, nrows=2, ncols=1, gridspec_kw={"height_ratios": [1.25, 1]})
    ax = axes[0]
    th = np.linspace(math.radians(195), math.radians(-15), 200)
    r_o, r_i, r_b = 3.7, 2.5, 2.05

    def ring(r1, r2, color, **kw):
        xs = np.concatenate([r1 * np.cos(th), (r2 * np.cos(th))[::-1]])
        ys = np.concatenate([r1 * np.sin(th), (r2 * np.sin(th))[::-1]])
        ax.fill(xs, ys, color=color, **kw)

    ring(r_o + 0.6, r_o, "#bfdcb0", ec="none")
    ring(r_o, r_i, C_WATER_LIGHT, ec="none")
    ring(r_i, r_b, C_SAND, ec=C_BROWN, lw=1.2)
    ring(r_b, 0.0, "#bfdcb0", ec="none")
    ax.plot(r_o * np.cos(th), r_o * np.sin(th), color=C_BROWN, lw=3)
    ax.plot(3.3 * np.cos(th), 3.3 * np.sin(th), color=C_WATER, lw=2.5, ls="--")
    ax.plot([0, 0], [r_b - 0.25, r_o + 0.55], color=C_INK, lw=2)
    ax.text(0.1, r_o + 0.6, "A", fontsize=11, weight="bold", ha="left", va="bottom")
    ax.text(0.1, r_b - 0.4, "A'", fontsize=11, weight="bold", ha="left", va="top")
    ax.annotate("cut bank\n(erosion)", xy=(r_o * math.cos(math.radians(150)), r_o * math.sin(math.radians(150))), xytext=(-5.9, 3.8),
                fontsize=10, color=C_BROWN, weight="bold", arrowprops=dict(arrowstyle="->", color=C_BROWN, lw=1.6))
    ax.annotate("point bar\n(deposition)", xy=(2.3 * math.cos(math.radians(35)), 2.3 * math.sin(math.radians(35))), xytext=(3.9, 0.2),
                fontsize=10, color="#6b4a1a", weight="bold", arrowprops=dict(arrowstyle="->", color="#6b4a1a", lw=1.6))
    ax.annotate("thalweg (dashed):\nnearer the cut bank", xy=(3.3 * math.cos(math.radians(120)), 3.3 * math.sin(math.radians(120))), xytext=(-6.9, 1.0),
                fontsize=10, color="#0b4f8a", weight="bold", arrowprops=dict(arrowstyle="->", color="#0b4f8a", lw=1.6))
    ax.set_xlim(-7.4, 8.4)
    ax.set_ylim(-1.3, 4.9)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Plan view of one meander bend", loc="left", fontsize=11)
    # cross-section A -> A'
    ax = axes[1]
    x = np.linspace(0, width_m, 300)
    depth = np.where(x <= x_thalweg, d_max * (1 - ((x_thalweg - x) / x_thalweg) ** 3 * 0.35), d_max * (1 - (x - x_thalweg) / (width_m - x_thalweg)) ** 1.4)
    water = 0.0
    bed = -depth
    fp = 1.6
    ax.fill_between(x, bed, -d_max - 1.2, color=C_SAND, ec="none")
    ax.fill_between(x, bed, water, color=C_WATER_LIGHT)
    ax.plot(x, bed, color=C_BROWN, lw=3)
    ax.plot([0, 0], [bed[0], fp], color=C_BROWN, lw=3)
    ax.plot([-14, 0], [fp, fp], color=C_BROWN, lw=3)
    ax.fill_between([-14, 0], -d_max - 1.2, fp, color=C_SAND)
    ax.plot([x[-1], x[-1] + 14], [water + 0.1, fp], color=C_BROWN, lw=3)
    ax.fill_between([x[-1], x[-1] + 14], -d_max - 1.2, [water + 0.1, fp], color=C_SAND)
    ax.plot([0, width_m], [water, water], color=C_WATER, lw=2)
    ktop = int(np.argmax(depth))
    ax.plot([x[ktop]], [bed[ktop]], "o", color=C_RED, ms=8, zorder=5)
    ax.annotate("thalweg: deepest point", xy=(x[ktop], bed[ktop]), xytext=(x[ktop] + 10, -d_max - 0.1), fontsize=10, color=C_RED, weight="bold",
                arrowprops=dict(arrowstyle="->", color=C_RED, lw=1.5), va="center")
    ax.text(-6, fp + 0.4, "cut bank:\nsteep, undercut", ha="center", va="bottom", fontsize=9.5, color=C_BROWN, weight="bold")
    ax.text(width_m - 8, 1.4, "point bar:\ngentle slope", ha="center", va="bottom", fontsize=9.5, color="#6b4a1a", weight="bold")
    for xv, ln in ((6, 1.0), (x_thalweg + 4, 1.0), (width_m * 0.62, 0.55), (width_m * 0.84, 0.25)):
        ax.annotate("", xy=(xv + ln * 14, -0.45 if xv > 20 else -0.9), xytext=(xv, -0.45 if xv > 20 else -0.9),
                    arrowprops=dict(arrowstyle="-|>", color=C_INK, lw=1.2 + 1.8 * ln, mutation_scale=12))
    ax.text(width_m / 2 + 4, 0.9, "faster flow near the cut bank, slower over the point bar (arrows show speed)", ha="center", fontsize=9, style="italic")
    ax.set_xlim(-16, width_m + 16)
    ax.set_ylim(-d_max - 1.2, 3.8)
    ax.set_xlabel(f"Distance across the channel from A to A' (m); channel {width_m:g} m wide")
    ax.set_ylabel("Depth (m)")
    ax.set_title("Cross-section A to A' through the bend", loc="left", fontsize=11)
    ax.spines["bottom"].set_visible(True)
    fig.tight_layout()
    figs.save(fig, "bend",
              alt="Top: plan view of a meander bend with a cut bank on the outside, a crescent point bar on the inside, a dashed thalweg nearer the outside bank, and a line A to A' across the bend. Bottom: the cross-section along that line, deepest near the steep cut bank and shallowing gently to the point bar.",
              label="Cut bank, point bar and thalweg at a bend", note="The thalweg lies nearer the cut bank; the point bar builds on the shallow, slow inside of the bend.",
              generator="fw_course.lessons.channel_floodplain_landforms._bend_figure")


def _neck_pair(omega, n=800, cycles=2.5):
    x, y = sine_generated(omega, n=n, cycles=cycles)
    pts = np.column_stack([x, y])
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
    per = s[-1] / cycles
    best = (9.0, 0, 0)
    for i in range(0, n, 4):
        for j in range(i + 1, n, 4):
            if s[j] - s[i] > 0.6 * per:
                d = float(np.hypot(*(pts[i] - pts[j])))
                if d < best[0]:
                    best = (d, i, j)
    return pts, best


def _oxbow_figure(figs) -> None:
    fig, axes = figs.new(8, 6, nrows=2, ncols=2)
    pts60, _ = _neck_pair(60)
    pts95, _ = _neck_pair(95)
    pts110, (dist, i, j) = _neck_pair(110)
    panels = [(pts60, "1. Bends grow", None), (pts95, "2. The neck narrows", None), (pts110, "3. A flood breaks through (cutoff)", "cut"),
              (pts110, "4. Deposition seals the loop: oxbow lake", "lake")]
    c110 = pts110.mean(axis=0)
    ext = pts110 - c110
    xl = (ext[:, 0].min() - 0.15, ext[:, 0].max() + 0.15)
    yl = (ext[:, 1].min() - 0.25, ext[:, 1].max() + 0.25)
    w110 = float(np.ptp(pts110[:, 0]))
    for ax, (pts, title, mode) in zip(axes.ravel(), panels):
        pts = (pts - pts.mean(axis=0)) * (w110 / float(np.ptp(pts[:, 0])))
        ax.set_aspect("equal")
        ax.set_xlim(*xl)
        ax.set_ylim(*yl)
        ax.axis("off")
        ax.set_title(title, loc="left", fontsize=10)
        if mode is None:
            ax.plot(pts[:, 0], pts[:, 1], color=C_WATER, lw=3.2)
        elif mode == "cut":
            ax.plot(pts[:, 0], pts[:, 1], color=C_WATER, lw=3.2)
            ax.plot([pts[i, 0], pts[j, 0]], [pts[i, 1], pts[j, 1]], color=C_RED, lw=4.5, solid_capstyle="round")
            mid = (pts[i] + pts[j]) / 2
            ax.annotate("new, shorter\nchannel", xy=mid, xytext=(mid[0] + 0.1, mid[1] - 0.18), fontsize=9.5, color=C_RED, weight="bold",
                        arrowprops=dict(arrowstyle="->", color=C_RED, lw=1.4), va="top")
        else:
            main = np.vstack([pts[: i + 1], pts[j:]])
            loop = pts[i: j + 1]
            ax.plot(main[:, 0], main[:, 1], color=C_WATER, lw=3.2)
            ax.plot(loop[:, 0], loop[:, 1], color=C_WATER_LIGHT, lw=5.5, solid_capstyle="round", zorder=2)
            ax.plot(loop[:, 0], loop[:, 1], color=C_WATER, lw=1.2, zorder=3)
            for k in (i, j):
                ax.plot(*pts[k], "s", color=C_BROWN, ms=7, zorder=4)
            top = loop[np.argmax(loop[:, 1])]
            ax.annotate("oxbow lake", xy=top, xytext=(top[0] + 0.35, top[1] - 0.05), fontsize=9.5, color="#0b4f8a", weight="bold",
                        arrowprops=dict(arrowstyle="->", color="#0b4f8a", lw=1.4), va="center")
            ax.text(pts[i][0] - 0.1, pts[i][1] - 0.12, "sediment\nplugs", fontsize=9, color=C_BROWN, ha="right", va="top")
    fig.suptitle("How an oxbow lake forms (plan view, flow left to right)", fontsize=11.5, weight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    figs.save(fig, "oxbow",
              alt="Four plan-view panels in order: a meandering channel whose bends grow, a neck of land narrowing between two bends, a flood cutting a short new channel through the neck, and the abandoned loop sealed by sediment as an oxbow lake.",
              label="Oxbow lake formation sequence", note="Each panel is computed from the same meander curve with increasing bend angle; the cutoff joins the two nearest points across the neck.",
              generator="fw_course.lessons.channel_floodplain_landforms._oxbow_figure")


def _floodplain_figure(figs) -> None:
    fig, ax = figs.new(8, 6)
    x = np.linspace(-300, 300, 1500)
    ch_half = 14.0
    ax_ = np.abs(x)

    def smooth(u):
        return 0.5 - 0.5 * np.cos(np.pi * np.clip(u, 0, 1))

    s0 = 1.0 - 2.4 * (ax_ / 255.0) ** 2                       # floodplain dips toward the valley walls
    levee = 2.4 * np.exp(-((ax_ - ch_half - 14) / 13.0) ** 2)
    breach = 1 - 0.85 * np.exp(-((x - (ch_half + 14)) / 5.0) ** 2)   # a gap in the right levee crest
    ground = s0 + levee * np.where(x > 0, breach, 1.0)
    ground = ground - np.where(ax_ < ch_half, 3.6 * np.cos(np.pi * x / (2 * ch_half)) ** 2, 0.0)
    splay = np.where(x > ch_half + 12, 1.4 * np.exp(-((x - (ch_half + 12)) / 60.0)), 0.0) * (x < 175)
    ground = ground + splay
    riser = smooth((x + 186) / -8.0)                           # 1 on the terrace side, 0 on the floodplain side
    terrace_level = 6.0
    ground = np.where(x < -180, np.maximum(ground, 0) * 0 + terrace_level + 0.003 * (x + 180) * 0, ground)
    ground = np.where((x >= -186) & (x < -178), s0[np.argmin(np.abs(x + 178))] + (terrace_level - s0[np.argmin(np.abs(x + 178))]) * (1 - smooth((x + 186) / 8.0)), ground)
    ground = np.where(x < -250, terrace_level + (-250 - x) * 0.3, ground)
    ground = np.where(x > 255, s0[np.argmin(np.abs(x - 255))] + (x - 255) * 0.3, ground)
    base = -9
    ax.fill_between(x, base, ground, color="#d9c89a", ec=C_BROWN, lw=1.6)
    water_level = 0.0
    ax.fill_between(x, ground, water_level, where=(ax_ < ch_half) & (ground < water_level), color=C_WATER)
    m = (x > ch_half + 14) & (x < 175)
    ax.fill_between(x[m], (ground - splay)[m], ground[m], where=(splay[m] > 0.03), color=C_ORANGE, alpha=0.4, ec="none")
    m2 = (x > 150) & (x < 255)
    ax.fill_between(x[m2], ground[m2] - 0.9, ground[m2], color="#5a7d5a", alpha=0.6, ec="none")
    ax.set_ylim(-9, 17)
    ax.set_xlim(-310, 310)

    def at(xv):
        return float(ground[np.argmin(np.abs(x - xv))])

    def lab(text, xy, xytext, color=C_INK):
        ax.annotate(text, xy=xy, xytext=xytext, fontsize=9.5, color=color, weight="bold", ha="center",
                    arrowprops=dict(arrowstyle="->", color=color, lw=1.3),
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.92))

    lab("channel", (0, at(0) + 0.3), (0, 11.5), "#0b4f8a")
    lab("natural levee", (-ch_half - 14, at(-ch_half - 14)), (-85, 10.0), C_BROWN)
    lab("crevasse splay\n(levee breached)", (75, at(75)), (95, 8.4), "#a34700")
    lab("backswamp\n(fine silt, clay)", (215, at(215) - 0.4), (215, 7.0), "#2d5a2d")
    lab("floodplain", (-100, at(-100)), (-110, 5.0), "#2d5a2d")
    lab("river terrace\n(old floodplain)", (-215, at(-215)), (-205, 13.0), C_PURPLE)
    lab("valley wall", (285, at(285)), (270, 14.0), C_INK)
    ax.set_xlabel("Distance across the valley (m); heights exaggerated")
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_title("A river valley cross-section and its floodplain landforms")
    figs.save(fig, "floodplain",
              alt="Cross-section of a river valley: a central channel flanked by low natural levees, a sand lobe called a crevasse splay on the right where a levee was breached, a low backswamp near the right valley wall, a flat floodplain, and a higher river terrace on the left.",
              label="Floodplain landforms in cross-section", note="Levees are the highest parts of the floodplain; backswamps are the lowest; a terrace is an older, higher floodplain level.",
              generator="fw_course.lessons.channel_floodplain_landforms._floodplain_figure")


def _fan_delta_figure(figs) -> None:
    fig, axes = figs.new(8, 6, nrows=2, ncols=1)
    # alluvial fan
    ax = axes[0]
    ax.set_xlim(-6, 6)
    ax.set_ylim(-0.3, 5.6)
    ax.add_patch(Rectangle((-6, 4.0), 12, 1.6, fc="#9a9a9a", ec="none"))
    ax.text(-5.8, 5.2, "mountain front (steep rock)", fontsize=9.5, color="white", va="center", weight="bold")
    ax.add_patch(Rectangle((-6, -0.3), 12, 4.3, fc="#efe6c9", ec="none"))
    th = np.linspace(math.radians(235), math.radians(305), 60)
    apex = np.array([0.0, 4.0])
    for rad in (1.2, 2.2, 3.2, 3.9):
        ax.plot(apex[0] + rad * np.cos(th), apex[1] + rad * np.sin(th), color=C_BROWN, lw=1.2, ls=":")
    xs = np.concatenate([[apex[0]], apex[0] + 3.9 * np.cos(th), [apex[0]]])
    ys = np.concatenate([[apex[1]], apex[1] + 3.9 * np.sin(th), [apex[1]]])
    ax.fill(xs, ys, color=C_SAND, ec=C_BROWN, lw=1.8, alpha=0.95)
    for a in (245, 262, 280, 297):
        ar = math.radians(a)
        ax.plot([0, 3.7 * math.cos(ar)], [4.0, 4.0 + 3.7 * math.sin(ar)], color=C_WATER, lw=1.6)
    ax.plot([0, 0], [4.0, 5.6], color=C_WATER, lw=4)
    ax.plot(*apex, "o", color=C_RED, ms=8, zorder=5)
    ax.annotate("apex at the canyon mouth", xy=(0, 4.0), xytext=(1.8, 4.8), fontsize=9.5, color=C_RED, weight="bold", arrowprops=dict(arrowstyle="->", color=C_RED))
    ax.text(3.3, 1.2, "alluvial fan:\nfan-shaped deposit on\na flat plain", fontsize=9.5, weight="bold", color="#6b4a1a")
    ax.axis("off")
    ax.set_title("Alluvial fan (plan view)", loc="left", fontsize=11)
    # delta
    ax = axes[1]
    ax.set_xlim(-6, 6)
    ax.set_ylim(-0.3, 5.6)
    ax.add_patch(Rectangle((-6, 3.2), 12, 2.4, fc="#bfdcb0", ec="none"))
    ax.add_patch(Rectangle((-6, -0.3), 12, 3.5, fc=C_WATER_LIGHT, ec="none"))
    ax.text(-5.8, 0.3, "lake or sea (slow, standing water)", fontsize=9.5, color="#0b4f8a", weight="bold")
    th = np.linspace(math.radians(225), math.radians(315), 60)
    apex = np.array([0.0, 3.4])
    xs = np.concatenate([[apex[0] - 0.5], apex[0] + 2.8 * np.cos(th), [apex[0] + 0.5]])
    ys = np.concatenate([[apex[1] + 0.2], apex[1] + 2.8 * np.sin(th), [apex[1] + 0.2]])
    ax.fill(xs, ys, color=C_SAND, ec=C_BROWN, lw=1.8)
    ax.plot([0, 0], [3.4, 5.6], color=C_WATER, lw=4)
    for a in (238, 258, 270, 282, 302):
        ar = math.radians(a)
        ax.plot([0, 2.6 * math.cos(ar)], [3.4, 3.4 + 2.6 * math.sin(ar)], color=C_WATER, lw=2)
    ax.text(3.0, 2.3, "delta:\nsediment dropped where\nthe river meets still water", fontsize=9.5, weight="bold", color="#6b4a1a")
    ax.annotate("distributaries", xy=(-0.74, 2.2), xytext=(-5.4, 2.4), fontsize=9.5, color="#0b4f8a", weight="bold", arrowprops=dict(arrowstyle="->", color="#0b4f8a"))
    ax.axis("off")
    ax.set_title("Delta (plan view)", loc="left", fontsize=11)
    fig.tight_layout()
    figs.save(fig, "fan-delta",
              alt="Two plan views. Top: an alluvial fan, a sand-coloured fan-shaped deposit with branching channels spreading from an apex at a canyon mouth in a mountain front onto a flat plain. Bottom: a delta, a triangular deposit with distributary channels where a river enters a lake or sea.",
              label="Alluvial fan and delta", note="Both are fan-like deposits made where flowing water suddenly loses speed; a fan builds on land at a mountain front, a delta where a river enters standing water.",
              generator="fw_course.lessons.channel_floodplain_landforms._fan_delta_figure")


# ---------------------------------------------------------------- build
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The bend diagram shows where the water is deepest, the sequence shows how a loop becomes a lake, and the valley and mouth sketches place the other deposits.")

    ch0, v0, drop0, removed0 = 15.0, 9.0, 18, 4.5
    s_before = D.sinuosity(ch0, v0)
    s_after = sinuosity_after_cutoff(ch0, v0, removed0)
    g_before = D.gradient_per_km(drop0, 0, ch0)
    g_after = D.gradient_per_km(drop0, 0, ch0 - removed0)
    ex.facts = {"channel_km": ch0, "valley_km": v0, "removed_km": removed0, "sinuosity_before": s_before,
                "sinuosity_after": s_after, "gradient_before": g_before, "gradient_after": g_after}
    _bend_figure(ctx.figs, 80, 4.4, 14)
    _oxbow_figure(ctx.figs)
    _floodplain_figure(ctx.figs)
    _fan_delta_figure(ctx.figs)

    ex.worked_examples.append(worked_example(
        "What a cutoff does to a river",
        f"A meandering reach is {ch0:g} km long along its channel and {v0:g} km long in a straight line down the valley, and the water surface drops {drop0} m along it. "
        f"A flood cuts through a neck and the new, shorter channel removes {removed0:g} km of channel length. Sinuosity = channel length / valley length; sinuosity below 1.1 is straight, from 1.1 to 1.5 is sinuous and above 1.5 is meandering. "
        "Find the sinuosity and the channel gradient before and after the cutoff.",
        [f"Before: sinuosity = {ch0:g} / {v0:g} = {s_before:.2f}, which is above 1.5, so the reach is meandering. Gradient = {drop0} m / {ch0:g} km = {g_before:.1f} m/km.",
         f"The cutoff removes {removed0:g} km, so the new channel length is {ch0:g} - {removed0:g} = {ch0 - removed0:g} km. The valley length does not change.",
         f"After: sinuosity = {ch0 - removed0:g} / {v0:g} = {s_after:.2f}, so the reach is now sinuous rather than meandering.",
         f"The same {drop0} m drop now happens over {ch0 - removed0:g} km, so the gradient rises to {drop0} / {ch0 - removed0:g} = {g_after:.2f} m/km, a steeper slope.",
         "The abandoned loop is no longer on the main flow; deposition seals its ends and it becomes an oxbow lake."],
        cite_terms=["oxbow lake", "meander cutoff", "sinuosity"],
        computed={"kind": "flood_sinuosity_after_cutoff", "inputs": {"channel_km": ch0, "valley_km": v0, "removed_km": removed0}, "answer": s_after}))

    # ---- calc-1: point bar (match)
    idx = {r["term"]: i for i, r in enumerate(LAND_ROWS)}
    ex.checkpoints.append(match_item(f"{SLUG}-calc-1", "Name the landform", LAND_ROWS, idx["Point bar"], rng,
                                     lead="Which channel or floodplain landform fits this description?", cite_terms=["point bar", "cut bank"]))

    # ---- calc-2: crevasse splay (match)
    ex.checkpoints.append(match_item(f"{SLUG}-calc-2", "Name the landform", LAND_ROWS, idx["Crevasse splay"], rng,
                                     lead="Which channel or floodplain landform fits this description?", cite_terms=["crevasse splay", "levee"]))

    # ---- calc-3: thalweg soundings -> cut bank
    pos = [0, 10, 20, 30, 40, 50, 60]
    dep = [0.3, 0.8, 1.4, 2.2, 3.4, 4.1, 3.5]
    side = cut_bank_side(pos, dep)
    other = "left" if side == "right" else "right"
    sounds = ", ".join(f"{p} m: {d} m" for p, d in zip(pos, dep))
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-3", "Which bank is the cut bank?",
        f"At a bend a river is {pos[-1]} m wide. Water depths were sounded at distances from the LEFT bank (distance: depth): {sounds}. The thalweg is the line of deepest water, and it lies nearer the cut bank. Which statement fits?",
        f"The {side} bank is the cut bank and the point bar is on the {other} side.",
        [(f"The {other} bank is the cut bank and the point bar is on the {side} side.", "Reversed: the deepest water is next to the cut bank, and the shallow side is where the point bar builds."),
         ("Both banks are cut banks, because the channel is deep in the middle.", "The deepest sounding is not in the middle, and a bend has one eroding bank and one depositing bank."),
         ("Both banks are point bars, because the water is shallow at each bank.", "A bend has a depositing inside bank and an eroding outside bank; the soundings are deepest on one side.")],
        f"The deepest sounding ({max(dep)} m) is at {pos[dep.index(max(dep))]} m from the left bank, nearer the {side} bank. The thalweg lies nearer the cut bank, so the {side} bank is the cut bank, and the shallow {other} side is the point bar.",
        "application", rng, computed={"kind": "flood_cut_bank_side", "inputs": {"positions_m": pos, "depths_m": dep}, "answer": side},
        cite_terms=["thalweg", "cut bank", "point bar"]))

    # ---- calc-4: oxbow formation order
    events = ["Meander bends grow as outer banks erode and inner banks build up.",
              "Erosion narrows the neck of land between two bends.",
              "A flood or continued erosion breaks through the neck, giving the river a shorter channel (a cutoff).",
              "Deposition seals the ends of the abandoned loop, leaving an oxbow lake."]
    perm = list(range(4))
    rng.shuffle(perm)                         # perm[k] = true-order index shown as label k+1
    if perm == [0, 1, 2, 3]:
        raise Refuse("shuffle returned the true order")
    label_of = {true_idx: k + 1 for k, true_idx in enumerate(perm)}
    true_seq = [label_of[t] for t in range(4)]
    swap_cd = [label_of[0], label_of[1], label_of[3], label_of[2]]
    swap_ab = [label_of[1], label_of[0], label_of[2], label_of[3]]
    rev = [label_of[t] for t in (3, 2, 1, 0)]
    fm = lambda seq: ", ".join(str(v) for v in seq)
    assert len({fm(true_seq), fm(swap_cd), fm(swap_ab), fm(rev)}) == 4
    listing = " ".join(f"({k + 1}) {events[perm[k]]}" for k in range(4))
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-4", "Order the oxbow sequence",
        f"Four steps in the formation of an oxbow lake are listed out of order. {listing} Which order, from first to last, is correct?",
        fm(true_seq),
        [(fm(swap_cd), "Put the lake before the cutoff; the loop can only be sealed off after the river has broken through the neck."),
         (fm(swap_ab), "The neck can only narrow after the bends have grown large enough to approach each other."),
         (fm(rev), "Reversed the whole sequence; an oxbow lake is the end product, not the start.")],
        "Bends grow, the neck narrows, a flood cuts through the neck, and sediment seals the abandoned loop into an oxbow lake.",
        "application", rng, computed={"kind": "table:oxbow_order", "answer": true_seq},
        cite_terms=["oxbow lake", "meander cutoff"]))

    # ---- calc-5: river terrace (match)
    ex.checkpoints.append(match_item(f"{SLUG}-calc-5", "Name the landform", LAND_ROWS, idx["River terrace"], rng,
                                     lead="Which valley landform fits this description?", cite_terms=["terrace", "floodplain"]))

    # ---- calc-6: fan vs delta (transfer)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-6", "Where the water slows",
        "A steep mountain stream leaves a narrow canyon and flows out onto a wide, flat, dry basin. The channel spreads, the flow slows and its carrying capacity drops, and the stream dumps its sediment in a cone-shaped deposit whose point (apex) is at the canyon mouth. What landform is being built?",
        "An alluvial fan",
        [("A delta", "A delta forms where a river enters standing water such as a lake or sea, not onto dry land at a mountain front."),
         ("A natural levee", "A levee is a ridge built beside a channel during floods, not a cone spreading from a canyon mouth."),
         ("An oxbow lake", "An oxbow lake is a cut-off meander loop, not a sediment cone.")],
        "A fan-shaped deposit with its apex at the mouth of a confined valley, formed on land when flow spreads and slows, is an alluvial fan.",
        "transfer", rng, computed={"kind": "table:landform_by_setting", "answer": "alluvial fan"},
        cite_terms=["alluvial fan", "delta", "capacity"]))

    # ---- calc-7: sinuosity after a cutoff
    ch7, v7, rem7 = 20.0, 12.5, 4.0
    a7 = sinuosity_after_cutoff(ch7, v7, rem7)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-7", "Sinuosity after a cutoff",
        f"A reach has a channel length of {ch7:g} km and a straight-line valley length of {v7:g} km. A neck cutoff shortens the channel by {rem7:g} km. What is the sinuosity afterwards? (Sinuosity = channel length / valley length. Round to 2 decimals.)",
        a7, [(D.sinuosity(ch7, v7), "Gave the sinuosity before the cutoff; the cutoff shortens the channel, so the ratio falls."),
             (D.sinuosity(ch7 + rem7, v7), "Added the removed length instead of subtracting it; a cutoff makes the channel shorter."),
             (rem7 / v7, "Divided only the removed length by the valley length; the whole remaining channel length goes on top.")],
        lambda v: f"{v:.2f}", f"New channel length = {ch7:g} - {rem7:g} = {ch7 - rem7:g} km; sinuosity = {ch7 - rem7:g} / {v7:g} = {a7:.2f}.",
        "application", rng, computed={"kind": "flood_sinuosity_after_cutoff", "inputs": {"channel_km": ch7, "valley_km": v7, "removed_km": rem7}, "answer": a7},
        cite_terms=["meander cutoff", "sinuosity", "oxbow lake"]))
    return ex
