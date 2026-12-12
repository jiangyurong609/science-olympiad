"""Whole-paper review for coverage, repetition, cueing and realistic workload."""
import argparse,json,os,time,hashlib,tempfile
from pathlib import Path
from app.services.remote_sensing_content import datasets,render
from dotenv import dotenv_values
from app.services.remote_sensing_content import ROOT,FOLDER
from app.services.model_provider import OpenAICompatibleProvider
from scripts.build_heredity_course import digest

SYSTEM='Review the complete original 2027 Science Olympiad Remote Sensing Division B paper as a careful coach. Exact current official rules control scope: concepts25–35% and images/maps/data65–75%, actual target30/70. 65entries100points, 40MC,10numeric,11two-component and4four-component written tasks,50minutes/team2. Binder and two ClassIIcalculators/rulers/protractors permitted. Only wave/Wien/radar-altimetry quantitative physics; other listed laws qualitative. Ordinary map/area/slope/rate arithmetic allowed. Evaluate full listed topic/mission coverage across the pair, actual task depth, excessive repetition, cross-question cueing, true image/data interpretation versus definitions disguised as PartII, and realistic workload including reading. Sources and prior-paper counts do not establish difficulty. Actual NASA photo fidelity and exact keys/rubrics have separate image-aware blind reviews. The displayed captions, diagrams and visible text are student stimuli; do not invent additional private dataset details. A correct MC option is not automatically leakage but literal answers to other items must be checked. Mission reference tables are provided stimulus facts, not new observations. Original unfamiliar examples must differ from teaching data. No human-SME or empirical-calibration claims. Return JSON {passed:bool,essential_repairs:[{positions:[int],issue:str,repair:str}],coverage:[{official_subtopic:str,positions:[int],adequacy:str}],difficulty_verdict:str,workload_verdict:str,optional_improvements:[str],limitations:[str]}.'
SYSTEM += ' Shared-figure clusters and linked calculations are normal past-paper structure: deriving area then a proportion is allowed, not literal answer leakage. Flag when a later STEM or OPTION explicitly gives another answer, or an identical task/output is needlessly repeated. A computed answer that a student has independently derived is not a disclosed key. Distinguish essential defects from optional improvements; judge total reading and response burden, not a fixed maximum use count per figure. A qualitative instrument reference lookup can assess concepts; applying a class legend to newly supplied subpixel data is data interpretation.'


def visible_figure_text(test,item,asset):
 if asset.get('kind')=='photo'or asset['content_type']!='image/png':return []
 cache=FOLDER/'figure-visible-text'/(asset['sha256']+'.json')
 scenario=next(s for s in test['scenarios']if s['scenario']==item['scenario'])
 kind=next(k for k,a in scenario['figures'].items()if a['sha256']==asset['sha256'])
 variant=int(test['test_id'].rsplit('-',1)[1])+1
 with tempfile.TemporaryDirectory()as temporary:
  path=Path(temporary)/'figure.png';texts=render(kind,datasets(variant)[kind],path)
  assert hashlib.sha256(path.read_bytes()).hexdigest()==asset['sha256'],'Visible-text capture must match exact unchanged image bytes'
 record={'sha256':asset['sha256'],'visible_text':texts,'capture_method':'Matplotlib visible text artists after savefig, ticks/legends/map cells/table bindings'}
 cache.parent.mkdir(exist_ok=True);cache.write_text(json.dumps(record,indent=2)+'\n')
 record=json.load(open(cache));assert record['sha256']==asset['sha256']and record.get('capture_method','').startswith('Matplotlib visible text artists');return record['visible_text']

def experience_input(test):
 suite=json.load(open(FOLDER/'exams.json'))
 companion=next(t for t in suite['tests']if t['test_id']!=test['test_id'])
 return {
  'full_spec_sha256':digest(test),'explicit_point_audit':{'type_counts':{kind:sum(i['question_type']==kind for i in test['items'])for kind in ['single_choice','numeric','short_answer']},'written_point_counts':{str(points):sum(i['question_type']=='short_answer'and i['points']==points for i in test['items'])for points in [2,4]},'per_item_time_sum':sum(i['estimated_seconds']for i in test['items']),'concept_points':sum(i['points']for i in test['items']if i['kind'].startswith('concepts-')),'data_points':sum(i['points']for i in test['items']if i['kind'].startswith('data-')),'boundary':'Use point weights, not entry counts: each five-item concept cluster has four 1-point MC and one 2-point response =6points; five clusters=30. Instrument/reference-table lookup alone can assess concepts; it is not automatically image analysis. Test substantive classification, rather than assume it from headings. Assess coverage across companion tasks as explicitly supplied; no requirement to test every named subtopic in both separate papers.'},
  'companion_scope_context':{'boundary':'Other paper is editorial coverage context, not visible in this paper. Broad combined coverage, not identical prescribed questions.','full_spec_sha256':digest(companion),'tasks':[{'position':i['position'],'stem':i['stem'],'coverage':i['spec']['coverage']}for i in companion['items']]},
  'official_rules':(ROOT/'docs/season_2027/manual_scope/remote-sensing.md').read_text(),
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
