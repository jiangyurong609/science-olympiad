from datetime import datetime, timedelta, timezone
from sqlalchemy import select, func
from app.core.database import SessionLocal
from app.models.entities import User, Event, Question, Exam, ExamItem, Attempt, Response, AttemptSubmission, AuditLog
from app.services import attempt_deadlines as deadlines


def fixture(db, *, short=False, active=True, paused=False, future=False):
    n=db.scalar(select(func.count()).select_from(User))
    user=User(email=f'deadline{n}@example.com',full_name='Deadline learner',role='student',is_active=active)
    event=Event(slug=f'deadline{n}',name='Deadline event',division='B',season=2027)
    db.add_all([user,event]);db.flush()
    spec={'answer':'quartz','points':4} if short else {'correct_index':0,'points':4}
    q=Question(event_id=event.id,stem='Identify the specimen',question_type='short_answer' if short else 'single_choice',answer_spec=spec,choices=['Quartz','Calcite'])
    blank=Question(event_id=event.id,stem='Unanswered question',question_type='single_choice',answer_spec={'correct_index':0,'points':2},choices=['A','B'])
    db.add_all([q,blank]);db.flush()
    exam=Exam(event_id=event.id,title='Deadline paper',duration_minutes=50,question_ids=[q.id,blank.id]);db.add(exam);db.flush()
    for position, question in enumerate([q,blank],1):
        db.add(ExamItem(exam_id=exam.id,question_id=question.id,position=position,snapshot={'stem':question.stem,'question_type':question.question_type,'choices':question.choices,'answer_spec':question.answer_spec}))
    now=datetime.now(timezone.utc)
    deadline=now+timedelta(minutes=10) if future else now-timedelta(days=1)
    a=Attempt(exam_id=exam.id,user_id=user.id,started_at=deadline-timedelta(minutes=50),deadline_at=deadline,paused_at=now if paused else None)
    db.add(a);db.flush()
    answer={'text':'quartz'} if short else {'selected_index':0}
    db.add(Response(attempt_id=a.id,question_id=q.id,answer=answer,sequence_number=3));db.commit()
    return a,q,answer


def test_closed_browser_attempt_is_submitted_at_deadline_and_graded_once():
    with SessionLocal() as db:
        a,q,answer=fixture(db,short=True)
        result=deadlines.sweep_deadlines(db)
        assert result['expired']==[a.id] and result['graded']==[a.id]
        db.refresh(a)
        assert a.score==4 and a.max_score==6 and a.time_spent_seconds==3000
        assert a.submitted_at==a.deadline_at and a.status!='in_progress'
        response=db.scalar(select(Response).where(Response.attempt_id==a.id,Response.question_id==q.id))
        assert response.answer==answer and response.sequence_number==3
        submission=db.scalar(select(AttemptSubmission).where(AttemptSubmission.attempt_id==a.id))
        assert submission.submission_kind=='deadline_expired'
        manifest=submission.manifest_hash
        assert deadlines.sweep_deadlines(db)=={'expired':[],'graded':[],'pending':[],'failed':[]}
        assert db.scalar(select(func.count()).select_from(AttemptSubmission))==1
        assert submission.manifest_hash==manifest


def test_sweep_leaves_live_paused_and_disabled_accounts_untouched():
    with SessionLocal() as db:
        rows=[fixture(db,future=True)[0],fixture(db,paused=True)[0],fixture(db,active=False)[0]]
        assert not deadlines.sweep_deadlines(db)['expired']
        for a in rows:
            db.refresh(a);assert a.submitted_at is None and a.status=='in_progress'


def test_outage_freezes_submission_and_later_retry_preserves_it(monkeypatch):
    with SessionLocal() as db:
        a,q,answer=fixture(db,short=True)
        original=deadlines.grade_attempt_overrides
        monkeypatch.setattr(deadlines,'grade_attempt_overrides',lambda *args: {})
        assert deadlines.sweep_deadlines(db)['pending']==[a.id]
        db.refresh(a);assert a.submitted_at and a.score is None and a.status=='submitted'
        sub=db.scalar(select(AttemptSubmission).where(AttemptSubmission.attempt_id==a.id))
        frozen=(a.submitted_at,a.deadline_at,sub.manifest_hash,a.time_spent_seconds)
        monkeypatch.setattr(deadlines,'grade_attempt_overrides',original)
        assert deadlines.sweep_deadlines(db)['graded']==[a.id]
        db.refresh(a);assert a.score==4 and frozen==(a.submitted_at,a.deadline_at,sub.manifest_hash,a.time_spent_seconds)
        assert db.scalar(select(Response).where(Response.attempt_id==a.id,Response.question_id==q.id)).answer==answer


def test_one_failed_submission_does_not_block_other_expired_attempts(monkeypatch):
    with SessionLocal() as db:
        first=fixture(db)[0];second=fixture(db)[0]
        original=deadlines.finalize_attempt
        def fail_one(db,attempt,**kwargs):
            if attempt.id==first.id:raise RuntimeError('simulated storage failure')
            return original(db,attempt,**kwargs)
        monkeypatch.setattr(deadlines,'finalize_attempt',fail_one)
        result=deadlines.sweep_deadlines(db)
        assert first.id in result['failed'] and second.id in result['expired']
        db.refresh(second);assert second.score==4
