"""Practice sets for the Roller Coaster B 2027 course: ten computed single-choice items per set.

Same generators as the original tests (rc_kinds_text, mc mode) with their own seeds, so the keys are computed by
`rc_course.derive` and re-derived by the independent oracle in tests/test_rc_original_tests.py (the per-item specs
are kept in data/review/rc-course-2027/practice_specs.json, never in the served items). Sets are created draft and
are labelled AI practice by the runner.
"""
from __future__ import annotations

from app.services import rc_kinds_text as kt
from app.services.dp_core import Refuse, rng_for
from app.services.rc_course import registry as reg

VERSION = "rc-practice-v1"
SETS = [
    ("rc-practice-scoring", "Roller Coaster scoring drill", "Compute Size, Time, Elevator, Loop, Run and Final Scores, break ties and compare designs.",
     ["size_score", "time_score", "elev_loop", "run_score", "final_score", "unfinished", "best_design", "tradeoff", "tiebreak", "tier"]),
    ("rc-practice-rules", "Roller Coaster rules and legality drill", "Which rule does a device break, and what does each rule say?",
     ["legality", "legality", "legality", "tier", "fact", "fact", "fact", "fact", "fact", "fact"]),
    ("rc-practice-energy-slopes", "Roller Coaster energy and slopes drill", "Speed from height, rolling versus sliding, losses, slope times and rails.",
     ["v_roll", "v_roll", "slope_accel", "slope_time", "rise_for_time", "stop_distance", "efficiency", "rail_accel", "wider_rails", "avg_speed"]),
    ("rc-practice-loops-machines", "Roller Coaster loops, forces and Elevators drill", "Minimum loop height, g-loads, levers and the work an Elevator does.",
     ["loop_min_drop", "loop_completes", "g_load", "centripetal", "lever_ima", "lever_class", "compound_ima", "effort_travel", "lift_work", "loop_completes"]),
    ("rc-practice-tuning", "Roller Coaster tuning and data drill", "Interpolate a setting, adjust after a practice run and read run statistics.",
     ["interpolate", "sensitivity_adjust", "stats", "stats", "median_timekeepers", "expected_time_score", "avg_speed", "interpolate", "sensitivity_adjust", "stats"]),
    ("rc-practice-day", "Roller Coaster competition-day drill", "The eight minutes, the median Run Time, tiers and the rules of the run.",
     ["practice_runs", "practice_runs", "median_timekeepers", "tier", "fact", "fact", "fact", "time_score", "final_score", "tiebreak"]),
]


def build_practice() -> tuple[dict, dict]:
    sets, specs = [], {}
    citations = reg.citations(reg.C.Lesson("x", "x", 0, 0, "x", []))
    taken: set[str] = set()
    for sl, title, summary, templates in SETS:
        items = []
        used_facts: set[str] = set()
        for n, name in enumerate(templates):
            for attempt in range(200):
                rng = rng_for(sl, name, n, attempt)
                try:
                    it = kt.t_fact(rng, "mc", used_facts) if name == "fact" else kt.TEMPLATES[name](rng, "mc")
                except Refuse:
                    continue
                if it["stem"] in taken:
                    continue
                taken.add(it["stem"])
                if name == "fact":
                    used_facts.add(it["spec"]["params"]["fact"])
                break
            else:
                raise RuntimeError(f"{sl}: {name} could not be generated")
            labels = {t: lbl for t, lbl in it["error_values"]}
            mis = {str(i): labels.get(c, "Check each step of the method against the rule or formula.") for i, c in enumerate(it["choices"]) if i != it["correct_index"]}
            iid = f"{sl}-{n + 1}"
            items.append({"id": iid, "prompt": it["stem"], "choices": it["choices"], "correct_index": it["correct_index"],
                          "explanation": f"{it['key_text']}. {it['explanation']}".strip(), "misconception_by_choice": mis, "figures": [],
                          "property_profile": []})
            specs[iid] = {"spec": it["spec"], "key_value": it["key_value"], "key_text": it["key_text"]}
        sets.append({"slug": sl, "title": title, "summary": summary, "practice_type": "data_interpretation", "items": items, "citations": citations})
    return {"version": VERSION, "sets": sets}, specs
