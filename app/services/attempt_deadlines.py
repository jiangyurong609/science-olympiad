"""Server-side expiry independent of an open browser. Run through the scheduled job."""
from datetime import datetime, timezone
import logging
import time
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from app.models.entities import Attempt, AuditLog, Response, User
from app.services.answer_grading import grade_attempt_overrides
from app.services.scoring import finalize_attempt

log = logging.getLogger('soplat')


def sweep_deadlines(db: Session, *, now=None, limit=100, grading_seconds=240):
    now = now or datetime.now(timezone.utc)
    result = {'expired': [], 'graded': [], 'pending': [], 'failed': []}
    # Freeze all due submissions first. A slow/unavailable model must not leave
    # another student's exam open or lose the immutable submission manifest.
    ids = list(db.scalars(select(Attempt.id).join(User, User.id == Attempt.user_id).where(
        Attempt.status == 'in_progress', Attempt.submitted_at.is_(None),
        Attempt.paused_at.is_(None), Attempt.deadline_at.is_not(None),
        Attempt.deadline_at <= now, User.is_active.is_(True),
    ).order_by(Attempt.deadline_at, Attempt.id).limit(limit)))
    for attempt_id in ids:
        try:
            attempt = db.scalar(select(Attempt).where(
                Attempt.id == attempt_id, Attempt.status == 'in_progress',
                Attempt.submitted_at.is_(None), Attempt.paused_at.is_(None),
                Attempt.deadline_at <= now,
            ).with_for_update(skip_locked=True))
            if not attempt:
                db.rollback()
                continue
            db.add(AuditLog(action='attempt.deadline_auto_submit', entity_type='attempt',
                            entity_id=str(attempt.id), details={
                                'deadline_at': attempt.deadline_at.isoformat(),
                                'processed_at': now.isoformat(),
                                'previous_status': attempt.status,
                                'source': 'scheduled_deadline_sweep',
                            }))
            finalize_attempt(db, attempt, submission_kind='deadline_expired', defer_ungraded_short=True)
            result['expired'].append(attempt.id)
        except Exception:
            db.rollback()
            result['failed'].append(attempt_id)
            log.exception('deadline_submission_failed', extra={'attempt_id': attempt_id})
    # Oldest grading activity first rotates provider failures behind other work.
    # Existing finalized judgments are retained by grade_attempt_overrides.
    candidates = list(db.scalars(select(Attempt.id).join(User, User.id == Attempt.user_id)
        .outerjoin(Response, Response.attempt_id == Attempt.id).where(
            Attempt.submitted_at.is_not(None), Attempt.score.is_(None),
            Attempt.status == 'submitted', User.is_active.is_(True),
        ).group_by(Attempt.id).order_by(func.max(Response.updated_at), Attempt.id).limit(limit)))
    started = time.monotonic()
    for attempt_id in candidates:
        if time.monotonic() - started >= grading_seconds:
            break
        try:
            attempt = db.scalar(select(Attempt).where(Attempt.id == attempt_id,
                Attempt.score.is_(None), Attempt.submitted_at.is_not(None)).with_for_update(skip_locked=True))
            if not attempt:
                db.rollback()
                continue
            overrides = grade_attempt_overrides(db, attempt)
            db.add(AuditLog(action='attempt.scheduled_grading_retry', entity_type='attempt',
                            entity_id=str(attempt.id), details={'source': 'scheduled_deadline_sweep'}))
            finalize_attempt(db, attempt, submission_kind='grading_retry', overrides=overrides,
                             defer_ungraded_short=True)
            result['pending' if attempt.score is None else 'graded'].append(attempt.id)
        except Exception:
            db.rollback()
            result['failed'].append(attempt_id)
            log.exception('deadline_grading_failed', extra={'attempt_id': attempt_id})
    return result
