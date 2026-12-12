"""Repair retained critique findings against verified sources, preserving rejected drafts."""
import argparse,json,os,time
from concurrent.futures import ThreadPoolExecutor,as_completed
from dotenv import dotenv_values
from scripts.build_anatomy_course import ROOT,FOLDER,CACHE,SYSTEM,GROUPS,digest
from app.services.model_provider import OpenAICompatibleProvider

SCOPE_NOTE='The exact manual places respiratory viii–x, digestive ix–xi and immune vi–ix under State & National Level Only. This includes treatment/prevention for ALL disorders, even disorders whose mechanisms are regional. A critique calling these treatments regional is mistaken; retain that dissent but do not change the official level. Each lesson teaches its named slice of the course, not the entire event; three scored checkpoints sample concepts, not comprehensive written mastery.'

def main():
 p=argparse.ArgumentParser();p.add_argument('--only');a=p.parse_args()
 for k in ['OPENAI_API_KEY','OPENAI_COMPATIBLE_BASE_URL','OPENAI_MODEL']:
  v=dotenv_values(ROOT/'.env').get(k)
  if v:os.environ[k]=v
 from app.core.config import get_settings
 get_settings.cache_clear();provider=OpenAICompatibleProvider()
 reviews=json.load(open(FOLDER/'course-review/review.json'))['checks'];index=json.load(open(CACHE/'index.json'));folder=FOLDER/'lesson-drafts';history=FOLDER/'course-repair';history.mkdir(exist_ok=True)
 def run(g):
  slug=g[0];key='ap-core-2027-'+slug;review=reviews[key]
  if review.get('passed'):return slug,'already_passed'
  path=folder/(slug+'.json');saved=json.load(open(path));original=saved['draft'];payload=json.load(open(folder/(saved['input_sha256']+'-input.json')))
  # Restore whole source sections when excerpt truncation hid required physiology.
  allowed={r['url']for r in payload['primary_sources']}
  if slug=='advanced-respiratory':allowed|={u for u,r in index.items()if r.get('usable')and any(k in u for k in ['/health/ards','/health/heart-failure/treatment','/health/idiopathic-pulmonary-fibrosis','/health/pleural-disorders','/types/lung'])}
  if slug=='advanced-immune':allowed|={u for u,r in index.items()if r.get('usable')and any(k in u for k in ['nhs.uk/conditions/','nhsbt.nhs.uk/','medlineplus.gov/ency/article/000820','immunology.org/','primaryimmune.org/','/hashimotos-disease','/graves-disease'])}
  refs=[{'url':u,'title':index[u]['title'],'text':(CACHE/index[u]['text_file']).read_text()[:32000]}for u in sorted(allowed)if index[u].get('usable')]
  request={**payload,'primary_sources':refs,'previous_draft':original,'retained_critique':review,'scope_adjudication':SCOPE_NOTE,'repair_instructions':'Repair substantive scientific and prompt/key defects. Retain the course slice and exact level. Do not falsely claim all event coverage in this lesson. For the integrated evidence lesson narrow scope_coverage to the actual data tasks, fix forced-emptying versus filling and qualify allergic urticaria; the earlier core lessons supply the full teaching. For advanced lessons provide a compact, concrete treatment or prevention category for EVERY listed condition, linked to mechanism, not a clinical protocol. Prevention alone is sufficient where the rule says and/or, e.g. dust control for each pneumoconiosis. Give separate labels for small-cell versus non-small-cell cancer, active versus latent TB, Hashimoto replacement versus Graves suppression, CVID replacement versus SCID immune reconstitution; indicate eligibility and uncertainty. Do not require a spirogram from an airway-only diagram: add explicit measurements in prompt if needed or remove that task. CAR-T healthy target-expressing-cell injury is on-target/off-tumor. Advanced disease tables can use up to ten compact cards; keep the other lesson sections concise. No doses or personal recommendations. Cite only supplied usable sources. Return the same draft schema, not commentary.'}
  sha=digest([SYSTEM,request]);(history/(slug+'-'+sha+'-input.json')).write_text(json.dumps(request,indent=1)+'\n')
  r=provider.generate_json(SYSTEM,json.dumps(request,ensure_ascii=False)).payload
  (history/(slug+'-'+sha+'-raw.json')).write_text(json.dumps(r,indent=2)+'\n')
  assert len(r['checks'])==3 and len(r['cards'])>=4
  urls={u.rstrip('/'):u for u in allowed}
  for entry in [*r['citations'],*r['reading']]:
   assert entry['url'].rstrip('/')in urls,entry['url'];entry['url']=urls[entry['url'].rstrip('/')]
  (history/(slug+'-'+str(time.time_ns())+'-before.json')).write_text(json.dumps(saved,indent=2)+'\n')
  # Keep original author input and a distinct repair provenance; no review pass is manufactured.
  saved.update(draft=r,repair_sha256=sha,repair_input=str((history/(slug+'-'+sha+'-input.json')).relative_to(ROOT)))
  path.write_text(json.dumps(saved,indent=2)+'\n');return slug,'repaired_needs_review'
 with ThreadPoolExecutor(max_workers=3)as pool:
  fs={pool.submit(run,g):g[0]for g in GROUPS if not a.only or a.only in g[0]}
  for f in as_completed(fs):
   try:print(json.dumps(f.result()),flush=True)
   except Exception as exc:print(json.dumps({'slug':fs[f],'error':str(exc)}),flush=True)

if __name__=='__main__':main()
