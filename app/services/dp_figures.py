"""Figure renderers for the ORIGINAL Dynamic Planet tests (matplotlib, imported lazily).

`render(kind, data, path)` draws one PNG from a scenario's raw data. The pixels are never part of a
key: the keys come from the same `data` in the kind modules. Nothing drawn here prints a key
(no "thermocline" arrow, no lag-time bracket, no feature names on the karst section).
Neutral palette, 110 dpi, written without a Software tag.
"""
from __future__ import annotations

import math
from pathlib import Path

BLUE, ORANGE, GRAY, BROWN, GREEN, SAND, CLAY = "#1f77b4", "#d95f02", "#555555", "#8c6239", "#2a7f3f", "#e8d5a3", "#a9a08f"


def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8.5, "axes.titlesize": 9.5, "axes.grid": False, "figure.dpi": 110,
                         "font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False})
    return plt


def _table(ax, rows, header=None, col_w=None, fs=8, scale=(1, 1.35), loc="center", first=None):
    ax.axis("off")
    if first and col_w is None:
        n = len(rows[0])
        col_w = [first] + [(1 - first) / (n - 1)] * (n - 1)
    t = ax.table(cellText=rows, colLabels=header, loc=loc, cellLoc="center", colWidths=col_w)
    t.auto_set_font_size(False)
    t.set_fontsize(fs)
    t.scale(*scale)
    for (r, c), cell in t.get_celld().items():
        cell.set_linewidth(0.5)
        if header and r == 0:
            cell.set_facecolor("#e6edf4")
            cell.set_text_props(weight="bold")
    return t


def _save(fig, path):
    fig.savefig(path, format="png", dpi=110, metadata={"Software": None}, facecolor="white", bbox_inches="tight", pad_inches=0.12)
    import matplotlib.pyplot as plt
    plt.close(fig)


# ------------------------------------------------------------------ hydrographs

def _qtable(ax, hours, series):
    half = (len(hours) + 1) // 2
    rows = []
    for a, b in ((0, half), (half, len(hours))):
        rows.append(["Hour"] + [str(h) for h in hours[a:b]] + [""] * (half - (b - a)))
        for label, q in series:
            rows.append([label] + [str(v) for v in q[a:b]] + [""] * (half - (b - a)))
    _table(ax, rows, fs=7, scale=(1, 1.25), first=0.145)


def draw_hydro(d, path):
    plt = _plt()
    fig = plt.figure(figsize=(8.0, 6.3))
    gs = fig.add_gridspec(3, 1, height_ratios=[1, 2.8, 1.6], hspace=0.28)
    a0, a1, a2 = fig.add_subplot(gs[0]), fig.add_subplot(gs[1]), fig.add_subplot(gs[2])
    h = d["hours"]
    a0.bar(h, d["rain_mm"], width=0.9, color="#7fa7c9")
    a0.invert_yaxis()
    a0.set_ylabel("Rainfall\n(mm per hour)")
    a0.set_xlim(-0.8, len(h) - 0.2)
    a0.set_xticks(range(0, len(h), 2))
    a0.set_title("Figure: rainfall (bars) and stream discharge (points) at one watershed outlet")
    a1.plot(h, d["q"], "-o", color=BLUE, ms=3.5, lw=1.4)
    a1.axhline(d["baseflow"], color=GRAY, ls="--", lw=1)
    a1.text(len(h) - 0.5, d["baseflow"] + 2, f"baseflow = {d['baseflow']} m³/s", ha="right", va="bottom", fontsize=8, color=GRAY)
    a1.set_xlim(-0.8, len(h) - 0.2)
    a1.set_ylim(0, max(d["q"]) * 1.12)
    a1.set_xticks(range(0, len(h), 2))
    a1.grid(True, color="#dddddd", lw=0.6)
    a1.set_xlabel("Hour")
    a1.set_ylabel("Discharge (m³/s)")
    _qtable(a2, h, [("Q (m³/s)", d["q"])])
    _save(fig, path)


def draw_hydro_compare(d, path):
    plt = _plt()
    fig = plt.figure(figsize=(8.0, 7.0))
    gs = fig.add_gridspec(3, 1, height_ratios=[1, 2.8, 2.4], hspace=0.28)
    a0, a1, a2 = fig.add_subplot(gs[0]), fig.add_subplot(gs[1]), fig.add_subplot(gs[2])
    h = d["hours"]
    a0.bar(h, d["rain_mm"], width=0.9, color="#7fa7c9")
    a0.invert_yaxis()
    a0.set_ylabel("Rainfall\n(mm per hour)")
    a0.set_xlim(-0.8, len(h) - 0.2)
    a0.set_xticks(range(0, len(h), 2))
    a0.set_title("Figure: one storm, two watersheds")
    a1.plot(h, d["q_a"], "-o", color=BLUE, ms=3.2, lw=1.3, label="Watershed A")
    a1.plot(h, d["q_b"], "-s", color=ORANGE, ms=3.2, lw=1.3, label="Watershed B")
    a1.set_xlim(-0.8, len(h) - 0.2)
    a1.set_ylim(0, max(max(d["q_a"]), max(d["q_b"])) * 1.12)
    a1.set_xticks(range(0, len(h), 2))
    a1.grid(True, color="#dddddd", lw=0.6)
    a1.legend(loc="upper right", frameon=False)
    a1.set_xlabel("Hour")
    a1.set_ylabel("Discharge (m³/s)")
    _qtable(a2, h, [("A (m³/s)", d["q_a"]), ("B (m³/s)", d["q_b"])])
    _save(fig, path)


def draw_floodfreq(d, path):
    plt = _plt()
    fig, ax = plt.subplots(figsize=(8.2, 4.4))
    ax.bar(range(len(d["years"])), d["peak_q"], color="#6a9fc8", width=0.75)
    for i, v in enumerate(d["peak_q"]):
        ax.text(i, v + 12, str(v), ha="center", va="bottom", fontsize=7, rotation=90)
    ax.set_xticks(range(len(d["years"])))
    ax.set_xticklabels(d["years"], rotation=90, fontsize=7.5)
    ax.set_ylim(0, max(d["peak_q"]) * 1.2)
    ax.set_ylabel("Annual peak discharge (m³/s)")
    ax.set_xlabel("Year")
    ax.set_title("Figure: highest discharge recorded in each year at one gauging station")
    _save(fig, path)


# ------------------------------------------------------------------ channels and networks

def draw_longprofile(d, path):
    plt = _plt()
    fig = plt.figure(figsize=(8.2, 4.0))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.8, 1.2], wspace=0.08)
    ax, tx = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])
    x, z = d["distance_km"], d["elevation_m"]
    ax.plot(x, z, "-", color=BLUE, lw=1.8)
    ax.plot(x, z, "o", color=BLUE, ms=6)
    for s, xi, zi in zip(d["stations"], x, z):
        ax.annotate(s, (xi, zi), textcoords="offset points", xytext=(6, 8), fontsize=10, weight="bold")
    ax.set_xlabel("Distance downstream from the source (km)")
    ax.set_ylabel("Elevation of the channel bed (m)")
    ax.set_ylim(min(z) - 40, max(z) + 60)
    ax.grid(True, color="#dddddd", lw=0.6)
    ax.set_title("Figure: longitudinal profile")
    _table(tx, [[s, str(a), str(b)] for s, a, b in zip(d["stations"], x, z)], header=["Station", "Distance\n(km)", "Elevation\n(m)"], fs=8, scale=(1, 1.9), col_w=[0.3, 0.35, 0.35])
    _save(fig, path)


def draw_strahler(d, path):
    plt = _plt()
    parent = {int(a): b for a, b in d["parent"].items()}
    xs = {int(a): v for a, v in d["x"].items()}
    dep = {int(a): v for a, v in d["depth"].items()}
    fig, ax = plt.subplots(figsize=(8.0, 5.6))
    for i, p in parent.items():
        if p is None:
            ax.plot([xs[i], xs[i]], [dep[i], dep[i] - 1.1], color=BLUE, lw=2.2, solid_capstyle="round")
            ax.annotate("to the sea", (xs[i], dep[i] - 1.1), xytext=(0, -12), textcoords="offset points", ha="center", fontsize=8, color=GRAY)
        else:
            ax.plot([xs[i], xs[p]], [dep[i], dep[p]], color=BLUE, lw=2.2, solid_capstyle="round")
    for letter, i in d["labels"].items():
        p = parent[i]
        mx, my = (xs[i] + xs[p]) / 2, (dep[i] + dep[p]) / 2
        ax.text(mx, my, letter, ha="center", va="center", fontsize=10, weight="bold", bbox=dict(boxstyle="circle,pad=0.2", fc="white", ec=ORANGE))
    ax.set_aspect("auto")
    ax.axis("off")
    ax.set_title("Figure: a stream network (sources at the top, mouth at the bottom)")
    _save(fig, path)


def _sine_amp(ratio):
    """Amplitude a (for a unit-length valley, 4 waves) so that channel length / valley length = ratio."""
    if ratio <= 1.0001:
        return 0.0
    lam = 0.25

    def arc(a):
        n = 4000
        total = 0.0
        for i in range(n):
            x = (i + 0.5) / n
            total += math.sqrt(1 + (a * 2 * math.pi / lam * math.cos(2 * math.pi * x / lam)) ** 2) / n
        return total

    lo, hi = 0.0, 0.6
    for _ in range(50):
        mid = (lo + hi) / 2
        if arc(mid) < ratio:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def draw_sinuosity(d, path):
    plt = _plt()
    import numpy as np
    fig = plt.figure(figsize=(8.0, 6.6))
    gs = fig.add_gridspec(2, 1, height_ratios=[1, 3.2], hspace=0.22)
    tx = fig.add_subplot(gs[0])
    rows = [[n, f"{v:.1f}", f"{c:.1f}"] for n, v, c in zip(d["reaches"], d["valley_km"], d["channel_km"])]
    _table(tx, rows, header=["Reach", "Valley length (km)", "Channel length (km)"], fs=8.5, scale=(0.9, 1.35))
    ax = fig.add_subplot(gs[1])
    x = np.linspace(0, 1, 800)
    for k, (n, v, c) in enumerate(zip(d["reaches"], d["valley_km"], d["channel_km"])):
        a = _sine_amp(c / v)
        y = -k * 1.0 + a * np.sin(2 * np.pi * x / 0.25) * 1.6
        ax.plot(x, y, color=BLUE, lw=2)
        ax.text(-0.05, -k, n, ha="right", va="center", fontsize=11, weight="bold")
    ax.set_xlim(-0.12, 1.02)
    ax.set_ylim(-4.7, 0.8)
    ax.axis("off")
    ax.set_title("Figure: five reaches (sketches are not to scale; use the table for lengths)")
    _save(fig, path)


def draw_topo(d, path):
    plt = _plt()
    import numpy as np
    fig = plt.figure(figsize=(7.6, 7.8))
    gs = fig.add_gridspec(2, 1, height_ratios=[6, 1], hspace=0.16)
    ax = fig.add_subplot(gs[0])
    th = math.radians(d["theta_down"])
    ux, uy = math.sin(th), math.cos(th)
    g = np.linspace(0, d["size_km"], 400)
    X, Y = np.meshgrid(g, g)
    s = (X - 2.5) * ux + (Y - 2.5) * uy
    p = (X - 2.5) * uy - (Y - 2.5) * ux
    Z = d["z0"] - d["g"] * s + d["c"] * p ** 2
    ax.plot([2.5 - 4 * ux, 2.5 + 4 * ux], [2.5 - 4 * uy, 2.5 + 4 * uy], color="#2a7fc0", lw=1.6, zorder=3)
    levels = np.arange(math.floor(Z.min() / 20) * 20, Z.max() + 20, d["interval"])
    cs = ax.contour(X, Y, Z, levels=levels, colors=BROWN, linewidths=0.9)
    manual = []
    for k, lev in enumerate(levels):
        off = 0.5 if k % 2 == 0 else -0.5
        sp = (d["z0"] + d["c"] * off ** 2 - lev) / d["g"]
        px, py = 2.5 + sp * ux + off * uy, 2.5 + sp * uy - off * ux
        if 0.25 < px < 4.75 and 0.25 < py < 4.75:
            manual.append((px, py))
    ax.clabel(cs, fmt="%d", fontsize=7.5, inline=True, manual=manual)
    for name, pt in (("A", d["A"]), ("B", d["B"])):
        ax.plot(*pt, "o", color="#c0392b", ms=6)
        ax.annotate(name, pt, xytext=(7, 6), textcoords="offset points", fontsize=11, weight="bold", color="#c0392b")
    ax.set_xlim(0, d["size_km"])
    ax.set_ylim(0, d["size_km"])
    ax.set_aspect("equal")
    ax.set_xticks(range(0, 6))
    ax.set_yticks(range(0, 6))
    ax.grid(True, color="#cccccc", lw=0.5)
    ax.set_xlabel("East (km)")
    ax.set_ylabel("North (km)")
    ax.set_title(f"Figure: topographic map, contour interval {d['interval']} m")
    ax.annotate("N", (4.75, 4.45), xytext=(4.75, 4.1), ha="center", fontsize=10, weight="bold", arrowprops=dict(arrowstyle="->"))
    tx = fig.add_subplot(gs[1])
    _table(tx, [["A", f"{d['A'][0]:.2f}", f"{d['A'][1]:.2f}"], ["B", f"{d['B'][0]:.2f}", f"{d['B'][1]:.2f}"]], header=["Point", "East (km)", "North (km)"], fs=8.5, scale=(0.7, 1.4))
    _save(fig, path)


def draw_gauging(d, path):
    plt = _plt()
    fig = plt.figure(figsize=(8.0, 5.4))
    gs = fig.add_gridspec(2, 1, height_ratios=[2.2, 1.5], hspace=0.2)
    ax, tx = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])
    w, dep = d["width_m"], d["depth_m"]
    for i, dd in enumerate(dep):
        ax.fill_between([i * w, (i + 1) * w], 0, -dd, color="#9cc3e3", lw=0)
        ax.text((i + 0.5) * w, 0.12, str(i + 1), ha="center", fontsize=9, weight="bold")
    ax.plot([0, len(dep) * w], [0, 0], color=BLUE, lw=1.5)
    ax.fill_between([0, len(dep) * w], -max(dep) - 0.5, -max(dep) - 0.5, color="white")
    ax.set_ylim(-max(dep) - 0.3, 0.5)
    ax.set_xlim(-0.2, len(dep) * w + 0.2)
    ax.set_xlabel("Distance across the stream (m); numbers are the vertical numbers")
    ax.set_ylabel("Depth (m)")
    ax.set_title("Figure: channel cross-section divided into seven strips")
    rows = [["Vertical"] + [str(i + 1) for i in range(7)], ["Depth (m)"] + [f"{x:.1f}" for x in dep], ["Mean velocity (m/s)"] + [f"{x:.2f}" for x in d["velocity_ms"]]]
    _table(tx, rows, fs=8.5, scale=(1, 1.5), first=0.22)
    _save(fig, path)


def draw_rating(d, path):
    plt = _plt()
    fig = plt.figure(figsize=(8.0, 3.9))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.6, 1], wspace=0.2)
    ax, tx = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])
    ax.plot(d["stage_m"], d["q_m3s"], "-o", color=BLUE, ms=5)
    ax.set_xlabel("Stage (m)")
    ax.set_ylabel("Discharge (m³/s)")
    ax.grid(True, color="#dddddd", lw=0.6)
    ax.set_title("Figure: stage-discharge relationship")
    _table(tx, [[f"{s:.1f}", f"{q:.1f}"] for s, q in zip(d["stage_m"], d["q_m3s"])], header=["Stage (m)", "Discharge (m³/s)"], fs=8.5, scale=(1, 1.5), col_w=[0.4, 0.6])
    _save(fig, path)


# ------------------------------------------------------------------ groundwater and karst

def draw_potentio(d, path):
    plt = _plt()
    import numpy as np
    from app.services.dp_kinds_more import plane_gradient
    fig = plt.figure(figsize=(7.6, 7.6))
    gs = fig.add_gridspec(2, 1, height_ratios=[6, 1.2], hspace=0.15)
    ax = fig.add_subplot(gs[0])
    wells = d["wells"]
    gx, gy = plane_gradient(wells)
    w0 = wells[0]
    g = np.linspace(0, d["domain_m"], 200)
    X, Y = np.meshgrid(g, g)
    H = w0["head"] + gx * (X - w0["x"]) + gy * (Y - w0["y"])
    lo, hi = math.floor(H.min() / 2) * 2, math.ceil(H.max() / 2) * 2
    cs = ax.contour(X, Y, H, levels=np.arange(lo, hi + 2, 2), colors=BLUE, linewidths=1.0)
    ax.clabel(cs, fmt="%d", fontsize=7.5, inline=True)
    for w in wells:
        ax.plot(w["x"], w["y"], "o", color="#c0392b", ms=7)
        ax.annotate(f"{w['name']}  {w['head']:.1f} m", (w["x"], w["y"]), xytext=(8, 8), textcoords="offset points", fontsize=9, weight="bold",
                    bbox=dict(fc="white", ec="none", alpha=0.8, pad=1))
    ax.set_xlim(0, d["domain_m"])
    ax.set_ylim(0, d["domain_m"])
    ax.set_aspect("equal")
    ax.set_xlabel("East (m)")
    ax.set_ylabel("North (m)")
    ax.set_title("Figure: water-table contours (hydraulic head, m above sea level)")
    ax.annotate("N", (1850, 1800), xytext=(1850, 1500), ha="center", fontsize=10, weight="bold", arrowprops=dict(arrowstyle="->"))
    tx = fig.add_subplot(gs[1])
    _table(tx, [[w["name"], str(w["x"]), str(w["y"]), f"{w['head']:.1f}"] for w in wells], header=["Well", "East (m)", "North (m)", "Head (m)"], fs=8.5, scale=(0.8, 1.35))
    _save(fig, path)


def _interp(pts, x):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return pts[-1][1]


def draw_aquifer(d, path):
    plt = _plt()
    fig = plt.figure(figsize=(8.4, 6.2))
    gs = fig.add_gridspec(2, 1, height_ratios=[4, 1.1], hspace=0.2)
    ax = fig.add_subplot(gs[0])
    land = [(0, 200), (500, 190), (1000, 168), (1500, 150), (2000, 128), (2500, 108), (3000, 104)]
    xs = list(range(0, 3001, 50))
    ly = [_interp(land, x) for x in xs]
    clay_top, clay_bot, aq_bot, base = 95, 80, 55, 40
    ax.fill_between(xs, clay_top, ly, color=SAND)
    ax.fill_between(xs, clay_bot, clay_top, color=CLAY)
    ax.fill_between(xs, aq_bot, clay_bot, color="#efe2b8")
    ax.fill_between(xs, base, aq_bot, color="#8d8d8d")
    ax.plot(xs, ly, color="#3a3a3a", lw=1.6)
    wt = [(0, 182), (500, 176), (1000, 160), (1500, 138), (2000, 118), (2500, 104), (3000, 100)]
    ax.plot(xs, [_interp(wt, x) for x in xs], color=BLUE, lw=1.4)
    conf = [w for w in d["wells"] if w["role"] != "unconfined"]
    x0, x1 = conf[0]["x"], conf[1]["x"]
    y0, y1 = conf[0]["level"], conf[1]["level"]
    slope = (y1 - y0) / (x1 - x0)
    ax.plot([0, 3000], [y0 + slope * (0 - x0), y0 + slope * (3000 - x0)], color=ORANGE, lw=1.4, ls="--")
    for w in d["wells"]:
        screen = (100, 120) if w["role"] == "unconfined" else (58, 78)
        ax.plot([w["x"], w["x"]], [screen[0], max(w["level"], w["ground"]) + 3], color="#222", lw=1.3)
        ax.plot([w["x"]] * 2, screen, color="#222", lw=5, solid_capstyle="butt")
        ax.plot([w["x"]] * 2, [screen[1], w["level"]], color="#3b8fd9", lw=3.2)
        ax.annotate(w["name"], (w["x"], max(w["level"], w["ground"]) + 3), xytext=(0, 4), textcoords="offset points", ha="center", fontsize=10, weight="bold")
    ax.set_xlim(0, 3000)
    ax.set_ylim(40, 225)
    ax.set_xlabel("Distance (m); vertical scale greatly exaggerated")
    ax.set_ylabel("Elevation (m above sea level)")
    ax.set_title("Figure: cross-section with three wells (blue = water in the well, black bar = well screen)")
    ax.text(2850, 66, "sand and gravel", fontsize=8, ha="center", color="#555")
    ax.text(2850, 88, "clay", fontsize=8, ha="center", color="#333")
    ax.text(2850, 47, "bedrock", fontsize=8, ha="center", color="white")
    ax.text(2850, 120, "sand and gravel", fontsize=8, ha="center", color="#555")
    _table(fig.add_subplot(gs[1]), [[w["name"], f"{w['ground']:.1f}", f"{w['level']:.1f}"] for w in sorted(d["wells"], key=lambda w: w["name"])],
           header=["Well", "Ground-surface elevation (m)", "Water level in the well (m)"], fs=8.5, scale=(0.9, 1.35))
    _save(fig, path)


def draw_drawdown(d, path):
    plt = _plt()
    fig = plt.figure(figsize=(8.2, 5.4))
    gs = fig.add_gridspec(2, 1, height_ratios=[2.6, 1.2], hspace=0.28)
    ax = fig.add_subplot(gs[0])
    r, lv, swl = d["r_m"], d["level_m"], d["swl"]
    ax.axhline(swl, color=GRAY, ls="--", lw=1)
    ax.text(262, swl + 0.15, f"water level before pumping = {swl:.1f} m", ha="right", va="bottom", fontsize=8, color=GRAY)
    ax.plot([0] + r, [min(lv) - 1.2] + lv, "-", color=BLUE, lw=1.2, alpha=0.6)
    for i, (ri, li) in enumerate(zip(r, lv)):
        ax.plot(ri, li, "o", color=BLUE, ms=6)
        ax.annotate(f"OW{i + 1}", (ri, li), xytext=(0, -14), textcoords="offset points", ha="center", fontsize=8.5, weight="bold")
    ax.annotate("pumping well", (0, min(lv) - 1.2), xytext=(4, -16), textcoords="offset points", fontsize=8)
    ax.plot([0, 0], [min(lv) - 1.2, swl + 1.2], color="#222", lw=4)
    ax.set_xlim(-8, 268)
    ax.set_ylim(min(lv) - 4, swl + 3.2)
    ax.set_xlabel("Distance from the pumping well (m)")
    ax.set_ylabel("Water level elevation (m)")
    ax.set_title("Figure: water levels in observation wells during pumping")
    _table(fig.add_subplot(gs[1]), [["Distance (m)"] + [str(x) for x in r], ["Water level (m)"] + [f"{x:.1f}" for x in lv]], header=[""] + [f"OW{i + 1}" for i in range(5)], fs=8.5, scale=(1, 1.4))
    _save(fig, path)


def draw_karst_section(d, path):
    plt = _plt()
    from matplotlib.patches import Polygon, Circle
    fig, ax = plt.subplots(figsize=(8.4, 4.9))
    surf = [(0, 50), (25, 50), (36, 50), (40, 44), (44, 44), (48, 50), (60, 50), (72, 36), (78, 20), (100, 20)]
    top_poly = surf + [(100, 14), (0, 14)]
    ax.add_patch(Polygon(top_poly, closed=True, fc="#e9e0c9", ec="#555", lw=1.3))
    ax.add_patch(Polygon([(0, 0), (100, 0), (100, 14), (0, 14)], closed=True, fc="#6e6e6e", ec="#444"))
    ax.fill_between([0, 100], 0, 0, color="white")
    # surface stream and swallet
    ax.plot([0, 25], [51, 51], color=BLUE, lw=3)
    ax.plot([25, 25.8, 26.4], [51, 44, 36], color=BLUE, lw=2)
    # water table
    ax.plot([30, 50, 66, 79], [33, 30, 25, 19.5], color=BLUE, lw=1.4, ls="--")
    # conduit below the water table
    cx = [26.4, 28, 33, 45, 60, 72, 79]
    cy = [36, 28, 25, 24, 22, 20, 18.5]
    ax.plot(cx, cy, color="#5aa0d6", lw=5, solid_capstyle="round")
    ax.plot(cx, cy, color="white", lw=2.2)
    # spring
    ax.annotate("", (84, 19.5), (79, 18.5), arrowprops=dict(arrowstyle="->", color=BLUE, lw=2))
    ax.plot([80, 100], [19.6, 19.6], color=BLUE, lw=2)
    spots = {"sinking_stream": (21, 53), "sinkhole": (42, 41.5), "conduit": (50, 22.6), "spring": (84, 23),
             "water_table": (58, 27.5), "shale": (50, 7)}
    targets = {"sinking_stream": (24.6, 50.6), "sinkhole": (42, 44.4), "conduit": (50, 24.2), "spring": (80.5, 19.2),
               "water_table": (58, 26.4), "shale": (50, 11)}
    for feat, letter in d["letter_of"].items():
        sx, sy = spots[feat]
        tx_, ty_ = targets[feat]
        ax.annotate(letter, (tx_, ty_), xytext=(sx, sy), ha="center", va="center", fontsize=11, weight="bold",
                    bbox=dict(boxstyle="circle,pad=0.25", fc="white", ec=ORANGE), arrowprops=dict(arrowstyle="-", color=ORANGE, lw=0.9))
    ax.text(10, 56, "surface stream", fontsize=7.5, color=BLUE, ha="center")
    ax.text(88, 6, "limestone (beige)  shale (gray)", fontsize=7.5, ha="right", color="white")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 62)
    ax.axis("off")
    ax.set_title("Figure: cross-section through a limestone landscape (not to scale)")
    _save(fig, path)


def draw_karst_dye(d, path):
    plt = _plt()
    fig = plt.figure(figsize=(7.4, 8.2))
    gs = fig.add_gridspec(2, 1, height_ratios=[5, 1.5], hspace=0.2)
    ax = fig.add_subplot(gs[0])
    for t in d["traces"]:
        a, b = d["sinks"][t["sink"]], d["springs"][t["spring"]]
        ax.annotate("", b, a, arrowprops=dict(arrowstyle="->", color="#7aa", lw=1.2, ls="--"))
    for n, p in d["sinks"].items():
        ax.plot(*p, "v", color="#c0392b", ms=9)
        ax.annotate(f"{n} ({p[0]:.1f}, {p[1]:.1f})", p, xytext=(8, 7), textcoords="offset points", fontsize=8.5, weight="bold")
    for n, p in d["springs"].items():
        ax.plot(*p, "o", color=BLUE, ms=9)
        ax.annotate(f"{n} ({p[0]:.1f}, {p[1]:.1f})", p, xytext=(-8, -15), textcoords="offset points", ha="right" if p[0] > 3 else "left", fontsize=8.5, weight="bold", color=BLUE)
    ax.set_xlim(0, 6)
    ax.set_ylim(0, 6)
    ax.set_aspect("equal")
    ax.grid(True, color="#dddddd", lw=0.6)
    ax.set_xlabel("East (km)")
    ax.set_ylabel("North (km)")
    ax.set_title("Figure: sinking streams (triangles) and springs (circles); dashed lines join each dye release to its detection")
    ax.title.set_fontsize(8.5)
    _table(fig.add_subplot(gs[1]), [[t["sink"], t["spring"], str(t["hours"])] for t in d["traces"]],
           header=["Dye released at", "Dye detected at", "First arrival (hours)"], fs=8.5, scale=(0.9, 1.35))
    _save(fig, path)


# ------------------------------------------------------------------ budgets, lakes, wetlands, climate

def draw_budget(d, path):
    plt = _plt()
    import numpy as np
    fig = plt.figure(figsize=(8.2, 5.4))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.3, 2], hspace=0.3)
    _table(fig.add_subplot(gs[0]), [[f"Water year {y}", str(p), str(e), str(q)] for y, p, e, q in zip(d["years"], d["p_mm"], d["et_mm"], d["q_mm"])],
           header=["", "P (mm)", "ET (mm)", "Q (mm)"], fs=8.5, scale=(0.9, 1.3))
    ax = fig.add_subplot(gs[1])
    x = np.arange(5)
    for off, key, c, lab in ((-0.27, "p_mm", "#6a9fc8", "P"), (0, "et_mm", "#d9a441", "ET"), (0.27, "q_mm", "#4f8f5a", "Q")):
        ax.bar(x + off, d[key], width=0.26, color=c, label=lab)
    ax.set_xticks(x)
    ax.set_xticklabels([f"Year {y}" for y in d["years"]])
    ax.set_ylabel("Depth over the watershed (mm)")
    ax.set_ylim(0, max(d["p_mm"]) * 1.25)
    ax.legend(frameon=False, ncol=3, loc="upper right")
    ax.set_title(f"Figure: annual water budget of a {d['area_km2']} km² watershed")
    _save(fig, path)


def draw_lakestrat(d, path):
    plt = _plt()
    fig = plt.figure(figsize=(8.4, 6.0))
    gs = fig.add_gridspec(2, 2, height_ratios=[3.4, 0.9], hspace=0.12, wspace=0.25)
    z = d["depth_m"]
    for k, (key, title, c) in enumerate((("temp_july_c", "July", ORANGE), ("temp_january_c", "January", BLUE))):
        ax = fig.add_subplot(gs[0, k])
        ax.plot(d[key], z, "-o", color=c, ms=4, lw=1.4)
        ax.set_ylim(21, -1)
        ax.set_xlim(0, 30)
        ax.set_xlabel("Temperature (°C)")
        ax.set_ylabel("Depth (m)")
        ax.set_yticks(z)
        ax.grid(True, color="#dddddd", lw=0.6)
        ax.set_title(title)
        ax.xaxis.set_label_position("top")
        ax.xaxis.tick_top()
    rows = [["Depth (m)"] + [str(x) for x in z], ["July (°C)"] + [f"{x:.1f}" for x in d["temp_july_c"]], ["January (°C)"] + [f"{x:.1f}" for x in d["temp_january_c"]]]
    _table(fig.add_subplot(gs[1, :]), rows, fs=8, scale=(1, 1.4), first=0.14)
    fig.suptitle("Figure: temperature-depth profiles of one lake", fontsize=10, y=1.0)
    _save(fig, path)


def draw_wetland(d, path):
    plt = _plt()
    fig, axes = plt.subplots(2, 1, figsize=(8.2, 6.4), sharex=True)
    for ax, key, name in ((axes[0], "site_x_cm", "Site X"), (axes[1], "site_y_cm", "Site Y")):
        v = d[key]
        ax.bar(range(12), v, color=[("#3b8fd9" if x > 0 else BROWN) for x in v], width=0.7)
        ax.axhline(0, color="#222", lw=1)
        for i, x in enumerate(v):
            ax.text(i, x + (3 if x >= 0 else -3), str(x), ha="center", va="bottom" if x >= 0 else "top", fontsize=7.5)
        lo, hi = min(min(v), 0), max(max(v), 0)
        ax.set_ylim(lo - 14, hi + 14)
        ax.set_ylabel("Water level relative\nto soil surface (cm)")
        ax.set_title(name, loc="left")
    axes[1].set_xticks(range(12))
    axes[1].set_xticklabels(d["months"])
    fig.suptitle("Figure: monthly mean water level (positive = standing water, negative = water table below the surface)", fontsize=9, y=0.995)
    _save(fig, path)


def draw_climate(d, path):
    plt = _plt()
    fig = plt.figure(figsize=(8.4, 6.0))
    gs = fig.add_gridspec(2, 1, height_ratios=[2.3, 1.6], hspace=0.2)
    ax = fig.add_subplot(gs[0])
    xs = [-20] + d["x_km"] + [240]
    # terrain polygon through the station elevations
    ax.fill_between([-20] + d["x_km"] + [240], 0, [d["elev_m"][0]] + d["elev_m"] + [d["elev_m"][-1]], color="#b5a98a")
    ax.plot([-20] + d["x_km"] + [240], [d["elev_m"][0]] + d["elev_m"] + [d["elev_m"][-1]], color="#4a4030", lw=1.5)
    for n, x, e in zip(d["names"], d["x_km"], d["elev_m"]):
        ax.plot(x, e, "o", color="#c0392b", ms=6)
        ax.annotate(n, (x, e), xytext=(0, 8), textcoords="offset points", ha="center", fontsize=9, weight="bold")
    ax.annotate("", (60, 2500), (-10, 2500), arrowprops=dict(arrowstyle="->", lw=2, color=BLUE))
    ax.text(-10, 2580, "prevailing wind", color=BLUE, fontsize=9)
    ax.set_xlim(-20, 240)
    ax.set_ylim(0, 2900)
    ax.set_xlabel("Distance east of station S1 (km); west is at the left")
    ax.set_ylabel("Elevation (m)")
    ax.set_title("Figure: west-to-east transect across a mountain range (vertical scale exaggerated)")
    rows = [[n, str(e), str(p), str(t)] for n, e, p, t in zip(d["names"], d["elev_m"], d["p_mm"], d["pet_mm"])]
    _table(fig.add_subplot(gs[1]), rows, header=["Station", "Elevation (m)", "P (mm/yr)", "PET (mm/yr)"], fs=8.5, scale=(0.9, 1.3))
    _save(fig, path)


# ------------------------------------------------------------------ paleohydrology

def draw_sedstruct(d, path):
    plt = _plt()
    import numpy as np
    rng = np.random.default_rng(12)
    fig, axes = plt.subplots(1, 3, figsize=(10.2, 3.9))
    inv = {v: k for k, v in d["panel_of"].items()}
    for ax, letter in zip(axes, "ABC"):
        feat = inv[letter]
        ax.set_title(f"Panel {letter}", weight="bold")
        ax.set_xticks([])
        ax.set_yticks([])
        if feat == "ripples":
            x = np.linspace(0, 6, 600)
            ph = (x / 1.5) % 1.0
            y = np.where(ph < 0.8, ph / 0.8 * 0.5, 0.5 * (1 - (ph - 0.8) / 0.2))
            if d["lee_side"] == "west":
                y = y[::-1]
            ax.fill_between(x, -1.2, y, color=SAND)
            ax.plot(x, y, color="#6a5a30", lw=1.5)
            for k in range(4):
                x0 = 1.5 * k + 0.0
                for j in range(3):
                    xx = [x0 + 0.2 + 0.2 * j, x0 + 1.15 + 0.12 * j]
                    yy = [0.4 - 0.25 * j - 0.1, -0.2 - 0.25 * j - 0.1]
                    if d["lee_side"] == "west":
                        xx = [6 - v for v in xx]
                    ax.plot(xx, yy, color="#b09a60", lw=0.8)
            ax.set_xlim(0, 6)
            ax.set_ylim(-1.2, 1.2)
            ax.text(0.05, -1.1, "W", fontsize=11, weight="bold")
            ax.text(5.8, -1.1, "E", fontsize=11, weight="bold", ha="right")
            ax.text(3, 0.95, "side view", ha="center", fontsize=8, color=GRAY)
        elif feat == "mudcracks":
            pts = []
            for i in range(7):
                for j in range(7):
                    pts.append((i + 0.5 * (j % 2) + rng.normal(0, 0.1), j * 0.866 + rng.normal(0, 0.1)))
            pts = np.array(pts)
            for k in range(len(pts)):
                for m in range(k + 1, len(pts)):
                    if np.linalg.norm(pts[k] - pts[m]) < 1.3:
                        mid = (pts[k] + pts[m]) / 2
                        v = pts[m] - pts[k]
                        perp = np.array([-v[1], v[0]]) / np.linalg.norm(v) * 0.32
                        ax.plot([mid[0] - perp[0], mid[0] + perp[0]], [mid[1] - perp[1], mid[1] + perp[1]], color="#3a2a15", lw=1.1)
            ax.set_xlim(0.5, 6.2)
            ax.set_ylim(0.2, 5.5)
            ax.set_facecolor("#cdb98a")
            ax.text(3.3, 5.2, "view from above", ha="center", fontsize=8, color="#222")
        else:
            n = 140
            ys = rng.uniform(0, 1, n)
            sizes = 70 * (1 - ys) ** 1.6 + 3
            xs = rng.uniform(0.05, 0.95, n)
            ax.scatter(xs, ys, s=sizes, color="#7a6a4a", alpha=0.8)
            ax.set_xlim(0, 1)
            ax.set_ylim(-0.05, 1.12)
            ax.text(0.5, 1.07, "side view of one bed", ha="center", fontsize=8, color=GRAY)
    fig.suptitle("Figure: three sedimentary structures preserved in rock", fontsize=10)
    _save(fig, path)


def draw_crossrose(d, path):
    plt = _plt()
    import numpy as np
    fig = plt.figure(figsize=(7.8, 5.6))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.3, 1], wspace=0.15)
    ax = fig.add_subplot(gs[0], projection="polar")
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    bins = np.arange(0, 360, 20)
    counts = [sum(1 for a in d["azimuths_deg"] if b <= a < b + 20) for b in bins]
    ax.bar(np.radians(bins + 10), counts, width=np.radians(20), color="#6a9fc8", ec="white")
    ax.set_xticks(np.radians(np.arange(0, 360, 45)))
    ax.set_xticklabels(["N", "NE", "E", "SE", "S", "SW", "W", "NW"])
    ax.set_yticks(range(1, max(counts) + 1))
    ax.set_title("Figure: rose diagram of 12 foreset dip directions\n(bars: number of readings in each 20° class)", fontsize=8.5)
    tx = fig.add_subplot(gs[1])
    az = d["azimuths_deg"]
    _table(tx, [[str(i + 1), str(a)] for i, a in enumerate(az)], header=["Reading", "Dip direction (°)"], fs=8, scale=(1, 1.25))
    _save(fig, path)


def draw_paleoflood(d, path):
    plt = _plt()
    from matplotlib.patches import Rectangle
    fig, ax = plt.subplots(figsize=(5.8, 7.0))
    y = 0.0
    soil = 8
    for i, t in enumerate(d["thickness_cm"]):
        ax.add_patch(Rectangle((0, -y - t), 1, t, fc=SAND, ec="#6a5a30", lw=0.9))
        ax.text(1.05, -y - t / 2, f"Bed {i + 1}", va="center", fontsize=8.5)
        y += t
        if i < len(d["thickness_cm"]) - 1:
            ax.add_patch(Rectangle((0, -y - soil), 1, soil, fc="#4a3a2a", ec="#2a1f15", lw=0.9))
            y += soil
    ax.annotate(f"{d['age_top_bp']} years before present\n(charcoal)", (0, 0), xytext=(-0.15, 6), ha="right", fontsize=8.5, arrowprops=dict(arrowstyle="->"))
    ax.annotate(f"{d['age_base_bp']} years before present\n(charcoal)", (0, -y), xytext=(-0.15, -y - 6), ha="right", va="top", fontsize=8.5, arrowprops=dict(arrowstyle="->"))
    ax.set_xlim(-1.45, 1.7)
    ax.set_ylim(-y - 22, 18)
    ax.axis("off")
    ax.plot([-0.05, -0.05], [0, -y], color="#222", lw=1)
    for cm in range(0, int(y) + 1, 50):
        ax.plot([-0.08, -0.05], [-cm, -cm], color="#222", lw=1)
        ax.text(-0.1, -cm, f"{cm} cm", ha="right", va="center", fontsize=7)
    ax.set_title("Figure: trench through a river terrace\n(light = flood sand, dark = soil between floods)", fontsize=9)
    _save(fig, path)


def draw_wq_do(d, path):
    plt = _plt()
    fig = plt.figure(figsize=(8.2, 5.8))
    gs = fig.add_gridspec(2, 1, height_ratios=[2.4, 1.2], hspace=0.28)
    ax = fig.add_subplot(gs[0])
    ax.plot(d["km"], d["do_mgl"], "-o", color=BLUE, ms=5)
    for i, (x, v) in enumerate(zip(d["km"], d["do_mgl"])):
        ax.annotate(f"S{i + 1}", (x, v), xytext=(0, 7), textcoords="offset points", ha="center", fontsize=8)
    ax.axvline(0, color=GRAY, ls=":", lw=1.2)
    ax.text(1.5, 2.9, "outfall", color=GRAY, fontsize=8)
    ax.set_ylim(2.5, 10)
    ax.set_xlabel("Distance downstream of the outfall (km)")
    ax.set_ylabel("Dissolved oxygen (mg/L)")
    ax.grid(True, color="#dddddd", lw=0.6)
    ax.set_title("Figure: dissolved oxygen along a river")
    rows = [["Station"] + [f"S{i + 1}" for i in range(10)], ["Distance (km)"] + [str(x) for x in d["km"]], ["DO (mg/L)"] + [f"{x:.1f}" for x in d["do_mgl"]]]
    _table(fig.add_subplot(gs[1]), rows, fs=8, scale=(1, 1.4), first=0.15)
    _save(fig, path)


RENDERERS = {
    "hydro": draw_hydro, "hydro_compare": draw_hydro_compare, "floodfreq": draw_floodfreq, "longprofile": draw_longprofile,
    "strahler": draw_strahler, "sinuosity": draw_sinuosity, "topo": draw_topo, "gauging": draw_gauging, "rating": draw_rating,
    "potentio": draw_potentio, "aquifer": draw_aquifer, "drawdown": draw_drawdown, "karst_section": draw_karst_section,
    "karst_dye": draw_karst_dye, "budget": draw_budget, "lakestrat": draw_lakestrat, "wetland": draw_wetland, "climate": draw_climate,
    "sedstruct": draw_sedstruct, "crossrose": draw_crossrose, "paleoflood": draw_paleoflood, "wq_do": draw_wq_do,
}


def render(kind: str, data: dict, path: Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    RENDERERS[kind](data, str(path))
