"""Review-gated reversible Circuit Lab course release; production writes explicitly guarded."""
import argparse,hashlib,json,os
from sqlalchemy import create_engine,text
from sqlalchemy.orm import Session
from app.services.circuit_lab_content import ROOT,FOLDER
from app.services.lesson_blocks import ungradeable_checkpoints,student_safe,block_is_empty
from scripts.review_rm_course_bridge import digest,source_support
from scripts.release_rm_condensed_course import apply_course,rollback
ACTION='circuit_lab_condensed_course_20261201';OUT=ROOT/'output/academic-expansion-2026-11-29/circuit-lab'

def validate(plan):
 report=json.load(open(FOLDER/'course-review/review.json'))['checks'];rules=(ROOT/plan['rules_path']).read_text();assert len(plan['lessons'])==16 and plan['after']['checks']==48
 assert {s for u in plan['units']for s in u['lessons']}=={l['slug']for l in plan['lessons']}and len({l['slug']for l in plan['lessons']})==16
 for l in plan['lessons']:
  r=report[l['slug']];assert r['passed']is True and r['input_sha256']==digest({'lesson':l,'rules':rules}),('Failed/stale review',l['slug'])
  assert l['level']==('state_national_extension' if l['slug'].endswith('kirchhoff-extension')else 'regional')
  assert not ungradeable_checkpoints(l['blocks'])and sum(b['type']=='checkpoint'for b in l['blocks'])==3
  source_support(l)
  assert {r['url']for r in l['scientific_source_support']}=={r['url']for r in l['citations']}
  for n,b in enumerate(l['blocks']):
   assert not block_is_empty(b)and not {'answer_index','correct_index','spec'}&student_safe(b,n).keys()
   for im in b.get('images',[]):assert im['alt']and im['attribution']and im['license']and im['url'].startswith('/static/media/circuit-lab-2027/')and hashlib.sha256((ROOT/im['file']).read_bytes()).hexdigest()==im['sha256']
 return plan['after']

def main():
 p=argparse.ArgumentParser();p.add_argument('--prod',action='store_true');p.add_argument('--apply',action='store_true');p.add_argument('--rollback',action='store_true');p.add_argument('--db-url');a=p.parse_args();plan=json.load(open(FOLDER/'course.json'))
 if not a.rollback:validate(plan)
 if not a.apply:print(json.dumps({'dry_run':True,'after':plan['after'],'rollback':a.rollback}));return
 if a.prod:
  assert os.getenv('SOPLAT_PROD_WRITE')=='1'and os.getenv('SOPLAT_PROD_EXPOSE')=='1'
  if not a.rollback:
   import httpx
   for url,im in {im['url']:im for l in plan['lessons']for b in l['blocks']for im in b.get('images',[])}.items():
    r=httpx.get('https://science-olympiad.com'+url,timeout=30);r.raise_for_status();assert hashlib.sha256(r.content).hexdigest()==im['sha256']and r.headers['content-type'].startswith('image/')
  from scripts.release_rm_station_exam import connect
  engine=connect()
 else:assert a.db_url and a.db_url.startswith('sqlite:');engine=create_engine(a.db_url)
 with Session(engine)as db:
  if a.prod:db.execute(text('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ'))
  result=rollback(db,action=ACTION)if a.rollback else apply_course(db,plan,json.load(open(OUT/'before.json')),action=ACTION,revision=plan['revision']);db.commit()
 engine.dispose();OUT.mkdir(exist_ok=True,parents=True);(OUT/f"{'prod'if a.prod else'local'}-course-{'rollback'if a.rollback else'release'}.json").write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
