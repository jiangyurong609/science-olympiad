"""Repair failed course drafts using retained independent findings and verified text."""
import argparse,json,os,time
from concurrent.futures import ThreadPoolExecutor,as_completed
from dotenv import dotenv_values
from app.services.disease_content import ROOT,FOLDER,datasets
from app.services.model_provider import OpenAICompatibleProvider
from scripts.build_disease_course import GROUPS,SYSTEM,CACHE,digest
EXTRA={
 'natural-history':['prions/about','fungal/about','parasites/about'],
 'study-design':['redbook-2000','collecting-data.html'],
 'causality':['PMC8206235/fullTextXML','igaciencia.org','BSPS_2008'],
 'prevention':['interventions.html','142637','quarantineAnim.pdf','lesson3/section2'],
 'vaccines':['PMC8651979/fullTextXML'],
}
def main():
 p=argparse.ArgumentParser();p.add_argument('--only');a=p.parse_args()
 for k in ['OPENAI_API_KEY','OPENAI_COMPATIBLE_BASE_URL','OPENAI_MODEL']:
  v=dotenv_values(ROOT/'.env').get(k)
  if v:os.environ[k]=v
 from app.core.config import get_settings
 get_settings.cache_clear();provider=OpenAICompatibleProvider();idx=json.load(open(CACHE/'index.json'));report=json.load(open(FOLDER/'course-review/review.json'));rules=(ROOT/'docs/season_2027/manual_scope/disease-detectives.md').read_text();out=FOLDER/'course-repair';out.mkdir(exist_ok=True)
 def run(g):
  slug,title,level,prior,kinds,patterns,target=g;check=report['checks'].get('disease-core-2027-'+slug)
  if not check or check.get('passed'):return slug+' unchanged'
  path=FOLDER/'lesson-drafts'/f'{slug}.json';old=json.load(open(path));patterns=[*patterns,*EXTRA.get(slug,[])];sources={u:r for u,r in idx.items()if r.get('usable')and any(t in u for t in patterns)}
  refs=[]
  for u,r in sources.items():
   text=(CACHE/r['text_file']).read_text()
   if 'igaciencia.org'in u:
    # Evans Table13 and the surrounding discussion, rather than only the beginning.
    text=text[-28000:]+'\n'+text[:7000]
   refs.append({'url':u,'title':r['title'],'text':text[:35000]})
  payload={'official_rules':rules,'title':title,'level':level,'required_slice_only':target,'verified_sources':refs,'teaching_figure_records':{k:datasets(1)[k]for k in kinds},'rejected_draft':old['draft'],'independent_review_findings':check,'required_repairs':['Teach ONLY this named slice of the manual, not every event topic. Other course lessons teach the rest.','Use explicit synthetic/hypothetical labels for invented numerical cases; mathematical consistency is required, not a historical clinical citation for invented numbers.','All calculations use unrounded intermediates; indicate final precision and compatible units.','Every distractor is uniquely wrong, including conversions to different unit scales.','Do not introduce detailed named confounding/bias at Regional level. Qualified association-versus-causation reasoning remains appropriate.','Scored checks independently state the exact required values/assumptions or reference the named attached record; avoid arbitrary Figure numbers.','Image alt text includes each record. Do not claim actual molecular laboratory data or live clinical records.','Three checks sample this lesson only. No claims of full mastery.','Provide source-backed coverage of EVERY required subtopic in this slice, otherwise list concrete missing support.','Return the same draft schema, four to six cards, exactly3 checks, all citations/readings use supplied source URLs.']};sha=digest([SYSTEM,payload]);(out/(slug+'-'+str(time.time_ns())+'-input.json')).write_text(json.dumps(payload,indent=2)+'\n')
  error=None;draft={}
  for attempt in range(3):
   try:
    draft=provider.generate_json(SYSTEM,json.dumps(payload if error is None else {**payload,'last_rejected_draft':draft,'required_schema_fix':error},ensure_ascii=False)).payload;(out/(slug+'-'+str(time.time_ns())+'-raw.json')).write_text(json.dumps(draft,indent=2)+'\n')
    assert len(draft['checks'])==3 and 4<=len(draft['cards'])<=6
    assert all(len(set(c['choices']))==4 and isinstance(c['correct_index'],int)and 0<=c['correct_index']<4 for c in draft['checks'])
    assert draft['citations']and all(c['url']in sources for c in draft['citations']+draft['reading'])
    assert 20<=draft['estimated_minutes']<=35
    (out/(slug+'-'+str(time.time_ns())+'-before.json')).write_bytes(path.read_bytes());path.write_text(json.dumps({'input_sha256':sha,'draft':draft,'repair_context':'Independent course review1; exact findings retained.'},indent=2)+'\n');return slug
   except Exception as exc:
    if attempt==2:raise
    error=str(exc);time.sleep(2)
 with ThreadPoolExecutor(max_workers=3)as pool:
  fs={pool.submit(run,g):g for g in GROUPS if not a.only or a.only in g[0]}
  for f in as_completed(fs):
   try:print(json.dumps({'repaired':f.result()}),flush=True)
   except Exception as exc:print(json.dumps({'lesson':fs[f][0],'error':str(exc)}),flush=True)
if __name__=='__main__':main()
