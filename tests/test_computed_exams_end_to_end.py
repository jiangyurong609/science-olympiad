"""A student can take, answer and hand in each computed-key original test, and answering with the
key earns full marks on every item the scorer can decide without a model.

This is the path the live student takes: start -> save every answer in the shape the browser sends
(numeric answers arrive as {"text": ...}) -> submit -> read the score. It exists because numeric
answers once scored as format errors, and because a test no student can finish is worse than none.
"""
import json

import pytest

from app.core.database import SessionLocal
from app.models.entities import Event, Exam, ExamItem
from app.services import (dp_exam_assembler, dp_exam_loader, rc_exam_assembler, rc_exam_loader, rm_exam_assembler,
                          rm_exam_loader)


def auth(token, ip="10.99.0.1"):
    # a distinct client address per scenario: the rate limiter keys on (address, path), and a scripted student's
    # hundreds of answers to /api/attempts/<id>/responses would otherwise exhaust the bucket that later tests share
    return {"Authorization": f"Bearer {token}", "X-Forwarded-For": ip}


def _answer_for(item):
    snap = item.snapshot
    spec = snap.get("answer_spec") or {}
    qtype = snap.get("question_type")
    if qtype == "single_choice":
        return {"selected_index": spec["correct_index"]}
    if qtype == "numeric":
        return {"text": f"{spec['answer']:,}" if isinstance(spec.get("answer"), (int, float)) else str(spec.get("answer"))}
    return {"text": str(spec.get("answer", ""))}


@pytest.mark.parametrize("which", ["dp", "rm", "rc"])
def test_original_test_can_be_taken_and_scored(client, student_token, which, monkeypatch):
    ip = {"dp": "10.99.1.1", "rm": "10.99.2.1", "rc": "10.99.3.1"}[which]
    from app.core.config import get_settings
    # a scripted student answers 100 questions in seconds; a real one does not hit the per-path limiter
    monkeypatch.setattr(get_settings(), "rate_limit_requests", 100000)
    asm, loader, slug = {"dp": (dp_exam_assembler, dp_exam_loader, "dynamic-planet-b-2027"),
                         "rm": (rm_exam_assembler, rm_exam_loader, "rocks-and-minerals-b-2027"),
                         "rc": (rc_exam_assembler, rc_exam_loader, "roller-coaster-b-2027")}[which]
    spec = json.loads(asm.SPEC_PATH.read_text())
    with SessionLocal() as db:
        event = Event(slug=slug, name=slug, division="B", season=2027)
        db.add(event); db.flush()
        res = loader.load_test(db, event, spec["tests"][0], spec["meta"])
        exam = db.get(Exam, res["exam_id"])
        exam.published = True
        db.commit()
        exam_id = exam.id
        items = db.query(ExamItem).filter(ExamItem.exam_id == exam_id).order_by(ExamItem.position).all()
        keyed = {i.question_id: _answer_for(i) for i in items}
        max_points = sum(float((i.snapshot.get("answer_spec") or {}).get("points", 1)) for i in items)
    started = client.post(f"/api/exams/{exam_id}/start", headers=auth(student_token, ip))
    assert started.status_code == 200, started.text
    attempt = started.json()
    assert len(attempt["questions"]) == len(items)
    for q in attempt["questions"]:
        assert "answer_spec" not in q and "correct_index" not in json.dumps(q), "the key must not reach the browser"
        r = client.put(f"/api/attempts/{attempt['attempt_id']}/responses", headers=auth(student_token, ip),
                       json={"question_id": q["id"], "answer": keyed[q["id"]], "confidence": 3,
                             "client_session_id": attempt.get("client_session_id", "s1"),
                             "sequence_number": 1, "idempotency_key": f"idem-{q['id']:06d}"})
        assert r.status_code == 200, r.text
    sub = client.post(f"/api/attempts/{attempt['attempt_id']}/submit",
                      headers={**auth(student_token, ip), "X-Exam-Client-Session": attempt.get("client_session_id", "s1")})
    assert sub.status_code == 200, sub.text
    body = sub.json()
    assert body["max_score"] == pytest.approx(max_points)
    # With no model configured, free-text rubric items can only match exactly; every numeric and
    # choice item must score. Allow the rubric-only shortfall, never a numeric or choice miss.
    review = client.get(f"/api/attempts/{attempt['attempt_id']}/answers", headers=auth(student_token, ip)).json()
    missed = [q for q in review["questions"] if q.get("scored") is not False and not q.get("correct")]
    by_id = {i.question_id: i for i in items}
    hard_misses = [q for q in missed if by_id.get(q.get("question_id")) is not None
                   and by_id[q["question_id"]].snapshot.get("question_type") in {"single_choice", "numeric"}]
    assert not hard_misses, f"choice/numeric items scored wrong: {[q.get('position') for q in hard_misses]}"
    assert body["score"] > 0.7 * max_points
