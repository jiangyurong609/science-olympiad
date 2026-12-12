"""Figure scenarios, part 2: groundwater, karst, budgets, lakes, wetlands, climate, paleohydrology, quality.

Same contract as `dp_kinds_fig`: `gen_<kind>(rng) -> data`, `items_<kind>(data, rng) -> (items, refusals)`.
"""
from __future__ import annotations

import math

from app.services.dp_core import (
    FIGURE_PHRASE, Refuse, all_distinct, compass_of, dist, explain_item, fnum, mc_item, numeric_item, opposite, set_item,
    turned,
)
from app.services.dp_kinds_fig import RULE_IN_STEM, run

FIG = FIGURE_PHRASE
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


# =============================================================== water-table / potentiometric map

def plane_gradient(wells):
    """(dh/dx, dh/dy) of the plane through three wells (Cramer's rule)."""
    (x1, y1, h1), (x2, y2, h2), (x3, y3, h3) = [(w["x"], w["y"], w["head"]) for w in wells]
    a11, a12, b1 = x2 - x1, y2 - y1, h2 - h1
    a21, a22, b2 = x3 - x1, y3 - y1, h3 - h1
    det = a11 * a22 - a12 * a21
    return (b1 * a22 - a12 * b2) / det, (a11 * b2 - b1 * a21) / det


def gen_potentio(rng):
    for _ in range(500):
        pts = [(rng.randrange(2, 18) * 100, rng.randrange(2, 18) * 100) for _ in range(3)]
        (x1, y1), (x2, y2), (x3, y3) = pts
        area2 = abs((x2 - x1) * (y3 - y1) - (x3 - x1) * (y2 - y1))
        if area2 < 500000 or min(dist(a, b) for a in pts for b in pts if a != b) < 700:
            continue
        bearing = rng.uniform(0, 360)
        grad = rng.choice([4, 5, 6, 8, 10, 12]) / 1000
        gx, gy = -grad * math.sin(math.radians(bearing)), -grad * math.cos(math.radians(bearing))
        h0 = rng.randrange(120, 200)
        wells = [{"name": f"W{i + 1}", "x": x, "y": y, "head": round(h0 + gx * x + gy * y, 1)} for i, (x, y) in enumerate(pts)]
        if not all_distinct([w["head"] for w in wells], 1.0):
            continue
        k = rng.choice([8, 15, 30, 50])
        try:
            fx, fy = plane_gradient(wells)
            compass_of(math.degrees(math.atan2(-fx, -fy)), 9)
        except Refuse:
            continue
        return {"wells": wells, "domain_m": 2000, "K_m_per_day": k, "shown": [w["head"] for w in wells] + [w["x"] for w in wells] + [w["y"] for w in wells]}
    raise Refuse("no well triangle with distinct heads and a flow direction away from compass boundaries")


def items_potentio(d, rng):
    wells = d["wells"]
    gx, gy = plane_gradient(wells)
    flow = compass_of(math.degrees(math.atan2(-gx, -gy)), 9)
    flow_vec = (-gx, -gy)
    hi = max(wells, key=lambda w: w["head"])
    pair = rng.choice([(0, 1), (0, 2), (1, 2)])
    wa, wb = wells[pair[0]], wells[pair[1]]
    dm = dist((wa["x"], wa["y"]), (wb["x"], wb["y"]))
    dh = abs(wa["head"] - wb["head"])
    i_pair = dh / dm
    others = [w for w in wells if w is not hi]

    def angle(w):
        v = (w["x"] - hi["x"], w["y"] - hi["y"])
        dot = v[0] * flow_vec[0] + v[1] * flow_vec[1]
        return math.degrees(math.acos(dot / (math.hypot(*v) * math.hypot(*flow_vec))))

    pre = (f"{FIG} The map shows three monitoring wells in one unconfined aquifer. The number beside each well is the "
           "hydraulic head (water-level elevation in m above sea level); the lines are contours of the water table. "
           "Well coordinates (m) are printed in the table. Assume a homogeneous, isotropic aquifer and water levels measured at the same time. ")

    def downgrad():
        a = sorted(others, key=angle)
        if angle(a[1]) - angle(a[0]) < 15:
            raise Refuse("the two other wells are at nearly the same angle to the flow direction")
        key = a[0]["name"]
        return mc_item(
            kind="potentio", topic="measurement_maps", ask="downgradient", rng=rng, points=2, tier="hard",
            stem=pre + f"A contaminant spill occurs at {hi['name']}, the well with the highest head. Which of the other "
                       "wells lies most nearly along the direction of groundwater flow from the spill?",
            key_text=key, key_value=key, sort=lambda t: t,
            wrong=[(a[1]["name"], "other well"), (hi["name"], "the spill well itself"),
                   ("Neither; groundwater flows along the contours", "flow along contours")],
            why=f"Flow is toward the {flow}; angles from the flow direction: {[(w['name'], round(angle(w))) for w in others]}.")

    return run([
        ("flow_dir", lambda: mc_item(
            kind="potentio", topic="measurement_maps", ask="flow_dir", rng=rng, points=2, tier="medium",
            stem=pre + "In which general direction is the groundwater flowing across the mapped area?",
            key_text=f"Toward the {flow}", key_value=flow,
            wrong=[(f"Toward the {opposite(flow)}", "toward higher head"), (f"Toward the {turned(flow, 2)}", "along the contours"),
                   (f"Toward the {turned(flow, -2)}", "along the contours")],
            why="Groundwater flows from high head to low head, at right angles to the contours.")),
        ("pair_gradient", lambda: numeric_item(
            kind="potentio", topic="measurement_maps", ask="pair_gradient", points=3, tier="hard",
            stem=pre + f"The hydraulic gradient between two wells is the difference in hydraulic head divided by the "
                       f"straight-line distance between them. What is the hydraulic gradient between {wa['name']} and "
                       f"{wb['name']}? Give the number only, in m/km, rounded to 1 decimal place.",
            key=1000 * i_pair, d=1, errors=[(dh, "head difference only"), (i_pair, "m/m instead of m/km"), (dm / dh, "inverted")],
            why=f"{fnum(dh, 1)} m over {fnum(dm / 1000, 3)} km.")),
        ("downgradient", downgrad),
        ("darcy", lambda: numeric_item(
            kind="potentio", topic="measurement_maps", ask="darcy", points=3, tier="hard",
            stem=pre + f"The aquifer's hydraulic conductivity K is {d['K_m_per_day']} m/day. Using the hydraulic gradient "
                       f"between {wa['name']} and {wb['name']} (head difference / straight-line distance), calculate the magnitude of the "
                       "Darcy-flux component along that well-pair line: |q_parallel| = K x |i_parallel|. "
                       "This is not the total flux magnitude, because the line need not follow groundwater flow. "
                       "Give the number only, in m/day, rounded to 2 decimal places.",
            key=d["K_m_per_day"] * i_pair, d=2,
            errors=[(d["K_m_per_day"] * dh, "K x head difference"), (d["K_m_per_day"] * 1000 * i_pair, "gradient in m/km")],
            why=f"Directional component magnitude = {d['K_m_per_day']} x {fnum(i_pair, 4)}; the full head-gradient vector determines total flux.")),
    ])


# =============================================================== aquifer cross-section

def gen_aquifer(rng):
    names = ["W1", "W2", "W3"]
    rng.shuffle(names)
    xs = [500, 1500, 2500]
    land = [190.0, 150.0, 108.0]          # hill on the left, valley on the right (m above sea level)
    roles = ["unconfined", "confined_dry", "confined_flowing"]
    levels = [176.0, 132.0, round(108.0 + rng.choice([4.0, 6.0, 9.0]), 1)]
    wells = [{"name": names[i], "x": xs[i], "role": roles[i], "ground": land[i], "level": levels[i]} for i in range(3)]
    if sum(1 for w in wells if w["level"] > w["ground"]) != 1:
        raise Refuse("the layout must have exactly one flowing well")
    return {"wells": wells, "shown": [w["ground"] for w in wells] + [w["level"] for w in wells]}


def items_aquifer(d, rng):
    wells = d["wells"]
    flowing = next(w for w in wells if w["level"] > w["ground"])
    unconf = next(w for w in wells if w["role"] == "unconfined")
    dry = next(w for w in wells if w["role"] == "confined_dry")
    pre = (f"{FIG} The cross-section shows three wells, W1 to W3; the table gives each well's "
           "ground-surface elevation and the elevation of the water level in the well (m above sea level). ")
    names = sorted(w["name"] for w in wells)
    def explain_flow():
        nums = [flowing["level"], flowing["ground"]]
        ref = (f"{flowing['name']} flows because the water level in the well ({fnum(flowing['level'], 1)} m) is higher than the ground surface "
               f"({fnum(flowing['ground'], 1)} m): the confined water's pressure (hydraulic head) lifts it above the land surface.")
        return explain_item(
            kind="aquifer", topic="groundwater", ask="explain_flow", points=3, numbers=nums, reference=ref,
            stem=pre + "One of the three wells would flow at the ground surface without pumping. Name it and explain why, comparing two numbers from the table.",
            rubric=(f"Full credit (3): names {flowing['name']} and compares its water level ({fnum(flowing['level'], 1)} m) with its ground elevation "
                    f"({fnum(flowing['ground'], 1)} m), saying the head of the confined aquifer is above the land surface. Partial (1-2): names the well "
                    "with 'pressure' but no numbers, or numbers without naming the well. Zero: names another well."),
            why=ref)

    return run([
        ("explain_flow", explain_flow),
        ("flowing", lambda: mc_item(
            kind="aquifer", topic="groundwater", ask="flowing", rng=rng, points=2, tier="medium",
            stem=pre + "Which well would flow at the ground surface without pumping (a flowing artesian well)?",
            key_text=flowing["name"], key_value=flowing["name"], sort=lambda t: t,
            wrong=[(n, "other well") for n in names if n != flowing["name"]] + [("None of the wells", "none")],
            why="Water flows out only where the water level in the well is above the ground.")),
        ("depth_to_water", lambda: numeric_item(
            kind="aquifer", topic="groundwater", ask="depth_to_water", points=2, tier="easy",
            stem=pre + f"What is the depth from the ground surface to the water level in {unconf['name']}? Give the number only, in m, rounded to 1 decimal place.",
            key=unconf["ground"] - unconf["level"], d=1, errors=[(unconf["level"], "water-level elevation"), (unconf["ground"], "ground elevation")],
            why=f"{unconf['ground']} - {unconf['level']}.")),
        ("aquifer_type", lambda: mc_item(
            kind="aquifer", topic="groundwater", ask="aquifer_type", rng=rng, points=2, tier="medium",
            stem=pre + f"Which statement describes the aquifer that {dry['name']} taps?",
            key_text="A confined aquifer: water is under pressure beneath a confining layer, so it rises above the top of the aquifer",
            key_value="confined",
            wrong=[("An unconfined aquifer: the water level in the well is the water table", "water table"),
                   ("A perched aquifer above the regional water table", "perched"),
                   ("A confined aquifer, but water rises only to the top of the aquifer", "no head above top")],
            why="The screen is below the clay confining layer and the water rises above the top of the aquifer.")),
        ("rise_above_ground", lambda: numeric_item(
            kind="aquifer", topic="groundwater", ask="rise_above_ground", points=3, tier="hard",
            stem=pre + f"How high above the ground surface would the water level stand in {flowing['name']} if the well "
                       "were capped and extended upward? Give the number only, in m, rounded to 1 decimal place.",
            key=flowing["level"] - flowing["ground"], d=1, errors=[(flowing["level"], "water-level elevation"), (flowing["ground"] - flowing["level"], "sign reversed")],
            why=f"{flowing['level']} - {flowing['ground']}.")),
    ])


# =============================================================== pumping test / drawdown

def gen_drawdown(rng):
    for _ in range(300):
        swl = rng.choice([84.0, 96.0, 108.0, 120.0])
        sw = rng.uniform(6.0, 11.0)          # drawdown at the pumping well
        rw = 0.15
        R = rng.choice([150, 190, 230])
        r = [10, 25, 60, 120, 250]
        s = []
        for ri in r:
            s.append(0.0 if ri >= R else sw * math.log(R / ri) / math.log(R / rw))
        levels = [round(swl - si, 1) for si in s]
        draw = [round(swl - lv, 1) for lv in levels]
        aff = [x for x in draw if x > 0]
        if len(aff) < 3 or len(aff) > 4 or not all_distinct(aff, 0.3) or min(aff) < 0.4:
            continue
        return {"swl": swl, "r_m": r, "level_m": levels, "shown": levels + [swl] + r}
    raise Refuse("no drawdown profile with 3-4 affected wells and distinct drawdowns")


def items_drawdown(d, rng):
    swl, r, lv = d["swl"], d["r_m"], d["level_m"]
    draw = [round(swl - x, 1) for x in lv]
    names = [f"OW{i + 1}" for i in range(5)]
    aff = [i for i in range(5) if draw[i] > 0]
    k = rng.choice(aff)
    pre = (f"{FIG} A pumping well in an unconfined aquifer was operated until the water levels stabilised. Five "
           f"observation wells (OW1 to OW5) lie at the distances shown. Before pumping, the water level everywhere "
           f"stood at {fnum(swl, 1)} m above sea level; the table gives the water level in each observation well "
           "during pumping. ")
    return run([
        ("drawdown_k", lambda: numeric_item(
            kind="drawdown", topic="groundwater", ask="drawdown_k", points=2, tier="easy",
            stem=pre + f"What is the drawdown in {names[k]}? Give the number only, in m, rounded to 1 decimal place.",
            key=swl - lv[k], d=1, errors=[(lv[k], "water-level elevation"), (swl, "pre-pumping level")],
            why=f"{fnum(swl, 1)} - {fnum(lv[k], 1)}.")),
        ("outside_cone", lambda: set_item(
            kind="drawdown", topic="groundwater", ask="outside_cone", points=3, tier="medium",
            stem=pre + "Which observation wells lie outside the cone of depression (no drawdown)? List their names, "
                       "for example: OW2, OW3.",
            labels=[names[i] for i in range(5) if draw[i] == 0], universe=names,
            why="No drawdown = water level equal to the pre-pumping level.")),
        ("ratio", lambda: numeric_item(
            kind="drawdown", topic="groundwater", ask="ratio", points=3, tier="hard",
            stem=pre + "Divide the drawdown in OW1 by the drawdown in the most distant observation well that is "
                       "affected by pumping. Give the number only, rounded to 1 decimal place.",
            key=draw[0] / draw[max(aff)], d=1, errors=[(draw[max(aff)] / draw[0], "inverted"), (draw[0] - draw[max(aff)], "difference")],
            why=f"{draw[0]} / {draw[max(aff)]}.")),
    ])


# =============================================================== karst cross-section

KARST_FEATURES = {
    "sinking_stream": "A sinking (disappearing) stream, where surface water enters the limestone",
    "sinkhole": "A sinkhole (closed depression) formed by dissolution or collapse",
    "conduit": "A cave passage (conduit) carrying water below the water table",
    "spring": "A karst spring, where groundwater emerges at the surface",
    "water_table": "The water table, the top of the zone of saturation",
    "shale": "An insoluble shale layer that forces water to the surface",
}
KARST_ORDER = list(KARST_FEATURES)


def gen_karst_section(rng):
    letters = list("ABCDEF")
    rng.shuffle(letters)
    return {"letter_of": dict(zip(KARST_ORDER, letters)), "shown": []}


def items_karst_section(d, rng):
    lo = d["letter_of"]
    inv = {v: k for k, v in lo.items()}
    pre = f"{FIG} The block diagram is a cross-section through a limestone landscape with six features labelled A to F. "
    pick = rng.sample([k for k in KARST_ORDER if k != "water_table"], 3)
    tries = []
    for f in pick:
        letter = lo[f]
        tries.append((f"id_{f}", lambda f=f, letter=letter: mc_item(
            kind="karst_section", topic="karst", ask=f"id_{f}", rng=rng, points=2, tier="medium",
            stem=pre + f"What feature is marked by the letter {letter}?",
            key_text=KARST_FEATURES[f], key_value=f,
            wrong=[(KARST_FEATURES[g], "other feature") for g in KARST_ORDER if g != f],
            why=f"Letter {letter} marks the {f.replace('_', ' ')}.")))
    return run(tries)


# =============================================================== dye tracing

def gen_karst_dye(rng):
    for _ in range(400):
        sinks = {f"S{i + 1}": (round(rng.uniform(0.5, 5.5), 1), round(rng.uniform(0.5, 5.5), 1)) for i in range(3)}
        springs = {f"R{i + 1}": (round(rng.uniform(0.5, 5.5), 1), round(rng.uniform(0.5, 5.5), 1)) for i in range(3)}
        perm = rng.sample(list(springs), 3)
        traces = []
        for (sn, sp), rn in zip(sinks.items(), perm):
            dm = dist(sp, springs[rn]) * 1000
            if dm < 900:
                break
            v = rng.choice([45, 70, 110, 160, 220, 300])
            hours = round(dm / v)
            traces.append({"sink": sn, "spring": rn, "hours": hours})
        else:
            vel = [dist(sinks[t["sink"]], springs[t["spring"]]) * 1000 / t["hours"] for t in traces]
            if all_distinct([round(x) for x in vel], 15) and all(t["hours"] >= 4 for t in traces):
                return {"sinks": {k: list(v) for k, v in sinks.items()}, "springs": {k: list(v) for k, v in springs.items()},
                        "traces": traces, "shown": [c for p in list(sinks.values()) + list(springs.values()) for c in p] + [t["hours"] for t in traces]}
    raise Refuse("no dye-trace layout with distinct apparent velocities")


def items_karst_dye(d, rng):
    sinks, springs, tr = d["sinks"], d["springs"], d["traces"]
    vel = {t["sink"]: dist(sinks[t["sink"]], springs[t["spring"]]) * 1000 / t["hours"] for t in tr}
    dkm = {t["sink"]: dist(sinks[t["sink"]], springs[t["spring"]]) for t in tr}
    hrs = {t["sink"]: t["hours"] for t in tr}
    fast = max(vel, key=vel.get)
    pick = rng.choice([s for s in vel if s != fast])
    pre = (f"{FIG} Fluorescent dye was poured into three sinking streams (S1 to S3) and detected at the first arrival "
           "in one of three springs (R1 to R3). The map gives the coordinates of each site in km and the table gives "
           "the spring where the dye appeared and the travel time. Treat each flow path as the straight line between sink and spring. ")
    return run([
        ("velocity", lambda: numeric_item(
            kind="karst_dye", topic="karst", ask="velocity", points=3, tier="hard",
            stem=pre + f"What is the apparent flow velocity for the dye released at {pick}? Give the number only, in m/h, rounded to the nearest whole number.",
            key=vel[pick], d=0, errors=[(dkm[pick] * 1000 / hrs[pick] / 60, "m/min"), (dkm[pick] / hrs[pick], "km/h"), (dkm[pick] * hrs[pick] * 1000, "multiplied")],
            why=f"{fnum(dkm[pick], 3)} km / {hrs[pick]} h.")),
        ("fastest", lambda: mc_item(
            kind="karst_dye", topic="karst", ask="fastest", rng=rng, points=2, tier="medium",
            stem=pre + "Which trace shows the highest apparent flow velocity?",
            key_text=f"The trace from {fast}", key_value=fast, sort=lambda t: t,
            wrong=[(f"The trace from {max(vel, key=lambda s: dkm[s])}", "longest path"),
                   (f"The trace from {min(vel, key=lambda s: hrs[s])}", "shortest travel time")] +
                  [(f"The trace from {s}", "other") for s in vel if s != fast] +
                  [("All three traces have the same velocity", "tie"), ("It cannot be told without the spring discharge", "unknown")],
            why=", ".join(f"{s} {fnum(v, 0)} m/h" for s, v in vel.items()) + ".")),
        ("km_day", lambda: numeric_item(
            kind="karst_dye", topic="karst", ask="km_day", points=3, tier="hard",
            stem=pre + f"Express the apparent velocity of the {pick} trace in km per day. Give the number only, rounded to 1 decimal place.",
            key=vel[pick] * 24 / 1000, d=1, errors=[(vel[pick] / 24, "divided by 24"), (vel[pick] / 1000, "per hour"), (vel[pick] * 24, "m/day")],
            why=f"{fnum(vel[pick], 1)} m/h x 24 / 1000.")),
    ])


# =============================================================== water budget

def gen_budget(rng):
    for _ in range(400):
        p = [rng.randrange(700, 1400, 10) for _ in range(5)]
        et = [rng.randrange(420, 760, 10) for _ in range(5)]
        ds = rng.sample(range(-140, 160, 10), 5)
        q = [pi - ei - si for pi, ei, si in zip(p, et, ds)]
        if min(q) < 60 or not all_distinct(ds, 15) or not all_distinct(p, 20) or not all_distinct(et, 20):
            continue
        low_p = min(range(5), key=lambda i: p[i])
        hi_et = max(range(5), key=lambda i: et[i])
        low_q = min(range(5), key=lambda i: q[i])
        worst = min(range(5), key=lambda i: ds[i])
        if worst in (low_p, hi_et, low_q) or ds[worst] > -20:
            continue
        area = rng.choice([120, 180, 240, 350])
        return {"years": list(range(1, 6)), "p_mm": p, "et_mm": et, "q_mm": q, "area_km2": area, "shown": p + et + q + [area]}
    raise Refuse("no five-year budget with a unique, non-obvious worst storage loss")


def items_budget(d, rng):
    p, et, q, area = d["p_mm"], d["et_mm"], d["q_mm"], d["area_km2"]
    ds = [pi - ei - qi for pi, ei, qi in zip(p, et, q)]
    worst = min(range(5), key=lambda i: ds[i])
    gains = [i for i in range(5) if ds[i] > 0]
    others = [i for i in range(5) if i != worst]
    k = rng.choice(others)
    pre = (f"{FIG} The table gives the annual water budget of a closed watershed of {area} km^2 for five water years. "
           "All values are depths of water over the watershed in mm. Change in storage: dS = P - ET - Q (P precipitation, "
           "ET evapotranspiration, Q stream outflow). ")

    def explain():
        if not gains:
            raise Refuse("no water year with a gain in storage")
        g = rng.choice([i for i in gains if i != k] or gains)
        nums = [p[g], et[g], q[g], ds[g]]
        ref = (f"Storage rose in water year {g + 1} because precipitation ({p[g]} mm) exceeded evapotranspiration plus outflow "
               f"({et[g]} + {q[g]} = {et[g] + q[g]} mm); dS = P - ET - Q = {ds[g]} mm, a gain.")
        return explain_item(
            kind="budget", topic="hydrologic_cycle", ask="explain_gain", points=3, numbers=nums, reference=ref,
            stem=pre + f"Water in storage (soil, groundwater, snow) increased during water year {g + 1}. Explain why, using the values for that year.",
            rubric=(f"Full credit (3): states dS = P - ET - Q and quotes P = {p[g]}, ET = {et[g]} and Q = {q[g]} mm to show P is larger than ET + Q "
                    f"(dS = +{ds[g]} mm). Partial (1-2): says inputs exceeded outputs without the numbers, or quotes numbers without the balance. Zero: says storage fell."),
            why=ref)

    return run([
        ("ds", lambda: numeric_item(
            kind="budget", topic="hydrologic_cycle", ask="ds", points=2, tier="easy",
            stem=pre + f"What was the size of the change in storage in water year {k + 1}, whether a gain or a loss? Give the number only, a positive number, in mm.",
            key=abs(ds[k]), d=0, errors=[(abs(p[k] - et[k]), "P - ET"), (abs(p[k] - et[k] + q[k]), "Q added")],
            why=f"|{p[k]} - {et[k]} - {q[k]}| = {abs(ds[k])} mm.")),
        ("worst", lambda: mc_item(
            kind="budget", topic="hydrologic_cycle", ask="worst", rng=rng, points=2, tier="medium",
            stem=pre + "In which water year did the watershed lose the most water from storage?",
            key_text=f"Water year {worst + 1}", key_value=worst + 1, sort=lambda t: int(t.split()[-1]),
            wrong=[(f"Water year {min(range(5), key=lambda i: p[i]) + 1}", "driest year"),
                   (f"Water year {max(range(5), key=lambda i: et[i]) + 1}", "highest ET"),
                   (f"Water year {min(range(5), key=lambda i: q[i]) + 1}", "lowest runoff"),
                   (f"Water year {max(range(5), key=lambda i: ds[i]) + 1}", "greatest gain")] +
                  [(f"Water year {i + 1}", "other") for i in range(5)],
            why=f"dS by year: {ds}.")),
        ("runoff_ratio", lambda: numeric_item(
            kind="budget", topic="hydrologic_cycle", ask="runoff_ratio", points=2, tier="medium",
            stem=pre + f"What percentage of the precipitation in water year {k + 1} left as stream outflow (Q / P x 100)? "
                       "Give the number only, rounded to the nearest whole percent.",
            key=100 * q[k] / p[k], d=0, errors=[(100 * q[k] / et[k], "Q / ET"), (100 * et[k] / p[k], "ET / P")],
            why=f"{q[k]} / {p[k]}.")),
        ("volume", lambda: numeric_item(
            kind="budget", topic="hydrologic_cycle", ask="volume", points=4, tier="hard",
            stem=pre + "In one water year the watershed lost more water from storage than in any other. Convert that largest loss to a volume over the "
                       "whole watershed (1 mm over 1 km^2 = 1000 m^3). Give the number only, as a positive number of thousands of m^3, rounded to the nearest whole number.",
            key=-ds[worst] * area, d=0, errors=[(-ds[worst] * area / 1000, "million m^3"), (-ds[worst] * area * 1000, "m^3 not thousands")],
            why=f"{-ds[worst]} mm x {area} km^2 x 1000 m^3 = {-ds[worst] * area * 1000} m^3.")),
        ("explain_gain", explain),
    ])


# =============================================================== lake stratification

def gen_lakestrat(rng):
    for _ in range(400):
        depths = list(range(0, 21, 2))
        ts = rng.uniform(22.0, 27.0)
        e = rng.choice([4, 6, 8])            # top of the thermocline
        drop = rng.uniform(8.0, 12.0)
        split = rng.choice([(0.62, 0.38), (0.4, 0.6), (0.7, 0.3)])
        temps = []
        for z in depths:
            if z <= e:
                t = ts - 0.1 * (z / 2)
            elif z == e + 2:
                t = ts - 0.1 * (e / 2) - drop * split[0]
            elif z == e + 4:
                t = ts - 0.1 * (e / 2) - drop
            else:
                t = ts - 0.1 * (e / 2) - drop - 0.12 * ((z - e - 4) / 2)
            temps.append(round(t, 1))
        winter = [round(0.8 + 3.0 * (z / 20.0) ** 0.7, 1) for z in depths]
        diffs = [temps[i] - temps[i + 1] for i in range(10)]
        order = sorted(diffs, reverse=True)
        if order[0] < 2.0 or order[0] - order[1] < 0.5:
            continue
        if not all(winter[i] < winter[i + 1] for i in range(10)):
            continue
        return {"depth_m": depths, "temp_july_c": temps, "temp_january_c": winter, "shown": temps + winter}
    raise Refuse("no profile with a unique steepest 2-m layer of at least 1 C per m")


def items_lakestrat(d, rng):
    z, tj = d["depth_m"], d["temp_july_c"]
    diffs = [tj[i] - tj[i + 1] for i in range(len(z) - 1)]
    k = max(range(len(diffs)), key=lambda i: diffs[i])
    pre = (f"{FIG} Temperature was measured every 2 m of depth in a deep temperate lake in July and again in January "
           "(the lake was ice-covered in January). The thermocline is the layer in which temperature changes fastest with depth. ")
    lab = lambda i: f"{z[i]} to {z[i + 1]} m"
    return run([
        ("thermo_layer", lambda: mc_item(
            kind="lakestrat", topic="lakes", ask="thermo_layer", rng=rng, points=2, tier="medium",
            stem=pre + "Between which depths is the July thermocline (the steepest 2-m layer)?",
            key_text=lab(k), key_value=lab(k), sort=lambda t: int(t.split()[0]),
            wrong=[(lab(k - 1), "layer above") if k > 0 else (lab(k + 2), "other"), (lab(k + 1), "layer below"), (lab(min(k + 3, 9)), "deep layer"),
                   (lab(0), "surface layer"), (lab(9), "bottom layer")],
            why=f"Largest drop, {fnum(diffs[k], 1)} C, over {lab(k)}.")),
        ("thermo_grad", lambda: numeric_item(
            kind="lakestrat", topic="lakes", ask="thermo_grad", points=3, tier="hard",
            stem=pre + "What is the temperature gradient in the July thermocline? Give the number only, in degrees C per metre, rounded to 1 decimal place.",
            key=diffs[k] / 2, d=1, errors=[(diffs[k], "per 2 m, not per m"), (tj[0] - tj[-1] and (tj[0] - tj[-1]) / 20, "whole-lake average")],
            why=f"{fnum(diffs[k], 1)} C over 2 m.")),
        ("epi_thick", lambda: numeric_item(
            kind="lakestrat", topic="lakes", ask="epi_thick", points=2, tier="medium",
            stem=pre + "The epilimnion extends from the surface down to the top of the thermocline. How thick is the July epilimnion? Give the number only, in metres.",
            key=z[k], d=0, errors=[(z[k + 1], "bottom of thermocline"), (20, "whole lake")],
            why=f"Top of the thermocline is at {z[k]} m.")),
        ("explain_inverse", lambda: _lake_explain(d, pre)),
        ("inverse", lambda: mc_item(
            kind="lakestrat", topic="lakes", ask="inverse", rng=rng, points=2, tier="medium",
            stem=pre + "In which month is the lake inversely stratified (colder water over warmer water)?",
            key_text="January", key_value="January",
            wrong=[("July", "season swapped"), ("Both months", "both"), ("Neither month", "neither")],
            why="In January the surface water is near 1 C and the bottom water is near 4 C, the densest.")),
    ])


def _lake_explain(d, pre):
    tj, tw, z = d["temp_july_c"], d["temp_january_c"], d["depth_m"]
    nums = [tw[0], tw[-1], tj[0], tj[-1]]
    ref = (f"In January the surface water is colder ({fnum(tw[0], 1)} C) than the water at {z[-1]} m ({fnum(tw[-1], 1)} C), so colder, less dense "
           f"water lies over warmer, denser water (water is densest near 4 C); in July it is the other way ({fnum(tj[0], 1)} C at the surface, "
           f"{fnum(tj[-1], 1)} C at the bottom).")
    return explain_item(
        kind="lakestrat", topic="lakes", ask="explain_inverse", points=3, numbers=nums, reference=ref,
        stem=pre + "One of the two profiles shows inverse stratification. Which month is it, and why is it called inverse? Quote the surface and bottom temperatures of both months.",
        rubric=(f"Full credit (3): names January and quotes the January surface ({fnum(tw[0], 1)} C) and bottom ({fnum(tw[-1], 1)} C) temperatures, with the July surface "
                f"({fnum(tj[0], 1)} C) and bottom ({fnum(tj[-1], 1)} C), explaining that colder water is on top. Partial (1-2): names January with the idea but "
                "without the numbers. Zero: names July."),
        why=ref)


# =============================================================== wetland hydroperiod

def _wet_class(vals):
    n = sum(1 for v in vals if v > 0)
    return "Permanently flooded" if n == 12 else "Seasonally flooded" if n >= 3 else "Saturated, with little or no standing water"


def _wet_explain(d, pre, rule):
    x = d["site_x_cm"]
    flooded = [d["months"][i] for i in range(12) if x[i] > 0]
    cx = _wet_class(x)
    ref = (f"Site X has standing water (a level above 0) in {len(flooded)} months ({', '.join(flooded)}), which is between 3 and 11, so it is "
           f"{cx.lower()}." if cx == "Seasonally flooded" else
           f"Site X has standing water in {len(flooded)} months ({', '.join(flooded)}), so it is {cx.lower()}.")
    return explain_item(
        kind="wetland", topic="wetlands", ask="explain_hydroperiod", points=3, numbers=[len(flooded)], reference=ref,
        stem=pre + rule + "How should Site X be classified? Name the class and give the number of months with standing water that justifies it.",
        rubric=(f"Full credit (3): names the class '{cx}' and states {len(flooded)} months with a positive water level ({', '.join(flooded)}). "
                "Partial (1-2): correct class without the count, or the count without the class. Zero: wrong class."),
        why=ref)


def gen_wetland(rng):
    for _ in range(400):
        peak = rng.randrange(1, 12)
        x = []
        amp = rng.randrange(35, 70)
        for m in range(12):
            ph = math.cos(2 * math.pi * ((m - peak) / 12.0))
            x.append(int(round(-12 + amp * ph * 0.9 + rng.randrange(-4, 5))))
        y = [int(round(-30 - 14 * math.cos(2 * math.pi * ((m - rng.randrange(1, 12)) / 12.0)) + rng.randrange(-4, 5))) for m in range(12)]
        y = [min(v, -2) for v in y]
        nx = sum(1 for v in x if v > 0)
        if not 4 <= nx <= 9 or any(v == 0 for v in x):
            continue
        if sorted(x)[-1] == sorted(x)[-2]:
            continue
        rx, ry = max(x) - min(x), max(y) - min(y)
        if rx == ry or abs(rx - ry) < 5:
            continue
        if _wet_class(x) == _wet_class(y):
            continue
        return {"months": MONTHS, "site_x_cm": x, "site_y_cm": y, "shown": x + y}
    raise Refuse("no pair of wetland records with a unique peak and different hydroperiod classes")


def items_wetland(d, rng):
    x, y = d["site_x_cm"], d["site_y_cm"]
    pre = (f"{FIG} Monthly mean water level was recorded at two wetland sites, X and Y. Water level is measured from the soil "
           "surface: positive values mean standing water above the soil surface, negative values mean the water table is below it. ")
    nx = sum(1 for v in x if v > 0)
    rx, ry = max(x) - min(x), max(y) - min(y)
    ans_range = "Site X" if rx > ry else "Site Y"
    cx, cy = _wet_class(x), _wet_class(y)
    rule = ("Hydroperiod classes: permanently flooded = standing water in all 12 months; seasonally flooded = standing water in 3 to 11 months; "
            "otherwise saturated, with little or no standing water. ")
    classes = ["Permanently flooded", "Seasonally flooded", "Saturated, with little or no standing water"]
    return run([
        ("months_flooded", lambda: numeric_item(
            kind="wetland", topic="wetlands", ask="months_flooded", points=2, tier="easy",
            stem=pre + "In how many months did Site X have standing water? Give the number only.",
            key=nx, d=0, errors=[(sum(1 for v in y if v > 0), "Site Y"), (12 - nx, "months without")],
            why=f"{nx} months with a positive level.")),
        ("peak_month", lambda: mc_item(
            kind="wetland", topic="wetlands", ask="peak_month", rng=rng, points=2, tier="easy",
            stem=pre + "In which month was the water level highest at Site X?",
            key_text=MONTHS[x.index(max(x))], key_value=MONTHS[x.index(max(x))],
            wrong=[(MONTHS[(x.index(max(x)) + s) % 12], "neighbouring month") for s in (1, -1, 6, 2, -2)],
            why=f"Highest at {MONTHS[x.index(max(x))]} ({max(x)} cm).")),
        ("class_y", lambda: mc_item(
            kind="wetland", topic="wetlands", ask="class_y", rng=rng, points=2, tier="medium",
            stem=pre + rule + "How should Site Y be classified?",
            key_text=cy, key_value=cy, wrong=[(c, "class") for c in classes if c != cy] + [("Open water (lake)", "lake")],
            why="Count the months with a positive level.", rubric=RULE_IN_STEM)),
        ("explain_hydroperiod", lambda: _wet_explain(d, pre, rule)),
        ("larger_range", lambda: mc_item(
            kind="wetland", topic="wetlands", ask="larger_range", rng=rng, points=2, tier="medium",
            stem=pre + "Which site has the larger seasonal range in water level (highest month minus lowest month)?",
            key_text=ans_range, key_value=ans_range,
            wrong=[("Site Y" if ans_range == "Site X" else "Site X", "reversed"), ("They have the same range", "tie"),
                   ("Cannot be determined from monthly means", "unknown")],
            why=f"Range X = {rx} cm, range Y = {ry} cm.")),
    ])


# =============================================================== climatic controls (orographic)

AI_CLASSES = [(0.20, "Arid"), (0.50, "Semi-arid"), (0.65, "Dry sub-humid"), (99.0, "Humid")]


def _ai_class(v):
    return next(name for top, name in AI_CLASSES if v < top)


def gen_climate(rng):
    for _ in range(400):
        names = [f"S{i + 1}" for i in range(6)]
        x_km = [0, 35, 70, 95, 130, 220]
        elev = [60, 650, 1900, 1000, 520, 450]
        p = [round(v * rng.uniform(0.9, 1.1), -1) for v in (620, 1250, 2300, 820, 380, 230)]
        pet = [round(v * rng.uniform(0.9, 1.1), -1) for v in (900, 780, 520, 760, 1000, 1150)]
        p = [int(v) for v in p]
        pet = [int(v) for v in pet]
        ai = [a / b for a, b in zip(p, pet)]
        if not all_distinct(p, 30):
            continue
        if any(abs(a - b) < 0.03 for a in ai for b in (0.20, 0.50, 0.65)):
            continue
        if len({_ai_class(a) for a in ai}) < 4:
            continue
        crest = max(range(6), key=lambda i: p[i])
        if crest != 2:
            continue
        return {"names": names, "x_km": x_km, "elev_m": elev, "p_mm": p, "pet_mm": pet, "wind_from": "west", "shown": p + pet + elev}
    raise Refuse("no transect with four aridity classes away from the class boundaries")


def items_climate(d, rng):
    p, pet, nm, el = d["p_mm"], d["pet_mm"], d["names"], d["elev_m"]
    ai = [a / b for a, b in zip(p, pet)]
    shadow = min(range(3, 6), key=lambda i: p[i])
    k = rng.choice([0, 1, 3, 4, 5])
    pre = (f"{FIG} Six weather stations lie on a west-to-east line across a mountain range. Prevailing winds blow from the west. "
           "The table gives each station's elevation, mean annual precipitation (P) and potential evapotranspiration (PET). ")
    rule = ("Aridity index AI = P / PET. Arid: AI below 0.20. Semi-arid: 0.20 to below 0.50. Dry sub-humid: 0.50 to below 0.65. Humid: 0.65 or more. ")
    return run([
        ("shadow", lambda: mc_item(
            kind="climate", topic="climatic_controls", ask="shadow", rng=rng, points=2, tier="medium",
            stem=pre + "Which station lies deepest in the rain shadow (the driest station downwind of the crest)?",
            key_text=nm[shadow], key_value=nm[shadow], sort=lambda t: t,
            wrong=[(nm[0], "windward coast"), (nm[2], "crest"), (nm[3], "just leeward of the crest"), (nm[1], "windward slope")],
            why=f"Leeward stations: P = {[p[i] for i in (3, 4, 5)]}.")),
        ("ratio", lambda: numeric_item(
            kind="climate", topic="climatic_controls", ask="ratio", points=3, tier="medium",
            stem=pre + "How many times more precipitation does the wettest station receive than the driest station? Give the number only, rounded to 1 decimal place.",
            key=max(p) / min(p), d=1, errors=[(min(p) / max(p), "inverted"), (max(p) - min(p), "difference")],
            why=f"{max(p)} / {min(p)}.")),
        ("ai_class", lambda: mc_item(
            kind="climate", topic="climatic_controls", ask="ai_class", rng=rng, points=2, tier="hard",
            stem=pre + rule + f"Using the table, how should the climate at station {nm[k]} be classified?",
            key_text=_ai_class(ai[k]), key_value=_ai_class(ai[k]),
            wrong=[(n, "class") for _, n in AI_CLASSES if n != _ai_class(ai[k])] + [("Hyper-arid", "extra class")],
            why=f"AI = {p[k]} / {pet[k]} = {fnum(ai[k], 2)}.", rubric=RULE_IN_STEM)),
        ("ai_value", lambda: numeric_item(
            kind="climate", topic="climatic_controls", ask="ai_value", points=2, tier="medium",
            stem=pre + rule + f"Calculate the aridity index at station {nm[k]}. Give the number only, rounded to 2 decimal places.",
            key=ai[k], d=2, errors=[(pet[k] / p[k], "inverted"), (p[k] - pet[k], "difference")],
            why=f"{p[k]} / {pet[k]}.")),
    ])


# =============================================================== sedimentary structures

STRUCTS = {"ripples": "Asymmetric ripple marks", "mudcracks": "Mud cracks", "graded": "Graded bedding"}


def gen_sedstruct(rng):
    letters = list("ABC")
    rng.shuffle(letters)
    return {"panel_of": dict(zip(STRUCTS, letters)), "lee_side": rng.choice(["east", "west"]), "shown": []}


def items_sedstruct(d, rng):
    po, lee = d["panel_of"], d["lee_side"]
    pre = (f"{FIG} The sketches A, B and C show three sedimentary structures preserved in ancient rock. Panel sketches with a "
           "side view have west on the left and east on the right. ")
    other = "west" if lee == "east" else "east"
    return run([
        ("dried", lambda: mc_item(
            kind="sedstruct", topic="paleohydrology", ask="dried", rng=rng, points=2, tier="medium",
            stem=pre + "Which panel shows a structure formed when a muddy surface dried out in air?",
            key_text=f"Panel {po['mudcracks']}", key_value=po["mudcracks"], sort=lambda t: t,
            wrong=[(f"Panel {po['ripples']}", "ripples"), (f"Panel {po['graded']}", "graded bed"), ("None of the panels", "none")],
            why="Polygonal cracks form as wet mud shrinks while drying.")),
        ("waning", lambda: mc_item(
            kind="sedstruct", topic="paleohydrology", ask="waning", rng=rng, points=2, tier="medium",
            stem=pre + "Which panel records a single current that slowed down as the sediment settled, so that coarse grains were deposited before fine grains?",
            key_text=f"Panel {po['graded']}", key_value=po["graded"], sort=lambda t: t,
            wrong=[(f"Panel {po['ripples']}", "ripples"), (f"Panel {po['mudcracks']}", "mudcracks"), ("None of the panels", "none")],
            why="Graded bedding: coarse at the base, fine at the top.")),
        ("ripple_dir", lambda: mc_item(
            kind="sedstruct", topic="paleohydrology", ask="ripple_dir", rng=rng, points=3, tier="hard",
            stem=pre + f"In panel {po['ripples']}, the water that formed the ripples was flowing toward which direction? (Asymmetric ripples migrate downcurrent: the gentle side faces upstream and the steep side faces downstream.)",
            key_text=f"Toward the {lee}", key_value=lee,
            wrong=[(f"Toward the {other}", "reversed"), ("Toward the north", "perpendicular"), ("Toward the south", "perpendicular")],
            why=f"The steep (lee) face points {lee}.")),
    ])


# =============================================================== paleocurrent rose

def gen_crossrose(rng):
    for _ in range(500):
        mean = rng.uniform(0, 360)
        az = sorted(int(round((mean + rng.gauss(0, 24)) % 360)) for _ in range(12))
        rad = [math.radians(a) for a in az]
        C, S = sum(math.cos(r) for r in rad) / 12, sum(math.sin(r) for r in rad) / 12
        R = math.hypot(C, S)
        if R < 0.88:
            continue
        mb = math.degrees(math.atan2(S, C)) % 360
        try:
            compass_of(mb, 7)
        except Refuse:
            continue
        arith = sum(az) / 12
        try:
            if compass_of(arith, 3) == compass_of(mb, 7):
                continue            # the arithmetic mean must be a real distractor, i.e. different
        except Refuse:
            pass
        return {"azimuths_deg": az, "shown": az}
    raise Refuse("no scatter of foreset readings that is tight enough and has a distinct arithmetic mean")


def items_crossrose(d, rng):
    az = d["azimuths_deg"]
    C = sum(math.cos(math.radians(a)) for a in az) / 12
    S = sum(math.sin(math.radians(a)) for a in az) / 12
    mb = math.degrees(math.atan2(S, C)) % 360
    flow = compass_of(mb, 7)
    arith = sum(az) / 12
    ne = sum(1 for a in az if 0 <= a < 90)
    pre = (f"{FIG} Twelve cross-bed foreset dip directions (degrees clockwise from north) were measured in one ancient river "
           "sandstone and plotted on a rose diagram. Foresets dip in the direction the current flowed. ")
    wrong = []
    try:
        wrong.append((f"Toward the {compass_of(arith, 0)}", "arithmetic mean of the azimuths"))
    except Refuse:
        pass
    wrong += [(f"Toward the {opposite(flow)}", "reversed"), (f"Toward the {turned(flow, 2)}", "perpendicular"), (f"Toward the {turned(flow, -2)}", "perpendicular")]
    return run([
        ("mean_dir", lambda: mc_item(
            kind="crossrose", topic="paleohydrology", ask="mean_dir", rng=rng, points=3, tier="hard",
            stem=pre + "In what general direction did the river flow? Take the average direction of the twelve readings (note that readings near 0 and 360 degrees are close together).",
            key_text=f"Toward the {flow}", key_value=flow, wrong=wrong,
            why=f"Vector-mean azimuth {fnum(mb, 0)} degrees.")),
        ("ne_count", lambda: numeric_item(
            kind="crossrose", topic="paleohydrology", ask="ne_count", points=2, tier="easy",
            stem=pre + "How many of the twelve readings fall in the northeast quadrant (0 to less than 90 degrees)? Give the number only.",
            key=ne, d=0, errors=[(12 - ne, "outside the quadrant")], why=f"{ne} readings.")),
    ])


# =============================================================== paleoflood stratigraphy

def gen_paleoflood(rng):
    for _ in range(300):
        n = rng.randrange(6, 11)
        thick = rng.sample(range(6, 60), n)
        oldest = rng.randrange(1800, 4200, 50)
        young = rng.randrange(100, 700, 50)
        if oldest - young < 1200:
            continue
        if not all_distinct(thick, 2):
            continue
        return {"n_beds": n, "thickness_cm": thick, "age_base_bp": oldest, "age_top_bp": young, "shown": thick + [oldest, young]}
    raise Refuse("paleoflood column not drawable")


def items_paleoflood(d, rng):
    n, th, a0, a1 = d["n_beds"], d["thickness_cm"], d["age_base_bp"], d["age_top_bp"]
    thick = max(range(n), key=lambda i: th[i])
    pre = (f"{FIG} A trench in a river terrace exposes a stack of flood-deposited sand beds (light) separated by dark, "
           f"organic-rich soils that formed between floods. Beds are numbered from the top (youngest, bed 1). Charcoal at the base "
           f"of the lowest bed dates to {a0} years before present and charcoal at the top of the highest bed to {a1} years before present. ")
    return run([
        ("count", lambda: numeric_item(
            kind="paleoflood", topic="paleohydrology", ask="count", points=2, tier="easy",
            stem=pre + "How many flood deposits are preserved in the column? Give the number only.",
            key=n, d=0, errors=[(n - 1, "soils counted"), (n + 1, "soils counted")], why=f"{n} sand beds.")),
        ("recurrence", lambda: numeric_item(
            kind="paleoflood", topic="paleohydrology", ask="recurrence", points=3, tier="hard",
            stem=pre + "Estimate the average time between floods: the age difference between the two dated horizons divided by the number of flood deposits minus one. Give the number only, in years, rounded to the nearest whole year.",
            key=(a0 - a1) / (n - 1), d=0, errors=[((a0 - a1) / n, "divided by the number of beds"), (a0 / n, "oldest age only")],
            why=f"({a0} - {a1}) / ({n} - 1).")),
        ("thickest", lambda: mc_item(
            kind="paleoflood", topic="paleohydrology", ask="thickest", rng=rng, points=2, tier="medium",
            stem=pre + "Which preserved flood bed is thickest? Thickness alone does not establish which flood had the greatest peak discharge.",
            key_text=f"Bed {thick + 1}", key_value=thick + 1, sort=lambda t: int(t.split()[-1]),
            wrong=[(f"Bed {i + 1}", "other") for i in sorted(range(n), key=lambda i: -th[i])[1:5]],
            why=f"Thickness (cm) by bed: {th}.")),
    ])


# =============================================================== dissolved-oxygen sag

def gen_wq_do(rng):
    for _ in range(500):
        csat = rng.choice([8.6, 9.0, 9.4])
        dmax = rng.uniform(4.2, 6.0)
        xc = rng.choice([20, 30, 40])
        km = [-10, 0, 10, 20, 30, 40, 50, 60, 70, 80]
        do = []
        for x in km:
            dd = 0.4 + (dmax * (x / xc) * math.exp(1 - x / xc) if x > 0 else 0.0)
            do.append(round(csat - dd, 1))
        low = [i for i, v in enumerate(do) if v < 5.0]
        if not 2 <= len(low) <= 4:
            continue
        if sorted(do)[0] == sorted(do)[1]:
            continue
        if any(abs(v - 5.0) < 0.15 for v in do):
            continue
        return {"km": km, "do_mgl": do, "csat": csat, "standard": 5.0, "shown": do + [csat]}
    raise Refuse("no oxygen-sag profile with 2-4 stations below the standard and a unique minimum")


def items_wq_do(d, rng):
    km, do, csat = d["km"], d["do_mgl"], d["csat"]
    names = [f"S{i + 1}" for i in range(len(km))]
    low = min(range(len(do)), key=lambda i: do[i])
    viol = [names[i] for i in range(len(do)) if do[i] < d["standard"]]
    pre = (f"{FIG} A wastewater plant discharges organic waste into a river at kilometre 0. Dissolved oxygen (DO) was measured at ten "
           f"stations; negative distances are upstream of the outfall. At this water temperature, DO saturation is {fnum(csat, 1)} mg/L. ")
    return run([
        ("min_station", lambda: mc_item(
            kind="wq_do", topic="water_quality", ask="min_station", rng=rng, points=2, tier="medium",
            stem=pre + "At which distance from the outfall is the dissolved oxygen lowest?",
            key_text=f"{km[low]} km", key_value=km[low], sort=lambda t: int(t.split()[0]),
            wrong=[("0 km", "at the outfall"), (f"{km[min(low + 2, 9)]} km", "downstream"), (f"{km[max(low - 2, 0)]} km", "upstream"), ("-10 km", "upstream control")],
            why=f"Minimum {fnum(do[low], 1)} mg/L at {km[low]} km.")),
        ("deficit", lambda: numeric_item(
            kind="wq_do", topic="water_quality", ask="deficit", points=2, tier="medium",
            stem=pre + "The oxygen deficit is saturation minus measured DO. What is the largest deficit? Give the number only, in mg/L, rounded to 1 decimal place.",
            key=csat - do[low], d=1, errors=[(do[low], "minimum DO"), (do[low] - csat, "sign reversed")],
            why=f"{fnum(csat, 1)} - {fnum(do[low], 1)}.")),
        ("violations", lambda: set_item(
            kind="wq_do", topic="water_quality", ask="violations", points=3, tier="medium",
            stem=pre + f"A river standard says DO must stay at or above {fnum(d['standard'], 1)} mg/L to support fish such as trout. Which stations violate the standard? List their names, for example: S2, S3.",
            labels=viol, universe=names, why=f"DO below {d['standard']}: {viol}.")),
    ])
