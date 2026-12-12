"""Image-aware automated review of exact station content; never grants human approval."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import io
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from PIL import Image

from app.services.model_provider import OpenAICompatibleProvider, ModelProviderError
from app.services.rm_expanded_mocks import ROOT, SPEC_PATH

REPORT = SPEC_PATH.parent / "review.json"


def station_input(test, station):
    items = [i for i in test["items"] if i["station"] == station["number"]]
    assets = {a["url"]: a for i in items for a in i["assets"]}
    payload = {
        "test_id": test["test_id"],
        "whole_paper_profile": test["profile"],
        "station": station,
        "items": [
            {
                k: i[k]
                for k in [
                    "position",
                    "stem",
                    "question_type",
                    "choices",
                    "correct_index",
                    "reference_answer",
                    "accepted",
                    "rubric",
                    "points",
                    "spec",
                    "presentation",
                ]
                + (["key_value", "tolerance"] if i["question_type"] == "numeric" else [])
            }
            for i in items
        ],
        "figures_in_order": [{k: a[k] for k in ("alt", "sha256")} for a in assets.values()],
    }
    if test.get("timing_target"):
        payload["competition_level"] = test["level"]
        from app.services.rm_coach_mocks import STARRED

        payload["official_starred_specimen_slugs"] = sorted(STARRED)
        payload["eligibility_note"] = (
            "Transcribed from the actual official B44-B45 list: Quartz Sandstone and Arkose are UNSTARRED; Greywacke is starred. Per-specimen state_national_only records this list, not third-party lists."
        )
    if test.get("timing_target") and any(s["slug"] == "greywacke" for s in station["specimens"]):
        payload["verified_image_source"] = {
            "specimen": "greywacke",
            "image_sha256": "1472989316b769956651f96e8017fab694b78a1ace0af23d0c2fc62d07af94fe",
            "primary_source": "https://geodil.dperkins.org/h/477.html",
            "collection": "Ward's University Rock Collection #145, GeoDIL #477; Nessa Eull",
            "source_identification": "Graywacke, Mentone, California. Source describes poorly sorted sandstone with rock fragments and clay besides quartz. The painted 145 is the collection number. Do not infer metamorphic foliation from irregular fracture surfaces alone; assess supplied observations together with the documented specimen record.",
        }
    images = [
        base64.b64decode(a["url"].split(",", 1)[1])
        if a["url"].startswith("data:")
        else (ROOT / "app" / a["url"].lstrip("/")).read_bytes()
        for a in assets.values()
    ]
    normalized = []
    for raw in images:
        buffer = io.BytesIO()
        if raw.lstrip().startswith(b'<svg'):
            import cairosvg
            raw = cairosvg.svg2png(bytestring=raw)
        image = Image.open(io.BytesIO(raw)).convert("RGB")
        image.thumbnail((1400, 1400))
        image.save(buffer, format="JPEG", quality=90)
        normalized.append(buffer.getvalue())
    return payload, normalized


def input_hash(payload):
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def require_review(suite):
    saved = json.loads(REPORT.read_text()) if REPORT.exists() else {"checks": {}}
    for test in suite["tests"]:
        for station in test["stations"]:
            key = f"{test['test_id']}/station-{station['number']}"
            payload, _ = station_input(test, station)
            check = saved["checks"].get(key, {})
            if (
                check.get("input_sha256") != input_hash(payload)
                or check.get("result", {}).get("passed") is not True
                or check.get("result", {}).get("errors")
            ):
                raise ValueError(f"Missing, stale or failed automated station review: {key}")


def main():
    global SPEC_PATH, REPORT
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--only", help="optional test/station key substring")
    ap.add_argument("--series", choices=["expanded", "coach", "paper"], default="expanded")
    args = ap.parse_args()
    if args.series == "coach":
        from app.services.rm_coach_mocks import SPEC_PATH as coach_path

        SPEC_PATH, REPORT = coach_path, coach_path.parent / "review.json"
    if args.series == "paper":
        from app.services.rm_paper_mocks import SPEC_PATH as paper_path
        SPEC_PATH, REPORT = paper_path, paper_path.parent / "review.json"
    suite = json.loads(SPEC_PATH.read_text())
    saved = json.loads(REPORT.read_text()) if REPORT.exists() else {"checks": {}}
    provider = OpenAICompatibleProvider()
    if not provider.configured:
        raise SystemExit("No model provider configured")
    rules = (ROOT / "docs/season_2027/manual_scope/rocks-and-minerals.md").read_text()
    rules += (
        "\nOFFICIAL LIST FOOTNOTES AND OCTOBER 13 FAQ: Slash-paired names are interchangeable "
        "for identification. The pink/tan feldspar entry is Orthoclase/Microcline or potassium "
        "feldspar; requiring a specific polymorph is incorrect for identification. The official "
        "entry is Talc Schist (Soapstone), so accept that combined listed identification. "
        "Rock Salt/Halite and Rock Gypsum/Gypsum need not be distinguished. "
        "Quartz sandstone, arkose and greywacke photographs are independently documented "
        "specimens in their Commons source records; supplied composition observations resolve "
        "visual ambiguity. Numeric questions use a numerical tolerance of 0.01 and accept all "
        "equivalent numeric formatting; accepted strings are not used for numeric grading."
    )
    rules += (
        " Short-answer responses use a semantic grader against the reference answer and rubric. "
        "The accepted strings are examples, not an exhaustive exact-match restriction; "
        "equivalent scientific explanations receive credit. Exam balance is enforced over "
        "the entire paper (40-60% rock points), not within every station."
    )
    rules += (
        " The official 30-50% identification-point requirement also applies to the ENTIRE "
        "exam, never a single station. Whole-paper point totals are provided; never apply "
        "those two balance rules to one station in isolation. Mohs index/reference minerals "
        "refer to hardness standards, not metamorphic index minerals, when explicitly labelled Mohs."
    )
    system = (
        "Review an ORIGINAL 2027 Science Olympiad Division B Rocks and Minerals station. "
        "Competition level is provided when regional: those papers must exclude starred specimens. "
        "Otherwise these are STATE/NATIONAL practice and starred list specimens are allowed. "
        "Attached images are ordered as figures_in_order. Match specimen letters to photos. "
        "Stems, choices, presentation.context diagnostic observations and figure alt/captions are student-visible. Reference answers, "
        "accepted strings, rubrics, specs and station specimen names are PRIVATE answer-key data; "
        "never report their contents as student-visible answer leakage. "
        "Check every scientific claim, answer, accepted alias, arithmetic, stimulus sufficiency and scope. "
        "Do not invent a defect just because a question is difficult. Prefer the exact official scope "
        "over material from Division C or past years. A listed habit term must be in the limited list. "
        "Do not use prior exams as scientific authority. Report which item position has a concrete defect. "
        "Flag visual ambiguity when the provided photo PLUS diagnostic observations cannot distinguish "
        "the keyed identification. Check that no keyed answer is printed in another question or caption. "
        "Do not flag ranks that are defined on nonoverlapping property ranges or ignore supplied test results. "
        'Return JSON {"passed":bool,"errors":[{"position":int,"issue":str,"suggested_fix":str}],'
        '"warnings":[str]}. This is automated critique, not human expert sign-off.\nOFFICIAL B SCOPE:\n'
        + rules
    )
    jobs = []
    for test in suite["tests"]:
        for station in test["stations"]:
            key = f"{test['test_id']}/station-{station['number']}"
            if args.only and args.only not in key:
                continue
            payload, images = station_input(test, station)
            digest = input_hash(payload)
            inputs_dir = REPORT.parent / "review-inputs"
            inputs_dir.mkdir(parents=True, exist_ok=True)
            (inputs_dir / (digest + ".json")).write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
            existing = saved["checks"].get(key, {})
            if (
                existing.get("input_sha256") == digest
                and existing.get("result", {}).get("passed") is True
            ):
                continue
            jobs.append((key, payload, images, digest))

    def review(job):
        key, payload, images, digest = job
        for attempt in range(3):
            try:
                result = provider.generate_json_vision(
                    system,
                    json.dumps(payload, ensure_ascii=False),
                    images,
                    mime="image/jpeg",
                    timeout=75,
                ).payload
                break
            except ModelProviderError as exc:
                if attempt == 2 or not any(
                    t in str(exc) for t in ("500", "502", "503", "timed out")
                ):
                    raise
                time.sleep(2)

        return key, {
            "input_sha256": digest,
            "result": result,
            "model": provider.model,
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }

    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {pool.submit(review, j): j[0] for j in jobs}
        for future in as_completed(futures):
            try:
                key, record = future.result()
                saved["checks"][key] = record
                REPORT.write_text(json.dumps(saved, indent=2, ensure_ascii=False) + "\n")
                print(key, json.dumps(record["result"], ensure_ascii=False), flush=True)
            except Exception as exc:
                print(futures[future], type(exc).__name__, str(exc)[:200], flush=True)
    if not args.only:
        require_review(suite)


if __name__ == "__main__":
    main()
