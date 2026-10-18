"""fw-sedimentary-structures-flow: sedimentary structures as indicators of water and flow conditions.

Scope 3.i.i (ripple marks, raindrop imprints, mud cracks, cross-bedding, graded bedding).
Source support (local DB, event 58): wikipedia Ripple_marks (asymmetric current ripples have a
gentle up-current slope and a steeper down-current slope; wave ripples are symmetrical and form
under oscillatory motion), Cross-bedding (foresets dip in the paleocurrent direction; formed by
downstream migration of ripples/dunes; truncation surfaces), Mudcrack (polygonal in plan view,
V-shaped in section opening toward the top of the bed, formed as wet muddy sediment dries and
contracts), Graded_bedding (normal grading = coarse at the base, fining upward, waning flow).
Raindrop imprints are named in the scope text (rules://2027/B/dynamic-planet) but not described by
the crawled pages; the statement here (small pits made by rain falling on soft, fine, exposed
sediment) is standard sedimentology and is flagged for human check.
"""
from __future__ import annotations

import math

import numpy as np
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Rectangle

from app.services.fw_course import derive as D
from app.services.fw_course.common import (
    C_BROWN, C_CLAY, C_GREEN, C_INK, C_ORANGE, C_ROCK, C_ROCK_LIGHT, C_SAND, C_WATER, C_WATER_LIGHT,
    BuildCtx, LessonExtras, Refuse, checkpoint, fnum, match_item, numeric_choices, worked_example,
)

SLUG = "fw-sedimentary-structures-flow"

# --------------------------------------------------------------------------- own formulas
_NAMES8 = ["north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"]


@D.derive("ssf_compass8")
def ssf_compass8(azimuth: float) -> str:
    """Nearest of the eight compass points for a bearing in degrees clockwise from north.

    Refuses a bearing within 3 degrees of a boundary between two points (an ambiguous key).
    """
    a = azimuth % 360
    pos = a / 45.0
    if abs((pos % 1) - 0.5) * 45 < 3:
        raise Refuse(f"bearing {azimuth} sits on a compass-point boundary")
    return _NAMES8[int(round(pos)) % 8]


@D.derive("ssf_mean_azimuth")
def ssf_mean_azimuth(azimuths: list) -> float:
    """Vector (circular) mean of compass bearings, degrees clockwise from north, in [0, 360)."""
    s = sum(math.sin(math.radians(a)) for a in azimuths)
    c = sum(math.cos(math.radians(a)) for a in azimuths)
    return math.degrees(math.atan2(s, c)) % 360


@D.derive("ssf_grading")
def ssf_grading(sizes_bottom_to_top: list) -> str:
    """'fining' if every step upward is finer, 'coarsening' if every step is coarser, else 'mixed'."""
    steps = [b - a for a, b in zip(sizes_bottom_to_top, sizes_bottom_to_top[1:])]
    if steps and all(s < 0 for s in steps):
        return "fining"
    if steps and all(s > 0 for s in steps):
        return "coarsening"
    return "mixed"


@D.derive("ssf_flow_events")
def ssf_flow_events(sizes_bottom_to_top: list) -> int:
    """Number of normally graded beds in a core: each sudden jump to COARSER grains starts a new bed."""
    return 1 + sum(1 for a, b in zip(sizes_bottom_to_top, sizes_bottom_to_top[1:]) if b > a)


def _opp(az: float) -> float:
    return (az + 180) % 360


# --------------------------------------------------------------------------- vetted table
STRUCTURES = [
    {"term": "Symmetrical ripple marks", "group": "ripples",
     "desc": "Water moved back and forth over the bed, as under waves in shallow water."},
    {"term": "Asymmetrical ripple marks", "group": "ripples",
     "desc": "Water flowed in one direction, toward the side with the steep face."},
    {"term": "Cross-bedding", "group": "flow",
     "desc": "Ripples or dunes migrated downstream, and the inclined layers dip in the direction the current flowed."},
    {"term": "Graded bedding", "group": "flow",
     "desc": "Coarse grains were dropped first and finer ones later, as the flow weakened."},
    {"term": "Mud cracks", "group": "exposure",
     "desc": "Wet mud was exposed to the air and dried out and shrank."},
    {"term": "Raindrop imprints", "group": "exposure",
     "desc": "Rain fell on soft, fine sediment that was exposed to the air."},
]


# --------------------------------------------------------------------------- figures
def _noaxis(ax, xlim, ylim):
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.axis("off")


def _sym_ripples(ax):
    _noaxis(ax, (0, 10), (-2.2, 3.2))
    x = np.linspace(0, 10, 400)
    y = 0.35 * np.sin(2 * np.pi * x / 1.8)
    ax.fill_between(x, -2.2, y, color=C_SAND, ec="none")
    ax.plot(x, y, color=C_BROWN, lw=1.5)
    ax.fill_between(x, y, 3.2, color=C_WATER_LIGHT, alpha=0.35, ec="none")
    ax.add_patch(FancyArrowPatch((2.2, 1.7), (7.8, 1.7), arrowstyle="<|-|>", mutation_scale=15, lw=2, color=C_WATER))
    ax.text(5, 2.45, "water moves back and forth", ha="center", fontsize=9, color=C_INK)
    ax.text(5, -1.2, "both slopes alike", ha="center", fontsize=9, color=C_INK)
    ax.set_title("Symmetrical ripples\n(side view)", fontsize=10)


def _asym_ripples(ax):
    _noaxis(ax, (0, 10), (-2.2, 3.2))
    # sawtooth: gentle upcurrent (stoss) slope on the left, steep lee face on the right
    xs, ys = [], []
    period = 1.8
    for k in range(6):
        x0 = k * period
        xs += [x0, x0 + 1.4, x0 + period]
        ys += [-0.3, 0.4, -0.3]
    x = np.array(xs)
    y = np.array(ys)
    keep = x <= 10
    ax.fill_between(x[keep], -2.2, y[keep], color=C_SAND, ec="none")
    ax.plot(x[keep], y[keep], color=C_BROWN, lw=1.5)
    ax.add_patch(FancyArrowPatch((1.0, 1.7), (7.2, 1.7), arrowstyle="-|>", mutation_scale=18, lw=2.4, color=C_WATER))
    ax.text(4.1, 2.45, "current in one direction", ha="center", fontsize=9, color=C_INK)
    ax.annotate("steep face\n(lee side)", xy=(4.35 - 0.05, 0.1), xytext=(6.2, -1.3), fontsize=9,
                arrowprops=dict(arrowstyle="->", color=C_INK), ha="center")
    ax.annotate("gentle slope", xy=(3.4, 0.05), xytext=(1.9, -1.5), fontsize=9,
                arrowprops=dict(arrowstyle="->", color=C_INK), ha="center")
    ax.set_title("Asymmetrical ripples\n(side view)", fontsize=10)


def _cross_bedding(ax):
    _noaxis(ax, (0, 10), (-0.5, 3.9))
    for base, top, shade in ((0.0, 1.4, "#f0e3bd"), (1.4, 2.8, "#ead9a5")):
        ax.add_patch(Rectangle((0.4, base), 9.2, top - base, fc=shade, ec="none", zorder=1))
        clip = Rectangle((0.4, base), 9.2, top - base, transform=ax.transData)
        for x0 in np.arange(-3.0, 9.6, 0.62):
            t = np.linspace(0, 1, 40)
            xx = x0 + 3.2 * t
            yy = base + (top - base) * (1 - t) ** 2.2
            ln, = ax.plot(xx, yy, color=C_BROWN, lw=1.0, zorder=2)
            ln.set_clip_path(clip)
        # bottom set boundary line
    ax.plot([0.4, 9.6], [1.4, 1.4], color=C_ORANGE, lw=2.4, zorder=4)
    ax.plot([0.4, 9.6], [0.0, 0.0], color=C_INK, lw=1.2, zorder=4)
    ax.plot([0.4, 9.6], [2.8, 2.8], color=C_INK, lw=1.2, zorder=4)
    ax.annotate("top cut off by\nerosion surface", xy=(8.2, 1.4), xytext=(7.3, 3.25), fontsize=9, ha="center",
                arrowprops=dict(arrowstyle="->", color=C_ORANGE), color=C_INK)
    ax.annotate("bottoms curve\ninto the base", xy=(2.1, 0.07), xytext=(2.3, -0.35), fontsize=9, ha="center", va="top",
                arrowprops=dict(arrowstyle="->", color=C_INK))
    ax.add_patch(FancyArrowPatch((0.9, 3.5), (3.7, 3.5), arrowstyle="-|>", mutation_scale=16, lw=2.2, color=C_WATER))
    ax.text(2.3, 3.78, "flow", ha="center", fontsize=9, color=C_WATER)
    ax.set_ylim(-1.4, 4.3)
    ax.set_title("Cross-bedding\n(side view)", fontsize=10)


def _graded_bed(ax, rng):
    _noaxis(ax, (0, 10), (-0.4, 4.6))
    ax.add_patch(Rectangle((2.4, 0), 5.2, 4, fc="#f4ecd6", ec=C_INK, lw=1.2))
    ys = np.linspace(0.25, 3.8, 60)
    for y in ys:
        frac = y / 4.0                       # 0 at base -> 1 at top
        r = 0.34 * (1 - frac) ** 1.1 + 0.035
        y = min(max(y, r + 0.03), 4 - r - 0.03)
        for _ in range(2):
            x = 2.4 + r + rng.random() * (5.2 - 2 * r)
            ax.add_patch(Circle((x, y), r, fc=C_CLAY if frac < 0.5 else "#c9bfa8", ec=C_ROCK, lw=0.5))
    ax.annotate("", xy=(8.9, 3.9), xytext=(8.9, 0.1), arrowprops=dict(arrowstyle="-|>", color=C_INK, lw=2))
    ax.text(0.9, 0.3, "coarse\nat base", ha="center", fontsize=9)
    ax.text(0.9, 3.7, "fine\nat top", ha="center", fontsize=9)
    ax.text(9.4, 2.0, "time", rotation=90, ha="center", va="center", fontsize=9)
    ax.set_title("Graded bed\n(side view)", fontsize=10)


def _jittered_grid(rng, nx, ny, x0, y0, w, h, jit):
    pts = {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            jx = 0 if i in (0, nx) else (rng.random() - 0.5) * jit * w / nx
            jy = 0 if j in (0, ny) else (rng.random() - 0.5) * jit * h / ny
            pts[(i, j)] = (x0 + w * i / nx + jx, y0 + h * j / ny + jy)
    return pts


def _mud_cracks(ax, rng):
    _noaxis(ax, (0, 10), (-3.6, 5.4))
    ax.add_patch(Rectangle((1, 2.0), 8, 2.6, fc="#cdbba0", ec=C_INK, lw=1))
    pts = _jittered_grid(rng, 5, 3, 1, 2.0, 8, 2.6, 0.9)
    for (i, j), (x, y) in pts.items():
        if i < 5:
            ax.plot([x, pts[(i + 1, j)][0]], [y, pts[(i + 1, j)][1]], color="#4a3b28", lw=1.6)
        if j < 3:
            ax.plot([x, pts[(i, j + 1)][0]], [y, pts[(i, j + 1)][1]], color="#4a3b28", lw=1.6)
    ax.text(5, 4.95, "plan view: polygons", ha="center", fontsize=9)
    # side view: layer with V-shaped cracks widest at the top
    top = 0.0
    ax.add_patch(Rectangle((1, -1.6), 8, 1.6, fc="#cdbba0", ec=C_INK, lw=1))
    for cx in (2.6, 5.0, 7.4):
        ax.add_patch(Polygon([(cx - 0.45, top), (cx + 0.45, top), (cx, -1.3)], fc="white", ec="#4a3b28", lw=1.2, zorder=3))
    ax.text(5, -2.3, "side view: V opens\ntoward the top", ha="center", va="top", fontsize=9)
    ax.set_title("Mud cracks", fontsize=10)


def _raindrops(ax, rng):
    _noaxis(ax, (0, 10), (-3.6, 5.4))
    ax.add_patch(Rectangle((1, 2.0), 8, 2.6, fc="#cdbba0", ec=C_INK, lw=1))
    placed = []
    while len(placed) < 22:
        x, y, r = 1.4 + rng.random() * 7.2, 2.3 + rng.random() * 2.0, 0.18 + rng.random() * 0.1
        if all((x - a) ** 2 + (y - b) ** 2 > (r + c + 0.1) ** 2 for a, b, c in placed):
            placed.append((x, y, r))
    for x, y, r in placed:
        ax.add_patch(Circle((x, y), r, fc="#a99573", ec="#6b5a3e", lw=1.2))
    ax.text(5, 4.95, "plan view: small pits", ha="center", fontsize=9)
    ax.add_patch(Rectangle((1, -1.6), 8, 1.6, fc="#cdbba0", ec=C_INK, lw=1))
    for cx in (2.4, 4.0, 5.9, 7.4):
        t = np.linspace(-0.3, 0.3, 30)
        ax.fill_between(cx + t, 0, 0, color="none")
        ax.fill(np.r_[cx + t, cx + t[::-1]], np.r_[-0.28 * (1 - (t / 0.3) ** 2), np.zeros_like(t)],
                fc="white", ec="#6b5a3e", lw=1.0, zorder=3)
    ax.text(5, -2.3, "side view: shallow\ncups in the surface", ha="center", va="top", fontsize=9)
    ax.set_title("Raindrop imprints", fontsize=10)


def _fig_structures(figs, rng):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 3, figsize=(8, 6))
    _sym_ripples(axes[0, 0])
    _asym_ripples(axes[0, 1])
    _cross_bedding(axes[0, 2])
    _graded_bed(axes[1, 0], rng)
    _mud_cracks(axes[1, 1], rng)
    _raindrops(axes[1, 2], rng)
    fig.suptitle("Six structures that record flow and exposure", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.95), h_pad=1.2, w_pad=0.6)
    figs.save(fig, "structures", alt="Six panels drawn in side or plan view: symmetrical ripples, asymmetrical ripples with a steep lee face, cross-bedding with a cut-off top, a graded bed that fines upward, polygon mud cracks with V-shaped sections, and small raindrop pits.",
              label="Six sedimentary structures", note="Each panel is drawn from the structure's own shape: the shape is what you read to infer the water or exposure that made it.",
              generator="fw_course.lessons.sedimentary_structures_flow._fig_structures")


def _fig_rose(figs, azimuths, mean_az):
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(8, 6))
    ax = fig.add_axes([0.08, 0.06, 0.84, 0.80], projection="polar")
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    bins = np.arange(0, 360, 20)
    counts = [sum(1 for a in azimuths if b <= a % 360 < b + 20) for b in bins]
    ax.bar(np.radians(bins + 10), counts, width=np.radians(18), color=C_WATER_LIGHT, ec=C_WATER, lw=1.2)
    ax.annotate("", xy=(np.radians(mean_az), max(counts) + 0.6), xytext=(0, 0),
                arrowprops=dict(arrowstyle="-|>", color=C_ORANGE, lw=3))
    ax.set_ylim(0, max(counts) + 1)
    ax.set_yticks(range(1, max(counts) + 1))
    ax.set_xticks(np.radians(np.arange(0, 360, 45)))
    ax.set_xticklabels(["N", "NE", "E", "SE", "S", "SW", "W", "NW"], fontsize=10)
    ax.tick_params(axis="y", labelsize=9)
    ax.set_title(f"Dip directions of {len(azimuths)} cross-bed sets (bars = number in each 20-degree bin)\n"
                 f"orange arrow = mean direction, {mean_az:.0f} degrees", fontsize=10.5, pad=18)
    figs.save(fig, "paleocurrent-rose", alt=f"Rose diagram of {len(azimuths)} measured cross-bed dip directions clustered in the east and east-southeast, with an orange arrow marking the mean direction near {mean_az:.0f} degrees.",
              label="Paleocurrent rose diagram", note="Each bar counts how many cross-bed sets dip toward that compass sector; the mean arrow is the paleocurrent.",
              generator="fw_course.lessons.sedimentary_structures_flow._fig_rose")


def _fig_table(figs):
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.axis("off")
    ax.set_xlim(0, 100)
    ax.set_ylim(-1, 100)
    rows = [
        ("Structure", "Shape to look for", "Conditions it records"),
        ("Symmetrical\nripples", "Crests with two\nmatching slopes", "Waves moving water\nback and forth"),
        ("Asymmetrical\nripples", "Gentle slope + steep\nlee face", "Current in one direction,\ntoward the steep face"),
        ("Cross-bedding", "Inclined layers inside\na flat bed", "Migrating ripples or dunes;\nlayers dip downstream"),
        ("Graded bedding", "Grain size changes\nbottom to top", "Flow speed falling\nas grains settle"),
        ("Mud cracks", "Polygons; V-shaped\nin section", "Mud that dried\nin the air"),
        ("Raindrop\nimprints", "Small pits in a\nfine surface", "Rain on soft sediment\nexposed to air"),
    ]
    cols = [0, 24, 55, 100]
    heights = [10] + [15] * 6
    y = 100
    for r, (row, h) in enumerate(zip(rows, heights)):
        y -= h
        for c in range(3):
            fc = "#dfe9f3" if r == 0 else ("#f7f7f7" if r % 2 else "white")
            ax.add_patch(Rectangle((cols[c], y), cols[c + 1] - cols[c], h, fc=fc, ec=C_ROCK, lw=0.8))
            ax.text(cols[c] + 1.5, y + h / 2, row[c], va="center", ha="left", fontsize=9.5,
                    fontweight="bold" if r == 0 or c == 0 else "normal", color=C_INK)
    ax.set_title("From structure to environment", loc="left")
    figs.save(fig, "structure-table", alt="Table with three columns listing six sedimentary structures, the shape to look for in each, and the water or exposure conditions each one records.",
              label="Structure to environment table", note="Read across: the shape you see in the rock is the evidence, and the right-hand column is the inference it supports.",
              generator="fw_course.lessons.sedimentary_structures_flow._fig_table")


# --------------------------------------------------------------------------- build
def _az(v: float) -> str:
    return f"{v:.0f}°"


def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="Start with the six shapes, then use the rose diagram and the table to turn a shape into a statement about water.")

    # ---- the one fixed data set: 15 cross-bed dip readings measured at an outcrop
    readings = [84, 92, 95, 98, 100, 102, 104, 106, 108, 110, 112, 115, 118, 122, 130]
    mean_az = D.DERIVE["ssf_mean_azimuth"](readings)
    arith = sum(readings) / len(readings)
    if abs(mean_az - arith) > 1.0:
        raise Refuse("readings wrap around north; the plain average would be wrong")
    mean_r = round(mean_az)
    mean_name = ssf_compass8(mean_az)
    ex.facts = {"readings": readings, "mean_azimuth": mean_az, "mean_rounded": mean_r, "compass": mean_name,
                "n_readings": len(readings)}

    _fig_structures(ctx.figs, ctx.rng("fig-structures"))
    _fig_rose(ctx.figs, readings, mean_az)
    _fig_table(ctx.figs)

    ex.worked_examples.append(worked_example(
        "Find the paleocurrent from cross-beds",
        f"A geologist measures the downhill (dip) direction of {len(readings)} cross-bed sets in a sandstone cliff. "
        f"The bearings, in degrees clockwise from north, are {', '.join(str(r) for r in readings)}. "
        "Which way did the river that built these beds flow?",
        ["Cross-beds form on the downstream (lee) face of migrating ripples and dunes, so the layers dip in the direction the current flowed.",
         f"So the flow direction is the dip direction. Add all {len(readings)} bearings: {fnum(sum(readings))} degrees.",
         f"Divide by the number of readings: {fnum(sum(readings))} / {len(readings)} = {fnum(arith, 1)} degrees. "
         "All readings lie between 84 and 130 degrees, so no reading wraps past north and a plain average is safe.",
         f"The mean bearing is about {mean_r} degrees, which is closest to {mean_name} on the compass.",
         f"Answer: the paleocurrent flowed toward the {mean_name} (about {mean_r} degrees). "
         "Single readings scatter by a few tens of degrees, which is why geologists average many sets."],
        cite_terms=["cross-bedding", "paleocurrent", "dip"],
        computed={"kind": "ssf_mean_azimuth", "inputs": {"azimuths": readings}, "answer": mean_az}))

    # ---------------------------------------------------------------- checkpoints
    # 1: ripple profile -> flow direction (compass table)
    steep_face = 90      # steep face looks east
    flow = ssf_compass8(steep_face)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-1", "Read the ripples",
        "A sandstone bed has current ripples. The crests are straight lines running north to south. "
        "In an east-west cross-section each ripple has a long, gentle slope on its west side and a short, steep face on its east side. "
        "In which direction did the water flow?",
        "Toward the east", [
            ("Toward the west", "Took the gentle slope as the downstream side. The steep face is the lee side, so the current runs toward the steep face."),
            ("Toward the north", "Treated the crest line as the flow direction. Current flows across the crests, at right angles to them."),
            ("Toward the south", "Treated the crest line as the flow direction. Current flows across the crests, at right angles to them.")],
        "Asymmetrical (current) ripples have a gentle up-current slope and a steeper down-current slope, and the crests lie at right angles to the flow. The steep face is on the east, so the water flowed toward the east.",
        "application", rng, computed={"kind": "table:ripple_steep_face", "steep_face_azimuth": steep_face, "answer": flow},
        cite_terms=["ripple marks", "asymmetrical", "current"]))

    # 2: cross-bed dip direction -> flow (compass, with distractors computed from azimuth)
    dip = 240
    f = ssf_compass8(dip)
    opp = ssf_compass8(_opp(dip))
    p1, p2 = ssf_compass8(dip + 90), ssf_compass8(dip - 90)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-2", "Cross-bed paleocurrent",
        f"Inclined layers (foresets) inside a river-sand bed dip toward a bearing of {dip} degrees, measured clockwise from north "
        "(north = 0, east = 90, south = 180, west = 270). Toward which compass direction did the current flow?",
        f"Toward the {f}", [
            (f"Toward the {opp}", "Used the up-dip direction. Foresets dip downstream, so the flow is toward the dip direction, not away from it."),
            (f"Toward the {p1}", "Used the line along the layers (at right angles to the dip). The current flows in the dip direction."),
            (f"Toward the {p2}", "Used the line along the layers (at right angles to the dip). The current flows in the dip direction.")],
        f"Cross-bed foresets form on the downstream face of migrating bedforms, so the dip direction is the paleocurrent: {dip} degrees is {f}.",
        "application", rng, computed={"kind": "ssf_compass8", "inputs": {"azimuth": dip}, "answer": f},
        cite_terms=["cross-bedding", "paleocurrent", "dip"]))

    # 3: number of flow events from a core (computed)
    sizes = [2.0, 0.5, 0.1, 1.5, 0.4, 0.05, 3.0, 0.8, 0.2]
    n_ev = ssf_flow_events(sizes)
    ups = sum(1 for a, b in zip(sizes, sizes[1:]) if b > a)
    downs = sum(1 for a, b in zip(sizes, sizes[1:]) if b < a)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-3", "Count the floods",
        "A core of river sediment is logged from bottom to top, with the typical grain diameter in millimetres of each of nine layers: "
        f"{', '.join(str(s) for s in sizes)}. Each normally graded bed begins with a layer coarser than the one below it, then gets finer upward. "
        "How many separate graded beds (flow events) does the core contain?",
        n_ev, [(len(sizes), "Counted every layer as its own event. A graded bed is a whole coarse-to-fine sequence, not one layer."),
               (ups, "Counted only the jumps to coarser grains and forgot the bed at the very bottom of the core."),
               (downs, "Counted the steps that get finer, which are inside the beds, not the number of beds.")],
        lambda v: f"{v:.0f} beds", f"The grain size jumps back up twice (0.1 to 1.5 and 0.05 to 3.0), so there are 2 + 1 = {n_ev} graded beds, each from one flow that weakened.",
        "application", rng, computed={"kind": "ssf_flow_events", "inputs": {"sizes_bottom_to_top": sizes}, "answer": n_ev},
        cite_terms=["graded bedding", "waning"]))

    # 4: interpret one graded bed (classification computed)
    bed = [4.0, 1.0, 0.25, 0.06]
    assert ssf_grading(bed) == "fining"
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-4", "What the graded bed says",
        "One sediment bed has these typical grain diameters in millimetres from its base to its top: "
        f"{', '.join(str(s) for s in bed)}. What does this change tell you about the moving water while the bed was deposited?",
        "The flow weakened, so the coarsest grains settled first.", [
            ("The flow strengthened, so finer grains were swept in later.", "Reversed the trend. Grain size falls upward because the current is losing the energy to carry big grains."),
            ("The flow stayed constant, so the bed shows steady conditions.", "A steady current would not sort grains by size from base to top. A size trend means the flow speed changed."),
            ("The flow reversed direction, so the bed was deposited by waves.", "Grading records changing flow strength, not direction. Waves are read from ripple shape, not from grain-size trend.")],
        "Grain size falls from 4.0 to 0.06 mm upward: a normally graded (fining-upward) bed. Heavy, coarse grains drop out first and fine grains last as the current slows.",
        "application", rng, computed={"kind": "ssf_grading", "inputs": {"sizes_bottom_to_top": bed}, "answer": "fining"},
        cite_terms=["graded bedding", "fining upward", "waning"]))

    # 5: matching from the vetted structure table
    idx = {r["term"]: i for i, r in enumerate(STRUCTURES)}
    ex.checkpoints.append(match_item(
        f"{SLUG}-calc-5", "What does it record?", STRUCTURES, idx["Mud cracks"], rng, direction="term_to_desc",
        lead="Which condition is recorded by the structure", cite_terms=["mud cracks", "desiccation"]))

    # 6: way-up from mud cracks (transfer)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-6", "Which way is up?",
        "In a cliff, a mudstone layer shows V-shaped cracks filled with sand. The cracks are WIDE at the bottom face of the layer and taper to a point toward its upper face. "
        "Mud cracks open widest at the surface that was exposed to the air when they formed. What does this say about the layer?",
        "The layer is upside down: the surface that was exposed to air now faces down.", [
            ("The layer is in its original position, because cracks always taper upward.", "Mixed up the shape. Mud cracks are widest at the top of the bed as deposited, so wide-at-the-bottom means the layer has been turned over."),
            ("The cracks formed underwater, so they give no clue about which way is up.", "Mud cracks need drying in air; they are a good way-up indicator because the V opens toward the original top."),
            ("The mud dried from the bottom face upward, which only happens in a right-side-up layer.", "Drying starts at the surface open to the air, so the widest end of the crack marks where the air was, not a bottom-up drying.")],
        "Mud cracks form where drying mud shrinks at the exposed surface, so they open widest at the original top of the bed and taper downward. Wide at the bottom means that surface now faces down: the layer is overturned.",
        "transfer", rng, computed={"kind": "table:mudcrack_way_up", "wide_end": "bottom_face", "answer": "overturned"},
        cite_terms=["mud cracks", "desiccation", "V-shaped"]))

    # 7: combined scene (transfer, table-based)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-7", "Read a whole surface",
        "The top surface of one mudstone bed shows asymmetrical ripple marks whose steep faces all point the same way. "
        "Across the ripples runs a network of polygon-shaped cracks, and small round pits are scattered over the crests. "
        "Which set of conditions does this surface record?",
        "Water flowing one way over the mud, then exposure to air and rain.", [
            ("Waves moving the water back and forth, then deeper water.", "Waves make symmetrical ripples. One-way steep faces mean a current, and cracks and pits need air, not deeper water."),
            ("Deep, still water the whole time, with fine mud slowly settling.", "Cracks and raindrop pits cannot form underwater. They show the surface was exposed to air."),
            ("A flood that left a graded bed, with no break in the water cover.", "A graded bed records a weakening current. It does not make polygon cracks or pits, which need a dried, exposed surface.")],
        "Asymmetrical ripples show a one-way current, polygon cracks show the mud dried in the air, and raindrop pits show rain falling on soft sediment. Together: flowing water, then exposure.",
        "transfer", rng, computed={"kind": "table:structure_sequence", "answer": "current_then_exposure"},
        cite_terms=["ripple marks", "mud cracks", "raindrop", "current"]))
    return ex
