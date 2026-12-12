"""Image-aware, exact-input machine critique of corrected practice; grants no human approval."""

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import io
import json
import time
from datetime import datetime, timezone
from PIL import Image
from app.services.model_provider import OpenAICompatibleProvider
from app.services.specimen_table import ROOT
from app.services.rm_paper_expansion import SPEC_PATH as MOCKS
from app.services.rm_b086_corrected import SPEC_PATH as SOURCE

OUT = MOCKS.parent
REPORT = OUT / "review.json"


def digest(payload):
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def jobs():
    work = []
    mocks = json.loads(MOCKS.read_text())
    for test in mocks["tests"]:
        for st in test["stations"]:
            items = [i for i in test["items"] if i["station"] == st["number"]]
            p = {
                "kind": "original_2027_B",
                "test_id": test["test_id"],
                "station": st,
                "whole_paper_profile": test["profile"],
                "instructions": test["instructions"],
                "items": items,
                "section_item_count": len(items),
                "section_point_sum": sum(i["points"] for i in items),
            }
            work.append((test["test_id"] + f"/section-{st['number']}", p))
    source = json.loads(SOURCE.read_text())
    for section in sorted({i["section"] for i in source["items"]}):
        items = [
            {
                k: i[k]
                for k in (
                    "position",
                    "stem",
                    "points",
                    "question_type",
                    "choices",
                    "assets",
                    "presentation",
                    "answer_spec",
                    "reference_answer",
                    "accepted",
                    "scientific_sources",
                    "image_dependent",
                    "figure_match",
                )
            }
            for i in source["items"]
            if i["section"] == section
        ]
        p = {
            "kind": "historical_corrected_practice",
            "test_id": source["test_id"],
            "edition_note": source["edition_note"],
            "section": section,
            "items": items,
            "section_item_count": len(items),
            "section_point_sum": sum(i["points"] for i in items),
            "important": "Source-identification ambiguities are resolved by explicitly illustrative supplementary records. Do not claim those observations are recovered original measurements. The historical paper may include advanced topics outside current 2027 Division B; the two original new mocks must remain in scope.",
        }
        work.append((source["test_id"] + f"/section-{items[0]['position']}", p))
    return work


def images(payload):
    assets = {a["sha256"]: a for i in payload["items"] for a in i["assets"]}
    result = []
    for a in assets.values():
        raw = (
            base64.b64decode(a["url"].split(",", 1)[1])
            if a["url"].startswith("data:")
            else (ROOT / "app" / a["url"].lstrip("/")).read_bytes()
        )
        assert hashlib.sha256(raw).hexdigest() == a["sha256"]
        if raw.lstrip().startswith(b"<svg"):
            import cairosvg

            raw = cairosvg.svg2png(bytestring=raw)
        im = Image.open(io.BytesIO(raw)).convert("RGB")
        im.thumbnail((1500, 1500))
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=90)
        result.append(buf.getvalue())
    return result


def require_review():
    saved = json.loads(REPORT.read_text())
    adjudication_path = OUT / "review-adjudications.json"
    adjudicated = json.loads(adjudication_path.read_text()) if adjudication_path.exists() else {}
    for key, payload in jobs():
        record = saved["checks"].get(key, {})
        input_hash = digest(payload)
        if record.get("input_sha256") != input_hash:
            raise ValueError("Stale review: " + key)
        result = record.get("result", {})
        if result.get("passed") and not result.get("errors"):
            continue
        errors = result.get("errors", [])
        decisions = adjudicated.get(input_hash, {})
        if not errors:
            raise ValueError("Missing or failed review: " + key)
        for error in errors:
            decision = decisions.get(digest(error), {})
            if decision.get("rule") != "section_arithmetic" or not decision.get("reason"):
                raise ValueError("Unresolved review finding: " + key + ": " + str(error))
            # Only exact item-count/point arithmetic may be adjudicated here. Science,
            # stimulus sufficiency and grading claims still require repair and review.
            points = [item["points"] for item in payload["items"]]
            proof = decision.get("proof", {})
            if (
                proof.get("item_points") != points
                or proof.get("item_count") != len(points)
                or proof.get("point_sum") != sum(points)
                or payload.get("section_point_sum") != sum(points)
            ):
                raise ValueError("Invalid arithmetic adjudication: " + key)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--only")
    args = ap.parse_args()
    saved = json.loads(REPORT.read_text()) if REPORT.exists() else {"checks": {}}
    rules = (ROOT / "docs/season_2027/manual_scope/rocks-and-minerals.md").read_text()
    system = (
        """Critique this practice exam section, checking EVERY question, scientific key, rubric, point allocation, alias, figure pairing and stimulus sufficiency. Report only substantive scientific, stimulus-sufficiency or grading defects; do not treat wording style as a blocking error when the requested answer and allocation are unambiguous. Keep at most three warnings. Return JSON {"passed":bool,"errors":[{"position":int,"issue":str,"fix":str}],"warnings":[str]}. Private answer_spec/reference_answer/accepted/spec/source_key/provenance are NOT visible to students; stem, presentation.context, presentation.table and figure captions are visible. Pictures are in the distinct asset order from items. For historical_corrected_practice, original defective material is retained ONLY as private provenance; grade according to the explicitly corrected prompts and supplied illustrative observations. Such synthetic practice records are givens, not claimed recovered measurements; they can resolve otherwise ambiguous source photographs. Check that the corrected keys follow the provided records. Each input is ONE section: do not report missing items from another section (question 86 belongs to section 6). Global 86-item counts and point totals are validated separately in code. Old printed numbers and old section headers are private historical provenance; current position and presentation.section are the operational numbering and point labels. For original_2027_B, apply the exact official scope below; State/National starred specimens are permitted. Balance/ID share is whole-paper, not per section. All slash aliases (including Orthoclase/Microcline/potassium feldspar and Talc Schist/Soapstone) are acceptable. Labeled answers are graded separately and summed in code; point counts do not depend on model counting. Partial credit for labeled_parts follows each part rubric, including optional per-part point weights. specimen_grid is also an independent labeled scorer that adds points in code. Other written answers are semantically graded using explicit point rubrics; absence of a labeled_parts field alone is not a defect. original_stem, original_section, source_key, and proposed_reference_answer retain private legacy evidence; only current stem/presentation and answer_spec/reference_answer define this edition. Never invent a defect merely because a question is hard. Report concrete issues, including any incorrect model-proposed repair. No human SME approval is granted by this critique.
OFFICIAL CURRENT B SCOPE:
"""
        + rules
    )
    todo = []
    for key, payload in jobs():
        h = digest(payload)
        folder = OUT / "review-inputs"
        folder.mkdir(exist_ok=True)
        (folder / (h + ".json")).write_text(
            json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
        )
        r = saved["checks"].get(key, {})
        if args.only and args.only not in key:
            continue
        if r.get("input_sha256") == h and r.get("result", {}).get("passed"):
            continue
        todo.append((key, payload, h))
    provider = OpenAICompatibleProvider()

    def run(job):
        key, p, h = job
        for attempt in range(3):
            try:
                result = provider.generate_json_vision(
                    system,
                    json.dumps(p, ensure_ascii=False),
                    images(p),
                    mime="image/jpeg",
                    timeout=100,
                ).payload
                break
            except Exception as exc:
                if attempt == 2 or not any(
                    code in str(exc) for code in ("500", "502", "503", "timed out")
                ):
                    raise
                time.sleep(2 * (attempt + 1))
        return key, {
            "input_sha256": h,
            "result": result,
            "model": provider.model,
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }

    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {pool.submit(run, j): j for j in todo}
        for f in as_completed(futures):
            job = futures[f]
            try:
                key, r = f.result()
                saved["checks"][key] = r
                history = OUT / "review-history"
                history.mkdir(exist_ok=True)
                (history / (r["input_sha256"] + ".json")).write_text(json.dumps(r, indent=2))
                print(key, json.dumps(r["result"]), flush=True)
            except Exception as e:
                saved["checks"][job[0]] = {"input_sha256": job[2], "error": str(e)[:300]}
                print(job[0], str(e)[:300], flush=True)
            REPORT.write_text(json.dumps(saved, indent=2, ensure_ascii=False) + "\n")
    if not args.only:
        require_review()


if __name__ == "__main__":
    main()
