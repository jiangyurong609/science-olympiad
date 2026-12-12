"""Record actual automated scientific and visual checks; never grant human review.

Three blind image solver + keyed image verifier rounds for each new visual check.
Scientific critique covers added cases and changed written exam questions/rubrics.
Results cache by exact input hash, including figure bytes. A dissent blocks release.
"""
from __future__ import annotations

import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "data/review/dp-2027-revision-review.json"


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def review_visual(provider, block):
    paths = [ROOT / "app" / image["url"].lstrip("/") for image in block["images"]]
    images = [p.read_bytes() for p in paths]
    results = []
    for number in range(1, 4):
        # Explicit index labels avoid a solver reporting the rank/figure label as
        # the answer index. A prior flood item returned the correct year in its
        # reasoning but the wrong index, so that ambiguous protocol was repaired.
        indexed = block["id"] == "fw-floods-recurrence-intervals-visual-transfer"
        solved = provider.generate_json_vision(
            "Independently solve this Science Olympiad freshwater question from the attached figure and choices. "
            "You have no answer key. Check units, axis labels, and ambiguity. Return JSON "
            '{"chosen_index":int,"ambiguous":bool,"insufficient":bool,"reason":str}.',
            canonical({"question": block["question"], "choices":
                       [{"chosen_index": i, "text": text} for i, text in enumerate(block["choices"])]
                       if indexed else block["choices"],
                       "response_instruction": "chosen_index is the ZERO-BASED index of the selected choice, never a year, rank, or figure label."}), images).payload
        verified = provider.generate_json_vision(
            "Independently verify the science, figure readability, answer key, and explanation for this Division B "
            "freshwater question. A different defensible answer or unreadable required label is an error. "
            'Return JSON {"passed":bool,"errors":[str],"warnings":[str]}.',
            canonical({k: block[k] for k in ["question", "choices", "correct_index", "explanation"]}), images).payload
        ok = (solved.get("chosen_index") == block["correct_index"]
              and not solved.get("ambiguous") and not solved.get("insufficient")
              and verified.get("passed") is True and not verified.get("errors"))
        results.append({"round": number, "solver": solved, "verifier": verified, "passed": ok})
        if not ok:
            break
    return {"passed": len(results) == 3 and all(r["passed"] for r in results), "rounds": results}


def critique(provider, payload):
    system = ("Review original teaching or assessment for the 2027 Science Olympiad Division B Earth's Fresh Waters event. "
        "Check scientific accuracy, scope, assumptions, numerical work, and whether the answer fully addresses the prompt. "
        "For rubrics, check fair partial credit and acceptance of scientifically equivalent answers. Do not treat old tests "
        "as scientific authority. Flag actual defects separately from optional enrichment. "
        'Return JSON {"passed":bool,"errors":[str],"warnings":[str]}.')
    if payload.get("figure_urls"):
        return provider.generate_json_vision(system, canonical(payload),
            [(ROOT / "app" / url.lstrip("/")).read_bytes() for url in payload["figure_urls"]]).payload
    return provider.generate_json(system, canonical(payload)).payload


def review_jobs(revision, exams):
    jobs = []
    for lesson in revision["lessons"]:
        for block in lesson["blocks"]:
            if block.get("science_correction"):
                jobs.append((f"{lesson['slug']}-science-correction", "science", block, block))
            if block.get("generated_by") == "fw_visual_transfer_v1":
                payload = {"block": block, "image_hashes": [hashlib.sha256(
                    (ROOT / "app" / img["url"].lstrip("/")).read_bytes()).hexdigest() for img in block["images"]]}
                if block["id"] == "fw-floods-recurrence-intervals-visual-transfer":
                    payload["solver_protocol"] = "explicit_zero_based_choice_objects_v2"
                jobs.append((block["id"], "visual", block, payload))
            elif block.get("revision") == revision["revision"] and block["type"] == "worked_example":
                jobs.append((block["id"], "science", block, block))
    for test in exams["tests"]:
        for item in test["items"]:
            if ((item["kind"] == "potentio" and item["ask"] == "darcy")
                    or (item["kind"] == "paleoflood" and item["ask"] == "thickest")):
                sc = next(s for s in test["scenarios"] if s["scenario"] == item["scenario"])
                payload = {"item": item, "data": sc["data"], "figure_urls": [sc["figure"]["url"]]}
                jobs.append((f"{test['test_id']}-science-correction-{item['position']}", "science", payload, payload))
        written = [{k: item[k] for k in ["position", "stem", "answer", "rubric", "explanation", "scenario"]}
                   for item in test["items"] if item.get("response_format")]
        for start in range(0, len(written), 6):
            payload = {"items": written[start:start + 6]}
            needed = {i["scenario"] for i in payload["items"] if i["scenario"]}
            payload["figures"] = [{"scenario": s["scenario"], "data": s["data"]}
                                  for s in test["scenarios"] if s["scenario"] in needed]
            payload["figure_urls"] = [s["figure"]["url"] for s in test["scenarios"] if s["scenario"] in needed]
            jobs.append((f"{test['test_id']}-written-{start}", "science", payload, payload))
    return jobs


def require_review(revision, exams):
    saved = json.loads(REPORT.read_text())
    for key, kind, value, payload in review_jobs(revision, exams):
        digest = hashlib.sha256(canonical(payload).encode()).hexdigest()
        record = saved["checks"].get(key, {})
        result = record.get("result", {})
        if record.get("input_sha256") != digest or result.get("passed") is not True or result.get("errors"):
            raise ValueError(f"Missing, stale, or failed review: {key}")
        if kind == "visual" and not (len(result.get("rounds", [])) == 3
                                      and all(r.get("passed") for r in result["rounds"])):
            raise ValueError(f"Three unanimous visual rounds required: {key}")
    return saved


def main():
    from dotenv import dotenv_values
    config = dotenv_values(ROOT / ".env")
    for key in ["OPENAI_API_KEY", "OPENAI_COMPATIBLE_BASE_URL", "OPENAI_MODEL"]:
        os.environ[key] = str(config.get(key) or "")
    from app.services.model_provider import OpenAICompatibleProvider
    provider = OpenAICompatibleProvider()
    if not provider.configured:
        raise SystemExit("Configured model provider required; no results were invented")
    revision = json.loads((ROOT / "data/courses/dynamic-planet-b-2027-revision.json").read_text())
    exams = json.loads((ROOT / "data/review/dp-generated-hydrology/tests.json").read_text())
    saved = json.loads(REPORT.read_text()) if REPORT.exists() else {"checks": {}}
    jobs = review_jobs(revision, exams)
    pending = []
    for key, kind, value, payload in jobs:
        digest = hashlib.sha256(canonical(payload).encode()).hexdigest()
        if saved["checks"].get(key, {}).get("input_sha256") == digest:
            continue
        pending.append((key, kind, value, digest))
    print(f"Reviewing {len(pending)} changed inputs; {len(jobs)-len(pending)} exact cached checks", flush=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(review_visual if kind == "visual" else critique, provider, value): (key, kind, digest)
                   for key, kind, value, digest in pending}
        for future in as_completed(futures):
            key, kind, digest = futures[future]
            try:
                result = future.result()
            except Exception as exc:
                # Errors carry no response body or credentials.
                result = {"passed": False, "errors": [type(exc).__name__]}
            if key in saved["checks"]:
                saved.setdefault("history", []).append({"id": key, **saved["checks"][key]})
            saved["checks"][key] = {"kind": kind, "input_sha256": digest, "result": result,
                                    "model": provider.model, "checked_at": datetime.now(timezone.utc).isoformat()}
            REPORT.write_text(json.dumps(saved, indent=1, ensure_ascii=False) + "\n")
            print(key, "PASS" if result.get("passed") and not result.get("errors") else "FAIL",
                  str(result.get("errors", ""))[:300], flush=True)
    active = {key for key, *_ in jobs}
    failed = [k for k, v in saved["checks"].items() if k in active and
              (v["result"].get("passed") is not True or v["result"].get("errors"))]
    print("Failed:", failed, flush=True)
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
