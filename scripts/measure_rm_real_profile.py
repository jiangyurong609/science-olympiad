"""Measure the item profile of the vision-imported REAL Rocks and Minerals B papers.

Reads the local (gitignored) per-paper JSON written by `scripts/vision_import_batch.py`
(`data/import-reports/vision-batch/rm-*.json`) and prints/writes the shares that
`app/services/exam_profile.py` records as constants. The stems are re-classified HERE with
regexes (first match wins, order below) because the importer's `vision_type` label is noisy:
it files ranking items and "Which of 2A-2F are ..." items under `short_answer`.

    PYTHONPATH=. python -m scripts.measure_rm_real_profile [--json-out PATH]

Only items the importer would SERVE are counted (no hold reasons).
"""
from __future__ import annotations

import argparse
import collections
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BATCH = ROOT / "data" / "import-reports" / "vision-batch"
STATION_PAPERS = ["rm-rickards-2026", "rm-ut-inv-2025", "rm-ut-regional-2023"]
OTHER_PAPERS = ["rm-kraemer-2018", "rm-rickards-2021", "rm-rickards-2022"]

# first match wins
CATEGORY_RULES = [
    ("identify", re.compile(r"^\s*(?:\[__/\d+\]\s*)?(identify|name the (?:rock|mineral|specimen)|which (?:rock|mineral) is\b|what is the name of the (?:rock|mineral|specimen))", re.I)),
    ("rank", re.compile(r"\b(in order of|order the|rank|arrange|place .{0,40} in order|chronological|increasing|decreasing|from (?:most|least)|sequence)\b", re.I)),
    ("explain", re.compile(r"\b(differentiate|distinguish|difference|explain|why|how (?:would|do|does|can|did|is|are)|describe|compare|what property)\b", re.I)),
    ("classify", re.compile(r"(\bwhich of\b.*\b(are|is|have|has|exhibit|form|formed|belong|show|contain)\b|\bwhat (?:group|type|class|family|category|kind)\b|\bclassif|\bfoliated|\bextrusive|\bintrusive|\bclastic|\bmafic|\bfelsic)", re.I)),
    ("application", re.compile(r"\b(ore of|an ore|ores?\b|used (?:for|in|as)|uses?\b|industry|construction|economic|mined|mining|environment|pollut|acid|hazard|fertili[sz]er|jewelry|gem\b|gemstone|commercial)", re.I)),
]


def categorize(stem: str) -> str:
    for name, rx in CATEGORY_RULES:
        if rx.search(stem or ""):
            return name
    return "recall"


def load(paper: str) -> list[dict]:
    data = json.loads((BATCH / f"{paper}.json").read_text())
    return [i for i in data["items"] if not i["hold_reasons"]]


def station_key(section: str, last: str | None) -> str | None:
    m = re.search(r"station\s*(\d+)", section or "", re.I)
    if m:
        return m.group(1)
    return last if not section else None


def summarize(items: list[dict]) -> dict:
    n = len(items)
    cat = collections.Counter(categorize(i["stem"]) for i in items)
    qt = collections.Counter(i["question_type"] for i in items)
    pts = sum(float(i["points"]) for i in items)
    cat_pts = collections.defaultdict(float)
    for i in items:
        cat_pts[categorize(i["stem"])] += float(i["points"])
    return {
        "items": n, "points": round(pts, 2), "avg_points": round(pts / n, 3),
        "photo_share": round(sum(1 for i in items if i["figures"]) / n, 3),
        "type_share": {k: round(v / n, 3) for k, v in sorted(qt.items())},
        "category_share": {k: round(v / n, 3) for k, v in sorted(cat.items())},
        "category_avg_points": {k: round(cat_pts[k] / cat[k], 2) for k in sorted(cat)},
        "category_count": dict(sorted(cat.items())),
        "free_response_share": round(
            sum(1 for i in items if i["question_type"] != "single_choice") / n, 3),
    }


def stations(items: list[dict]) -> dict:
    by: dict[str, list[dict]] = collections.OrderedDict()
    last = None
    for i in items:
        key = station_key(i["section"], last)
        if key is None:
            key = last or "?"
        last = key
        by.setdefault(key, []).append(i)
    per = [(len(v), sum(float(x["points"]) for x in v)) for v in by.values()]
    ident = [sum(1 for x in v if categorize(x["stem"]) == "identify") for v in by.values()]
    return {"stations": len(by),
            "items_per_station_mean": round(sum(p[0] for p in per) / len(per), 2),
            "points_per_station_mean": round(sum(p[1] for p in per) / len(per), 2),
            "points_per_station_min_max": [round(min(p[1] for p in per), 1), round(max(p[1] for p in per), 1)],
            "identify_per_station_mean": round(sum(ident) / len(ident), 2)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json-out", type=Path)
    args = ap.parse_args()
    out = {"classifier": "regex cascade in scripts/measure_rm_real_profile.py",
           "papers": {}, "pooled_station_papers": None}
    pooled = []
    for paper in STATION_PAPERS + OTHER_PAPERS:
        items = load(paper)
        out["papers"][paper] = summarize(items)
        if paper in STATION_PAPERS:
            out["papers"][paper]["station_structure"] = stations(items)
            pooled += items
    out["pooled_station_papers"] = {"papers": STATION_PAPERS, **summarize(pooled)}
    text = json.dumps(out, indent=1)
    print(text)
    if args.json_out:
        args.json_out.write_text(text + "\n")


if __name__ == "__main__":
    main()
