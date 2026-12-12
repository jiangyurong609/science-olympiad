"""Subject boundaries, original data, scoring and safe coaching for the first expansion."""
import copy,json,math,re
from pathlib import Path
from unittest.mock import patch
import pytest
from app.services.meteorology_content import FOLDER,ROOT,datasets
from app.services import academic_coaching,meteorology_coaching,meteorology_exam_loader as loader
from app.services.lesson_blocks import student_safe,ungradeable_checkpoints
from app.services.answer_grading import grade_single


def test_authoring_scope_keeps_builds_and_trials_out_of_new_work():
 p=json.loads((ROOT/'data/review/academic-expansion-2027/plan.json').read_text())
 assert len(p['priority_events'])==14
 slugs={r['event_slug']for r in p['priority_events']}
 assert 'meteorology-b-2027'in slugs and 'anatomy-and-physiology-b-2027'in slugs
 assert all(not any(b in s for b in ['roller-coaster','boomilever','code-craze','hovercraft','thermodynamics'])for s in slugs)
 assert p['deferred']['thermodynamics']


def test_course_is_condensed_gradeable_and_keeps_advanced_level_explicit():
 p=json.load(open(FOLDER/'course.json'))
 assert len(p['lessons'])==14 and sum(b['type']=='checkpoint'for l in p['lessons']for b in l['blocks'])==28
 for l in p['lessons']:
  assert l['citations'] and not ungradeable_checkpoints(l['blocks'])
  assert (l['level']=='state_nationals')==(l['slug'].endswith('advanced'))
  assert all(not {'correct_index','answer_index','spec'}&student_safe(b,n).keys()for n,b in enumerate(l['blocks']))
  for b in l['blocks']:
   for a in b.get('images',[]):assert (ROOT/a['file']).is_file()
 assert len(set(s for l in p['lessons']for s in l['source_lessons']))==26


def test_two_papers_have_real_data_coverage_level_limits_and_independent_stimuli():
 s=json.load(open(FOLDER/'exams.json'))
 for t in s['tests']:
  assert t['duration_minutes']==50 and t['strict_timer'] and t['level']=='regional'
  assert len(t['items'])==50 and sum(i['points']for i in t['items'])==100
  assert sum(i['data_interpretation']for i in t['items'])>=25
  assert set(t['profile']['topic_count'])==set(meteorology_coaching.LABELS)-{'met_advanced'}
  for i in t['items']:
   if i['data_interpretation']:assert i['assets']
   if i['question_type']=='short_answer':assert len(loader._answer_spec(i)['rubric_criteria'])==2
   if i['question_type']=='single_choice':assert i['choices'][i['correct_index']]==i['answer']
  assert t['timing_target']['student_calibrated']is False
  assert sum(i['tiebreaker']for i in t['items'])>=1
 for a,b in zip(s['tests'][0]['scenarios'],s['tests'][1]['scenarios']):assert a['data']!=b['data']
 course_images={a['sha256']for l in json.load(open(FOLDER/'course.json'))['lessons']for b in l['blocks']for a in b.get('images',[])}
 exam_images={a['sha256']for t in s['tests']for i in t['items']for a in i['assets']}
 assert not course_images&exam_images


def test_independent_quantitative_keys_and_key_transport():
 s=json.load(open(FOLDER/'exams.json'))
 for v,t in enumerate(s['tests'],1):
  d=datasets(v)
  oracle={1:(int(d['surface']['slp_code'][0])+(10000 if int(d['surface']['slp_code'][0])<500 else 9000))/10,
   2:int(re.search(r'\b\d{3}(\d{2})G',d['surface']['metar']).group(1)),
   10:d['profiles']['T_C'][2]-d['profiles']['Td_C'][2],18:max(d['storm']['gust_mph']),19:sum(d['storm']['rain_mm']),
   22:max(a+b for a,b in zip(d['tropical']['sea_level_m'],d['tropical']['surge_m'])),
   25:d['winter']['lake_length_km']if d['winter']['wind_from']=='W'else d['winter']['lake_width_km'],
   29:round(max(d['case']['wind_kt'])*1.15078,1)}
  for i in t['items']:
   if i['question_type']=='numeric':assert i['answer']==pytest.approx(oracle[i['position']])
  case=t['items'][29];want=100*(d['case']['wind_kt'][0]-d['case']['wind_kt'][1])/d['case']['wind_kt'][0]
  assert f'{want:.1f}%'in case['answer']


def test_teacher_coverage_never_invents_strength_or_cross_subject_links():
 rows=[{'topic':'Radar and satellite interpretation','state':'partial'}]
 cov=academic_coaching.coverage(rows,'meteorology-b-2027');assert len(cov)==14
 radar=next(c for c in cov if c['topic']=='Radar and satellite interpretation');assert radar['graded']==1 and 'met-core-2027-radar-satellite'in radar['lesson']['url']
 assert academic_coaching.recommendation('met_tropical')['url'].startswith('/courses/2027/meteorology')
 assert len(academic_coaching.coverage([],'dynamic-planet-b-2027'))==12
 assert academic_coaching.coverage([],'codebusters-b-2027')==[]
 assert academic_coaching.recommendation('unknown topic')is None


def test_grader_keeps_one_of_two_independent_points_for_valid_work():
 item=next(i for i in json.load(open(FOLDER/'exams.json'))['tests'][0]['items']if i['position']==20)
 snap={'stem':item['stem'],'question_type':'short_answer','answer_spec':loader._answer_spec(item)}
 with patch('app.services.answer_grading.grade_batch',return_value={0:{'credit':1},1:{'credit':0}}):
  got=grade_single(snap,{'text':'valid time conversion, arithmetic error'})
 assert got[1]==1 and got[2]['criterion_credit']==[1,0]


def test_loaded_paper_is_startable_blank_private_and_retired_work_survives(client,monkeypatch):
 from sqlalchemy import select
 from app.core.database import SessionLocal
 from app.core.security import create_access_token
 from app.models.entities import Event,Exam,ExamItem,User,Attempt
 from app.services.student_visibility import can_start_new_attempt
 s=json.load(open(FOLDER/'exams.json'));t=s['tests'][0]
 with SessionLocal()as d:
  event=Event(slug='meteorology-b-2027',name='Meteorology',division='B',season=2027,season_status='current');d.add(event);d.flush()
  user=User(email='met-test@example.com',full_name='Meteorology Learner',role='student',division='B',is_active=True);d.add(user);d.flush()
  r=loader.load_test(d,event,t,{**s['meta'],'asset_storage_keys':{a['sha256']:'exam-assets/test/'+a['sha256']+'.png'for i in t['items']for a in i['assets']}})
  exam=d.get(Exam,r['exam_id']);assert not exam.published and exam.disposition=='machine_practice'
  exam.published=True;assert can_start_new_attempt(d,exam)[0]
  snapshots=copy.deepcopy([x.snapshot for x in d.scalars(select(ExamItem).where(ExamItem.exam_id==exam.id).order_by(ExamItem.position))]);assert sum(x['answer_spec']['points']for x in snapshots)==100
  d.commit();eid,uid,eventid=exam.id,user.id,event.id
 h={'Authorization':'Bearer '+create_access_token(str(uid))}
 monkeypatch.setattr('app.services.media_storage.playback_urls',lambda keys:{key:'https://example.org/retained/'+key for key in keys})
 body=client.post(f'/api/exams/{eid}/start',headers=h);assert body.status_code==200;body=body.json()
 assert body['strict_timer'] and not body['pausable'] and body['restored_response_count']==0 and len(body['questions'])==50
 assert all(q['saved_answer']is None and 'answer_spec'not in q for q in body['questions'])
 assert all('key_description_private'not in a for q in body['questions']for a in q['assets'])
 assert client.get(f'/api/content/insights/{eventid}/students/{uid}',headers=h).status_code==403
 with SessionLocal()as d:
  loader.retire_test(d,d.get(Event,eventid),t['test_id'],'QA rollback');d.commit()
  assert not d.get(Exam,eid).published and d.get(Attempt,body['attempt_id'])is not None
  assert snapshots==[x.snapshot for x in d.scalars(select(ExamItem).where(ExamItem.exam_id==eid).order_by(ExamItem.position))]
