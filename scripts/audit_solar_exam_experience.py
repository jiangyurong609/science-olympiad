"""Whole-paper review for coverage, repetition, cueing and realistic workload."""
import argparse,json,os,time,hashlib,tempfile
from pathlib import Path
from app.services.solar_content import datasets,render
from dotenv import dotenv_values
from app.services.solar_content import ROOT,FOLDER
from app.services.model_provider import OpenAICompatibleProvider
from scripts.build_heredity_course import digest

SYSTEM='Review the complete original Science Olympiad Division B Solar System practice paper as a careful coach. The exact manual controls exhaustive scope. Evaluate coverage of the nine listed Solar System objects, three listed extrasolar systems, sixteen permitted missions and all six official content areas; Solar System emphasis must outweigh extrasolar content, unfamiliar transfer, process skills, excessive repetition, exact answer cueing across items, and plausible50-minute workload without a calculator, two double-sided reference sheets and quality of mathematical reasoning. Original-paper counts are not proof of matched difficulty; inspect whether distractors trivialize image/explanation tasks. Avoid feedback as mere repeated cautionary slogans. Separate essential repairs from optional improvements. A listed MC choice alone is not leakage, but an explicitly supplied answer to another task or repeated calculation can undermine challenge. Shared figures and related follow-up questions are expected; do not demand 60 unrelated stimuli. You have text and figure descriptions/data, not actual pixels: do not approve image fidelity or independently certify every scientific key. Existing key reviews are separate. Do not claim empirical difficulty calibration or human SME signoff. Return JSON {passed:bool,essential_repairs:[{positions:[int],issue:str,repair:str}],coverage:[{official_subtopic:str,positions:[int],adequacy:str}],difficulty_verdict:str,workload_verdict:str,optional_improvements:[str],limitations:[str]}.'

def visible_figure_text(test,item,asset):
 if asset['content_type']!='image/png':return []
 cache=FOLDER/'figure-visible-text'/(asset['sha256']+'.json')
 if not cache.exists():
  scenario=next(s for s in test['scenarios']if s['scenario']==item['scenario'])
  kind=next(k for k,a in scenario['figures'].items()if a['sha256']==asset['sha256'])
  variant=int(test['test_id'].rsplit('-',1)[1])+1
  with tempfile.TemporaryDirectory()as temporary:
   path=Path(temporary)/'figure.png';render(kind,datasets(variant)[kind],path)
   assert hashlib.sha256(path.read_bytes()).hexdigest()==asset['sha256'],'Visible-text capture must match the exact published image bytes'
 record=json.load(open(cache));assert record['sha256']==asset['sha256']and record.get('capture_method','').startswith('Matplotlib text artists');return record['visible_text']

def experience_input(test):
 return {
  'full_spec_sha256':digest(test),
  'official_rules':(ROOT/'docs/season_2027/manual_scope/solar-system.md').read_text(),
  'review_boundary':'This is the student-visible paper. Keys, explanations, accepted answers, rubrics and private dataset records are excluded. A separate exact-content science/key review covers them; full_spec_sha256 still binds this review to the entire unchanged specification.',
  'figure_text_boundary':'Visible figure text is captured from the actual Matplotlib artists after savefig, with the exact image hash checked. Titles, axis labels/ticks, legends, tables and printed annotations are stimulus data. Unprinted private dataset notes are excluded. A reference template or axis tick is legitimate data, not automatically a disclosed solution. Photographic shape/fidelity has separate image-aware review.',
  'paper':{k:test[k]for k in ['test_id','title','duration_minutes','instructions','profile','timing_target']},
  'items':[{**{k:i[k]for k in ['position','stem','choices','question_type','points','estimated_seconds']},'figures':[{'sha256':a['sha256'],'alt':a['alt'],'visible_text':visible_figure_text(test,i,a),'visible_credit':{k:a.get(k)for k in ['label','note','attribution','attribution_url','license','license_url']}}for a in i['assets']]}for i in test['items']]}

def require_experience(test):
 sha=digest([SYSTEM,experience_input(test)])
 report=json.load(open(FOLDER/'experience-review'/(test['test_id']+'.json')))
 assert report['input_sha256']==sha,'Whole-paper experience review is stale'
 assert report['review'].get('passed')is True and not report['review'].get('essential_repairs'),'Whole-paper experience review requires repairs'
 return sha

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--only');args=parser.parse_args()
 for k in ['OPENAI_API_KEY','OPENAI_COMPATIBLE_BASE_URL','OPENAI_MODEL']:
  value=dotenv_values(ROOT/'.env').get(k)
  if value:os.environ[k]=value
 from app.core.config import get_settings
 get_settings.cache_clear();provider=OpenAICompatibleProvider();out=FOLDER/'experience-review';out.mkdir(exist_ok=True)
 for t in json.load(open(FOLDER/'exams.json'))['tests']:
  if args.only and args.only not in t['test_id']:continue
  payload=experience_input(t)
  sha=digest([SYSTEM,payload]);path=out/(t['test_id']+'.json')
  if path.exists()and json.load(open(path)).get('input_sha256')==sha:continue
  inputs=out/'inputs';inputs.mkdir(exist_ok=True);(inputs/(sha+'.json')).write_text(json.dumps({'system':SYSTEM,'payload':payload},indent=1)+'\n')
  for attempt in range(3):
   try:
    response=provider.generate_json_vision(SYSTEM,json.dumps(payload,ensure_ascii=False),[],timeout=240).payload;break
   except Exception as exc:
    (out/(sha+'-error-'+str(time.time_ns())+'.json')).write_text(json.dumps({'input_sha256':sha,'error':str(exc),'attempt':attempt+1},indent=2)+'\n')
    if attempt==2:raise
    time.sleep(2)
  result={'input_sha256':sha,'test_id':t['test_id'],'review':response,'model':provider.model};(out/(sha+'-'+str(time.time_ns())+'.json')).write_text(json.dumps(result,indent=1)+'\n');path.write_text(json.dumps(result,indent=1)+'\n');print(json.dumps({'test_id':t['test_id'],**response}),flush=True)
if __name__=='__main__':main()
