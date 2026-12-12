"""fw-karst-dissolution-landforms: carbonate dissolution and karst landforms.

Scope 3.g.vi (karst processes, landforms and features: sinkholes, solution valleys, caves).
Supported by the local source pages Karst, Sinkhole (and the USGS sinkholes page), Solutional_cave,
Stalactite and Polje (Wikipedia) and the National Park Service caves page:
  * karst forms from dissolution of soluble rock such as limestone by carbonic acid (rain picks up CO2);
    CaCO3 + H2O + CO2 -> Ca2+ + 2 HCO3-;
  * karst develops best where water moves quickly down through the rock; standing groundwater becomes
    saturated with carbonate and stops dissolving it;
  * sinkhole types: solution, cover-subsidence (gradual) and cover-collapse (abrupt "dropouts");
  * a stalactite hangs from a cave ceiling, a stalagmite grows up from the floor, and a column forms where
    they meet; stalactites grow at most about 3 mm per year and typically far slower (a stem states any
    growth rate used);
  * a polje is a large flat karst plain (about 5-400 km^2) drained by ponors;
  * a solution valley forms where several sinkholes merge into a larger depression (the uvala of the Karst
    page; the same wording appears in the 2027-season practice papers).
"""
from __future__ import annotations

import math

import numpy as np
from matplotlib.patches import Polygon, Rectangle, FancyArrowPatch, Ellipse

from app.services.fw_course.common import (
    C_BROWN, C_CLAY, C_GREEN, C_INK, C_ORANGE, C_PURPLE, C_RED, C_ROCK, C_ROCK_LIGHT, C_SAND, C_WATER, C_WATER_LIGHT,
    BuildCtx, LessonExtras, Refuse, fnum, match_item, numeric_choices, checkpoint, worked_example,
)
from app.services.fw_course.derive import derive

SLUG = "fw-karst-dissolution-landforms"
PI = 3.14


# ----------------------------------------------------------------------------- formulas
@derive("kd_growth_time")
def growth_time(length_cm: float, rate_mm_per_yr: float) -> float:
    """Years for a speleothem of a given length to grow at a steady rate (cm converted to mm)."""
    return length_cm * 10.0 / rate_mm_per_yr


@derive("kd_tip_gap")
def tip_gap(ceiling_height_m: float, stalactite_m: float, stalagmite_m: float) -> float:
    """Distance between the tips of a stalactite (hanging from the ceiling) and a stalagmite (rising from the floor)."""
    return ceiling_height_m - stalactite_m - stalagmite_m


@derive("kd_closing_time")
def closing_time(gap_m: float, rate1_mm_per_yr: float, rate2_mm_per_yr: float) -> float:
    """Years for the gap to close when both tips grow toward each other (metres converted to mm)."""
    return gap_m * 1000.0 / (rate1_mm_per_yr + rate2_mm_per_yr)


@derive("kd_bicarbonate_ions")
def bicarbonate_ions(n_caco3: int) -> int:
    """CaCO3 + H2O + CO2 -> Ca2+ + 2 HCO3-: two bicarbonate ions per dissolved formula unit of CaCO3."""
    return 2 * n_caco3


@derive("kd_cone_volume")
def cone_volume(diameter_m: float, depth_m: float, pi: float = PI) -> float:
    """Volume of a funnel-shaped sinkhole treated as an inverted cone: (1/3) * pi * r^2 * depth."""
    r = diameter_m / 2.0
    return pi * r * r * depth_m / 3.0


# ----------------------------------------------------------------------------- vetted tables
TERMS = [
    {"term": "Solution sinkhole", "group": "sinkholes",
     "desc": "A depression that forms slowly where little or no soil covers the limestone and water dissolves the rock from the surface downward."},
    {"term": "Cover-subsidence sinkhole", "group": "sinkholes",
     "desc": "A shallow bowl that forms gradually as loose sediment settles down into voids in the limestone below."},
    {"term": "Cover-collapse sinkhole", "group": "sinkholes",
     "desc": "A sudden dropout where the ground surface falls in after soil has settled into a void in the limestone beneath."},
    {"term": "Stalactite", "group": "speleothems",
     "desc": "A mineral formation that hangs from a cave ceiling, built by dripping water that deposits calcite."},
    {"term": "Stalagmite", "group": "speleothems",
     "desc": "A mineral formation that builds upward from a cave floor where dripping water lands and deposits calcite."},
    {"term": "Column", "group": "speleothems",
     "desc": "A formation made where a stalactite and a stalagmite have grown together, joining the ceiling to the floor."},
    {"term": "Polje", "group": "landforms",
     "desc": "A much larger, broad flat-floored plain in a karst region, drained by sinking streams, that can flood in the wet season; it is not made by merging a few sinkholes."},
    {"term": "Solution valley", "group": "landforms",
     "desc": "A hollow bigger than any single sinkhole, formed where several neighbouring sinkholes have merged into one larger depression; it is not a broad flat plain."},
]


# ----------------------------------------------------------------------------- figures
def _block_diagram(figs) -> None:
    fig, ax = figs.new(8, 6)
    ax.set_xlim(0, 148)
    ax.set_ylim(0, 86)
    ax.axis("off")
    pts = [(0, 66), (7, 66), (10, 62), (13, 57), (16, 62), (19, 66), (24, 66), (29, 62), (31, 61), (33, 62), (34, 61.2), (36, 62), (38, 66),
           (42, 66), (44, 56), (60, 56), (62, 66), (66, 66), (66, 50), (70, 50), (70, 66), (78, 66), (84, 64), (88, 52), (92, 38), (100, 36.6)]
    sx = np.array([p[0] for p in pts], float)
    sy = np.array([p[1] for p in pts], float)
    xs = np.linspace(0, 100, 1201)
    surf = np.interp(xs, sx, sy)
    clip = Polygon(list(zip(xs, surf)) + [(100, 0), (0, 0)], transform=ax.transData, fc="none", ec="none")
    ax.add_patch(clip)

    def fill(lo, hi, fc, hatch=None, alpha=1.0, z=1, where=None):
        c = ax.fill_between(xs, lo, hi, where=where, facecolor=fc, edgecolor="#777777" if hatch else "none", hatch=hatch, alpha=alpha, lw=0, zorder=z)
        c.set_clip_path(clip)

    fill(0, 10, C_ROCK, "..", z=1)                                 # insoluble rock below
    fill(10, surf, "#ece6d6", "--", z=1)                            # limestone
    fill(surf - 2.5, surf, C_BROWN, None, alpha=0.55, z=2)          # thin soil
    wt = np.minimum(46 - 0.087 * xs, surf)
    fill(10, wt, C_WATER, None, alpha=0.28, z=2)                    # zone of saturation
    ax.plot(xs, surf, color=C_BROWN, lw=2.4, zorder=6)
    ax.plot(xs, wt, color=C_WATER, lw=1.8, ls="--", zorder=6)
    ax.plot([100, 100], [0, 36.6], color="#444444", lw=1.0, zorder=6)
    # widened joints
    for jx, top in ((22, 66), (27, 64.2), (47, 56), (53, 56)):
        ax.plot([jx, jx - 0.6, jx + 0.5, jx], [top, top - 8, 46.5, 44], color=C_INK, lw=2.0, zorder=4, solid_capstyle="round")
    # cave chamber with a collapse pit above its left end
    cx, cy, ca, cb = 75, 47, 10, 5.5
    th = np.linspace(0, 2 * np.pi, 120)
    ax.add_patch(Polygon(list(zip(cx + ca * np.cos(th), cy + cb * np.sin(th))), fc="#2b2b2b", ec=C_INK, zorder=3))
    ax.add_patch(Polygon([(66, 50.2), (70, 50.2), (70, 66), (66, 66)], fc="#2b2b2b", ec="none", zorder=3))
    ax.plot([66, 66, 70, 70], [66, 50.2, 50.2, 66], color=C_INK, lw=1.2, zorder=4)
    ax.add_patch(Polygon([(66, 50.2), (70, 50.2), (69, 52.5), (67, 52.5)], fc="#8d7b68", ec="none", zorder=5))  # rubble at the pit floor

    def ceil(x):
        return cy + cb * math.sqrt(max(0.0, 1 - ((x - cx) / ca) ** 2))

    def floor(x):
        return cy - cb * math.sqrt(max(0.0, 1 - ((x - cx) / ca) ** 2))

    for x, ln in ((77.0, 4.0), (80.0, 3.0)):                         # stalactites
        ax.add_patch(Polygon([(x - 0.7, ceil(x)), (x + 0.7, ceil(x)), (x, ceil(x) - ln)], fc="#e6dcc8", ec=C_INK, lw=0.6, zorder=5))
    for x, ln in ((77.8, 3.4), (72.0, 2.2)):                          # stalagmites
        ax.add_patch(Polygon([(x - 0.9, floor(x)), (x + 0.9, floor(x)), (x, floor(x) + ln)], fc="#e6dcc8", ec=C_INK, lw=0.6, zorder=5))
    xc = 83.5                                                           # column
    ax.add_patch(Rectangle((xc - 0.8, floor(xc)), 1.6, ceil(xc) - floor(xc), fc="#e6dcc8", ec=C_INK, lw=0.6, zorder=5))
    # sinking stream -> swallow hole -> conduit -> spring
    ax.plot([44, 56], [56.6, 56.6], color=C_WATER, lw=3, zorder=5, solid_capstyle="round")
    path = [(60, 57), (60, 41.5), (66, 39.9), (80, 38.9), (92, 38.0)]
    ax.plot([p[0] for p in path], [p[1] for p in path], color=C_INK, lw=7.5, zorder=4, solid_capstyle="round")
    ax.plot([p[0] for p in path], [p[1] for p in path], color=C_WATER, lw=4.6, zorder=4.5, solid_capstyle="round")
    ax.add_patch(FancyArrowPatch((92, 38.0), (99, 36.9), arrowstyle="-|>", mutation_scale=13, lw=2.5, color=C_WATER, zorder=8))
    ax.add_patch(FancyArrowPatch((56, 56.6), (60, 55.2), arrowstyle="-|>", mutation_scale=12, lw=2.2, color=C_WATER, zorder=8))

    def lab(text, xy, xt, ha="center", color=C_INK, fs=9):
        ax.annotate(text, xy=xy, xytext=xt, ha=ha, va="center", fontsize=fs, color=color, zorder=12,
                    bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#888888", lw=0.7),
                    arrowprops=dict(arrowstyle="-", color="#444444", lw=0.9, shrinkA=0, shrinkB=0))

    lab("Solution\nsinkhole", (13, 57.5), (8, 72))
    lab("Solution valley\n(merged sinkholes)", (33, 61.5), (31, 80))
    lab("Polje\n(flat karst plain)", (47, 56.6), (56, 79))
    lab("Cover-collapse\nsinkhole", (68, 58), (82, 79))
    lab("Sinking stream and\nswallow hole", (60, 50), (46, 27))
    lab("Spring", (92, 38.4), (116, 52), ha="center")
    lab("Limestone", (14, 38), (9, 30))
    lab("Joint widened\nby dissolution", (22.3, 56), (9, 47))
    lab("Water table", (22, float(np.interp(22, xs, wt))), (30, 16), ha="center", color=C_WATER)
    lab("Cave: stalactites,\nstalagmites, a column", (80, 49), (121, 70), ha="center")
    lab("Underground stream\n(conduit)", (76, 39.4), (118, 30), ha="center")
    lab("Insoluble rock", (88, 5), (118, 8), ha="center")
    ax.set_title("A karst landscape: dissolution above and below the surface")
    figs.save(fig, "block-diagram",
              alt="Labelled block diagram of a karst landscape in limestone: a solution sinkhole, a solution valley of merged sinkholes, a flat-floored polje with a sinking stream and swallow hole, a cover-collapse sinkhole above a cave with stalactites, stalagmites and a column, an underground stream, joints widened by dissolution, the water table and a spring.",
              label="Karst block diagram", note="Rain-fed carbonic acid widens joints and carves caves; surface streams sink at swallow holes and return as springs.",
              generator="fw_course.lessons.karst_dissolution_landforms._block_diagram")


def _sinkhole_types(figs) -> None:
    fig, axes = figs.new(8, 6, nrows=3)
    fig.set_size_inches(8, 6)
    specs = [
        ("Solution", "Little or no soil. Rain widens\njoints and dissolves the rock at\nthe surface; a basin forms slowly.", "solution"),
        ("Cover-subsidence", "Loose sediment cover. Grains sift\ndown into voids; a shallow bowl\nsettles gradually.", "subsidence"),
        ("Cover-collapse", "Thick cohesive cover bridges a\nvoid. The roof spalls upward until\nthe ground drops in suddenly.", "collapse"),
    ]
    xs = np.linspace(0, 90, 300)
    for ax, (name, text, kind) in zip(axes, specs):
        ax.set_xlim(0, 150)
        ax.set_ylim(0, 40)
        ax.axis("off")
        lime_top = 28 if kind == "solution" else 22
        ax.add_patch(Rectangle((0, 0), 90, lime_top, fc="#ece6d6", ec="#777777", hatch="--", lw=0.8, zorder=1))
        if kind == "solution":
            depth = 4.5 * np.exp(-((xs - 45) / 14) ** 2)
            ax.fill_between(xs, 28 - depth, 28 + 0 * xs, color="white", zorder=2)
            ax.plot(xs, 28 - depth, color=C_BROWN, lw=2.4, zorder=5)
            ax.plot([45, 44.5, 45.3, 45], [23.5, 17, 11, 5], color=C_INK, lw=2.2, zorder=4)
            ax.fill_between(xs, 28 - depth, 28 - depth - 0.01, color="none")
        else:
            cov_top = 34
            depth = (3.5 if kind == "subsidence" else 0) * np.exp(-((xs - 45) / 18) ** 2)
            ax.add_patch(Rectangle((0, lime_top), 90, cov_top - lime_top, fc=C_SAND if kind == "subsidence" else C_CLAY, ec="none", zorder=2,
                                   hatch="oo" if kind == "subsidence" else "//"))
            if kind == "subsidence":
                ax.fill_between(xs, cov_top - depth, cov_top + 3, color="white", zorder=3)
                ax.plot(xs, cov_top - depth, color=C_BROWN, lw=2.4, zorder=5)
                ax.add_patch(Polygon([(40, lime_top), (50, lime_top), (45, lime_top - 5)], fc="#2b2b2b", zorder=4))
                for xa in (41, 45, 49):
                    ax.add_patch(FancyArrowPatch((xa, lime_top + 6), (xa, lime_top + 1), arrowstyle="-|>", mutation_scale=9, lw=1.4, color=C_RED, zorder=6))
            else:
                ax.plot([0, 38, 40, 50, 52, 90], [cov_top, cov_top, cov_top - 0.5, cov_top - 0.5, cov_top, cov_top], color=C_BROWN, lw=2.4, zorder=5)
                th = np.linspace(0, np.pi, 40)
                ax.add_patch(Polygon([(40, lime_top - 9)] + list(zip(45 + 10 * np.cos(th) * 0.5 + 0, lime_top - 9 + 0 * th)) + [(50, lime_top - 9)], fc="none", ec="none"))
                ax.add_patch(Ellipse((45, lime_top - 4), 18, 12, fc="#2b2b2b", ec=C_INK, zorder=4))
                ax.add_patch(Polygon([(37, lime_top), (53, lime_top), (50, lime_top + 5), (40, lime_top + 5)], fc="#2b2b2b", ec="none", zorder=4, alpha=0.9))
                ax.add_patch(FancyArrowPatch((45, lime_top + 8), (45, lime_top + 3), arrowstyle="-|>", mutation_scale=10, lw=1.4, color=C_RED, zorder=6))
        ax.text(0, 38.5, name, fontsize=10.5, weight="bold", va="top", color=C_INK)
        ax.text(96, 20, text, fontsize=9, va="center", ha="left", color=C_INK, linespacing=1.3)
    fig.suptitle("Three kinds of sinkhole, shown in cross-section", fontsize=11.5, weight="bold")
    fig.subplots_adjust(top=0.90, hspace=0.05, left=0.02, right=0.98, bottom=0.02)
    figs.save(fig, "sinkhole-types",
              alt="Three cross-sections of sinkholes in limestone: a solution sinkhole with little soil and a widened joint, a cover-subsidence sinkhole with a gradual bowl in sandy cover, and a cover-collapse sinkhole where a thick clay roof over a void collapses suddenly.",
              label="Three kinds of sinkhole", note="All three start with dissolved limestone; the difference is the cover above it and how quickly the surface gives way.",
              generator="fw_course.lessons.karst_dissolution_landforms._sinkhole_types")


def _speleothem_plot(figs, ceiling, sl0, sg0, r1, r2) -> float:
    gap = tip_gap(ceiling, sl0, sg0)
    T = closing_time(gap, r1, r2)
    fig, ax = figs.new(8, 6)
    t = np.linspace(0, T * 1.15, 200)
    tip_lactite = ceiling - (sl0 + r1 / 1000.0 * np.minimum(t, T))
    tip_magnite = sg0 + r2 / 1000.0 * np.minimum(t, T)
    ax.plot(t, tip_lactite, color=C_PURPLE, lw=2.6, label=f"Stalactite tip (grows down {r1} mm/yr)")
    ax.plot(t, tip_magnite, color=C_ORANGE, lw=2.6, ls="--", label=f"Stalagmite tip (grows up {r2} mm/yr)")
    ax.axhline(ceiling, color=C_BROWN, lw=3)
    ax.axhline(0, color=C_BROWN, lw=3)
    ax.text(T * 0.02, ceiling + 0.08, "cave ceiling", fontsize=9.5, va="bottom")
    ax.text(T * 0.02, 0.08, "cave floor", fontsize=9.5, va="bottom")
    ax.axvline(T, color=C_RED, lw=1.4, ls=":")
    meet = sg0 + r2 / 1000.0 * T
    ax.plot([T], [meet], marker="o", ms=9, color=C_RED, zorder=5)
    ax.annotate(f"tips meet after {fnum(T)} years\nand form a column", xy=(T, meet), xytext=(T * 0.28, 3.1),
                fontsize=9.5, weight="bold", color=C_RED, arrowprops=dict(arrowstyle="-", color=C_RED),
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=C_RED, lw=0.8))
    ax.set_xlim(0, T * 1.15)
    ax.set_ylim(-0.1, ceiling + 0.45)
    ax.set_xlabel("Time from now (years)")
    ax.set_ylabel("Height above the cave floor (m)")
    ax.set_title("A stalactite and a stalagmite growing toward each other")
    ax.legend(loc="lower right", fontsize=9, frameon=True)
    figs.save(fig, "growth-gap",
              alt=f"Line chart of tip height above the cave floor against time: a stalactite tip descending from the {ceiling} metre ceiling and a stalagmite tip rising from the floor meet after {fnum(T)} years.",
              label="Growth until a column forms", note="Both tips move at their own steady rate; where the lines meet a column forms and the gap is closed.",
              generator="fw_course.lessons.karst_dissolution_landforms._speleothem_plot")
    return T


# ----------------------------------------------------------------------------- lesson
def build(ctx: BuildCtx) -> LessonExtras:
    rng = ctx.rng("main")
    ex = LessonExtras(figure_intro="The block diagram labels the surface and underground features, the sinkhole panels compare three ways the ground can sink, and the growth chart shows how slowly cave formations build.")
    _block_diagram(ctx.figs)
    _sinkhole_types(ctx.figs)

    ceiling, sl0, sg0, r1, r2 = 4.0, 1.5, 0.9, 0.15, 0.10
    T = _speleothem_plot(ctx.figs, ceiling, sl0, sg0, r1, r2)
    gap = tip_gap(ceiling, sl0, sg0)
    age_cm = 30
    age = growth_time(age_cm, r1)
    ex.facts = {"gap_m": gap, "closing_years": T, "stalactite_age_years": age}
    ex.worked_examples.append(worked_example(
        "How old is it, and when will it be a column?",
        f"A cave ceiling is {ceiling} m above the floor. A stalactite hangs {sl0} m down from the ceiling and grows {r1} mm per year. A stalagmite below it is {sg0} m tall and grows {r2} mm per year. "
        f"Assume both rates stay steady. How long has a {age_cm} cm stalactite been growing at {r1} mm per year, and when will these two meet?",
        [f"Water that has dissolved limestone drips from the ceiling, loses carbon dioxide and leaves a ring of calcite; the stalactite is the buildup of many rings. Change {age_cm} cm to millimetres: {age_cm} x 10 = {age_cm * 10} mm.",
         f"Age = length / growth rate = {age_cm * 10} mm / {r1} mm per year = {fnum(age)} years.",
         f"The gap between the tips is the ceiling height minus both formations: {ceiling} - {sl0} - {sg0} = {gap:.1f} m, which is {gap * 1000:.0f} mm.",
         f"The tips approach each other, so their rates add: {r1} + {r2} = {r1 + r2:.2f} mm per year.",
         f"Time to meet = gap / combined rate = {gap * 1000:.0f} / {r1 + r2:.2f} = {fnum(T)} years, after which the two form a column."],
        cite_terms=["stalactite", "stalagmite", "column", "calcite"],
        computed={"kind": "kd_closing_time", "inputs": {"gap_m": gap, "rate1_mm_per_yr": r1, "rate2_mm_per_yr": r2}, "answer": T}))

    # calc-1 age of a stalactite (units trap)
    L1, rate1 = 15, 0.1
    a = growth_time(L1, rate1)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-1", "Age of a stalactite",
        f"A stalactite is {L1} cm long. Suppose it has grown at a steady {rate1} mm per year. How many years has it been growing?",
        a, [(L1 / rate1, "Divided centimetres by millimetres per year without converting; the length must be in millimetres first."),
            (L1 * 1000 / rate1, "Converted centimetres to millimetres by multiplying by 1,000; there are 10 mm in 1 cm."),
            (L1 / (rate1 * 10), "Converted the rate to centimetres but multiplied by 10 instead of dividing: 0.1 mm per year is 0.01 cm per year.")],
        lambda v: f"{fnum(v)} years", f"{L1} cm = {L1 * 10} mm, so age = {L1 * 10} / {rate1} = {fnum(a)} years.",
        "application", rng, computed={"kind": "kd_growth_time", "inputs": {"length_cm": L1, "rate_mm_per_yr": rate1}, "answer": a},
        cite_terms=["stalactite", "calcite"]))

    # calc-2 time for a column to form
    c2, sl2, sg2, ra, rb = 6.0, 2.7, 1.5, 0.2, 0.1
    g2 = tip_gap(c2, sl2, sg2)
    a = closing_time(g2, ra, rb)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-2", "Time until a column forms",
        f"A cave ceiling is {c2} m above the floor. A stalactite hangs {sl2} m below the ceiling and grows {ra} mm per year. A stalagmite rises {sg2} m from the floor and grows {rb} mm per year. Assuming steady growth, how many years until their tips meet and form a column?",
        a, [(g2 * 1000 / ra, "Used only the stalactite's rate; both tips grow toward each other, so their rates add."),
            ((c2 - sl2) * 1000 / (ra + rb), "Ignored the stalagmite's height when finding the gap; the tips are separated by the ceiling height minus BOTH formations."),
            (g2 / (ra + rb), "Did not convert metres to millimetres; the rates are in millimetres per year.")],
        lambda v: f"{fnum(v)} years", f"Gap = {c2} - {sl2} - {sg2} = {g2:.1f} m = {g2 * 1000:.0f} mm. Combined rate = {ra} + {rb} = {ra + rb:.1f} mm per year. Time = {g2 * 1000:.0f} / {ra + rb:.1f} = {fnum(a)} years.",
        "application", rng, computed={"kind": "kd_closing_time", "inputs": {"gap_m": g2, "rate1_mm_per_yr": ra, "rate2_mm_per_yr": rb}, "answer": a},
        cite_terms=["stalactite", "stalagmite", "column"]))

    idx = {r["term"]: i for i, r in enumerate(TERMS)}
    ex.checkpoints.append(match_item(f"{SLUG}-calc-3", "Name the sinkhole", TERMS, idx["Cover-collapse sinkhole"], rng, cite_terms=["cover-collapse", "sinkhole"]))
    ex.checkpoints.append(match_item(f"{SLUG}-calc-4", "Name the landform", TERMS, idx["Solution valley"], rng, level="recall", cite_terms=["solution valley", "sinkholes"]))

    # calc-5 the equation: bicarbonate ions produced
    n5 = 5
    a = bicarbonate_ions(n5)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-5", "Reading the dissolution equation",
        f"Limestone dissolves in rainwater containing carbon dioxide according to CaCO3 + H2O + CO2 -> Ca2+ + 2HCO3-. When {n5} formula units of CaCO3 dissolve completely by this reaction, how many bicarbonate ions (HCO3-) are produced?",
        a, [(n5, "Counted one bicarbonate ion per CaCO3; the equation has a coefficient of 2 in front of HCO3-."),
            (n5 + 2, "Added the coefficient 2 to the number of CaCO3; the coefficient multiplies the count."),
            (3 * n5, "Counted every product ion (Ca2+ plus 2 HCO3-) as bicarbonate; only the HCO3- ions count.")],
        lambda v: f"{v}", f"Each CaCO3 gives 2 HCO3-, so {n5} x 2 = {a} bicarbonate ions (and {n5} calcium ions).",
        "application", rng, computed={"kind": "kd_bicarbonate_ions", "inputs": {"n_caco3": n5}, "answer": a},
        cite_terms=["carbonic acid", "limestone", "dissolution"]))

    # calc-6 transfer: where does limestone dissolve fastest (source: standing water saturates; moving water dissolves)
    ex.checkpoints.append(checkpoint(
        f"{SLUG}-calc-6", "Where does karst develop fastest?",
        "Two limestone regions get the same moderate rainfall. In Region X the groundwater is nearly still and has become saturated with dissolved carbonate. In Region Y the water table is low and fresh rainwater drains quickly down joints and out through springs. In which region will caves and sinkholes develop faster, and why?",
        "Region Y, because fresh rainwater that keeps flowing through the rock can keep dissolving it.",
        [("Region X, because still water has more time to dissolve the limestone.", "Water already saturated with carbonate cannot dissolve more rock; it is moving, fresh, CO2-rich water that keeps dissolving."),
         ("Region X, because water that already holds dissolved carbonate dissolves more.", "Dissolved carbonate in the water means it is closer to saturation, so it dissolves LESS rock, not more."),
         ("Neither, because limestone does not dissolve in rainwater.", "Rain absorbs carbon dioxide and becomes weak carbonic acid, which does dissolve limestone.")],
        "Carbonic acid dissolves limestone only while the water is not yet saturated with carbonate. Water that keeps moving is renewed with fresh, CO2-rich rain, so dissolution continues; standing water saturates and stops dissolving.",
        "transfer", rng, computed={"kind": "table:rule", "rule": "moving_unsaturated_water_dissolves"},
        cite_terms=["karst", "dissolution", "carbonic acid"]))

    # calc-7 sinkhole volume
    d7, dep7 = 20, 6
    a = cone_volume(d7, dep7)
    ex.checkpoints.append(numeric_choices(
        f"{SLUG}-calc-7", "Volume of a sinkhole",
        f"A funnel-shaped sinkhole is {d7} m across at the top and {dep7} m deep. Treat it as an inverted cone, volume = (1/3) x 3.14 x r^2 x depth, where r is the radius. What is its volume?",
        a, [(PI * (d7 / 2) ** 2 * dep7, "Left out the factor of 1/3; a cone holds one third of the cylinder with the same top and depth."),
            (PI * d7 ** 2 * dep7 / 3, "Used the diameter in place of the radius; r is half the diameter."),
            (PI * (d7 / 2) * dep7 / 3, "Did not square the radius; the formula uses r squared.")],
        lambda v: f"{fnum(v)} m^3", f"r = {d7} / 2 = {d7 // 2} m. Volume = (1/3) x 3.14 x {d7 // 2}^2 x {dep7} = {fnum(a)} m^3.",
        "application", rng, computed={"kind": "kd_cone_volume", "inputs": {"diameter_m": d7, "depth_m": dep7}, "answer": a},
        cite_terms=["sinkhole"]))
    return ex
