"""Classify actual served historical-paper content against this year's exact systems.

Read-only audit. Text and existing figure descriptions establish topic fit only,
not image fidelity, key accuracy, or scientific approval.
"""
import json,os
from concurrent.futures import ThreadPoolExecutor,as_completed
from dotenv import dotenv_values
from scripts.build_anatomy_course import ROOT,FOLDER,digest
from app.services.model_provider import OpenAICompatibleProvider

def main():
 for k in ['OPENAI_API_KEY','OPENAI_COMPATIBLE_BASE_URL','OPENAI_MODEL']:
  v=dotenv_values(ROOT/'.env').get(k)
  if v:os.environ[k]=v
 from app.core.config import get_settings
 get_settings.cache_clear();provider=OpenAICompatibleProvider()
 inventory=next(e for e in json.load(open(ROOT/'output/academic-expansion-2026-11-29/inventory.json'))if e['id']==53)
 out=FOLDER/'historical-scope';out.mkdir(exist_ok=True)
 system='Classify every actually served question against the supplied exact 2027 Division B Anatomy rules: respiratory, digestive, immune systems. State/National extensions within these systems remain current-system content, but prior nervous/sense/endocrine/integumentary/musculoskeletal/cardiovascular physiology as an independent tested system is not current syllabus merely because bodies interact. Basic membrane/electrical facts count as current only when explicitly applied to a required current mechanism. Topic classification only: actual pixels are not provided, so do not assert image fidelity or key approval. Do not infer a division from folder or title. Return JSON {items:[{position:int,fit:"current_system"|"prior_system"|"unclear",system:str,reason:str}],overall_summary:str,limitations:[str]}. Include exactly one record for each supplied position.'
 def run(e):
  payload={'rules':(ROOT/'docs/season_2027/manual_scope/anatomy-and-physiology.md').read_text(),'exam_id':e['id'],'title':e['title'],'items':[{'position':n,'stem':i['stem'],'choices':i.get('choices',[]),'explanation':i.get('explanation',''),'figure_descriptions':[a.get('alt','')for a in i.get('assets',[])]}for n,i in enumerate(e['items'],1)]}
  sha=digest([system,payload]);path=out/(str(e['id'])+'.json')
  if path.exists()and json.load(open(path)).get('input_sha256')==sha:return e['id'],'cached'
  (out/(str(e['id'])+'-'+sha+'-input.json')).write_text(json.dumps(payload,indent=1)+'\n');r=provider.generate_json(system,json.dumps(payload,ensure_ascii=False)).payload
  assert sorted(i['position']for i in r['items'])==list(range(1,len(e['items'])+1))
  counts={k:sum(i['fit']==k for i in r['items'])for k in['current_system','prior_system','unclear']}
  path.write_text(json.dumps({'input_sha256':sha,'exam_id':e['id'],'title':e['title'],'served_items':len(e['items']),'counts':counts,'audit':r},indent=2)+'\n');return e['id'],counts
 with ThreadPoolExecutor(max_workers=3)as pool:
  fs={pool.submit(run,e):e['id']for e in inventory['exams']if e['id']not in[273,274]}
  for f in as_completed(fs):
   try:print(json.dumps(f.result()),flush=True)
   except Exception as exc:print(json.dumps({'exam_id':fs[f],'error':str(exc)}),flush=True)

if __name__=='__main__':main()
