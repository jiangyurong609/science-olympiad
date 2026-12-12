"""Autosaves in flight when the clock runs out must not turn into 500s.

Production, 2026-11-10: three concurrent PUT /responses past the deadline each called
finalize_attempt; the unique constraints let one win and the others raised IntegrityError.
"""
from sqlalchemy.exc import IntegrityError

from app.api import routes
from app.models.entities import AttemptStatus


class _Db:
    def __init__(self):
        self.rolled_back = False
        self.refreshed = False

    def rollback(self):
        self.rolled_back = True

    def refresh(self, attempt):
        self.refreshed = True
        attempt.status = self.after


class _Attempt:
    id = 1
    status = AttemptStatus.IN_PROGRESS.value


def _lose_race(monkeypatch):
    monkeypatch.setattr(routes, "grade_attempt_overrides", lambda db, a: None)

    def boom(*a, **k):
        raise IntegrityError("insert", {}, Exception("uq_attempt_submission"))
    monkeypatch.setattr(routes, "finalize_attempt", boom)


def test_losing_the_grading_race_returns_the_already_graded_attempt(monkeypatch):
    _lose_race(monkeypatch)
    db, attempt = _Db(), _Attempt()
    db.after = AttemptStatus.REMEDIATION_OPEN.value   # the winner committed
    assert routes._finalize_graded(db, attempt) is attempt
    assert db.rolled_back and db.refreshed


def test_a_real_integrity_error_is_still_raised(monkeypatch):
    _lose_race(monkeypatch)
    db, attempt = _Db(), _Attempt()
    db.after = AttemptStatus.IN_PROGRESS.value        # nobody graded it: this is a genuine fault
    try:
        routes._finalize_graded(db, attempt)
    except IntegrityError:
        return
    raise AssertionError("a genuine integrity error was swallowed")
