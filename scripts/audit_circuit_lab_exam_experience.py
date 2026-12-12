"""Review each whole paper for coverage, workload, repetition and student experience."""
import argparse,io,json,os,time
from concurrent.futures import ThreadPoolExecutor,as_completed
from PIL import Image
from dotenv import dotenv_values
from app.services.circuit_lab_content import ROOT,FOLDER
from app.services.model_provider import OpenAICompatibleProvider
from scripts.review_rm_course_bridge import digest
from scripts.review_circuit_lab_exams import SCOPE,photo_bytes

def payload(test):
 other=next(t for t in json.load(open(FOLDER/'exams.json'))['tests']if t['test_id']!=test['test_id']);images={a['sha256']:a for t in [test,other]for i in t['items']for a in i['assets']};d={'test':{k:v for k,v in test.items()if k not in {'items','scenarios'}},'items':[{k:i[k]for k in ['position','stem','choices','answer','question_type','points','rubric_criteria','kind','coverage','estimated_seconds']}|{'figure_shas':[a['sha256']for a in i['assets']]}for i in test['items']],'figure_order':list(images),'figure_ownership':{t['test_id']:list(dict.fromkeys(a['sha256']for i in t['items']for a in i['assets']))for t in [test,other]},'figure_policy':'Each paper has its own diagrams and label mappings. Associate an item ONLY with its figure_shas below; never apply the current paper circuit values to the comparison paper. All figures for both papers are supplied in figure_order.','exact_rules':(ROOT/'docs/season_2027/manual_scope/circuit-lab.md').read_text(),'scope':SCOPE,'past_paper_evidence':{'UT2021RegionalB':{'main_entries':60,'minutes':50,'format':'Four sections including six multipart free responses; actual circuit figure pages read.'},'otherUTRegionalB':{'main_entries':64,'minutes':50,'format':'55MC plus nine free responses and separate practical; actual bridge and meter figure pages read. Historical practical allocation is not a2027 rule.'}},'other_paper_for_difference_comparison':[{'position':i['position'],'stem':i['stem'],'answer':i['answer'],'figure_shas':[a['sha256']for a in i['assets']]}for i in other['items']],'limitations':'Editorial timing estimates only. Different stimuli and reasoning targets required; a changed number or letter alone is not a distinct second paper. Source-reviewed individual keys checked elsewhere. Physical circuit construction and instrument use unassessed; online result is written-only, no combined event score.'}
 return d,images,digest(d)

def require_experience(test):
 p=FOLDER/'experience-review'/(test['test_id']+'.json');r=json.load(open(p));sha=payload(test)[2];assert r.get('input_sha256')==sha and r.get('passed')is True,('Failed/stale whole-paper review',test['test_id']);return sha

def reviewed_response(provider, system, payload, images, out):
 for attempt in range(4):
  try:return provider.generate_json_vision(system,payload,images,mime='image/jpeg',timeout=240).payload
  except Exception as exc:
   (out/('provider-error-'+str(time.time_ns())+'.json')).write_text(json.dumps({'attempt':attempt+1,'error':str(exc)[:1500]},indent=2)+'\n')
   if attempt==3 or not any(x in str(exc)for x in ['500','502','503','timed out','Connection reset']):raise
   time.sleep(2*(attempt+1))

def main():
 for k in ['OPENAI_API_KEY','OPENAI_COMPATIBLE_BASE_URL','OPENAI_MODEL']:
  v=dotenv_values(ROOT/'.env').get(k)
  if v:os.environ[k]=v
 from app.core.config import get_settings
 get_settings.cache_clear();provider=OpenAICompatibleProvider();suite=json.load(open(FOLDER/'exams.json'));out=FOLDER/'experience-review';out.mkdir(exist_ok=True)
 for test in suite['tests']:
  d,figures,sha=payload(test);p=out/(test['test_id']+'.json')
  if p.exists()and json.load(open(p)).get('input_sha256')==sha and json.load(open(p)).get('passed'):continue
  r=reviewed_response(provider,'Review the complete original Circuit Lab2027DivisionB practice paper as an experienced coach. Check exact full-rule coverage, balance of recognition/application/calculation/explanation, realistic bounded workload under the declared50minutes, plausible distractors, useful image tasks, numbering/points, cross-question literal answer cues, repeated patterns and whether the two papers differ in reasoning rather than simply renaming/changing numbers. A naturally recurring core skill is appropriate; flag actual duplicated items or overwhelming repeated safety/control caveats. Do not require a fixedofficialquestioncount or empiricalcalibration that is not claimed. Separate written circuit reasoning from actual meter use and construction; verify no combined practical-event score claim. ReturnJSON {passed:bool,errors:[{positions:[int],issue:str,fix:str}],warnings:[str],coverage:[{rule_topic:str,positions:[int]}],workload_verdict:str,difficulty_verdict:str,second_paper_distinct:bool}. Only substantive defects should fail; nohumanSMEapproval.',json.dumps(d,ensure_ascii=False),[photo_bytes(a)for a in figures.values()],out)
  result={'input_sha256':sha,'critique':r,'passed':r.get('passed')is True and not r.get('errors')and r.get('second_paper_distinct')is True,'model':provider.model};(out/(test['test_id']+'-'+sha+'-'+str(time.time_ns())+'.json')).write_text(json.dumps(result,indent=2)+'\n');p.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'test_id':test['test_id'],'passed':result['passed'],'errors':r.get('errors'),'workload':r.get('workload_verdict')}),flush=True)
if __name__=='__main__':main()
