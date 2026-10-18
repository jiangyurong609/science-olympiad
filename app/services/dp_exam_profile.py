"""Target profile for ORIGINAL Dynamic Planet (Earth's Fresh Waters) practice tests.

Measured on 2026-10-17 from the served items (`exam_items.snapshot`) of the three real 2027-hydrology
papers in prod, read-only: exam 438 (Rickards Nov 2021 B), exam 436 (UT Regional 2023), exam 374
(Test Exchange 2022, thenerdicat). The three papers differ a lot, so the bands are on RATIOS and the
real range is kept in `MEASURED`:

  exam 438  89 items  100 pts  1.12 pts/item  40 percent with a figure  19 percent single choice
  exam 436  53 items  146 pts  2.75 pts/item   4 percent with a figure  30 percent single choice
  exam 374  55 items  191 pts  3.47 pts/item   0 percent with a figure   7 percent single choice
  pooled   197 items  437 pts  2.22 pts/item  19 percent with a figure  19 percent single choice

Deliberate deviations from the pooled numbers (documented, not hidden):
- figure share is raised from 0.19 to the exam 438 level (0.40) and above, because the audit found
  hydrology figures to be the thinnest part of the real corpus (hydrographs, potentiometric maps,
  lake profiles, karst, wetlands, sedimentary structures).
- single-choice share is raised from 0.19 to about 0.5: a State-level paper is mostly multiple
  choice at 2 points, and multiple choice is the only format that is graded with no exact-match risk.
- the rest are numeric (graded with a tolerance; every numeric key is positive, because an iPhone
  decimal keypad has no minus sign) and short answers: one 'select all' item and two data-quoting
  explanations per test. Short answers are graded by the LLM against the item's reference answer and
  rubric (`answer_grading`), with an EXACT-MATCH fallback when no model is configured: with the
  fallback a prose explanation scores zero, as every short answer in the imported real papers does.
"""
from __future__ import annotations

MEASURED = {
    "classifier": "type / points / assets read directly from served snapshots (no regex)",
    "exam-438-rickards-2021-b": {"items": 89, "points": 100.0, "avg_points": 1.124, "figure_share": 0.404,
                                 "single_choice": 17, "short_answer": 71, "numeric": 1, "single_choice_share": 0.191},
    "exam-436-ut-regional-2023": {"items": 53, "points": 146.0, "avg_points": 2.755, "figure_share": 0.038,
                                  "single_choice": 16, "short_answer": 37, "numeric": 0, "single_choice_share": 0.302},
    "exam-374-test-exchange-2022": {"items": 55, "points": 191.0, "avg_points": 3.473, "figure_share": 0.0,
                                    "single_choice": 4, "short_answer": 50, "numeric": 1, "single_choice_share": 0.073},
    "pooled": {"items": 197, "points": 437.0, "avg_points": 2.218, "figure_share": 0.193, "single_choice_share": 0.188,
               "figure_items": 38},
    "real_formats_seen": ["multi-clause explain items", "labelled-diagram identification (Label the boxes)",
                          "drainage-pattern identification", "interpret-the-graph", "single-choice with 4 options",
                          "short numeric computation (porosity, hydraulic gradient)"],
}

TARGET = {
    "items": (46, 60),
    "total_points": (100.0, 140.0),
    "duration_minutes": 55,
    "avg_points_per_item": (1.9, 2.9),            # real 1.12 / 2.75 / 3.47, pooled 2.22
    "figure_share": (0.36, 0.60),                 # real 0.40 / 0.04 / 0.0, pooled 0.19 (raised on purpose)
    "single_choice_share": (0.30, 0.58),          # real pooled 0.19 (raised on purpose)
    "numeric_share": (0.20, 0.55),
    "short_answer_items": (3, 6),                 # one select-all + two rubric explanations per test
    "figures": (10, 14),
    "topic_items": {                              # items per test, weighted to the 2027 manual sections 3.a-3.k
        "hydrologic_cycle": (3, 8), "climatic_controls": (3, 7), "drainage_networks": (3, 8),
        "rivers_streams": (4, 14), "floods_hydrographs": (3, 10), "groundwater": (5, 14), "karst": (3, 7),
        "lakes": (4, 8), "wetlands": (3, 7), "paleohydrology": (3, 8), "water_quality": (3, 8),
        "measurement_maps": (3, 12),
    },
}

TOPIC_LABEL = {
    "hydrologic_cycle": "Hydrologic cycle, water budgets (3.a)",
    "climatic_controls": "Climatic controls (3.b)",
    "drainage_networks": "Drainage basins and stream networks (3.c)",
    "rivers_streams": "Fluvial processes, channels and landforms (3.d, 3.e)",
    "floods_hydrographs": "Streamflow, floods, hydrographs (3.f, 3.k.iii)",
    "groundwater": "Groundwater and aquifers (3.g)",
    "karst": "Karst (3.g.vi)",
    "lakes": "Lakes (3.h)",
    "wetlands": "Wetlands (3.h.v)",
    "paleohydrology": "Paleohydrology and sedimentary structures (3.i)",
    "water_quality": "Human impacts and water quality (3.j)",
    "measurement_maps": "Measuring and monitoring: maps, gauging (3.k)",
}


def summarize(items: list[dict]) -> dict:
    n = len(items)
    pts = sum(float(i["points"]) for i in items)
    types: dict[str, int] = {}
    topics: dict[str, int] = {}
    for i in items:
        types[i["question_type"]] = types.get(i["question_type"], 0) + 1
        topics[i["topic"]] = topics.get(i["topic"], 0) + 1
    figs = {i["scenario"] for i in items if i.get("scenario")}
    fig_items = sum(1 for i in items if i["needs_figure"])
    return {
        "items": n, "total_points": round(pts, 2), "avg_points_per_item": round(pts / n, 3),
        "figure_items": fig_items, "figure_share": round(fig_items / n, 3), "figures": len(figs),
        "single_choice_share": round(types.get("single_choice", 0) / n, 3),
        "numeric_share": round(types.get("numeric", 0) / n, 3),
        "short_answer_items": types.get("short_answer", 0),
        "type_count": dict(sorted(types.items())),
        "topic_count": dict(sorted(topics.items())),
        "points_by_value": {str(k): sum(1 for i in items if i["points"] == k) for k in sorted({i["points"] for i in items})},
    }


def check_profile(s: dict) -> list[str]:
    bad = []

    def band(name, value, lo_hi):
        lo, hi = lo_hi
        if not lo <= value <= hi:
            bad.append(f"{name} {value} outside [{lo}, {hi}]")

    for key in ("items", "total_points", "avg_points_per_item", "figure_share", "single_choice_share", "numeric_share",
                "short_answer_items", "figures"):
        band(key, s[key], TARGET[key])
    for topic, lo_hi in TARGET["topic_items"].items():
        band(f"topic[{topic}]", s["topic_count"].get(topic, 0), lo_hi)
    return bad
