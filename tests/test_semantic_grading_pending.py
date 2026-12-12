"""A grading outage must preserve submitted prose, never finalize it as wrong."""
from sqlalchemy import select

from app.core.database import SessionLocal
from app.models.entities import Attempt, AttemptSubmission, Event, Exam, ExamItem, Question, RemediationCase, Response
from app.services import answer_grading


def test_outage_pending_retry_keeps_submission_and_accepts_equivalent_partial_answer(client, student_token, monkeypatch):
    with SessionLocal() as db:
        event = Event(slug="pending-bog", name="Dynamic Planet", season=2027, division="B")
        db.add(event)
        db.flush()
        q = Question(event_id=event.id, stem="Describe a bog's water source and chemistry.",
                     status="published", question_type="short_answer", choices=[],
                     answer_spec={"answer": "precipitation-fed, acidic and nutrient-poor", "points": 2,
                                  "rubric": "One point for rain-fed; one for acidic and nutrient-poor.",
                                  "grading_context": {"data": {"rain_fraction": 0.95}}})
        db.add(q)
        db.flush()
        exam = Exam(event_id=event.id, title="Pending test", published=True, disposition="machine_practice")
        db.add(exam)
        db.flush()
        db.add(ExamItem(exam_id=exam.id, question_id=q.id, position=0,
                        snapshot={"stem": q.stem, "question_type": q.question_type,
                                  "answer_spec": q.answer_spec, "choices": []}))
        db.commit()
        exam_id, qid = exam.id, q.id
    auth = {"Authorization": f"Bearer {student_token}"}
    aid = client.post(f"/api/exams/{exam_id}/start", headers=auth).json()["attempt_id"]
    payload = {"question_id": qid, "answer": {"text": "It receives most of its water from rain."},
               "sequence_number": 1, "idempotency_key": "pending-1"}
    assert client.put(f"/api/attempts/{aid}/responses", headers=auth, json=payload).status_code == 200

    def down(items):
        raise answer_grading.ModelProviderError("unavailable")

    monkeypatch.setattr(answer_grading, "grade_batch", down)
    result = client.post(f"/api/attempts/{aid}/submit", headers=auth)
    assert result.status_code == 200
    assert result.json()["status"] == "submitted" and result.json()["score"] is None
    with SessionLocal() as db:
        attempt = db.get(Attempt, aid)
        original_time = attempt.submitted_at
        manifest_hash = db.scalar(select(AttemptSubmission).where(AttemptSubmission.attempt_id == aid)).manifest_hash
        response = db.scalar(select(Response).where(Response.attempt_id == aid))
        assert response.is_correct is None and response.points_awarded is None
        assert response.diagnostic["grading_pending"] is True
        assert not db.scalars(select(RemediationCase).where(RemediationCase.attempt_id == aid)).all()
    assert client.put(f"/api/attempts/{aid}/responses", headers=auth, json={**payload, "sequence_number": 2}).status_code == 409
    assert client.get("/api/me/attempts", headers=auth).json()["attempts"][0]["ratio"] is None
    answer = client.get(f"/api/attempts/{aid}/answers", headers=auth).json()["questions"][0]
    assert answer["grading_pending"] and answer["correct"] is None

    # An omitted grade also stays pending; no fake zero is installed.
    monkeypatch.setattr(answer_grading, "grade_batch", lambda items: {})
    assert client.post(f"/api/attempts/{aid}/retry-grading", headers=auth).json()["score"] is None

    def partial(items):
        assert items[0]["verified_figure_context"]["data"]["rain_fraction"] == 0.95
        return {0: {"id": 0, "verdict": "partial", "credit": 0.5, "rationale": "Water source correct; chemistry missing."}}

    monkeypatch.setattr(answer_grading, "grade_batch", partial)
    retried = client.post(f"/api/attempts/{aid}/retry-grading", headers=auth)
    assert retried.status_code == 200 and retried.json()["score"] == 1
    with SessionLocal() as db:
        assert db.get(Attempt, aid).submitted_at == original_time
        manifests = db.scalars(select(AttemptSubmission).where(AttemptSubmission.attempt_id == aid)).all()
        assert len(manifests) == 1 and manifests[0].manifest_hash == manifest_hash
        assert db.scalar(select(Response).where(Response.attempt_id == aid)).answer == payload["answer"]


def test_single_written_check_defers_instead_of_exact_match(monkeypatch):
    def down(items):
        raise answer_grading.ModelProviderError("unavailable")
    monkeypatch.setattr(answer_grading, "grade_batch", down)
    import pytest
    with pytest.raises(answer_grading.ModelProviderError):
        answer_grading.grade_single({"question_type": "short_answer", "stem": "Source?",
                                    "answer_spec": {"answer": "precipitation"}}, {"text": "Rainfall"})


def test_long_multipart_question_and_answer_reach_semantic_grader_untruncated(monkeypatch):
    stem = 'Shared observations. ' * 100 + 'Final part: explain crystallization.'
    answer = 'Relevant observations. ' * 100 + 'Slow cooling permits crystal growth.'
    def inspect(items):
        assert items[0]['question'] == stem
        assert items[0]['student_answer'] == answer
        return {0: {'verdict':'partial','credit':0.5,'rationale':'Method credit.'}}
    monkeypatch.setattr(answer_grading, 'grade_batch', inspect)
    result = answer_grading.grade_single({'question_type':'short_answer','stem':stem,
             'answer_spec':{'answer':'Crystallization explanation','points':4,'rubric':'Two points for method.'}}, {'text':answer})
    assert result[1] == 2
