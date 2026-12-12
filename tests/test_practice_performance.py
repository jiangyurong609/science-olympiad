"""Catalog optimizations retain exposure policy and reuse request-local assignment evidence."""
from collections import Counter
from sqlalchemy import select
from app.core.database import SessionLocal
from app.models.entities import Event, Exam, User
from app.services import student_visibility as sv


def test_catalog_classifies_pending_once_and_preserves_refusals(client, student_token, monkeypatch):
    with SessionLocal() as db:
        event = Event(slug='practice-perf', name='Rocks', division='B', season=2027)
        db.add(event); db.flush()
        papers = [Exam(event_id=event.id,title=title,duration_minutes=50,question_ids=[],
                       published=True,disposition=sv.DISPOSITION_PENDING,release_class='machine_practice')
                  for title in ['Ready','Needs review']]
        db.add_all(papers);db.commit();eid=event.id
    calls=Counter()
    def classify(db, exam):
        calls[exam.id]+=1
        return sv.DISPOSITION_MACHINE_PRACTICE if exam.title=='Ready' else sv.DISPOSITION_UNREVIEWED_PRACTICE
    monkeypatch.setattr(sv,'classify_exam',classify)
    result=client.get(f'/api/exams?event_id={eid}',headers={'Authorization':f'Bearer {student_token}'})
    assert result.status_code==200
    rows={r['title']:r for r in result.json()}
    assert rows['Ready']['startable'] and rows['Ready']['release_class']=='machine_practice'
    assert not rows['Needs review']['startable'] and rows['Needs review']['blocked_reason']
    assert rows['Needs review']['release_class']=='unreviewed_practice'
    assert list(calls.values())==[1,1]
    with SessionLocal() as db:
        assert all(e.disposition==sv.DISPOSITION_PENDING for e in db.scalars(select(Exam)))


def test_dashboard_reuses_assignments_in_daily_plan(client, student_token, monkeypatch):
    from app.api import routes
    from app.services import targeted_assignments
    calls=[]
    def assignments(db, uid):
        calls.append(uid);return []
    monkeypatch.setattr(routes,'targeted_for_student',assignments)
    monkeypatch.setattr(targeted_assignments,'for_student',lambda *a: (_ for _ in ()).throw(AssertionError('Assignment policy must not be recomputed')))
    result=client.get('/api/student/dashboard',headers={'Authorization':f'Bearer {student_token}'})
    assert result.status_code==200,result.text
    assert len(calls)==1
    assert result.json()['targeted_assignments']==[]
