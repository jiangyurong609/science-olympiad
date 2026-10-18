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


def main() -> int:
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
            return {"lesson": slug, "id": b["id"], "gen": b["spec"]["gen"], "agreed": agreed, "verdict": verdict,
                    "solver_choice": solved.get("chosen_index"), "key": b["correct_index"],
                    "ambiguous": bool(solved.get("ambiguous")), "verifier_passed": passed,
                    "verifier_errors": errors, "verifier_warnings": ver.get("warnings") or []}
        except Exception as exc:  # noqa: BLE001
            return {"lesson": slug, "id": b["id"], "error": f"{type(exc).__name__}: {str(exc)[:120]}"}

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(judge, jobs))
    REPORT.write_text(json.dumps({"table_sha256": course["table_sha256"], "checked": len(results), "results": results},
                                 indent=1, ensure_ascii=False) + "\n")
    errors = [r for r in results if "error" in r]
    dis = [r for r in results if "error" not in r and not r["agreed"]]
    vfail = [r for r in results if "error" not in r and r["verifier_passed"] is False]
    print(f"{len(results)} checkpoints judged: {len(errors)} judge errors, {len(dis)} solver disagreements, "
          f"{len(vfail)} verifier objections")
    for r in dis + vfail:
        print(" ", r["id"], r.get("verdict"), "key", r.get("key"), "solver", r.get("solver_choice"),
              "|", "; ".join(str(e)[:100] for e in r.get("verifier_errors", [])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
