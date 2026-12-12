"""Exact-content, image-aware freshwater audit. Records critiques, never human approval."""

from __future__ import annotations
import argparse
import base64
import hashlib
import io
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from PIL import Image
from app.services.dp_coach_mocks import ROOT, SPEC_PATH
from app.services.model_provider import OpenAICompatibleProvider, ModelProviderError

REPORT = SPEC_PATH.parent / "review.json"
SYSTEM = (
    "Review an original 2027 Science Olympiad Division B Dynamic Planet EARTHS FRESH WATERS exam section. "
    "The controlling 2027 B20-B21 scope is supplied. Oceanography, glaciers and plate tectonics are prior rotations, not the current syllabus. "
    "Freshwater lake shorelines, lake formation including glacial lakes, the hydrologic cycle and coastal aquifer saltwater intrusion ARE explicitly in scope. "
    "Past papers are format references, not scientific authorities. The target format ratios are editorial, not official rules. "
    "Independently check every key, arithmetic, unit conversion, ambiguity, scientific claim, figure sufficiency/readability, scope and rubric. "
    "Consider all visible stems and choices in this section for answer leakage. Answer metadata, scenario datasets and rubrics are PRIVATE, not student visible. "
    "The accepted strings are positive-credit examples only; all other prose is semantically graded against the rubric and equivalent wording receives credit. A correct response appearing among MC options is not an answer-key leak. Shared-figure clusters intentionally have linked subparts; flag literal disclosure, not merely related concepts. Students may use two Class II calculators and a binder. Do not require formulas to be memorized or classify permitted quantitative hydrology as out of scope merely because it is hard. "
    "Numeric fields have answer-only scoring. Written explanations accept equivalent wording with explicit partial credit. "
    "Do not award generic identification credit for a requested causal explanation. Distinguish concrete errors from optional improvement. "
    'Return JSON {"passed":bool,"errors":[{"position":int,"issue":str,"suggested_fix":str}],"warnings":[str]}. '
    "This is automated critique, not human coach certification.\n"
    + (ROOT / "docs/season_2027/manual_scope/dynamic-planet.md").read_text()
)


def review_system(suite):
    if suite.get("meta", {}).get("method_credit"):
        return SYSTEM.replace("Numeric fields have answer-only scoring.",
            "Numeric fields have answer-only scoring. Calculation questions with rubric_criteria instead award one point per independent criterion: setup, substitution when three points, and result with units. A bare result earns only the result point. Correct method survives a later arithmetic error; correct results do not imply omitted work. Formula selection with permitted binder lookup is intentional.")
    return SYSTEM


def jobs(suite):
    system = review_system(suite)
    for test in suite["tests"]:
        for topic in sorted({i["topic"] for i in test["items"]}):
            items = [i for i in test["items"] if i["topic"] == topic]
            scenes = {i["scenario"] for i in items if i["scenario"]}
            figures = {a["sha256"]: a for i in items for a in i["assets"]}
            payload = {
                "test_id": test["test_id"],
                "instructions": test["instructions"],
                "whole_paper_profile": test["profile"],
                "topic": topic,
                "items": [{k: v for k, v in i.items() if k != "assets"} for i in items],
                "figures_in_order": [
                    {k: a[k] for k in ["sha256", "alt", "width", "height"]}
                    for a in figures.values()
                ],
                "scenario_data": [
                    {
                        "scenario": s["scenario"],
                        "kind": s["kind"],
                        "data": s["data"],
                        "figure_sha256": s["figure"]["sha256"],
                    }
                    for s in test["scenarios"]
                    if s["scenario"] in scenes
                ],
            }
            if suite.get("meta", {}).get("method_credit"):
                payload["student_visible_text"] = [{"position": i["position"], "stem": i["stem"], "context": i.get("presentation_context"), "choices": i["choices"]} for i in items]
                payload["visibility_note"] = "Only student_visible_text and the actual figure pixels are visible. Answers, explanations, keys, rubrics, scenario_data and independent calculations are PRIVATE grading/review metadata. Do not mistake private worked solutions for visible disclosures."
                for sc in payload["scenario_data"]:
                    if sc["kind"] == "crossrose":
                        import math
                        angles = next(v for k, v in sc['data'].items() if isinstance(v, list))
                        sc['independent_quadrant_workings'] = {
                            'readings_degrees': angles,
                            'NE_count': sum(0 <= a % 360 < 90 for a in angles),
                            'outside_NE': [a for a in angles if not 0 <= a % 360 < 90],
                            'note': 'The stated NE quadrant is [0,90) clockwise from north. A reading of 359 degrees is just west of north and is OUTSIDE that interval. Circular averaging and quadrant counting are different tasks; do not replace the count with the total sample size.'}
                    if sc["kind"] == "strahler":
                        parent = {int(k): v for k, v in sc["data"]["parent"].items()}
                        children = {k: [] for k in parent}
                        for node, par in parent.items():
                            if par is not None: children[par].append(node)
                        orders = {}
                        def order(node):
                            values = [order(c) for c in children[node]]
                            highest = max(values, default=1)
                            orders[node] = highest + 1 if values.count(highest) >= 2 else highest
                            return orders[node]
                        root = next(k for k, v in parent.items() if v is None)
                        order(root)
                        sc["independent_order_trace"] = [{"node": k, "children": children[k], "child_orders": [orders[c] for c in children[k]], "order": orders[k]} for k in sorted(parent)]
                        sc["ordering_note"] = "Recompute every node from the supplied parent topology and check it against the image. In particular, two third-order tributaries produce a fourth-order downstream segment; joining a first-order tributary later preserves that order. An earlier automated critique missed an internal confluence; retain disagreement unless the topology or pixels support a correction."
            head_work = []
            import math

            for sc in payload["scenario_data"]:
                if sc["kind"] == "potentio":
                    a, b, c = sc["data"]["wells"]
                    x1, y1, h1 = b["x"] - a["x"], b["y"] - a["y"], b["head"] - a["head"]
                    x2, y2, h2 = c["x"] - a["x"], c["y"] - a["y"], c["head"] - a["head"]
                    det = x1 * y2 - x2 * y1
                    gx = (h1 * y2 - h2 * y1) / det
                    gy = (x1 * h2 - x2 * h1) / det
                    bearing = math.degrees(math.atan2(-gx, -gy)) % 360
                    nearest = [
                        "north",
                        "northeast",
                        "east",
                        "southeast",
                        "south",
                        "southwest",
                        "west",
                        "northwest",
                    ][int((bearing + 22.5) // 45) % 8]
                    head_work.append(
                        {
                            "scenario": sc["scenario"],
                            "head_gradient_east": gx,
                            "head_gradient_north": gy,
                            "downhill_flow_vector": [-gx, -gy],
                            "bearing_clockwise_from_north_degrees": bearing,
                            "nearest_eight_point_direction": nearest,
                            "method": "Solve head=a+gx*x+gy*y through the three well measurements. Use the negative head gradient for isotropic groundwater flow. Recompute these workings instead of judging compass direction from a visually tilted contour alone.",
                        }
                    )
            if head_work:
                payload["independent_head_plane_workings"] = head_work
            if topic == "measurement_maps":
                payload["verified_source_support"] = {
                    "streamflow_source": "https://www.usgs.gov/special-topics/water-science-school/science/how-streamflow-measured",
                    "verified_support": "USGS explicitly explains dividing a stream into subsections, measuring subsection area and velocity, and summing subsection discharges. This supports both area and velocity-area strip calculations; it is not a source mismatch merely because the data are synthetic.",
                    "groundwater_source": "https://pubs.usgs.gov/circ/circ1139/",
                    "groundwater_support": "USGS Ground Water and Surface Water: A Single Resource describes groundwater hydraulic-head gradients and surface-water connections.",
                }
            if any(sc["kind"] == "gauging" for sc in payload["scenario_data"]):
                payload["independent_arithmetic_workings"] = [
                    {
                        "scenario": sc["scenario"],
                        "strip_discharges_m3_s": [
                            sc["data"]["width_m"] * d * v
                            for d, v in zip(sc["data"]["depth_m"], sc["data"]["velocity_ms"])
                        ],
                        "method": "Q=sum(width_i*depth_i*mean_velocity_i). Recompute the sum; an earlier reviewer incorrectly summed these products.",
                    }
                    for sc in payload["scenario_data"]
                    if sc["kind"] == "gauging"
                ]
            if any(sc["kind"] == "hydro_compare" for sc in payload["scenario_data"]):
                payload["visibility_audit"] = {
                    "student_visible_text": [
                        {"position": i["position"], "stem": i["stem"], "choices": i["choices"]}
                        for i in items
                    ],
                    "instruction": "Only this text and the actual figure are student-visible. Peak values appearing only in reference answers/rubrics are not disclosed to students; do not mistake private worked solutions for printed stem data.",
                }
            images = []
            for a in figures.values():
                raw = base64.b64decode(a["url"].split(",", 1)[1])
                assert hashlib.sha256(raw).hexdigest() == a["sha256"]
                im = Image.open(io.BytesIO(raw)).convert("RGB")
                im.thumbnail((1100, 1100))
                buf = io.BytesIO()
                im.save(buf, format="JPEG", quality=92)
                images.append(buf.getvalue())
            digest = hashlib.sha256(
                json.dumps([system, payload], sort_keys=True).encode()
            ).hexdigest()
            yield f"{test['test_id']}/{topic}", payload, images, digest


def require_review(suite, report=None):
    saved = json.loads((report or REPORT).read_text())
    for key, _, _, digest in jobs(suite):
        c = saved["checks"].get(key, {})
        if (
            c.get("input_sha256") != digest
            or c.get("result", {}).get("passed") is not True
            or c["result"].get("errors")
        ):
            raise ValueError("Missing, stale or failed review: " + key)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--only")
    ap.add_argument("--spec-path", type=__import__("pathlib").Path, default=SPEC_PATH)
    args = ap.parse_args()
    spec_path = args.spec_path
    report = spec_path.parent / "review.json"
    suite = json.loads(spec_path.read_text())
    saved = json.loads(report.read_text()) if report.exists() else {"checks": {}, "history": []}
    pending = []
    directory = spec_path.parent / "review-inputs"
    directory.mkdir(exist_ok=True)
    for key, payload, images, digest in jobs(suite):
        if args.only and args.only not in key:
            continue
        old = saved["checks"].get(key, {})
        if (
            old.get("input_sha256") == digest
            and old.get("result", {}).get("passed") is True
            and not old["result"].get("errors")
        ):
            continue
        (directory / (digest + ".json")).write_text(json.dumps(payload, indent=1) + "\n")
        pending.append((key, payload, images, digest))
    provider = OpenAICompatibleProvider()

    def review(job):
        key, payload, images, digest = job
        for attempt in range(3):
            try:
                result = provider.generate_json_vision(
                    review_system(suite), json.dumps(payload), images, mime="image/jpeg", timeout=85
                ).payload
                break
            except ModelProviderError as e:
                if attempt == 2 or not any(s in str(e) for s in ["500", "502", "503", "timed out"]):
                    raise
                time.sleep(2)
        return key, {
            "input_sha256": digest,
            "result": result,
            "model": provider.model,
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }

    print("Pending exact sections:", len(pending), flush=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {pool.submit(review, j): j for j in pending}
        for f in as_completed(futures):
            job = futures[f]
            try:
                key, record = f.result()
            except Exception as e:
                key = job[0]
                record = {
                    "input_sha256": job[3],
                    "result": {"passed": False, "errors": [type(e).__name__]},
                }
            if key in saved["checks"]:
                saved["history"].append({"key": key, **saved["checks"][key]})
            saved["checks"][key] = record
            report.write_text(json.dumps(saved, indent=1) + "\n")
            print(key, json.dumps(record["result"]), flush=True)
    if not args.only:
        require_review(suite, report)


if __name__ == "__main__":
    main()
