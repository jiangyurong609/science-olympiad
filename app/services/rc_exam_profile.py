"""Target profile for the ORIGINAL Roller Coaster B 2027 practice tests.

THERE IS NO REAL WRITTEN PAPER for this event. The 2027 manual describes a build, a tuned run and a scoresheet (rules
1, 4, 5); the only questions teams face are the supervisor's questions about their own device (rule 2.f). So the
profile cannot be measured from past papers the way the Dynamic Planet profile was. It is DEFINED from the rules:

- the topics are the 2027 scope list (docs/season_2027/division_b_scope.json: energy, rolling, losses, target-time control, loops,
  Elevators, tuning, repeatability, rules) grouped into eight sections, weighted by where the score is: the four-part
  Run Score (rule 5.c) and the rules that govern it get the largest share, then the physics that decides the run;
- 30 to 42 items of about 45 minutes, single choice at 2 points and computed numeric answers at 3 to 4 points, because
  a numeric answer is graded with a tolerance and no model is needed;
- about a quarter of the items read a drawn figure (a calibration table, a run log, a side profile, a lever, a
  scoresheet): reading data is what tuning to a Target Time needs on the day.

These tests are practice for the rules and the physics, not a mock of a real paper, and every exam title says so.
"""
from __future__ import annotations

MEASURED = {
    "source": "none: the 2027 Roller Coaster B manual has no written test; the profile is defined from the rules (see module docstring)",
}

TARGET = {
    "items": (32, 42),
    "total_points": (85.0, 125.0),
    "duration_minutes": 45,
    "avg_points_per_item": (2.2, 3.3),
    "figure_share": (0.2, 0.45),
    "single_choice_share": (0.3, 0.6),
    "numeric_share": (0.4, 0.7),
    "short_answer_items": (0, 0),
    "figures": (5, 8),
    "topic_items": {
        "scoring": (9, 15), "rules_build": (3, 7), "energy_rolling": (3, 6), "slopes_time": (3, 6), "loops_forces": (3, 6),
        "elevators": (2, 5), "tuning": (3, 6), "analysis_strategy": (3, 8),
    },
}

TOPIC_LABEL = {
    "scoring": "Scoring: Size, Time, Elevator, Loop and the Final Score (rules 5.a-5.i)",
    "rules_build": "Build rules, safety and tiers (rules 2, 3, 5.h, 6)",
    "energy_rolling": "Energy, rolling balls and losses",
    "slopes_time": "Slopes, speed and run time",
    "loops_forces": "Loops, curves and g-forces (rule 3.k)",
    "elevators": "Levers, pulleys and Elevators (rule 3.j)",
    "tuning": "Tuning to a Target Time (rules 4.c, 4.e)",
    "analysis_strategy": "Build log, data analysis and competition day (rules 4.d-4.m)",
}
SECTION_ORDER = list(TOPIC_LABEL)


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
        "items": n, "total_points": round(pts, 2), "avg_points_per_item": round(pts / n, 3), "figure_items": fig_items,
        "figure_share": round(fig_items / n, 3), "figures": len(figs),
        "single_choice_share": round(types.get("single_choice", 0) / n, 3), "numeric_share": round(types.get("numeric", 0) / n, 3),
        "short_answer_items": types.get("short_answer", 0), "type_count": dict(sorted(types.items())), "topic_count": dict(sorted(topics.items())),
        "points_by_value": {str(k): sum(1 for i in items if i["points"] == k) for k in sorted({i["points"] for i in items})},
    }


def check_profile(s: dict) -> list[str]:
    bad = []

    def band(name, value, lo_hi):
        lo, hi = lo_hi
        if not lo <= value <= hi:
            bad.append(f"{name} {value} outside [{lo}, {hi}]")

    for key in ("items", "total_points", "avg_points_per_item", "figure_share", "single_choice_share", "numeric_share", "short_answer_items", "figures"):
        band(key, s[key], TARGET[key])
    for topic, lo_hi in TARGET["topic_items"].items():
        band(f"topic[{topic}]", s["topic_count"].get(topic, 0), lo_hi)
    return bad
