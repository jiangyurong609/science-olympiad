from copy import deepcopy
from app.core.database import SessionLocal
from app.models.entities import Attempt, Exam
from scripts.enable_strict_exam_timers import enable, rollback
from test_exam_pause import seed_recovery_exam, start, seed_legacy_pause


def test_policy_migration_and_rollback_preserve_student_attempt(client, student_token):
    eid, _ = seed_recovery_exam()
    aid = start(client, student_token, eid)["attempt_id"]
    seed_legacy_pause(aid)
    with SessionLocal() as db:
        e = db.get(Exam, eid)
        e.blueprint = {**e.blueprint, "strict_timer": False, "custom": "preserve"}
        db.commit()
        old = deepcopy(e.blueprint)
        attempt = db.get(Attempt, aid)
        timeline = (attempt.started_at, attempt.deadline_at, attempt.paused_at, attempt.status)
        result = enable(db)
        db.flush()
        assert result["legacy_paused_preserved"] == 1
        assert e.blueprint["strict_timer"] is True
        assert timeline == (
            attempt.started_at,
            attempt.deadline_at,
            attempt.paused_at,
            attempt.status,
        )
        rollback(db, result["audit_id"])
        db.flush()
        assert e.blueprint == old
        assert timeline == (
            attempt.started_at,
            attempt.deadline_at,
            attempt.paused_at,
            attempt.status,
        )
