"""Figure renderers for the ORIGINAL Roller Coaster B 2027 tests (matplotlib, imported lazily).

`render(kind, data, path)` draws one PNG from a scenario's raw data. The pixels are never part of a key: the keys
come from the same `data` in rc_kinds_fig. Every figure prints the raw numbers a student must read (labelled values,
axes with units) and never prints a key (no Size Score, no interpolated setting, no loop score). Self-drawn; no photo.
"""
from __future__ import annotations

import math
from pathlib import Path

BLUE, ORANGE, GRAY, GREEN, RED, PURPLE, INK = "#1f77b4", "#d95f02", "#555555", "#2a7f3f", "#c0392b", "#6a3d9a", "#222222"


def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9.5, "axes.titlesize": 10.5, "axes.titleweight": "bold", "axes.grid": False, "figure.dpi": 110,
                         "font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False})
    return plt


def _save(fig, path):
    fig.savefig(path, format="png", dpi=110, metadata={"Software": None}, facecolor="white", bbox_inches="tight", pad_inches=0.12)
    import matplotlib.pyplot as plt
    plt.close(fig)


def draw_calib(d, path):
    plt = _plt()
    fig, ax = plt.subplots(figsize=(6.6, 4.2))
    xs = [p[0] for p in d["points"]]
    ts = [p[1] for p in d["points"]]
    ax.plot(xs, ts, "o-", color=BLUE, lw=1.6, ms=7)
    for x, t in zip(xs, ts):
        ax.annotate(f"{t} s", (x, t), textcoords="offset points", xytext=(6, 7), fontsize=9)
    ax.set_xlabel("Adjustment setting (mm)")
    ax.set_ylabel("Run Time (s)")
    ax.set_title("Calibration runs: Run Time at each setting")
    ax.set_xticks(xs)
    ax.margins(x=0.12, y=0.18)
    _save(fig, path)


def draw_runlog(d, path):
    plt = _plt()
    fig, ax = plt.subplots(figsize=(6.6, 4.0))
    runs = d["runs"]
    ax.plot(range(1, len(runs) + 1), runs, "o", color=BLUE, ms=8)
    for i, t in enumerate(runs, start=1):
        ax.annotate(f"{t}", (i, t), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=9)
    ax.axhline(d["target_s"], color=ORANGE, ls="--", lw=1.4)
    ax.text(len(runs) + 0.45, d["target_s"] + 0.15, f"Target Time {d['target_s']} s", color=ORANGE, va="bottom", ha="right", fontsize=9)
    ax.set_xlabel("Practice run number")
    ax.set_ylabel("Run Time (s)")
    ax.set_title("Practice runs at one setting")
    ax.set_xticks(range(1, len(runs) + 1))
    ax.set_xlim(0.4, len(runs) + 0.6)
    lo, hi = min(runs + [d["target_s"]]), max(runs + [d["target_s"]])
    ax.set_ylim(lo - 1.5, hi + 1.8)
    _save(fig, path)


def draw_envelope(d, path):
    plt = _plt()
    from matplotlib.patches import Rectangle
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.6, 3.8), gridspec_kw={"width_ratios": [80, 30]})
    # side view (length x height) inside an 80 x 60 envelope, front view (width x height) inside 30 x 60
    for ax, w, label, lim in ((a, d["l_cm"], "length", 80), (b, d["w_cm"], "width", 30)):
        ax.add_patch(Rectangle((0, 0), lim, 60, fill=False, ls=":", ec=GRAY, lw=1.2))
        ax.add_patch(Rectangle((0, 0), w, d["h_cm"], fc="#dbe9f6", ec=BLUE, lw=1.6))
        ax.set_xlim(-3, lim + 4)
        ax.set_ylim(-4, 66)
        ax.set_aspect("equal")
        ax.set_xlabel(f"{label.capitalize()} (cm)")
        ax.set_ylabel("Height (cm)")
        ax.annotate(f"{w} cm", (w / 2, d["h_cm"] / 2), ha="center", va="center", fontsize=10, color=INK)
        ax.annotate(f"{d['h_cm']} cm", (w, d["h_cm"] / 2), xytext=(3, 0), textcoords="offset points", fontsize=9, color=INK, va="center")
    a.set_title("Side view (dotted: the 3.b limit)")
    b.set_title("Front view")
    _save(fig, path)


def draw_scoresheet(d, path):
    plt = _plt()
    fig, ax = plt.subplots(figsize=(6.8, 4.3))
    comps = [("Size", GREEN), ("Time", BLUE), ("Elevator", ORANGE), ("Loop", PURPLE)]
    for i, run in enumerate(d["runs"]):
        bottom = 0.0
        for (name, color), v in zip(comps, run["parts"]):
            ax.bar(i, v, bottom=bottom, color=color, width=0.5, label=name if i == 0 else None)
            if v:
                ax.text(i, bottom + v / 2, f"{name} {v:g}", ha="center", va="center", color="white", fontsize=9, fontweight="bold")
            bottom += v
    ax.set_xticks(range(len(d["runs"])))
    ax.set_xticklabels([r["name"] for r in d["runs"]])
    ax.set_ylabel("Points")
    ax.set_title("Parts of the Run Score for each scorable run")
    ax.set_ylim(0, max(sum(r["parts"]) for r in d["runs"]) * 1.12)
    _save(fig, path)


def draw_profile(d, path):
    plt = _plt()
    fig, ax = plt.subplots(figsize=(7.0, 4.0))
    xs = [p[0] for p in d["pts"]]
    ys = [p[1] for p in d["pts"]]
    ax.plot(xs, ys, "-", color=BLUE, lw=2.2)
    for label, (x, y) in d["marks"].items():
        ax.plot([x], [y], "o", color=ORANGE, ms=7)
        ax.annotate(f"{label}: {y} cm", (x, y), textcoords="offset points", xytext=(6, 7), fontsize=9)
    ax.set_xlabel("Distance along the base (cm)")
    ax.set_ylabel("Height of the ball's center above the table (cm)")
    ax.set_title("Side profile of the track")
    ax.set_ylim(0, max(ys) * 1.15)
    _save(fig, path)


def draw_lever(d, path):
    plt = _plt()
    fig, ax = plt.subplots(figsize=(7.0, 2.8))
    L = max(d["f"], d["l"], d["e"]) + 4
    ax.plot([0, L], [0, 0], "-", color=INK, lw=5, solid_capstyle="butt")
    ax.plot([d["f"]], [-0.35], "^", color=GREEN, ms=16)
    ax.annotate(f"Fulcrum at {d['f']} cm", (d["f"], -0.35), xytext=(0, -28), textcoords="offset points", ha="center", color=GREEN)
    ax.annotate(f"Load at {d['l']} cm", (d["l"], 0.0), xytext=(0, 24), textcoords="offset points", ha="center", color=RED, arrowprops={"arrowstyle": "->", "color": RED})
    ax.annotate(f"Effort at {d['e']} cm", (d["e"], 0.0), xytext=(0, -52), textcoords="offset points", ha="center", color=BLUE, arrowprops={"arrowstyle": "->", "color": BLUE})
    ax.set_xlim(-1, L + 1)
    ax.set_ylim(-1.6, 1.6)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Position along the bar (cm)")
    ax.set_title("A lever drawn to scale")
    _save(fig, path)


def draw_loopgeom(d, path):
    plt = _plt()
    from matplotlib.patches import Circle
    fig, ax = plt.subplots(figsize=(5.4, 5.6))
    R = d["R_cm"]
    ax.add_patch(Circle((0, R), R, fill=False, ec=BLUE, lw=2.5))
    ax.plot([0], [0], "o", color=ORANGE, ms=8)
    ax.annotate("POI", (0, 0), xytext=(10, -14), textcoords="offset points", color=ORANGE)
    ax.annotate("", (R + 1.2, 0), (R + 1.2, 2 * R), arrowprops={"arrowstyle": "<->", "color": INK})
    ax.text(R + 1.8, R, f"loop height\n{d['H_cm']} cm", va="center", fontsize=9.5)
    ax.plot([0, R], [R, R], "--", color=GRAY)
    ax.text(R / 2, R + 0.5, f"inside radius {R} cm", ha="center", fontsize=9)
    ax.set_aspect("equal")
    ax.set_xlim(-R - 2, R + 8)
    ax.set_ylim(-2.5, 2 * R + 3)
    ax.set_xlabel("Horizontal position (cm)")
    ax.set_ylabel("Height above the POI (cm)")
    ax.set_title("A circular Loop, drawn to scale")
    _save(fig, path)


def draw_segments(d, path):
    plt = _plt()
    fig, ax = plt.subplots(figsize=(7.0, 3.6))
    left = 0.0
    cols = [BLUE, GREEN, ORANGE, PURPLE, GRAY, RED]
    for i, (name, secs) in enumerate(d["segments"]):
        ax.barh(0, secs, left=left, color=cols[i % len(cols)], edgecolor="white")
        ax.text(left + secs / 2, 0, f"{name}\n{secs} s", ha="center", va="center", color="white", fontsize=8.5, fontweight="bold")
        left += secs
    ax.axvline(d["target_s"], color=INK, ls="--")
    ax.text(d["target_s"], 0.72, f"Target Time {d['target_s']} s", ha="center", fontsize=9)
    ax.set_xlim(0, max(left, d["target_s"]) * 1.06)
    ax.set_ylim(-0.6, 1.0)
    ax.set_yticks([])
    ax.set_xlabel("Time since Go (s)")
    ax.set_title("Time spent in each part of one run")
    _save(fig, path)


RENDERERS = {"calib": draw_calib, "runlog": draw_runlog, "envelope": draw_envelope, "scoresheet": draw_scoresheet, "profile": draw_profile,
             "lever": draw_lever, "loopgeom": draw_loopgeom, "segments": draw_segments}


def render(kind: str, data: dict, path: Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    RENDERERS[kind](data, str(path))
