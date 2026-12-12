"""Immutable repair publication and rollback preserve student work and earned gates."""
from copy import deepcopy
from datetime import datetime,timedelta,timezone
from sqlalchemy import select
from app.core.database import SessionLocal
from app.models.entities import Event,Exam,ExamItem,Question,Attempt,Response,User
from scripts.release_rm_audit_repairs import publish,rollback

def test_revision_and_rollback_keep_old_snapshots_grades_and_deadlines(client):
    now=datetime.now(timezone.utc)
    with SessionLocal() as db:
        db.add(Event(id=61,slug='repair-rocks',name='Rocks',division='B',season=2027))
        db.add(User(id=16,email='repair@example.com',full_name='Learner',password_hash='local-test',role='student'))
        q=Question(event_id=61,stem='Original identity',choices=[],question_type='short_answer',answer_spec={'answer':'Quartz','accepted':['Quartz'],'points':2})
        db.add(q);db.flush()
        old=Exam(id=457,event_id=61,title='Old paper',published=True,question_ids=[q.id],blueprint={'strict_timer':True,'retained':'value'})
        db.add(old);db.flush();snap={'stem':q.stem,'answer_spec':q.answer_spec}
        row=ExamItem(exam_id=old.id,question_id=q.id,position=0,snapshot=deepcopy(snap));db.add(row)
        attempt=Attempt(exam_id=old.id,user_id=16,status='graded',submitted_at=now,deadline_at=now+timedelta(minutes=50),score=1,max_score=2)
        db.add(attempt);db.flush();response=Response(attempt_id=attempt.id,question_id=q.id,answer={'text':'partial observation'},points_awarded=1)
        db.add(response);db.commit();deadline=attempt.deadline_at
        items=[]
        for pos,name in enumerate(['Quartz','Calcite'],1):
            items.append({'position':pos,'snapshot':{'stem':'Identify '+name,'question_type':'short_answer','choices':[],'assets':[],'answer_spec':{'answer':name,'accepted':[name],'points':1},'citations':[{'url':'https://www.usgs.gov'}]},'provenance':{'import_kind':'generated_original_station','original':True,'answer_computed_from':'fixture computed key','topic_tags':['identity'],'category':'identify' if pos==1 else 'application'}})
        plan={'old_exam_id':457,'duration_minutes':50,'title':'Revised paper','blueprint':{},'instructions':'Strict timed practice','profile':{'points':2,'questions':2,'identification_point_share':0.5,'strict_timer':True},'items':items}
        r=publish(db,plan,{},audited_snapshots=[snap])
        assert not old.published and db.get(Exam,r['exam_id']).published
        assert db.get(Exam,r['exam_id']).disposition=='machine_practice'
        assert row.snapshot==snap and response.answer=={'text':'partial observation'} and response.points_awarded==1
        assert attempt.score==1 and attempt.max_score==2 and attempt.deadline_at==deadline
        rollback(db,r['exam_id']);db.flush()
        assert old.published and old.blueprint=={'strict_timer':True,'retained':'value'}
        assert not db.get(Exam,r['exam_id']).published
        assert row.snapshot==snap and attempt.deadline_at==deadline and attempt.score==1
        assert db.scalar(select(Response).where(Response.id==response.id)).points_awarded==1


def test_retirement_refuses_to_hide_an_ongoing_saved_attempt(client):
    import pytest
    from scripts.release_rm_audit_repairs import assert_retirement_safe
    with SessionLocal() as db:
        db.add(Event(id=61,slug='active-rocks',name='Rocks',division='B',season=2027))
        db.add(User(id=16,email='active@example.com',full_name='Learner',password_hash='local-test',role='student'))
        db.flush();old=Exam(event_id=61,title='Active exam',published=True);db.add(old);db.flush()
        db.add(Attempt(exam_id=old.id,user_id=16,status='in_progress',deadline_at=datetime.now(timezone.utc)+timedelta(minutes=30)));db.flush()
        with pytest.raises(ValueError,match='visible resumption path'):assert_retirement_safe(db,old)
        assert old.published
