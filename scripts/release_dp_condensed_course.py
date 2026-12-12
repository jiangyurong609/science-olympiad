"""Publish the reviewed compact freshwater course; preserve all saved editions/work.

Dry run by default. Restore the preceding map with --rollback. Every write is
audited; no question snapshots, student answers or grades are edited.
"""
import argparse,hashlib,json,os
from sqlalchemy import create_engine,text
from sqlalchemy.orm import Session
from scripts.build_dp_condensed_course import ROOT,FOLDER,OUT,REVISION
from scripts.release_rm_condensed_course import apply_course,rollback
from scripts.review_rm_course_bridge import digest
from app.services.lesson_blocks import ungradeable_checkpoints,student_safe,block_is_empty

ACTION='dp_condensed_course_20261129'

def verify_live_figures(plan):
 import httpx
 from concurrent.futures import ThreadPoolExecutor
 assets={a['url']:a for l in plan['lessons'] for b in l['blocks'] for a in b.get('images',[])}
 def check(pair):
  url,a=pair
  with httpx.Client(timeout=45) as client:r=client.get('https://science-olympiad.com'+url)
  r.raise_for_status();assert r.headers.get('content-type','').startswith('image/')
  assert hashlib.sha256(r.content).hexdigest()==a['sha256'],url
  return {'url':url,'sha256':a['sha256'],'status':r.status_code}
 rows=list(ThreadPoolExecutor(max_workers=6).map(check,assets.items()))
 (OUT/'live-course-figures.json').write_text(json.dumps(rows,indent=2)+'\n')
 print('Verified live course figures:',len(rows),flush=True)

def validate(plan):
 assert plan['event_slug']=='dynamic-planet-b-2027' and len(plan['lessons'])==17 and len(plan['units'])==3
 assert plan['after']['checks']==47
 assert len({s for l in plan['lessons'] for s in l['source_lessons']})==35
 review=json.load(open(FOLDER/'review.json'))['checks']
 rules=(ROOT/plan['rules_path']).read_text()
 for l in plan['lessons']:
  assert l['citations'] and not ungradeable_checkpoints(l['blocks'])
  r=review[l['slug']];assert r['passed'] and r['input_sha256']==digest({'lesson':l,'rules':rules}),('Review missing, stale or failed',l['slug'])
  for i,b in enumerate(l['blocks']):
   assert not block_is_empty(b),(l['slug'],i)
   assert not any(k in student_safe(b,i) for k in ['answer_index','correct_index','spec'])
   for a in b.get('images',[]):
    assert a['alt'] and a['attribution'] and a['license']
    assert hashlib.sha256((ROOT/'app'/a['url'].lstrip('/')).read_bytes()).hexdigest()==a['sha256']
 return plan['after']

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prod',action='store_true');p.add_argument('--apply',action='store_true');p.add_argument('--rollback',action='store_true');p.add_argument('--db-url');a=p.parse_args()
 plan=json.load(open(FOLDER/'course.json'));baseline=json.load(open(OUT/'before.json'))
 plan['course_summary']='17 core lessons for Earth’s Fresh Waters: mechanisms, measurements, maps and worked exam reasoning. Earlier lessons remain optional saved references; only the core counts toward this course.'
 if not a.rollback:print(json.dumps(validate(plan)),flush=True)
 if not a.apply:print(json.dumps({'dry_run':True,'rollback':a.rollback}));return
 if a.prod:
  assert os.getenv('SOPLAT_PROD_WRITE')=='1' and os.getenv('SOPLAT_PROD_EXPOSE')=='1'
  if not a.rollback:verify_live_figures(plan)
  from scripts.release_rm_index_mineral_lesson import connect
  engine=connect()
 else:
  assert a.db_url and a.db_url.startswith('sqlite:');engine=create_engine(a.db_url)
 with Session(engine) as db:
  if a.prod:db.execute(text('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ'))
  result=rollback(db,action=ACTION) if a.rollback else apply_course(db,plan,baseline,action=ACTION,revision=REVISION)
  db.commit()
 engine.dispose();OUT.mkdir(exist_ok=True,parents=True)
 (OUT/(('production-' if a.prod else 'local-')+('rollback' if a.rollback else 'release')+'.json')).write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(result),flush=True)
if __name__=='__main__':main()
