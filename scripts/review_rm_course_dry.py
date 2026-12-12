"""Run the agentic lesson reviewer over the committed R&M photo-lab spec WITHOUT touching any database.

`scripts.agentic_course_review` reads lessons from the database and, with --apply, writes automated
ReviewDecision rows. This runs the same reviewer (`review_lesson`, the same prompt and the same student's-eye view
of each block) on the spec file and keeps the full findings in a report, so a finding can be read in full, fixed
in the builder, and re-run. It never writes a review decision.

    env -u OPENAI_API_KEY -u OPENAI_COMPATIBLE_BASE_URL -u OPENAI_MODEL \\
        PYTHONPATH=. python -m scripts.review_rm_course_dry [--rounds 1]
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.services.model_provider import OpenAICompatibleProvider  # noqa: E402
from app.services.rm_course_loader import served_blocks  # noqa: E402
from scripts.agentic_course_review import _score_checkpoints, review_lesson  # noqa: E402

COURSE = ROOT / "data" / "review" / "rm-course-2027" / "course.json"
REPORT = ROOT / "data" / "review" / "rm-course-2027" / "reviewer_report.json"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--rounds", type=int, default=1)
    ap.add_argument("--only", default=None, help="substring of a lesson slug")
    args = ap.parse_args(argv)
    provider = OpenAICompatibleProvider()
    if not provider.configured:
        print("no model provider configured", file=sys.stderr)
        return 2
    course = json.loads(COURSE.read_text())
    event = SimpleNamespace(name="Rocks and Minerals", division="B")
    lessons = [l for l in course["lessons"] if not args.only or args.only in l["slug"]]

    def review(lesson):
        version = SimpleNamespace(content=served_blocks(lesson["blocks"]))
        try:
            payload = review_lesson(provider, event, SimpleNamespace(title=lesson["title"], summary=lesson["summary"]), version)
            checks = _score_checkpoints(payload, version)
            verdict = payload["verdict"]
            if checks["mismatched"] and verdict == "approve":
                verdict = "revise"
            return {"lesson": lesson["slug"], "verdict": verdict, "checks": checks,
                    "factual_errors": payload.get("factual_errors") or [],
                    "unanswerable_checkpoints": payload.get("unanswerable_checkpoints") or [],
                    "summary": payload.get("summary"),
                    "checkpoint_answers": payload.get("checkpoint_answers") or [],
                    "missed": [b.get("heading") for b, a in zip([x for x in served_blocks(lesson["blocks"]) if x["type"] == "checkpoint"],
                                                                 payload.get("checkpoint_answers") or [])
                               if a.get("chosen_index") != b["correct_index"]]}
        except Exception as exc:  # noqa: BLE001
            return {"lesson": lesson["slug"], "verdict": "error", "error": f"{type(exc).__name__}: {str(exc)[:120]}"}

    rounds = []
    for n in range(args.rounds):
        with ThreadPoolExecutor(max_workers=8) as pool:
            rounds.append(list(pool.map(review, lessons)))
        counts = {}
        for r in rounds[-1]:
            counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1
        print(f"round {n + 1}: {counts}", flush=True)
    REPORT.write_text(json.dumps({"table_sha256": course["table_sha256"], "rounds": rounds}, indent=1, ensure_ascii=False) + "\n")
    last = rounds[-1]
    for r in last:
        if r["verdict"] != "approve":
            print(f"\n[{r['verdict']}] {r['lesson']}  keys missed: {r.get('checks', {}).get('mismatched')} {r.get('missed') or ''}")
            for e in r.get("factual_errors", []):
                print("   factual:", str(e)[:400])
            for e in r.get("unanswerable_checkpoints", []):
                print("   unanswerable:", str(e)[:300])
            if r.get("summary"):
                print("   summary:", str(r["summary"])[:300])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
