"""Meaningful invariants for the freshwater teaching and assessment revision."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from app.services import lesson_blocks
from app.services.fw_course.revision_2027 import UNITS, revise_blocks

ROOT = Path(__file__).resolve().parent.parent


def artifacts():
    base = json.loads((ROOT / "data/courses/dynamic-planet-b-2027-fw.bundle.json").read_text())
    revised = json.loads((ROOT / "data/courses/dynamic-planet-b-2027-revision.json").read_text())
    exams = json.loads((ROOT / "data/review/dp-generated-hydrology/tests.json").read_text())
    return base, revised, exams


def test_existing_checkpoint_meanings_and_saved_ids_survive_revision():
    base, revised, _ = artifacts()
    for old, new in zip(base["lessons"], revised["lessons"]):
        before = {b["id"]: b for b in old["blocks"] if b["type"] == "checkpoint"}
        after = {b["id"]: b for b in new["blocks"] if b["type"] == "checkpoint"}
        assert all(after[k] == v for k, v in before.items())
        assert not lesson_blocks.ungradeable_checkpoints(new["blocks"])


def test_visual_training_uses_unseen_data_and_independently_correct_keys():
    # Reuse the independently implemented mathematical oracle, never the generator.
    from test_dp_original_tests import oracle
    _, revised, exams = artifacts()
    exam_files = {s["figure_file"] for t in exams["tests"] for s in t["scenarios"]}
    for scenario in revised["visual_scenarios"]:
        item = scenario["items"][0]
        assert scenario["figure_file"] not in exam_files
        assert oracle(scenario["kind"], item["ask"], scenario["data"], item["stem"], item) == item["key_value"]
    assert len(revised["visual_scenarios"]) == 12


def test_student_gets_the_figure_but_no_derivation_or_review_answers():
    _, revised, _ = artifacts()
    visual = next(b for lesson in revised["lessons"] for b in lesson["blocks"] if b.get("images") and b["type"] == "checkpoint")
    safe = lesson_blocks.student_safe(visual, 0)
    assert safe["images"] == visual["images"]
    assert not {"correct_index", "explanation", "derivation", "gate", "misconception_by_choice"}.intersection(safe)


def test_reading_is_assigned_for_every_lesson_and_links_exist():
    _, revised, _ = artifacts()
    assert len(revised["lessons"]) == 35
    assert {lesson["unit_slug"] for lesson in revised["lessons"]} == set(UNITS)
    for lesson in revised["lessons"]:
        reading = next(b for b in lesson["blocks"] if b["type"] == "reading")
        safe = lesson_blocks.student_safe(reading, 1)
        assert safe["resources"] and not safe["empty"]
        for resource in reading["resources"]:
            if resource["url"].startswith("/static/"):
                assert (ROOT / "app" / resource["url"].lstrip("/").split("#")[0]).is_file()


def test_rebuilding_preserves_the_reviewed_lesson_content():
    base, revised, _ = artifacts()
    visuals = {lesson["slug"]: next(b for b in lesson["blocks"] if b.get("generated_by") == "fw_visual_transfer_v1")
               for lesson in revised["lessons"] if any(b.get("generated_by") == "fw_visual_transfer_v1" for b in lesson["blocks"])}
    seen = set()
    for old, new in zip(base["lessons"], revised["lessons"]):
        assert revise_blocks(old, visuals, anchor=old["unit_slug"] not in seen) == new["blocks"]
        assert revise_blocks(new, visuals, anchor=old["unit_slug"] not in seen) == new["blocks"]
        seen.add(old["unit_slug"])


def test_release_refuses_stale_or_missing_review(monkeypatch, tmp_path):
    from scripts import review_fw_revision as review
    _, revised, exams = artifacts()
    path = tmp_path / "review.json"
    path.write_text('{"checks":{}}')
    monkeypatch.setattr(review, "REPORT", path)
    with pytest.raises(ValueError, match="Missing, stale, or failed review"):
        review.require_review(revised, exams)
    # A favorable review about another input never certifies changed content.
    key = review.review_jobs(revised, exams)[0][0]
    path.write_text(json.dumps({"checks": {key: {"input_sha256": "wrong", "result": {"passed": True}}}}))
    with pytest.raises(ValueError, match="stale"):
        review.require_review(copy.deepcopy(revised), exams)
