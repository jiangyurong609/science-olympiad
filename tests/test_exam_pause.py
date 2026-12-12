"""All exams are strict; only pauses predating the transition are honored once."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.core.database import SessionLocal
from app.models.entities import Attempt, Exam, User
from app.models.entities import Event, ExamItem, Question

# The three helpers below are copied from test_exam_recovery.py (tests are not a package).
def auth(token, session_id=None):
    headers = {"Authorization": f"Bearer {token}"}
    if session_id:
        headers["X-Exam-Client-Session"] = session_id
    return headers


def seed_recovery_exam():
    with SessionLocal() as db:
        event = Event(slug="recovery-event", name="Recovery Event", division="B", season=2026)
        db.add(event)
        db.flush()
        question = Question(
            event_id=event.id, status="published",
            stem="Which property is measured by a scratch comparison?",
            choices=["Hardness", "Streak", "Luster", "Cleavage"],
            answer_spec={"correct_index": 0, "points": 1}, explanation="Hardness resists scratching.",
        )
        db.add(question)
        db.flush()
        exam = Exam(
            event_id=event.id, title="Recovery Form", duration_minutes=20,
            question_ids=[question.id], published=True,
        )
        db.add(exam)
        db.flush()
        db.add(ExamItem(
            exam_id=exam.id, question_id=question.id, question_version=question.version,
            position=0, snapshot={
                "stem": question.stem, "choices": question.choices,
                "question_type": "single_choice", "answer_spec": question.answer_spec,
                "explanation": question.explanation,
            },
        ))
        db.commit()
        return exam.id, question.id


def save_payload(question_id, sequence, selected, key, offline=False):
    return {
        "question_id": question_id, "answer": {"selected_index": selected},
        "confidence": 3 + selected, "time_spent_seconds": 12 + sequence,
        "sequence_number": sequence, "idempotency_key": key,
        "client_metadata": {
            "client_session_id": "browser-session-a",
            "offline_replay": offline, "connection": "reconnected" if offline else "online",
        },
    }


A = "browser-session-a"
B = "browser-session-b"


def start(client, token, exam_id, session=A):
    response = client.post(f"/api/exams/{exam_id}/start", headers=auth(token, session))
    assert response.status_code == 200, response.text
    return response.json()


def shift(attempt_id, **minutes):
    """Move the attempt's timeline into the past, as if real time had gone by."""
    with SessionLocal() as db:
        attempt = db.get(Attempt, attempt_id)
        delta = timedelta(**minutes)
        attempt.started_at -= delta
        attempt.deadline_at -= delta
        if attempt.paused_at:
            attempt.paused_at -= delta
        db.commit()


def test_pause_then_resume_next_day_gives_back_the_time_that_was_left(client, student_token):
    exam_id, question_id = seed_recovery_exam()          # a 20-minute paper
    body = start(client, student_token, exam_id)
    attempt_id = body["attempt_id"]
    assert body["pausable"] is False
    assert body["strict_timer"] is True
    assert client.put(f"/api/attempts/{attempt_id}/responses", headers=auth(student_token, A),
                      json=save_payload(question_id, 1, 0, "pause-save-key-0001")).status_code == 200

    shift(attempt_id, minutes=8)                          # 8 of 20 minutes worked
    seed_legacy_pause(attempt_id)

    shift(attempt_id, minutes=24 * 60)                    # ...and the student comes back tomorrow
    resumed = start(client, student_token, exam_id, session=B)
    assert resumed["attempt_id"] == attempt_id, "resumed the same attempt, not a blank one"
    assert resumed["previous_attempt_auto_submitted"] is False
    assert resumed["questions"][0]["saved_answer"] == {"selected_index": 0}
    deadline = datetime.fromisoformat(resumed["deadline_at"].replace("Z", "+00:00"))
    left = (deadline - datetime.now(timezone.utc)).total_seconds()
    assert 11 * 60 <= left <= 12 * 60 + 5, f"expected ~12 minutes back, got {left / 60:.1f}"
    with SessionLocal() as db:
        assert db.get(Attempt, attempt_id).paused_at is None


def test_paused_attempt_cannot_expire_and_refuses_late_saves(client, student_token):
    exam_id, question_id = seed_recovery_exam()
    attempt_id = start(client, student_token, exam_id)["attempt_id"]
    shift(attempt_id, minutes=5)
    seed_legacy_pause(attempt_id)
    shift(attempt_id, minutes=3 * 24 * 60)               # far past the original deadline
    stale_tab = client.put(f"/api/attempts/{attempt_id}/responses", headers=auth(student_token, A),
                           json=save_payload(question_id, 1, 0, "pause-save-key-0002"))
    assert stale_tab.status_code == 409 and "paused" in stale_tab.json()["detail"]
    with SessionLocal() as db:
        assert db.get(Attempt, attempt_id).status == "in_progress", "a paused attempt is never graded"


def test_all_pause_requests_refused_without_changing_deadline(client, student_token):
    exam_id, _ = seed_recovery_exam()
    body = start(client, student_token, exam_id)
    for session in (A, B):
        response = client.post(f"/api/attempts/{body['attempt_id']}/pause", headers=auth(student_token, session))
        assert response.status_code == 409
    with SessionLocal() as db:
        attempt = db.get(Attempt, body['attempt_id'])
        assert attempt.paused_at is None
        assert attempt.deadline_at.isoformat().replace('+00:00', '') == body['deadline_at'].replace('Z', '').replace('+00:00', '')
        assert db.get(Exam, exam_id).blueprint['strict_timer'] is True


def test_only_the_owning_browser_can_pause_a_running_attempt(client, student_token):
    exam_id, _ = seed_recovery_exam()
    attempt_id = start(client, student_token, exam_id)["attempt_id"]
    other = client.post(f"/api/attempts/{attempt_id}/pause", headers=auth(student_token, B))
    assert other.status_code == 409


def test_competition_ready_paper_cannot_be_paused(client, student_token):
    exam_id, _ = seed_recovery_exam()
    with SessionLocal() as db:
        db.get(Exam, exam_id).release_class = "competition_ready"
        db.commit()
    body = start(client, student_token, exam_id)
    assert body["pausable"] is False
    refused = client.post(f"/api/attempts/{body['attempt_id']}/pause", headers=auth(student_token, A))
    assert refused.status_code == 409


def test_pausing_after_the_deadline_grades_instead_of_pausing(client, student_token):
    exam_id, _ = seed_recovery_exam()
    attempt_id = start(client, student_token, exam_id)["attempt_id"]
    shift(attempt_id, minutes=30)                          # 20-minute paper, 30 minutes gone
    late = client.post(f"/api/attempts/{attempt_id}/pause", headers=auth(student_token, A))
    assert late.status_code == 409
    with SessionLocal() as db:
        attempt = db.get(Attempt, attempt_id)
        assert attempt.status != "in_progress" and attempt.paused_at is None


def test_expired_attempt_can_be_collected_from_a_different_browser(client, student_token):
    exam_id, _ = seed_recovery_exam()
    attempt_id = start(client, student_token, exam_id)["attempt_id"]     # lease held by session A
    shift(attempt_id, minutes=30)
    result = client.post(f"/api/attempts/{attempt_id}/submit", headers=auth(student_token, B))
    assert result.status_code == 200 and result.json()["status"] != "in_progress"


def test_running_attempt_still_refuses_a_submit_from_another_browser(client, student_token):
    exam_id, _ = seed_recovery_exam()
    attempt_id = start(client, student_token, exam_id)["attempt_id"]
    assert client.post(f"/api/attempts/{attempt_id}/submit",
                       headers=auth(student_token, B)).status_code == 409


def test_catalogue_reports_paused_and_expired_open_attempts(client, student_token):
    exam_id, _ = seed_recovery_exam()
    attempt_id = start(client, student_token, exam_id)["attempt_id"]
    def open_attempt():
        rows = client.get("/api/exams", headers=auth(student_token)).json()
        return next(r for r in rows if r["id"] == exam_id)["open_attempt"]
    running = open_attempt()
    assert running["paused"] is False and running["expired"] is False
    seed_legacy_pause(attempt_id)
    shift(attempt_id, minutes=2 * 24 * 60)
    paused = open_attempt()
    assert paused["paused"] is True and paused["expired"] is False and paused["remaining_seconds"] > 0


def test_a_stale_tab_cannot_submit_a_paused_attempt(client, student_token):
    """The pause clears the lease; a second tab's expiring timer must not grade the attempt."""
    exam_id, question_id = seed_recovery_exam()
    attempt_id = start(client, student_token, exam_id)["attempt_id"]
    client.put(f"/api/attempts/{attempt_id}/responses", headers=auth(student_token, A),
               json=save_payload(question_id, 1, 0, "pause-save-key-0003"))
    seed_legacy_pause(attempt_id)
    for session in (A, B, None):
        refused = client.post(f"/api/attempts/{attempt_id}/submit", headers=auth(student_token, session))
        assert refused.status_code == 409 and "paused" in refused.json()["detail"]
    shift(attempt_id, minutes=3 * 24 * 60)
    assert client.post(f"/api/attempts/{attempt_id}/submit", headers=auth(student_token, B)).status_code == 409
    with SessionLocal() as db:
        assert db.get(Attempt, attempt_id).status == "in_progress"
    # resuming ends the pause, and then a normal submit works
    resumed = start(client, student_token, exam_id, session=B)
    assert resumed["attempt_id"] == attempt_id
    done = client.post(f"/api/attempts/{attempt_id}/submit", headers=auth(student_token, B))
    assert done.status_code == 200 and done.json()["status"] != "in_progress"


def _catalogue_card(client, token, exam_id):
    cards = client.get("/api/exams", headers=auth(token)).json()
    return next(c for c in cards if c["id"] == exam_id)


def test_expired_blank_attempt_is_graded_and_a_distinct_attempt_created(client, student_token):
    exam_id, question_id = seed_recovery_exam()
    attempt_id = start(client, student_token, exam_id)["attempt_id"]
    shift(attempt_id, minutes=60)                         # opened, never answered, long expired
    assert _catalogue_card(client, student_token, exam_id)["open_attempt"]["expired"] is True

    body = start(client, student_token, exam_id)
    assert body["attempt_id"] != attempt_id               # strict: never reset an old deadline
    assert body["previous_attempt_auto_submitted"] is True
    assert body["restored_response_count"] == 0
    assert 19 * 60 <= (datetime.fromisoformat(body["deadline_at"].replace("Z", "+00:00"))
                       - datetime.now(timezone.utc)).total_seconds() <= 20 * 60 + 5
    with SessionLocal() as db:
        attempt = db.get(Attempt, attempt_id)
        assert attempt.status != "in_progress" and attempt.score == 0 and attempt.submitted_at is not None
    history = client.get("/api/me/attempts", headers=auth(student_token)).json()
    rows = history if isinstance(history, list) else history.get("attempts", [])
    assert any(row["attempt_id"] == attempt_id for row in rows)


def test_an_expired_attempt_with_answers_is_still_graded_and_offered_as_a_result(client, student_token):
    exam_id, question_id = seed_recovery_exam()
    attempt_id = start(client, student_token, exam_id)["attempt_id"]
    assert client.put(f"/api/attempts/{attempt_id}/responses", headers=auth(student_token, A),
                      json=save_payload(question_id, 1, 0, "blank-fix-save-key-1")).status_code == 200
    shift(attempt_id, minutes=60)
    card = _catalogue_card(client, student_token, exam_id)
    assert card["open_attempt"]["expired"] is True
    body = start(client, student_token, exam_id)
    assert body["attempt_id"] != attempt_id and body["previous_attempt_auto_submitted"] is True
    with SessionLocal() as db:
        assert db.get(Attempt, attempt_id).status != "in_progress"


def test_an_unpublished_exam_is_not_restarted_from_an_empty_expired_attempt(client, student_token):
    exam_id, _ = seed_recovery_exam()
    attempt_id = start(client, student_token, exam_id)["attempt_id"]
    shift(attempt_id, minutes=60)
    with SessionLocal() as db:
        db.get(Exam, exam_id).published = False
        db.commit()
    response = client.post(f"/api/exams/{exam_id}/start", headers=auth(student_token, A))
    assert response.status_code == 404
    with SessionLocal() as db:
        assert db.get(Attempt, attempt_id).status == "in_progress", "refusing must not grade or restart it"


def seed_legacy_pause(attempt_id):
    """Simulate a pause that existed before strict timing was enabled."""
    with SessionLocal() as db:
        attempt = db.get(Attempt, attempt_id)
        attempt.paused_at = datetime.now(timezone.utc)
        attempt.active_client_session_id = None
        db.commit()


def test_resume_does_not_extend_running_clock_and_legacy_pause_is_one_time(client, student_token):
    exam_id, _ = seed_recovery_exam()
    body = start(client, student_token, exam_id)
    attempt_id = body['attempt_id']
    resumed = start(client, student_token, exam_id)
    assert resumed['deadline_at'] == body['deadline_at']
    seed_legacy_pause(attempt_id)
    shift(attempt_id, minutes=1440)
    resumed = start(client, student_token, exam_id)
    assert resumed['attempt_id'] == attempt_id
    assert resumed['pausable'] is False
    assert client.post(f'/api/attempts/{attempt_id}/pause', headers=auth(student_token, A)).status_code == 409
    clock = client.get(f'/api/attempts/{attempt_id}/clock', headers=auth(student_token)).json()
    assert clock['strict_timer'] is True and clock['legacy_paused'] is False
    assert 1190000 < clock['remaining_ms'] <= 1200000


def test_late_save_is_rejected_and_expiration_persisted(client, student_token):
    exam_id, question_id = seed_recovery_exam()
    attempt_id = start(client, student_token, exam_id)['attempt_id']
    shift(attempt_id, minutes=21)
    response = client.put(f'/api/attempts/{attempt_id}/responses', headers=auth(student_token, A),
                          json=save_payload(question_id, 1, 0, 'strict-late-save-001'))
    assert response.status_code == 409
    with SessionLocal() as db:
        attempt = db.get(Attempt, attempt_id)
        assert attempt.status != 'in_progress' and attempt.score == 0
