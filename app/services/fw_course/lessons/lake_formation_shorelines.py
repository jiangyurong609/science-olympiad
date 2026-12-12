"""fw-lake-formation-shorelines: how lakes form and what waves do to their shores.

Scope 3.h.i (lake formation and types: tectonic/rifting, volcanic, glacial, fluvial damming) and 3.h.iv
(shoreline processes: waves, shoreline features).
Sources in the event's source map: Wikipedia "Lake" (id 1090: classification of lakes by origin including tectonic,
volcanic, glacial, fluvial (oxbow), landslide and anthropogenic lakes; kettle lakes formed by a retreating glacier;
Crater Lake in the caldera of Mount Mazama; Sarez Lake and Quake Lake as landslide lakes, which are often short-lived;
oxbow lakes are crescent-shaped), "Rift lake" (1091: Tanganyika is a rift lake) and "Oxbow lake" (978).
The map source packet has no passage on longshore drift, spits or wave-cut platforms; those statements
(waves arriving at an angle move sand along the shore; a spit is a ridge of sand attached at one end; a platform is a
rock bench cut at the base of a retreating cliff) are conservative standard textbook statements and are flagged
for human review. Every number is an invented teaching value.
Conventions: sinuosity = channel length / straight-line valley length; "wave from NW" names the direction the waves
come FROM (they travel toward the SE).
"""
from __future__ import annotations

import math

from matplotlib.patches import Ellipse, FancyArrowPatch, Polygon, Rectangle

from app.services.fw_course import derive as D
from app.services.fw_course.common import (
    C_BROWN, C_GREEN, C_INK, C_ORANGE, C_ROCK, C_ROCK_LIGHT, C_SAND, C_WATER, C_WATER_LIGHT, C_RED,
    BuildCtx, LessonExtras, Refuse, checkpoint, fnum, match_item, numeric_choices, worked_example,
)
from app.services.fw_course.derive import derive

SLUG = "fw-lake-formation-shorelines"


# ----------------------------------------------------------------------------- local formulas
@derive("lakeform_drift_bearing")
def lakeform_drift_bearing(shore_axis: str, lake_side: str, wave_from_deg: float) -> float:
    """Compass bearing (0 N, 90 E, 180 S, 270 W) of the net longshore drift.

    The waves travel toward wave_from_deg + 180. Only the component ALONG the shoreline carries sand along it.
    Refuses waves that come from the land side, or that arrive nearly head-on (along-shore share under 0.3).
    """
    t = math.radians((wave_from_deg + 180.0) % 360.0)
    e, n = math.sin(t), math.cos(t)
    if shore_axis == "EW":
        onshore = n < 0 if lake_side == "N" else n > 0 if lake_side == "S" else None
        along, plus, minus = e, 90.0, 270.0
    elif shore_axis == "NS":
        onshore = e < 0 if lake_side == "E" else e > 0 if lake_side == "W" else None
        along, plus, minus = n, 0.0, 180.0
    else:
        raise Refuse("shore_axis must be EW or NS")
    if onshore is None:
        raise Refuse("lake side does not match the shoreline axis")
    if not onshore:
        raise Refuse("waves do not approach from the lake side")
    if abs(along) < 0.3:
        raise Refuse("waves arrive nearly head-on; the drift is not clear")
    return plus if along > 0 else minus


@derive("lakeform_years_to_reach")
def lakeform_years_to_reach(distance_m: float, rate_m_per_yr: float) -> float:
    """Time for a retreating cliff to cover a distance at a steady rate."""
    return distance_m / rate_m_per_yr


@derive("lakeform_sinuosity_after_cutoff")
def lakeform_sinuosity_after_cutoff(channel_km: float, valley_km: float, loop_km: float, neck_km: float) -> float:
    """Sinuosity after a meander loop (loop_km long) is replaced by a short cutoff channel (neck_km)."""
    return D.sinuosity(channel_km - loop_km + neck_km, valley_km)


BEARING_NAME = {0.0: "north", 90.0: "east", 180.0: "south", 270.0: "west"}

ORIGINS = [
    {"term": "Tectonic (rift) lake", "group": "origin",
     "desc": "A lake that fills a basin made by crustal movement along faults, such as a downdropped block in a rift valley."},
    {"term": "Volcanic (caldera) lake", "group": "origin",
     "desc": "A lake that fills a large depression left when a volcano collapsed after a massive eruption emptied its magma chamber."},
    {"term": "Kettle lake", "group": "origin",
     "desc": "A lake in a hollow left when a large block of ice, buried in glacial sediment, melted."},
    {"term": "Oxbow lake", "group": "origin",
     "desc": "A crescent-shaped lake made when a river cuts through the neck of a meander and the abandoned loop is sealed off."},
    {"term": "Landslide-dam lake", "group": "origin",
     "desc": "A lake that forms when a landslide blocks a river valley and water backs up behind the pile of debris."},
    {"term": "Reservoir", "group": "origin",
     "desc": "A lake created by people building a dam across a river valley."},
]

SHORE = [
    {"term": "Longshore drift", "group": "shore",
     "desc": "The net movement of sand and gravel along a shore, caused by waves that hit the beach at an angle."},
    {"term": "Spit", "group": "shore",
     "desc": "A narrow ridge of sand or gravel joined to the land at one end and extending out into open water."},
    {"term": "Wave-cut platform", "group": "shore",
     "desc": "A gently sloping rock bench at the foot of a shoreline cliff, left as waves wear the cliff back."},
    {"term": "Beach", "group": "shore",
     "desc": "A deposit of loose sand or gravel along the water's edge that waves build up and move around."},
    {"term": "Swash", "group": "shore",
     "desc": "The thin sheet of water that rushes up a beach after a wave breaks."},
    {"term": "Fetch", "group": "shore",
     "desc": "The distance wind blows over open water in one direction, which limits how large waves can grow."},
]


def _nc(*args, **kw):
    answer, wrong = args[3], args[4]
    vals = [answer] + [w[0] for w in wrong]
    for i in range(len(vals)):
        for j in range(i + 1, len(vals)):
            a, b = vals[i], vals[j]
            if abs(a - b) <= 0.04 * max(abs(a), abs(b), 1e-12):
                raise Refuse(f"{args[0]}: choices {a} and {b} are too close")
    return numeric_choices(*args, **kw)


# ----------------------------------------------------------------------------- figures
def _origins(figs) -> None:
    fig, axes = figs.new(8, 6, nrows=2, ncols=3)
    for ax in axes.flat:
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 8)
        ax.axis("off")
        ax.set_aspect("auto")

    def title(ax, t):
        ax.text(5, 7.9, t, ha="center", va="top", fontsize=10, weight="bold", color=C_INK)

    # 1 rift: graben
    ax = axes[0, 0]
    ax.add_patch(Polygon([(0, 0), (0, 5), (3, 5), (3, 3), (7, 3), (7, 5), (10, 5), (10, 0)], fc=C_BROWN, ec=C_INK))
    ax.add_patch(Polygon([(3, 3), (7, 3), (7, 4.2), (3, 4.2)], fc=C_WATER, ec="none"))
    ax.plot([3, 3], [3, 5], color=C_RED, lw=2, ls="--")
    ax.plot([7, 7], [3, 5], color=C_RED, lw=2, ls="--")
    ax.text(5, 2.0, "block drops\nbetween faults", ha="center", fontsize=9, color="white", weight="bold")
    ax.text(5, 5.7, "lake", ha="center", fontsize=9.5, color=C_WATER, weight="bold")
    title(ax, "Tectonic (rift)")
    # 2 caldera
    ax = axes[0, 1]
    ax.add_patch(Polygon([(0, 0), (0, 1.0), (3.3, 4.8), (4.3, 4.0), (5.7, 4.0), (6.7, 4.8), (10, 1.0), (10, 0)], fc=C_ROCK, ec=C_INK))
    ax.add_patch(Polygon([(3.8, 4.4), (6.2, 4.4), (5.7, 4.0), (4.3, 4.0)], fc=C_WATER, ec="none"))
    ax.text(5, 5.5, "water fills the\ncollapsed summit", ha="center", fontsize=9, color=C_WATER, weight="bold")
    ax.text(5, 2.0, "volcano", ha="center", fontsize=9, color="white", weight="bold")
    title(ax, "Volcanic (caldera)")
    # 3 kettle
    ax = axes[0, 2]
    ax.add_patch(Polygon([(0, 0), (0, 4), (3, 4), (3.8, 3.0), (6.2, 3.0), (7, 4), (10, 4), (10, 0)], fc=C_SAND, ec=C_INK))
    ax.add_patch(Polygon([(3.8, 3.0), (6.2, 3.0), (6.8, 3.7), (3.2, 3.7)], fc=C_WATER, ec="none"))
    ax.add_patch(Polygon([(2.7, 4.2), (7.3, 4.2), (7.3, 5.8), (2.7, 5.8)], fc="none", ec=C_INK, ls="--", lw=1.5))
    ax.text(5, 5.0, "buried ice\nblock melts", ha="center", va="center", fontsize=9, color=C_INK)
    ax.text(5, 1.6, "glacial sand\nand gravel", ha="center", fontsize=9, color=C_INK)
    title(ax, "Glacial (kettle)")
    # 4 oxbow (plan view)
    ax = axes[1, 0]
    import numpy as np
    xs = np.linspace(0, 10, 80)
    ax.plot(xs, 3.5 + 1.2 * np.sin(xs * 1.2), color=C_WATER, lw=4)
    th = np.linspace(0.2, 2 * np.pi - 0.2, 40)
    ax.plot(5 + 1.0 * np.cos(th) * 1.1, 5.4 + 0.9 * np.sin(th) * 0.0 + 0.0 * th, alpha=0)
    cx = 5.0 + 1.0 * np.cos(np.linspace(np.pi * 0.15, np.pi * 0.85, 30)) * 1.6
    cy = 5.6 + 0.6 * np.sin(np.linspace(np.pi * 0.15, np.pi * 0.85, 30)) * 1.0
    ax.plot(cx, cy, color=C_WATER, lw=5, solid_capstyle="round")
    ax.text(5, 6.8, "cut-off loop = lake", ha="center", fontsize=9, color=C_WATER, weight="bold")
    ax.text(5, 1.4, "river (plan view)", ha="center", fontsize=9, color=C_WATER)
    title(ax, "Fluvial (oxbow)")
    # 5 landslide dam (long profile of the valley, flow to the right)
    ax = axes[1, 1]
    ax.add_patch(Polygon([(0, 0), (0, 4.0), (3, 3.6), (5, 3.0), (10, 1.5), (10, 0)], fc=C_BROWN, ec=C_INK))
    ax.add_patch(Polygon([(0, 4.0), (3, 3.6), (4.0, 3.3), (4.3, 4.6), (0, 4.6)], fc=C_WATER, ec="none"))
    ax.add_patch(Polygon([(4.0, 3.2), (4.4, 4.7), (5.6, 4.0), (6.4, 2.9), (5.0, 3.0)], fc=C_ROCK_LIGHT, ec=C_INK))
    ax.text(8.0, 3.2, "landslide\ndebris dam", ha="center", fontsize=9, color=C_INK, weight="bold")
    ax.text(1.8, 5.2, "lake", ha="center", fontsize=9.5, color=C_WATER, weight="bold")
    ax.text(2.0, 1.5, "valley floor", ha="center", fontsize=9, color="white", weight="bold")
    title(ax, "Landslide dam")
    # 6 reservoir
    ax = axes[1, 2]
    ax.add_patch(Polygon([(0, 0), (0, 4.0), (3, 3.6), (5, 3.0), (10, 1.5), (10, 0)], fc=C_BROWN, ec=C_INK))
    ax.add_patch(Polygon([(0, 4.0), (3, 3.6), (5, 3.0), (5, 4.5), (0, 4.5)], fc=C_WATER, ec="none"))
    ax.add_patch(Rectangle((5.0, 2.8), 0.6, 1.9, fc="#bbbbbb", ec=C_INK, lw=1.5))
    ax.text(7.7, 3.4, "dam built\nby people", ha="center", fontsize=9, color=C_INK, weight="bold")
    ax.text(2.2, 5.2, "reservoir", ha="center", fontsize=9.5, color=C_WATER, weight="bold")
    ax.text(2.0, 1.5, "valley floor", ha="center", fontsize=9, color="white", weight="bold")
    title(ax, "Human (reservoir)")
    fig.suptitle("Six ways to make a lake", fontsize=12, weight="bold")
    fig.tight_layout()
    figs.save(fig, "origins",
              alt="Six small labelled sketches of how lakes form: a block dropping between faults in a rift, water filling a volcano's collapsed summit, a hollow left by a melted ice block, a river meander loop cut off as an oxbow, a landslide dam across a valley, and a dam built by people.",
              label="Lake origins at a glance",
              note="Each lake is a basin plus a water supply; what differs is how the basin was made.",
              generator="fw_course.lessons.lake_formation_shorelines._origins")


def _shore(figs) -> None:
    import numpy as np
    fig, (ax1, ax2) = figs.new(8, 6.4, nrows=2, ncols=1, gridspec_kw={"height_ratios": [1.25, 1]})
    # ---- plan view
    ax1.set_xlim(0, 100)
    ax1.set_ylim(0, 42)
    ax1.axis("off")
    ax1.add_patch(Rectangle((0, 0), 100, 42, fc=C_WATER_LIGHT, ec="none"))
    ax1.add_patch(Polygon([(0, 0), (0, 16), (55, 16), (70, 7), (100, 7), (100, 0)], fc=C_GREEN, alpha=0.55, ec="none"))
    ax1.add_patch(Polygon([(55, 16), (88, 16), (88, 14.5), (62, 14.5), (60, 14)], fc=C_SAND, ec=C_INK, lw=1.2, zorder=3))
    ax1.add_patch(Polygon([(62, 14.5), (88, 14.5), (70, 7), (68, 9)], fc=C_WATER_LIGHT, ec="none", zorder=2))
    ax1.plot([0, 55], [16, 16], color=C_BROWN, lw=4, zorder=3)
    for x in (4, 18, 32, 46):
        ax1.add_patch(FancyArrowPatch((x - 6, 38), (x + 2, 22), arrowstyle="-|>", mutation_scale=14, lw=2, color=C_WATER, zorder=4))
    ax1.text(1, 40, "Waves arrive at an angle (from the NW)", fontsize=9.5, weight="bold", color=C_WATER, va="center")
    zz = [(8, 16.8), (11, 19.2), (14, 16.8), (17, 19.2), (20, 16.8), (23, 19.2), (26, 16.8)]
    ax1.plot(*zip(*zz), color=C_ORANGE, lw=1.5, zorder=5)
    ax1.text(6, 13.2, "sand zigzags up and back down the beach", fontsize=9.5, color=C_ORANGE, va="center", bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))
    ax1.add_patch(FancyArrowPatch((6, 10.2), (52, 10.2), arrowstyle="-|>", mutation_scale=18, lw=3, color=C_ORANGE, zorder=5))
    ax1.text(29, 7.6, "net longshore drift: sand moves east", fontsize=9.5, weight="bold", color=C_ORANGE, ha="center", va="top",
             bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))
    ax1.annotate("spit", xy=(78, 15.2), xytext=(80, 22), fontsize=10.5, weight="bold", color=C_INK,
                 arrowprops=dict(arrowstyle="-|>", color=C_INK, lw=1.5))
    ax1.text(78, 11, "sheltered\nlagoon", fontsize=9, ha="center", va="center", color=C_INK)
    ax1.text(94, 30, "LAKE", fontsize=11, weight="bold", color=C_WATER, ha="center")
    ax1.text(90, 3, "land", fontsize=9.5, color=C_INK, ha="center")
    ax1.text(4, 2.2, "land", fontsize=9, color=C_INK)
    ax1.set_title("Plan view: waves, longshore drift and a spit")
    # ---- cross-section of a wave-cut cliff
    ax2.set_xlim(0, 100)
    ax2.set_ylim(0, 14)
    ax2.axis("off")
    ax2.add_patch(Polygon([(0, 0), (0, 2.5), (32, 2.5), (62, 3.6), (62, 4.4), (66, 4.4), (66, 11), (100, 11), (100, 0)], fc=C_ROCK, ec=C_INK, zorder=3))
    ax2.add_patch(Polygon([(0, 0), (0, 5.0), (62, 5.0), (62, 3.6), (32, 2.5), (0, 2.5)], fc=C_WATER, ec="none", zorder=2, alpha=0.9))
    ax2.plot([0, 62], [5.0, 5.0], color=C_WATER, lw=2, zorder=4)
    ax2.plot([45, 45], [3.0, 11], color=C_INK, lw=1.5, ls="--", zorder=4)
    ax2.text(45, 11.4, "cliff long ago", ha="center", fontsize=9, color=C_INK)
    ax2.add_patch(FancyArrowPatch((46, 9.5), (65, 9.5), arrowstyle="-|>", mutation_scale=14, lw=2, color=C_RED, zorder=5))
    ax2.text(55.5, 10.3, "retreats", fontsize=9, color=C_RED, ha="center", weight="bold")
    ax2.text(80, 7.5, "wave-cut\ncliff", fontsize=10, color="white", weight="bold", ha="center", zorder=5)
    ax2.annotate("notch cut by waves", xy=(63, 4.2), xytext=(68, 1.2), fontsize=9.5, color=C_INK, weight="bold",
                 arrowprops=dict(arrowstyle="-|>", color=C_INK, lw=1.5), zorder=6, va="center")
    ax2.text(27, 1.3, "wave-cut platform", fontsize=9.5, color="white", weight="bold", ha="center", va="center", zorder=5)
    ax2.text(4, 5.8, "lake water level", fontsize=9, color=C_WATER, weight="bold")
    ax2.set_title("Cross-section: a cliff cut back by waves")
    fig.tight_layout()
    figs.save(fig, "shoreline",
              alt="Two diagrams of lake shoreline processes: a plan view where waves arriving at an angle move sand along the shore in a zigzag with net drift to the east and a spit growing across a bay, and a cross-section of a cliff being cut back by waves, leaving a notch and a wave-cut platform.",
              label="Longshore drift, a spit and a wave-cut platform",
              note="Waves arriving at an angle carry sand along the shore; waves attacking the base of a cliff cut a notch and leave a platform behind as the cliff retreats.",
              generator="fw_course.lessons.lake_formation_shorelines._shore")


# ----------------------------------------------------------------------------- build
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The first sheet sorts lakes by how their basins formed; the second shows what waves do along the shoreline.")

    _origins(ctx.figs)
    _shore(ctx.figs)

    # worked example 1: net drift for the plan-view figure (lake north, waves from NW)
    d1 = lakeform_drift_bearing("EW", "N", 315)
    ex.facts = {"fig_drift_bearing": d1}
    ex.worked_examples.append(worked_example(
        "Which way does the sand go?",
        "A straight shoreline runs east-west with the lake to the north. Waves approach from the northwest. Which way is the net movement of sand along the beach?",
        ["Waves named by where they come FROM: a wave from the northwest is travelling toward the southeast.",
         "Split that southeast motion into two parts: part of it points south, straight at the beach, and part points east, along the beach.",
         "The south part just pushes water up the beach (swash) and it drains back straight down (backwash); only the east part moves sand sideways, one zigzag step at a time.",
         f"Adding up many waves, the net movement of sand is toward the {BEARING_NAME[d1]}, which is longshore drift.",
         "Where the shoreline bends away to the south-east and the drift continues straight on, sand is dropped in open water and builds a spit out from the bend."],
        cite_terms=["longshore drift", "spit", "waves", "shoreline"],
        computed={"kind": "lakeform_drift_bearing", "inputs": {"shore_axis": "EW", "lake_side": "N", "wave_from_deg": 315}, "answer": d1}))

    ch, vy, lp, nk = 24.0, 12.0, 6.0, 0.5
    s_before = D.sinuosity(ch, vy)
    s_after = lakeform_sinuosity_after_cutoff(ch, vy, lp, nk)
    ex.facts.update({"sin_before": s_before, "sin_after": s_after})
    ex.worked_examples.append(worked_example(
        "How an oxbow lake changes a river",
        f"A river channel is {ch:.0f} km long between two points that are {vy:.0f} km apart in a straight line. A meander loop {lp:.1f} km long is cut off by a new {nk:.1f} km channel across its neck, "
        "leaving an oxbow lake. How did the river's sinuosity change? (Sinuosity = channel length ÷ straight-line valley length.)",
        [f"Before the cutoff: sinuosity = {ch:.0f} ÷ {vy:.0f} = {s_before:.2f}.",
         f"The cutoff removes the loop from the river's path: the channel length falls by {lp:.1f} km.",
         f"It also adds the short new channel: {ch:.0f} - {lp:.1f} + {nk:.1f} = {ch - lp + nk:.1f} km.",
         f"After the cutoff: sinuosity = {ch - lp + nk:.1f} ÷ {vy:.0f} = {s_after:.2f}.",
         f"The sinuosity fell from {s_before:.2f} to {s_after:.2f}: the river is straighter, and the abandoned loop is now a separate lake beside it."],
        cite_terms=["oxbow lake", "meander", "sinuosity"],
        computed={"kind": "lakeform_sinuosity_after_cutoff", "inputs": {"channel_km": ch, "valley_km": vy, "loop_km": lp, "neck_km": nk}, "answer": s_after}))

    org = {r["term"]: i for i, r in enumerate(ORIGINS)}
    sh = {r["term"]: i for i, r in enumerate(SHORE)}

    # 1, 2 vetted-table matches on lake origin
    ex.checkpoints.append(match_item(f"{SLUG}-calc-1", "How did the basin form?", ORIGINS, org["Tectonic (rift) lake"], rng,
                                     cite_terms=["tectonic", "rift lake", "faults"]))
    ex.checkpoints.append(match_item(f"{SLUG}-calc-2", "How did the basin form?", ORIGINS, org["Kettle lake"], rng,
                                     cite_terms=["kettle", "glacial", "ice"]))

    # 3 longshore drift direction
    ex.checkpoints.append(None)
    wf, axis, side = 45, "NS", "E"
    a3 = lakeform_drift_bearing(axis, side, wf)
    ex.checkpoints[-1] = checkpoint(
        f"{SLUG}-calc-3", "Longshore drift",
        "A straight shoreline runs north-south with the lake to the east. Waves approach from the northeast, so they are travelling toward the southwest. "
        "Which way is the net movement of sand along the beach?",
        "South, along the shore",
        [("North, along the shore", "Used the direction the waves come FROM instead of the direction they travel; the along-shore part of their motion points south."),
         ("West, straight up the beach", "That is the onshore part of the wave motion; it moves water up and back down the beach but gives no net sideways transport."),
         ("East, away from the beach into the lake", "Waves approaching the shore cannot carry sand offshore as their net movement; the drift runs along the shore.")],
        "The waves travel toward the southwest. The west part of that motion hits the beach and returns; the south part runs along the shoreline, so longshore drift is toward the south.",
        "application", rng, computed={"kind": "lakeform_drift_bearing", "inputs": {"shore_axis": axis, "lake_side": side, "wave_from_deg": wf}, "answer": a3},
        cite_terms=["longshore drift", "waves"])

    # 4 sinuosity after an oxbow cutoff
    ch4, vy4, lp4, nk4 = 22.0, 10.0, 7.0, 1.0
    a4 = lakeform_sinuosity_after_cutoff(ch4, vy4, lp4, nk4)
    ex.checkpoints.append(_nc(
        f"{SLUG}-calc-4", "Sinuosity after a cutoff",
        f"A river channel is {ch4:.0f} km long between two points {vy4:.0f} km apart in a straight line. A meander loop {lp4:.0f} km long is cut off by a {nk4:.0f} km channel through its neck, leaving an oxbow lake. "
        "Using sinuosity = channel length ÷ straight-line valley length, what is the river's sinuosity after the cutoff?",
        a4, [(D.sinuosity(ch4, vy4), "Used the channel length from before the cutoff; the cutoff shortens the river."),
             (D.sinuosity(ch4 - lp4, vy4), "Removed the loop but forgot to add the new neck channel, which is now part of the river."),
             (D.sinuosity(ch4 - lp4 - nk4, vy4), "Subtracted the new neck channel as well; the neck is added, because the river now flows through it.")],
        lambda v: f"{v:.2f}", f"New channel length = {ch4:.0f} - {lp4:.0f} + {nk4:.0f} = {ch4 - lp4 + nk4:.0f} km; sinuosity = {ch4 - lp4 + nk4:.0f} ÷ {vy4:.0f} = {a4:.2f}.",
        "application", rng, computed={"kind": "lakeform_sinuosity_after_cutoff", "inputs": {"channel_km": ch4, "valley_km": vy4, "loop_km": lp4, "neck_km": nk4}, "answer": a4},
        cite_terms=["oxbow lake", "sinuosity", "meander"]))

    # 5 cliff retreat time
    d5, r5 = 16.0, 0.4
    a5 = lakeform_years_to_reach(d5, r5)
    ex.checkpoints.append(_nc(
        f"{SLUG}-calc-5", "A retreating cliff",
        f"Waves wear back a lake-shore cliff at a steady {r5} m per year. The cliff edge is now {d5:.0f} m from a cabin. How many years until the cliff edge reaches the cabin?",
        a5, [(d5 * r5, "Multiplied distance by rate; time is distance divided by rate."),
             (r5 / d5, "Inverted the ratio: years = distance ÷ rate per year."),
             (d5 - r5, "Subtracted the rate from the distance; the units (m and m per year) cannot be subtracted.")],
        lambda v: f"{_fmt(v)} years", f"Time = distance ÷ rate = {d5:.0f} m ÷ {r5} m per year = {a5:.0f} years.",
        "application", rng, computed={"kind": "lakeform_years_to_reach", "inputs": {"distance_m": d5, "rate_m_per_yr": r5}, "answer": a5},
        cite_terms=["wave", "shoreline", "erosion"]))

    # 6 shoreline term match
    ex.checkpoints.append(match_item(f"{SLUG}-calc-6", "Name the shoreline feature", SHORE, sh["Spit"], rng,
                                     cite_terms=["spit", "longshore drift", "deposition"]))

    # 7 identify the origin from clues
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-7", "Read the clues",
        "After a strong earthquake, a new lake appears in a steep mountain valley. A pile of broken rock and soil that slid from the valley wall now lies across the river, and the lake fills the valley behind it. "
        "Which origin best describes this lake?",
        "A landslide-dam lake",
        [("An oxbow lake", "An oxbow lake sits in a cut-off meander loop on a floodplain, not behind rock debris in a mountain valley."),
         ("A kettle lake", "A kettle lake fills a hollow left by melted glacial ice; no glacier is involved here."),
         ("A tectonic (rift) lake", "The earthquake only triggered the slide; the basin was made by the blocked river, not by crust dropping between faults.")],
        "Debris from a slope failure dammed the river and water backed up behind it: a landslide-dam lake. Such lakes can be short-lived because the natural dam can fail suddenly.",
        "transfer", rng, computed={"kind": "table:lake_origin_clues", "clue": "debris_dam_across_valley", "answer": "Landslide-dam lake"},
        cite_terms=["landslide", "lake", "dam"]))
    return ex


def _fmt(v: float) -> str:
    return fnum(v, 1)
