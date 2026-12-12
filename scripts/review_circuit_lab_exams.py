"""Exact-content Circuit Lab review, with reusable blind evidence and separate lesson stimuli."""
import argparse,base64,hashlib,io,json,os,time
from concurrent.futures import ThreadPoolExecutor,as_completed
from PIL import Image
from dotenv import dotenv_values
from app.services.circuit_lab_content import ROOT,FOLDER
from app.services.model_provider import OpenAICompatibleProvider
from scripts.build_circuit_lab_course import CACHE,references
from scripts.review_rm_course_bridge import digest
PROTOCOL='circuit-lab-blind-source-image-review-v1'
REVIEW_REVISION='circuit-lab-v5-per-question-blind-cache-distinct-teaching-stimuli'
SCOPE='2027 Circuit Lab Division B Regional written-only practice. Team2, two ClassIII calculators, organized unlimited paper references; whole official event50minutes, practical25–50% written50–75%, no official fixed written-time split. Each60entry75point paper practices written skills only, awards no physical/combined event score. Covers history7names, electrostatics/Coulomb, basic DC circuits, units/energy/power, AC/DC characteristics/uses/hazards, switches/relays/protection, PNdiodes/LEDs, binary/Boolean/combinational logic. NO KCL/KVL calculations(States/Nationals only), C/L, advanced AC/RMS/frequency analysis, Norton/Thevenin, oscilloscopes, sequential logic, trig/complex/calculus/matrix. History attribution to Kirchhoff is permitted. MCsinglebest; numeric result-only in requested units; written2points for exactly2requested independent components. Every model condition/node/polarity/voltage must be visible; fixed ohmic resistors and source assumptions matter. Finite voltmeter loading included. GFCI not equivalent to fuse/breaker; ideal residual-current detector not proof householdGFCI works on steadyDC. No universally harmlessshockcurrent. Fuses time-current dependent. Manufacturer SN74HC151 convention: enabledG=0 routesDn toY; disabledG=1 givesY=0 andW=1, provided stem states convention; do not substitute a generic textbook74151 convention. A point connected through a finite resistor to a reference node is not floating at equilibrium. Only isolated lowpowerDC supervised practical preparation; no mains construction. Images are original schematics, not empirical observations. No humanSME/calibrateddifficultyclaim.'


def photo_bytes(asset):
 raw=base64.b64decode(asset['url'].split(',',1)[1])if asset['url'].startswith('data:')else(ROOT/asset['file']).read_bytes()
 assert hashlib.sha256(raw).hexdigest()==asset['sha256']
 im=Image.open(io.BytesIO(raw)).convert('RGB');im.thumbnail((1600,1600));out=io.BytesIO();im.save(out,format='JPEG',quality=95);return out.getvalue()

def visible_input(test,topic):
 items=[i for i in test['items']if i['kind']==topic];images={a['sha256']:a for i in items for a in i['assets']}
 return {'instructions':test['instructions'],'items':[{k:i[k]for k in ['position','stem','question_type','choices','points']}|{'figure_shas':[a['sha256']for a in i['assets']]}for i in items],'figure_order':list(images)},images

def review_input(test,topic):
 outline=json.load(open(FOLDER/'course-outline.json'));idx=json.load(open(CACHE/'index.json'));items=[i for i in test['items']if i['kind']==topic]
 _,images=visible_input(test,topic);images=dict(images);roles={sha:'EXAM'for sha in images};lessons={};dest=[];course=json.load(open(FOLDER/'course.json'))
 for i in items:
  tag=i.get('coaching_topic',i['topic']);slug='circuit-lab-core-2027-'+tag.removeprefix('circuit_lab_').replace('_','-');lesson=next(l for l in course['lessons']if l['slug']==slug)
  dest.append({'position':i['position'],'lesson':slug})
  if slug in lessons:continue
  lessons[slug]={'title':lesson['title'],'url':'/courses/2027/circuit-lab-b-2027/lesson/'+slug,'blocks':lesson['blocks']}
  for b in lesson['blocks']:
   for im in b.get('images',[]):images[im['sha256']]=im;roles[im['sha256']]='TEACHING EXAMPLE: '+slug
 payload={'protocol':PROTOCOL,'review_revision':REVIEW_REVISION,'source_policy':'Scientific primary web articles and bounded datasheet extracts are supplied with exact character ranges. Web pages have no PDF pages; null PDF ranges do not invalidate their text. Original stimulus values and wiring are authored models; explicit text can define an altered circuit without another drawing. Sound deductions from the cited laws are supported even if the source lacks the exact new numbers. Check real unsupported mechanisms, wrong keys and ambiguity.','coaching_policy':'EXAM and TEACHING EXAMPLE images are intentionally DIFFERENT. Their values AND topologies can differ. Teaching must prepare transfer of the assessed method, not repeat a bespoke numerical exam example. Standard identities, gate definitions and required scientific facts must be taught and may recur in exams; they are not forbidden answer leakage. New numerical applications or context should test transfer. Interpret each lesson against its own image and each exam item against its own figure_shas; never apply an exam circuit to the course description. All actual images are provided below with role and SHA. Check the lesson mechanisms and any genuine contradiction in their own context.','rules':(ROOT/outline['rules']).read_text(),'scope_boundary':SCOPE,'instructions':test['instructions'],'paper_profile':test['profile'],'test_id':test['test_id'],'items':[{k:v for k,v in i.items()if k!='assets'}|{'figure_shas':[a['sha256']for a in i['assets']]}for i in items],'primary_sources':references({'sources':list(dict.fromkeys(u for i in items for u in i['science_sources']))},idx),'figure_order':[{'sha256':sha,'role':roles[sha],**{k:im.get(k)for k in ['label','alt','note','width','height','attribution','license']}}for sha,im in images.items()],'coaching_destinations':dest,'coaching_lessons':lessons}
 return payload,images,digest(payload)

def require_review(test,report):
 for topic in sorted({i['kind']for i in test['items']}):
  payload,_,sha=review_input(test,topic);r=report['checks'].get(test['test_id']+'/'+topic,{})
  assert r.get('passed')is True and r.get('input_sha256')==sha,('Failed/stale review',topic)
  assert {a['position']for a in r['blind']['answers']}=={i['position']for i in payload['items']}
 return True

def mismatches(items,blind):
 answers={b['position']:b for b in blind.get('answers',[])};errors=[]
 for i in items:
  b=answers.get(i['position'],{})
  if not b.get('answer')or not b.get('reasoning')or b.get('ambiguous')is not False:errors.append({'position':i['position'],'reason':'Missing/ambiguous independent solution'})
  elif i['question_type']=='single_choice'and b.get('correct_index')!=i['correct_index']:errors.append({'position':i['position'],'reason':'Independent choice differs','blind':b})
  elif i['question_type']=='numeric':
   try:match=abs(float(b['numeric_answer'])-float(i['answer']))<=float(i['tolerance'])
   except(ValueError,TypeError,KeyError):match=False
   if not match:errors.append({'position':i['position'],'reason':'Independent numeric differs','blind':b})
 return errors


def visible_question(item):
 return {k:item[k]for k in ['position','stem','question_type','choices','points']}|{'figure_shas':item.get('figure_shas',[a['sha256']for a in item.get('assets',[])])}

def seed_question_cache(history,cache):
 count=0
 for path in history.glob('*-review-*.json'):
  try:
   r=json.load(open(path));source=history/(r['input_sha256']+'-input.json')
   if not source.exists():continue
   payload=json.load(open(source));items=payload['items'];checks={c['position']:c for c in r.get('critique',{}).get('item_checks',[])};answers={a['position']:a for a in r.get('blind',{}).get('answers',[])}
   for i in items:
    if 'figure_shas'not in i:continue
    b=answers.get(i['position']);c=checks.get(i['position'],{})
    if not b or c.get('blind_agrees')is not True or c.get('rubric_sound')is not True or mismatches([i],{'answers':[b]}):continue
    visible=visible_question(i);file=cache/(digest(visible)+'.json')
    if file.exists():continue
    file.write_text(json.dumps({'visible':visible,'answer':b,'origin_review_input_sha256':r['input_sha256'],'reuse_basis':'Exact same question text, type, points, option order and exam image bytes. Global response-format clarification does not alter the scientific task; current full instructions independently reviewed again.'},indent=2)+'\n');count+=1
  except(KeyError,ValueError,TypeError):continue
 return count

def main():
 p=argparse.ArgumentParser();p.add_argument('--only');a=p.parse_args()
 for k in ['OPENAI_API_KEY','OPENAI_COMPATIBLE_BASE_URL','OPENAI_MODEL']:
  v=dotenv_values(ROOT/'.env').get(k)
  if v:os.environ[k]=v
 from app.core.config import get_settings
 get_settings.cache_clear();provider=OpenAICompatibleProvider();suite=json.load(open(FOLDER/'exams.json'));out=FOLDER/'exam-review';history=out/'history';history.mkdir(exist_ok=True,parents=True);cache=out/'blind-question-cache';cache.mkdir(exist_ok=True);print(json.dumps({'reused_question_evidence_seeded':seed_question_cache(history,cache)}),flush=True);report=json.load(open(out/'review.json'))if(out/'review.json').exists()else{'checks':{}}
 def generate(system,payload,images):
  for n in range(2):
   try:return provider.generate_json_vision(system,json.dumps(payload,ensure_ascii=False),images,mime='image/jpeg',timeout=240).payload
   except Exception:
    if n==1:raise
    time.sleep(2)
 def run(test,topic):
  key=test['test_id']+'/'+topic;payload,figures,sha=review_input(test,topic)
  if report['checks'].get(key,{}).get('input_sha256')==sha and report['checks'][key].get('passed'):return key,report['checks'][key]
  (history/(sha+'-input.json')).write_text(json.dumps(payload,indent=1)+'\n');visible,exam_images=visible_input(test,topic);vsha=digest(visible);items=[i for i in test['items']if i['kind']==topic]
  blind={'answers':[]};missing=[];cached=0
  for i in items:
   q=visible_question(i);file=cache/(digest(q)+'.json')
   if file.exists():blind['answers'].append(json.load(open(file))['answer']);cached+=1
   else:missing.append(i)
  if missing:
   requested=[visible_question(i)for i in missing];needed={im['sha256']:im for i in missing for im in i['assets']}
   solved=generate('Independently solve these Circuit Lab Division B questions using ONLY student-visible text and the listed images. No authored keys supplied. Return JSON {answers:[{position:int,correct_index:int|null,numeric_answer:number|null,answer:str,reasoning:str,ambiguous:bool}]}. One answer per position. MC indices are0-based: recheck that the index and selected option text agree. Numeric result in requested units. Written responses address exactly the requested components. Flag real ambiguity; do not invent unprinted wiring, values or conventions.',{'response_format':'Single-choice: choose one option. Numeric: number in units requested by stem. Short answers: address both explicitly requested components.','items':requested,'figure_order':list(needed)},[photo_bytes(a)for a in needed.values()])
   by={b['position']:b for b in solved.get('answers',[])}
   for i in missing:
    answer=by.get(i['position'],{});blind['answers'].append(answer)
    if not mismatches([i],{'answers':[answer]}):
     q=visible_question(i);(cache/(digest(q)+'.json')).write_text(json.dumps({'visible':q,'answer':answer,'origin_review_input_sha256':sha},indent=2)+'\n')
  mismatch=mismatches(items,blind)
  critique=generate('Review the exact four original Circuit Lab B questions, their source facts, operational rubrics and blind solutions. Check calculations, science, scope, readable images, single-best choices, cross-item literal answer cues, and explicit independent written components. Critique the coaching method using each lesson own teaching images, never the separate exam images. Instructions can stipulate a practice model/safety boundary; do not present such stipulations as a quoted external fact. Two-point responses may explicitly request a result and explanation; reject unrequested hidden conditions. Scientific equivalents and harmless spelling accepted. Return JSON {passed:bool,errors:[{position:int,issue:str,fix:str}],warnings:[str],item_checks:[{position:int,blind_agrees:bool,grounding_supported:bool,rubric_sound:bool}]}. Exactly one item_check per item. Retain substantive disagreements; never force agreement. No human-expert approval. '+SCOPE,{**payload,'independent_blind_solution':blind},[photo_bytes(a)for a in figures.values()])
  checks={c['position']:c for c in critique.get('item_checks',[])};complete=set(checks)=={i['position']for i in items}and all(all(c.get(k)is True for k in ['blind_agrees','grounding_supported','rubric_sound'])for c in checks.values())
  result={'input_sha256':sha,'protocol':PROTOCOL,'visible_input_sha256':vsha,'blind_questions_cached':cached,'blind':blind,'mismatches':mismatch,'critique':critique,'model':provider.model,'passed':not mismatch and complete and critique.get('passed')is True and not critique.get('errors')};(history/(sha+'-review-'+str(time.time_ns())+'.json')).write_text(json.dumps(result,indent=2)+'\n');return key,result
 with ThreadPoolExecutor(max_workers=3)as pool:
  jobs={pool.submit(run,t,k):(t,k)for t in suite['tests']for k in sorted({i['kind']for i in t['items']})if not a.only or any(part in t['test_id']+'/'+k for part in a.only.split(','))}
  for job in as_completed(jobs):
   t,topic=jobs[job]
   try:key,r=job.result()
   except Exception as exc:key=t['test_id']+'/'+topic;r={'input_sha256':review_input(t,topic)[2],'passed':False,'error':type(exc).__name__+': '+str(exc)}
   report['checks'][key]=r;(out/'review.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'unit':key,'passed':r['passed'],'errors':r.get('critique',{}).get('errors'),'mismatches':r.get('mismatches'),'error':r.get('error')}),flush=True)
if __name__=='__main__':main()
