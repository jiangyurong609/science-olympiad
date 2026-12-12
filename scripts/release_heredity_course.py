"""Review-gated reversible course release; dry-run by default, never publishes exams."""
import argparse,hashlib,json,os
from pathlib import Path
from sqlalchemy import create_engine,text
from sqlalchemy.orm import Session
from app.services.heredity_content import ROOT,FOLDER
from app.services.lesson_blocks import ungradeable_checkpoints,student_safe,block_is_empty
from scripts.review_rm_course_bridge import digest,source_support
from scripts.release_rm_condensed_course import apply_course,rollback

ACTION='heredity_condensed_course_20261130'
OUT=ROOT/'output/academic-expansion-2026-11-29/heredity'

def validate(plan):
 rules=(ROOT/plan['rules_path']).read_text();report=json.load(open(FOLDER/'course-review/review.json'))['checks']
 assert len(plan['lessons'])==17 and plan['after']['checks']==51
 assert {level:sum(l['level']==level for l in plan['lessons'])for level in['regional','state_nationals','nationals']}=={'regional':10,'state_nationals':6,'nationals':1}
 assert {s for u in plan['units']for s in u['lessons']}=={l['slug']for l in plan['lessons']}
 assert len({l['slug']for l in plan['lessons']})==17
 for lesson in plan['lessons']:
  r=report[lesson['slug']];assert r.get('passed')and r['input_sha256']==digest({'lesson':lesson,'rules':rules}),('Failed/stale review',lesson['slug'])
  assert not ungradeable_checkpoints(lesson['blocks'])and sum(b['type']=='checkpoint'for b in lesson['blocks'])==3
  assert {r['url']for r in lesson['scientific_source_support']}=={r['url']for r in lesson['citations']}
  source_support(lesson)
  for n,b in enumerate(lesson['blocks']):
   assert not block_is_empty(b),(lesson['slug'],n)
   assert not {'answer_index','correct_index','spec'}&student_safe(b,n).keys()
   for a in b.get('images',[]):
    assert a['alt']and a['attribution']and a['license']and a['url'].startswith('/static/media/heredity-2027/')
    assert hashlib.sha256((ROOT/a['file']).read_bytes()).hexdigest()==a['sha256']
 return plan['after']

def main():
 p=argparse.ArgumentParser();p.add_argument('--prod',action='store_true');p.add_argument('--apply',action='store_true');p.add_argument('--rollback',action='store_true');p.add_argument('--db-url');a=p.parse_args();plan=json.load(open(FOLDER/'course.json'))
 if not a.rollback:validate(plan)
 if not a.apply:print(json.dumps({'dry_run':True,'after':plan['after'],'rollback':a.rollback}));return
 if a.prod:
  assert os.getenv('SOPLAT_PROD_WRITE')=='1'and os.getenv('SOPLAT_PROD_EXPOSE')=='1'
  if not a.rollback:
   import httpx
   images={image['url']:image for l in plan['lessons']for b in l['blocks']for image in b.get('images',[])}
   for url,image in images.items():
    r=httpx.get('https://science-olympiad.com'+url,timeout=30);r.raise_for_status();assert r.headers.get('content-type','').startswith('image/')and hashlib.sha256(r.content).hexdigest()==image['sha256']
  from scripts.release_rm_station_exam import connect
  engine=connect()
 else:assert a.db_url and a.db_url.startswith('sqlite:');engine=create_engine(a.db_url)
 with Session(engine)as db:
  if a.prod:db.execute(text('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ'))
  result=rollback(db,action=ACTION)if a.rollback else apply_course(db,plan,json.load(open(OUT/'before.json')),action=ACTION,revision=plan['revision']);db.commit()
 engine.dispose();OUT.mkdir(parents=True,exist_ok=True);(OUT/f"{'prod'if a.prod else'local'}-course-{'rollback'if a.rollback else'release'}.json").write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))

if __name__=='__main__':main()
