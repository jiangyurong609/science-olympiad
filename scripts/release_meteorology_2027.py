"""Review-gated reversible Meteorology course / one-paper release. Dry-run by default."""
import argparse,hashlib,json,os
from pathlib import Path
from sqlalchemy import select,text,create_engine
from sqlalchemy.orm import Session
from app.models.entities import Event,Exam,ExamItem,AuditLog
from app.services.meteorology_content import ROOT,FOLDER
from app.services import meteorology_exam_loader as loader
from app.services.student_visibility import can_start_new_attempt
from scripts.release_rm_condensed_course import apply_course,rollback
from scripts.review_rm_course_bridge import digest
from scripts.repair_dp_historical_metadata import protected
OUT=ROOT/'output/meteorology-2026-11-29'
ACTION='meteorology_core_20261129'


def validate_course(plan):
 from app.services.lesson_blocks import ungradeable_checkpoints,student_safe,block_is_empty
 reviews=json.load(open(FOLDER/'course-review/review.json'))['checks'];rules=(ROOT/plan['rules_path']).read_text()
 assert len(plan['lessons'])==14 and plan['after']['checks']==28
 for lesson in plan['lessons']:
  r=reviews[lesson['slug']];assert r['passed'] and r['input_sha256']==digest({'lesson':lesson,'rules':rules}),('Stale or failed course review',lesson['slug'])
  assert lesson['citations'] and not ungradeable_checkpoints(lesson['blocks'])
  for i,b in enumerate(lesson['blocks']):
   assert not block_is_empty(b)
   assert not {'correct_index','answer_index','spec'}&student_safe(b,i).keys()
   for a in b.get('images',[]):assert hashlib.sha256((ROOT/a['file']).read_bytes()).hexdigest()==a['sha256']
 return plan['after']


def verify_assets(plan):
 import httpx
 assets={a['url']:a for l in plan['lessons']for b in l['blocks']for a in b.get('images',[])}
 for u,a in assets.items():
  r=httpx.get('https://science-olympiad.com'+u,timeout=40);r.raise_for_status();assert r.headers.get('content-type','').startswith('image/') and hashlib.sha256(r.content).hexdigest()==a['sha256']
 return len(assets)


def validate_exam(test):
 assert test['duration_minutes']==50 and len(test['items'])==50
 assert sum(i['points']for i in test['items'])==100
 assert sum(i['data_interpretation']for i in test['items'])>=25
 assert all(i['topic']!='met_advanced' for i in test['items'])
 for i in test['items']:
  if i['question_type']=='single_choice':assert i['choices'][i['correct_index']]==i['answer']
  if i['question_type']=='short_answer':assert len(i['rubric_criteria'])==2
 return test['profile']


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('kind',choices=['course','exam']);p.add_argument('--test-id');p.add_argument('--prod',action='store_true');p.add_argument('--apply',action='store_true');p.add_argument('--rollback',action='store_true');p.add_argument('--db-url');a=p.parse_args()
 plan=json.load(open(FOLDER/'course.json'));suite=json.load(open(FOLDER/'exams.json'));test=next((t for t in suite['tests']if t['test_id']==a.test_id),None)
 if not a.rollback:
  if a.kind=='course':validate_course(plan)
  else:
   assert test;validate_exam(test)
   from scripts.review_meteorology_exams import review
   review.require_review(suite,FOLDER/'review.json')
 if not a.apply:print(json.dumps({'dry_run':True,'kind':a.kind,'test_id':a.test_id,'rollback':a.rollback}));return
 if a.prod:assert os.getenv('SOPLAT_PROD_WRITE')=='1'and os.getenv('SOPLAT_PROD_EXPOSE')=='1'
 if a.kind=='course'and a.prod and not a.rollback:verify_assets(plan)
 keys={}
 if a.kind=='exam'and not a.rollback:
  if a.prod:
   from scripts.build_rm_expanded_mocks import store_inline_assets
   keys=store_inline_assets(test,namespace='meteorology-2027')
  else:keys={i['assets'][0]['sha256']:'exam-assets/meteorology-2027/'+i['assets'][0]['sha256']+'.png'for i in test['items']if i['assets']}
 if a.prod:
  from scripts.release_rm_station_exam import connect
  eng=connect()
 else:assert a.db_url and a.db_url.startswith('sqlite:');eng=create_engine(a.db_url)
 with Session(eng)as db:
  if a.prod:db.execute(text('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ'))
  if a.kind=='course':result=rollback(db,action=ACTION)if a.rollback else apply_course(db,plan,json.load(open(OUT/'before.json')),action=ACTION,revision=plan['revision'])
  else:
   event=db.scalar(select(Event).where(Event.slug=='meteorology-b-2027',Event.division=='B',Event.season==2027));assert event
   if a.rollback:
    existing=loader.find_existing(db,event,test['test_id'])
    result=loader.retire_test(db,event,test['test_id'],'Reversible Meteorology rollback')
    for exam in existing:
     prior=exam.blueprint.get('coach_replaces')
     if prior:
      old=db.get(Exam,prior['id'])
      if old and old.blueprint.get('archived_by_coach_exam')==exam.id:
       old.published=prior['published'];old.blueprint=prior['blueprint']
   else:
    before=protected(db,test['replaces_exam_id'])
    result=loader.load_test(db,event,test,{**suite['meta'],'asset_storage_keys':keys});eid=result.get('exam_id')or result['exam_ids'][0];ex=db.get(Exam,eid)
    rows=list(db.scalars(select(ExamItem).where(ExamItem.exam_id==eid).order_by(ExamItem.position)));assert len(rows)==50 and sum(r.snapshot['answer_spec']['points']for r in rows)==100
    for row,i in zip(rows,test['items']):assert row.snapshot['answer_spec']==loader._answer_spec(i)
    ex.published=True;assert can_start_new_attempt(db,ex)[0]
    if not ex.blueprint.get('coach_replaces'):
     import copy
     old=db.get(Exam,test['replaces_exam_id']);assert old and old.event_id==event.id and old.published
     prior={'id':old.id,'published':old.published,'blueprint':copy.deepcopy(old.blueprint)};old.published=False;old.blueprint={**old.blueprint,'archived_by_coach_exam':ex.id,'archive_reason':'Replaced by reviewed severe-storm evidence paper; all prior work retained'};ex.blueprint={**ex.blueprint,'coach_replaces':prior}
    db.flush();db.expire_all();assert before==protected(db,test['replaces_exam_id'])
    result.update(exam_id=eid,published=True,protected_unchanged=before)
   db.add(AuditLog(action='meteorology_exam_rollback'if a.rollback else'meteorology_exam_release',entity_type='exam',entity_id=a.test_id,details=result))
  db.commit()
 eng.dispose();OUT.mkdir(exist_ok=True);(OUT/f"{'prod'if a.prod else'local'}-{a.kind}-{a.test_id or 'core'}-{'rollback'if a.rollback else'release'}.json").write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
