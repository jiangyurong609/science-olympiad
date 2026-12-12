"""Classify actual served historical-paper content against this year's exact systems.

Read-only audit. Text and existing figure descriptions establish topic fit only,
not image fidelity, key accuracy, or scientific approval.
"""
import json,os
from concurrent.futures import ThreadPoolExecutor,as_completed
from dotenv import dotenv_values
from app.services.disease_content import ROOT,FOLDER
from scripts.build_heredity_course import digest
from app.services.model_provider import OpenAICompatibleProvider

FITS=['regional','state_nationals','nationals','outside_scope','unclear']
def normalize_labels(record):
 # A malformed model label is uncertainty, never automatic approval or exclusion.
 for item in record['audit']['items']:
  if item['fit'] not in FITS:
   item['original_model_fit']=item['fit'];item['fit']='unclear'
 record['counts']={k:sum(i['fit']==k for i in record['audit']['items'])for k in FITS}
 assert sum(record['counts'].values())==record['served_items']
 record['normalization']='Unexpected model fit labels are retained as original_model_fit and classified unclear. No human approval or scientific/key validation is implied.'
 return record

def main():
 for k in ['OPENAI_API_KEY','OPENAI_COMPATIBLE_BASE_URL','OPENAI_MODEL']:
  v=dotenv_values(ROOT/'.env').get(k)
  if v:os.environ[k]=v
 from app.core.config import get_settings
 get_settings.cache_clear();provider=OpenAICompatibleProvider()
 inventory=next(e for e in json.load(open(ROOT/'output/academic-expansion-2026-11-29/inventory.json'))if e['id']==54)
 out=FOLDER/'historical-scope';out.mkdir(exist_ok=True)
 system='Classify every actually served question against the exact supplied 2027 Division B Disease Detectives rules. Regional covers broad/basic epidemiology, surveillance, studies, causal frameworks, outbreak process, frequency measures, descriptive patterns and prevention. Detailed study bias/confounding and herd-immunity/vaccine effectiveness calculations are State/Nationals only. Questions MUST NOT require pathogen-disease matching or memorized disease symptoms, incubation periods or infectious doses. A named disease as supplied context is legitimate; do not flag a general epidemiologic task merely for naming a disease. Distinguish explicitly supplied clinical facts from facts the student must recall. Also flag detailed unrelated clinical diagnosis/treatment trivia or off-syllabus science as outside_scope. Regional versus advanced is a level distinction, not by itself outside_scope. Classification only: no pixels supplied; do not certify image fidelity, key accuracy or subject-expert approval. Return JSON {items:[{position:int,fit:"regional"|"state_nationals"|"nationals"|"outside_scope"|"unclear",topic:str,reason:str}],overall_summary:str,limitations:[str]}. Exactly one record per supplied position.'


 def run(e):
  payload={'rules':(ROOT/'docs/season_2027/manual_scope/disease-detectives.md').read_text(),'exam_id':e['id'],'title':e['title'],'items':[{'position':n,'stem':i['stem'],'choices':i.get('choices',[]),'explanation':i.get('explanation',''),'figure_descriptions':[a.get('alt','')for a in i.get('assets',[])]}for n,i in enumerate(e['items'],1)]}
  sha=digest([system,payload]);path=out/(str(e['id'])+'.json')
  if path.exists()and json.load(open(path)).get('input_sha256')==sha:
   original=json.load(open(path));raw=out/'raw-classification';raw.mkdir(exist_ok=True)
   retained=raw/(str(e['id'])+'-'+digest(original)+'.json')
   if not retained.exists():retained.write_bytes(path.read_bytes())
   path.write_text(json.dumps(normalize_labels(original),indent=2)+'\n');return e['id'],'cached'
  (out/(str(e['id'])+'-'+sha+'-input.json')).write_text(json.dumps(payload,indent=1)+'\n');r=provider.generate_json(system,json.dumps(payload,ensure_ascii=False)).payload
  assert sorted(i['position']for i in r['items'])==list(range(1,len(e['items'])+1))
  counts={k:sum(i['fit']==k for i in r['items'])for k in['regional','state_nationals','nationals','outside_scope','unclear']}
  record={'input_sha256':sha,'exam_id':e['id'],'title':e['title'],'served_items':len(e['items']),'counts':counts,'audit':r}
  raw=out/'raw-classification';raw.mkdir(exist_ok=True);(raw/(str(e['id'])+'-'+digest(record)+'.json')).write_text(json.dumps(record,indent=2)+'\n')
  record=normalize_labels(record);path.write_text(json.dumps(record,indent=2)+'\n');return e['id'],record['counts']
 with ThreadPoolExecutor(max_workers=3)as pool:
  fs={pool.submit(run,e):e['id']for e in inventory['exams']}
  for f in as_completed(fs):
   try:print(json.dumps(f.result()),flush=True)
   except Exception as exc:print(json.dumps({'exam_id':fs[f],'error':str(exc)}),flush=True)

if __name__=='__main__':main()
