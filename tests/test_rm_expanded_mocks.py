"""Independent keys, official scope and end-to-end exposure checks for the new papers."""

import base64
import copy
import hashlib
import io
import json

import pytest
from PIL import Image
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.entities import Base, Event, Exam, ExamItem
from app.services import rm_exam_loader
from app.services.rm_expanded_mocks import SPEC_PATH, validate_test
from app.services.specimen_table import load_rows


@pytest.fixture(scope="module")
def suite():
    return json.loads(SPEC_PATH.read_text())


def test_point_weighting_and_rock_mineral_balance(suite):
    for test in suite["tests"]:
        assert validate_test(test) == []
        items = test["items"]
        total = sum(i["points"] for i in items)
        ids = sum(i["points"] for i in items if i["category"] == "identify")
        rocks = sum(i["points"] for i in items if i["station"] <= 4)
        assert 0.30 <= ids / total <= 0.50
        assert 0.40 <= rocks / total <= 0.60
        assert test["level"] == "state_national"
        assert test["profile"]["total_points"] == total
        assert "State/National" in test["title"]


def test_station_keys_with_the_existing_independent_oracle(suite):
    from test_rm_original_tests import (
        test_every_key_is_rederived_from_the_table_by_an_independent_path,
        _o_ref_name,
        LABEL_FOR_KEY,
    )

    rows = load_rows()
    reduced = copy.deepcopy(suite)
    for test in reduced["tests"]:
        test["items"] = [i for i in test["items"] if i["kind"] != "data_interpretation"]
        for item in test["items"]:
            if item["kind"] == "identify":
                # The original oracle predates the slash-name FAQ; test those aliases below.
                item["accepted"] = [_o_ref_name(rows[item["spec"]["specimen"]])]
            elif item["kind"] == "explain":
                assert len(item["reference_answer"].split()) > 3
                assert all(":" in answer for answer in item["accepted"])
                item["reference_answer"] = LABEL_FOR_KEY[item["spec"]["primary_key"]]
    facts = json.loads(
        (SPEC_PATH.parents[2] / "rocks_minerals/concept_facts_2027.json").read_text()
    )
    test_every_key_is_rederived_from_the_table_by_an_independent_path(
        reduced, rows, {f["id"]: f for f in facts["facts"]}
    )


def test_numeric_keys_are_recomputed_from_the_visible_measurements(suite):
    for test in suite["tests"]:
        numbers = [i for i in test["items"] if i["question_type"] == "numeric"]
        assert len(numbers) == 3
        for item in numbers:
            data = item["spec"]["scenario_data"]
            if "V" in data:
                expected = data["V"][0] + data["V"][1]
            elif "mass" in data:
                expected = data["mass"] / (data["after"] - data["before"])
            else:
                expected = data["after"] - data["before"]
            assert item["key_value"] == pytest.approx(expected)
            assert str(expected).rstrip("0").rstrip(".") in item["reference_answer"]
            raw = base64.b64decode(item["assets"][0]["url"].split(",", 1)[1])
            assert hashlib.sha256(raw).hexdigest() == item["assets"][0]["sha256"]
            assert Image.open(io.BytesIO(raw)).format == "PNG"
            for value in data.values():
                for number in value if isinstance(value, list) else [value]:
                    assert str(number) in item["assets"][0]["alt"]


def test_official_identification_aliases_and_required_diagnostics(suite):
    rows = load_rows()
    for test in suite["tests"]:
        for item in test["items"]:
            if item["kind"] != "identify":
                continue
            slug = item["spec"]["specimen"]
            assert slug != "sandstone-sedimentary"
            assert rows[slug]["usable"] and item["assets"]
            allowed = set(rows[slug]["accept"]) | {
                part.lower().strip() for part in rows[slug]["list_name"].split("/")
            }
            allowed.add(
                rows[slug]["list_name"]
                .split("/")[0]
                .split("(")[0]
                .strip()
                .lower()
                .replace(" group", "")
            )
            assert set(item["accepted"]) <= allowed
            if slug in {"syenite", "tuff", "diatomite", "willemite", "bornite", "magnesite"}:
                assert (
                    "Test result:" in item["stem"]
                    or "Supplied diagnostic information:" in item["stem"]
                )


def test_scope_independence_and_no_missing_stimuli(suite):
    from app.services.scoring import is_figure_missing
    from app.services.rm_exam_assembler import concept_conflict

    facts = json.loads(
        (SPEC_PATH.parents[2] / "rocks_minerals/concept_facts_2027.json").read_text()
    )
    facts = {f["id"]: f for f in facts["facts"]}
    for test in suite["tests"]:
        assert len([i for i in test["items"] if i["kind"] == "data_interpretation"]) == 12
        for item in test["items"]:
            assert not is_figure_missing(item["stem"], item["assets"])
            if item["kind"] == "recall_concept":
                assert item["spec"]["fact_id"] not in {
                    "asbestos",
                    "grade-def",
                    "ripples",
                    "coal-rank-top",
                }
                assert (
                    concept_conflict(
                        facts[item["spec"]["fact_id"]], [x for x in test["items"] if x is not item]
                    )
                    is None
                )
    question_sets = [
        {i["stem"] for i in t["items"] if i["kind"] != "identify"} for t in suite["tests"]
    ]
    assert len(set.intersection(*question_sets)) < 15


def test_loader_keeps_figures_numeric_keys_and_student_start_gate(suite):
    from app.services.student_visibility import can_start_new_attempt
    from app.services.scoring import score_response
    from types import SimpleNamespace

    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        event = Event(
            slug="rocks-and-minerals-b-2027", name="Rocks and Minerals", season=2027, division="B"
        )
        db.add(event)
        db.flush()
        for test in suite["tests"]:
            result = rm_exam_loader.load_test(db, event, test, suite["meta"])
            exam = db.get(Exam, result["exam_id"])
            assert not exam.published
            assert exam.disposition == "machine_practice"
            exam.published = True
            assert can_start_new_attempt(db, exam)[0]
            snaps = db.query(ExamItem).filter_by(exam_id=exam.id).order_by(ExamItem.position).all()
            assert len(snaps) == len(test["items"])
            for item, snapshot in zip(test["items"], snaps):
                assert snapshot.snapshot["assets"] == item["assets"]
                if item["question_type"] == "numeric":
                    q = SimpleNamespace(
                        question_type="numeric", answer_spec=snapshot.snapshot["answer_spec"]
                    )
                    assert score_response(q, {"text": str(item["key_value"])})[0]
                    assert not score_response(q, {"text": str(item["key_value"] + 1)})[0]
    engine.dispose()


def test_storage_transport_preserves_reviewed_hashes_without_persisting_expiring_urls(suite):
    item = next(i for i in suite["tests"][0]["items"] if i["question_type"] == "numeric")
    before = copy.deepcopy(item)
    digest = item["assets"][0]["sha256"]
    key = f"exam-assets/rm-2027/{digest}.png"
    actual = rm_exam_loader._stored_assets(item, {"asset_storage_keys": {digest: key}})
    assert actual[0]["storage_key"] == key
    assert actual[0]["sha256"] == digest
    assert "url" not in actual[0]
    assert item == before
    # Normal static photographs continue through the old transport.
    photo = next(i for i in suite["tests"][0]["items"] if i["kind"] == "identify")
    assert rm_exam_loader._stored_assets(photo, {}) == photo["assets"]
    digest = suite["meta"]["photo_map"]["oolitic-limestone"]["sha256"]
    credits = rm_exam_loader.photo_credits(
        suite["tests"][1],
        suite["meta"]["photo_map"],
        {digest: "exam-assets/rm-2027/reviewed-photo.jpg"},
    )
    assert credits["oolitic-limestone"]["storage_key"].endswith("/reviewed-photo.jpg")
    assert "url" not in credits["oolitic-limestone"]
