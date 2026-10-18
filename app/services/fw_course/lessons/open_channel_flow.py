"""fw-open-channel-flow: hydraulic radius, wetted perimeter, roughness, Manning and continuity.

Scope 3.f.iii (mathematical relationships describing open-channel flow). Facts are supported by:
  * Wikipedia "Manning formula": v = (1/n) R^(2/3) S^(1/2) in SI (v in m/s, R in m, S in m/m); n
    depends on surface roughness; the Strickler coefficient is Ks = 1/n and runs from about 20 m^(1/3)/s
    (rough stone) to 80 m^(1/3)/s (smooth concrete); the discharge formula Q = A v combines with it;
    a larger hydraulic radius means a higher velocity, all else equal.
  * Wikipedia "Wetted perimeter": the length of the channel boundary in contact with the water in a
    cross-section (the bed and the sides).
  * Wikipedia "Discharge (hydrology)": Q = A x mean velocity.
Judgement call for a human check: "for a given area the semicircle has the smallest wetted perimeter
and so the largest hydraulic radius" is standard geometry/hydraulics but is not stated in the sources.
Figures: equal-area channel shapes with the wetted perimeter highlighted; their computed discharge; a
reach that narrows (continuity).
"""
from __future__ import annotations

import math

from matplotlib.patches import Arc, FancyArrowPatch, Polygon, Rectangle, Wedge

from app.services.fw_course import derive as D
from app.services.fw_course.common import (
    C_BROWN, C_GREEN, C_INK, C_ORANGE, C_PURPLE, C_RED, C_SAND, C_WATER, C_WATER_LIGHT,
    BuildCtx, LessonExtras, Refuse, checkpoint, fnum, match_item, numeric_choices, worked_example,
)
from app.services.fw_course.derive import derive

SLUG = "fw-open-channel-flow"


@derive("ocf_semicircle_geometry")
def semicircle_geometry(area: float) -> list:
    """[radius, wetted perimeter, hydraulic radius] of a semicircular channel flowing full."""
    r = math.sqrt(2.0 * area / math.pi)
    p = math.pi * r
    return [r, p, area / p]


@derive("ocf_rect_hydraulic_radius")
def rect_hydraulic_radius(width: float, depth: float) -> float:
    return D.hydraulic_radius(D.channel_area(width, depth), D.rect_wetted_perimeter(width, depth))


@derive("ocf_velocity_ratio_from_n")
def velocity_ratio_from_n(n_fast: float, n_slow: float, R: float = 1.0, S: float = 0.0004) -> float:
    """v(channel with n_fast) / v(channel with n_slow) at the same R and S (n_fast < n_slow)."""
    return D.manning_velocity_si(n_fast, R, S) / D.manning_velocity_si(n_slow, R, S)


def _gap(key: float, wrongs: list[float], rel: float = 0.03) -> None:
    for w in wrongs:
        if abs(w - key) <= rel * max(abs(key), 1e-9):
            raise Refuse(f"distractor {w} is too close to key {key}")


GLOSSARY = [
    {"term": "Wetted perimeter", "group": "geometry",
     "desc": "The length of the channel boundary (bed and banks) that is in contact with the water in a cross-section."},
    {"term": "Hydraulic radius", "group": "geometry",
     "desc": "The cross-sectional area of the flow divided by its wetted perimeter."},
    {"term": "Manning roughness coefficient (n)", "group": "friction",
     "desc": "A number that is larger for rougher beds and banks, which slow the flow."},
    {"term": "Channel slope (S)", "group": "friction",
     "desc": "The drop in elevation per unit length of channel, in m per m, that drives the water downhill."},
    {"term": "Continuity", "group": "geometry",
     "desc": "For steady flow with no water added or lost, discharge Q = A x v is the same at every cross-section along the reach."},
]


# ----------------------------------------------------------------------------- figures
def _shapes(figs, A, shapes) -> None:
    """shapes: list of dicts with kind, label, P, R (all computed). Equal area A, one row each."""
    fig, ax = figs.new(8, 6)
    ax.set_aspect("equal")
    ax.axis("off")
    row_h = 5.8
    slot = 12.0
    for i, s in enumerate(shapes):
        y0 = -i * row_h
        if s["kind"] == "rect":
            w, d = s["w"], s["d"]
            x = (slot - w) / 2
            ax.add_patch(Rectangle((x, y0 - d), w, d, facecolor=C_WATER_LIGHT, edgecolor="none", zorder=2))
            ax.plot([x, x, x + w, x + w], [y0, y0 - d, y0 - d, y0], color=C_ORANGE, lw=4.5, solid_capstyle="round", zorder=4)
            ax.plot([x, x + w], [y0, y0], color=C_WATER, lw=1.5, ls="--", zorder=3)
            ax.add_patch(Rectangle((x - 1.2, y0 - d - 0.5), 1.2, d + 1.4, color=C_SAND, zorder=1))
            ax.add_patch(Rectangle((x + w, y0 - d - 0.5), 1.2, d + 1.4, color=C_SAND, zorder=1))
            ax.add_patch(Rectangle((x, y0 - d - 0.5), w, 0.5, color=C_BROWN, zorder=1))
        else:
            r = s["r"]
            x = (slot - 2 * r) / 2
            cx = x + r
            ax.add_patch(Wedge((cx, y0), r + 0.5, 180, 360, facecolor=C_BROWN, edgecolor="none", zorder=1))
            ax.add_patch(Rectangle((x - 1.2, y0 - r), 1.2, r + 0.9, color=C_SAND, zorder=0))
            ax.add_patch(Rectangle((x + 2 * r, y0 - r), 1.2, r + 0.9, color=C_SAND, zorder=0))
            ax.add_patch(Wedge((cx, y0), r, 180, 360, facecolor=C_WATER_LIGHT, edgecolor="none", zorder=2))
            ax.add_patch(Arc((cx, y0), 2 * r, 2 * r, theta1=180, theta2=360, color=C_ORANGE, lw=4.5, zorder=4))
            ax.plot([x, x + 2 * r], [y0, y0], color=C_WATER, lw=1.5, ls="--", zorder=3)
        ax.text(slot + 2.2, y0 - 1.5, f"{s['label']}\nA = {A:g} m2\nP = {s['P']:.1f} m\nR = {s['R']:.2f} m",
                ha="left", va="center", fontsize=11, weight="bold", color=C_INK, linespacing=1.35)
    ax.plot([], [], color=C_ORANGE, lw=4.5, label="orange = wetted perimeter (bed and banks touched by water)")
    ax.set_xlim(-1.8, slot + 11.5)
    ax.set_ylim(-(len(shapes) - 1) * row_h - 4.6, 1.2)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.04), frameon=False, fontsize=10)
    ax.set_title("Three channels, the same area: how much boundary touches the water?", pad=10, fontsize=11)
    figs.save(fig, "shapes",
              alt="Three channel cross-sections of equal area drawn to the same scale: a wide shallow rectangle, a narrow deep rectangle and a semicircle, each with its wetted perimeter highlighted in thick orange and labelled with area, perimeter and hydraulic radius.",
              label="Equal area, different wetted perimeter",
              note="The orange line is the wetted perimeter; for the same area, a shorter wetted perimeter gives a larger hydraulic radius.",
              generator="fw_course.lessons.open_channel_flow._shapes")


def _discharge_bars(figs, rows, n, S, A) -> None:
    fig, ax = figs.new(8, 6)
    labels = [r["label"] for r in rows]
    cols = [C_RED, C_PURPLE, C_GREEN]
    hatches = ["//", "..", ""]
    bars = ax.bar(labels, [r["Q"] for r in rows], color=cols, width=0.55, edgecolor=C_INK, hatch=None)
    for b, h in zip(bars, hatches):
        b.set_hatch(h)
    for b, r in zip(bars, rows):
        ax.text(b.get_x() + b.get_width() / 2, r["Q"] + 0.5, f"Q = {r['Q']:.1f} m3/s\nv = {r['v']:.2f} m/s",
                ha="center", va="bottom", fontsize=10, weight="bold")
    ax.set_ylim(0, max(r["Q"] for r in rows) * 1.28)
    ax.set_ylabel("Discharge Q (m3/s)")
    ax.set_title(f"Same area ({A:g} m2), same n = {n}, same slope S = {S}")
    figs.save(fig, "discharge",
              alt=f"Bar chart of the discharge each of three equal-area channels would carry with the same roughness and slope: the wide shallow channel carries least, the deep rectangle more, and the semicircle most.",
              label="Which shape carries the most water?",
              note="With area, roughness and slope all equal, the shape with the largest hydraulic radius is fastest and carries the most discharge.",
              generator="fw_course.lessons.open_channel_flow._discharge_bars")


def _continuity(figs, s1, s2, Q) -> None:
    fig, ax = figs.new(8, 6)
    ax.set_aspect("equal")
    ax.axis("off")
    d = s1["d"]
    xs = {1: 0.0, 2: s1["w"] + 9.5}
    for k, s in ((1, s1), (2, s2)):
        x0 = xs[k]
        ax.add_patch(Rectangle((x0, -d), s["w"], d, facecolor=C_WATER_LIGHT, edgecolor=C_WATER, lw=1.5, zorder=2))
        ax.add_patch(Rectangle((x0 - 1.0, -d - 0.5), 1.0, d + 1.5, color=C_SAND, zorder=1))
        ax.add_patch(Rectangle((x0 + s["w"], -d - 0.5), 1.0, d + 1.5, color=C_SAND, zorder=1))
        ax.add_patch(Rectangle((x0, -d - 0.5), s["w"], 0.5, color=C_BROWN, zorder=1))
        ax.text(x0 + s["w"] / 2, -d - 1.1, f"Section {k}\nA{k} = {s['A']:g} m2\nv{k} = {s['v']:.2f} m/s",
                ha="center", va="top", fontsize=10.5, weight="bold")
        arrow_len = 2.6 * s["v"]
        ax.add_patch(FancyArrowPatch((x0 + s["w"] / 2 - arrow_len / 2, -d / 2), (x0 + s["w"] / 2 + arrow_len / 2, -d / 2),
                                     arrowstyle="-|>", mutation_scale=18, lw=2.5, color=C_ORANGE, zorder=5))
        ax.text(x0 + s["w"] / 2, 0.45, f"width {s['w']:g} m", ha="center", fontsize=10)
    mid = (xs[1] + s1["w"] + xs[2]) / 2
    ax.text(mid, -d / 2, "reach narrows\n(no water added or lost)", ha="center", va="center", fontsize=9.5, color=C_INK)
    ax.text((xs[1] + xs[2] + s2["w"]) / 2, 2.1, f"Continuity: Q = A1 x v1 = A2 x v2 = {Q:.1f} m3/s at every section",
            ha="center", fontsize=10.5, weight="bold", color=C_ORANGE)
    ax.set_xlim(-1.5, xs[2] + s2["w"] + 1.5)
    ax.set_ylim(-d - 4.0, 3.0)
    ax.set_title("Continuity along a reach: smaller area, faster flow", pad=8)
    figs.save(fig, "continuity",
              alt=f"Two cross-sections of one reach with the same depth: a wide section with a slow velocity arrow and a narrower section with a longer, faster arrow, both carrying the same discharge of {Q:.1f} cubic metres per second.",
              label="Continuity: the same Q through a narrower section",
              note="The same discharge squeezed through a smaller area must move faster.",
              generator="fw_course.lessons.open_channel_flow._continuity")


# ----------------------------------------------------------------------------- build
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The shapes show what the wetted perimeter is; the bars show what it does to discharge; the last drawing shows continuity along a reach.")

    # ---- one set of equal-area channels
    A = 18.0
    n, S = 0.030, 0.001
    wide = {"kind": "rect", "w": 12.0, "d": 1.5, "label": "Wide, shallow", "depth_bottom": 1.5}
    deep = {"kind": "rect", "w": 6.0, "d": 3.0, "label": "Narrow, deep", "depth_bottom": 3.0}
    for s in (wide, deep):
        assert abs(D.channel_area(s["w"], s["d"]) - A) < 1e-9
        s["P"] = D.rect_wetted_perimeter(s["w"], s["d"])
        s["R"] = D.hydraulic_radius(A, s["P"])
    r, Psc, Rsc = semicircle_geometry(A)
    semi = {"kind": "semi", "r": r, "label": "Semicircle", "depth_bottom": r, "P": Psc, "R": Rsc}
    rows = []
    for s in (wide, deep, semi):
        s["v"] = D.manning_velocity_si(n, s["R"], S)
        s["Q"] = D.discharge(A, s["v"])
        rows.append(s)
    assert wide["Q"] < deep["Q"] < semi["Q"]
    # continuity reach for the figure: wide channel's discharge squeezed into a narrower section
    Qw = wide["Q"]
    sec1 = {"w": 12.0, "d": 1.5, "A": A, "v": wide["v"]}
    A2s = 12.0
    sec2 = {"w": 8.0, "d": 1.5, "A": A2s, "v": D.velocity_from_q(Qw, A2s)}
    _shapes(ctx.figs, A, [wide, deep, semi])
    _discharge_bars(ctx.figs, rows, n, S, A)
    _continuity(ctx.figs, sec1, sec2, Qw)
    ex.facts = {"A": A, "n": n, "S": S,
                "wide": {k: wide[k] for k in ("P", "R", "v", "Q")}, "deep": {k: deep[k] for k in ("P", "R", "v", "Q")},
                "semi": {k: semi[k] for k in ("P", "R", "v", "Q")}, "reach_v2": sec2["v"]}

    ex.worked_examples.append(worked_example(
        "Compare a wide channel with a deep one",
        f"Two rectangular channels each have a cross-sectional area of {A:g} m2, a Manning roughness n = {n} and a slope S = {S} m/m. "
        f"Channel W is {wide['w']:g} m wide and {wide['d']:g} m deep; Channel D is {deep['w']:g} m wide and {deep['d']:g} m deep. Which carries more discharge?",
        [f"Wetted perimeter is the bed plus the two banks, not the water surface: P(W) = {wide['w']:g} + 2 x {wide['d']:g} = {wide['P']:g} m and P(D) = {deep['w']:g} + 2 x {deep['d']:g} = {deep['P']:g} m.",
         f"Hydraulic radius is area divided by wetted perimeter: R(W) = {A:g} / {wide['P']:g} = {wide['R']:.2f} m and R(D) = {A:g} / {deep['P']:g} = {deep['R']:.2f} m.",
         f"Apply Manning in SI units, v = (1/n) x R^(2/3) x S^(1/2): v(W) = (1/{n}) x {wide['R']:.2f}^(2/3) x {S}^(1/2) = {wide['v']:.2f} m/s, and v(D) = {deep['v']:.2f} m/s.",
         f"Discharge is area times velocity: Q(W) = {A:g} x {wide['v']:.2f} = {wide['Q']:.1f} m3/s and Q(D) = {A:g} x {deep['v']:.2f} = {deep['Q']:.1f} m3/s.",
         f"Channel D carries more even though both have the same area, because its shorter wetted perimeter means less friction against the bed and banks.",
         f"A semicircle of the same area would be better still: its wetted perimeter is only {Psc:.1f} m, so R = {Rsc:.2f} m and Q = {semi['Q']:.1f} m3/s."],
        cite_terms=["Manning", "hydraulic radius", "wetted perimeter"],
        computed={"kind": "manning_velocity_si", "inputs": {"n": n, "R": wide["R"], "S": S}, "answer": wide["v"]}))

    # ---- calc-1: hydraulic radius of a rectangle
    W1, d1 = 6.0, 1.5
    A1 = D.channel_area(W1, d1)
    P1 = D.rect_wetted_perimeter(W1, d1)
    a1 = D.hydraulic_radius(A1, P1)                       # 1.00
    w1 = [(A1 / W1, "Used only the bed width as the wetted perimeter; the two banks touch the water too."),
          (A1 / (W1 + d1), "Counted only one bank; both banks are part of the wetted perimeter."),
          (A1 / (2 * (W1 + d1)), "Used the whole rectangle, including the water surface; the surface does not touch the channel, so it is not wetted perimeter.")]
    _gap(a1, [x for x, _ in w1])
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-1", "Hydraulic radius",
        f"A rectangular channel is {W1:g} m wide and flows {d1:g} m deep. Its wetted perimeter is the bed plus both banks (not the water surface). Hydraulic radius = cross-sectional area / wetted perimeter. What is the hydraulic radius (2 decimals)?",
        a1, w1, lambda x: f"{x:.2f} m",
        f"A = {W1:g} x {d1:g} = {A1:g} m2; P = {W1:g} + 2 x {d1:g} = {P1:g} m; R = {A1:g} / {P1:g} = {a1:.2f} m.",
        "application", rng, computed={"kind": "ocf_rect_hydraulic_radius", "inputs": {"width": W1, "depth": d1}, "answer": a1},
        cite_terms=["hydraulic radius", "wetted perimeter"]))

    # ---- calc-2: Manning velocity
    n2, R2, S2 = 0.025, 2.0, 0.0016
    a2 = D.manning_velocity_si(n2, R2, S2)                # 2.54
    w2 = [((1 / n2) * R2 * math.sqrt(S2), "Used R instead of R to the 2/3 power; the hydraulic radius is raised to the 2/3 power."),
          ((1 / n2) * R2 ** 1.5 * math.sqrt(S2), "Raised R to the 3/2 power; the exponent is 2/3, not 3/2."),
          ((1 / n2) * R2 ** (2 / 3) * S2, "Did not take the square root of the slope; the slope is raised to the 1/2 power.")]
    _gap(a2, [x for x, _ in w2])
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-2", "Apply Manning's equation",
        f"A channel has Manning n = {n2}, hydraulic radius R = {R2:g} m and slope S = {S2} m/m. Use the SI form v = (1/n) x R^(2/3) x S^(1/2), with v in m/s. What is the mean velocity (2 decimals)?",
        a2, w2, lambda x: f"{x:.2f} m/s",
        f"v = (1/{n2}) x {R2:g}^(2/3) x {S2}^(1/2) = 40 x {R2 ** (2 / 3):.4f} x 0.04 = {a2:.2f} m/s.",
        "application", rng, computed={"kind": "manning_velocity_si", "inputs": {"n": n2, "R": R2, "S": S2}, "answer": a2},
        cite_terms=["Manning", "velocity"]))

    # ---- calc-3: compare two equal-area channels (same n and S)
    X = (12.0, 2.0)
    Y = (6.0, 4.0)
    RX = rect_hydraulic_radius(*X)
    RY = rect_hydraulic_radius(*Y)
    QX = D.discharge(D.channel_area(*X), D.manning_velocity_si(0.03, RX, 0.001))
    QY = D.discharge(D.channel_area(*Y), D.manning_velocity_si(0.03, RY, 0.001))
    if not QY > 1.05 * QX:
        raise Refuse("channels too similar to key")
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-3", "Which channel carries more?",
        f"Channel X is a rectangle {X[0]:g} m wide and {X[1]:g} m deep. Channel Y is a rectangle {Y[0]:g} m wide and {Y[1]:g} m deep. Both have the same Manning n and the same slope. Which carries the greater discharge?",
        "Channel Y, because its hydraulic radius is larger",
        [("Channel X, because it is wider and so has more room for water",
          "Both have the same cross-sectional area; width alone does not set discharge. What matters is the hydraulic radius."),
         ("Both carry the same discharge, because the cross-sectional areas are equal",
          "Manning's velocity depends on the hydraulic radius, not on area alone, so equal areas can still carry different discharge."),
         ("Channel X, because its longer wetted perimeter puts more water in contact with the bed",
          "A longer wetted perimeter means more friction and a smaller hydraulic radius, so it slows the water.")],
        f"Both areas are {D.channel_area(*X):g} m2. R(X) = {D.channel_area(*X):g} / {D.rect_wetted_perimeter(*X):g} = {RX:.2f} m, R(Y) = {D.channel_area(*Y):g} / {D.rect_wetted_perimeter(*Y):g} = {RY:.2f} m. With n and S equal, the larger R gives the faster flow, so Y carries more.",
        "transfer", rng, computed={"kind": "table:manning_compare", "inputs": {"X": X, "Y": Y}, "answer": "Y"},
        cite_terms=["hydraulic radius", "Manning"]))

    # ---- calc-4: continuity
    A1c, v1c, A2c = 30.0, 0.80, 20.0
    Qc = D.discharge(A1c, v1c)
    a4 = D.velocity_from_q(Qc, A2c)                      # 1.20
    w4 = [(v1c * A2c / A1c, "Inverted the area ratio: a smaller area means a FASTER, not slower, flow."),
          (v1c, "Assumed the velocity stays the same; continuity says the velocity must rise when the area shrinks."),
          (Qc, "Gave the discharge (24 m3/s) instead of the velocity; velocity is discharge divided by the new area.")]
    _gap(a4, [x for x, _ in w4])
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-4", "Continuity in a reach",
        f"Water flows steadily down a reach with no water added or lost. At Section 1 the cross-sectional area is {A1c:g} m2 and the mean velocity is {v1c:.2f} m/s. Further down, the channel narrows to a cross-sectional area of {A2c:g} m2. Using continuity (Q = A x v is the same at both sections), what is the mean velocity at Section 2 (2 decimals)?",
        a4, w4, lambda x: f"{x:.2f} m/s",
        f"Q = {A1c:g} x {v1c:.2f} = {Qc:g} m3/s at Section 1; the same Q passes Section 2, so v2 = {Qc:g} / {A2c:g} = {a4:.2f} m/s.",
        "application", rng, computed={"kind": "velocity_from_q", "inputs": {"Q": Qc, "area": A2c}, "answer": a4},
        cite_terms=["continuity", "velocity", "discharge"]))

    # ---- calc-5: roughness ratio
    nP, nQ = 0.0125, 0.050
    a5 = velocity_ratio_from_n(nP, nQ)                    # 4.0
    w5 = [(nP / nQ, "Inverted the ratio: the smoother channel (smaller n) is the FASTER one."),
          (math.sqrt(nQ / nP), "Took the square root of the n ratio; velocity is proportional to 1/n, not 1/sqrt(n)."),
          ((nQ / nP) ** 2, "Squared the n ratio; velocity is proportional to 1/n, not 1/n squared.")]
    _gap(a5, [x for x, _ in w5])
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-5", "Smooth versus rough",
        f"Two channels have the same hydraulic radius and the same slope. Channel P is lined with smooth concrete (n = {nP}); Channel Q is lined with rough stone (n = {nQ:.3f}). Using Manning's equation, v = (1/n) x R^(2/3) x S^(1/2), how many times faster is the water in Channel P than in Channel Q?",
        a5, w5, lambda x: f"{x:.2f} times",
        f"R and S are identical, so v is proportional to 1/n: v(P) / v(Q) = n(Q) / n(P) = {nQ:.3f} / {nP} = {a5:.2f}.",
        "application", rng,
        computed={"kind": "ocf_velocity_ratio_from_n", "inputs": {"n_fast": nP, "n_slow": nQ}, "answer": a5},
        cite_terms=["roughness", "Manning"]))

    # ---- calc-6: match
    idx = {g["term"]: i for i, g in enumerate(GLOSSARY)}
    ex.checkpoints.append(match_item(f"{SLUG}-calc-6", "Name the term", GLOSSARY, idx["Wetted perimeter"], rng,
                                     cite_terms=["wetted perimeter"], level="recall"))

    # ---- calc-7: why wide and shallow is less efficient
    Aw = 18.0
    pw = D.rect_wetted_perimeter(12.0, 1.5)
    _, ps, _ = semicircle_geometry(Aw)
    if not (pw > ps and wide["Q"] < semi["Q"]):
        raise Refuse("wide channel must have the longer perimeter and smaller Q")
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-7", "Why is a wide, shallow channel less efficient?",
        "A wide, shallow rectangular channel and a semicircular channel have the same cross-sectional area, the same roughness n and the same slope. The semicircle carries more discharge. What is the reason?",
        "The wide channel has a longer wetted perimeter, so its hydraulic radius is smaller",
        [("The wide channel has a larger hydraulic radius, so the water loses more energy to friction",
          "A LARGER hydraulic radius means a faster flow, not a slower one; the wide channel's hydraulic radius is the smaller."),
         ("The wide channel has a smaller cross-sectional area, so less water fits through it",
          "The question says the areas are equal; the difference comes from the shape."),
         ("The wide channel must have a gentler slope, because wide channels are always flatter",
          "The question says the slopes are equal; shape, not slope, causes the difference.")],
        "With equal cross-sectional area, the wide, shallow channel has the longer wetted perimeter. A longer wetted perimeter gives a smaller hydraulic radius, R = A / P, and in Manning's equation the velocity (and so the discharge) rises with R^(2/3), so the wide channel carries less.",
        "transfer", rng, computed={"kind": "table:rule", "rule": "longer_wetted_perimeter_lower_R", "inputs": {"P_wide": pw, "P_semi": ps}},
        cite_terms=["wetted perimeter", "hydraulic radius", "Manning"]))
    return ex
