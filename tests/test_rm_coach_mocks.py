"""Coach-series invariants and true student-start serialization, without external services."""

import json

import pytest

from app.services.rm_coach_mocks import SPEC_PATH, STARRED, validate_test
from app.services import rm_exam_loader as loader


@pytest.fixture(scope="module")
def suite():
    return json.loads(SPEC_PATH.read_text())


def test_eligibility_weighting_and_pacing(suite):
    for test in suite["tests"]:
        assert validate_test(test) == []
        ids = [i for i in test["items"] if i["kind"] == "identify"]
        assert len(ids) == 32
        total = sum(i["points"] for i in test["items"])
        assert total == 144 and sum(i["points"] for i in ids) / total == pytest.approx(4 / 9)
        assert (
            sum(i["estimated_seconds"] for i in test["items"])
            + test["timing_target"]["review_buffer_seconds"]
            == 3000
        )
        assert not test["timing_target"]["student_calibrated"]
        if test["level"] == "regional":
            assert not {i["spec"]["specimen"] for i in ids} & STARRED
            assert all(
                "chemical composition" not in i["stem"] and "formula" not in i["stem"] for i in ids
            )
        assert len({i["stem"] for i in test["items"]}) == 64


def test_independent_numeric_and_figure_oracles(suite):
    # Read raw scenario data, independent of the plotting/generation functions.
    densities = []
    for test in suite["tests"]:
        numeric = [i for i in test["items"] if i["question_type"] == "numeric"]
        assert len(numeric) == 3
        for item in numeric:
            d = item["spec"]["scenario_data"]
            kind = item["spec"]["graph_kind"]
            if kind == "cooling":
                import re

                a, b = map(
                    int, re.search(r"from minute (\d+) to minute (\d+)", item["stem"]).groups()
                )
                expected = (
                    d["temperature"][d["times"].index(a)] - d["temperature"][d["times"].index(b)]
                ) / (b - a)
            elif kind == "sediment":
                expected = sum(d["V"][:2])
            else:
                expected = d["mass"][0] / d["volume"][0]
                densities.append(expected)
            assert item["key_value"] == pytest.approx(expected)
            assert item["assets"] and "Data:" in item["assets"][0]["alt"]
    assert len(set(densities)) == 3


def test_table_derived_station_keys_remain_independently_correct(suite):
    from test_rm_original_tests import _o_class_value, _o_rank, _o_separates
    from app.services.specimen_table import load_rows

    rows = load_rows()
    for test in suite["tests"]:
        labels = {sp["slug"]: sp["label"] for st in test["stations"] for sp in st["specimens"]}
        for item in test["items"]:
            spec = item["spec"]
            kind = item["kind"]
            if kind.startswith("classify_"):
                values = {s: _o_class_value(spec["axis"], rows[s]) for s in spec["listed"]}
                answers = [s for s in spec["listed"] if values[s] == spec["value"]]
                if kind == "classify_one":
                    assert spec["listed"][item["correct_index"]] == answers[0]
                else:
                    assert item["reference_answer"] == ", ".join(labels[s] for s in answers)
            elif kind == "rank":
                order = _o_rank(spec["axis"], [rows[s] for s in spec["listed"]])
                if spec["direction"] == "decreasing":
                    order = order[::-1]
                assert item["reference_answer"] == ", ".join(labels[s] for s in order)
            elif kind == "explain":
                assert all(
                    _o_separates(k, rows[spec["a"]], rows[spec["b"]]) for k in spec["valid_keys"]
                )
                assert all(":" in a for a in item["accepted"])


def test_student_receives_station_context_and_tiebreakers_but_no_keys(client, student_token, suite):
    from app.core.database import SessionLocal
    from app.models.entities import Event, Exam
    from unittest.mock import patch

    with SessionLocal() as db:
        event = Event(
            slug="rocks-and-minerals-b-2027", name="Rocks and Minerals", division="B", season=2027
        )
        db.add(event)
        db.flush()
        result = loader.load_test(db, event, suite["tests"][0], suite["meta"])
        exam = db.get(Exam, result["exam_id"])
        exam.published = True
        eid = exam.id
        db.commit()
    # No actual storage/network: production signs storage keys through this same resolver.
    with patch("app.services.media_storage.playback_urls", side_effect=lambda keys: {key: "https://example.org/retained/" + key for key in keys}):
        response = client.post(
            f"/api/exams/{eid}/start", headers={"Authorization": f"Bearer {student_token}"}
        )
    assert response.status_code == 200, response.text
    questions = response.json()["questions"]
    assert (
        len(questions) == 64
        and "written practice" in questions[0]["presentation"]["section"].lower()
    )
    assert all(q["presentation"]["section"] for q in questions)
    assert sum(q["presentation"]["tiebreaker"] for q in questions) == 3
    assert sum(q["estimated_seconds"] for q in questions) == 2720
    assert all(
        not {"answer_spec", "reference_answer", "accepted", "rubric", "spec"} & set(q)
        for q in questions
    )


def test_reviewed_grading_and_stimulus_regressions(suite):
    """Prevent actual review defects from returning in future regenerations."""
    for test in suite["tests"]:
        for item in test["items"]:
            assert "talcum" not in item["stem"].lower()
            assert "conclusion/calculation" not in item["rubric"]
            if item["kind"] == "explain":
                assert not {"grade", "metamorphic_grade"} & set(item["spec"]["valid_keys"])
            if item["kind"] == "identify" and item["spec"]["specimen"] in {
                "garnet-schist",
                "serpentinite",
            }:
                assert "schist" not in item["accepted"] and "serpentine" not in item["accepted"]
                assert "Accept any of: serpentine," not in item["rubric"]
                assert "garnet schist, schist" not in item["rubric"]
