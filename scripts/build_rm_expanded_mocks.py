"""Build/check new 2027 papers or add ONE reviewed paper to production without replacing old exams.

generate/check do not use a database. Production writes require --apply and the explicit
SOPLAT_PROD_WRITE opt-in; publish also requires SOPLAT_PROD_EXPOSE. The saved station review
must match the exact content hash. No student attempt is created by this tool.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor

import httpx
from sqlalchemy.orm import Session

from app.models.entities import AuditLog, Event, Exam
from app.services import rm_exam_loader as loader
from app.services.rm_expanded_mocks import SPEC_PATH, generate_suite, validate_test


def store_inline_assets(test, namespace="rm-2027"):
    """Upload reviewed bytes privately; persist keys and mint fresh links per request."""
    from google.cloud import storage
    from google.api_core.exceptions import PreconditionFailed
    from app.core.config import get_settings
    from app.services.media_storage import playback_url

    os.environ["ARTIFACT_STORE_BACKEND"] = "gcs"
    os.environ["ARTIFACT_STORE_BUCKET"] = "soplat-artifacts-video-agent-493605"
    os.environ["GCS_SIGNING_SERVICE_ACCOUNT"] = "696895430749-compute@developer.gserviceaccount.com"
    get_settings.cache_clear()
    bucket = storage.Client(project="video-agent-493605").bucket(
        os.environ["ARTIFACT_STORE_BUCKET"]
    )
    assets = {
        a["sha256"]: a for i in test["items"] for a in i["assets"] if a["url"].startswith("data:")
    }
    keys = {}
    for digest, asset in assets.items():
        raw = base64.b64decode(asset["url"].split(",", 1)[1])
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("Embedded figure differs from its reviewed hash")
        extension = "png" if asset["content_type"] == "image/png" else "jpg"
        key = f"exam-assets/{namespace}/{digest}.{extension}"
        try:
            bucket.blob(key).upload_from_string(
                raw, content_type=asset["content_type"], if_generation_match=0
            )
        except PreconditionFailed:
            pass  # Content-addressed objects are immutable; verify the existing bytes below.
        response = httpx.get(playback_url(key), timeout=30)
        response.raise_for_status()
        if hashlib.sha256(response.content).hexdigest() != digest:
            raise ValueError("Served object differs from reviewed figure bytes")
        keys[digest] = key
    return keys


def check_live_assets(suite, test):
    urls = {
        a["url"]: a for i in test["items"] for a in i["assets"] if not a["url"].startswith("data:")
    }

    def check(asset):
        response = httpx.get("https://science-olympiad.com" + asset["url"], timeout=30)
        response.raise_for_status()
        if hashlib.sha256(response.content).hexdigest() != asset["sha256"]:
            raise ValueError("Live figure bytes differ from reviewed figure")
        return asset["url"]

    with ThreadPoolExecutor(max_workers=6) as pool:
        return len(list(pool.map(check, urls.values())))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=["generate", "check", "prepare", "publish"])
    ap.add_argument("--test-id")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--series", choices=["expanded", "coach", "paper"], default="expanded")
    args = ap.parse_args(argv)
    spec_path, generate, validate = SPEC_PATH, generate_suite, validate_test
    if args.series == "coach":
        from app.services import rm_coach_mocks as coach

        spec_path, generate, validate = coach.SPEC_PATH, coach.generate_suite, coach.validate_test
    if args.series == "paper":
        from app.services import rm_paper_mocks as paper
        spec_path, generate, validate = paper.SPEC_PATH, paper.generate_suite, paper.validate_test
    if args.command == "generate":
        suite = generate()
        spec_path.parent.mkdir(parents=True, exist_ok=True)
        spec_path.write_text(json.dumps(suite, indent=1, ensure_ascii=False) + "\n")
    suite = json.loads(spec_path.read_text())
    for test in suite["tests"]:
        errors = validate(test)
        if errors:
            raise ValueError(errors)
    if args.command in {"generate", "check"}:
        print(
            json.dumps(
                [{k: t[k] for k in ["test_id", "profile"]} for t in suite["tests"]], indent=2
            )
        )
        return
    if not args.test_id:
        raise ValueError("Choose exactly one --test-id")
    test = next(t for t in suite["tests"] if t["test_id"] == args.test_id)
    if not args.apply:
        print(
            json.dumps(
                {
                    "action": "dry_run",
                    "command": args.command,
                    "test_id": args.test_id,
                    "questions": len(test["items"]),
                    "published": args.command == "publish",
                }
            )
        )
        return
    if os.environ.get("SOPLAT_PROD_WRITE") != "1":
        raise ValueError("SOPLAT_PROD_WRITE=1 is required")
    if args.command == "publish" and os.environ.get("SOPLAT_PROD_EXPOSE") != "1":
        raise ValueError("SOPLAT_PROD_EXPOSE=1 is required")
    from scripts import review_rm_expanded_mocks as review

    review.REPORT = spec_path.parent / "review.json"
    review.require_review(suite)
    if args.series == "paper":
        calibration = json.loads((spec_path.parent / "grading-calibration.json").read_text())
        if (not calibration.get("passed") or calibration.get("spec_sha256") != hashlib.sha256(spec_path.read_bytes()).hexdigest()):
            raise ValueError("Missing, stale or failed grading calibration")
    figures = check_live_assets(suite, test)
    stored_keys = store_inline_assets(test)
    from scripts.release_rm_station_exam import connect
    from app.services.student_visibility import can_start_new_attempt

    engine = connect()
    with Session(engine) as db:
        event = db.get(Event, 61)
        if not event or event.slug != "rocks-and-minerals-b-2027" or event.division != "B":
            raise ValueError("Unexpected production event identity")
        existing = loader.find_existing(db, event, test["test_id"])
        if any(
            (e.blueprint or {}).get("generated_original", {}).get("spec_sha256")
            != loader.spec_sha256(test)
            for e in existing
        ):
            raise ValueError("An existing paper has different content; refuse to replace it")
        result = loader.load_test(
            db, event, test, {**suite["meta"], "asset_storage_keys": stored_keys}
        )
        eid = result.get("exam_id") or result["exam_ids"][0]
        exam = db.get(Exam, eid)
        if args.command == "publish":
            exam.published = True
            exam.blueprint = {
                **exam.blueprint,
                "automated_station_review": str(
                    spec_path.parent.relative_to(spec_path.parents[3]) / "review.json"
                ),
            }
            if not can_start_new_attempt(db, exam)[0]:
                raise ValueError("Student start gate refused paper")
            db.add(
                AuditLog(
                    actor_user_id=None,
                    action="rm_expanded_2027_exam_published",
                    entity_type="exam",
                    entity_id=str(eid),
                    details={
                        "test_id": args.test_id,
                        "spec_sha256": loader.spec_sha256(test),
                        "figure_urls_verified": figures,
                        "human_sme_approved": False,
                        "rollback": f"SOPLAT_PROD_WRITE=1 python -m scripts.retire_rm_paper_mock --exam-id {eid} --apply" if args.series == "paper" else f"retire_test(test_id={test['test_id']!r})",
                    },
                )
            )
        db.commit()
        result.update(
            {
                "exam_id": eid,
                "published": exam.published,
                "figures_checked": figures,
                "stored_figures_checked": len(stored_keys),
            }
        )
        print(json.dumps(result, indent=2))
    engine.dispose()


if __name__ == "__main__":
    main()
