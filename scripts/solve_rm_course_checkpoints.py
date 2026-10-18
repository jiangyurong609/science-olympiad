"""Blind-solve and independently verify every checkpoint of the R&M photo-lab course.

Same two judges the exam items and `solve_lesson_checkpoints` use (a solver shown only the stem and
the choices, then a verifier shown the key), but run over the committed spec and recorded in a
report file instead of inside the lesson content. Writing `solver_check` into the content would
change its digest and make the idempotent loader treat every re-run as a new version.

The model's key is compared with the key computed from the property table. A disagreement is not
proof either is wrong; it is the signal that decides whether the item is ambiguous.

    env -u OPENAI_API_KEY -u OPENAI_COMPATIBLE_BASE_URL -u OPENAI_MODEL \\
        PYTHONPATH=. python -m scripts.solve_rm_course_checkpoints
(The shell's OPENAI_API_KEY shadows .env; unset it so the repo .env is the one that applies.)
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

from app.services.model_generation import _SOLVER_SYSTEM, _solver_verdict  # noqa: E402
from app.services.model_provider import OpenAICompatibleProvider  # noqa: E402
from scripts.solve_lesson_checkpoints import _verify  # noqa: E402

COURSE = ROOT / "data" / "review" / "rm-course-2027" / "course.json"
REPORT = ROOT / "data" / "review" / "rm-course-2027" / "solver_report.json"


# The shared solver prompt never says which way `chosen_index` counts, and in the first run every one of its
# eight disagreements was the key plus one (3 reported as 4, 1 as 2): it was answering 1-based. Say it.
ZERO_BASED = (" `chosen_index` is zero-based: the FIRST choice is 0 and the last is len(choices)-1.")


def _independent_solve(provider, stem: str, choices: list) -> dict:
    return provider.generate_json(_SOLVER_SYSTEM + ZERO_BASED,
                                  json.dumps({"stem": stem, "choices": [str(c) for c in choices]})).payload


def fingerprint(block: dict) -> str:
    """What the judges saw and what they were checked against: stem, choices, key. Ids are positional and move."""
    return hashlib.sha256(json.dumps([block["question"], block["choices"], block["correct_index"]],
                                     ensure_ascii=False).encode()).hexdigest()[:16]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args(argv)
    provider = OpenAICompatibleProvider()
    if not provider.configured:
        print("no model provider configured", file=sys.stderr)
        return 2
    course = json.loads(COURSE.read_text())
    jobs = [(lesson["slug"], b) for lesson in course["lessons"] for b in lesson["blocks"] if b["type"] == "checkpoint"]

    def judge(job):
        slug, b = job
        try:
            solved = _independent_solve(provider, b["question"], b["choices"])
            agreed, verdict = _solver_verdict(solved, b["correct_index"])
            ver = _verify(provider, b, b["question"], b["choices"], b["correct_index"], [])
            errors = ver.get("errors") or []
            passed = ver.get("passed") if isinstance(ver.get("passed"), bool) else not errors
            return {"agreed": agreed, "verdict": verdict, "solver_choice": solved.get("chosen_index"),
                    "ambiguous": bool(solved.get("ambiguous")), "verifier_passed": passed,
                    "verifier_errors": [str(e)[:200] for e in errors]}
        except Exception as exc:  # noqa: BLE001
            return {"error": f"{type(exc).__name__}: {str(exc)[:120]}"}

    rounds = []
    for n in range(1, args.rounds + 1):
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            rounds.append(list(pool.map(judge, jobs)))
        bad = sum(1 for r in rounds[-1] if "error" in r or not r["agreed"] or r["verifier_passed"] is False)
        print(f"round {n}: {bad} of {len(jobs)} objected", flush=True)
    results = []
    for i, (slug, b) in enumerate(jobs):
        per_round = [r[i] for r in rounds]
        unanimous = all("error" not in x and x["agreed"] and x["verifier_passed"] is not False for x in per_round)
        results.append({"lesson": slug, "id": b["id"], "gen": b["spec"]["gen"], "fingerprint": fingerprint(b),
                        "key": b["correct_index"], "unanimous": unanimous, "rounds": per_round})
    REPORT.write_text(json.dumps({
        "table_sha256": course["table_sha256"], "judge": "blind solver (zero-based note added) + independent verifier",
        "rounds": args.rounds, "checked": len(results), "unanimous": sum(r["unanimous"] for r in results),
        "results": results}, indent=1, ensure_ascii=False) + "\n")
    failed = [r for r in results if not r["unanimous"]]
    print(f"{len(results)} checkpoints x {args.rounds} rounds: {len(results) - len(failed)} unanimous, {len(failed)} not")
    for r in failed:
        for n, x in enumerate(r["rounds"], start=1):
            if "error" in x or not x["agreed"] or x["verifier_passed"] is False:
                print(" ", r["id"], f"round {n}", x.get("error") or x["verdict"], "|", "; ".join(x.get("verifier_errors", []))[:200])
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
