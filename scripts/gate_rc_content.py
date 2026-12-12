"""Blind-solve and independently verify every Roller Coaster course checkpoint, practice item and original-quiz item.

Three unanimous rounds (the bar of docs: scripts/exam_agent.py --rounds 3): per round a BLIND SOLVER sees only the
stem and choices (or the stem alone for a numeric item) and an INDEPENDENT VERIFIER sees the item with its key and
explanation. Both are given the verbatim 2027 Roller Coaster B rules text, because rule-lookup items cannot be solved
from general knowledge. Any dissent in any round is an objection.

Figure items: the judges are text-only, so a figure item is judged from the figure's DATA table (the same numbers the
picture prints), not from the pixels. The report says so; a human still has to look at the figure.

    env -u OPENAI_API_KEY -u OPENAI_COMPATIBLE_BASE_URL -u OPENAI_MODEL PYTHONPATH=. python -m scripts.gate_rc_content [--rounds 3]
(the shell's OPENAI_API_KEY shadows the repo .env; unset it so the .env key applies. Nothing is printed of any key.)

It writes data/review/rc-course-2027/solver_report.json and changes no content and no database.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.services.model_provider import OpenAICompatibleProvider  # noqa: E402

OUT = ROOT / "data" / "review" / "rc-course-2027"
REPORT = OUT / "solver_report.json"
RULES = (ROOT / "docs" / "season_2027" / "manual_scope" / "roller-coaster.md").read_text()

SOLVER_CHOICE = ("You are an INDEPENDENT solver of Science Olympiad Division B Roller Coaster questions. You receive ONLY a stem and its answer "
                 "choices, never the key. Solve it yourself. The official 2027 rules text is below; rule questions must be answered from it, and where the "
                 "stem gives a formula or a convention (g = 9.8 m/s^2, I = 2/5 m r^2, 'round down') use it. `chosen_index` is zero-based (the FIRST choice is 0). "
                 'Return strict JSON {"chosen_index": int, "ambiguous": bool, "insufficient": bool}. Set ambiguous if two choices are defensible.\n\nRULES TEXT:\n' + RULES)
SOLVER_NUMERIC = ("You are an INDEPENDENT solver. You receive ONLY a numeric question stem, never the key. Compute the answer yourself, carefully, "
                  "using the conventions in the stem. The official 2027 rules text is below. Return strict JSON "
                  '{"answer": number, "ambiguous": bool, "insufficient": bool}; give just the number in the unit the stem asks for.\n\nRULES TEXT:\n' + RULES)
VERIFIER = ("You are an independent Science Olympiad assessment verifier reviewing ONE item for a Division B student (grades 7-9). Check: (1) every factual "
            "statement in the stem, key and explanation is correct under the official 2027 rules text below and standard physics; (2) the key is the single best "
            "answer, no second defensible choice; (3) the explanation justifies the key; (4) the item is answerable from what the stem gives. Arithmetic: "
            "recompute any number. Return strict JSON {\"passed\": bool, \"errors\": [str], \"warnings\": [str]}; put anything that would score a correct "
            "student wrong in errors. Be terse; no errors means an empty list.\n\nRULES TEXT:\n" + RULES)
ZERO_BASED = ""


def figure_text(kind: str, data: dict) -> str:
    """The numbers the picture prints, labelled the way the picture labels them (the judges cannot see pixels)."""
    if kind == "lever":
        return f"Figure: a lever bar drawn to scale. Fulcrum at {data['f']} cm, Load at {data['l']} cm, Effort at {data['e']} cm (positions along the bar)."
    if kind == "scoresheet":
        return "Figure: stacked bars, one per run, labelled with points: " + "; ".join(
            f"{r['name']}: Size {r['parts'][0]}, Time {r['parts'][1]}, Elevator {r['parts'][2]}, Loop {r['parts'][3]}" for r in data["runs"])
    if kind == "calib":
        return "Figure: calibration points (setting mm, Run Time s): " + ", ".join(f"({x} mm, {t} s)" for x, t in data["points"])
    if kind == "runlog":
        return f"Figure: practice runs 1..{len(data['runs'])} Run Times (s): {data['runs']}; the Target Time line is {data['target_s']} s."
    if kind == "envelope":
        return f"Figure: side and front views of the device with labeled dimensions: height {data['h_cm']} cm, width {data['w_cm']} cm, length {data['l_cm']} cm."
    if kind == "profile":
        return (f"Figure: side profile with labeled points: Release center height {data['H0']} cm, Loop bottom {data['yb']} cm, "
                f"Loop top (center path) {data['yb'] + 2 * data['Rc_cm']} cm.")
    if kind == "loopgeom":
        return f"Figure: circular Loop with inside radius {data['R_cm']} cm and labeled loop height {data['H_cm']} cm from the POI at the bottom."
    if kind == "segments":
        return "Figure: one bar of the Run Time split into parts (seconds): " + ", ".join(f"{n} {t} s" for n, t in data["segments"]) + f"; Target Time {data['target_s']} s."
    return "Data printed in the figure: " + json.dumps(data, ensure_ascii=False)


def collect() -> list[dict]:
    items = []
    course = json.loads((OUT / "course.json").read_text())
    for l in course["lessons"]:
        for b in l["blocks"]:
            if b["type"] == "checkpoint":
                items.append({"id": b["id"], "kind": "lesson", "stem": b["question"], "choices": b["choices"], "key": b["correct_index"], "explanation": b["explanation"]})
    practice = json.loads((OUT / "practice.json").read_text())
    for s in practice["sets"]:
        for it in s["items"]:
            items.append({"id": it["id"], "kind": "practice", "stem": it["prompt"], "choices": it["choices"], "key": it["correct_index"], "explanation": it["explanation"]})
    spec = json.loads((ROOT / "data" / "review" / "rc-original-tests" / "tests.json").read_text())
    for t in spec["tests"]:
        sc = {s["scenario"]: s for s in t["scenarios"]}
        for it in t["items"]:
            stem = it["stem"]
            fig = bool(it["needs_figure"])
            if fig:
                stem += "\n" + figure_text(sc[it["scenario"]]["kind"], sc[it["scenario"]]["data"])
            items.append({"id": f"{t['test_id']}-{it['position']}", "kind": "exam", "figure": fig, "stem": stem,
                          "choices": it["choices"] if it["question_type"] == "single_choice" else None,
                          "key": it["correct_index"] if it["question_type"] == "single_choice" else it["answer"], "key_text": it["key_text"],
                          "tolerance": it.get("tolerance"), "explanation": it["explanation"]})
    return items


def fingerprint(it: dict) -> str:
    return hashlib.sha256(json.dumps([it["stem"], it["choices"], it["key"]], ensure_ascii=False).encode()).hexdigest()[:16]


def judge(provider, it: dict) -> dict:
    """One solver call and one verifier call; a transport error (429, timeout) is retried with backoff, never counted as an objection."""
    import time
    last = {}
    for attempt in range(6):
        last = _judge_once(provider, it)
        if "error" not in last:
            return last
        time.sleep(5 * (attempt + 1))
    return last


def _judge_once(provider, it: dict) -> dict:
    try:
        if it["choices"] is not None:
            solved = provider.generate_json(SOLVER_CHOICE, json.dumps({"stem": it["stem"], "choices": it["choices"]}, ensure_ascii=False)).payload
            agreed = (not solved.get("ambiguous")) and (not solved.get("insufficient")) and solved.get("chosen_index") == it["key"]
            verdict = "agrees" if agreed else f"solver chose {solved.get('chosen_index')} (key {it['key']}) ambiguous={solved.get('ambiguous')} insufficient={solved.get('insufficient')}"
            key_text = it["choices"][it["key"]]
        else:
            solved = provider.generate_json(SOLVER_NUMERIC, json.dumps({"stem": it["stem"]}, ensure_ascii=False)).payload
            got = solved.get("answer")
            tol = max(float(it["tolerance"] or 0), 0.012 * abs(float(it["key"])))
            try:
                agreed = abs(float(got) - float(it["key"])) <= tol and not solved.get("ambiguous") and not solved.get("insufficient")
            except (TypeError, ValueError):
                agreed = False
            verdict = "agrees" if agreed else f"solver answered {got} (key {it['key']})"
            key_text = str(it.get("key_text") or it["key"])
        ver = provider.generate_json(VERIFIER, json.dumps({"stem": it["stem"], "choices": it["choices"], "keyed_answer": key_text,
                                                           "explanation": it["explanation"]}, ensure_ascii=False)).payload
        errors = [str(e)[:240] for e in (ver.get("errors") or []) if str(e).strip()]
        passed = (ver.get("passed") is not False) and not errors
        return {"agreed": bool(agreed), "verdict": verdict, "verifier_passed": passed, "verifier_errors": errors}
    except Exception as exc:  # noqa: BLE001
        return {"error": f"{type(exc).__name__}: {str(exc)[:120]}"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--only", default=None, help="substring of an item id")
    args = ap.parse_args(argv)
    provider = OpenAICompatibleProvider()
    if not provider.configured:
        print("no model provider configured", file=sys.stderr)
        return 2
    items = [i for i in collect() if not args.only or args.only in i["id"]]
    rounds = []
    for n in range(1, args.rounds + 1):
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            rounds.append(list(pool.map(lambda it: judge(provider, it), items)))
        bad = sum(1 for r in rounds[-1] if "error" in r or not r["agreed"] or not r["verifier_passed"])
        print(f"round {n}: {bad} of {len(items)} objected", flush=True)
    results = []
    for i, it in enumerate(items):
        per = [r[i] for r in rounds]
        unanimous = all("error" not in x and x["agreed"] and x["verifier_passed"] for x in per)
        results.append({"id": it["id"], "kind": it["kind"], "figure_item_judged_from_data_table": bool(it.get("figure")), "fingerprint": fingerprint(it),
                        "unanimous": unanimous, "rounds": per})
    REPORT.write_text(json.dumps({"judge": "blind solver + independent verifier, each given the verbatim 2027 rules text", "rounds": args.rounds,
                                  "checked": len(results), "unanimous": sum(r["unanimous"] for r in results), "results": results},
                                 indent=1, ensure_ascii=False) + "\n")
    failed = [r for r in results if not r["unanimous"]]
    print(f"{len(results)} items x {args.rounds} rounds: {len(results) - len(failed)} unanimous, {len(failed)} not")
    for r in failed:
        for n, x in enumerate(r["rounds"], start=1):
            if "error" in x or not x["agreed"] or not x["verifier_passed"]:
                print(" ", r["id"], f"round {n}", x.get("error") or x["verdict"], "|", "; ".join(x.get("verifier_errors", []))[:240])
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
