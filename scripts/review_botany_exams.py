"""Independent visible-only solving and source-grounded Botany review. No approvals fabricated."""
import argparse,base64,io,json,os,time
from concurrent.futures import ThreadPoolExecutor,as_completed
from PIL import Image
from dotenv import dotenv_values
from app.services.botany_content import ROOT,FOLDER
from app.services.model_provider import OpenAICompatibleProvider
from scripts.build_botany_course import CACHE,references
from scripts.review_rm_course_bridge import digest
PROTOCOL='botany-blind-source-image-review-v1'
REVIEW_REVISION='botany-v3-per-item-coaching-and-isolated-grading-context'
SCOPE='Botany2027DivisionB, broad plant cells/organs, growth, transport/storage, groups, history/genetics/reproduction/photosynthesis/evolution/globalcycles/products/competition/GMOs/health. Team2, twoClassIIcalculators, one8.5x11double-sidedsheet, strict50minutes. This complete64entry80point written practice cannot certify physical microscopy. Four-question units belong to a separately checked full paper, not entire syllabus on their own. MCsinglebest, numericresult-only, writtenexactly2requestedindependentcomponents with2onepointcriteria, scientific equivalents/minorunambiguousspelling accepted. No universal phloemallcellsdead or rootpithfilter, plantsrespireday/night, sporesmeioticgametesmitotic. Hormone/taxonomictraitsconditional, cryptogamshistorical, algaevariedgroups; no advancedmolecularscopeinflation. Staincolorispreparation; micrographwithoutscalehasnouniqueactualcellsize. Do not infer sourcepage/species from pixels unlessquestionprovidesit. Sourcephotocreditsarepublic, referenceanswerandgradingcontextprivate. Originaldiagramssyntheticnotclaimedobservations. Question data must be in stem or actual readable image. No empiricalcalibration or humanSMEclaim.'


def review_input(test,topic):
 outline=json.load(open(FOLDER/'course-outline.json'));lesson=next(l for l in outline['lessons']if l['slug']==topic);idx=json.load(open(CACHE/'index.json'));items=[i for i in test['items']if i['kind']==topic];figures={a['sha256']:a for i in items for a in i['assets']}
 payload={'protocol':PROTOCOL,'review_revision':REVIEW_REVISION,'source_policy':'Each PDF URL fragment anchors the START of a retained full chapter. Primary-source records state the complete PDF page range and character excerpt; evaluate all supplied text, not only the first-page anchor. Printed book pages are PDF pages minus8. References support biological/optical mechanisms. Original synthetic datasets, pixel measurement records and original drawn label mappings are declared authored stimuli, not observations copied from references. Verify those with supplied student-visible values/pixels and independent arithmetic; do not demand an external publication contain newly authored numbers or diagram labels. Scientific application can combine source-supported general principles with explicit authored assumptions; a reference need not contain the exact new exercise or its numerical formula verbatim. Genuine unsupported mechanisms, ambiguity or computational errors must still fail.','rules':(ROOT/outline['rules']).read_text(),'scope_boundary':SCOPE,'instructions':test['instructions'],'paper_profile':test['profile'],'test_id':test['test_id'],'items':[{k:v for k,v in i.items()if k!='assets'}for i in items],'primary_sources':references({'sources':list(dict.fromkeys(lesson['sources']+[u for i in items for u in i.get('science_sources',[])]))},idx),'figure_order':[{k:a.get(k)for k in ['sha256','label','alt','note','width','height','attribution','attribution_url','license','license_url']}for a in figures.values()],'coaching_destinations':[{ 'position':i['position'], 'title':next(l['title'] for l in outline['lessons'] if 'botany_'+l['slug'].replace('-','_')==i.get('coaching_topic',i['topic'])), 'url':'/courses/2027/botany-b-2027/lesson/botany-core-2027-'+i.get('coaching_topic',i['topic']).removeprefix('botany_').replace('_','-'), 'covered_mechanisms':next(l['coverage'] for l in outline['lessons'] if 'botany_'+l['slug'].replace('-','_')==i.get('coaching_topic',i['topic']))}for i in items]}
 return payload,figures,digest(payload)


def require_review(test,report):
 for topic in sorted({i['kind']for i in test['items']}):
  payload,_,sha=review_input(test,topic);r=report['checks'].get(test['test_id']+'/'+topic,{})
  assert r.get('passed')is True and r.get('input_sha256')==sha,('Failed/stale review',topic)
  assert {a['position']for a in r['blind']['answers']}=={i['position']for i in payload['items']}
 return True


def photo_bytes(asset):
 raw=base64.b64decode(asset['url'].split(',',1)[1]);assert __import__('hashlib').sha256(raw).hexdigest()==asset['sha256'];im=Image.open(io.BytesIO(raw)).convert('RGB');im.thumbnail((1600,1600));out=io.BytesIO();im.save(out,format='JPEG',quality=95);return out.getvalue()


def main():
 p=argparse.ArgumentParser();p.add_argument('--only');a=p.parse_args()
 for k in ['OPENAI_API_KEY','OPENAI_COMPATIBLE_BASE_URL','OPENAI_MODEL']:
  v=dotenv_values(ROOT/'.env').get(k)
  if v:os.environ[k]=v
 from app.core.config import get_settings
 get_settings.cache_clear();provider=OpenAICompatibleProvider();suite=json.load(open(FOLDER/'exams.json'));out=FOLDER/'exam-review';history=out/'history';history.mkdir(exist_ok=True,parents=True);report=json.load(open(out/'review.json'))if(out/'review.json').exists()else{'checks':{}}
 def generate(system,payload,images):
  for n in range(3):
   try:return provider.generate_json_vision(system,json.dumps(payload,ensure_ascii=False),images,mime='image/jpeg',timeout=240).payload
   except Exception:
    if n==2:raise
    time.sleep(2)
 def run(test,topic):
  key=test['test_id']+'/'+topic;payload,figures,sha=review_input(test,topic)
  if report['checks'].get(key,{}).get('input_sha256')==sha and report['checks'][key].get('passed'):return key,report['checks'][key]
  (history/(sha+'-input.json')).write_text(json.dumps(payload,indent=1)+'\n');blind={'answers':[]};source_items=[i for i in test['items']if i['kind']==topic]
  for i in source_items:
   visible={k:i[k]for k in ['position','stem','question_type','choices','points']};visible['choices']=[{'index':n,'text':c}for n,c in enumerate(i['choices'])]
   own=i['assets'];solved=generate('Independently solve this BotanyDivisionB question using only its student-visible text, actual pictures and your scientific knowledge. ReturnJSON {answers:[{position:int,correct_index:int|null,numeric_answer:number|null,answer:str,reasoning:str,ambiguous:bool}]}. Choose the explicit0-basedindex for MC. Numeric answer in requestedunits. Written response addresses all requested components. No private key supplied. Do not invent unprinted scales, identify tiny structures beyond the image resolution, or infer causation uniquely from ambiguous evidence. Flag actual ambiguity.',{'instructions':test['instructions'],'items':[visible],'figure_order':[{k:a.get(k)for k in ['label','note','attribution','attribution_url','license']}for a in own]},[photo_bytes(a)for a in own]);blind['answers'].extend(solved.get('answers',[]))
  (history/(sha+'-blind-'+str(time.time_ns())+'.json')).write_text(json.dumps(blind,indent=2)+'\n');answers={b['position']:b for b in blind['answers']};mismatches=[]
  for i in source_items:
   b=answers.get(i['position'],{})
   if not b.get('answer')or not b.get('reasoning')or b.get('ambiguous')is not False:mismatches.append({'position':i['position'],'reason':'Missing/ambiguous independent solution'})
   elif i['question_type']=='single_choice'and b.get('correct_index')!=i['correct_index']:mismatches.append({'position':i['position'],'reason':'Independent choice differs','blind':b})
   elif i['question_type']=='numeric':
    try:match=abs(float(b['numeric_answer'])-float(i['answer']))<=float(i['tolerance'])
    except (ValueError,TypeError,KeyError):match=False
    if not match:mismatches.append({'position':i['position'],'reason':'Independent numeric answer differs','blind':b})
  critique=generate('Review exactly these four original BotanyDivisionB questions, their exact figures, source evidence and independent blind solutions. Check scientific correctness, recalculated arithmetic, literal cueing across these questions, scope, unambiguous grading, readability, source support and whether the coaching destination teaches the assessed mechanism. A full paper covers other topics separately; absent other domains are not missing from this review unit. Written2points mean two independent requested components, no hidden conditions; accept scientific equivalents and harmless misspellings, but no unrequested speculative answer. Do not certify human expertise. ReturnJSON {passed:bool,errors:[{position:int,issue:str,fix:str}],warnings:[str],item_checks:[{position:int,blind_agrees:bool,grounding_supported:bool,rubric_sound:bool}]}. Exactly one item_check per position. Every substantive blind/source disagreement must be resolved as a defect, never forced agreement. '+SCOPE,{**payload,'independent_blind_solution':blind},[photo_bytes(a)for a in figures.values()])
  checks={c['position']:c for c in critique.get('item_checks',[])};complete=set(checks)=={i['position']for i in source_items}and all(all(c.get(k)is True for k in ['blind_agrees','grounding_supported','rubric_sound'])for c in checks.values())
  result={'input_sha256':sha,'protocol':PROTOCOL,'blind':blind,'mismatches':mismatches,'critique':critique,'model':provider.model,'passed':not mismatches and complete and critique.get('passed')is True and not critique.get('errors')};(history/(sha+'-review-'+str(time.time_ns())+'.json')).write_text(json.dumps(result,indent=2)+'\n');return key,result
 with ThreadPoolExecutor(max_workers=3)as pool:
  jobs={pool.submit(run,t,topic):(t,topic)for t in suite['tests']for topic in sorted({i['kind']for i in t['items']})if not a.only or a.only in t['test_id']+'/'+topic}
  for job in as_completed(jobs):
   t,topic=jobs[job]
   try:key,r=job.result()
   except Exception as exc:
    key=t['test_id']+'/'+topic;r={'input_sha256':review_input(t,topic)[2],'passed':False,'error':type(exc).__name__+': '+str(exc)}
   report['checks'][key]=r;(out/'review.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'unit':key,'passed':r['passed'],'errors':r.get('critique',{}).get('errors'),'mismatches':r.get('mismatches'),'error':r.get('error')}),flush=True)
if __name__=='__main__':main()
