"""Quality gates for the ORIGINAL Dynamic Planet (Earth's Fresh Waters) hydrology practice tests.

These read only committed files (the spec, the figure PNGs): no network, no model, no matplotlib.
The key oracle re-derives every computed key from the raw scenario data with its own code, which
shares nothing with `dp_kinds_*` except the data (plain loops, `Fraction`, `cmath`, its own compass
and Strahler algorithm), so a bug in a generator cannot confirm itself.
"""
import cmath
import json
import math
import re
import struct
import subprocess
from fractions import Fraction
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "data" / "review" / "dp-generated-hydrology" / "tests.json"
MEDIA = ROOT / "app" / "static" / "media" / "dynamic-planet-2027-original"
NUM = re.compile(r"(?<![\w^.])-?\d+(?:\.\d+)?(?![\w^])")


@pytest.fixture(scope="module")
def spec():
    return json.loads(SPEC.read_text())


def all_tests(spec):
    return spec["tests"]


def scen_of(test):
    return {s["scenario"]: s for s in test["scenarios"]}


# ----------------------------------------------------------------------------- independent oracle

NAMES8 = ["north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"]


def compass8(bearing):
    return NAMES8[int(round((bearing % 360) / 45.0)) % 8]


def argmax(seq):
    best = 0
    for i, v in enumerate(seq):
        if v > seq[best]:
            best = i
    return best


def argmin(seq):
    return argmax([-v for v in seq])


def strahler_iterative(parent):
    """Orders by processing nodes from the deepest up; no recursion, unlike the generator."""
    parent = {int(k): v for k, v in parent.items()}
    kids = {}
    for n, p in parent.items():
        kids.setdefault(p, []).append(n)
    depth = {}
    for n in parent:
        k, steps = n, 0
        while parent[k] is not None:
            k = parent[k]
            steps += 1
        depth[n] = steps
    order = {}
    for n in sorted(parent, key=lambda x: -depth[x]):
        ch = kids.get(n, [])
        if not ch:
            order[n] = 1
        else:
            vals = sorted((order[c] for c in ch), reverse=True)
            order[n] = vals[0] + 1 if vals.count(vals[0]) >= 2 else vals[0]
    return order, kids


def plane(wells):
    """Gradient (dh/dx, dh/dy) by exact Gaussian elimination in Fractions."""
    rows = [[Fraction(w["x"]), Fraction(w["y"]), Fraction(1), Fraction(str(w["head"]))] for w in wells]
    for c in range(3):
        piv = next(r for r in range(c, 3) if rows[r][c] != 0)
        rows[c], rows[piv] = rows[piv], rows[c]
        rows[c] = [v / rows[c][c] for v in rows[c]]
        for r in range(3):
            if r != c:
                rows[r] = [a - rows[r][c] * b for a, b in zip(rows[r], rows[c])]
    return float(rows[0][3]), float(rows[1][3])


def p_from_stem(rx, stem, group=1):
    m = re.search(rx, stem)
    assert m, (rx, stem)
    return m.group(group)


def oracle(kind, ask, d, stem, item):
    """Expected key (the item's `key_value`) from raw data."""
    if kind == "hydro":
        q, rain, b = d["q"], d["rain_mm"], d["baseflow"]
        return {"peak": lambda: max(q), "lag": lambda: argmax(q) - argmax(rain),
                "volume": lambda: sum((v - b) * 3600 for v in q) / 1000.0}[ask]()
    if kind == "hydro_compare":
        qa, qb, rain = d["q_a"], d["q_b"], d["rain_mm"]
        la, lb = argmax(qa) - argmax(rain), argmax(qb) - argmax(rain)
        if ask == "shorter_lag":
            return "Watershed A" if la < lb else "Watershed B"
        if ask == "peak_ratio":
            hi, lo = max(max(qa), max(qb)), min(max(qa), max(qb))
            return hi / lo
        if ask == "impervious":
            return "A" if (la < lb and max(qa) > max(qb)) else "B"
    if kind == "floodfreq":
        q, years, n = d["peak_q"], d["years"], len(d["peak_q"])
        if ask == "kth_year":
            k = 2 if "second" in stem else 3
            return next(y for y, v in zip(years, q) if sum(1 for w in q if w > v) == k - 1)
        y = int(p_from_stem(r"(?:in|the) (\d{4})", stem))
        m = 1 + sum(1 for w in q if w > q[years.index(y)])
        return float(Fraction(n + 1, m)) if ask == "recurrence" else float(Fraction(100 * m, n + 1))
    if kind == "longprofile":
        x, z, st = d["distance_km"], d["elevation_m"], d["stations"]
        g = [(z[i] - z[i + 1]) / (x[i + 1] - x[i]) for i in range(4)]
        if ask == "steepest":
            return f"{st[argmax(g)]}-{st[argmax(g) + 1]}"
        if ask == "reach_grad":
            r = p_from_stem(r"reach ([A-E]-[A-E])\?", stem)
            return g[st.index(r[0])]
        return (z[0] - z[4]) / (x[4] - x[0])
    if kind == "strahler":
        order, kids = strahler_iterative(d["parent"])
        leaves = [n for n in order if n not in kids]
        if ask == "trunk":
            return order[d["trunk"]]
        if ask == "sources":
            return len(leaves)
        if ask == "label_order":
            return order[d["labels"][p_from_stem(r"labelled ([PQR])\?", stem)]]
        n1 = sum(1 for v in order.values() if v == 1)
        n2 = sum(1 for v in order.values() if v == 2)
        return n1 / n2
    if kind == "sinuosity":
        nm, v, c = d["reaches"], d["valley_km"], d["channel_km"]
        s = [Fraction(str(ci)) / Fraction(str(vi)) for ci, vi in zip(c, v)]
        if ask == "most_sinuous":
            return nm[argmax([float(x) for x in s])]
        r = p_from_stem(r"reach ([A-E])[ .?]", stem)
        val = s[nm.index(r)]
        if ask == "sin_value":
            return float(val)
        return "Straight" if val < Fraction(105, 100) else ("Sinuous" if val < Fraction(3, 2) else "Meandering")
    if kind == "topo":
        dz = d["zA"] - d["zB"]
        if ask == "flow_dir":
            return compass8(d["theta_down"])
        if ask == "relief":
            return dz
        return dz / math.hypot(d["A"][0] - d["B"][0], d["A"][1] - d["B"][1])
    if kind == "gauging":
        w, dep, vel = d["width_m"], d["depth_m"], d["velocity_ms"]
        q = sum(w * a * b for a, b in zip(dep, vel))
        area = w * sum(dep)
        if ask == "discharge":
            return q
        if ask == "area":
            return area
        if ask == "mean_v":
            return q / area
        return 1 + argmax([w * a * b for a, b in zip(dep, vel)])
    if kind == "rating":
        h, q = d["stage_m"], d["q_m3s"]
        if ask == "flood_stage":
            thr = float(p_from_stem(r"reaches (\d+) m\^3/s", stem))
            return next(hh for hh, qq in zip(h, q) if qq >= thr)
        a, b = (float(x) for x in re.search(r"from ([\d.]+) m to ([\d.]+) m", stem).groups())
        qa, qb = q[h.index(a)], q[h.index(b)]
        return qb - qa if ask == "delta_q" else 100 * (qb - qa) / qa
    if kind == "potentio":
        wells = {w["name"]: w for w in d["wells"]}
        gx, gy = plane(d["wells"])
        if ask == "flow_dir":
            return compass8(math.degrees(math.atan2(-gx, -gy)))
        if ask == "downgradient":
            top = max(wells.values(), key=lambda w: w["head"])
            fx, fy = -gx, -gy
            best, best_cos = None, -2
            for w in wells.values():
                if w is top:
                    continue
                vx, vy = w["x"] - top["x"], w["y"] - top["y"]
                cos = (vx * fx + vy * fy) / (math.hypot(vx, vy) * math.hypot(fx, fy))
                if cos > best_cos:
                    best, best_cos = w["name"], cos
            return best
        a, b = re.search(r"between (W\d) and (W\d)", stem).groups()
        dh = abs(wells[a]["head"] - wells[b]["head"])
        dist = math.hypot(wells[a]["x"] - wells[b]["x"], wells[a]["y"] - wells[b]["y"])
        return 1000 * dh / dist if ask == "pair_gradient" else d["K_m_per_day"] * dh / dist
    if kind == "aquifer":
        wells = {w["name"]: w for w in d["wells"]}
        if ask == "flowing":
            return [w["name"] for w in d["wells"] if w["level"] > w["ground"]][0]
        if ask == "aquifer_type":
            return "confined"
        nm = p_from_stem(r"in (W\d)[ ?.]", stem)
        w = wells[nm]
        return w["ground"] - w["level"] if ask == "depth_to_water" else w["level"] - w["ground"]
    if kind == "drawdown":
        swl, lv = d["swl"], d["level_m"]
        draw = [swl - x for x in lv]
        if ask == "drawdown_k":
            return draw[int(p_from_stem(r"in OW(\d)\?", stem)) - 1]
        if ask == "outside_cone":
            return sorted(f"OW{i + 1}" for i, x in enumerate(draw) if abs(x) < 1e-9)
        far = max(i for i, x in enumerate(draw) if x > 1e-9)
        return draw[0] / draw[far]
    if kind == "karst_section":
        inv = {v: k for k, v in d["letter_of"].items()}
        return inv[p_from_stem(r"letter ([A-F])\?", stem)]
    if kind == "karst_dye":
        pos_s, pos_r = d["sinks"], d["springs"]
        tr = {t["sink"]: t for t in d["traces"]}
        v = {s: 1000 * math.hypot(pos_s[s][0] - pos_r[t["spring"]][0], pos_s[s][1] - pos_r[t["spring"]][1]) / t["hours"] for s, t in tr.items()}
        if ask == "fastest":
            return max(v, key=v.get)
        s = p_from_stem(r"(S\d)", stem.split("What is")[-1].split("Express")[-1])
        return v[s] if ask == "velocity" else v[s] * 24 / 1000
    if kind == "budget":
        p, et, q, area = d["p_mm"], d["et_mm"], d["q_mm"], d["area_km2"]
        ds = [a - b - c for a, b, c in zip(p, et, q)]
        if ask == "worst":
            return argmin(ds) + 1
        if ask == "volume":
            return -ds[argmin(ds)] * area
        y = int(p_from_stem(r"water year (\d)", stem)) - 1
        return abs(ds[y]) if ask == "ds" else 100 * q[y] / p[y]
    if kind == "lakestrat":
        z, t = d["depth_m"], d["temp_july_c"]
        drops = [round(t[i] - t[i + 1], 6) for i in range(len(z) - 1)]
        k = argmax(drops)
        return {"thermo_layer": lambda: f"{z[k]} to {z[k + 1]} m", "thermo_grad": lambda: drops[k] / 2,
                "epi_thick": lambda: z[k], "inverse": lambda: "January"}[ask]()
    if kind == "wetland":
        x, y = d["site_x_cm"], d["site_y_cm"]
        if ask == "months_flooded":
            return sum(1 for v in x if v > 0)
        if ask == "peak_month":
            return d["months"][argmax(x)]
        if ask == "larger_range":
            return "Site X" if (max(x) - min(x)) > (max(y) - min(y)) else "Site Y"
        n = sum(1 for v in y if v > 0)
        return "Permanently flooded" if n == 12 else "Seasonally flooded" if n >= 3 else "Saturated, with little or no standing water"
    if kind == "climate":
        nm, p, pet = d["names"], d["p_mm"], d["pet_mm"]
        if ask == "shadow":
            return min(nm[3:], key=lambda s: p[nm.index(s)])
        if ask == "ratio":
            return max(p) / min(p)
        s = nm.index(p_from_stem(r"station (S\d)", stem))
        ai = p[s] / pet[s]
        if ask == "ai_value":
            return ai
        return "Arid" if ai < 0.2 else "Semi-arid" if ai < 0.5 else "Dry sub-humid" if ai < 0.65 else "Humid"
    if kind == "sedstruct":
        po = d["panel_of"]
        return {"dried": po["mudcracks"], "waning": po["graded"], "ripple_dir": d["lee_side"]}[ask]
    if kind == "crossrose":
        az = d["azimuths_deg"]
        if ask == "ne_count":
            return sum(1 for a in az if 0 <= a < 90)
        z = sum(complex(math.sin(math.radians(a)), math.cos(math.radians(a))) for a in az)
        return compass8(math.degrees(math.atan2(z.real, z.imag)))
    if kind == "paleoflood":
        n, th = d["n_beds"], d["thickness_cm"]
        if ask == "count":
            return len(th)
        if ask == "thickest":
            return 1 + argmax(th)
        return float(Fraction(d["age_base_bp"] - d["age_top_bp"], n - 1))
    if kind == "wq_do":
        km, do, cs = d["km"], d["do_mgl"], d["csat"]
        if ask == "min_station":
            return km[argmin(do)]
        if ask == "deficit":
            return cs - min(do)
        return sorted(f"S{i + 1}" for i, v in enumerate(do) if v < d["standard"])
    raise AssertionError((kind, ask))


def f1(x):
    return f"{x:.1f}"


def oracle_explain(kind, ask, d, stem):
    """Strings the reference answer AND the rubric must both quote, derived from the raw data."""
    if kind == "longprofile":
        x, z, st = d["distance_km"], d["elevation_m"], d["stations"]
        drop = [z[i] - z[i + 1] for i in range(4)]
        ln = [x[i + 1] - x[i] for i in range(4)]
        g = [drop[i] / ln[i] for i in range(4)]
        big, steep = argmax(drop), argmax(g)
        assert big != steep
        return [f"Reach {st[big]}-{st[big + 1]}", str(drop[big]), str(ln[big]), f1(g[big]), f"{st[steep]}-{st[steep + 1]}", str(drop[steep]), str(ln[steep]), f1(g[steep])]
    if kind == "hydro_compare":
        qa, qb, rain = d["q_a"], d["q_b"], d["rain_mm"]
        la, lb = argmax(qa) - argmax(rain), argmax(qb) - argmax(rain)
        assert la < lb and max(qa) > max(qb)
        return ["Watershed A", str(la), str(lb), str(max(qa)), str(max(qb))]
    if kind == "budget":
        y = int(p_from_stem(r"during water year (\d)", stem)) - 1
        ds = d["p_mm"][y] - d["et_mm"][y] - d["q_mm"][y]
        assert ds > 0
        return [str(d["p_mm"][y]), str(d["et_mm"][y]), str(d["q_mm"][y]), str(ds)]
    if kind == "lakestrat":
        return [f1(d["temp_january_c"][0]), f1(d["temp_january_c"][-1]), f1(d["temp_july_c"][0]), f1(d["temp_july_c"][-1]), "January"]
    if kind == "wetland":
        n = sum(1 for v in d["site_x_cm"] if v > 0)
        cls = "Permanently flooded" if n == 12 else "Seasonally flooded" if n >= 3 else "Saturated"
        return [str(n)] + [m for m, v in zip(d["months"], d["site_x_cm"]) if v > 0] + [cls.lower().split(",")[0]]
    if kind == "aquifer":
        w = [w for w in d["wells"] if w["level"] > w["ground"]][0]
        return [w["name"], f1(w["level"]), f1(w["ground"])]
    raise AssertionError((kind, ask))


def oracle_calc(t, p):
    if t == "porosity":
        return 100 * p["v_void_cm3"] / p["v_total_cm3"]
    if t == "darcy_flow":
        return p["K_m_day"] * p["dH_m"] * p["A_m2"] / p["L_m"]
    if t == "seepage":
        return p["K_m_day"] * p["i"] / p["n"]
    if t == "float_gauging":
        return p["coef"] * p["distance_m"] / p["time_s"] * p["width_m"] * p["depth_m"]
    if t == "manning":
        r = (p["width_m"] * p["depth_m"]) / (p["width_m"] + 2 * p["depth_m"])
        return r ** (2.0 / 3.0) * math.sqrt(p["slope"]) / p["n"]
    if t == "residence":
        return p["volume_km3"] / p["outflow_km3_yr"]
    if t == "rational":
        return p["C"] * p["i_mm_h"] * p["A_km2"] / 3.6
    if t == "drainage_density":
        return p["stream_length_km"] / p["area_km2"]
    if t == "lake_budget":
        return abs(1000 * (p["inflow_Mm3"] - p["outflow_Mm3"]) / p["area_km2"] + p["precip_mm"] - p["evap_mm"])
    if t == "head_gradient":
        return 1000 * (p["h_up_m"] - p["h_down_m"]) / p["distance_m"]
    if t == "risk_years":
        return 100 * (1 - (1 - 1.0 / p["T_years"]) ** p["n_years"])
    if t == "infiltration":
        return p["rain_mm"] - p["capacity_mm_h"] * p["hours"]
    if t == "depletion":
        return p["area_km2"] * p["drop_m"] * p["specific_yield"]
    raise AssertionError(t)


def mentions(text, val):
    t = str(text).lower()
    if isinstance(val, float):
        return f"{val:g}" in t or f"{val:.1f}" in t
    return str(val).lower() in t


def close(a, b, tol):
    return abs(float(a) - float(b)) <= tol + 1e-9


# ----------------------------------------------------------------------------- the keys

def test_every_computed_key_is_rederived_from_the_raw_data_by_an_independent_path(spec):
    checked = {"figure": 0, "calc": 0}
    for t in all_tests(spec):
        scen = scen_of(t)
        for it in t["items"]:
            if it["kind"] == "concept":
                continue
            if it["kind"] == "calc":
                expected = oracle_calc(it["spec"]["template"], it["spec"]["params"])
                checked["calc"] += 1
            elif it.get("explain"):
                expected = oracle_explain(it["kind"], it["ask"], scen[it["scenario"]]["data"], it["stem"])
                checked["figure"] += 1
            else:
                d = scen[it["scenario"]]["data"]
                expected = oracle(it["kind"], it["ask"], d, it["stem"], it)
                checked["figure"] += 1
            where = (t["test_id"], it["kind"], it["ask"])
            if it.get("explain"):
                for needle in expected:
                    assert needle.lower() in it["answer"].lower(), (where, needle, "reference")
                    assert needle.lower() in it["rubric"].lower(), (where, needle, "rubric")
                continue
            if it["question_type"] == "numeric":
                dec = it["decimals"]
                assert round(float(expected), dec) == pytest.approx(it["answer"], abs=1e-9), where
                assert it["answer"] > 0, (where, "numeric keys are positive: iPhone decimal keypads have no minus sign")
                want_tol = max(0.5 * 10 ** (-dec), 0.01 * it["answer"] if it["points"] >= 3 else 0.0)
                assert it["tolerance"] == pytest.approx(want_tol, abs=1e-6), where
                assert close(expected, it["answer"], it["tolerance"]), where
            elif it["question_type"] == "single_choice":
                right = it["choices"][it["correct_index"]]
                if it["kind"] == "calc":
                    dec = 0
                    exp_txt = str(expected)
                    # calc MC keys are printed as number + unit; compare numerically
                    num = float(NUM.findall(right)[0])
                    assert num == pytest.approx(round(float(expected), len(right.split(".")[1].split()[0]) if "." in right else 0), abs=1e-9), where
                elif it["kind"] == "karst_section":
                    assert it["key_value"] == expected, where
                    assert right.lower().startswith({"sinking_stream": "a sinking", "sinkhole": "a sinkhole", "conduit": "a cave passage",
                                                     "spring": "a karst spring", "water_table": "the water table",
                                                     "shale": "an insoluble shale"}[expected]), where
                elif it["ask"] == "aquifer_type":
                    assert it["key_value"] == expected and right.startswith("A confined aquifer: water is under pressure"), where
                elif it["ask"] == "impervious":
                    assert right == f"Watershed {expected}", where
                elif isinstance(expected, str) and it["kind"] in ("potentio", "topo", "crossrose", "sedstruct", "climate", "wetland", "hydro_compare", "sinuosity", "longprofile"):
                    assert mentions(right, expected) and str(it["key_value"]).lower() == str(expected).lower(), where
                else:
                    assert mentions(right, expected), (where, right, expected)
                    assert str(it["key_value"]) == str(expected) or close(it["key_value"], expected, 1e-9), where
            elif it.get("response_format") == "written_identification":
                assert it["key_value"] == expected, where
                assert str(expected) in it["accepted"] or mentions(it["answer"], expected), where
            else:      # select-all short answer
                assert it["key_value"] == expected, where
                assert it["answer"] == ", ".join(expected), where
                for e in (", ".join(reversed(expected)), " ".join(expected)):
                    assert e in it["accepted"], where
    assert checked["figure"] >= 80 and checked["calc"] >= 30, checked


def test_concept_items_are_curated_bank_entries_with_one_key(spec):
    from app.services.dp_kinds_calc import CONCEPTS
    bank = {c[0]: c for c in CONCEPTS}
    seen = []
    for t in all_tests(spec):
        for it in t["items"]:
            if it["kind"] != "concept":
                continue
            row = bank[it["spec"]["concept_id"]]
            assert it["key_value"] == row[4]
            if it["question_type"] == "single_choice":
                assert it["choices"][it["correct_index"]] == row[4]
                assert sorted(c for i, c in enumerate(it["choices"]) if i != it["correct_index"]) == sorted(row[5])
            else:
                from app.services.dp_written_responses import PROMPTS, REFERENCES
                assert it["stem"] == PROMPTS[it["ask"]][0]
                assert it["answer"] == REFERENCES.get(it["ask"], row[4])
                assert it["science_source"].startswith("https://")
            seen.append(it["ask"])
    assert len(seen) == len(set(seen)), "a concept item is reused across tests"


def test_choices_are_four_distinct_with_exactly_one_correct_and_errors_stay_outside_tolerance(spec):
    for t in all_tests(spec):
        for it in t["items"]:
            where = (t["test_id"], it["position"], it["ask"])
            assert it["points"] > 0 and it["rubric"].strip() and it["explanation"].strip(), where
            if it["question_type"] == "single_choice":
                ch = it["choices"]
                assert len(ch) == 4 and len({c.strip().lower() for c in ch}) == 4, where
                assert 0 <= it["correct_index"] < 4 and ch.count(ch[it["correct_index"]]) == 1, where
            elif it["question_type"] == "numeric":
                for val, why in it["error_values"]:
                    assert abs(float(val) - it["answer"]) > it["tolerance"], (where, why)
            else:
                assert it["accepted"] and it["answer"] in it["accepted"], where


# ----------------------------------------------------------------------------- no ties, no degeneracy

def test_ranked_quantities_have_no_ties_at_the_precision_the_figure_prints(spec):
    for t in all_tests(spec):
        for sc in t["scenarios"]:
            d, k = sc["data"], sc["kind"]
            where = (t["test_id"], k)
            if k == "hydro":
                assert sorted(d["q"])[-1] > sorted(d["q"])[-2] and sorted(d["rain_mm"])[-1] > sorted(d["rain_mm"])[-2], where
            elif k == "hydro_compare":
                assert d["q_a"].count(max(d["q_a"])) == 1 and d["q_b"].count(max(d["q_b"])) == 1 and max(d["q_a"]) != max(d["q_b"]), where
                assert d["q_a"].index(max(d["q_a"])) != d["q_b"].index(max(d["q_b"])), where
            elif k == "floodfreq":
                assert len(set(d["peak_q"])) == len(d["peak_q"]), where
            elif k == "longprofile":
                g = [round((d["elevation_m"][i] - d["elevation_m"][i + 1]) / (d["distance_km"][i + 1] - d["distance_km"][i]), 1) for i in range(4)]
                assert len(set(g)) == 4, (where, "equal gradients")
                drops = [d["elevation_m"][i] - d["elevation_m"][i + 1] for i in range(4)]
                assert argmax(g) != argmax(drops), (where, "steepest reach must not also be the biggest drop")
            elif k == "sinuosity":
                s = [round(c / v, 2) for c, v in zip(d["channel_km"], d["valley_km"])]
                assert len(set(s)) == 5, (where, "tied sinuosity")
                assert all(x >= 1.0 for x in s) and all(abs(x - b) >= 0.04 for x in s for b in (1.05, 1.5)), where
            elif k == "gauging":
                q = sorted(round(w * a * b, 2) for w, a, b in zip([d["width_m"]] * 7, d["depth_m"], d["velocity_ms"]))
                assert q[-1] > q[-2], where
            elif k == "rating":
                assert all(b > a for a, b in zip(d["q_m3s"], d["q_m3s"][1:])), where
            elif k == "potentio":
                assert len({w["head"] for w in d["wells"]}) == 3, where
                (x1, y1), (x2, y2), (x3, y3) = [(w["x"], w["y"]) for w in d["wells"]]
                assert abs((x2 - x1) * (y3 - y1) - (x3 - x1) * (y2 - y1)) > 0, (where, "collinear wells")
            elif k == "aquifer":
                assert sum(1 for w in d["wells"] if w["level"] > w["ground"]) == 1, where
                assert all(w["level"] != w["ground"] for w in d["wells"]), where
            elif k == "drawdown":
                draw = [round(d["swl"] - x, 1) for x in d["level_m"]]
                pos = [x for x in draw if x > 0]
                assert len(pos) == len(set(pos)) and len(pos) >= 3, where
            elif k == "karst_dye":
                v = sorted(round(1000 * math.hypot(d["sinks"][t_["sink"]][0] - d["springs"][t_["spring"]][0],
                                                   d["sinks"][t_["sink"]][1] - d["springs"][t_["spring"]][1]) / t_["hours"]) for t_ in d["traces"])
                assert len(set(v)) == 3 and len({t_["spring"] for t_ in d["traces"]}) == 3, where
            elif k == "budget":
                ds = [a - b - c for a, b, c in zip(d["p_mm"], d["et_mm"], d["q_mm"])]
                assert len(set(ds)) == 5 and sorted(ds)[0] < sorted(ds)[1], where
            elif k == "lakestrat":
                drops = sorted((d["temp_july_c"][i] - d["temp_july_c"][i + 1] for i in range(10)), reverse=True)
                assert drops[0] - drops[1] >= 0.5 and drops[0] >= 2.0, where
            elif k == "wetland":
                assert sorted(d["site_x_cm"])[-1] > sorted(d["site_x_cm"])[-2] and 0 not in d["site_x_cm"], where
            elif k == "climate":
                assert len(set(d["p_mm"])) == 6, where
                assert all(abs(p / e - b) >= 0.03 for p, e in zip(d["p_mm"], d["pet_mm"]) for b in (0.2, 0.5, 0.65)), where
            elif k == "paleoflood":
                assert len(set(d["thickness_cm"])) == len(d["thickness_cm"]), where
            elif k == "wq_do":
                assert sorted(d["do_mgl"])[0] < sorted(d["do_mgl"])[1], where
                assert all(abs(v - d["standard"]) >= 0.15 for v in d["do_mgl"]), where
            elif k == "strahler":
                order, kids = strahler_iterative(d["parent"])
                assert set(order.values()) == set(range(1, max(order.values()) + 1)), where
                assert len({order[n] for n in d["labels"].values()}) == len(d["labels"]), where


def test_refusals_are_logged_in_the_spec(spec):
    total = sum(len(t["refusals"]) for t in all_tests(spec))
    assert total > 0
    for t in all_tests(spec):
        for r in t["refusals"]:
            assert r["reason"].strip() and r["scenario"]


# ----------------------------------------------------------------------------- figures are needed

def test_figure_items_need_their_figure_and_stems_do_not_print_the_key_or_the_data(spec):
    from app.services.scoring import is_figure_missing, references_figure
    for t in all_tests(spec):
        scen = scen_of(t)
        for it in t["items"]:
            where = (t["test_id"], it["position"], it["ask"])
            nums = [float(x) for x in NUM.findall(it["stem"])]
            if it["scenario"]:
                assert it["needs_figure"] and it["assets"], where
                assert references_figure(it["stem"]) and not is_figure_missing(it["stem"], it["assets"]), where
                if it["question_type"] == "numeric":
                    assert all(abs(n - it["answer"]) > 1e-9 for n in nums), (where, "the stem prints the key")
                if it["question_type"] == "single_choice" and "may appear there" not in it["rubric"]:
                    assert str(it["key_text"]).lower() not in it["stem"].lower(), (where, "stem prints key text")
                shown = {round(float(v), 4) for v in scen[it["scenario"]]["data"].get("shown", []) if isinstance(v, (int, float))}
                interesting = {v for v in shown if v != int(v) or abs(v) >= 10}
                assert len({round(n, 4) for n in nums} & interesting) < 3, (where, "stem prints the figure's data")
            else:
                assert not it["needs_figure"] and not it["assets"], where
                assert not is_figure_missing(it["stem"], it["assets"]), (where, "a no-figure stem points at a figure")
                assert not references_figure(it["stem"]), where


def test_explain_items_quote_data_in_reference_and_rubric_but_not_in_the_stem(spec):
    n = 0
    for t in all_tests(spec):
        for it in t["items"]:
            if not it.get("explain"):
                continue
            n += 1
            assert it["question_type"] == "short_answer" and it["points"] == 3 and it["rubric"].count("Partial") == 1 and "Zero" in it["rubric"]
            assert it["assets"] and it["accepted"] == [it["answer"]]
            nums = {round(float(x), 4) for x in NUM.findall(it["stem"])}
            for x in it["key_numbers"]:
                if isinstance(x, float) and x != int(x):
                    assert round(x, 4) not in nums, (it["ask"], x)
        assert sum(1 for it in t["items"] if it.get("explain")) == 2, t["test_id"]
    assert n == 6


def test_no_item_hands_over_the_key_of_another_item_in_the_same_figure_set(spec):
    """A stem may name a well, reach or year, but not the one that is the answer of a sibling item."""
    generic = {"january", "july", "a confined aquifer"}
    for t in all_tests(spec):
        by_scen = {}
        for it in t["items"]:
            if it["scenario"]:
                by_scen.setdefault(it["scenario"], []).append(it)
        for sid, group in by_scen.items():
            for a in group:
                if a["question_type"] != "single_choice" or a["kind"] == "karst_section":
                    continue
                key = str(a["key_text"]).lower()
                if key in generic or len(key) < 2 or key.startswith(("toward", "a confined")) or "may appear there" in a["rubric"]:
                    continue
                for b in group:
                    if b is a:
                        continue
                    named = [c for c in a["choices"] if re.search(r"(?<![\w-])" + re.escape(c.lower()) + r"(?![\w-])", b["stem"].lower())]
                    # naming several options (two wells in a gradient question) says nothing; naming only the key does
                    assert named != [a["choices"][a["correct_index"]]], (t["test_id"], a["ask"], "answer alone printed in", b["ask"], b["stem"])


def test_karst_section_figure_and_stems_never_name_a_feature_next_to_its_letter(spec):
    for t in all_tests(spec):
        for it in t["items"]:
            if it["kind"] == "karst_section":
                assert not re.search(r"letter [A-F] (is|marks the) ", it["stem"])
                for word in ("sinkhole", "spring", "conduit", "swallet", "shale"):
                    assert word not in it["stem"].lower(), it["stem"]


# ----------------------------------------------------------------------------- files

def _png_size(path):
    b = path.read_bytes()
    assert b[:8] == b"\x89PNG\r\n\x1a\n", path.name
    return struct.unpack(">II", b[16:24])


def test_every_figure_file_is_tracked_in_git_a_valid_png_small_and_matches_the_spec(spec):
    import hashlib
    tracked = set(subprocess.run(["git", "ls-files", "app/static/media/dynamic-planet-2027-original"], cwd=ROOT,
                                 capture_output=True, text=True, check=True).stdout.split())
    used = set()
    for t in all_tests(spec):
        for sc in t["scenarios"]:
            f = sc["figure"]
            path = MEDIA / f["file"]
            used.add(f["file"])
            assert path.is_file(), f["file"]
            rel = f"app/static/media/dynamic-planet-2027-original/{f['file']}"
            assert rel in tracked, f"{rel} is not tracked (git add it)"
            assert (f["width"], f["height"]) == _png_size(path)
            assert hashlib.sha256(path.read_bytes()).hexdigest() == f["sha256"]
            assert path.stat().st_size < 250_000, f["file"]
            assert re.fullmatch(r"[0-9a-f]{20}\.png", f["file"]), "figure names must be opaque hashes"
            assert f["url"] == f"/static/media/dynamic-planet-2027-original/{f['file']}"
    assert {p.name for p in MEDIA.glob("*.png")} == used, "orphan or missing figure files"
    ignored = subprocess.run(["git", "check-ignore"] + [f"app/static/media/dynamic-planet-2027-original/{n}" for n in used], cwd=ROOT,
                             capture_output=True, text=True)
    assert ignored.returncode == 1 and ignored.stdout.strip() == "", f"git-ignored figures: {ignored.stdout}"
    assert sum((MEDIA / n).stat().st_size for n in used) < 4_000_000


def test_item_assets_point_at_the_scenario_figure(spec):
    for t in all_tests(spec):
        scen = scen_of(t)
        for it in t["items"]:
            if it["scenario"]:
                (a,) = it["assets"]
                sc = scen[it["scenario"]]
                assert a["url"] == sc["figure"]["url"] and a["sha256"] == sc["figure"]["sha256"]
                assert a["alt"] == f"Figure {sc['figure_no']}" and a["content_type"] == "image/png" and a["kind"] == "figure"
                assert it["position"] in sc["items"]


# ----------------------------------------------------------------------------- topics and profile

def test_every_item_is_topic_tagged_and_every_hydrology_topic_is_covered_in_every_test(spec):
    from app.services import dp_exam_profile as prof
    for t in all_tests(spec):
        for it in t["items"]:
            assert it["topic"] in prof.TOPIC_LABEL and it["section"] == prof.TOPIC_LABEL[it["topic"]]
        counts = {k: sum(1 for i in t["items"] if i["topic"] == k) for k in prof.TOPIC_LABEL}
        assert all(v >= 3 for v in counts.values()), counts      # every topic, maps and monitoring included
    # the audit's under-covered topics are present in all three tests, with figures
    for t in all_tests(spec):
        fig_topics = {i["topic"] for i in t["items"] if i["needs_figure"]}
        for topic in ("wetlands", "climatic_controls", "paleohydrology", "lakes", "karst", "measurement_maps"):
            assert topic in fig_topics, (t["test_id"], topic)


def test_profile_is_inside_the_target_bands_and_the_stored_profile_is_honest(spec):
    from app.services import dp_exam_profile as prof
    assert len(all_tests(spec)) == 3
    for t in all_tests(spec):
        s = prof.summarize(t["items"])
        assert s == t["profile"]
        assert prof.check_profile(s) == [] and t["profile_violations"] == []
        assert t["duration_minutes"] == 50
        assert sum(float(i["points"]) for i in t["items"]) == pytest.approx(s["total_points"])
        assert [i["position"] for i in t["items"]] == list(range(1, len(t["items"]) + 1))


def test_pooled_real_numbers_in_the_profile_are_what_was_measured():
    from app.services import dp_exam_profile as prof
    m = prof.MEASURED
    items = sum(m[k]["items"] for k in ("exam-438-rickards-2021-b", "exam-436-ut-regional-2023", "exam-374-test-exchange-2022"))
    pts = sum(m[k]["points"] for k in ("exam-438-rickards-2021-b", "exam-436-ut-regional-2023", "exam-374-test-exchange-2022"))
    assert (items, pts) == (m["pooled"]["items"], m["pooled"]["points"]) == (197, 437.0)
    assert round(pts / items, 3) == m["pooled"]["avg_points"]


def test_three_distinct_tests_do_not_share_figures_or_no_figure_questions(spec):
    files = [sc["figure_file"] for t in all_tests(spec) for sc in t["scenarios"]]
    assert len(files) == len(set(files))
    stems = [i["stem"] for t in all_tests(spec) for i in t["items"] if not i["scenario"]]
    assert len(stems) == len(set(stems))


# ----------------------------------------------------------------------------- no hand edits

def test_the_committed_spec_is_exactly_what_the_generator_produces(spec):
    from app.services import dp_exam_assembler as asm
    fresh = asm.generate_all(render=False)
    assert json.loads(json.dumps(fresh)) == spec


# ----------------------------------------------------------------------------- load into a database

def test_loading_creates_unpublished_exams_with_the_classifier_disposition(spec):
    from app.core.database import SessionLocal
    from app.models.entities import Event, Exam, ExamItem, Question
    from app.services import dp_exam_loader as loader
    from app.services import student_visibility as sv
    from app.services.scoring import is_gradeable
    from app.api.routes import RELEASE_LABELS
    from app.services.mock_exam import POOL_IMPORT_KINDS

    assert loader.IMPORT_KIND == "generated_original_hydrology" and loader.IMPORT_KIND not in POOL_IMPORT_KINDS
    assert loader.RELEASE_CLASS in RELEASE_LABELS
    test = spec["tests"][0]
    with SessionLocal() as db:
        event = Event(slug="dynamic-planet-b-2027", name="Dynamic Planet", division="B", season=2027)
        db.add(event)
        db.flush()
        res = loader.load_test(db, event, test, spec["meta"])
        db.commit()
        assert res["action"] == "created_unpublished" and res["published"] is False
        exam = db.get(Exam, res["exam_id"])
        assert exam.published is False and exam.disposition == sv.classify_exam(db, exam)
        assert exam.disposition != sv.DISPOSITION_IMPORTED_PRACTICE
        assert sv.can_start_new_attempt(db, exam)[0] is False
        items = db.query(ExamItem).filter(ExamItem.exam_id == exam.id).order_by(ExamItem.position).all()
        assert len(items) == len(test["items"]) == res["items"] and res["with_images"] == sum(1 for i in test["items"] if i["assets"])
        qs = {q.id: q for q in db.query(Question).filter(Question.event_id == event.id).all()}
        assert res["points"] == pytest.approx(test["profile"]["total_points"])
        for it, rec in zip(items, sorted(test["items"], key=lambda i: i["position"])):
            q = qs[it.question_id]
            assert q.status == "draft" and not q.validation_report
            prov = q.generation_provenance
            assert prov["import_kind"] == "generated_original_hydrology" and prov["original"] is True
            assert prov["topic"] == "hydrology-2027" and prov["topic_tags"][0] == rec["topic"]
            assert is_gradeable(q.question_type, q.answer_spec)
            assert it.snapshot["assets"] == rec["assets"] and it.snapshot["stem"] == rec["stem"]
            for a in it.snapshot["assets"]:
                assert (ROOT / ("app" + a["url"])).is_file()
        assert exam.blueprint["topic"] == "hydrology-2027" and exam.blueprint["season_fit"] == "2027"
        assert loader.load_test(db, event, test, spec["meta"])["action"] == "skipped_exists"
        gone = loader.retire_test(db, event, test["test_id"])
        db.commit()
        assert gone["retired"] == [exam.id]
        assert db.get(Exam, exam.id).blueprint["retired"] is True and db.get(Exam, exam.id).published is False


def test_scoring_accepts_the_key_and_rejects_every_computed_wrong_method(spec):
    """Run the real scorer on every item: the key scores full marks, each recorded wrong method scores zero."""
    from types import SimpleNamespace
    from app.services.scoring import score_response
    from app.services.dp_exam_loader import _answer_spec
    for t in all_tests(spec):
        for it in t["items"]:
            q = SimpleNamespace(question_type=it["question_type"], answer_spec=_answer_spec(it))
            where = (t["test_id"], it["position"], it["ask"])
            if it["question_type"] == "single_choice":
                assert score_response(q, {"selected_index": it["correct_index"]})[0], where
                for i in range(4):
                    if i != it["correct_index"]:
                        assert not score_response(q, {"selected_index": i})[0], where
            elif it["question_type"] == "numeric":
                assert score_response(q, {"value": it["answer"]})[0], where
                for val, why in it["error_values"]:
                    assert not score_response(q, {"value": val})[0], (where, why)
            else:
                assert score_response(q, {"text": it["answer"]})[0], where
                assert score_response(q, {"text": it["accepted"][-1]})[0], where
                assert not score_response(q, {"text": "no wells"})[0], where


def test_a_numeric_answer_typed_in_the_browser_is_scored(spec):
    """The answer box sends {"text": "..."} for numeric items (app.js saveAnswer); the scorer used to read only {"value": ...},
    which scored every typed numeric answer as a format error."""
    from types import SimpleNamespace
    from app.services.scoring import score_response
    q = SimpleNamespace(question_type="numeric", answer_spec={"answer": 15600.0, "tolerance": 156.0, "points": 4})
    for typed in ("15600", " 15,600 ", "15600.0", "15 600".replace(" ", "")):
        assert score_response(q, {"text": typed})[0], typed
    assert score_response(q, {"value": 15600})[0]
    for typed in ("15600 m3", "fifteen thousand", "", "15,6", "10000"):
        assert not score_response(q, {"text": typed})[0], typed
    n = 0
    for t in all_tests(spec):
        for it in t["items"]:
            if it["question_type"] == "numeric":
                nq = SimpleNamespace(question_type="numeric", answer_spec={"answer": it["answer"], "tolerance": it["tolerance"], "points": it["points"]})
                assert score_response(nq, {"text": str(it["answer"])})[0], it["ask"]
                n += 1
    assert n > 60


def test_cli_refuses_a_prod_write_without_the_double_opt_in(monkeypatch, capsys):
    from scripts import build_dp_original_tests as cli
    monkeypatch.delenv("SOPLAT_PROD_WRITE", raising=False)
    assert cli.main(["load", "--target", "prod-unpublished", "--event-id", "58", "--apply"]) == 2
    assert cli.main(["load", "--target", "prod-unpublished"]) == 2
    assert cli.main(["load", "--db-url", "postgresql://x/y"]) == 2
    monkeypatch.setenv("SOPLAT_PROD_WRITE", "1")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert cli.main(["load", "--target", "prod-unpublished", "--event-id", "58", "--apply"]) == 2
    monkeypatch.setenv("DATABASE_URL", "sqlite:///./science_olympiad.db")
    assert cli.main(["load", "--target", "prod-unpublished", "--event-id", "58", "--apply"]) == 2
    monkeypatch.delenv("SOPLAT_PROD_WRITE", raising=False)
    capsys.readouterr()
    assert cli.main(["load", "--target", "prod-unpublished", "--event-id", "58"]) == 0       # dry run
    assert "PROD DRY-RUN (nothing written)" in capsys.readouterr().out


def test_generator_refuses_ties_degenerate_data_and_wrong_methods_inside_the_tolerance():
    from app.services.dp_core import Refuse, all_distinct, compass_of, mc_item, numeric_item, safe_round, set_item
    import random
    assert not all_distinct([500, 500, 900], 25) and all_distinct([500, 540, 900], 25)
    with pytest.raises(Refuse):
        compass_of(22.5)                                    # on a compass-sector boundary
    with pytest.raises(Refuse):
        numeric_item(kind="x", topic="x", ask="x", stem="s", key=3.0, d=0, points=2, errors=[(3.2, "wrong method too close")])
    with pytest.raises(Refuse):
        safe_round(3.75, 1)                                 # students could round either way
    with pytest.raises(Refuse):
        mc_item(kind="x", topic="x", ask="x", stem="s", key_text="A", key_value="A", rng=random.Random(1),
                wrong=[("B", ""), ("B", ""), ("C", "")])    # only two distinct distractors
    with pytest.raises(Refuse):
        set_item(kind="x", topic="x", ask="x", stem="s", labels=["OW1", "OW2"], universe=["OW1", "OW2"])
