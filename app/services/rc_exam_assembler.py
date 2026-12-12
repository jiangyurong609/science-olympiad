"""Assemble full ORIGINAL Roller Coaster B 2027 rules-and-physics practice tests.

Output is a plain-JSON spec committed at `data/review/rc-original-tests/tests.json`, so what was reviewed is
byte-identical to what is later imported. Figures are PNGs drawn from each scenario's raw data under
`app/static/media/roller-coaster-2027-original/` with opaque names (hash of the data), tracked in git. Every key is
computed in rc_kinds_text / rc_kinds_fig; refusals (ties, boundary cases, leaking stems, wrong-method values inside a
tolerance, values that depend on how 'full second' is read) are logged in the spec.

This event has no real written paper. The profile is defined from the rules (rc_exam_profile) and every exam title
says so.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from app.services import rc_exam_profile as prof
from app.services import rc_kinds_fig as kf
from app.services import rc_kinds_text as kt
from app.services.dp_core import Refuse, rng_for

GENERATOR_VERSION = "rc-original-coaster-v1"
ROOT = Path(__file__).resolve().parent.parent.parent
REVIEW_DIR = ROOT / "data" / "review" / "rc-original-tests"
SPEC_PATH = REVIEW_DIR / "tests.json"
MEDIA_DIR = ROOT / "app" / "static" / "media" / "roller-coaster-2027-original"
MEDIA_URL = "/static/media/roller-coaster-2027-original"
TITLE_NOTE = "original practice on the rules and physics; the event has no written test"

TEST_PLANS = [
    {"test_id": "rc-orig-1", "title": f"Roller Coaster B 2027: Rules and Physics Practice Quiz 1 ({TITLE_NOTE})", "seed": 20272001,
     "figures": [("envelope", 3), ("scoresheet", 3), ("calib", 3), ("profile", 2), ("lever", 3)],
     "calcs": [("size_score", "numeric"), ("time_score", "numeric"), ("elev_loop", "mc"), ("run_score", "numeric"), ("unfinished", "numeric"),
               ("best_design", "mc"), ("tiebreak", "mc"), ("legality", "mc"), ("tier", "mc"), ("v_roll", "numeric"), ("stop_distance", "numeric"),
               ("slope_time", "numeric"), ("rise_for_time", "numeric"), ("loop_min_drop", "numeric"), ("g_load", "mc"), ("effort_travel", "numeric"),
               ("slope_accel", "numeric"), ("stats", "numeric"), ("median_timekeepers", "numeric"), ("practice_runs", "numeric")],
     "facts": 3},
    {"test_id": "rc-orig-2", "title": f"Roller Coaster B 2027: Rules and Physics Practice Quiz 2 ({TITLE_NOTE})", "seed": 20272002,
     "figures": [("runlog", 3), ("loopgeom", 2), ("segments", 3), ("scoresheet", 3), ("lever", 3)],
     "calcs": [("size_score", "mc"), ("time_score", "numeric"), ("elev_loop", "numeric"), ("final_score", "numeric"), ("tradeoff", "mc"),
               ("tiebreak", "mc"), ("legality", "mc"), ("tier", "mc"), ("efficiency", "numeric"), ("v_roll", "mc"), ("slope_accel", "numeric"),
               ("rail_accel", "numeric"), ("wider_rails", "mc"), ("loop_completes", "mc"), ("centripetal", "numeric"), ("lever_ima", "numeric"),
               ("lift_work", "numeric"), ("interpolate", "numeric"), ("median_timekeepers", "numeric"), ("stop_distance", "numeric"),
               ("avg_speed", "numeric")],
     "facts": 3},
    {"test_id": "rc-orig-3", "title": f"Roller Coaster B 2027: Rules and Physics Practice Quiz 3 ({TITLE_NOTE})", "seed": 20272003,
     "figures": [("calib", 3), ("envelope", 3), ("profile", 2), ("segments", 3), ("loopgeom", 2)],
     "calcs": [("size_score", "numeric"), ("time_score", "mc"), ("elev_loop", "mc"), ("run_score", "numeric"), ("final_score", "numeric"),
               ("best_design", "mc"), ("tradeoff", "mc"), ("legality", "mc"), ("tier", "mc"), ("v_roll", "numeric"), ("stop_distance", "mc"),
               ("slope_time", "numeric"), ("rail_accel", "numeric"), ("lever_class", "mc"), ("compound_ima", "numeric"), ("sensitivity_adjust", "numeric"),
               ("expected_time_score", "numeric"), ("stats", "numeric"), ("practice_runs", "numeric"), ("g_load", "numeric")],
     "facts": 3},
]

ATTEMPTS = 80
_NUM = re.compile(r"(?<![\w^.])-?\d+(?:\.\d+)?(?![\w^])")


def canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def figure_name(kind: str, data: dict) -> str:
    return hashlib.sha256(canon([kind, data]).encode()).hexdigest()[:20] + ".png"


def stem_numbers(stem: str) -> list[float]:
    return [float(x) for x in _NUM.findall(stem)]


def leak_reason(item: dict) -> str | None:
    """Why a stem gives the answer away; None = fine."""
    stem = item["stem"]
    nums = stem_numbers(stem)
    if item["question_type"] == "numeric" and item["ask"] not in {"median3", "stats_median"}:
        if any(abs(n - float(item["answer"])) < 1e-9 for n in nums) and float(item["answer"]) not in (2.0, 1.0, 5.0, 10.0, 8.0, 3.0, 0.0):
            return f"the stem prints the key value {item['answer']}"
    elif item["question_type"] == "single_choice":
        key = str(item["key_text"]).lower()
        if len(key) > 25 and key in stem.lower():
            return "the stem prints the key text"
    return None


def build_scenario(plan, kind, n_items):
    gen, items_fn = kf.KINDS[kind]
    refusals = []
    for attempt in range(ATTEMPTS):
        rng = rng_for(plan["seed"], kind, attempt)
        try:
            data = gen(rng)
            items, refs = items_fn(data, rng)
        except Refuse as e:
            refusals.append({"scenario": kind, "attempt": attempt, "ask": "(data)", "reason": str(e)})
            continue
        good = []
        for it in items:
            why = leak_reason(it)
            if why:
                refs.append({"ask": it["ask"], "reason": "leak: " + why})
            else:
                good.append(it)
        for r in refs:
            refusals.append({"scenario": kind, "attempt": attempt, **r})
        if len(good) >= n_items:
            return {"scenario": f"{plan['test_id']}-{kind}", "kind": kind, "attempt": attempt, "data": data,
                    "figure_file": figure_name(kind, data), "items": good[:n_items], "refusals": refusals}
    raise RuntimeError(f"could not build scenario {kind} with {n_items} keyable items in {ATTEMPTS} attempts")


def assemble_test(plan: dict, taken: set | None = None) -> dict:
    taken = set() if taken is None else taken
    scenarios, items, refusals = [], [], []
    for spec in plan["figures"]:
        kind, n = spec[0], spec[1]
        sc = build_scenario(plan, kind, n)
        refusals += sc.pop("refusals")
        for it in sc["items"]:
            it["scenario"] = sc["scenario"]
        scenarios.append(sc)
        items += sc["items"]
    used_facts: set[str] = set()
    for name, mode in plan["calcs"]:
        for attempt in range(ATTEMPTS):
            rng = rng_for(plan["seed"], "calc", name, attempt)
            try:
                it = kt.TEMPLATES[name](rng, mode)
                if it["stem"] in taken:
                    raise Refuse("the same question text is already in an earlier test")
                why = leak_reason(it)
                if why:
                    raise Refuse("leak: " + why)
                taken.add(it["stem"])
                break
            except Refuse as e:
                refusals.append({"scenario": "calc", "attempt": attempt, "ask": name, "reason": str(e)})
        else:
            raise RuntimeError(f"calc {name} refused {ATTEMPTS} times")
        it["scenario"] = None
        items.append(it)
    for n in range(plan["facts"]):
        for attempt in range(ATTEMPTS):
            rng = rng_for(plan["seed"], "fact", n, attempt)
            try:
                it = kt.t_fact(rng, "mc", used_facts)
                if it["stem"] in taken:
                    raise Refuse("repeated")
                taken.add(it["stem"])
                used_facts.add(it["spec"]["params"]["fact"])
                break
            except Refuse as e:
                refusals.append({"scenario": "fact", "attempt": attempt, "ask": str(n), "reason": str(e)})
        else:
            raise RuntimeError("fact refused too many times")
        it["scenario"] = None
        items.append(it)

    def sec_key(it):
        return (prof.SECTION_ORDER.index(it["topic"]), 0 if it["scenario"] else 1, it["scenario"] or "", it["kind"])

    order = sorted(range(len(items)), key=lambda i: (sec_key(items[i]), i))
    items = [items[i] for i in order]
    figure_no: dict[str, int] = {}
    for pos, it in enumerate(items, start=1):
        it["position"] = pos
        it["section"] = prof.TOPIC_LABEL[it["topic"]]
        it["tiebreaker"] = False
        if it["scenario"]:
            figure_no.setdefault(it["scenario"], len(figure_no) + 1)
            it["figure_no"] = figure_no[it["scenario"]]
    for sc in scenarios:
        sc["figure_no"] = figure_no[sc["scenario"]]
        sc["items"] = [i["position"] for i in items if i["scenario"] == sc["scenario"]]
    summary = prof.summarize(items)
    return {"test_id": plan["test_id"], "title": plan["title"], "seed": plan["seed"], "duration_minutes": prof.TARGET["duration_minutes"],
            "no_written_paper": True, "scenarios": sorted(scenarios, key=lambda s: s["figure_no"]), "items": items, "profile": summary,
            "profile_violations": prof.check_profile(summary), "refusals": refusals}


def attach_figures(tests: list[dict], render: bool) -> dict:
    from PIL import Image
    records: dict[str, dict] = {}
    MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    for t in tests:
        for sc in t["scenarios"]:
            path = MEDIA_DIR / sc["figure_file"]
            if render and not path.exists():
                from app.services import rc_figures
                rc_figures.render(sc["kind"], sc["data"], path)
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
                    "attribution": "Original figure drawn from the data shown in it for this practice test", "license": "self-drawn",
                    "content_type": "image/png", "specimen_label": "", "sha256": sc["figure"]["sha256"], "width": sc["figure"]["width"],
                    "height": sc["figure"]["height"]}]
        for it in t["items"]:
            it.setdefault("assets", [])
    return records


def generate_all(render: bool = False) -> dict:
    taken: set = set()
    tests = [assemble_test(p, taken) for p in TEST_PLANS]
    attach_figures(tests, render)
    return {"meta": {"generator_version": GENERATOR_VERSION, "original": True, "import_kind": "generated_original_coaster",
                     "no_written_paper": True,
                     "note": "Original generated Roller Coaster B 2027 rules-and-physics tests; every key computed by deterministic code. "
                             "The event has no real written paper."},
            "tests": tests}
