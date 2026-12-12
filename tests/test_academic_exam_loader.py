"""Real API flow for machine-labelled reviewed content and strict immutable attempts."""
import copy
import pytest
from sqlalchemy import select
from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.models.entities import Event,Exam,ExamItem,User,Question,Attempt
from app.services import academic_exam_loader as loader
from app.services.student_visibility import can_start_new_attempt,classify_exam
from tests.test_academic_assessment_evidence import evidence_pair

def fixture_test():
 items=[];proof={}
 for n,kind in enumerate(['single_choice','short_answer'],1):
  q,_=evidence_pair(kind);spec=q.answer_spec
  items.append({'position':n,'question_type':kind,'stem':q.stem,'choices':q.choices,'correct_index':spec.get('correct_index'),'answer':spec.get('answer','b'),'accepted':[],'points':spec['points'],'rubric':spec.get('rubric',''),'rubric_criteria':spec.get('rubric_criteria',[]),'grading_context':{'figure_data':{'fixture':True}},'assets':[],'scenario':'fixture','section':'Fixture','topic':'ap_resp_structure','kind':'fixture','tier':'medium','science_source':'https://example.org/reference','tiebreaker':False,'estimated_seconds':30,'data_interpretation':False,'explanation':q.explanation})
  proof[n]=copy.deepcopy(q.validation_report['source_reviewed_practice'])
 t={'test_id':'academic-fixture-only','title':'Synthetic QA fixture','duration_minutes':50,'instructions':'One reference sheet. Enter your own work.','items':items,'scenarios':[{'scenario':'fixture','figure_no':1,'items':[1,2]}],'profile':{'fixture_only':True},'timing_target':{'student_calibrated':False}}
 return t,{'generator_version':'fixture','reviewed_spec_sha256':loader.spec_sha256(t),'item_evidence':proof}

def test_loader_refuses_stale_or_partial_evidence(client):
 t,meta=fixture_test()
 with SessionLocal()as db:
  e=Event(slug='anatomy-and-physiology-b-2027',name='Anatomy',division='B',season=2027,season_status='current');db.add(e);db.flush()
  bad=copy.deepcopy(meta);bad['item_evidence'].pop(2)
  with pytest.raises(ValueError,match='Incomplete'):loader.load_test(db,e,t,bad)
  changed=copy.deepcopy(t);changed['items'][0]['stem']='Changed after review'
  with pytest.raises(ValueError,match='exact paper'):loader.load_test(db,e,changed,meta)
  bad=copy.deepcopy(meta);bad['item_evidence'][1]['independent_verifier']['grounding_supported']=False
  with pytest.raises(ValueError,match='Independent evidence'):loader.load_test(db,e,t,bad)
  db.rollback()

def test_api_starts_blank_private_strict_attempt_and_retirement_preserves_it(client):
 t,meta=fixture_test()
 with SessionLocal()as db:
  e=Event(slug='anatomy-and-physiology-b-2027',name='Anatomy',division='B',season=2027,season_status='current');db.add(e)
  u=User(email='anatomy-fixture@example.com',full_name='QA learner',role='student',division='B',is_active=True);db.add(u);db.flush()
  result=loader.load_test(db,e,t,meta);ex=db.get(Exam,result['exam_id']);assert not ex.published and ex.disposition=='machine_practice'
  assert all(q.status=='machine_validated'for q in db.scalars(select(Question).where(Question.event_id==e.id)))
  ex.published=True;assert can_start_new_attempt(db,ex)[0];db.commit();eid,uid,eventid=ex.id,u.id,e.id
 headers={'Authorization':'Bearer '+create_access_token(str(uid))}
 response=client.post(f'/api/exams/{eid}/start',headers=headers);assert response.status_code==200;body=response.json()
 assert body['strict_timer']and not body['pausable']and body['restored_response_count']==0
 assert body['instructions']==t['instructions']
 listed=client.get('/api/exams',headers=headers).json()
 assert next(e for e in listed if e['id']==eid)['instructions']==t['instructions']
 assert all(q['saved_answer']is None and 'answer_spec'not in q and 'validation_report'not in q for q in body['questions'])
 assert client.get(f'/api/content/insights/{eventid}/students/{uid}',headers=headers).status_code==403
 with SessionLocal()as db:
  snapshot=copy.deepcopy(db.scalar(select(ExamItem).where(ExamItem.exam_id==eid).order_by(ExamItem.position)).snapshot)
  q=db.get(Question,db.get(Exam,eid).question_ids[0]);q.answer_spec={'correct_index':0,'points':1};db.flush()
  assert classify_exam(db,db.get(Exam,eid))=='unreviewed_practice'
  assert not can_start_new_attempt(db,db.get(Exam,eid))[0]
  loader.retire_test(db,db.get(Event,eventid),t['test_id'],'QA rollback');db.commit()
  assert db.get(Attempt,body['attempt_id'])is not None
  assert db.scalar(select(ExamItem).where(ExamItem.exam_id==eid).order_by(ExamItem.position)).snapshot==snapshot


def test_a_tissue_photo_is_not_mislabeled_as_the_shared_schematic():
 from app.services.academic_exam_loader import figure_presentation
 items=[{'position':41,'scenario':'linings','micrograph_key':'colon','assets':[{'sha256':'photo'}]},
        {'position':42,'scenario':'linings','assets':[{'sha256':'schematic'}]},
        {'position':43,'scenario':'linings','assets':[{'sha256':'schematic'}]},
        {'position':48,'scenario':'linings','assets':[]}]
 assert figure_presentation(items[0],{'figure_no':5},items)=={'figure_no':None,'cluster_positions':[41]}
 assert figure_presentation(items[1],{'figure_no':5},items)=={'figure_no':5,'cluster_positions':[42,43]}
 assert figure_presentation(items[3],{'figure_no':5},items)=={'figure_no':None,'cluster_positions':[]}


def test_heredity_loads_with_its_own_evidence_and_rejects_wrong_topics(client):
 from app.services.academic_assessment_evidence import protocol_for
 t,meta=fixture_test()
 for i in t['items']:i['topic']='heredity_pcr'
 meta['reviewed_spec_sha256']=loader.spec_sha256(t)
 for r in meta['item_evidence'].values():r['protocol']=protocol_for('heredity-b-2027')
 with SessionLocal()as db:
  e=Event(slug='heredity-b-2027',name='Heredity',division='B',season=2027,season_status='current');db.add(e);db.flush()
  bad=copy.deepcopy(t);bad['items'][0]['topic']='ap_resp_structure'
  with pytest.raises(ValueError,match='teaching topic'):loader.load_test(db,e,bad,meta)
  bad_meta=copy.deepcopy(meta);bad_meta['item_evidence'][1]['protocol']='anatomy-blind-source-image-review-v3'
  with pytest.raises(ValueError,match='another subject'):loader.load_test(db,e,t,bad_meta)
  result=loader.load_test(db,e,t,meta);ex=db.get(Exam,result['exam_id'])
  assert ex.disposition=='machine_practice' and not ex.published
  for row in db.scalars(select(ExamItem).where(ExamItem.exam_id==ex.id)):
   q=db.get(Question,row.question_id)
   assert q.generation_provenance['coaching_subtopic']=='heredity_pcr'
   assert q.validation_report['source_reviewed_practice']['protocol']==protocol_for(e.slug)
  db.rollback()


@pytest.mark.parametrize('corrupted',["Uncertainty is \x1770.3", "producer \x1e consumer"])
def test_broken_pdf_symbols_cannot_be_loaded_as_graded_questions(client,corrupted):
 t,meta=fixture_test();t['items'][0]['stem']=corrupted
 meta['reviewed_spec_sha256']=loader.spec_sha256(t)
 with SessionLocal()as db:
  event=Event(slug='anatomy-and-physiology-b-2027',name='Anatomy',division='B',season=2027,season_status='current');db.add(event);db.flush()
  with pytest.raises(ValueError,match='Unreadable control characters'):loader.load_test(db,event,t,meta)
  assert not list(db.scalars(select(Question).where(Question.event_id==event.id)))
  db.rollback()
