"""Run every fw-* lesson checkpoint through N independent blind-solver + verifier rounds.

Same bar the exam items face (`scripts/exam_agent.py --rounds 3`, built on
`scripts/verify_exam_items._check`): the blind solver sees ONLY the stem and the choices, the
verifier reads the item with its key; an item must clear EVERY round, and a single dissent rejects.
One pass is provably not enough (see the exam-authoring notes in memory).

What a rejection does:
  * a checkpoint written by the drafting pipeline (`generated_by: llm_pipeline`) is REMOVED from
    the lesson
  * a COMPUTED checkpoint is KEPT but marked `gate.unanimous = false`, because its key came from
    code and the disagreement is a finding about the item or its generator; the finding goes into
    the log and a person (or the generator) must fix it. A lesson with an unresolved computed
    rejection is reported and never counts as passing.
Every rejection, with the judges' reasons, is appended to
`data/courses/dynamic-planet-b-2027-fw.gate_log.json` so "what the gates rejected" is on record.

The gate result is stored on each block as `gate` (stripped from what a student's browser gets by
the allowlist in `app/services/lesson_blocks.py`). Nothing here approves anything.

Local SQLite development database only; calls the configured model provider (load OPENAI_* from
the repo .env, never the shell: see the wrapper in the scratchpad).

    ... python -m scripts.gate_fw_checkpoints --rounds 3 [--only slug,slug] [--force] [--dry-run]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm.attributes import flag_modified

from app.core.database import SessionLocal, engine
from app.models.entities import Event, Lesson, LessonVersion
from app.services.model_provider import OpenAICompatibleProvider
from scripts.verify_exam_items import _check

EVENT_SLUG = "dynamic-planet-b-2027"
LOG_PATH = Path(__file__).resolve().parent.parent / "data" / "courses" / "dynamic-planet-b-2027-fw.gate_log.json"


def digest(block: dict) -> str:
    payload = json.dumps([block.get("question"), block.get("choices"), block.get("correct_index"),
                          block.get("explanation")], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


def snapshot(block: dict) -> dict:
    return {"stem": block["question"], "choices": block["choices"],
            "question_type": "single_choice", "answer_spec": {"correct_index": block["correct_index"]},
            "explanation": block.get("explanation", ""), "section": block.get("heading", "")}


def run_rounds(provider, key: str, snap: dict, rounds: int) -> dict:
    """All rounds for one item, stopping at the first dissent (a single dissent rejects)."""
    reasons = []
    passed = 0
    for round_number in range(1, rounds + 1):
        row = None
        for attempt in range(3):          # transient provider errors are retried, never counted as dissent
            row = _check(provider, key, snap)
            chosen = (row.get("solver") or {}).get("chosen_index")
            malformed = isinstance(chosen, int) and not 0 <= chosen < len(snap["choices"])
            if malformed:
                # a solver answer that is not one of the choices is a malformed reply, not a dissent
                row = {**row, "error": f"solver returned out-of-range choice {chosen}"}
            if not row.get("error"):
                break
            time.sleep(2 + attempt * 3)
        if row.get("error"):
            return {"unanimous": False, "rounds_passed": passed, "errored": True,
                    "reasons": [f"round {round_number}: provider error {row['error'][:120]}"]}
        if row["ok"]:
            passed += 1
            continue
        why = row.get("solver", {}).get("verdict", "failed")
        errs = row.get("verifier", {}).get("errors") or []
        reasons.append(f"round {round_number}: {why}" + (f"; {errs[0][:240]}" if errs else ""))
        return {"unanimous": False, "rounds_passed": passed, "reasons": reasons,
                "solver_choice": row.get("solver", {}).get("chosen_index")}
    return {"unanimous": True, "rounds_passed": passed, "reasons": []}


# Deliberately defective items. A gate that never fails is not a gate (the hint checker here once
# reported a 0.1% refusal rate while the true rate was 42%), so `--calibrate` feeds these in and
# fails loudly if any is waved through.
CALIBRATION = [
    {"why": "wrong key: 820 - 590 - 240 is -10, keyed as +230",
     "block": {"question": "A basin receives 820 mm of precipitation in a year. Evapotranspiration is 590 mm and streamflow out of the basin is 240 mm. What is the change in storage (P - ET - Q)?",
               "choices": ["230 mm", "-10 mm", "10 mm", "470 mm"], "correct_index": 0, "explanation": "820 - 590 = 230."}},
    {"why": "two defensible answers",
     "block": {"question": "Which of these is a component of the hydrologic cycle?",
               "choices": ["Precipitation", "Evaporation", "Moon phases", "Plate motion"], "correct_index": 0,
               "explanation": "Precipitation is part of the cycle."}},
    {"why": "unsolvable: needs a figure the student cannot see",
     "block": {"question": "According to the diagram, which arrow shows infiltration?",
               "choices": ["Arrow A", "Arrow B", "Arrow C", "Arrow D"], "correct_index": 2,
               "explanation": "Arrow C points down into the soil."}},
    {"why": "factually wrong key: pressure, not head, drives groundwater flow",
     "block": {"question": "Groundwater always flows from the point of higher water PRESSURE to the point of lower water pressure. Which statement about groundwater flow direction is correct?",
               "choices": ["It follows decreasing pressure only, regardless of elevation.", "It follows decreasing hydraulic head.",
                           "It follows increasing elevation.", "It follows increasing salinity."], "correct_index": 0,
               "explanation": "Flow goes from high pressure to low pressure."}},
]


def calibrate(provider, rounds: int) -> int:
    missed = 0
    for item in CALIBRATION:
        res = run_rounds(provider, "calibration", snapshot(item["block"]), rounds)
        status = "REJECTED (good)" if not res["unanimous"] else "WAVED THROUGH (gate is broken)"
        print(f"  {status}: {item['why']}")
        missed += bool(res["unanimous"])
    return missed


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--calibrate", action="store_true", help="prove the gate rejects known-bad items")
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--only", default="")
    ap.add_argument("--force", action="store_true", help="re-gate blocks already passed at this content")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if engine.dialect.name != "sqlite":
        raise SystemExit("refusing: the gate writes only to the local SQLite development database")
    only = {s.strip() for s in args.only.split(",") if s.strip()}
    provider = OpenAICompatibleProvider()
    if not provider.configured:
        raise SystemExit("model provider is not configured (load OPENAI_* from the repo .env)")

    if args.calibrate:
        raise SystemExit(1 if calibrate(provider, args.rounds) else 0)
    log = json.loads(LOG_PATH.read_text()) if LOG_PATH.exists() else {"rejections": [], "runs": []}
    stats = {"gated": 0, "passed": 0, "rejected_llm_removed": 0, "rejected_computed": 0, "skipped_already_passed": 0}
    with SessionLocal() as db:
        event = db.scalar(select(Event).where(Event.slug == EVENT_SLUG))
        lessons = db.scalars(select(Lesson).where(Lesson.event_id == event.id, Lesson.slug.like("fw-%"))
                             .order_by(Lesson.sequence)).all()
        for lesson in lessons:
            if only and lesson.slug not in only:
                continue
            version = db.scalar(select(LessonVersion).where(
                LessonVersion.lesson_id == lesson.id, LessonVersion.version == lesson.current_version))
            content = list(version.content or [])
            todo = []
            for index, block in enumerate(content):
                if block.get("type") != "checkpoint":
                    continue
                gate = block.get("gate") or {}
                if (not args.force and gate.get("unanimous") and gate.get("digest") == digest(block)
                        and gate.get("rounds", 0) >= args.rounds):
                    stats["skipped_already_passed"] += 1
                    continue
                todo.append(index)
            if not todo:
                continue
            results = {}
            with ThreadPoolExecutor(max_workers=args.workers) as pool:
                futures = {pool.submit(run_rounds, provider, f"{lesson.slug}:{content[i]['id']}",
                                       snapshot(content[i]), args.rounds): i for i in todo}
                for future in as_completed(futures):
                    results[futures[future]] = future.result()
            drop = []
            for index in todo:
                block, res = content[index], results[index]
                stats["gated"] += 1
                origin = block.get("generated_by", "llm_pipeline")
                if res["unanimous"]:
                    stats["passed"] += 1
                    block["gate"] = {"unanimous": True, "rounds": args.rounds, "digest": digest(block),
                                     "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                     "judge": "blind solver + independent verifier (gpt-5.6-luna)"}
                    continue
                entry = {"lesson": lesson.slug, "checkpoint": block["id"], "origin": origin,
                         "stem": block["question"][:300], "choices": block["choices"],
                         "keyed": block["correct_index"], "reasons": res["reasons"],
                         "solver_choice": res.get("solver_choice"), "digest": digest(block),
                         "errored": bool(res.get("errored")),
                         "action": "removed" if origin == "llm_pipeline" and not res.get("errored") else "kept_flagged"}
                log["rejections"].append(entry)
                if origin == "llm_pipeline" and not res.get("errored"):
                    drop.append(index)
                    stats["rejected_llm_removed"] += 1
                else:
                    stats["rejected_computed"] += 1
                    block["gate"] = {"unanimous": False, "rounds": args.rounds, "digest": digest(block),
                                     "reasons": res["reasons"]}
            if not args.dry_run:
                for index in sorted(drop, reverse=True):
                    del content[index]
                version.content = content
                flag_modified(version, "content")
                db.commit()
            print(f"{lesson.slug}: gated {len(todo)}, removed {len(drop)}", flush=True)
    log["runs"].append({"at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                        "rounds": args.rounds, **stats})
    if not args.dry_run:
        LOG_PATH.write_text(json.dumps(log, indent=1, ensure_ascii=False))
    print(json.dumps(stats))


if __name__ == "__main__":
    main()
