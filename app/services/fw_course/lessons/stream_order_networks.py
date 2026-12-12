"""fw-stream-order-networks: Strahler stream order, tributaries, confluences and the bifurcation ratio.

Scope item 3.c.ii. Facts supported by the lesson source Wikipedia "Stream order": in the Strahler system the
outermost tributaries are first order; two streams of the SAME order that merge form a stream one order higher;
where streams of DIFFERENT order merge, the result keeps the higher of the two numbers; the system is scale
dependent (the larger the map scale, the more orders of stream may be revealed); Strahler order underlies the
bifurcation ratio, drainage density and frequency; the Shreve system adds the two numbers at a confluence.
The bifurcation ratio Rb = N(order k) / N(order k+1) is the pinned convention in derive.py.

Every network is a rooted tree: children[x] lists the segments that join at the top of segment x. The order of
each segment comes from derive.strahler_orders, so the figures, the worked example and the checkpoints can
never disagree with the rule.
"""
from __future__ import annotations

import math

import numpy as np

from app.services.fw_course import derive as D
from app.services.fw_course.common import (
    C_INK, C_ORANGE, C_RED, C_ROCK, BuildCtx, LessonExtras, Refuse, _plt, checkpoint, fnum,
    match_item, numeric_choices, worked_example,
)
from app.services.fw_course.derive import derive

SLUG = "fw-stream-order-networks"

ORDER_COLOR = {1: "#6baed6", 2: "#2171b5", 3: "#08519c", 4: "#08306b", 5: "#041f4a"}
ORDER_WIDTH = {1: 1.4, 2: 2.6, 3: 3.8, 4: 5.2, 5: 6.4}

TERMS = [
    {"term": "Confluence", "group": "place",
     "desc": "The place where two streams join."},
    {"term": "Tributary", "group": "stream",
     "desc": "A smaller stream that flows into a larger stream or river."},
    {"term": "First-order stream", "group": "order",
     "desc": "An outermost (headwater) stream that has no tributaries of its own."},
    {"term": "Strahler stream order", "group": "order",
     "desc": "A numbering of streams in which two streams of the same order that join make a stream one order higher."},
    {"term": "Shreve stream order", "group": "order",
     "desc": "A numbering of streams in which the numbers of the two streams are added at each confluence."},
    {"term": "Bifurcation ratio", "group": "ratio",
     "desc": "The number of streams of one order divided by the number of streams of the next higher order."},
    {"term": "Outlet", "group": "place",
     "desc": "The point where all the streams of a basin leave it."},
]


# ----------------------------------------------------------------------------- network helpers
@derive("wsn_stream_counts")
def stream_counts(children: dict) -> dict:
    """Number of STREAMS of each Strahler order. A stream is counted once where its order is created:
    a headwater, or a confluence of equal highest-order streams. A segment that merely continues a stream
    after a lower-order tributary joins is the same stream and is not counted again."""
    orders = D.strahler_orders(children)
    counts: dict[int, int] = {}
    for node, o in orders.items():
        kids = [orders[c] for c in children.get(node, [])]
        if not kids or o > max(kids):
            counts[o] = counts.get(o, 0) + 1
    return dict(sorted(counts.items()))


def _all_nodes(children):
    nodes = set(children)
    for kids in children.values():
        nodes.update(kids)
    return nodes


def _root(children):
    roots = set(children) - {c for kids in children.values() for c in kids}
    if len(roots) != 1:
        raise Refuse(f"network needs exactly one outlet, got {roots}")
    return roots.pop()


def _leaves(children, node=None):
    node = node or _root(children)
    kids = children.get(node, [])
    if not kids:
        return [node]
    out = []
    for c in kids:
        out += _leaves(children, c)
    return out


def _add_order_rule(children, node):
    """Common error: every confluence raises the order by one above the larger input."""
    kids = children.get(node, [])
    if not kids:
        return 1
    return max(_add_order_rule(children, c) for c in kids) + 1


def _shreve(children, node):
    kids = children.get(node, [])
    return 1 if not kids else sum(_shreve(children, c) for c in kids)


def _depth_confluences(children, node):
    """Number of confluences met going up the longest path from this segment."""
    kids = children.get(node, [])
    return 0 if not kids else 1 + max(_depth_confluences(children, c) for c in kids)


def _join_text(children, names):
    """Plain-language description of how the segments join, upstream first."""
    root = _root(children)
    order_done, seq = set(), []

    def visit(n):
        for c in children.get(n, []):
            visit(c)
        if children.get(n) and n not in order_done:
            order_done.add(n)
            seq.append(n)

    visit(root)
    sent = []
    for n in seq:
        kids = [names[c] for c in children[n]]
        joined = " and ".join(kids) if len(kids) == 2 else ", ".join(kids[:-1]) + " and " + kids[-1]
        sent.append(f"{joined} join to make {names[n]}.")
    return " ".join(sent)


def _layout(children, rng):
    root = _root(children)
    leaves = _leaves(children)
    xs, ys = {}, {}
    for i, lf in enumerate(leaves):
        xs[lf] = float(i)

    def place_x(n):
        kids = children.get(n, [])
        if kids:
            for c in kids:
                place_x(c)
            xs[n] = sum(xs[c] for c in kids) / len(kids)

    place_x(root)
    ys[root] = 1.1 + 0.3 * rng.random()

    def place_y(n):
        for c in children.get(n, []):
            leaf = not children.get(c)
            ys[c] = ys[n] + (1.1 + 0.9 * rng.random() if leaf else 0.8 + 0.5 * rng.random())
            place_y(c)

    place_y(root)
    # leaves end at a ragged but common-looking top: stretch them so sources line up better
    top = max(ys.values())
    for lf in leaves:
        ys[lf] = ys[lf] + 0.35 * (top - ys[lf])
    return xs, ys, root


def _curve(p0, p1, n=30):
    """Smooth stream-like S curve from p0 (upstream) to p1 (downstream), vertical at both ends."""
    t = np.linspace(0, 1, n)
    x0, y0 = p0
    x1, y1 = p1
    ymid = (y0 + y1) / 2
    # cubic bezier with vertical tangents
    bx = (1 - t) ** 3 * x0 + 3 * (1 - t) ** 2 * t * x0 + 3 * (1 - t) * t ** 2 * x1 + t ** 3 * x1
    by = (1 - t) ** 3 * y0 + 3 * (1 - t) ** 2 * t * ymid + 3 * (1 - t) * t ** 2 * ymid + t ** 3 * y1
    return bx, by


def _draw_network(ax, children, rng, badges=True, label_outlet=True, badge_r=0.2, fs=8.5):
    orders = D.strahler_orders(children)
    xs, ys, root = _layout(children, rng)
    parent = {c: p for p, kids in children.items() for c in kids}
    # draw high orders on top
    for n in sorted(orders, key=lambda k: orders[k]):
        end = (xs[parent[n]], ys[parent[n]]) if n in parent else (xs[n], 0.0)
        bx, by = _curve((xs[n], ys[n]), end)
        ax.plot(bx, by, color=ORDER_COLOR[orders[n]], lw=ORDER_WIDTH[orders[n]], solid_capstyle="round", zorder=2 + orders[n])
    if badges:
        for n in orders:
            end = (xs[parent[n]], ys[parent[n]]) if n in parent else (xs[n], 0.0)
            bx, by = _curve((xs[n], ys[n]), end)
            mx, my = bx[len(bx) // 2], by[len(by) // 2]
            ax.text(mx, my, str(orders[n]), ha="center", va="center", fontsize=fs, weight="bold", zorder=21,
                    bbox=dict(boxstyle="circle,pad=0.22", fc="white", ec=C_INK, lw=1.0))
    if label_outlet:
        ax.scatter([xs[root]], [0], marker="v", s=120, color=C_ORANGE, edgecolor=C_INK, zorder=30)
        ax.text(xs[root] + 0.35, -0.02, "Outlet", fontsize=10, weight="bold", va="center")
    return orders, xs, ys


# ----------------------------------------------------------------------------- figures
def _confluence_panel(ax, kids, result, title, note, trap=False):
    ax.set_xlim(-1.6, 1.6)
    ax.set_ylim(-1.3, 1.75)
    ax.axis("off")
    ax.set_title(title, fontsize=10, pad=2)
    for xk, o in zip((-0.9, 0.9), kids):
        ax.plot([xk, 0], [1.2, 0], color=ORDER_COLOR[o], lw=ORDER_WIDTH[o], solid_capstyle="round")
        ax.text(xk * 0.72, 0.9, str(o), ha="center", va="center", fontsize=9.5, weight="bold", zorder=6,
                bbox=dict(boxstyle="circle,pad=0.25", fc="white", ec=C_INK))
    ax.plot([0, 0], [0, -0.85], color=ORDER_COLOR[result], lw=ORDER_WIDTH[result], solid_capstyle="round")
    ax.text(0, -0.5, str(result), ha="center", va="center", fontsize=9.5, weight="bold", zorder=6,
            bbox=dict(boxstyle="circle,pad=0.25", fc="white", ec=C_RED if trap else C_INK, lw=2.0 if trap else 1.0))
    ax.text(0, -1.2, note, ha="center", va="center", fontsize=8.8)


def _figure_rules(figs, rng):
    plt = _plt()
    fig = plt.figure(figsize=(8, 6))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 1.55], hspace=0.28, wspace=0.12)
    panels = [((1, 1), 2, "Equal orders join", "1 + 1 makes 2"),
              ((2, 2), 3, "Equal orders join", "2 + 2 makes 3"),
              ((2, 1), 2, "Unequal orders join", "2 + 1 stays 2")]
    for k, (kids, res, title, note) in enumerate(panels):
        _confluence_panel(fig.add_subplot(gs[0, k]), kids, res, title, note, trap=(k == 2))
    ax = fig.add_subplot(gs[1, :])
    children = {"out": ["p", "q"], "p": ["p1", "p2"], "q": ["q2", "q1c"], "q2": ["q1a", "q1b"]}
    _, xs, _ = _draw_network(ax, children, rng, badge_r=0.17)
    ax.set_xlim(-0.8, 4.5)
    ax.set_ylim(-0.5, 5.0)
    ax.axis("off")
    ax.text(-0.75, 0.9, "Colour and width grow with order;\nthe number on each stream\nis its order.", ha="left", va="top", fontsize=9)
    fig.suptitle("Strahler stream order: the two rules", fontsize=12, weight="bold", y=0.98)
    figs.save(fig, "rules", alt="Three small confluence diagrams (1 plus 1 makes 2, 2 plus 2 makes 3, and 2 plus 1 stays 2) above a small stream network whose segments are numbered with their Strahler order and drawn thicker as the order rises.",
              label="How Strahler order is assigned", note="Order rises only where two streams of the same order meet; a lower-order tributary joining a larger stream leaves its order unchanged.",
              generator="fw_course.lessons.stream_order_networks._figure_rules")
    return children


def _figure_network(figs, children, counts, rng):
    plt = _plt()
    fig, ax = figs.new(8, 6)
    orders, xs, ys = _draw_network(ax, children, rng)
    nl = len(_leaves(children))
    ax.set_xlim(-0.8, nl + 0.2)
    ax.set_ylim(-0.6, max(ys.values()) + 0.5)
    ax.axis("off")
    ax.set_title("A fourth-order stream network, every segment numbered")
    # table of counts
    rows = [f"Order {k}: {v} stream{'s' if v != 1 else ''}" for k, v in counts.items()]
    ax.text(-0.7, 1.7, "Streams counted by order\n" + "\n".join(rows), fontsize=9.5, va="top", ha="left",
            bbox=dict(boxstyle="round,pad=0.4", fc="white", ec=C_ROCK))
    ax.text(nl + 0.1, max(ys.values()) + 0.35, "A stream is counted once, where its\norder is first reached.", fontsize=9, ha="right", va="top")
    figs.save(fig, "network", alt="Plan view of a stream network with every segment labelled with its Strahler order from 1 to 4, line width growing with order, an outlet marker at the bottom and a box listing how many streams there are of each order.",
              label="A fourth-order network", note="Counting the streams of each order gives the numbers that the bifurcation ratio is built from.",
              generator="fw_course.lessons.stream_order_networks._figure_network")


# ----------------------------------------------------------------------------- scenario networks
NET = {
    "out": ["P2", "Q2"], "P2": ["P", "E"], "P": ["A2", "B"], "A2": ["A", "x1"], "A": ["a1", "a2"], "B": ["b1", "b2"],
    "E": ["e1", "e2"], "Q2": ["Q", "x2"], "Q": ["C2", "D"], "C2": ["C", "x3"], "C": ["c1", "c2"], "D": ["d1", "d2"],
}


def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    lrng = ctx.rng("layout")
    ex = LessonExtras(figure_intro="The first drawing shows the two ordering rules; the second numbers every segment of a bigger network.")
    _figure_rules(ctx.figs, ctx.rng("layout-rules"))
    orders = D.strahler_orders(NET)
    counts = stream_counts(NET)
    if orders["out"] != 4 or counts != {1: 13, 2: 5, 3: 2, 4: 1}:
        raise Refuse(f"worked network changed: {orders['out']} {counts}")
    _figure_network(ctx.figs, NET, counts, lrng)
    rb = {k: D.bifurcation_ratio(counts[k], counts[k + 1]) for k in (1, 2, 3)}
    rb_mean = sum(rb.values()) / 3
    ex.facts = {"outlet_order": orders["out"], "counts": counts, "rb": {str(k): round(v, 4) for k, v in rb.items()},
                "rb_mean": round(rb_mean, 4)}

    ex.worked_examples.append(worked_example(
        "Order a network and find its bifurcation ratios",
        f"The network in the second drawing has {counts[1]} first-order streams, {counts[2]} second-order streams, {counts[3]} third-order streams and "
        f"{counts[4]} fourth-order stream. Find the bifurcation ratio between each pair of neighbouring orders and their average.",
        ["Strahler order starts at 1 for every headwater stream; a stream rises one order only where two streams of the SAME order join, so a first-order tributary that joins a second-order stream leaves it second order.",
         f"Count the streams of each order: order 1 has {counts[1]}, order 2 has {counts[2]}, order 3 has {counts[3]} and order 4 has {counts[4]}.",
         f"The bifurcation ratio is the number of streams of one order divided by the number of the next higher order, so Rb(1 to 2) = {counts[1]} / {counts[2]} = {fnum(rb[1], 2)}.",
         f"Rb(2 to 3) = {counts[2]} / {counts[3]} = {fnum(rb[2], 2)} and Rb(3 to 4) = {counts[3]} / {counts[4]} = {fnum(rb[3], 2)}.",
         f"The average of the three ratios is ({fnum(rb[1], 2)} + {fnum(rb[2], 2)} + {fnum(rb[3], 2)}) / 3 = {fnum(rb_mean, 2)}, to two decimals, so each order has roughly {fnum(rb_mean, 1)} times as many streams as the next higher order."],
        cite_terms=["Strahler", "stream order", "bifurcation ratio", "tributary"],
        computed={"kind": "bifurcation_ratio", "inputs": {"n_lower": counts[1], "n_higher": counts[2]}, "answer": rb[1]}))

    cp = ex.checkpoints

    # ---- 1: outlet order of a described network (computed by the rule)
    n1 = {"R": ["S", "T"], "S": ["U", "V"], "U": ["a", "b"], "V": ["c", "d"], "T": ["W", "g"], "W": ["e", "F"], "F": ["f1", "f2"]}
    names1 = {k: k for k in _all_nodes(n1)}
    o1 = D.strahler_orders(n1)["R"]
    wrong_add = _add_order_rule(n1, "R")
    wrong_shreve = _shreve(n1, "R")
    wrong_depth = _depth_confluences(n1, "R")
    if len({o1, wrong_add, wrong_shreve, wrong_depth}) != 4:
        raise Refuse(f"calc-1 distractors collide {o1, wrong_add, wrong_shreve, wrong_depth}")
    text1 = _join_text(n1, names1)
    cp.append(numeric_choices(
        f"{SLUG}-calc-1", "Order the outlet stream",
        f"A small basin has eight streams that start with no tributaries of their own: a, b, c, d, e, f1, f2 and g. They join as follows. {text1} "
        "Use Strahler order (headwater streams are order 1; two streams of the same order make a stream one order higher; "
        "otherwise the larger order continues). What is the order of stream R at the outlet?",
        float(o1), [(float(wrong_add), "Raised the order at every confluence, even where a lower-order stream joined a higher-order one."),
                    (float(wrong_shreve), "Counted the headwater streams (adding the numbers at each confluence); that is the Shreve idea, not Strahler order."),
                    (float(wrong_depth), "Counted the confluences along the longest path; order depends on WHICH streams join, not how many joins there are.")],
        lambda v: f"Order {int(v)}", f"Work upstream to downstream: U, V and F are order 2 (two order-1 streams join); S is order 3 (U and V are both order 2); W stays order 2 (e is order 1, F is order 2); T stays order 2 (W is 2, g is 1); R keeps order 3 because S (3) and T (2) differ. R is order {o1}.",
        "application", rng, computed={"kind": "strahler_outlet_order", "inputs": {"children": n1, "outlet": "R"}, "answer": o1},
        cite_terms=["Strahler", "stream order", "confluence"]))

    # ---- 2: the unequal-order trap
    n2 = {"Z": ["Y", "t"], "Y": ["u", "v"]}
    # build a third-order stream joined by a second-order one
    n2 = {"Z": ["K", "M"], "K": ["K1", "K2"], "K1": ["k1", "k2"], "K2": ["k3", "k4"], "M": ["m1", "m2"]}
    o2 = D.strahler_orders(n2)
    if o2["K"] != 3 or o2["M"] != 2 or o2["Z"] != 3:
        raise Refuse("calc-2 network changed")
    a2 = o2["Z"]
    cp.append(numeric_choices(
        f"{SLUG}-calc-2", "A smaller stream joins",
        "A third-order stream flows for several kilometres and then a second-order stream flows into it. Using Strahler order, "
        "what is the order of the stream just below that confluence?",
        float(a2), [(float(o2["K"] + 1), "Raised the order by one at any confluence; the order rises only when the two joining streams have the SAME order."),
                    (float(o2["K"] + o2["M"]), "Added the two orders; Strahler order never adds the numbers (that is the Shreve method)."),
                    (float(o2["M"]), "Took the smaller of the two orders; the larger order continues downstream.")],
        lambda v: f"Order {int(v)}", "The joining streams have different orders (3 and 2), so the stream below the confluence keeps the higher number, 3.",
        "application", rng, computed={"kind": "strahler_outlet_order", "inputs": {"children": n2, "outlet": "Z"}, "answer": a2},
        cite_terms=["Strahler", "stream order", "tributary"]))

    # ---- 3: mean bifurcation ratio from counts
    c3 = {1: 36, 2: 12, 3: 4, 4: 1}
    r3 = [D.bifurcation_ratio(c3[k], c3[k + 1]) for k in (1, 2, 3)]
    m3 = sum(r3) / 3
    cp.append(numeric_choices(
        f"{SLUG}-calc-3", "Average bifurcation ratio",
        f"A basin has {c3[1]} streams of order 1, {c3[2]} of order 2, {c3[3]} of order 3 and {c3[4]} of order 4. The bifurcation ratio between two neighbouring orders is "
        "(number of streams of the lower order) / (number of streams of the next higher order). What is the average of the three ratios, to two decimals?",
        m3, [(sum(c3[k + 1] / c3[k] for k in (1, 2, 3)) / 3, "Divided the higher order by the lower one; the lower-order count goes on top."),
             ((c3[1] / c3[4]), "Divided the first-order count by the highest-order count; each ratio compares NEIGHBOURING orders."),
             (sum(c3[k] - c3[k + 1] for k in (1, 2, 3)) / 3, "Subtracted the counts instead of dividing them.")],
        lambda v: f"{v:.2f}", f"Rb values: {c3[1]}/{c3[2]} = {r3[0]:.2f}, {c3[2]}/{c3[3]} = {r3[1]:.2f}, {c3[3]}/{c3[4]} = {r3[2]:.2f}; average = {m3:.2f}.",
        "application", rng, computed={"kind": "table:mean_bifurcation", "inputs": {"counts": c3}, "answer": m3},
        cite_terms=["bifurcation ratio", "Strahler"]))

    # ---- 4: vocabulary match
    idx = {r["term"]: i for i, r in enumerate(TERMS)}
    cp.append(match_item(f"{SLUG}-calc-4", "Name the term", TERMS, idx["Confluence"], rng, cite_terms=["confluence", "tributary"]))

    # ---- 5: back out the number of first-order streams from a ratio
    N2, Rb5 = 7, 3.0
    a5 = Rb5 * N2
    cp.append(numeric_choices(
        f"{SLUG}-calc-5", "Work backwards",
        f"A basin has {N2} second-order streams. The bifurcation ratio between first-order and second-order streams "
        f"(number of first-order streams / number of second-order streams) is {Rb5:.1f}. How many first-order streams does the basin have?",
        a5, [(N2 / Rb5, "Divided the second-order count by the ratio; the ratio is first-order count divided by second-order count, so MULTIPLY."),
             (N2 + Rb5, "Added the ratio to the count; a ratio multiplies the count of the order below it."),
             (Rb5, "Gave the ratio itself as the number of streams.")],
        lambda v: f"{v:.2f}".rstrip("0").rstrip("."), f"Rb = N1 / N2, so N1 = Rb x N2 = {Rb5:.1f} x {N2} = {a5:.0f} first-order streams.",
        "transfer", rng, computed={"kind": "table:backsolve_rb", "inputs": {"N2": N2, "Rb": Rb5}, "answer": a5},
        cite_terms=["bifurcation ratio", "stream order"]))

    # ---- 6: scale dependence (stated in the source)
    cp.append(checkpoint(
        f"{SLUG}-calc-6", "Map scale and order",
        "Two students find the Strahler order of the same river basin. One counts streams on a 1:24,000 map and the other on a 1:250,000 map of the same basin. "
        "Other things being equal, which student is expected to find the higher order at the outlet, and why?",
        "The student with the 1:24,000 map, because a larger-scale map shows more small streams, which adds more orders.",
        [("The student with the 1:250,000 map, because it covers more land per page and so shows more streams.", "A smaller-scale map generalises: it leaves out small streams, so it reveals fewer orders, not more."),
         ("Both find the same order, because stream order is a property of the river that does not depend on the map.", "Strahler order is scale-dependent: the number of small streams drawn on the map changes the count of orders."),
         ("Neither, because the order at the outlet is always 1.", "The order at the outlet is the highest in the network; it is 1 only for a single unbranched stream.")],
        "The Strahler order depends on how many of the smallest streams are shown. A larger-scale map (1:24,000) draws more of them, so more orders may be revealed.",
        "transfer", rng, computed={"kind": "table:rule", "rule": "strahler_scale_dependent"},
        cite_terms=["Strahler", "scale", "stream order"]))

    # ---- 7: what raises the outlet order
    cp.append(checkpoint(
        f"{SLUG}-calc-7", "Raise the order",
        "The main stream of a basin is third order at the outlet. Which single change would make the main stream fourth order, using Strahler order?",
        "Another third-order stream joins the main stream.",
        [("Five more first-order streams join the main stream.", "First-order streams joining a third-order stream never change its order, however many there are."),
         ("A second-order stream joins the main stream.", "A second-order stream is lower than third order, so the third-order stream keeps its order."),
         ("The main stream becomes longer.", "Length does not matter; order is set only by the orders of the streams that join.")],
        "Order rises by one only where two streams of the same highest order meet, so a second third-order stream is needed.",
        "transfer", rng, computed={"kind": "table:rule", "rule": "strahler_raise_requires_equal"},
        cite_terms=["Strahler", "stream order", "confluence"]))
    return ex
