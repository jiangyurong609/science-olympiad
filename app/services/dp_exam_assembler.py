"""Assemble full ORIGINAL Dynamic Planet (Earth's Fresh Waters) hydrology practice tests.

Output is a plain-JSON spec committed at `data/review/dp-generated-hydrology/tests.json`, so that what
was reviewed is byte-identical to what is later imported. Figures are PNGs drawn from each scenario's
raw data, saved under `app/static/media/dynamic-planet-2027-original/` with opaque names (hash of the
data), and tracked in git. Every key is computed from the data in `dp_kinds_*`; refusals (ties,
boundary cases, leaking stems, wrong-method values inside a tolerance) are logged in the spec.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from app.services import dp_exam_profile as prof
from app.services import dp_kinds_calc as calc
from app.services import dp_kinds_fig as kf
from app.services import dp_kinds_more as km
from app.services.dp_core import Refuse, rng_for

GENERATOR_VERSION = "dp-original-hydrology-v3"
ROOT = Path(__file__).resolve().parent.parent.parent
REVIEW_DIR = ROOT / "data" / "review" / "dp-generated-hydrology"
SPEC_PATH = REVIEW_DIR / "tests.json"
MEDIA_DIR = ROOT / "app" / "static" / "media" / "dynamic-planet-2027-original"
MEDIA_URL = "/static/media/dynamic-planet-2027-original"

KINDS = {
    "hydro": (kf.gen_hydro, kf.items_hydro), "hydro_compare": (kf.gen_hydro_compare, kf.items_hydro_compare),
    "floodfreq": (kf.gen_floodfreq, kf.items_floodfreq), "longprofile": (kf.gen_longprofile, kf.items_longprofile),
    "strahler": (kf.gen_strahler, kf.items_strahler), "sinuosity": (kf.gen_sinuosity, kf.items_sinuosity),
    "topo": (kf.gen_topo, kf.items_topo), "gauging": (kf.gen_gauging, kf.items_gauging), "rating": (kf.gen_rating, kf.items_rating),
    "potentio": (km.gen_potentio, km.items_potentio), "aquifer": (km.gen_aquifer, km.items_aquifer),
    "drawdown": (km.gen_drawdown, km.items_drawdown), "karst_section": (km.gen_karst_section, km.items_karst_section),
    "karst_dye": (km.gen_karst_dye, km.items_karst_dye), "budget": (km.gen_budget, km.items_budget),
    "lakestrat": (km.gen_lakestrat, km.items_lakestrat), "wetland": (km.gen_wetland, km.items_wetland),
    "climate": (km.gen_climate, km.items_climate), "sedstruct": (km.gen_sedstruct, km.items_sedstruct),
    "crossrose": (km.gen_crossrose, km.items_crossrose), "paleoflood": (km.gen_paleoflood, km.items_paleoflood),
    "wq_do": (km.gen_wq_do, km.items_wq_do),
}

# the section order of a paper: the topic groups of the 2027 manual, 3.a to 3.k
SECTION_ORDER = ["hydrologic_cycle", "climatic_controls", "drainage_networks", "rivers_streams", "floods_hydrographs",
                 "groundwater", "karst", "lakes", "wetlands", "paleohydrology", "water_quality", "measurement_maps"]

TEST_PLANS = [
    {"test_id": "dp-orig-hydro-1", "title": "Dynamic Planet B 2027 (Earth's Fresh Waters): Original Practice Test 1", "seed": 20271001,
     "figures": [("hydro", 3), ("longprofile", 3, ["reach_grad", "avg_grad", "explain_drop"]), ("strahler", 3), ("potentio", 3),
                 ("karst_section", 2), ("lakestrat", 4, ["thermo_layer", "thermo_grad", "epi_thick", "explain_inverse"]),
                 ("wetland", 3), ("climate", 3), ("sedstruct", 2), ("wq_do", 2, ["min_station", "violations"]), ("gauging", 2)],
     "calcs": [("porosity", "numeric"), ("darcy_flow", "numeric"), ("float_gauging", "numeric"), ("manning", "mc"),
               ("residence", "numeric"), ("rational", "numeric"), ("drainage_density", "mc"), ("lake_budget", "numeric"),
               ("risk_years", "numeric"), ("infiltration", "mc"), ("head_gradient", "numeric"), ("depletion", "numeric")],
     "concepts": ["transpiration", "rain_shadow", "divide", "trellis", "competence", "cutbank", "urban_hydro", "water_table",
                  "karst_origin", "kettle", "bog", "raindrop", "dam_downstream", "capillary"],
     "tiebreakers": ["hydro:volume"]},
    {"test_id": "dp-orig-hydro-2", "title": "Dynamic Planet B 2027 (Earth's Fresh Waters): Original Practice Test 2", "seed": 20271002,
     "figures": [("hydro_compare", 2, ["peak_ratio", "explain_urban"]), ("sinuosity", 3), ("topo", 3), ("drawdown", 3), ("karst_dye", 3), ("budget", 4, ["ds", "worst", "volume", "explain_gain"]),
                 ("lakestrat", 3), ("wetland", 3), ("climate", 3), ("crossrose", 2)],
     "calcs": [("porosity", "numeric"), ("seepage", "numeric"), ("float_gauging", "mc"), ("manning", "numeric"), ("residence", "numeric"),
               ("rational", "mc"), ("drainage_density", "numeric"), ("lake_budget", "mc"), ("risk_years", "numeric"),
               ("infiltration", "numeric"), ("head_gradient", "mc"), ("darcy_flow", "numeric")],
     "concepts": ["ice_residence", "lake_effect", "dendritic", "pointbar", "braided", "second_order", "do_decay", "impervious",
                  "karst_vulnerable", "turnover", "fen", "crossbed", "nonpoint", "tf_losing"],
     "tiebreakers": ["budget:volume"]},
    {"test_id": "dp-orig-hydro-3", "title": "Dynamic Planet B 2027 (Earth's Fresh Waters): Original Practice Test 3", "seed": 20271003,
     "figures": [("floodfreq", 3), ("longprofile", 2), ("strahler", 2), ("aquifer", 3, ["explain_flow", "depth_to_water", "aquifer_type"]),
                 ("karst_section", 3), ("rating", 2), ("potentio", 3), ("lakestrat", 3),
                 ("wetland", 3, ["peak_month", "class_y", "explain_hydroperiod"]), ("climate", 3), ("paleoflood", 3),
                 ("wq_do", 2, ["deficit", "violations"])],
     "calcs": [("porosity", "numeric"), ("darcy_flow", "mc"), ("seepage", "mc"), ("manning", "numeric"), ("residence", "numeric"),
               ("rational", "numeric"), ("drainage_density", "numeric"), ("lake_budget", "numeric"), ("risk_years", "numeric"),
               ("infiltration", "numeric"), ("head_gradient", "numeric"), ("depletion", "mc")],
     "concepts": ["groundwater_largest", "continentality", "playa", "knickpoint", "levee", "channelise", "best_aquifer",
                  "intrusion", "eutrophic", "marsh_swamp", "paleochannel", "road_salt", "tf_limestone"],
     "tiebreakers": ["floodfreq:exceedance"]},
]

ATTEMPTS = 80
_NUM = re.compile(r"(?<![\w^.])-?\d+(?:\.\d+)?(?![\w^])")


def canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def figure_name(kind: str, data: dict) -> str:
    return hashlib.sha256(canon([kind, {k: v for k, v in data.items() if k != "shown"}]).encode()).hexdigest()[:20] + ".png"


def stem_numbers(stem: str) -> list[float]:
    return [float(x) for x in _NUM.findall(stem)]


def leak_reason(item: dict, data: dict) -> str | None:
    """Why a FIGURE item's stem (not its choices) gives the answer or the data away; None = fine."""
    stem = item["stem"]
    nums = stem_numbers(stem)
    if item["question_type"] == "numeric":
        if any(abs(n - float(item["answer"])) < 1e-9 for n in nums):
            return f"the stem prints the key value {item['answer']}"
    elif item["question_type"] == "single_choice":
        key = str(item["key_text"]).lower()
        if len(key) > 3 and key in stem.lower() and "may appear there" not in item["rubric"]:
            return "the stem prints the key text"
    shown = {round(float(v), 4) for v in data.get("shown", []) if isinstance(v, (int, float))}
    interesting = {v for v in shown if v != int(v) or abs(v) >= 10}
    hits = {n for n in nums if round(n, 4) in interesting}
    if len(hits) >= 3:
        return f"the stem prints {len(hits)} of the data values drawn only in the figure"
    return None


def build_scenario(plan: dict, kind: str, n_items: int, scen_no: int, asks=None) -> dict:
    gen, items_fn = KINDS[kind]
    refusals = []
    for attempt in range(ATTEMPTS):
        rng = rng_for(plan["seed"], kind, attempt)
        try:
            data = gen(rng)
        except Refuse as e:
            refusals.append({"scenario": kind, "attempt": attempt, "ask": "(data)", "reason": str(e)})
            continue
        items, refs = items_fn(data, rng)
        good = []
        for it in items:
            if asks and it["ask"] not in asks:
                continue
            why = leak_reason(it, data)
            if why:
                refs.append({"ask": it["ask"], "reason": "leak: " + why})
            else:
                good.append(it)
        for r in refs:
            refusals.append({"scenario": kind, "attempt": attempt, **r})
        if asks and len(good) < len(asks):
            continue
        if len(good) >= n_items:
            topic = good[0]["topic"]
            return {"scenario": f"{plan['test_id']}-{kind}", "kind": kind, "topic": topic, "attempt": attempt, "data": data,
                    "figure_file": figure_name(kind, data), "items": good[:n_items], "refusals": refusals}
    raise RuntimeError(f"could not build scenario {kind} with {n_items} keyable items in {ATTEMPTS} attempts")


def assemble_test(plan: dict, taken: set | None = None) -> dict:
    taken = set() if taken is None else taken
    scenarios, items, refusals = [], [], []
    for no, spec in enumerate(plan["figures"], start=1):
        kind, n = spec[0], spec[1]
        sc = build_scenario(plan, kind, n, no, asks=spec[2] if len(spec) > 2 else None)
        refusals += sc.pop("refusals")
        for it in sc["items"]:
            it["scenario"] = sc["scenario"]
        scenarios.append(sc)
        items += sc["items"]
    for name, mode in plan["calcs"]:
        for attempt in range(ATTEMPTS):
            rng = rng_for(plan["seed"], "calc", name, attempt)
            try:
                it = calc.CALCS[name](rng, mode)
                if it["stem"] in taken:
                    raise Refuse("the same question text is already in an earlier test")
                taken.add(it["stem"])
                break
            except Refuse as e:
                refusals.append({"scenario": "calc", "attempt": attempt, "ask": name, "reason": str(e)})
        else:
            raise RuntimeError(f"calc {name} refused {ATTEMPTS} times")
        it["scenario"] = None
        items.append(it)
    for cid in plan["concepts"]:
        rng = rng_for(plan["seed"], "concept", cid)
        it = calc.concept_item(cid, rng)
        it["scenario"] = None
        items.append(it)

    from app.services.dp_written_responses import use_written_responses
    use_written_responses(items)
    scenario_data = {s["scenario"]: s for s in scenarios}
    for item in items:
        if item["question_type"] == "short_answer" and item.get("scenario"):
            sc = scenario_data[item["scenario"]]
            item["grading_context"] = {"figure_kind": sc["kind"], "data": sc["data"],
                                       "method_key": item["explanation"],
                                       "instruction": "Verify any claimed intermediate measurement or method against these figure data. Do not invent evidence for method credit."}

    # order: manual section order; within a topic the figure scenarios first, then the other items
    def sec_key(it):
        return (SECTION_ORDER.index(it["topic"]), 0 if it["scenario"] else 1, it["scenario"] or "", it["kind"])

    order = sorted(range(len(items)), key=lambda i: (sec_key(items[i]), i))
    items = [items[i] for i in order]
    tb = set(plan["tiebreakers"])
    figure_no: dict[str, int] = {}
    for pos, it in enumerate(items, start=1):
        it["position"] = pos
        it["section"] = prof.TOPIC_LABEL[it["topic"]]
        it["tiebreaker"] = f"{it['kind']}:{it['ask']}" in tb
        if it["scenario"]:
            figure_no.setdefault(it["scenario"], len(figure_no) + 1)
            it["figure_no"] = figure_no[it["scenario"]]
    for sc in scenarios:
        sc["figure_no"] = figure_no[sc["scenario"]]
        sc["items"] = [i["position"] for i in items if i["scenario"] == sc["scenario"]]
    summary = prof.summarize(items)
    return {"test_id": plan["test_id"], "title": plan["title"], "seed": plan["seed"],
            "duration_minutes": prof.TARGET["duration_minutes"], "scenarios": sorted(scenarios, key=lambda s: s["figure_no"]),
            "items": items, "profile": summary, "profile_violations": prof.check_profile(summary), "refusals": refusals}


def attach_figures(tests: list[dict], render: bool) -> dict:
    """Render (optionally) and record size/sha of every figure; fills each item's `assets`."""
    from PIL import Image
    records: dict[str, dict] = {}
    MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    for t in tests:
        for sc in t["scenarios"]:
            path = MEDIA_DIR / sc["figure_file"]
            if render and not path.exists():
                from app.services import dp_figures
                dp_figures.render(sc["kind"], sc["data"], path)
            if not path.exists():
                raise RuntimeError(f"figure file missing: {path.name} (run `generate --render`)")
            with Image.open(path) as im:
                w, h = im.size
            rec = {"file": sc["figure_file"], "url": f"{MEDIA_URL}/{sc['figure_file']}", "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                   "width": w, "height": h, "kind": sc["kind"]}
            records[sc["figure_file"]] = rec
            sc["figure"] = rec
        by_pos = {i["position"]: i for i in t["items"]}
        for sc in t["scenarios"]:
            for pos in sc["items"]:
                by_pos[pos]["assets"] = [{
                    "kind": "figure", "url": sc["figure"]["url"], "alt": f"Figure {sc['figure_no']}",
                    "attribution": "Original figure drawn from the data shown in it for this practice test",
                    "license": "original work, project-owned", "content_type": "image/png", "specimen_label": "",
                    "sha256": sc["figure"]["sha256"], "width": sc["figure"]["width"], "height": sc["figure"]["height"]}]
        for it in t["items"]:
            it.setdefault("assets", [])
    return records


def generate_all(render: bool = False) -> dict:
    taken: set = set()
    tests = [assemble_test(p, taken) for p in TEST_PLANS]
    figures = attach_figures(tests, render)
    return {"meta": {"generator_version": GENERATOR_VERSION, "original": True, "import_kind": "generated_original_hydrology",
                     "note": "Original generated hydrology tests; every numeric/ranking key computed from the scenario data."},
            "tests": tests}
