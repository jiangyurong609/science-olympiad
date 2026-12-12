import json
from copy import deepcopy
from sqlalchemy import select
from app.core.database import SessionLocal
from app.models.entities import Exam, ExamItem, Attempt, Response
from app.services.rm_b086_corrected import SPEC_PATH as SOURCE, generate, validate
from app.services.rm_paper_expansion import SPEC_PATH as MOCKS, validate_test
from app.services import answer_grading
from scripts import release_rm_repairs as release
from test_source_paper_attempts import make_paper


def test_all_three_editions_have_86_scored_items_and_375_points():
    src = json.loads(SOURCE.read_text())
    assert validate(src) == []
    assert src == generate() == generate()
    assert len(src["corrected_positions"]) >= 25
    assert all(not i["hold_reasons"] and i["answer_spec"].get("points") > 0 for i in src["items"])
    assert "not recovered" in src["edition_note"]
    assert src["items"][56]["answer_spec"]["answer"] == 1.15
    assert src["items"][36]["presentation"]["table"]["headers"][1] == "Q (%)"
    for test in json.loads(MOCKS.read_text())["tests"]:
        assert validate_test(test) == []
        assert len([i for i in test["items"] if i["category"] != "identify"]) == 60
        assert test["profile"]["total_points"] == 375
        assert test["items"][-1]["points"] == 75
        assert len(test["items"][-1]["spec"]["identity_aliases"]) == 25


def test_corrected_source_is_new_fully_scored_and_rollback_preserves_work(
    client, student_token, monkeypatch
):
    old_id = make_paper()
    auth = {"Authorization": f"Bearer {student_token}"}
    old_attempt = client.post(f"/api/exams/{old_id}/start", headers=auth).json()["attempt_id"]
    monkeypatch.setitem(release.PARENTS, "b086", old_id)
    with SessionLocal() as db:
        before = deepcopy(db.get(Exam, old_id).blueprint)
        result = release.publish(db, "b086")
        eid = result["exam_id"]
        db.commit()
        assert result["prior_attempts_preserved"] == 1
        assert not set(db.get(Exam, old_id).question_ids) & set(db.get(Exam, eid).question_ids)
    body = client.post(f"/api/exams/{eid}/start", headers=auth).json()
    assert body["corrected_edition"] and body["strict_timer"]
    assert body["scoring_summary"] == {
        "original_points": 375,
        "scored_points": 375,
        "unscored_count": 0,
    }
    assert len(body["questions"]) == 86
    assert all(
        q["scored"] and not q["figure_missing"] and q["saved_answer"] is None
        for q in body["questions"]
    )
    # All canonical keys go through the real immutable submission path, including labeled parts.
    with SessionLocal() as db:
        items = db.scalars(
            select(ExamItem).where(ExamItem.exam_id == eid).order_by(ExamItem.position)
        ).all()
        keys = [(i.question_id, i.snapshot["answer_spec"]["answer"]) for i in items]
    aid = body["attempt_id"]
    for qid, key in keys:
        response = client.put(
            f"/api/attempts/{aid}/responses",
            headers=auth,
            json={
                "question_id": qid,
                "answer": {"text": str(key)},
                "sequence_number": 1,
                "idempotency_key": f"repaired-canonical-{qid}",
            },
        )
        assert response.status_code == 200, response.text
    done = client.post(f"/api/attempts/{aid}/submit", headers=auth)
    assert done.status_code == 200, done.text
    assert done.json()["score"] == done.json()["max_score"] == 375
    with SessionLocal() as db:
        assert db.get(Attempt, old_attempt).exam_id == old_id
        release.rollback(db, eid)
        db.flush()
        assert db.get(Exam, old_id).published and db.get(Exam, old_id).blueprint == before
        assert not db.get(Exam, eid).published
        assert db.scalar(select(Response).where(Response.attempt_id == aid)) is not None


def test_labeled_partial_credit_is_added_in_code_and_hyphen_alias_is_not_a_new_label(monkeypatch):
    spec = {
        "points": 4,
        "answer": "A: name and explanation; B: name and explanation",
        "labeled_parts": {
            "A": {
                "answer": "a complete statement",
                "rubric": "Half for identification, half for explanation",
            },
            "B": {
                "answer": "another complete statement",
                "rubric": "Half for identification, half for explanation",
            },
        },
    }

    def grade(items):
        return {
            i["id"]: {"credit": 0.5, "verdict": "partial", "rationale": "One of two elements."}
            for i in items
        }

    monkeypatch.setattr(answer_grading, "grade_batch", grade)
    result = answer_grading.grade_single(
        {"question_type": "short_answer", "answer_spec": spec},
        {"text": "A: partial explanation; B: partial explanation"},
    )
    assert result[1] == 2
    grid = {
        "points": 2,
        "answer": "A: K-feldspar",
        "specimen_grid": {"aliases": {"A": ["K-feldspar", "potassium feldspar"]}},
    }
    assert (
        answer_grading.grade_single(
            {"question_type": "short_answer", "answer_spec": grid}, {"text": "A: K-feldspar"}
        )[1]
        == 2
    )


def test_equal_criterion_fraction_rounding_and_numeric_boundary(monkeypatch):
    def third(items):
        return {0: {"credit": 0.33, "verdict": "partial", "rationale": "One of three criteria."}}

    monkeypatch.setattr(answer_grading, "grade_batch", third)
    result = answer_grading.grade_single(
        {
            "question_type": "short_answer",
            "stem": "Three criteria",
            "answer_spec": {"answer": "complete answer", "points": 6, "criterion_count": 3},
        },
        {"text": "One correct criterion"},
    )
    assert result[1] == 2
    from app.services.scoring import score_response
    from types import SimpleNamespace

    q = SimpleNamespace(
        question_type="numeric", answer_spec={"answer": 1.15, "tolerance": 0.01, "points": 1}
    )
    assert score_response(q, {"text": "1.16"})[1] == 1
    assert score_response(q, {"text": "1.17"})[1] == 0
