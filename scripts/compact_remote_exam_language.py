"""Shorten student prompts/options without changing tasks; exact review remains mandatory."""
import copy,hashlib,json,os,time
from concurrent.futures import ThreadPoolExecutor,as_completed
from dotenv import dotenv_values
from app.services.remote_sensing_content import ROOT,FOLDER
from app.services.model_provider import OpenAICompatibleProvider
from app.services.scientific_text import ensure_readable
from scripts.build_heredity_course import digest
SYSTEM='''Copyedit these original Science Olympiad questions for a timed two-person50-minute paper. Return JSON {items:[{position:int,stem:str,choices:[str]}]}. Preserve EVERY substantive question, exact numerical value/unit/precision/assumption, all requested written components and their order, all figure references and every option’s logical meaning. Do not change correct choice order, infer new data, alter difficulty or remove qualifiers needed for uniqueness. You may remove repetitive filler, shorten grammatical phrases and put4written requests in compact(1)…(4)form. Student reading burden should fall about30–35%: MC stem usually12–28words and options usually4–12words each; written prompts usually25–55words, longer only when essential supplied data requires it. The current question and private rubric establish required meaning; do not simplify away assessed science. No added hints, answers in stems or cross-item answers. No answer/rubric/source output. Figure credits are separately displayed. Exactly65positions and unchanged option counts/order. This is copyediting, not scientific approval.'''

def main():
 for k in ['OPENAI_API_KEY','OPENAI_COMPATIBLE_BASE_URL','OPENAI_MODEL']:
  value=dotenv_values(ROOT/'.env').get(k)
  if value:os.environ[k]=value
 from app.core.config import get_settings
 get_settings.cache_clear();provider=OpenAICompatibleProvider();suite=json.load(open(FOLDER/'exams.json'));out=FOLDER/'language-repair';out.mkdir(exist_ok=True)
 def run(t):
  payload={'test_id':t['test_id'],'items':[{k:i[k]for k in ['position','stem','choices','question_type','answer','rubric_criteria']}for i in t['items']]};sha=digest([SYSTEM,payload]);(out/(sha+'-input.json')).write_text(json.dumps(payload,indent=1)+'\n');p=out/(t['test_id']+'.json')
  if p.exists()and json.load(open(p)).get('input_sha256')==sha:return t['test_id']
  for attempt in range(3):
   try:
    result=provider.generate_json(SYSTEM,json.dumps(payload,ensure_ascii=False)).payload
    (out/(sha+'-raw-'+str(time.time_ns())+'.json')).write_text(json.dumps(result,indent=2)+'\n');ensure_readable(result)
    assert[i['position']for i in result['items']]==list(range(1,66))
    for old,new in zip(t['items'],result['items']):assert len(old['choices'])==len(new['choices'])and new['stem']and len(set(new['choices']))==len(new['choices'])
    p.write_text(json.dumps({'input_sha256':sha,'source_test_sha256':digest(t),'result':result},indent=2)+'\n');return t['test_id']
   except Exception:
    if attempt==2:raise
    time.sleep(2)
 with ThreadPoolExecutor(max_workers=2)as pool:
  for f in as_completed([pool.submit(run,t)for t in suite['tests']]):print(f.result(),flush=True)
if __name__=='__main__':main()
