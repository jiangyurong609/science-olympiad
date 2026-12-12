"""Pilot evidence must be real, version-specific, independent and never fabricated."""
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.core.database import SessionLocal
from app.models.entities import Attempt, Event, Exam, ExamItem, Question, RemediationCase, Response, ResponseRevision, User
from app.services.scoring import finalize_attempt
from scripts.dp_timing_pilot import analyze, digest, freeze


def setup_forms(db):
    event = Event(slug="dynamic-planet-b-2027", name="Dynamic Planet", season=2027, division="B", active=True)
    db.add(event)
    db.flush()
    for n in range(1, 4):
        exam = Exam(event_id=event.id, title=f"Paper {n}", published=True, duration_minutes=50,
                    blueprint={"generated_original": {"test_id": f"dp-orig-hydro-{n}-2027-v3", "spec_sha256": f"spec{n}"}})
        db.add(exam)
        db.flush()
        for i in range(2):
            q = Question(event_id=event.id, question_type="single_choice" if i == 0 else "short_answer",
                         stem=f"Question {i}", choices=["yes", "no"] if i == 0 else [],
                         answer_spec={"points": 2, **({"correct_index": 0} if i == 0 else {"answer": "rain-fed"})})
            db.add(q)
            db.flush()
            db.add(ExamItem(exam_id=exam.id, question_id=q.id, question_version=1, position=i,
                            snapshot={"stem": q.stem, "question_type": q.question_type,
                                      "answer_spec": q.answer_spec, "choices": q.choices,
                                      "presentation": {"section": "Hydrology", "figure_no": 1 if i == 0 else None}}))
    db.commit()
    manifest = freeze(db, "local")
    manifest["created_at"] = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
    manifest["pilot_integrity_sha256"] = digest({k: v for k, v in manifest.items() if k != "pilot_integrity_sha256"})
    return manifest


def take(db, manifest, *, index=1, text="", version="visible-dwell-v2", submitted=True, same_user=None):
    user = same_user or User(email=f"pilot{index}@example.com", full_name="Synthetic test fixture", division="B", role="student")
    db.add(user)
    db.flush()
    form = manifest["forms"][0]
    attempt = Attempt(exam_id=form["exam_id"], user_id=user.id,
                      started_at=datetime.now(timezone.utc) - timedelta(seconds=3150 - index))
    db.add(attempt)
    db.flush()
    for i, item in enumerate(form["items"]):
        response = Response(attempt_id=attempt.id, question_id=item["question_id"],
                            answer={"selected_index": 0} if i == 0 else {"text": text},
                            sequence_number=1, time_spent_seconds=200 if i == 0 else 40)
        db.add(response)
        db.flush()
        db.add(ResponseRevision(response_id=response.id, attempt_id=attempt.id, question_id=response.question_id,
                                sequence_number=1, idempotency_key=f"{attempt.id}-{i}", answer=response.answer,
                                time_spent_seconds=response.time_spent_seconds,
                                client_metadata={"timing_version": version},
                                content_hash=digest({"answer": response.answer, "confidence": None,
                                    "time_spent_seconds": response.time_spent_seconds, "sequence_number": 1})))
    db.commit()
    if submitted:
        finalize_attempt(db, attempt, defer_ungraded_short=True)
    return {"pair_id": f"P{index}", "paper": "1", "attempt_id": str(attempt.id),
            "student_a_code": f"A{index}", "student_b_code": f"B{index}", "preparedness": "prepared",
            "prior_exposure": "no", "conditions_confirmed": "yes", "interruptions": "none",
            "stop_seconds": "2800", "finished_seconds": "2700", "observer_notes": ""}


def test_empty_plan_has_no_student_evidence():
    with SessionLocal() as db:
        m = setup_forms(db)
        r = analyze(db, m, [{"pair_id": "P1", "paper": "1", "attempt_id": ""}], [])
        assert r["status"] == "awaiting_students" and r["eligible_pair_count"] == 0
        assert r["formal_calibration"] == "not_performed" and r["release_labels_changed"] is False
        assert all(p["median_score_fraction"] is None for p in r["papers"])


def test_observer_timing_blank_omissions_and_legacy_dwell_are_separate():
    with SessionLocal() as db:
        m = setup_forms(db)
        row = take(db, m, version="legacy")
        r = analyze(db, m, [row], [])
        assert r["eligible_pair_count"] == 1
        assert r["pairs"][0]["server_elapsed_seconds"] > 3000  # includes grading/sync delay
        p = r["papers"][0]
        assert p["prepared_median_finished_seconds"] == 2700
        assert p["items"][0]["median_dwell_seconds"] is None  # never invent a zero
        assert p["items"][1]["omission_fraction"] == 1
        assert not db.scalars(select(RemediationCase)).all()  # blank timing rows are skips


def test_new_dwell_and_unfinished_at_deadline_are_not_finished_at_fifty():
    with SessionLocal() as db:
        m = setup_forms(db)
        row = take(db, m)
        row.update(stop_seconds="3000", finished_seconds="")
        p = analyze(db, m, [row], [])["papers"][0]
        assert p["prepared_unfinished_pairs"] == 1
        assert p["prepared_median_finished_seconds"] is None
        assert p["items"][0]["median_dwell_seconds"] == 200
        assert p["timing_revision_review"] is True


def test_zero_finish_is_not_accepted_as_a_real_completion_time():
    with SessionLocal() as db:
        m = setup_forms(db)
        row = take(db, m)
        row["finished_seconds"] = "0"
        result = analyze(db, m, [row], [])
        assert result["eligible_pair_count"] == 0
        assert result["excluded"][0]["reason"] == "valid_observer_stop_and_finish_times_required"


def test_pending_written_grade_is_unknown_not_zero():
    with SessionLocal() as db:
        m = setup_forms(db)
        row = take(db, m, text="It gets its water from rainfall.")
        r = analyze(db, m, [row], [])
        assert r["pairs"][0]["score_fraction"] is None
        assert r["papers"][0]["grading_pending_pairs"] == 1
        assert r["papers"][0]["items"][1]["mean_credit_fraction"] is None


def test_repeated_people_and_attempts_cannot_inflate_sample():
    with SessionLocal() as db:
        m = setup_forms(db)
        a, b = take(db, m, index=1), take(db, m, index=2)
        b["student_a_code"] = a["student_a_code"].lower()
        r = analyze(db, m, [b, a], [])
        assert r["eligible_pair_count"] == 1
        assert r["excluded"][0]["reason"] == "repeated_participant_or_account"
        with pytest.raises(ValueError, match="multiple independent pairs"):
            analyze(db, m, [a, {**a, "pair_id": "P3"}], [])


def test_unsubmitted_and_previously_exposed_attempts_are_excluded():
    with SessionLocal() as db:
        m = setup_forms(db)
        a = take(db, m, submitted=False)
        assert analyze(db, m, [a], [])["excluded"][0]["reason"] == "not_submitted"
        user = db.get(User, db.get(Attempt, int(a["attempt_id"])).user_id)
        b = take(db, m, index=2, same_user=user)
        assert analyze(db, m, [b], [])["excluded"][0]["reason"] == "prior_exposure_or_not_confirmed"


def test_frozen_content_and_sealed_answers_cannot_silently_drift():
    with SessionLocal() as db:
        m = setup_forms(db)
        row = take(db, m)
        response = db.scalar(select(Response).where(Response.attempt_id == int(row["attempt_id"])))
        response.answer = {"text": "changed after submission"}
        db.flush()
        assert analyze(db, m, [row], [])["excluded"][0]["reason"] == "submission_missing_or_answer_manifest_mismatch"
        item = db.scalar(select(ExamItem).where(ExamItem.exam_id == m["forms"][0]["exam_id"]))
        item.snapshot = {**item.snapshot, "stem": "Changed prompt"}
        db.flush()
        with pytest.raises(ValueError, match="changed"):
            analyze(db, m, [row], [])


def test_timing_metadata_blank_save_is_accepted_and_never_creates_a_misconception(client, student_token):
    with SessionLocal() as db:
        m = setup_forms(db)
        e = db.get(Exam, m["forms"][0]["exam_id"])
        e.disposition = "machine_practice"
        for item in m["forms"][0]["items"]:
            db.get(Question, item["question_id"]).status = "published"
        db.commit()
        eid, qid = e.id, m["forms"][0]["items"][0]["question_id"]
    headers = {"Authorization": f"Bearer {student_token}"}
    start = client.post(f"/api/exams/{eid}/start", headers=headers)
    assert start.status_code == 200
    aid = start.json()["attempt_id"]
    saved = client.put(f"/api/attempts/{aid}/responses", headers=headers, json={
        "question_id": qid, "answer": {"text": ""}, "time_spent_seconds": 45,
        "sequence_number": 1, "idempotency_key": "pilot-dwell-1",
        "client_metadata": {"timing_version": "visible-dwell-v2"}})
    assert saved.status_code == 200
    assert client.post(f"/api/attempts/{aid}/submit", headers=headers).status_code == 200
    with SessionLocal() as db:
        revision = db.scalar(select(ResponseRevision).where(ResponseRevision.attempt_id == aid))
        assert revision.client_metadata["timing_version"] == "visible-dwell-v2"
        assert not db.scalars(select(RemediationCase).where(RemediationCase.attempt_id == aid)).all()


def test_freeze_explicit_current_forms_without_mixing_legacy_versions():
    with SessionLocal() as db:
        legacy=setup_forms(db)
        ids=[f['exam_id'] for f in legacy['forms']]
        m=freeze(db,'local','current-working-forms',exam_ids=list(reversed(ids)))
        assert [f['exam_id'] for f in m['forms']]==list(reversed(ids))
        with pytest.raises(ValueError,match='distinct'):
            freeze(db,'local','bad-duplicates',exam_ids=[ids[0],ids[0]])
        with pytest.raises(ValueError,match='published'):
            freeze(db,'local','bad-unpublished',exam_ids=[999999])
