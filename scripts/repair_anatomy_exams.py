"""Repair rejected draft clusters with their actual figures and verified scientific text."""
import argparse,base64,copy,io,json,os,time
from concurrent.futures import ThreadPoolExecutor,as_completed
from PIL import Image
from dotenv import dotenv_values
from scripts.build_anatomy_exams import SYSTEM,CLUSTERS,digest
from scripts.build_anatomy_course import ROOT,FOLDER,CACHE
from app.services.model_provider import OpenAICompatibleProvider

def main():
 p=argparse.ArgumentParser();p.add_argument('--only');a=p.parse_args()
 for k in ['OPENAI_API_KEY','OPENAI_COMPATIBLE_BASE_URL','OPENAI_MODEL']:
  v=dotenv_values(ROOT/'.env').get(k)
  if v:os.environ[k]=v
 from app.core.config import get_settings
 get_settings.cache_clear();provider=OpenAICompatibleProvider()
 suite=json.load(open(FOLDER/'exams.json'));reviews=json.load(open(FOLDER/'exam-review/review.json'))['checks'];index=json.load(open(CACHE/'index.json'));history=FOLDER/'exam-repair';history.mkdir(exist_ok=True)
 def run(test,c):
  kind,lesson,title,singles,target=c;topic='ap_'+lesson.replace('-','_');key=test['test_id']+'/'+topic;review=reviews[key]
  if review['passed']:return key,'already_passed'
  items=[i for i in test['items']if i['topic']==topic];refs={i['science_source']for i in items}
  draft=json.load(open(FOLDER/'lesson-drafts'/(lesson+'.json')))['draft'];refs|={c['url']for c in draft['citations']}
  if kind in ['immune','memory','disorders']:
   refs|={u for u,r in index.items()if r.get('usable')and any(x in u for x in['21-3-the-adaptive','21-4-the-adaptive','/graves-disease','/hashimotos-disease','/health-information/disorders/multiple-sclerosis'])}
  sources=[{'url':u,'title':index[u]['title'],'text':(CACHE/index[u]['text_file']).read_text()[:32000]}for u in sorted(refs)if index[u].get('usable')]
  figures={v['sha256']:v for i in items for v in i['assets']};images=[]
  for v in figures.values():
   raw=base64.b64decode(v['url'].split(',',1)[1]);im=Image.open(io.BytesIO(raw)).convert('RGB');buf=io.BytesIO();im.save(buf,format='JPEG',quality=94);images.append(buf.getvalue())
  payload={'rules':(ROOT/'docs/season_2027/manual_scope/anatomy-and-physiology.md').read_text(),'cluster':title,'required_coverage':target,'item_points_in_order':[1]*singles+[2]*(10-singles),'primary_sources':sources,'items_to_repair':[{k:v for k,v in i.items()if k!='assets'}for i in items],'retained_review':review,'repair_instructions':'Repair concrete scientific, arithmetic, ambiguity, source-support and stimulus defects. Preserve ten items and exact point structure. Do not change a correct key merely to agree with a blind index: sometimes the blind text/reasoning contradicts its index. Judge actual pixels and science. Align every trace name with Record A/B, not ambiguous reference/comparison. For anatomical labels distinguish terminal from respiratory bronchioles if asking where exchange begins. Hashimoto is destructive thyroid autoimmunity, not simply a TSH receptor blocking antibody; use NIDDK. Include an explicit request in every numeric stem, with units. Avoid adjacent questions revealing exact answers. Two-point criteria must assess two independent requested components. Retain setup credit even with later arithmetic errors. For MHC questions cite 21.3. Cite only the provided actual primary_sources. Produce the normal author draft schema with ten complete items. No human approval or empirical calibration.'}
  sha=digest([SYSTEM,payload]);(history/(sha+'-input.json')).write_text(json.dumps(payload,indent=1)+'\n');correction=None;r={}
  for n in range(3):
   try:
    request=payload if not correction else{**payload,'rejected_repair':r,'validation_error':correction}
    r=provider.generate_json_vision(SYSTEM,json.dumps(request,ensure_ascii=False),images,mime='image/jpeg',timeout=180).payload
    (history/(sha+'-raw-'+str(time.time_ns())+'.json')).write_text(json.dumps(r,indent=2)+'\n')
    assert len(r['items'])==10 and sum(i['points']==1 for i in r['items'])==singles,'Ten items with the specified one/two-point counts required'
    for i in r['items']:
     assert i['science_source']in {s['url']for s in sources},'Unverified source: '+i['science_source']
     if i['points']==2:assert i['question_type']=='short_answer'and len(i['rubric_criteria'])==2
     else:
      assert i['points']==1 and i['question_type']in['single_choice','numeric']
      if i['question_type']=='single_choice':assert len(set(i['choices']))==4 and 0<=i['correct_index']<4
      else:float(i['answer']);assert i['tolerance']is not None,'Numeric tolerance required'
    break
   except Exception as exc:
    if n==2:raise
    correction=str(exc)
  v=suite['tests'].index(test)+1;path=FOLDER/'exam-drafts'/f'{v}-{kind}.json';old=json.load(open(path));(history/(f'{v}-{kind}-'+str(time.time_ns())+'-before.json')).write_text(json.dumps(old,indent=2)+'\n');old.update(draft=r,repair_sha256=sha);path.write_text(json.dumps(old,indent=2)+'\n');return key,'repaired_needs_blind_and_source_review'
 with ThreadPoolExecutor(max_workers=3)as pool:
  fs={pool.submit(run,t,c):(t['test_id'],c[0])for t in suite['tests']for c in CLUSTERS if not a.only or a.only in t['test_id']+'/'+c[0]}
  for f in as_completed(fs):
   try:print(json.dumps(f.result()),flush=True)
   except Exception as exc:print(json.dumps({'cluster':fs[f],'error':str(exc)}),flush=True)

if __name__=='__main__':main()
