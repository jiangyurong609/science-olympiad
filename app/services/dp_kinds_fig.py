"""Figure scenarios, part 1: streamflow, floods, channels, networks, maps, gauging.

Each kind has `gen_<kind>(rng) -> data` (raw, already rounded to what the figure prints) and
`items_<kind>(data, rng) -> (items, refusals)`. Keys are computed from `data` only.
Topics: floods_hydrographs, rivers_streams, drainage_networks, measurement_maps.
"""
from __future__ import annotations

import math

from app.services.dp_core import (
    COMPASS8, FIGURE_PHRASE, LETTERS, Refuse, all_distinct, compass_of, dist, explain_item, fnum, mc_item, numeric_item,
    opposite, turned,
)

FIG = FIGURE_PHRASE
RULE_IN_STEM = "Computed from the scenario data. The class names are defined in the stem, so they may appear there."


def run(tries):
    """tries = [(ask, callable)]; returns (items, refusals) so one refusal never kills the scenario."""
    items, refusals = [], []
    for ask, fn in tries:
        try:
            items.append(fn())
        except Refuse as e:
            refusals.append({"ask": ask, "reason": str(e)})
    return items, refusals


# =============================================================== storm hydrograph

def _storm_q(base, peak_over, lag, rain_hour, n):
    out = []
    for t in range(n):
        x = t - rain_hour
        if x <= 0:
            out.append(base)
            continue
        r = x / lag
        out.append(base + round(peak_over * (r ** 2.5) * math.exp(2.5 * (1 - r))))
    return out


def gen_hydro(rng):
    n = 30
    base = rng.randrange(12, 41)
    rain_start = rng.randrange(2, 5)
    lo, mid, hi = sorted(rng.sample([4, 6, 8, 10, 12, 14, 18, 22], 3))
    rain_vals = [lo, hi, mid] if rng.random() < 0.5 else [mid, hi, lo]
    rain = [0] * n
    for i, v in enumerate(rain_vals):
        rain[rain_start + i] = v
    peak_rain_hour = rain_start + 1
    lag = rng.choice([2, 3, 4, 5])
    q = _storm_q(base, rng.randrange(70, 161), lag, peak_rain_hour, n)
    if sorted(q)[-1] == sorted(q)[-2]:
        raise Refuse("two hours share the peak discharge")
    return {"hours": list(range(n)), "rain_mm": rain, "q": q, "baseflow": base, "unit_q": "m3/s",
            "shown": q + rain + [base]}


def items_hydro(d, rng):
    q, rain, b = d["q"], d["rain_mm"], d["baseflow"]
    n = len(q)
    t_pk = q.index(max(q))
    t_rain = rain.index(max(rain))
    first_rain = next(i for i, v in enumerate(rain) if v)
    last_rain = max(i for i, v in enumerate(rain) if v)
    lag = t_pk - t_rain
    vol = sum(v - b for v in q) * 3.6
    pre = (f"{FIG} The bars show hourly rainfall (mm) on a small watershed and the points show the stream "
           f"discharge (m^3/s) at the end of each hour. Baseflow is the dashed line. ")
    return run([
        ("peak", lambda: numeric_item(
            kind="hydro", topic="floods_hydrographs", ask="peak", points=2, tier="easy",
            stem=pre + "What is the peak discharge of the storm hydrograph? Give the number only, in m^3/s.",
            key=max(q), d=0, errors=[(max(q) - b, "peak above baseflow")],
            why=f"Peak discharge is the highest hourly value, {max(q)} m^3/s at hour {t_pk}.")),
        ("lag", lambda: numeric_item(
            kind="hydro", topic="floods_hydrographs", ask="lag", points=2, tier="medium",
            stem=pre + "Lag time is the time from the hour of greatest rainfall to the hour of peak discharge. "
                       "What is the lag time of this watershed? Give the number only, in hours.",
            key=lag, d=0, errors=[(t_pk - first_rain, "measured from the start of rain"),
                                  (t_pk - last_rain, "measured from the end of rain")],
            why=f"Greatest rainfall at hour {t_rain}, peak discharge at hour {t_pk}: lag {lag} h.")),
        ("volume", lambda: numeric_item(
            kind="hydro", topic="floods_hydrographs", ask="volume", points=3, tier="hard",
            stem=pre + "Quickflow is the discharge above baseflow. Treat each hourly reading as constant for the "
                       "whole hour (1 hour = 3600 s) and add up the quickflow over all the hours shown. What is the "
                       "total quickflow volume? Give the number only, in thousands of m^3 (1 decimal place).",
            key=vol, d=1, errors=[(sum(q) * 3.6, "baseflow not subtracted"),
                                  ((max(q) - b) * 3.6, "peak hour only")],
            why=f"Sum of (Q - {b}) over {n} readings = {sum(v - b for v in q)} m^3/s; x 3.6 = {fnum(vol, 1)} thousand m^3.")),
    ])


def gen_hydro_compare(rng):
    n = 30
    base = rng.randrange(10, 31)
    rain_start = rng.randrange(2, 5)
    rain = [0] * n
    rain[rain_start:rain_start + 3] = [8, 20, 10]
    peak_rain_hour = rain_start + 1
    la, lb = rng.choice([1, 2]), rng.choice([4, 5, 6])
    pa, pb = rng.randrange(120, 181), rng.randrange(55, 96)
    qa = _storm_q(base, pa, la, peak_rain_hour, n)
    qb = _storm_q(base, pb, lb, peak_rain_hour, n)
    if max(qa) == max(qb) or qa.count(max(qa)) > 1 or qb.count(max(qb)) > 1:
        raise Refuse("tied or repeated peaks")
    if qa.index(max(qa)) == qb.index(max(qb)):
        raise Refuse("both watersheds peak in the same hour")
    return {"hours": list(range(n)), "rain_mm": rain, "q_a": qa, "q_b": qb, "baseflow": base,
            "shown": qa + qb + rain + [base]}


def items_hydro_compare(d, rng):
    qa, qb, b = d["q_a"], d["q_b"], d["baseflow"]
    rain = d["rain_mm"]
    t_rain = rain.index(max(rain))
    la, lb = qa.index(max(qa)) - t_rain, qb.index(max(qb)) - t_rain
    pre = (f"{FIG} Two neighbouring watersheds, A and B, received the same storm. The bars show rainfall (mm per hour); "
           f"the two curves show stream discharge (m^3/s) at each watershed outlet. ")
    shorter = "Watershed A" if la < lb else "Watershed B"
    wet = [("Watershed A", ""), ("Watershed B", ""), ("Both have the same lag time", "tie"),
           ("It cannot be told without the drainage areas", "unknown")]
    return run([
        ("shorter_lag", lambda: mc_item(
            kind="hydro_compare", topic="floods_hydrographs", ask="shorter_lag", rng=rng, points=2, tier="easy",
            stem=pre + "Which watershed has the shorter lag time (greatest rainfall to peak discharge)?",
            key_text=shorter, key_value=shorter,
            wrong=[(t, l) for t, l in wet if t != shorter],
            why=f"Lag A = {la} h, lag B = {lb} h.")),
        ("peak_ratio", lambda: numeric_item(
            kind="hydro_compare", topic="floods_hydrographs", ask="peak_ratio", points=2, tier="medium",
            stem=pre + "Compare the peak discharges. Divide the larger peak discharge by the smaller one. "
                       "Give the number only, rounded to 1 decimal place.",
            key=max(max(qa), max(qb)) / min(max(qa), max(qb)), d=1,
            errors=[((max(qa) - b) / (max(qb) - b) if max(qa) > max(qb) else (max(qb) - b) / (max(qa) - b),
                     "ratio of peaks above baseflow"),
                    (min(max(qa), max(qb)) / max(max(qa), max(qb)), "inverted")],
            why=f"Peaks {max(qa)} and {max(qb)} m^3/s.")),
        ("impervious", lambda: mc_item(
            kind="hydro_compare", topic="floods_hydrographs", ask="impervious", rng=rng, points=2, tier="medium",
            stem=pre + "One watershed is mostly forest and the other is mostly paved suburb. Which watershed is "
                       "more likely the paved suburb?",
            key_text="Watershed A" if (la < lb and max(qa) > max(qb)) else "Watershed B",
            key_value="A" if (la < lb and max(qa) > max(qb)) else "B",
            wrong=[("Watershed B" if (la < lb and max(qa) > max(qb)) else "Watershed A", "reversed"),
                   ("Both are equally likely, because the storm was the same", "same rain"),
                   ("Neither; baseflow decides land use", "baseflow")],
            why="Paved ground sends water to the stream faster: a higher peak and a shorter lag.")),
        ("explain_urban", lambda: _hydro_explain(d, la, lb, qa, qb, pre)),
    ])


def _hydro_explain(d, la, lb, qa, qb, pre):
    if not (la < lb and max(qa) > max(qb)):
        raise Refuse("watershed A is not both faster and higher")
    nums = [la, lb, max(qa), max(qb)]
    ref = (f"Watershed A is more likely the paved suburb: its lag time is {la} h against {lb} h and its peak discharge is "
           f"{max(qa)} m^3/s against {max(qb)} m^3/s, because impervious surfaces prevent infiltration and send runoff to the stream "
           "faster.")
    return explain_item(
        kind="hydro_compare", topic="floods_hydrographs", ask="explain_urban", points=3, numbers=nums, reference=ref,
        stem=pre + "One watershed is mostly forest and the other is mostly paved suburb. Which watershed is more likely the paved suburb? "
                   "Answer in one or two sentences that quote the lag time and the peak discharge of both watersheds.",
        rubric=(f"Full credit (3): names Watershed A and quotes both lag times ({la} h and {lb} h) and both peaks ({max(qa)} and {max(qb)} m^3/s), "
                "linking the shorter lag and higher peak to impervious cover. Partial (1-2): names A with a qualitative reason or only one of the "
                "two measures. Zero: names B."),
        why=ref)


# =============================================================== flood frequency

def gen_floodfreq(rng):
    n = rng.randrange(18, 26)
    year0 = rng.randrange(1985, 2000)
    grid = rng.sample(range(260, 1600, 40), n)
    flows = [g + rng.randrange(0, 15) for g in grid]
    if not all_distinct(flows, 25):
        raise Refuse("peak flows are not all distinct by 25 m^3/s")
    return {"years": list(range(year0, year0 + n)), "peak_q": flows, "unit_q": "m3/s", "shown": flows + list(range(year0, year0 + n))}


def _rank_of(d, idx):
    order = sorted(d["peak_q"], reverse=True)
    return order.index(d["peak_q"][idx]) + 1


def items_floodfreq(d, rng):
    n = len(d["peak_q"])
    order = sorted(range(n), key=lambda i: -d["peak_q"][i])      # order[0] = largest
    k = rng.choice([2, 3])
    yk = d["years"][order[k - 1]]
    m = rng.choice([4, 5, 6])
    idx = order[m - 1]
    ym = d["years"][idx]
    T = (n + 1) / m
    pre = (f"{FIG} The bars show the highest discharge (m^3/s) recorded in each of {n} consecutive years at one "
           f"gauging station. Rank the annual peaks from largest (m = 1) to smallest (m = {n}). ")
    return run([
        ("kth_year", lambda: mc_item(
            kind="floodfreq", topic="floods_hydrographs", ask="kth_year", rng=rng, points=2, tier="easy",
            stem=pre + f"In which year was the {['', '', 'second', 'third'][k]}-largest annual peak recorded?",
            key_text=str(yk), key_value=yk, sort=lambda t: int(t),
            wrong=[(str(d["years"][order[k - 2]]), "neighbouring rank"), (str(d["years"][order[k]]), "neighbouring rank"),
                   (str(d["years"][order[-1]]), "smallest peak"), (str(d["years"][order[0]]), "largest peak")],
            why=f"Largest flows by year: {[d['years'][i] for i in order[:4]]}.")),
        ("recurrence", lambda: numeric_item(
            kind="floodfreq", topic="floods_hydrographs", ask="recurrence", points=3, tier="medium",
            stem=pre + f"Recurrence interval = (n + 1) / m, where n is the number of years of record. What is the "
                       f"recurrence interval of the flood that occurred in {ym}? Give the number only, in years, "
                       "rounded to 1 decimal place.",
            key=T, d=1, errors=[(n / m, "n / m"), ((n - 1) / m, "(n - 1) / m"), (m / n, "m / n")],
            why=f"{ym} ranks m = {m} of n = {n}: T = {n + 1}/{m} = {fnum(T, 1)} years.")),
        ("exceedance", lambda: numeric_item(
            kind="floodfreq", topic="floods_hydrographs", ask="exceedance", points=3, tier="hard",
            stem=pre + f"What is the chance, in any one year, that a flood at least as large as the {ym} flood "
                       "will occur? Use the recurrence interval (n + 1) / m. Give the number only, as a percentage "
                       "rounded to 1 decimal place.",
            key=100 * m / (n + 1), d=1, errors=[(100 * m / n, "m / n"), (100 / m, "1 / m"), (m / (n + 1), "decimal, not percent")],
            why=f"P = 1/T = {m}/{n + 1} = {fnum(100 * m / (n + 1), 1)} %.")),
    ])


# =============================================================== longitudinal profile

def gen_longprofile(rng):
    for _ in range(300):
        lens = [rng.randrange(6, 41) for _ in range(4)]
        drops = [rng.randrange(8, 130) for _ in range(4)]
        g = [dr / ln for dr, ln in zip(drops, lens)]
        if not all_distinct([round(x, 1) for x in g], 0.4):
            continue
        if max(range(4), key=lambda i: g[i]) == max(range(4), key=lambda i: drops[i]):
            continue
        if max(range(4), key=lambda i: g[i]) == max(range(4), key=lambda i: lens[i]):
            continue
        if not all_distinct(drops, 3) or not all_distinct(lens, 2):
            continue
        # the mean of the four reach gradients must not equal the overall gradient
        if abs(sum(g) / 4 - sum(drops) / sum(lens)) < 0.3:
            continue
        e0 = rng.randrange(600, 1100, 10)
        dist_km, elev = [0], [e0]
        for ln, dr in zip(lens, drops):
            dist_km.append(dist_km[-1] + ln)
            elev.append(elev[-1] - dr)
        return {"stations": list("ABCDE"), "distance_km": dist_km, "elevation_m": elev, "shown": dist_km + elev}
    raise Refuse("no profile with distinct gradients where the steepest reach is not the largest drop")


def items_longprofile(d, rng):
    st, x, z = d["stations"], d["distance_km"], d["elevation_m"]
    reaches = [(f"{st[i]}-{st[i + 1]}", x[i + 1] - x[i], z[i] - z[i + 1]) for i in range(4)]
    g = [r[2] / r[1] for r in reaches]
    steep = max(range(4), key=lambda i: g[i])
    pick = rng.choice([i for i in range(4) if i != steep])
    pre = (f"{FIG} A river's longitudinal profile was surveyed at five stations (A at the source, E at the "
           f"mouth). Gradient = drop in elevation / length of reach, in m/km. ")
    return run([
        ("steepest", lambda: mc_item(
            kind="longprofile", topic="rivers_streams", ask="steepest", rng=rng, points=2, tier="medium",
            stem=pre + "Which reach has the steepest gradient?",
            key_text=f"Reach {reaches[steep][0]}", key_value=reaches[steep][0], sort=lambda t: t,
            wrong=[(f"Reach {reaches[max(range(4), key=lambda i: reaches[i][2])][0]}", "largest elevation drop"),
                   (f"Reach {reaches[max(range(4), key=lambda i: reaches[i][1])][0]}", "longest reach"),
                   (f"Reach {reaches[min(range(4), key=lambda i: g[i])][0]}", "gentlest reach"),
                   ] + [(f"Reach {r[0]}", "other") for r in reaches],
            why="Gradients (m/km): " + ", ".join(f"{r[0]} {fnum(gg, 1)}" for r, gg in zip(reaches, g)) + ".")),
        ("reach_grad", lambda: numeric_item(
            kind="longprofile", topic="rivers_streams", ask="reach_grad", points=3, tier="medium",
            stem=pre + f"What is the gradient of reach {reaches[pick][0]}? Give the number only, in m/km, rounded to 1 decimal place.",
            key=g[pick], d=1, errors=[(reaches[pick][2], "elevation drop only"), (reaches[pick][1] / reaches[pick][2], "inverted")],
            why=f"{reaches[pick][2]} m over {reaches[pick][1]} km = {fnum(g[pick], 1)} m/km.")),
        ("avg_grad", lambda: numeric_item(
            kind="longprofile", topic="rivers_streams", ask="avg_grad", points=3, tier="hard",
            stem=pre + "What is the average gradient from A to E (total drop divided by total length)? Give the "
                       "number only, in m/km, rounded to 1 decimal place.",
            key=(z[0] - z[4]) / (x[4] - x[0]), d=1, errors=[(sum(g) / 4, "mean of the four reach gradients"),
                                                            (z[0] - z[4], "total relief")],
            why=f"{z[0] - z[4]} m over {x[4] - x[0]} km.")),
        ("explain_drop", lambda: _longprofile_explain(reaches, g, pre)),
    ])


def _longprofile_explain(reaches, g, pre):
    steep = max(range(4), key=lambda i: g[i])
    big = max(range(4), key=lambda i: reaches[i][2])
    if big == steep:
        raise Refuse("the steepest reach is also the largest drop")
    a, b = reaches[big], reaches[steep]
    nums = [a[2], a[1], round(g[big], 1), b[2], b[1], round(g[steep], 1)]
    ref = (f"Reach {a[0]} has the largest drop ({a[2]} m) but it is {a[1]} km long, so its gradient is only {fnum(g[big], 1)} m/km; "
           f"reach {b[0]} drops {b[2]} m over {b[1]} km, a gradient of {fnum(g[steep], 1)} m/km, which is steeper. "
           "Gradient is the drop divided by the length of the reach, not the drop alone.")
    return explain_item(
        kind="longprofile", topic="rivers_streams", ask="explain_drop", points=3, numbers=nums, reference=ref,
        stem=pre + f"Reach {a[0]} has the largest drop in elevation of the four reaches, yet it is not the steepest. In one or two sentences "
                   "explain why, quoting the drop, length and gradient of that reach and of the reach that is steepest.",
        rubric=(f"Full credit (3): says gradient = drop / length and quotes reach {a[0]} ({a[2]} m over {a[1]} km = {fnum(g[big], 1)} m/km) "
                f"against the steepest reach {b[0]} ({b[2]} m over {b[1]} km = {fnum(g[steep], 1)} m/km). "
                "Partial (1-2): compares drop and length qualitatively, or quotes only one reach's numbers. "
                "Zero: says only that the steeper reach 'drops faster' without the length argument."),
        why=ref)


# =============================================================== Strahler network

def _grow(k, rng, extra):
    """Nested tuple tree whose Strahler order is k. leaf = ()."""
    if k == 1:
        return ()
    if rng.random() < extra:
        j = rng.randrange(1, k)
        return (_pair(k, rng, extra), _grow(j, rng, extra * 0.5))
    return _pair(k, rng, extra)


def _pair(k, rng, extra):
    return (_grow(k - 1, rng, extra), _grow(k - 1, rng, extra))


def gen_strahler(rng):
    k = rng.choice([3, 3, 4])
    for _ in range(200):
        tree = _grow(k, rng, 0.35 if k == 3 else 0.2)
        parent, children, nid = {}, {}, [0]

        def walk(t, par):
            me = nid[0]
            nid[0] += 1
            parent[me] = par
            children[me] = []
            if par is not None:
                children[par].append(me)
            for c in t:
                walk(c, me)
            return me

        walk(tree, None)
        leaves = [i for i in children if not children[i]]
        if not 9 <= len(leaves) <= 20:
            continue
        # layout: leaves evenly spaced in DFS order; y = -(links to the mouth)
        xs, nxt = {}, [0]

        def place(i):
            if not children[i]:
                xs[i] = nxt[0]
                nxt[0] += 1
            else:
                for c in children[i]:
                    place(c)
                xs[i] = sum(xs[c] for c in children[i]) / len(children[i])

        place(0)
        depth = {0: 0}
        for i in sorted(parent):
            if parent[i] is not None:
                depth[i] = depth[parent[i]] + 1
        orders = _orders_pc(parent, children)
        by_order = {}
        for i in parent:
            by_order.setdefault(orders[i], []).append(i)
        if set(by_order) != set(range(1, k + 1)):
            continue
        if len(by_order[2]) < 2:
            continue
        # three labelled links of three different orders (never the trunk)
        lab_orders = rng.sample([o for o in range(1, k) if by_order.get(o)], 3 if k == 4 else 2)
        labels = {}
        for letter, o in zip("PQR", lab_orders):
            labels[letter] = rng.choice(by_order[o])
        return {"parent": {str(a): b for a, b in parent.items()}, "x": {str(a): xs[a] for a in xs},
                "depth": {str(a): depth[a] for a in depth}, "labels": labels, "trunk": 0, "shown": []}
    raise Refuse("no network of 9-20 sources with every order present")


def _orders_pc(parent, children):
    order = {}

    def go(i):
        if not children[i]:
            order[i] = 1
        else:
            os_ = sorted((go(c) for c in children[i]), reverse=True)
            order[i] = os_[0] + 1 if len(os_) > 1 and os_[0] == os_[1] else os_[0]
        return order[i]

    go(0)
    return order


def strahler_orders(d):
    parent = {int(a): b for a, b in d["parent"].items()}
    children = {i: [] for i in parent}
    for a, b in parent.items():
        if b is not None:
            children[b].append(a)
    return parent, children, _orders_pc(parent, children)


def items_strahler(d, rng):
    parent, children, orders = strahler_orders(d)
    top = orders[d["trunk"]]
    n_by = {o: sum(1 for v in orders.values() if v == o) for o in range(1, top + 1)}
    junctions = sum(1 for c in children.values() if len(c) == 2)
    pre = (f"{FIG} The map shows a stream network drawn from its sources (top) to its mouth (bottom). Use Strahler "
           "stream ordering: a stream with no tributaries is first order; two streams of the same order join to make "
           "one stream of the next higher order; a stream joined by a lower-order stream keeps its order. ")
    label = rng.choice(sorted(d["labels"]))
    lo = orders[d["labels"][label]]
    return run([
        ("trunk", lambda: mc_item(
            kind="strahler", topic="drainage_networks", ask="trunk", rng=rng, points=2, tier="medium",
            stem=pre + "What is the Strahler order of the main stream where it leaves the map at the mouth?",
            key_text=str(top), key_value=top, sort=int,
            wrong=[(str(junctions), "number of junctions"), (str(top + 1), "one too high"), (str(top - 1), "one too low"),
                   (str(n_by[1]), "number of sources"), (str(top + 2), "other")],
            why=f"Orders present: {n_by}.")),
        ("sources", lambda: numeric_item(
            kind="strahler", topic="drainage_networks", ask="sources", points=2, tier="easy",
            stem=pre + "How many first-order streams are in the network? Give the number only.",
            key=n_by[1], d=0, errors=[(sum(n_by.values()), "all stream segments"), (junctions, "junctions")],
            why=f"{n_by[1]} sources.")),
        ("label_order", lambda: mc_item(
            kind="strahler", topic="drainage_networks", ask="label_order", rng=rng, points=2, tier="medium",
            stem=pre + f"What is the Strahler order of the stream segment labelled {label}?",
            key_text=str(lo), key_value=lo, sort=int,
            wrong=[(str(lo + 1), "one too high"), (str(lo - 1) if lo > 1 else str(lo + 2), "one too low"),
                   (str(top), "order of the main stream"), (str(lo + 2), "other")],
            why=(f"Trace tributaries downstream to segment {label}. Start headwaters at order 1, increase the order only "
                 f"where equal-order tributaries meet, and retain the larger order at unequal junctions. Segment {label} is order {lo}."))),
        ("bifurcation", lambda: numeric_item(
            kind="strahler", topic="drainage_networks", ask="bifurcation", points=3, tier="hard",
            stem=pre + "The bifurcation ratio between first- and second-order streams is the number of first-order "
                       "streams divided by the number of second-order streams. Calculate it. Give the number only, "
                       "rounded to 2 decimal places.",
            key=n_by[1] / n_by[2], d=2, errors=[(n_by[2] / n_by[1], "inverted"), (n_by[1] / n_by[2] + 1, "plus one"),
                                                (n_by[2] / n_by.get(3, 1), "second over third")],
            why=f"{n_by[1]} / {n_by[2]}.")),
    ])


# =============================================================== sinuosity

def gen_sinuosity(rng):
    for _ in range(300):
        names = list("ABCDE")
        val = [round(rng.uniform(3.0, 12.0), 1) for _ in names]
        s_target = [rng.uniform(1.0, 2.3) for _ in names]
        chan = [round(v * s, 1) for v, s in zip(val, s_target)]
        sin = [round(c / v, 2) for c, v in zip(chan, val)]
        if any(s < 1.0 for s in sin):
            continue
        if not all_distinct(sin, 0.06) or not all_distinct(chan, 0.4):
            continue
        if any(abs(s - b) < 0.04 for s in sin for b in (1.05, 1.5)):
            continue
        classes = {_cls(s) for s in sin}
        if len(classes) < 3:
            continue
        # the longest channel must not be the most sinuous reach, so length is a real distractor
        if max(range(5), key=lambda i: chan[i]) == max(range(5), key=lambda i: sin[i]):
            continue
        return {"reaches": names, "valley_km": val, "channel_km": chan, "shown": val + chan}
    raise Refuse("no five-reach set with distinct sinuosities away from class boundaries")


def _cls(s):
    return "Straight" if s < 1.05 else "Sinuous" if s < 1.5 else "Meandering"


def items_sinuosity(d, rng):
    names, v, c = d["reaches"], d["valley_km"], d["channel_km"]
    sin = [ci / vi for ci, vi in zip(c, v)]
    hi = max(range(5), key=lambda i: sin[i])
    pick = rng.choice([i for i in range(5) if i != hi and sin[i] > 1.1])
    cl = rng.choice([i for i in range(5)])
    pre = (f"{FIG} Five reaches of one river were measured. Sinuosity = channel length / straight-line valley length. "
           "Straight: less than 1.05. Sinuous: 1.05 to less than 1.5. Meandering: 1.5 or more. ")
    return run([
        ("most_sinuous", lambda: mc_item(
            kind="sinuosity", topic="rivers_streams", ask="most_sinuous", rng=rng, points=2, tier="medium",
            stem=pre + "Which reach is the most sinuous?",
            key_text=f"Reach {names[hi]}", key_value=names[hi], sort=lambda t: t,
            wrong=[(f"Reach {names[max(range(5), key=lambda i: c[i])]}", "longest channel"),
                   (f"Reach {names[max(range(5), key=lambda i: c[i] - v[i])]}", "greatest extra length"),
                   (f"Reach {names[min(range(5), key=lambda i: v[i])]}", "shortest valley"),
                   ] + [(f"Reach {n}", "other") for n in names if n != names[hi]],
            why=", ".join(f"{n} {fnum(s, 2)}" for n, s in zip(names, sin)) + ".")),
        ("sin_value", lambda: numeric_item(
            kind="sinuosity", topic="rivers_streams", ask="sin_value", points=2, tier="easy",
            stem=pre + f"Calculate the sinuosity of reach {names[pick]}. Give the number only, rounded to 2 decimal places.",
            key=sin[pick], d=2, errors=[(v[pick] / c[pick], "inverted"), (c[pick] - v[pick], "difference")],
            why=f"{c[pick]} / {v[pick]}.")),
        ("sin_class", lambda: mc_item(
            kind="sinuosity", topic="rivers_streams", ask="sin_class", rng=rng, points=2, tier="medium",
            stem=pre + f"How should reach {names[cl]} be classified?",
            key_text=_cls(sin[cl]), key_value=_cls(sin[cl]),
            wrong=[(t, "class") for t in ("Straight", "Sinuous", "Meandering", "Braided") if t != _cls(sin[cl])],
            why=f"Sinuosity {fnum(sin[cl], 2)}.", rubric=RULE_IN_STEM)),
    ])


# =============================================================== topographic map

def gen_topo(rng):
    for _ in range(300):
        theta = rng.uniform(0, 360)
        try:
            compass_of(theta, 9)
        except Refuse:
            continue
        g = rng.choice([14, 16, 20, 24, 28, 32, 40])        # m/km along the valley axis
        c = rng.choice([8, 10, 12, 15])                     # m/km^2 valley-wall steepening
        z0 = rng.choice([260, 280, 300, 320])
        interval = 20
        ka, kb = rng.choice([1, 2, 3]), rng.choice([1, 2, 3])
        za, zb = z0 + interval * ka, z0 - interval * kb      # A upstream (higher), B downstream
        cx, cy = 2.5, 2.5
        ux, uy = math.sin(math.radians(theta)), math.cos(math.radians(theta))
        sa, sb = (z0 - za) / g, (z0 - zb) / g
        pa = (round(cx + sa * ux, 2), round(cy + sa * uy, 2))
        pb = (round(cx + sb * ux, 2), round(cy + sb * uy, 2))
        if not all(0.4 <= p <= 4.6 for pt in (pa, pb) for p in pt):
            continue
        if dist(pa, pb) < 1.0:
            continue
        return {"theta_down": round(theta, 2), "g": g, "c": c, "z0": z0, "interval": interval, "A": list(pa), "B": list(pb),
                "zA": za, "zB": zb, "size_km": 5.0, "shown": [za, zb, g, c, z0]}
    raise Refuse("no valley orientation away from compass boundaries")


def items_topo(d, rng):
    flow = compass_of(d["theta_down"], 9)
    dkm = dist(d["A"], d["B"])
    dz = d["zA"] - d["zB"]
    pre = (f"{FIG} The topographic map covers a 5 km by 5 km area; grid lines are 1 km apart. Contour labels and the "
           f"stated contour interval give elevations in metres above sea level. Points A and B lie on the stream channel; the table gives their "
           f"map coordinates in km. ")
    return run([
        ("flow_dir", lambda: mc_item(
            kind="topo", topic="measurement_maps", ask="flow_dir", rng=rng, points=2, tier="medium",
            stem=pre + "In which general direction does the stream flow across the map?",
            key_text=f"Toward the {flow}", key_value=flow,
            wrong=[(f"Toward the {opposite(flow)}", "reversed (flow toward higher elevation)"),
                   (f"Toward the {turned(flow, 2)}", "perpendicular"), (f"Toward the {turned(flow, -2)}", "perpendicular")],
            why=f"A is at {d['zA']} m and B is at {d['zB']} m. The stream runs downhill from A toward B, toward the {flow}.")),
        ("gradient", lambda: numeric_item(
            kind="topo", topic="measurement_maps", ask="gradient", points=3, tier="hard",
            stem=pre + "Find the elevations of A and B from the contour lines and the distance between them from "
                       "the coordinates. What is the average stream gradient between A and B? Give the number only, "
                       "in m/km, rounded to 1 decimal place.",
            key=dz / dkm, d=1, errors=[(dz, "elevation difference only"), (dz / (dkm * 1000), "distance in metres"),
                                       (dkm / dz, "inverted")],
            why=f"Elevation drop = {dz} m; coordinate distance = {fnum(dkm, 4)} km. Divide the drop by the full, unrounded coordinate distance, then round only the final gradient to one decimal place.")),
        ("relief", lambda: numeric_item(
            kind="topo", topic="measurement_maps", ask="relief", points=2, tier="easy",
            stem=pre + "How much lower is B than A? Give the number only, in metres.",
            key=dz, d=0, errors=[(d["interval"], "one contour interval")],
            why=f"{d['zA']} - {d['zB']}.")),
    ])


# =============================================================== stream gauging

def gen_gauging(rng):
    for _ in range(300):
        n = 7
        w = rng.choice([1.5, 2.0, 2.5])
        depth = [round(x, 1) for x in (0.3, 0.7, 1.1, 1.4, 1.2, 0.8, 0.4)]
        depth = [round(max(0.2, v + rng.choice([-0.2, -0.1, 0.0, 0.1, 0.2])), 1) for v in depth]
        vel = [round(rng.uniform(0.15, 1.15), 2) for _ in range(n)]
        q = [w * dd * vv for dd, vv in zip(depth, vel)]
        if not all_distinct([round(x, 2) for x in q], 0.12):
            continue
        area = w * sum(depth)
        qt = sum(q)
        if abs(qt / area - sum(vel) / n) < 0.03:
            continue
        top = max(range(n), key=lambda i: q[i])
        if top == max(range(n), key=lambda i: depth[i]) or top == max(range(n), key=lambda i: vel[i]):
            continue
        return {"width_m": w, "depth_m": depth, "velocity_ms": vel, "shown": depth + vel + [w]}
    raise Refuse("no gauging section with a unique largest sub-section discharge")


def items_gauging(d, rng):
    w, dep, vel = d["width_m"], d["depth_m"], d["velocity_ms"]
    q = [w * a * b for a, b in zip(dep, vel)]
    qt, area = sum(q), w * sum(dep)
    top = max(range(7), key=lambda i: q[i])
    pre = (f"{FIG} A stream was gauged at seven verticals. Each vertical represents a strip {fnum(w, 1)} m wide; the "
           "table gives its depth and mean velocity. The discharge of a strip = width x depth x mean velocity. ")
    return run([
        ("discharge", lambda: numeric_item(
            kind="gauging", topic="measurement_maps", ask="discharge", points=3, tier="hard",
            stem=pre + "What is the total discharge of the stream? Give the number only, in m^3/s, rounded to 1 decimal place.",
            key=qt, d=1, errors=[(area * sum(vel) / 7 * 1.0, "area x unweighted mean velocity"), (area, "area only")],
            why=f"Sum of strip discharges = {fnum(qt, 2)} m^3/s.")),
        ("area", lambda: numeric_item(
            kind="gauging", topic="measurement_maps", ask="area", points=2, tier="easy",
            stem=pre + "What is the cross-sectional area of the stream? Give the number only, in m^2, rounded to 1 decimal place.",
            key=area, d=1, errors=[(sum(dep), "sum of depths only"), (w * max(dep) * 7, "deepest vertical x width")],
            why=f"{fnum(w, 1)} x {fnum(sum(dep), 1)}.")),
        ("mean_v", lambda: numeric_item(
            kind="gauging", topic="measurement_maps", ask="mean_v", points=3, tier="hard",
            stem=pre + "Mean velocity of the whole stream = total discharge / cross-sectional area. What is it? Give "
                       "the number only, in m/s, rounded to 2 decimal places.",
            key=qt / area, d=2, errors=[(sum(vel) / 7, "simple mean of the seven velocities"), (max(vel), "fastest vertical")],
            why=f"{fnum(qt, 2)} / {fnum(area, 2)}.")),
        ("top_strip", lambda: mc_item(
            kind="gauging", topic="measurement_maps", ask="top_strip", rng=rng, points=2, tier="medium",
            stem=pre + "Which vertical carries the largest share of the discharge?",
            key_text=f"Vertical {top + 1}", key_value=top + 1, sort=lambda t: int(t.split()[-1]),
            wrong=[(f"Vertical {max(range(7), key=lambda i: dep[i]) + 1}", "deepest"),
                   (f"Vertical {max(range(7), key=lambda i: vel[i]) + 1}", "fastest"),
                   (f"Vertical {(top + 3) % 7 + 1}", "other"), (f"Vertical {(top + 5) % 7 + 1}", "other")],
            why=f"Strip discharges: {[fnum(x, 2) for x in q]}.")),
    ])


# =============================================================== rating curve

def gen_rating(rng):
    for _ in range(200):
        a = rng.uniform(9, 20)
        h0 = rng.uniform(0.1, 0.4)
        b = rng.uniform(1.6, 2.2)
        stages = [round(x, 1) for x in (0.8, 1.2, 1.6, 2.0, 2.4, 2.8, 3.2)]
        q = [round(a * (h - h0) ** b, 1) for h in stages]
        if all_distinct(q, 1.0):
            return {"stage_m": stages, "q_m3s": q, "shown": stages + q}
    raise Refuse("rating table not strictly increasing")


def items_rating(d, rng):
    h, q = d["stage_m"], d["q_m3s"]
    i, j = rng.choice([(1, 5), (2, 5), (1, 4)])
    flood_q = round((q[4] + q[5]) / 2, -1)
    first = next(k for k in range(len(q)) if q[k] >= flood_q)
    pre = (f"{FIG} The table and graph give the stage-discharge (rating) relationship measured at one gauging station. "
           "Stage is the height of the water surface above a local datum. ")
    return run([
        ("delta_q", lambda: numeric_item(
            kind="rating", topic="measurement_maps", ask="delta_q", points=2, tier="easy",
            stem=pre + f"By how much does discharge increase when stage rises from {fnum(h[i], 1)} m to {fnum(h[j], 1)} m? "
                       "Give the number only, in m^3/s, rounded to 1 decimal place.",
            key=q[j] - q[i], d=1, errors=[(h[j] - h[i], "stage change"), (q[j] / q[i], "ratio")],
            why=f"{q[j]} - {q[i]}.")),
        ("pct", lambda: numeric_item(
            kind="rating", topic="measurement_maps", ask="pct", points=3, tier="hard",
            stem=pre + f"The stage rises from {fnum(h[i], 1)} m to {fnum(h[j], 1)} m. By what percentage does discharge increase? "
                       "Give the number only, rounded to the nearest whole percent.",
            key=100 * (q[j] - q[i]) / q[i], d=0,
            errors=[(100 * (h[j] - h[i]) / h[i], "percent change in stage"), (100 * q[j] / q[i], "percent of, not increase")],
            why=f"({q[j]} - {q[i]}) / {q[i]}.")),
        ("flood_stage", lambda: mc_item(
            kind="rating", topic="measurement_maps", ask="flood_stage", rng=rng, points=2, tier="medium",
            stem=pre + f"Flooding begins when discharge reaches {fnum(flood_q, 0)} m^3/s. What is the lowest stage in the "
                       "table at which discharge is at least that value?",
            key_text=f"{fnum(h[first], 1)} m", key_value=h[first], sort=lambda t: float(t.split()[0]),
            wrong=[(f"{fnum(h[max(first - 1, 0)], 1)} m", "stage just below"), (f"{fnum(h[min(first + 1, 6)], 1)} m", "stage just above"),
                   (f"{fnum(h[min(first + 2, 6)], 1)} m", "two above"), (f"{fnum(h[max(first - 2, 0)], 1)} m", "two below")],
            why=f"First reading with Q >= {fnum(flood_q, 0)} is {q[first]} m^3/s at {h[first]} m.")),
    ])
