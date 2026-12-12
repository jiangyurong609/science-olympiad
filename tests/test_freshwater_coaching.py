from copy import deepcopy
from sqlalchemy import select
from app.core.database import SessionLocal
from app.models.entities import Event,Question,Lesson,LessonVersion
from app.services import teaching_insights as ti
from app.services.freshwater_coaching import coverage
from test_teaching_drilldowns import setup_evidence,auth

def test_recorded_topic_is_exact_version_and_overview_matches_detail(client,admin_token):
 ids=setup_evidence()
 with SessionLocal() as db:
  event=db.get(Event,ids['event']);event.slug='dynamic-planet-b-2027'
  for i,qid in enumerate(ids['questions']):
   q=db.get(Question,qid);q.generation_provenance={'subtopic':'groundwater'}
   if i==3:q.version=2 # An edited tag cannot label the immutable version-1 response.
  core=Lesson(event_id=event.id,slug='fw-core-new',title='New core',status='published',current_version=1)
  db.add(core);db.flush();db.add(LessonVersion(lesson_id=core.id,version=1,content=[{'type':'opening','body':'Essential science.'}]))
  old=db.get(Lesson,ids['lesson']);old.status='reference';db.commit()
  full=ti.exam_evidence(db,event.id,student_id=ids['student'])
  thin=ti.exam_summary_evidence(db,event.id,ids['student'])
  assert ti.topic_rows(full)==ti.topic_rows(thin)
  assert [r['topic'] for r in full[:3]]==['Groundwater and hydraulic head']*3
  assert full[3]['topic']=='Physical properties'
  before=deepcopy(db.get(Question,ids['questions'][0]).answer_spec)
 data=client.get(f"/api/content/insights/{ids['event']}/students/{ids['student']}",headers=auth(admin_token)).json()
 assert len(data['coverage'])==12
 assert next(r for r in data['coverage'] if r['topic']=='Groundwater and hydraulic head')['graded']==2 # third response pending
 assert next(r for r in data['coverage'] if r['topic']=='Karst processes and flow')['graded']==0
 assert len(data['lessons'])==2 # unstarted current core + saved earlier lesson
 assert sum(l['is_reference'] for l in data['lessons'])==1
 assert any(not l['learners'] for l in data['lessons'] if not l['is_reference'])
 with SessionLocal() as db:assert db.get(Question,ids['questions'][0]).answer_spec==before
 assert client.get(f"/api/content/insights/{ids['event']}/students/{ids['student']}",headers=auth(ids['student_token'])).status_code==403

def test_zero_evidence_is_not_mastery():
 rows=coverage([])
 assert len(rows)==12 and all(r['graded']==0 for r in rows)
 assert all(r['lesson']['url'].startswith('/courses/2027/dynamic-planet-b-2027/lesson/fw-core-2027-') for r in rows)

def test_prior_rotation_retains_history_but_cannot_inflate_freshwater_accuracy(client):
 from app.models.entities import Exam,Response
 ids=setup_evidence()
 with SessionLocal() as db:
  ex=db.get(Exam,ids['exam']);ex.blueprint={'hidden_reason':'off-topic for 2027 Dynamic Planet (Earth fresh waters); format-only'};db.commit()
  original=deepcopy(db.get(Response,ids['responses'][0]).diagnostic)
  full=ti.exam_evidence(db,ids['event'],student_id=ids['student']);thin=ti.exam_summary_evidence(db,ids['event'],ids['student'])
  assert ti.summary(full)==ti.summary(thin)
  assert ti.summary(full)['graded']==0 and ti.summary(full)['excluded']==4
  assert all(r['topic']=='Prior-season practice (outside current scope)' for r in full)
  assert full[0]['earned']==2 and 'insight_exclusion' in full[0]['diagnostic']
  assert db.get(Response,ids['responses'][0]).diagnostic==original
  ex.blueprint={'historical_import_audit':'freshwater-2026-11-29'};db.commit()
  held=ti.exam_evidence(db,ids['event'],student_id=ids['student'])
  assert ti.summary(held)['graded']==0 and all(r['topic']=='Physical properties'for r in held)
  assert all(r['exclusion'].startswith('Incomplete historical import') for r in held)
  assert ti.summary(held)==ti.summary(ti.exam_summary_evidence(db,ids['event'],ids['student']))
