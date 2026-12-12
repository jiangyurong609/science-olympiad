"""Shared private figures sign once and preparing media never spends a fresh timer."""
from datetime import datetime,timedelta,timezone
from unittest.mock import patch
from sqlalchemy import select,func
from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.models.entities import Event,Exam,User,Attempt
from app.services import academic_exam_loader as loader,media_storage
from test_academic_exam_loader import fixture_test


def prepared():
 t,meta=fixture_test()
 for i in t['items']:i['assets']=[{'storage_key':'exam-assets/qa/shared.png','sha256':'qa-shared','alt':'Synthetic test figure','content_type':'image/png'}]
 meta['reviewed_spec_sha256']=loader.spec_sha256(t)
 with SessionLocal()as db:
  event=Event(slug='anatomy-and-physiology-b-2027',name='Anatomy',division='B',season=2027,season_status='current');user=User(email='figure-qa@example.com',full_name='QA',role='student',division='B',is_active=True);db.add_all([event,user]);db.flush()
  ex=db.get(Exam,loader.load_test(db,event,t,meta)['exam_id']);ex.published=True;db.commit()
  return ex.id,user.id,{'Authorization':'Bearer '+create_access_token(str(user.id))}


def test_start_and_review_sign_each_unique_private_image_once(client,monkeypatch):
 eid,uid,headers=prepared();calls=[];clock={'now':datetime.now(timezone.utc)};sign_finished=[]
 from app.api import routes
 class Clock(datetime):
  @classmethod
  def now(cls,tz=None):return clock['now']if tz else clock['now'].replace(tzinfo=None)
 monkeypatch.setattr(routes,'datetime',Clock)
 def sign(keys):
  assert keys==['exam-assets/qa/shared.png'];calls.append(keys);clock['now']+=timedelta(seconds=12);sign_finished.append(clock['now']);return{keys[0]:'https://example.org/signed.png'}
 monkeypatch.setattr(media_storage,'playback_urls',sign)
 monkeypatch.setattr(media_storage,'playback_url',lambda *a,**k:(_ for _ in()).throw(AssertionError('No per-question signing')))
 r=client.post(f'/api/exams/{eid}/start',headers=headers);assert r.status_code==200,r.text
 body=r.json();assert len(calls)==1
 assert datetime.fromisoformat(body['started_at'].replace('Z','+00:00'))==sign_finished[0]
 assert datetime.fromisoformat(body['deadline_at'].replace('Z','+00:00'))-sign_finished[0]==timedelta(minutes=50)
 assert all(q['assets'][0]['url']=='https://example.org/signed.png'for q in body['questions'])
 with SessionLocal()as db:
  attempt=db.get(Attempt,body['attempt_id']);attempt.status='scored';attempt.score=0;attempt.max_score=3;attempt.submitted_at=clock['now'];db.commit()
 review=client.get(f"/api/attempts/{body['attempt_id']}/answers",headers=headers)
 assert review.status_code==200,review.text
 assert len(calls)==2 and all(q['assets'][0]['url']=='https://example.org/signed.png'for q in review.json()['questions'])


def test_failed_figure_preparation_creates_no_attempt_and_exposes_no_key(client,monkeypatch):
 eid,uid,headers=prepared();monkeypatch.setattr(media_storage,'playback_urls',lambda keys:{})
 response=client.post(f'/api/exams/{eid}/start',headers=headers)
 assert response.status_code==503 and 'figures could not be loaded'in response.json()['detail']
 assert 'questions'not in response.json()
 with SessionLocal()as db:assert db.scalar(select(func.count(Attempt.id)).where(Attempt.user_id==uid,Attempt.exam_id==eid))==0
