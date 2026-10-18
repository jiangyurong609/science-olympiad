"""fw-hydraulic-head-darcy: hydraulic head, hydraulic gradient, flow direction and Darcy's law.

Scope 3.g.iii (hydraulic gradient and groundwater flow); the potentiometric surface also appears in
3.g.ii. Supported by the local source pages Hydraulic_head, Darcy's_law, Hydraulic_conductivity and
Artesian_aquifer (Wikipedia):
  * hydraulic head h = elevation head z + pressure head p (a length, measured in a well);
  * groundwater flows from high hydraulic head to low hydraulic head, NOT simply from high pressure to
    low pressure, because elevation head is part of the total;
  * Darcy's law: specific discharge q = K i, discharge Q = K i A, average linear (seepage) velocity
    v = K i / n, where i = (h1 - h2) / L;
  * the potentiometric surface is the level to which water rises in tightly cased wells.
Convention used everywhere: i = head difference / straight-line distance between the two wells.
"""
from __future__ import annotations

import numpy as np
from matplotlib.patches import Polygon, Rectangle, FancyArrowPatch

from app.services.fw_course import derive as D
from app.services.fw_course.common import (
    C_BROWN, C_CLAY, C_GREEN, C_INK, C_ORANGE, C_PURPLE, C_RED, C_SAND, C_WATER, C_WATER_LIGHT,
    BuildCtx, LessonExtras, Refuse, fnum, numeric_choices, checkpoint, worked_example,
)
from app.services.fw_course.derive import derive

SLUG = "fw-hydraulic-head-darcy"


@derive("hd_travel_time")
def travel_time(distance: float, velocity: float) -> float:
    """Time for water to move a distance at the seepage velocity: t = L / v."""
    return distance / velocity


@derive("hd_flow_from")
def flow_from(head_a: float, head_b: float) -> str:
    """Flow goes from the point of higher hydraulic head to the point of lower hydraulic head."""
    if head_a == head_b:
        raise ValueError("equal heads: no flow")
    return "A" if head_a > head_b else "B"


# ----------------------------------------------------------------------------- figures
def _well_pair(figs, zA, pA, zB, pB, L) -> None:
    hA, hB = D.hydraulic_head(zA, pA), D.hydraulic_head(zB, pB)
    dh = hA - hB
    fig, ax = figs.new(8, 6)
    xa, xb = 30, 30 + L
    xmax = xb + 38
    ax.set_xlim(-32, xmax)
    ax.set_ylim(-12, 80)
    gl = lambda x: 58 - 11 * x / 190.0
    zc = lambda x: zA - (zA - zB) * (x - xa) / L
    xs = np.linspace(-32, xmax, 200)
    ax.add_patch(Polygon([(-32, 0), (xmax, 0), (xmax, gl(xmax)), (-32, gl(-32))], fc=C_CLAY, ec="none", hatch="///", zorder=1, alpha=0.9))
    ax.add_patch(Polygon([(-32, zc(-32) - 4), (xmax, zc(xmax) - 4), (xmax, zc(xmax) + 4), (-32, zc(-32) + 4)],
                         fc=C_WATER_LIGHT, ec="#555555", hatch="ooo", lw=0.8, zorder=2))
    ax.plot(xs, gl(xs), color=C_BROWN, lw=2.6, zorder=6)
    ax.axhline(0, color=C_INK, lw=1.2, ls="--", zorder=3)
    ax.text((xa + xb) / 2, 1.8, "datum (z = 0)", ha="center", fontsize=9, color=C_INK, zorder=8)
    for x, z, h, name in ((xa, zA, hA, "Well A"), (xb, zB, hB, "Well B")):
        ax.add_patch(Rectangle((x - 1.8, z), 3.6, gl(x) + 3 - z, fc="white", ec=C_INK, lw=1.6, zorder=7))
        ax.add_patch(Rectangle((x - 1.8, z), 3.6, h - z, fc=C_WATER, ec="none", zorder=8))
        ax.plot([x - 6, x + 6], [h, h], color=C_PURPLE, lw=2, zorder=9)
        ax.text(x, gl(x) + 6.5, name, ha="center", fontsize=10, weight="bold")
        ax.plot([x], [z], marker="s", color=C_ORANGE, ms=7, zorder=9)
    ax.plot([xa, xb + 8], [hA, hA], color=C_PURPLE, lw=1.3, ls=":", zorder=9)

    def dim(x, y0, y1, text, color, tx, ha, ty=None):
        ax.annotate("", xy=(x, y1), xytext=(x, y0), arrowprops=dict(arrowstyle="<->", color=color, lw=1.6), zorder=10)
        ax.text(tx, (y0 + y1) / 2 if ty is None else ty, text, color=color, ha=ha, va="center", fontsize=9.5, weight="bold", zorder=11,
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9))

    dim(xa + 12, 0, zA, f"z = {zA} m", C_BROWN, xa + 14, "left")
    dim(xa + 12, zA, hA, f"p = {pA} m", C_WATER, xa + 14, "left")
    dim(xa - 12, 0, hA, f"h = {hA} m", C_INK, xa - 14, "right")
    dim(xb - 12, 0, zB, f"z = {zB} m", C_BROWN, xb - 14, "right", ty=12)
    dim(xb - 12, zB, hB, f"p = {pB} m", C_WATER, xb - 14, "right")
    dim(xb + 12, 0, hB, f"h = {hB} m", C_INK, xb + 14, "left")
    dim(xb + 8, hB, hA, f"Δh = {dh} m", C_PURPLE, xb + 10, "left")
    ax.annotate("", xy=(xb, -5.5), xytext=(xa, -5.5), arrowprops=dict(arrowstyle="<->", color=C_INK, lw=1.6))
    ax.text((xa + xb) / 2, -9.5, f"L = {L} m (straight-line distance between wells)", ha="center", fontsize=9.5, weight="bold")
    ax.add_patch(FancyArrowPatch((xa + 28, zc(xa + 28)), (xb - 28, zc(xb - 28)), arrowstyle="-|>", mutation_scale=18, lw=2.6, color=C_RED, zorder=10))
    ax.text((xa + xb) / 2, zc((xa + xb) / 2) + 6.2, "groundwater flow", color=C_RED, fontsize=9.5, weight="bold", ha="center", zorder=11,
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9))
    ax.set_ylabel("Height above the datum (m)")
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.set_title("Two wells in one aquifer: head = elevation head + pressure head")
    figs.save(fig, "well-pair",
              alt=f"Cross-section of two wells in a sloping aquifer: well A has elevation head {zA} metres plus pressure head {pA} metres for a head of {hA} metres and well B has {zB} plus {pB} for {hB} metres, {L} metres apart, with flow from A toward B.",
              label="A well pair and hydraulic head", note="Head is measured from a datum to the water level in each well; the pipe water level, not the pressure alone, shows which way water flows.",
              generator="fw_course.lessons.hydraulic_head_darcy._well_pair")


def _head_surface(x, y):
    return 70 - 0.03 * x - 0.04 * y


def _potentiometric_map(figs) -> dict:
    fig, ax = figs.new(8, 6)
    ax.set_xlim(0, 600)
    ax.set_ylim(0, 600)
    ax.set_aspect("equal")
    gx, gy = np.meshgrid(np.linspace(0, 600, 61), np.linspace(0, 600, 61))
    H = _head_surface(gx, gy)
    levels = list(range(36, 69, 4))
    cs = ax.contour(gx, gy, H, levels=levels, colors=C_PURPLE, linewidths=1.5)
    ax.clabel(cs, fmt="%d m", fontsize=9, inline=True, inline_spacing=6)
    wells = {"W1": (100, 100), "W2": (400, 500), "W3": (100, 400), "W4": (400, 100), "W5": (500, 150), "W6": (500, 250)}
    heads = {}
    offs = {"W1": (-98, -6), "W2": (14, 10), "W3": (12, 10), "W4": (12, -34), "W5": (-96, 10), "W6": (-92, -34)}
    for name, (x, y) in wells.items():
        h = float(_head_surface(x, y))
        heads[name] = round(h, 1)
        ax.plot(x, y, marker="o", ms=8, mfc="white", mec=C_INK, mew=2, zorder=5)
        ax.text(x + offs[name][0], y + offs[name][1], f"{name}  {h:g} m", fontsize=9.5, weight="bold", zorder=6,
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#888888", lw=0.6))
    # flow arrows perpendicular to the contours (down the head gradient)
    for x, y in ((220, 90), (520, 380), (60, 240), (300, 420)):
        ax.add_patch(FancyArrowPatch((x, y), (x + 60, y + 80), arrowstyle="-|>", mutation_scale=16, lw=2.2, color=C_RED, zorder=4))
    ax.text(436, 316, "groundwater flow", color=C_RED, fontsize=9.5, weight="bold", rotation=53, ha="center",
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85), zorder=6)
    ax.plot([100, 400], [100, 500], color=C_INK, lw=1.4, ls="--", zorder=3)
    ax.text(262, 262, "W1 to W2: 500 m", fontsize=9, rotation=53, ha="center", va="bottom", color=C_INK,
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85), zorder=6)
    # scale bar and north arrow
    ax.plot([380, 580], [30, 30], color=C_INK, lw=3)
    ax.text(480, 42, "200 m", ha="center", fontsize=9)
    ax.add_patch(FancyArrowPatch((570, 505), (570, 565), arrowstyle="-|>", mutation_scale=16, lw=2, color=C_INK))
    ax.text(570, 575, "N", ha="center", fontsize=11, weight="bold")
    ax.set_xlabel("East (m)")
    ax.set_ylabel("North (m)")
    ax.set_title("Potentiometric surface from six wells (contours in metres)")
    figs.save(fig, "potentiometric-map",
              alt="Map of six wells with water-level elevations and purple contour lines of the potentiometric surface falling toward the upper right; red arrows cross the contours at right angles showing groundwater flow from high head to low head.",
              label="Potentiometric surface map", note="Contours join equal hydraulic head; flow crosses them at right angles, from high head toward low head.",
              generator="fw_course.lessons.hydraulic_head_darcy._potentiometric_map")
    return heads


# ----------------------------------------------------------------------------- lesson
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The first drawing splits head into elevation and pressure parts for two wells; the map then shows how contours of head reveal the flow direction.")

    # ---- worked example 1: a well pair (also the first figure)
    zA, pA, zB, pB, L1 = 20, 32, 6, 40, 150
    hA, hB = D.hydraulic_head(zA, pA), D.hydraulic_head(zB, pB)
    i1 = D.hydraulic_gradient(hA, hB, L1)
    K1 = 8
    q1 = D.darcy_flux(K1, i1)
    _well_pair(ctx.figs, zA, pA, zB, pB, L1)
    heads = _potentiometric_map(ctx.figs)
    ex.worked_examples.append(worked_example(
        "Which way does the water go, and how fast?",
        f"Well A taps an aquifer at an elevation of {zA} m, and water in the well stands {pA} m above that point. Well B, {L1} m away, taps the same aquifer at {zB} m, and its water stands {pB} m above that point. "
        f"The hydraulic conductivity is K = {K1} m/day. Find the flow direction, the hydraulic gradient and the specific discharge.",
        [f"Hydraulic head is elevation head plus pressure head, h = z + p. Well A: {zA} + {pA} = {hA} m. Well B: {zB} + {pB} = {hB} m.",
         f"Groundwater flows from high head to low head. {hA} m is larger than {hB} m, so water flows from Well A toward Well B, even though Well B has the larger pressure head ({pB} m against {pA} m).",
         f"The hydraulic gradient is the head difference divided by the straight-line distance. We use its size (magnitude) and let the direction come from step 2, high head to low head: i = ({hA} - {hB}) / {L1} = {hA - hB} / {L1} = {i1:.2f}, a drop of {i1 * 100:.0f} m of head every 100 m in the direction A to B.",
         f"Darcy's law gives the specific discharge: q = K i = {K1} m/day x {i1:.2f} = {q1:.2f} m/day.",
         "This is a flow per unit area; multiply by the cross-sectional area of the aquifer to get a volume per day, and divide by porosity to get the speed of the water itself."],
        cite_terms=["hydraulic head", "Darcy", "hydraulic gradient", "pressure head", "elevation head"],
        computed={"kind": "hydraulic_gradient", "inputs": {"h_high": hA, "h_low": hB, "distance": L1}, "answer": i1}))

    # ---- worked example 2: the map (potentiometric surface) through to travel time
    h1, h2 = heads["W1"], heads["W2"]
    Lm = 500
    i2 = D.hydraulic_gradient(h1, h2, Lm)
    K2, n2, thick, width = 20, 0.25, 12, 100
    area = thick * width
    Q2 = D.darcy_discharge(K2, i2, area)
    v2 = D.seepage_velocity(K2, i2, n2)
    t2 = travel_time(Lm, v2)
    ex.worked_examples.append(worked_example(
        "Use the potentiometric map",
        f"On the map, W1 has a head of {h1:g} m and W2 has a head of {h2:g} m; they lie {Lm} m apart along a line of flow. The aquifer has K = {K2} m/day and porosity {n2}. "
        f"It is {thick} m thick and the flow passes through a {width} m wide strip. Find the gradient, the discharge through the strip and the seepage velocity and travel time from W1 to W2.",
        [f"Flow runs from the higher head at W1 to the lower head at W2. The head difference is {h1:g} - {h2:g} = {h1 - h2:g} m over {Lm} m, so i = {h1 - h2:g} / {Lm} = {i2:.2f} (the size of the gradient; the direction is from high head W1 to low head W2).",
         f"The cross-sectional area is the thickness times the width: A = {thick} x {width} = {fnum(area)} m^2.",
         f"Discharge: Q = K i A = {K2} x {i2:.2f} x {fnum(area)} = {fnum(Q2)} m^3/day.",
         f"Water moves only through the pores, so the seepage velocity is v = K i / n = {K2} x {i2:.2f} / {n2} = {v2:.1f} m/day.",
         f"Travel time from W1 to W2 is distance divided by velocity: {Lm} / {v2:.1f} = {t2:.0f} days."],
        cite_terms=["Darcy", "seepage velocity", "potentiometric", "hydraulic gradient"],
        computed={"kind": "darcy_discharge", "inputs": {"K": K2, "i": i2, "area": area}, "answer": Q2}))
    ex.facts = {"head_A": hA, "head_B": hB, "gradient_pair": i1, "q_pair": q1, "map_heads": heads, "gradient_map": i2,
                "Q_map": Q2, "v_map": v2, "t_map_days": t2}

    g3 = lambda v: f"{v:.3g}"

    # calc-1: head from elevation head and pressure head
    z, p = 22, 14
    a = D.hydraulic_head(z, p)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-1", "Total hydraulic head",
        f"A well screen sits {z} m above the datum, and water in the well rises {p} m above the screen. What is the hydraulic head at the well (hydraulic head = elevation head + pressure head)?",
        a, [(p, "Gave only the pressure head, the height of water above the screen; the elevation head must be added."),
            (z, "Gave only the elevation head, the height of the screen above the datum; the pressure head must be added."),
            (z - p, "Subtracted the pressure head; both are heights measured upward and they add.")],
        lambda v: f"{fnum(v)} m", f"h = z + p = {z} + {p} = {a} m above the datum.",
        "application", rng, computed={"kind": "hydraulic_head", "inputs": {"elevation_head": z, "pressure_head": p}, "answer": a},
        cite_terms=["hydraulic head", "elevation head", "pressure head"]))

    # calc-2: gradient
    h1c, h2c, Lc = 85, 79, 200
    a = D.hydraulic_gradient(h1c, h2c, Lc)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-2", "Hydraulic gradient",
        f"Hydraulic head is {h1c} m in one well and {h2c} m in a second well {Lc} m away in the same aquifer. Taking the hydraulic gradient as the head difference divided by the straight-line distance between the wells, what is the gradient?",
        a, [(h1c - h2c, "Gave the head difference only; the gradient is that difference divided by the distance."),
            (Lc / (h1c - h2c), "Inverted the ratio: the gradient is head difference over distance, not distance over head difference."),
            ((h1c + h2c) / Lc, "Added the heads instead of subtracting; the gradient depends on the DIFFERENCE in head.")],
        g3, f"i = ({h1c} - {h2c}) / {Lc} = {h1c - h2c} / {Lc} = {a:.2f}.",
        "application", rng, computed={"kind": "hydraulic_gradient", "inputs": {"h_high": h1c, "h_low": h2c, "distance": Lc}, "answer": a},
        cite_terms=["hydraulic gradient", "hydraulic head"]))

    # calc-3: flow direction when pressure and head disagree
    zP, pP, zQ, pQ = 0, 50, 40, 15
    hP, hQ = D.hydraulic_head(zP, pP), D.hydraulic_head(zQ, pQ)
    if pP <= pQ or hQ <= hP:
        raise Refuse("the item needs higher pressure head at P but higher total head at Q")
    key_dir = "Q to P"
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-3", "Which way does it flow?",
        f"Two wells tap the same aquifer. Well P: screen elevation {zP} m, water stands {pP} m above the screen. Well Q: screen elevation {zQ} m, water stands {pQ} m above the screen. Elevations are measured from the same datum. Which way does groundwater flow?",
        f"From Q toward P, because Q has the higher hydraulic head ({hQ} m against {hP} m).",
        [(f"From P toward Q, because P has the higher water pressure ({pP} m of pressure head against {pQ} m).", "Flow follows total hydraulic head (elevation head plus pressure head), not pressure alone; the head at Q is higher."),
         ("From P toward Q, because P is the deeper well and water flows downward.", "Depth alone does not set the direction; the heads must be compared, and Q has the higher head."),
         ("There is no flow, because the two wells measure water at different elevations.", "Wells at different elevations can still be compared by their hydraulic heads; unequal heads mean the water flows.")],
        f"Head at P = {zP} + {pP} = {hP} m; head at Q = {zQ} + {pQ} = {hQ} m. Water flows from high head to low head, so from Q toward P, even though the pressure head at P is larger.",
        "transfer", rng, computed={"kind": "hd_flow_from", "inputs": {"head_a": hQ, "head_b": hP}, "answer": "A", "direction": key_dir},
        cite_terms=["hydraulic head", "pressure head", "flow direction"]))

    # calc-4: specific discharge q = K i
    K4, drop4, run4 = 12, 1.5, 100
    i4 = D.hydraulic_gradient(drop4, 0, run4)
    a = D.darcy_flux(K4, i4)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-4", "Darcy specific discharge",
        f"Groundwater flows through sand with a hydraulic conductivity K of {K4} m/day. The head falls {drop4} m over every {run4} m of flow path. What is the specific discharge q = K x i, in m/day, where i is the hydraulic gradient (head drop / flow distance, in m/m, so it has no net units)?",
        a, [(K4 * drop4, f"Used {drop4} as the gradient; the gradient is the head drop divided by the distance ({drop4} / {run4} = {i4})."),
            (K4 / i4, "Divided K by the gradient; Darcy's law multiplies them."),
            (i4 / K4, "Divided the gradient by K; Darcy's law is q = K x i.")],
        g3, f"i = {drop4} / {run4} = {i4}. q = K i = {K4} x {i4} = {a:.2f} m/day.",
        "application", rng, computed={"kind": "darcy_flux", "inputs": {"K": K4, "i": i4}, "answer": a},
        cite_terms=["Darcy", "hydraulic conductivity", "hydraulic gradient"]))

    # calc-5: discharge Q = K i A
    K5, i5, A5 = 8, 0.02, 150
    a = D.darcy_discharge(K5, i5, A5)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-5", "Discharge through a cross-section",
        f"An aquifer has K = {K5} m/day and a hydraulic gradient of {i5}. Groundwater flows through a cross-sectional area of {A5} m^2 that is perpendicular to the flow. What is the discharge Q = K x i x A (in m^3/day)?",
        a, [(K5 * A5, "Left out the gradient; Q needs K, the gradient AND the area."),
            (K5 * i5 / A5, "Divided by the area; discharge multiplies by the area of flow."),
            (i5 * A5, "Left out K; the conductivity is what turns gradient into flow per area.")],
        lambda v: f"{v:,.0f}" if v >= 100 else f"{v:.3g}", f"Q = K i A = {K5} x {i5} x {A5} = {a:g} m^3/day.",
        "application", rng, computed={"kind": "darcy_discharge", "inputs": {"K": K5, "i": i5, "area": A5}, "answer": a},
        cite_terms=["Darcy", "discharge", "hydraulic conductivity"]))

    # calc-6: seepage velocity
    K6, i6, n6 = 10, 0.01, 0.25
    a = D.seepage_velocity(K6, i6, n6)
    q6 = D.darcy_flux(K6, i6)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-6", "Seepage velocity",
        f"Sand has K = {K6} m/day and a porosity of {n6}. The hydraulic gradient is {i6}. What is the average speed of the water moving through the pores, the seepage velocity v = K x i / n (in m/day)?",
        a, [(q6, "Gave the specific discharge q = K i; the water moves only through the pores, so divide by the porosity."),
            (q6 * n6, "Multiplied by the porosity; dividing by it makes the pore water faster than the flux, not slower."),
            (q6 / (1 - n6), "Divided by the solid fraction (1 - n) instead of the porosity n.")],
        g3, f"v = K i / n = {K6} x {i6} / {n6} = {a:.1f} m/day.",
        "application", rng, computed={"kind": "seepage_velocity", "inputs": {"K": K6, "i": i6, "n": n6}, "answer": a},
        cite_terms=["seepage velocity", "porosity", "Darcy"]))

    # calc-7: transfer: travel time from landfill to well
    Lw, dh, K7, n7 = 300, 3, 15, 0.30
    i7 = D.hydraulic_gradient(dh, 0, Lw)
    v7 = D.seepage_velocity(K7, i7, n7)
    a = travel_time(Lw, v7)
    q7 = D.darcy_flux(K7, i7)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-7", "Landfill to well",
        f"Leachate from a landfill moves with the groundwater toward a water-supply well {Lw} m away. Hydraulic head is {dh} m higher at the landfill than at the well (gradient = head difference / distance). The aquifer has K = {K7} m/day and porosity {n7}. Assuming the leachate moves at the seepage velocity v = K x i / n, how many days does it take to reach the well?",
        a, [(Lw / q7, "Used the specific discharge q instead of the seepage velocity; the contaminant moves at the faster pore velocity."),
            (Lw / K7, "Divided the distance by K alone; the gradient and porosity also set the speed."),
            (Lw / (q7 / (1 - n7)), "Used the solid fraction (1 - n) in place of the porosity when finding the seepage velocity.")],
        lambda v: f"{fnum(v)} days", f"i = {dh} / {Lw} = {i7:.2f}; v = {K7} x {i7:.2f} / {n7} = {v7:.1f} m/day; t = {Lw} / {v7:.1f} = {a:.0f} days.",
        "transfer", rng, computed={"kind": "hd_travel_time", "inputs": {"distance": Lw, "velocity": v7}, "answer": a},
        cite_terms=["seepage velocity", "Darcy", "hydraulic gradient"]))
    return ex
