"""Target profile for ORIGINAL Rocks and Minerals B station tests.

Measured from the vision-imported REAL papers (`docs/season_2027/real_paper_import_report.md`),
by `scripts/measure_rm_real_profile.py` (full output: `data/review/rm-generated-stations/
real_profile_measured.json`). The measurement counts only items the importer would serve, and
classifies each stem with its own regex cascade (identify > rank > explain > classify >
application > recall) because the importer's `vision_type` label files ranking and "Which of
2A-2F are ..." items under `short_answer`. The classifier is approximate; its known weak spot is
Rickards 2022, where it over-reads "application" (72 percent), which is why that paper is NOT in
the pooled numbers below. Kraemer 2018 is not station-based (a flat 69-item paper) and is listed
for reference only.

The pooled numbers are the three papers whose structure is station-based: Rickards 2026
(10 stations), UT Invitational 2025 (10 stations) and UT Regional 2023 (8 stations), n = 356 served
items. Tolerances are on RATIOS (shares, points per item, items per station), never on totals,
because the real totals range from 94 to 294 points.

Deliberate deviations from the pooled numbers (the owner asked for them):
- ranking is raised from 2.2 percent (pooled) to the Rickards 2026 level, because a new station
  should carry one ranking item (real Rickards stations 4, 5, 7 and 9 each did).
- total points are held to 100-150 and 8-10 stations, i.e. between UT Invitational 2025 (125) and
  Rickards 2026 (294); per-item points follow the pooled average.
"""
from __future__ import annotations

MEASURED = {
    "classifier": "regex cascade, scripts/measure_rm_real_profile.py",
    "rm-rickards-2026": {
        "n_items": 160, "points": 294.0, "avg_points": 1.838, "photo_share": 0.838,
        "free_response_share": 0.90,
        "category_share": {"identify": 0.419, "classify": 0.194, "rank": 0.044, "explain": 0.056,
                           "application": 0.019, "recall": 0.269},
        "category_avg_points": {"identify": 1.49, "classify": 2.06, "rank": 3.14, "explain": 2.61,
                                "application": 2.0, "recall": 1.83},
        "stations": 10, "items_per_station": 16.0, "points_per_station": 29.4,
        "identify_per_station": 6.7,
    },
    "rm-ut-inv-2025": {
        "n_items": 104, "points": 125.0, "avg_points": 1.202, "photo_share": 0.712,
        "free_response_share": 0.827,
        "category_share": {"identify": 0.365, "classify": 0.144, "rank": 0.010, "explain": 0.096,
                           "application": 0.125, "recall": 0.260},
        "stations": 10, "items_per_station": 10.4, "points_per_station": 12.5, "identify_per_station": 3.8,
    },
    "rm-ut-regional-2023": {
        "n_items": 92, "points": 94.0, "avg_points": 1.022, "photo_share": 0.696,
        "free_response_share": 0.88,
        "category_share": {"identify": 0.261, "classify": 0.065, "rank": 0.0, "explain": 0.054,
                           "application": 0.087, "recall": 0.533},
        "stations": 8, "items_per_station": 11.5, "points_per_station": 11.75, "identify_per_station": 3.0,
    },
    "rm-kraemer-2018": {   # flat paper, not station-based; reference only
        "n_items": 69, "points": 69.0, "avg_points": 1.0, "photo_share": 0.754,
        "free_response_share": 0.841,
        "category_share": {"identify": 0.304, "classify": 0.348, "rank": 0.0, "explain": 0.058,
                           "application": 0.058, "recall": 0.232},
    },
    "pooled_station_papers": {
        "papers": ["rm-rickards-2026", "rm-ut-inv-2025", "rm-ut-regional-2023"],
        "n_items": 356, "points": 513.0, "avg_points": 1.441, "photo_share": 0.764,
        "free_response_share": 0.874, "single_choice_share": 0.126,
        "category_share": {"identify": 0.362, "classify": 0.146, "rank": 0.022, "explain": 0.067,
                           "application": 0.067, "recall": 0.334},
        "category_avg_points": {"identify": 1.26, "classify": 1.67, "rank": 2.88, "explain": 1.73,
                                "application": 1.42, "recall": 1.39},
    },
}

# Inclusive (low, high) bands a generated test must fall inside.
TARGET = {
    "stations": (8, 10),
    "total_points": (100.0, 150.0),
    "duration_minutes": 50,
    "specimens_per_station": (4, 6),
    "items_per_station": (10.0, 14.0),            # real: 10.4 / 11.5 / 16.0
    "avg_points_per_item": (1.0, 1.9),            # real: 1.02 / 1.20 / 1.84, pooled 1.44
    "photo_share": (0.68, 0.90),                  # real pooled 0.764 (0.70 / 0.71 / 0.84)
    "free_response_share": (0.82, 0.96),          # real pooled 0.874 (not single choice)
    "single_choice_share": (0.04, 0.18),          # real pooled 0.126
    "category_share": {
        "identify": (0.30, 0.46),                 # real pooled 0.362
        "classify": (0.08, 0.22),                 # real pooled 0.146
        "rank": (0.04, 0.12),                     # real pooled 0.022; raised to the Rickards level
        "explain": (0.05, 0.15),                  # real pooled 0.067
        "application": (0.05, 0.15),              # real pooled 0.067
        "recall": (0.10, 0.38),                   # real pooled 0.334
    },
    # The 2027 manual sets the identification share by available points (not item count).
    # Enforce the official point-based floor and ceiling for each paper.
    "identification_point_share": (0.30, 0.50),
    "category_points": {                          # per-item points, real pooled in comments
        "identify": 1.0,                          # 1.26
        "classify": 2.0,                          # 1.67
        "rank": 3.0,                              # 2.88
        "explain": 2.0,                           # 1.73
        "application": 2.0,                       # 1.42
        "recall": 1.0,                            # 1.39
    },
}

# What one station is made of. Counts per station; the assembler may drop an item (and log why)
# when the table cannot key it, and the profile check below is the final arbiter.
STATION_TEMPLATE = {
    "specimens": 5,
    "identify": 5,
    "classify": 2,       # one "which of ... are X" set item + one "which one is the only Y" choice item
    "rank": 1,
    "explain": 1,
    "application": 1,
    "recall_photo": 1,
    "recall_concept": 2,  # no photo: a general fact drawn from the concept bank
}


def summarize(items: list[dict]) -> dict:
    """Profile of a generated test from its item records (`category`, `points`, `question_type`,
    `asset_slugs`, `station`)."""
    n = len(items)
    stations = sorted({i["station"] for i in items})
    cat: dict[str, int] = {}
    for i in items:
        cat[i["category"]] = cat.get(i["category"], 0) + 1
    pts = sum(float(i["points"]) for i in items)
    return {
        "items": n, "stations": len(stations), "total_points": round(pts, 2),
        "items_per_station": round(n / len(stations), 2),
        "avg_points_per_item": round(pts / n, 3),
        "photo_share": round(sum(1 for i in items if i["asset_slugs"]) / n, 3),
        "single_choice_share": round(sum(1 for i in items if i["question_type"] == "single_choice") / n, 3),
        "free_response_share": round(sum(1 for i in items if i["question_type"] != "single_choice") / n, 3),
        "category_share": {k: round(v / n, 3) for k, v in sorted(cat.items())},
        "identification_point_share": round(
            sum(float(i["points"]) for i in items if i["category"] == "identify") / pts, 3),
        "type_share": {t: round(sum(1 for i in items if i["question_type"] == t) / n, 3)
                       for t in sorted({i["question_type"] for i in items})},
        "category_count": dict(sorted(cat.items())),
    }


def check_profile(summary: dict) -> list[str]:
    """Violations of TARGET (empty = inside every band)."""
    bad = []

    def band(name, value, lo_hi):
        lo, hi = lo_hi
        if not lo <= value <= hi:
            bad.append(f"{name} {value} outside [{lo}, {hi}]")

    band("stations", summary["stations"], TARGET["stations"])
    band("total_points", summary["total_points"], TARGET["total_points"])
    for key in ("items_per_station", "avg_points_per_item", "photo_share", "free_response_share",
                "single_choice_share"):
        band(key, summary[key], TARGET[key])
    for cat, lo_hi in TARGET["category_share"].items():
        band(f"category_share[{cat}]", summary["category_share"].get(cat, 0.0), lo_hi)
    band("identification_point_share", summary["identification_point_share"],
         TARGET["identification_point_share"])
    return bad
