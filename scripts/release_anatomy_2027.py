"""Review-gated, reversible course release and ONE paper per invocation; dry-run default."""
import argparse,copy,hashlib,json,os
from pathlib import Path
from sqlalchemy import select,text,create_engine
from sqlalchemy.orm import Session
from app.models.entities import Event,Exam,ExamItem,AuditLog
from app.services.anatomy_content import ROOT,FOLDER
from app.services import academic_exam_loader as loader
from app.services.student_visibility import can_start_new_attempt
from scripts.release_rm_condensed_course import apply_course,rollback
from scripts.review_rm_course_bridge import digest
from scripts.repair_dp_historical_metadata import protected
from scripts.review_anatomy_exams import require_review,review_input
from scripts.build_anatomy_course import CACHE
OUT=ROOT/'output/academic-expansion-2026-11-29/anatomy';ACTION='anatomy_core_20261129'

def validate_course(plan):
 from app.services.lesson_blocks import ungradeable_checkpoints,student_safe,block_is_empty
 reports=json.load(open(FOLDER/'course-review/review.json'))['checks'];rules=(ROOT/plan['rules_path']).read_text()
 assert len(plan['lessons'])==15 and plan['after']['checks']==45
 assert sum(l['level']=='regional'for l in plan['lessons'])==12
 assert len({l['slug']for l in plan['lessons']})==15
 assert {s for u in plan['units']for s in u['lessons']}=={l['slug']for l in plan['lessons']}
 for l in plan['lessons']:
  r=reports[l['slug']];assert r.get('passed')and r['input_sha256']==digest({'lesson':l,'rules':rules}),('Stale/failed review',l['slug'])
  assert l['citations']and not ungradeable_checkpoints(l['blocks'])
  for n,b in enumerate(l['blocks']):
   assert not block_is_empty(b),(l['slug'],n)
   assert not {'correct_index','answer_index','spec'}&student_safe(b,n).keys()
   for a in b.get('images',[]):assert hashlib.sha256((ROOT/a['file']).read_bytes()).hexdigest()==a['sha256']
 return plan['after']

def validate_exam(test):
 from app.services.scoring import is_servable
 assert test['duration_minutes']==50 and test['strict_timer']and test['level']=='regional'
 assert len(test['items'])==90 and sum(i['points']for i in test['items'])==120
 assert sum(i['points']==1 for i in test['items'])==60
 assert all(sum(i['points']for i in test['items'][n:n+30])==40 for n in[0,30,60])
 assert sum(i['data_interpretation']for i in test['items'])>=45
 assert [i['position']for i in test['items']]==list(range(1,91))
 for i in test['items']:
  assert is_servable(i['question_type'],loader.answer_spec(i),i['stem'],i['assets']),('Unusable item or unresolved figure reference',i['position'])
  assert i['topic'].startswith('ap_')and i['science_source']and i['answer']
  if i['data_interpretation']:assert i['assets']
  if i['question_type']=='single_choice':assert len(set(i['choices']))==4 and i['choices'][i['correct_index']]==i['answer']
  if i['question_type']=='short_answer':assert i['points']==2 and len(i['rubric_criteria'])==2
  if i['question_type']=='numeric':assert i['points']==1 and float(i['tolerance'])>=0
 return test['profile']

def evidence_meta(test,suite,report):
 require_review(test,report);index=json.load(open(CACHE/'index.json'));evidence={}
 for topic in sorted({i['topic']for i in test['items']}):
  _,_,sha=review_input(test,topic);r=report['checks'][test['test_id']+'/'+topic];c=r['critique'];checks={i['position']:i for i in c['item_checks']};blind={i['position']:i for i in r['blind']['answers']}
  for i in test['items']:
   if i['topic']!=topic:continue
   support=[]
   for url in i.get('science_sources',[i['science_source']]):
    source=index[url];assert source['usable']and source['status']==200
    support.append({'url':url,'sha256':source['sha256'],'title':source['title']})
   evidence[i['position']]={'input_sha256':sha,'passed':r['passed'],'independent_solver':blind[i['position']],'independent_verifier':{**checks[i['position']],'passed':c['passed'],'errors':c['errors']},'source_support':support}
 return{**suite['meta'],'reviewed_spec_sha256':loader.spec_sha256(test),'item_evidence':evidence}

def verify_course_assets(plan):
 import httpx
 assets={a['url']:a for l in plan['lessons']for b in l['blocks']for a in b.get('images',[])}
 for url,a in assets.items():
  r=httpx.get('https://science-olympiad.com'+url,timeout=40);r.raise_for_status();assert r.headers.get('content-type','').startswith('image/')and hashlib.sha256(r.content).hexdigest()==a['sha256']
 return len(assets)

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('kind',choices=['course','exam']);p.add_argument('--test-id');p.add_argument('--prod',action='store_true');p.add_argument('--apply',action='store_true');p.add_argument('--rollback',action='store_true');p.add_argument('--db-url');a=p.parse_args()
 plan=json.load(open(FOLDER/'course.json'));suite=json.load(open(FOLDER/'exams.json'));test=next((t for t in suite['tests']if t['test_id']==a.test_id),None);meta={}
 if not a.rollback:
  if a.kind=='course':validate_course(plan)
  else:
   assert test;validate_exam(test);meta=evidence_meta(test,suite,json.load(open(FOLDER/'exam-review/review.json')))
 if not a.apply:print(json.dumps({'dry_run':True,'kind':a.kind,'test_id':a.test_id,'rollback':a.rollback}));return
 if a.prod:assert os.getenv('SOPLAT_PROD_WRITE')=='1'and os.getenv('SOPLAT_PROD_EXPOSE')=='1'
 if a.kind=='course'and a.prod and not a.rollback:verify_course_assets(plan)
 if a.kind=='exam'and not a.rollback:
  if a.prod:
   from scripts.build_rm_expanded_mocks import store_inline_assets
   keys=store_inline_assets(test,namespace='anatomy-2027')
  else:keys={v['sha256']:'exam-assets/anatomy-2027/'+v['sha256']+('.jpg'if v['content_type']=='image/jpeg'else'.png')for i in test['items']for v in i['assets']}
  meta['asset_storage_keys']=keys
 if a.prod:
  from scripts.release_rm_station_exam import connect
  engine=connect()
 else:assert a.db_url and a.db_url.startswith('sqlite:');engine=create_engine(a.db_url)
 with Session(engine)as db:
  if a.prod:db.execute(text('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ'))
  if a.kind=='course':result=rollback(db,action=ACTION)if a.rollback else apply_course(db,plan,json.load(open(OUT/'before.json')),action=ACTION,revision=plan['revision'])
  else:
   assert test;event=db.scalar(select(Event).where(Event.slug==plan['event_slug'],Event.division=='B',Event.season==2027));assert event
   if a.rollback:
    existing=[e for e in loader.find_existing(db,event,test['test_id'])if not(e.blueprint or{}).get('retired')];result=loader.retire_test(db,event,test['test_id'],'Reversible Anatomy release rollback')
    for ex in existing:
     prior=ex.blueprint.get('coach_replaces')
     if prior:
      old=db.get(Exam,prior['id']);assert old and old.blueprint.get('archived_by_coach_exam')==ex.id
      old.published=prior['published'];old.blueprint=prior['blueprint']
   else:
    old=db.get(Exam,test['replaces_exam_id']);assert old and old.event_id==event.id
    before=protected(db,old.id);result=loader.load_test(db,event,test,meta);eid=result.get('exam_id')or result['exam_ids'][0];ex=db.get(Exam,eid)
    rows=list(db.scalars(select(ExamItem).where(ExamItem.exam_id==eid).order_by(ExamItem.position)));assert len(rows)==90
    assert sum(r.snapshot['answer_spec']['points']for r in rows)==120
    for row,i in zip(rows,test['items']):assert row.snapshot['answer_spec']==loader.answer_spec(i)
    if not ex.blueprint.get('coach_replaces'):
     assert old.published
     prior={'id':old.id,'published':old.published,'blueprint':copy.deepcopy(old.blueprint)};old.published=False;old.blueprint={**old.blueprint,'archived_by_coach_exam':ex.id,'archive_reason':'Replaced by a source-reviewed original 2027 Anatomy regional paper; saved work retained'};ex.blueprint={**ex.blueprint,'coach_replaces':prior}
    ex.published=True;assert can_start_new_attempt(db,ex)[0]
    db.flush();db.expire_all();assert before==protected(db,old.id)
    result.update(exam_id=eid,published=True,protected_unchanged=before)
   db.add(AuditLog(action='anatomy_exam_rollback'if a.rollback else'anatomy_exam_release',entity_type='exam',entity_id=a.test_id,details=result))
  db.commit()
 engine.dispose();OUT.mkdir(exist_ok=True);path=OUT/f"{'prod'if a.prod else'local'}-{a.kind}-{a.test_id or 'core'}-{'rollback'if a.rollback else'release'}.json";path.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))

if __name__=='__main__':main()
