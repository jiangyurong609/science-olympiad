"""fw-longitudinal-profile-base-level: long profile, gradient, base level, graded streams, aggradation and degradation.

Scope items 3.e.i and 3.e.ii. Facts checked against the local source pages:
  * Base_level: base level is the lower limit for erosion; the "ultimate" base level is sea level; local
    base levels exist (e.g. lakes, resistant rock); a relative FALL in base level triggers readjustment of
    river profiles, including knickpoint migration and abandoned ("hanging") terraces; when base level is
    stable or rising, rivers may AGGRADE; causes of change: sea-level change, tectonic movement, river capture,
    extensive sedimentation.
  * Ephemeral_stream (Profile): a stream's long profile begins at the source with steep gradients and ends
    with low gradients, wide floodplains and extensive meanders.
  * Knickpoint: a point where stream gradient changes suddenly; a drop in base level makes the river incise,
    starting at a knickpoint that migrates upstream.
  * Bar_(river_morphology): bars show where sediment supply exceeds transport capacity.
  * NOT in the local pages (standard textbook geomorphology, Mackin 1948; Lane's balance): the definition of a
    GRADED stream (slope and channel adjusted so that, over the long term, transport capacity just matches the
    sediment load supplied, so the profile neither aggrades nor degrades) and the rule that load supplied above
    capacity means aggradation while capacity above load means degradation. These are used in definitions only.
"""
from __future__ import annotations

import numpy as np

from app.services.fw_course import derive as D
from app.services.fw_course.derive import derive
from app.services.fw_course.common import (
    C_BROWN, C_GREEN, C_INK, C_ORANGE, C_PURPLE, C_RED, C_ROCK, C_SAND, C_WATER, C_WATER_LIGHT,
    BuildCtx, LessonExtras, Refuse, checkpoint, fnum, match_item, numeric_choices, worked_example,
)

SLUG = "fw-longitudinal-profile-base-level"


@derive("prof_reach_gradients")
def reach_gradients(dist_km: list, elev_m: list) -> list:
    return [D.gradient_per_km(elev_m[i], elev_m[i + 1], dist_km[i + 1] - dist_km[i]) for i in range(len(dist_km) - 1)]


@derive("prof_profile_shape")
def profile_shape(grads: list) -> str:
    if all(a > b for a, b in zip(grads, grads[1:])):
        return "concave-up"
    if all(a < b for a, b in zip(grads, grads[1:])):
        return "convex-up"
    if len({round(g, 9) for g in grads}) == 1:
        return "straight"
    return "irregular"


@derive("prof_knickpoint_reach")
def knickpoint_reach(grads: list) -> int:
    """Index of the one reach steeper than the reach immediately upstream of it."""
    hits = [i for i in range(1, len(grads)) if grads[i] > grads[i - 1]]
    if len(hits) != 1:
        raise Refuse(f"{len(hits)} reaches steeper than their upstream neighbour")
    return hits[0]


TERM_ROWS = [
    {"term": "Graded stream", "group": "equilibrium", "desc": "A stream whose slope and channel have adjusted so that its transport capacity just matches the sediment load supplied, so over the long term it neither builds up nor cuts down its bed."},
    {"term": "Base level", "group": "equilibrium", "desc": "The lowest level to which a stream can erode its bed, usually sea level or the surface of a lake it flows into."},
    {"term": "Aggradation", "group": "response", "desc": "Net deposition that raises the level of a stream bed or valley floor."},
    {"term": "Degradation", "group": "response", "desc": "Net erosion that lowers the level of a stream bed (downcutting or incision)."},
    {"term": "Knickpoint", "group": "profile", "desc": "A point on a stream's profile where the gradient changes suddenly, such as a waterfall."},
    {"term": "Longitudinal profile", "group": "profile", "desc": "A graph of the elevation of a stream's bed against distance along its course from source to mouth."},
]

# ------------------------------------------------------------------ the profile used by figures and the worked example
W_DIST = [0, 10, 30, 60, 100]          # km from source
W_ELEV = [690, 390, 190, 40, 0]        # m above sea level; the mouth is at sea level (base level)


def _profile_figure(figs) -> None:
    grads = reach_gradients(W_DIST, W_ELEV)
    fig, ax = figs.new(8, 6)
    cols = ["#b5651d", "#d89a52", "#8fbf9f", "#4c9fc9"]
    for i in range(4):
        x0, x1 = W_DIST[i], W_DIST[i + 1]
        ax.fill_between([x0, x1], [W_ELEV[i], W_ELEV[i + 1]], 0, color=cols[i], alpha=0.35)
        ax.axvline(x1, color="#999999", lw=0.8, ls=":") if i < 3 else None
        mx = (x0 + x1) / 2
        ax.text(mx, 900, f"reach {i + 1}\n{x1 - x0:g} km\n{grads[i]:g} m/km", ha="center", va="top", fontsize=9.5,
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=cols[i], alpha=0.95))
    ax.plot(W_DIST, W_ELEV, color=C_INK, lw=2.8, marker="o", ms=7, zorder=4)
    for x, e in zip(W_DIST, W_ELEV):
        ax.text(x + 1.5, e + 20, f"{e} m", ha="left", va="bottom", fontsize=9) if x < 100 else ax.text(x - 1.5, e + 20, f"{e} m", ha="right", va="bottom", fontsize=9)
    ax.axhline(0, color=C_WATER, lw=2.2)
    ax.text(99, -45, "sea level = base level", ha="right", va="top", fontsize=9.5, color="#0b4f8a")
    ax.set_xlim(-3, 104)
    ax.set_ylim(-110, 920)
    ax.set_xlabel("Distance from source (km)")
    ax.set_ylabel("Elevation of stream bed (m)")
    ax.set_title("A longitudinal profile: steep upstream, gentle downstream")
    figs.save(fig, "profile",
              alt="Longitudinal profile of a stream from a 690 metre source to sea level 100 kilometres away, curving concave-up, split into four reaches whose gradients fall from 30 metres per kilometre in the first reach to 1 metre per kilometre in the last.",
              label="One stream's longitudinal profile", note=f"Gradient = drop / length for each reach: {', '.join(f'{g:g}' for g in grads)} m/km, getting gentler downstream.",
              generator="fw_course.lessons.longitudinal_profile_base_level._profile_figure")


def _response_figure(figs) -> None:
    fig, axes = figs.new(8, 6, nrows=2, ncols=1, sharex=True)
    X, H = 100.0, 690.0
    x = np.linspace(0, X, 300)
    z0 = H * (1 - x / X) ** 2
    # base-level fall: new graded profile below the old one, current profile joined by a knickpoint
    fall = 100.0
    z1 = z0 - fall * (x / X) ** 2
    xk = 62.0
    cur = np.where(x <= xk, z0, np.nan)
    after = np.where(x >= xk + 4, z1, np.nan)
    ax = axes[0]
    ax.plot(x, z0, color="#888888", lw=1.8, ls="--", label="old profile")
    ax.plot(x, cur, color=C_INK, lw=3)
    ax.plot(x, after, color=C_INK, lw=3, label="profile now")
    ax.plot([xk, xk + 4], [np.interp(xk, x, z0), np.interp(xk + 4, x, z1)], color=C_RED, lw=3.5)
    ax.annotate("knickpoint\nmigrates upstream", xy=(xk, np.interp(xk, x, z0)), xytext=(22, 480), fontsize=10, color=C_RED, weight="bold",
                arrowprops=dict(arrowstyle="->", color=C_RED, lw=1.8), ha="left")
    ax.annotate("", xy=(xk - 16, np.interp(xk - 16, x, z0) + 45), xytext=(xk - 1, np.interp(xk - 1, x, z0) + 45), arrowprops=dict(arrowstyle="-|>", color=C_RED, lw=2.5))
    ax.axhline(0, color=C_WATER, lw=1.5, ls="-")
    ax.axhline(-fall, color=C_WATER, lw=2.2)
    ax.text(2, -fall - 10, "new, lower base level", fontsize=9.5, color="#0b4f8a", va="top")
    ax.text(2, 12, "old base level", fontsize=9.5, color="#0b4f8a", va="bottom")
    ax.set_ylim(-200, 720)
    ax.set_title("Base level falls: the river cuts down", loc="left", fontsize=11)
    ax.legend(loc="upper right", fontsize=9, frameon=False)
    # aggradation: load exceeds capacity, bed raised downstream
    fill = 150.0
    z2 = z0 + fill * np.sin(np.pi * x / X) ** 2 * (x / X)
    ax = axes[1]
    ax.fill_between(x, z0, z2, color=C_SAND, ec=C_BROWN, lw=1.2, label="sediment fill")
    ax.plot(x, z0, color="#888888", lw=1.8, ls="--", label="old profile")
    ax.plot(x, z2, color=C_INK, lw=3, label="profile now")
    ax.annotate("aggradation: bed builds up", xy=(66, np.interp(66, x, z0 + 0.5 * (z2 - z0))), xytext=(30, 420), fontsize=10, color="#6b4a1a", weight="bold",
                arrowprops=dict(arrowstyle="->", color="#6b4a1a", lw=1.8), ha="left")
    ax.axhline(0, color=C_WATER, lw=2.2)
    ax.set_ylim(-60, 720)
    ax.set_title("Load supplied exceeds capacity (or base level rises): the river builds up", loc="left", fontsize=11)
    ax.legend(loc="upper right", fontsize=9, frameon=False)
    for a in axes:
        a.set_ylabel("Elevation (m)")
    axes[1].set_xlabel("Distance from source (km)")
    fig.tight_layout()
    figs.save(fig, "response",
              alt="Two stacked profile sketches. Top: after base level falls, a steep knickpoint forms near the mouth and moves upstream while the lower reach is cut down below the old profile. Bottom: when load exceeds capacity, sediment fills the lower valley and the bed rises above the old profile.",
              label="Degradation and aggradation", note="A fall in base level makes the river incise from the mouth upward; extra load or a rising base level makes it build up.",
              generator="fw_course.lessons.longitudinal_profile_base_level._response_figure")


def _balance_figure(figs, supply, capacity) -> None:
    fig, ax = figs.new(8, 6)
    cases = [("Graded\n(in balance)", supply, capacity, "no net change"),
             ("Load increases", supply * 2, capacity, "aggradation"),
             ("Load decreases", supply // 2, capacity, "degradation")]
    w = 0.34
    for i, (name, s, c, outcome) in enumerate(cases):
        ax.bar(i - w / 2, s, w, color=C_BROWN, edgecolor=C_INK, hatch="//", label="Sediment load supplied" if i == 0 else None)
        ax.bar(i + w / 2, c, w, color=C_WATER_LIGHT, edgecolor=C_INK, hatch="..", label="Transport capacity" if i == 0 else None)
        ax.text(i - w / 2, s + 4, f"{s}", ha="center", fontsize=10, weight="bold")
        ax.text(i + w / 2, c + 4, f"{c}", ha="center", fontsize=10, weight="bold")
        ax.text(i, -50, outcome, ha="center", va="top", fontsize=10.5, weight="bold", color=C_PURPLE)
    ax.set_xticks(range(3))
    ax.set_xticklabels([c[0] for c in cases], fontsize=10)
    ax.tick_params(axis="x", pad=6)
    ax.set_ylim(0, 245)
    ax.set_ylabel("Sediment (relative units per day)")
    ax.legend(loc="upper left", fontsize=9.5, frameon=False)
    ax.set_title("Load against capacity decides whether a reach builds up or cuts down")
    ax.title.set_fontsize(11)
    figs.save(fig, "balance",
              alt="Grouped bars comparing sediment load supplied with transport capacity in three cases: equal in a graded stream, load double capacity leading to aggradation, and load half of capacity leading to degradation.",
              label="Load and capacity in balance", note="In a graded stream load and capacity match; unbalancing them changes the bed.",
              generator="fw_course.lessons.longitudinal_profile_base_level._balance_figure")


# ------------------------------------------------------------------ build
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The profile gives gradients reach by reach, the response sketch shows what a fall in base level or a surplus of sediment does to it, and the bars show the load and capacity balance behind a graded stream.")
    grads_w = reach_gradients(W_DIST, W_ELEV)
    shape_w = profile_shape(grads_w)
    mean_w = D.gradient_per_km(W_ELEV[0], W_ELEV[-1], W_DIST[-1] - W_DIST[0])
    ex.facts = {"dist_km": W_DIST, "elev_m": W_ELEV, "reach_gradients": grads_w, "shape": shape_w, "mean_gradient": mean_w}
    _profile_figure(ctx.figs)
    _response_figure(ctx.figs)
    _balance_figure(ctx.figs, 100, 100)

    stat = ", ".join(f"km {d}: {e} m" for d, e in zip(W_DIST, W_ELEV))
    ex.worked_examples.append(worked_example(
        "Gradients along a stream",
        f"A stream's bed was surveyed at these distances from its source and elevations above sea level: {stat}. The stream enters the sea at km {W_DIST[-1]}. "
        "Find the gradient of each reach in m/km and describe the shape of the profile.",
        [f"Gradient = (elevation at the upstream end - elevation at the downstream end) / reach length, in metres per kilometre.",
         f"Reach 1 (km {W_DIST[0]} to {W_DIST[1]}): ({W_ELEV[0]} - {W_ELEV[1]}) / {W_DIST[1] - W_DIST[0]} = {grads_w[0]:g} m/km. Reach 2 (km {W_DIST[1]} to {W_DIST[2]}): ({W_ELEV[1]} - {W_ELEV[2]}) / {W_DIST[2] - W_DIST[1]} = {grads_w[1]:g} m/km.",
         f"Reach 3 (km {W_DIST[2]} to {W_DIST[3]}): ({W_ELEV[2]} - {W_ELEV[3]}) / {W_DIST[3] - W_DIST[2]} = {grads_w[2]:g} m/km. Reach 4 (km {W_DIST[3]} to {W_DIST[4]}): ({W_ELEV[3]} - {W_ELEV[4]}) / {W_DIST[4] - W_DIST[3]} = {grads_w[3]:g} m/km.",
         f"The gradient falls downstream ({', '.join(f'{g:g}' for g in grads_w)} m/km), so the profile is {shape_w}: steep near the source and gentle near the mouth.",
         f"The average gradient over the whole {W_DIST[-1]} km is ({W_ELEV[0]} - {W_ELEV[-1]}) / {W_DIST[-1]} = {fnum(mean_w, 1)} m/km, which hides how steep the first reach is.",
         f"The mouth is at sea level, the base level, so the stream cannot cut its bed below {W_ELEV[-1]} m at km {W_DIST[-1]}."],
        cite_terms=["longitudinal profile", "gradient", "base level"],
        computed={"kind": "prof_profile_shape", "inputs": {"grads": grads_w}, "answer": shape_w}))

    # ---- calc-1: gradient in m/km
    kmA, eA, kmB, eB = 15, 340, 40, 215
    a1 = D.gradient_per_km(eA, eB, kmB - kmA)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-1", "Gradient between two stations",
        f"Station A is {kmA} km below the river's head with a bed elevation of {eA} m. Station B is {kmB} km below the river's head with a bed elevation of {eB} m. What is the stream gradient between A and B in metres per kilometre (drop in elevation divided by distance along the stream)?",
        a1, [((kmB - kmA) / (eA - eB), "Divided distance by drop; gradient is the drop (rise) over the run."),
             (eA / (kmB - kmA), "Divided the elevation at A by the distance; the drop between the stations (A minus B) is needed."),
             ((eA - eB) / ((kmB - kmA) * 1000), "Converted the distance to metres, which gives metres per metre, not metres per kilometre.")],
        lambda v: f"{v:g} m/km" if v >= 0.01 else f"{v:g} m/km", f"Drop = {eA} - {eB} = {eA - eB} m over {kmB - kmA} km, so gradient = {eA - eB} / {kmB - kmA} = {a1:g} m/km.",
        "application", rng, computed={"kind": "gradient_per_km", "inputs": {"elev_a": eA, "elev_b": eB, "distance_km": kmB - kmA}, "answer": a1},
        cite_terms=["gradient", "longitudinal profile"]))

    # ---- calc-2: steepest reach is not the longest or the biggest drop
    d2 = [0, 8, 60, 90, 120]
    e2 = [520, 400, 296, 56, 26]
    g2 = reach_gradients(d2, e2)
    names = ["A", "B", "C", "D"]
    best = int(np.argmax(g2))
    longest = int(np.argmax([d2[i + 1] - d2[i] for i in range(4)]))
    biggest = int(np.argmax([e2[i] - e2[i + 1] for i in range(4)]))
    assert len({best, longest, biggest, 3}) == 4
    rows = "; ".join(f"Reach {names[i]} runs from km {d2[i]} ({e2[i]} m) to km {d2[i + 1]} ({e2[i + 1]} m)" for i in range(4))
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-2", "Steepest is not biggest drop",
        f"Bed elevations were surveyed along a stream. {rows}. Gradient = drop / reach length. Which reach is steepest?",
        f"Reach {names[best]}",
        [(f"Reach {names[biggest]}", f"Chose the reach with the biggest drop ({e2[biggest] - e2[biggest + 1]} m), but it is spread over {d2[biggest + 1] - d2[biggest]} km; gradient divides drop by length."),
         (f"Reach {names[longest]}", f"Chose the longest reach ({d2[longest + 1] - d2[longest]} km); length alone says nothing about steepness."),
         ("Reach D", "Chose the last reach as though streams are steepest at the mouth; its gradient is the smallest here.")],
        "Gradients: " + ", ".join(f"{names[i]} = {g2[i]:g} m/km" for i in range(4)) + f". Reach {names[best]} is steepest.",
        "application", rng, computed={"kind": "prof_reach_gradients", "inputs": {"dist_km": d2, "elev_m": e2}, "answer": g2},
        cite_terms=["gradient", "longitudinal profile"]))

    # ---- calc-3: knickpoint reach
    d3 = [0, 20, 45, 60, 100]
    e3 = [600, 400, 300, 180, 160]
    g3 = reach_gradients(d3, e3)
    ki = knickpoint_reach(g3)
    labels = [f"km {d3[i]} to {d3[i + 1]}" for i in range(4)]
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-3", "Find the knickpoint reach",
        f"A stream's bed elevation is {', '.join(f'{e} m at km {d}' for d, e in zip(d3, e3))}. A knickpoint reach is a reach that is steeper than the reach immediately upstream of it. Which reach contains the knickpoint?",
        labels[ki],
        [(labels[0], "This is the steepest reach overall, but it has no reach upstream of it to compare with; a knickpoint is a break in the downstream trend."),
         (labels[1], f"Its gradient ({g3[1]:g} m/km) is gentler than the reach above ({g3[0]:g} m/km), which is the normal downstream trend."),
         (labels[3], f"It is the longest and lowest reach, but its gradient ({g3[3]:g} m/km) is gentler than the reach above it.")],
        "Gradients: " + ", ".join(f"{labels[i]} = {g3[i]:g} m/km" for i in range(4)) + f". Only {labels[ki]} is steeper than the reach upstream of it, so it holds the knickpoint.",
        "application", rng, computed={"kind": "prof_knickpoint_reach", "inputs": {"grads": g3}, "answer": ki},
        cite_terms=["knickpoint", "gradient"]))

    # ---- calc-4: shape of profile
    d4 = [0, 12, 36, 70, 120]
    e4 = [900, 600, 330, 160, 40]
    g4 = reach_gradients(d4, e4)
    sh4 = profile_shape(g4)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-4", "Shape of the profile",
        f"A stream's bed is at {', '.join(f'{e} m at km {d}' for d, e in zip(d4, e4))}. Working out the gradient of each reach from upstream to downstream, which description fits the profile?",
        "Concave-up: the gradient decreases downstream.",
        [("Convex-up: the gradient increases downstream.", "Reversed: the gradients here shrink from reach to reach."),
         ("Straight: the gradient is the same in every reach.", "The reach gradients are different, so the profile is not a straight line."),
         ("Stepped: the gradient alternates between steep and flat reaches.", "The gradients fall steadily in one direction rather than alternating.")],
        "Gradients: " + ", ".join(f"{g:g}" for g in g4) + " m/km, decreasing every reach, which is the concave-up shape typical of a stream profile.",
        "application", rng, computed={"kind": "prof_profile_shape", "inputs": {"grads": g4}, "answer": sh4},
        cite_terms=["longitudinal profile", "concave", "gradient"]))

    # ---- calc-5: base level falls (transfer)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-5", "Sea level falls",
        "A river that reaches the sea has been in equilibrium for a long time. Sea level, which is its base level, now falls by 25 m. What is the expected response of the river?",
        "It cuts down (degrades), starting at the mouth, and a knickpoint migrates upstream.",
        [("It builds up (aggrades) along its lower course, because the sea moved away.", "Aggradation is the response to a stable or rising base level or extra sediment; a falling base level steepens the lower profile and makes the river incise."),
         ("Nothing changes upstream or downstream, because a river's profile is fixed by its source.", "The base level is the lower limit for erosion, so changing it changes the whole profile."),
         ("It cuts down only at the mouth, and the reaches upstream are never affected.", "The incision spreads upstream as a knickpoint migrates, so the whole profile eventually adjusts.")],
        "A fall in base level steepens the profile at the mouth. The river incises there, and the steep step (knickpoint) moves upstream as the new profile is cut.",
        "transfer", rng, computed={"kind": "table:base_level_response", "answer": "degradation with upstream knickpoint migration"},
        cite_terms=["base level", "knickpoint", "degradation"]))

    # ---- calc-6: graded stream definition
    idx = {r["term"]: i for i, r in enumerate(TERM_ROWS)}
    ex.checkpoints.append(match_item(f"{SLUG}-calc-6", "Name the idea", TERM_ROWS, idx["Graded stream"], rng,
                                     lead="Which term fits this description?", cite_terms=["graded", "dynamic equilibrium"]))

    # ---- calc-7: more sediment than the stream can carry (transfer)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-7", "A flood of sediment",
        "A river has long been in balance. Its discharge stays the same, but landslides after a wildfire double the amount of sediment delivered to one reach. Its transport capacity is unchanged. What is the most likely response in that reach?",
        "Aggradation: the surplus sediment cannot be carried, so it is deposited and the bed builds up.",
        [("Degradation: the extra sediment erodes the bed faster and lowers it.", "Capacity has not changed, so the surplus load cannot be carried; it is deposited, not used to erode."),
         ("No response, because a river in balance is unaffected by changes in load.", "A river in balance is sensitive to its load; when the load exceeds what the river can carry, the bed responds."),
         ("The base level rises, because sediment is added to the stream.", "Base level is the elevation of the sea or lake the stream drains to; delivering sediment does not change it.")],
        "When the load supplied exceeds the transport capacity, and the capacity does not change, the surplus cannot be carried and is deposited. The bed aggrades in that reach.",
        "transfer", rng, computed={"kind": "table:load_vs_capacity", "answer": "aggradation"},
        cite_terms=["aggradation", "sediment supply", "capacity", "graded"]))
    return ex
