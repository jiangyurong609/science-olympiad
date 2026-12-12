import json
from sqlalchemy import select
from app.core.database import SessionLocal
from app.models.entities import Event, Exam, ExamItem
from app.services import rm_exam_loader as loader
from app.services.rm_paper_mocks import SPEC_PATH, validate_test
from app.services.student_visibility import can_start_new_attempt


def test_two_written_papers_have_distinct_content_and_complete_keys():
    suite = json.loads(SPEC_PATH.read_text())
    assert len(suite["tests"]) == 2
    for test in suite["tests"]:
        assert validate_test(test) == []
        assert sum(i["points"] for i in test["items"] if i["category"] == "identify") == 100
        assert len(test["items"][-1]["asset_slugs"]) == 25
        assert sum(i["estimated_seconds"] for i in test["items"]) <= 3000
    a, b = suite["tests"]
    assert not {i["stem"] for i in a["items"] if i["category"] != "identify"} & {
        i["stem"] for i in b["items"] if i["category"] != "identify"
    }


def test_loaded_paper_starts_blank_with_diagnostics_and_private_keys(client, student_token):
    suite = json.loads(SPEC_PATH.read_text())
    test = suite["tests"][0]
    with SessionLocal() as db:
        event = Event(slug="rm-paper-test", name="Rocks and Minerals", season=2027, division="B")
        db.add(event)
        db.flush()
        result = loader.load_test(db, event, test, suite["meta"])
        eid = result["exam_id"]
        exam = db.get(Exam, eid)
        exam.published = True
        assert can_start_new_attempt(db, exam)[0]
        assert exam.blueprint["strict_timer"] is True
        db.commit()
    body = client.post(
        f"/api/exams/{eid}/start", headers={"Authorization": f"Bearer {student_token}"}
    ).json()
    assert body["strict_timer"] and not body["pausable"]
    assert len(body["questions"]) == 41
    assert all(q["saved_answer"] is None for q in body["questions"])
    assert "Diagnostic observations" in body["questions"][0]["presentation"]["context"]
    assert all("answer_spec" not in q for q in body["questions"])
    auth = {"Authorization": f"Bearer {student_token}"}
    aid = body["attempt_id"]
    saved = client.put(
        f"/api/attempts/{aid}/responses",
        headers=auth,
        json={
            "question_id": body["questions"][-1]["id"],
            "answer": {"text": "; ".join(test["items"][-1]["reference_answer"].split("; ")[:10])},
            "sequence_number": 1,
            "idempotency_key": "grid-calibration-10-correct",
        },
    )
    assert saved.status_code == 200
    result = client.post(f"/api/attempts/{aid}/submit", headers=auth)
    assert result.status_code == 200, result.text
    assert result.json()["score"] == 20
    assert result.json()["max_score"] == 250
    with SessionLocal() as db:
        rows = db.scalars(select(ExamItem).where(ExamItem.exam_id == eid)).all()
        assert all(row.snapshot["answer_spec"]["grading_context"] for row in rows)
        from scripts.retire_rm_paper_mock import retire
        from app.models.entities import Attempt

        attempt_id = body["attempt_id"]
        before = db.get(Attempt, attempt_id).deadline_at
        retire(db, eid)
        db.flush()
        assert not db.get(Exam, eid).published
        assert db.get(Attempt, attempt_id).deadline_at == before
        assert len(db.scalars(select(ExamItem).where(ExamItem.exam_id == eid)).all()) == 41


def test_grid_counts_swapped_labels_in_code_and_accepts_aliases(monkeypatch):
    from app.services import answer_grading

    suite = json.loads(SPEC_PATH.read_text())
    item = suite["tests"][0]["items"][-1]
    spec = loader._answer_spec(item)
    answers = item["reference_answer"].split("; ")
    assert (
        answer_grading.grade_single(
            {"question_type": "short_answer", "answer_spec": spec},
            {"text": item["reference_answer"]},
        )[1]
        == 50
    )
    first, second = (x.split(": ", 1)[1] for x in answers[:2])
    changed = "; ".join(["A: " + second, "B: " + first] + answers[2:])

    def individual(items):
        assert len(items) == 2
        assert all("Identify specimen" in x["question"] for x in items)
        return {
            x["id"]: {"verdict": "incorrect", "credit": 0, "rationale": "Different species."}
            for x in items
        }

    monkeypatch.setattr(answer_grading, "grade_batch", individual)
    correct, points, diagnostic = answer_grading.grade_single(
        {"question_type": "short_answer", "answer_spec": spec}, {"text": changed}
    )
    assert not correct and points == 46
    assert diagnostic["label_credit"]["A"] == diagnostic["label_credit"]["B"] == 0
    assert len(diagnostic["label_credit"]) == 25
    with __import__("pytest").raises(answer_grading.ModelProviderError):
        answer_grading.grade_single(
            {"question_type": "short_answer", "answer_spec": spec},
            {"text": "A: diorite; A: andesite"},
        )


def test_grid_unavailable_semantic_judgment_stays_pending(monkeypatch):
    from app.services import answer_grading
    import pytest

    item = json.loads(SPEC_PATH.read_text())["tests"][0]["items"][-1]

    def unavailable(items):
        raise answer_grading.ModelProviderError("offline")

    monkeypatch.setattr(answer_grading, "grade_batch", unavailable)
    with pytest.raises(answer_grading.ModelProviderError):
        answer_grading.grade_single(
            {"question_type": "short_answer", "answer_spec": loader._answer_spec(item)},
            {"text": "A: unrecognized alternate name"},
        )
