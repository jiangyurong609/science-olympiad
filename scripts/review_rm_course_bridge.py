"""Retain blind checkpoint solutions and keyed image-aware course critiques; no DB writes."""
import argparse,base64,hashlib,json,os,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
from dotenv import dotenv_values
from app.services.lesson_blocks import student_safe
from app.services.model_provider import OpenAICompatibleProvider
from scripts.build_rm_course_bridge import ROOT,FOLDER

def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def source_support(lesson):
  """Bind a source-aware critique to the exact retained text, never just a URL."""
  folder=ROOT/'data/review/academic-expansion-2027/scientific-sources'
  index=json.loads((folder/'index.json').read_text());result=[]
  for binding in lesson['scientific_source_support']:
    source=index[binding['url']]
    assert source['usable']and source['status']==200 and source['sha256']==binding['source_sha256']
    path=(folder/binding['text_file']).resolve();assert path.is_relative_to(folder.resolve())
    content=path.read_text();assert hashlib.sha256(content.encode()).hexdigest()==binding['text_sha256']
    start=binding.get('text_start',0);end=binding.get('text_end',min(len(content),start+35000))
    assert isinstance(start,int)and isinstance(end,int)and 0<=start<end<=len(content)and end-start<=35000
    result.append({'url':binding['url'],'title':binding['title'],'text':content[start:end],**({'retained_excerpt':{'start':start,'end':end}}if 'text_start'in binding or'text_end'in binding else{})})
  return result

def main():
 for key in ['OPENAI_API_KEY','OPENAI_COMPATIBLE_BASE_URL','OPENAI_MODEL']:
  value=dotenv_values(ROOT/'.env').get(key)
  if value:os.environ[key]=value
 provider=OpenAICompatibleProvider()
 parser=argparse.ArgumentParser();parser.add_argument('--spec',type=Path,default=FOLDER/'course.json');parser.add_argument('--output-dir',type=Path,default=FOLDER);parser.add_argument('--only');args=parser.parse_args()
 folder=args.output_dir;folder.mkdir(parents=True,exist_ok=True)
 plan=json.loads(args.spec.read_text())
 rules=(ROOT/plan.get('rules_path','docs/season_2027/manual_scope/rocks-and-minerals.md')).read_text()
 saved=json.loads((folder/'review.json').read_text()) if (folder/'review.json').exists() else {'checks':{}}
 lessons=plan['lessons']+([plan['historical_revision']] if plan.get('historical_revision') else [])
 if args.only:lessons=[l for l in lessons if args.only in l['slug']]
 def generate(system,payload,photos):
  for attempt in range(4):
   try:return provider.generate_json_vision(system,json.dumps(payload,ensure_ascii=False),photos,mime='image/jpeg',timeout=180).payload
   except Exception as exc:
    if attempt==3 or not any(code in str(exc) for code in ['500','502','503','timed out','Connection reset']):raise
    time.sleep(2*(attempt+1))
 def run(l):
  h=digest({'lesson':l,'rules':rules});old=saved['checks'].get(l['slug'])
  if old and old['input_sha256']==h and old.get('passed'):return l['slug'],old
  history=folder/'review-history';history.mkdir(exist_ok=True)
  inputs=folder/'review-inputs';inputs.mkdir(exist_ok=True)
  (inputs/(h+'.json')).write_text(json.dumps({'lesson':l,'rules':rules},indent=2)+'\n')
  images={i['url']:i for b in l['blocks'] for i in b.get('images',[])}
  import io
  from PIL import Image
  photos=[]
  for u in images:
   im=Image.open(ROOT/'app'/u.lstrip('/')).convert('RGB');im.thumbnail((1200,1200));buf=io.BytesIO();im.save(buf,format='JPEG',quality=90);photos.append(buf.getvalue())
  checkpoints=[{**student_safe(b,i),'expected_key_private':None} for i,b in enumerate(l['blocks']) if b['type']=='checkpoint']
  for checkpoint in checkpoints:
   checkpoint['choices']=[{'index':i,'text':choice} for i,choice in enumerate(checkpoint.get('choices',[]))]
  solver='Solve these Science Olympiad Division B checkpoints independently. Use only the supplied question text and images. Images are in figure_order. Return JSON {"answers":[{"id":str,"index":int,"reason":str}]}. Return the explicit index field of the chosen choice object, never its value or a one-based option number; flag ambiguity in reason.'
  if l.get('blind_review_protocol')=='one_checkpoint_per_call':
   blind={'answers':[]}
   for c in checkpoints:
    blind['answers'].extend(generate(solver,{'checkpoints':[c],'figure_order':list(images)},photos).get('answers',[]))
  else:blind=generate(solver,{'checkpoints':checkpoints,'figure_order':list(images)},photos)
  (history/(l['slug']+'-'+h+'-blind-'+str(time.time_ns())+'.json')).write_text(json.dumps(blind,indent=2)+'\n')
  keys={b['id']:b.get('correct_index',b.get('answer_index')) for b in l['blocks'] if b['type']=='checkpoint'}
  mismatches=[a for a in blind.get('answers',[]) if a.get('index')!=keys.get(a.get('id'))]
  matched=set(a.get('id') for a in blind.get('answers',[]))==set(keys) and not mismatches
  critique=generate('Review the complete lesson as a science coach. Check concrete scientific accuracy, arithmetic, unambiguous keys, stimulus sufficiency, diagrams, causal explanations, scope, practical student usability, and whether the written rubric really assesses the prompt. Self-checks are explicitly not scored or saved. The app only scores MC checkpoints; never claim written mastery or empirical difficulty calibration. Labeled teaching galleries and learning checks are not secure proctored exams. Return JSON {"passed":bool,"errors":[{"block":str,"issue":str,"fix":str}],"warnings":[str]}. Only substantive defects should fail. Do not issue human SME approval. '+l.get('review_protocol_notes','')+' Current scope:\n'+rules,
    {'lesson':l,'figure_order':list(images),**({'primary_sources':source_support(l)}if l.get('scientific_source_support')else{})},photos)
  result={'input_sha256':h,'blind':blind,'mismatches':mismatches,'critique':critique,'model':provider.model,
          'passed':matched and critique.get('passed') is True and not critique.get('errors')}
  (history/(l['slug']+'-'+h+'-'+str(time.time_ns())+'.json')).write_text(json.dumps(result,indent=2)+'\n')
  return l['slug'],result
 with ThreadPoolExecutor(max_workers=3) as pool:
  futures={pool.submit(run,l):l for l in lessons}
  for f in as_completed(futures):
   try:slug,result=f.result()
   except Exception as exc:
    l=futures[f];slug=l['slug'];result={'input_sha256':digest({'lesson':l,'rules':rules}),'passed':False,'error':str(exc)[:500]}
    (folder/'review-history'/(slug+'-error-'+str(time.time_ns())+'.json')).write_text(json.dumps(result,indent=2)+'\n')
   saved['checks'][slug]=result
   (folder/'review.json').write_text(json.dumps(saved,indent=2)+'\n')
   print(json.dumps({'slug':slug,'passed':result['passed'],'errors':result.get('critique',{}).get('errors'),'mismatches':result.get('mismatches')}),flush=True)

if __name__=='__main__':main()
