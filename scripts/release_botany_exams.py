"""Review-gated, reversible course release and ONE paper per invocation; dry-run default."""
import argparse,copy,hashlib,json,os
from pathlib import Path
from sqlalchemy import select,text,create_engine
from sqlalchemy.orm import Session
from app.models.entities import Event,Exam,ExamItem,AuditLog
from app.services.botany_content import ROOT,FOLDER
from app.services import academic_exam_loader as loader
from app.services.student_visibility import can_start_new_attempt
from scripts.review_rm_course_bridge import digest
from scripts.repair_dp_historical_metadata import protected
from scripts.review_botany_exams import PROTOCOL,require_review,review_input
from scripts.build_botany_course import CACHE
OUT=ROOT/'output/academic-expansion-2026-11-29/botany';ACTION='botany_exam_20261201'

def validate_exam(test):
 from app.services.scientific_text import ensure_readable
 from app.services.scoring import is_servable
 from app.services.botany_coaching import LABELS
 from scripts.review_botany_images import require_images
 ensure_readable([test['instructions'],*[{k:i[k]for k in ['stem','choices','answer','explanation','rubric_criteria']}for i in test['items']]])
 assert test['duration_minutes']==50 and test['strict_timer']and test['level']=='regional'
 assert len(test['items'])==64 and sum(i['points']for i in test['items'])==80
 assert [i['position']for i in test['items']]==list(range(1,65))
 assert len({i['kind']for i in test['items']})==16
 assert {t:sum(i['question_type']==t for i in test['items'])for t in ['single_choice','numeric','short_answer']}=={'single_choice':40,'numeric':8,'short_answer':16}
 keys=['paper1-stem','paper1-vessels']if test['test_id'].endswith('-1')else['paper2-bundle','paper2-leaf']
 require_images(keys)
 expected={r['sha256']:r for r in json.load(open(FOLDER/'image-candidates.json'))if r['key']in keys};actual=set()
 for i in test['items']:
  assert i['tier'] in {'easy','medium','hard'}, ('Unsupported difficulty',i['position'])
  assert is_servable(i['question_type'],loader.answer_spec(i),i['stem'],i['assets']),('Unusable item',i['position'])
  assert i['topic']in LABELS and i.get('coaching_topic',i['topic'])in LABELS and i['science_source']and i['answer']
  if i['question_type']=='single_choice':assert len(set(i['choices']))==4 and i['choices'][i['correct_index']]==i['answer']
  if i['question_type']=='short_answer':
   assert len(i['rubric_criteria'])==i['points']==2
   assert i['grading_context']['criteria']==i['rubric_criteria'], ('Stale operational rubric',i['position'])
  if i['question_type']=='numeric':assert i['points']==1 and float(i['tolerance'])>=0
  for image in i['assets']:
   raw=(ROOT/image['file']).read_bytes();assert hashlib.sha256(raw).hexdigest()==image['sha256']
   import base64
   assert base64.b64decode(image['url'].split(',',1)[1])==raw
   if image['kind']=='photo':
    record=expected[image['sha256']];actual.add(image['sha256'])
    assert image['attribution']==record['artist']+' · '+record['license']and image['attribution_url']==record['source_url']and image['license_url']==record['license_url']
 assert actual==set(expected)
 return test['profile']

def evidence_meta(test,suite,report):
 from scripts.audit_botany_exam_experience import require_experience
 experience_sha=require_experience(test)
 numeric=json.load(open(FOLDER/'numeric-key-verification.json'))
 assert numeric.get('all_passed')is True and numeric.get('suite_sha256')==digest(suite),'Failed/stale independent numeric verification'
 require_review(test,report);index=json.load(open(CACHE/'index.json'));evidence={}
 for topic in sorted({i['kind']for i in test['items']}):
  _,_,sha=review_input(test,topic);r=report['checks'][test['test_id']+'/'+topic];c=r['critique'];checks={i['position']:i for i in c['item_checks']};blind={i['position']:i for i in r['blind']['answers']}
  for i in test['items']:
   if i['kind']!=topic:continue
   support=[]
   for url in i.get('science_sources',[i['science_source']]):
    source=index[url];assert source['usable']and source['status']==200
    support.append({'url':url,'sha256':source['sha256'],'title':source['title']})
   evidence[i['position']]={'experience_input_sha256':experience_sha,'protocol':PROTOCOL,'input_sha256':sha,'passed':r['passed'],'independent_solver':blind[i['position']],'independent_verifier':{**checks[i['position']],'passed':c['passed'],'errors':c['errors']},'source_support':support}
 return{**suite['meta'],'reviewed_spec_sha256':loader.spec_sha256(test),'item_evidence':evidence}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--test-id',required=True);p.add_argument('--prod',action='store_true');p.add_argument('--apply',action='store_true');p.add_argument('--rollback',action='store_true');p.add_argument('--db-url');a=p.parse_args()
 plan=json.load(open(FOLDER/'course.json'));suite=json.load(open(FOLDER/'exams.json'));test=next(t for t in suite['tests']if t['test_id']==a.test_id)
 if not a.rollback:
  validate_exam(test);meta=evidence_meta(test,suite,json.load(open(FOLDER/'exam-review/review.json')))
 if not a.apply:print(json.dumps({'dry_run':True,'test_id':a.test_id,'rollback':a.rollback}));return
 if a.prod:assert os.getenv('SOPLAT_PROD_WRITE')=='1'and os.getenv('SOPLAT_PROD_EXPOSE')=='1'
 if not a.rollback:
  if a.prod:
   from scripts.build_rm_expanded_mocks import store_inline_assets
   meta['asset_storage_keys']=store_inline_assets(test,namespace='botany-2027')
  else:meta['asset_storage_keys']={v['sha256']:'exam-assets/botany-2027/'+v['sha256']+('.jpg'if v['content_type']=='image/jpeg'else'.png')for i in test['items']for v in i['assets']}
 if a.prod:
  from scripts.release_rm_station_exam import connect
  engine=connect()
 else:
  assert a.db_url and a.db_url.startswith('sqlite:');engine=create_engine(a.db_url)
 with Session(engine)as db:
  if a.prod:db.execute(text('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ'))
  event=db.scalar(select(Event).where(Event.slug==plan['event_slug'],Event.division=='B',Event.season==2027));assert event
  if a.rollback:
   existing=[e for e in loader.find_existing(db,event,test['test_id'])if not(e.blueprint or{}).get('retired')]
   result=loader.retire_test(db,event,test['test_id'],'Reversible Botany release rollback')
   for ex in existing:
    prior=ex.blueprint.get('coach_replaces')
    if prior:
     old=db.get(Exam,prior['id']);assert old and old.blueprint.get('archived_by_coach_exam')==ex.id
     old.published=prior['published'];old.blueprint=prior['blueprint']
  else:
   # Replace only the explicitly mapped old paper. Saved attempts and immutable
   # item snapshots are fingerprinted before and after the metadata change.
   prior_id=None  # New papers: historical imports have separate reversible retirement audits.
   old=db.get(Exam,prior_id)if prior_id else None
   assert old is None or old.event_id==event.id
   before=protected(db,old.id)if old else None;result=loader.load_test(db,event,test,meta);eid=result.get('exam_id')or result['exam_ids'][0];ex=db.get(Exam,eid)
   rows=list(db.scalars(select(ExamItem).where(ExamItem.exam_id==eid).order_by(ExamItem.position)));assert len(rows)==64
   assert sum(r.snapshot['answer_spec']['points']for r in rows)==test['profile']['total_points']
   for row,i in zip(rows,test['items']):assert row.snapshot['answer_spec']==loader.answer_spec(i)
   if old and not ex.blueprint.get('coach_replaces'):
    assert old.published
    prior={'id':old.id,'published':old.published,'blueprint':copy.deepcopy(old.blueprint)}
    old.published=False;old.blueprint={**old.blueprint,'archived_by_coach_exam':ex.id,'archive_reason':'Replaced by reviewed original 2027 Observable Earth Botany practice; saved work retained'};ex.blueprint={**ex.blueprint,'coach_replaces':prior}
   ex.published=True;assert can_start_new_attempt(db,ex)[0]
   db.flush();db.expire_all()
   if old:assert before==protected(db,old.id)
   result.update(exam_id=eid,published=True,protected_unchanged=before)
  db.add(AuditLog(action='botany_exam_rollback'if a.rollback else'botany_exam_release',entity_type='exam',entity_id=a.test_id,details=result));db.commit()
 engine.dispose();OUT.mkdir(exist_ok=True,parents=True);path=OUT/f"{'prod'if a.prod else'local'}-{a.test_id}-{'rollback'if a.rollback else'release'}.json";path.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))

if __name__=='__main__':main()
