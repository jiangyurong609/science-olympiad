"""Immutable replacement, independent calculations and assessment-design release gates."""

import json
from copy import deepcopy
from pathlib import Path
import pytest
from sqlalchemy import select
from app.core.database import SessionLocal
from app.models.entities import Exam, ExamItem, Attempt, Response
from app.services.rm_optimized_mocks import SPEC_PATH, generate_suite, validate_suite
from app.services.rm_exam_loader import _answer_spec
from scripts import release_rm_optimized as release
from test_source_paper_attempts import make_paper


def test_revised_spec_is_deterministic_balanced_and_substantially_distinct():
    suite = json.loads(SPEC_PATH.read_text())
    assert suite == generate_suite() == generate_suite()
    assert validate_suite(suite) == []
    assert suite["comparison"]["shared_specimen_photo_count"] == 7
    for test in suite["tests"]:
        assert (
            test["profile"]["total_points"] == 375
            and test["profile"]["identification_point_share"] == 0.4
        )
        assert test["timing_review"]["student_piloted"] is False
        assert test["timing_review"]["author_estimate_seconds"] <= 2700
        assert len(test["optimization"]["new_data_figure_positions"]) >= 12
        assert all(
            i["kind"] != "data_interpretation"
            for i in test["items"]
            if i["category"] != "identify" and not i["assets"] and not i["spec"].get("data")
        )
    second = suite["tests"][1]
    assert second["items"][69]["reference_answer"] == "Almandine"
    assert "garnet" not in second["items"][69]["accepted"]
    assert second["items"][70]["reference_answer"] == "Fluorapatite"
    assert "Apatite group" not in second["items"][70]["accepted"]
    assert (
        _answer_spec(second["items"][56])["grading_context"]["verified_observations"]["density"]
        == 3.2
    )


def test_figure_keys_rederive_from_actual_authored_measurements():
    a, b = json.loads(SPEC_PATH.read_text())["tests"]
    for test, expected in [(a, [40, 10]), (b, [60, 15])]:
        data = test["items"][5]["spec"]["data"]["verified_observations"]
        if test is a:
            pts = data["curve"]["L"]
            rates = [(pts[k][1] - pts[k + 1][1]) / (pts[k + 1][0] - pts[k][0]) for k in [0, 1]]
        else:
            rates = [(p[0][1] - p[-1][1]) / (p[-1][0] - p[0][0]) for p in data["curves"].values()]
        assert rates == expected
    data = a["items"][22]["spec"]["data"]["verified_observations"]["masses_g"]
    assert data["A"][2] / sum(data["A"]) * 100 == 60
    assert sum(data["B"][:2]) / sum(data["B"]) * 100 == 80
    assert 4.8 / 0.4 == pytest.approx(12)
    assert 84 / 20 * 15 == 63 and 80 / 25 * 35 == 112


@pytest.mark.parametrize("which", ["mock11", "mock12"])
def test_replacement_blank_start_full_score_and_reversible_preservation(
    client, student_token, monkeypatch, which
):
    old_id = make_paper()
    auth = {
        "Authorization": f"Bearer {student_token}",
        "X-Forwarded-For": "127.0.0.11" if which == "mock11" else "127.0.0.12",
    }
    old_attempt = client.post(f"/api/exams/{old_id}/start", headers=auth).json()["attempt_id"]
    monkeypatch.setitem(release.PARENTS, which, old_id)
    with SessionLocal() as db:
        old = db.get(Exam, old_id)
        before = deepcopy(old.blueprint)
        old_ids = set(old.question_ids)
        result = release.publish(db, which)
        eid = result["exam_id"]
        db.commit()
        assert not old_ids & set(db.get(Exam, eid).question_ids)
    body = client.post(f"/api/exams/{eid}/start", headers=auth).json()
    aid = body["attempt_id"]
    assert body["strict_timer"] is True and body["pausable"] is False
    assert len(body["questions"]) == 86 and all(
        q["saved_answer"] is None for q in body["questions"]
    )
    assert any(
        q["assets"] for q in body["questions"] if q["stem"].startswith("Use the sediment graph")
    )
    with SessionLocal() as db:
        items = db.scalars(
            select(ExamItem).where(ExamItem.exam_id == eid).order_by(ExamItem.position)
        ).all()
        keys = [(i.question_id, i.snapshot["answer_spec"]["answer"]) for i in items]
    for qid, key in keys:
        r = client.put(
            f"/api/attempts/{aid}/responses",
            headers=auth,
            json={
                "question_id": qid,
                "answer": {"text": key},
                "sequence_number": 1,
                "idempotency_key": f"optimized-{qid}",
            },
        )
        assert r.status_code == 200, r.text
    r = client.post(f"/api/attempts/{aid}/submit", headers=auth)
    assert r.status_code == 200, r.text
    assert r.json()["score"] == r.json()["max_score"] == 375
    with SessionLocal() as db:
        assert db.get(Attempt, old_attempt).exam_id == old_id
        release.rollback(db, eid)
        db.flush()
        assert db.get(Exam, old_id).published and db.get(Exam, old_id).blueprint == before
        assert not db.get(Exam, eid).published
        assert db.scalar(select(Response).where(Response.attempt_id == aid)) is not None


def test_criterion_scoring_sums_binary_decisions_and_keeps_incomplete_pending(monkeypatch):
    from app.services import answer_grading as grader
    from app.services.model_provider import ModelProviderError

    spec = {
        "answer": "a complete reference",
        "points": 6,
        "rubric_criteria": ["first", "second", "third"],
    }
    snap = {"stem": "Three independent tasks", "question_type": "short_answer", "answer_spec": spec}
    calls = []

    def one(items):
        calls.append(items)
        return {
            i["id"]: {
                "credit": 1 if i["id"] == 0 else 0,
                "verdict": "correct" if i["id"] == 0 else "incorrect",
                "rationale": "Independent judgment",
            }
            for i in items
        }

    monkeypatch.setattr(grader, "grade_batch", one)
    result = grader.grade_single(snap, {"text": "Only the first criterion is satisfied"})
    assert result[1] == 2 and result[2]["criterion_credit"] == [1, 0, 0]
    assert len(calls) == 1 and len(calls[0]) == 3
    monkeypatch.setattr(
        grader, "grade_batch", lambda items: {0: {"credit": 0.67, "verdict": "partial"}}
    )
    with pytest.raises(ModelProviderError):
        grader.grade_single(snap, {"text": "Some partial answer"})


def test_mixed_criteria_are_batched_once_without_id_collisions(monkeypatch):
    from app.services import answer_grading as grader

    rows = []
    for qid, count in [(10, 3), (20, 2), (30, 0)]:
        spec = {"answer": "reference", "points": 6}
        if count:
            spec["rubric_criteria"] = [f"criterion {n}" for n in range(count)]
        rows.append(
            {
                "question_id": qid,
                "saved_grade": None,
                "spec": spec,
                "reference": "reference",
                "max_points": 6,
                "payload": {"id": qid, "question": "task", "student_answer": "response"},
            }
        )
    calls = []

    def judge(items):
        calls.append(items)
        assert [i["id"] for i in items] == list(range(6))
        return {
            i["id"]: {
                "credit": 1 if i["id"] in [0, 3, 5] else 0,
                "verdict": "correct" if i["id"] in [0, 3, 5] else "incorrect",
                "rationale": "Checked",
            }
            for i in items
        }

    monkeypatch.setattr(grader, "grade_batch", judge)
    result = grader._grade_mixed_criteria_rows(rows)
    assert len(calls) == 1
    assert [result[q][1] for q in [10, 20, 30]] == [2, 3, 6]
