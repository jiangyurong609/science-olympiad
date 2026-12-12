"""Author original regional papers from verified sources and separate figure datasets.

This produces unpublished drafts only. Image-aware critique, arithmetic checks,
grading tests, reversible release and live student checks remain mandatory.
"""
import argparse,base64,copy,hashlib,json,os,random,time
from concurrent.futures import ThreadPoolExecutor,as_completed
from dotenv import dotenv_values
from app.services.anatomy_content import ROOT,FOLDER,asset,datasets
from app.services.model_provider import OpenAICompatibleProvider

CLUSTERS=[
 ('airway','resp-structure','Airways and exchange surfaces',7,'Labelled airway identification, conducting versus respiratory zones, epithelial protection, alveolar cell functions, pleural coupling. Compare pneumonia with emphysema using supplied case observations, not treatment. At least 5 items require actual diagram/data interpretation.'),
 ('spiro','resp-measurement','Ventilation and breathing records',7,'FEV1, FVC, ratios, minute/alveolar ventilation and supplied RV; distinguish a record from a diagnosis. Include asthma, COPD and sleep apnea through fully supplied mechanism cases. At least 6 items require measurements or calculation. Include one written calculation that explicitly requests setup and result with units.'),
 ('gas','resp-transport','Gas transport, exercise and altitude',6,'Saturation curves, unloading, partial pressure, oxygen content with supplied simplified model; exercise and altitude. CF and diffusion-barrier comparisons use mechanism facts, not disease treatment. At least 7 actual data items; at least two written calculations with setup/result criteria. No advanced respiratory-control questions.'),
 ('digestive','digest-structure','Digestive route and organ function',7,'Lettered route, accessory contributions and physical/chemical digestion. Use explicit observations to contrast appendicitis and hepatitis and locate sites. At least 5 actual diagram-linked items. Do not ask an accessory-organ fact already printed as an answer in the figure.'),
 ('linings','digest-disorders','Linings, absorption and digestive disorders',7,'Four layers; identify lettered epithelial regions from structural evidence; cell-to-organ effects of stomach/duodenal ulcers, lactose intolerance, diarrhea, digestive cancers. Effects of exercise and obesity must be assessed using causal evidence. At least 5 actual figure tasks. No GERD, Crohn, UC, diverticular or celiac assessment at Regional level.'),
 ('enzymes','digest-processes','Controlled digestive assays',6,'Interpret pH and matched-substrate assays, protein/carbohydrate/fat digestion, bile versus lipase, micelles and absorption. At least 7 data items and two written calculations requiring setup/result. Do not identify an enzyme uniquely from a pH optimum alone; give corroborating substrate/location evidence.'),
 ('immune','immune-organization','Immune organs and innate defenses',7,'Lettered organ/function table, marrow/thymus/spleen/nodes/skin, TLR recognition, complement, inflammatory cells. Contrast normal function with required regional disorders RA and MS through supplied evidence. At least 5 actual table-linked items. No treatments or grafts.'),
 ('memory','immune-disorders','Adaptive immunity and immune failure',7,'New antibody time course: compare latency/peak, antigen recognition, MHC I/CD8 versus II/CD4, HIV/AIDS, CVID and SCID with enough context. Avoid claiming measured memory-cell number or protection. At least 6 actual data items, including one written calculation with setup/result.'),
 ('disorders','immune-hypersensitivity','Hypersensitivity and autoimmunity',6,'Lettered mechanisms I–IV, anaphylaxis, allergic versus nonallergic urticaria, MG, Arthus, serum sickness, contact dermatitis; contrast Hashimoto and Graves. At least 5 items require table plus novel case evidence. Timing alone is insufficient, type II is not always cytolysis. No CAR-T/transplant/treatment questions.')
]
SYSTEM='''Author exactly TEN original Science Olympiad 2027 Division B Regional exam items for one shared-figure cluster in a 90-question, 120-point, 50-minute paper. Follow the supplied exact official rules and regional boundary. Past papers establish format only, never scientific truth. The complete paper has 60 one-point questions and 30 two-point written explanations/calculations across respiratory/digestive/immune systems, 40 points each. Follow the supplied item_points_in_order exactly. For numeric items the answer string must contain ONLY a finite number, e.g. "7.2", without units or percent signs; put the required units in the student-visible stem. This is a deliberately substantial mixed paper, not calibrated against student outcomes. Use original scenarios and the actual supplied NEW exam data; do not reuse course worked examples or training values. No questions about state-only diseases, detailed respiratory rhythm control, treatments/preventions, liver Kupffer cells, grafts or immunotherapy. The State & National heading in each system controls all subsequent subitems until the next system; in particular treatment/prevention is advanced even for regional disorders.
Use the exact required count of one-point questions; remaining questions are two-point short_answer. One-point types may be single_choice (four plausible choices with one best answer) or numeric (answer-only, explicitly requested units/tolerance). Two-point short_answer must contain two independently scorable one-point criteria. Request all claimed components explicitly. For calculations: criterion 1 explicitly awards correct setup/substitution despite later arithmetic error; criterion 2 awards correct result with requested/equivalent units. A bare numeric result earns only result credit. For explanations require distinct causal/evidence elements, not two synonyms or credit merely for restating the prompt. Accept scientific equivalents; no exact-keyword gating. Provide a full exemplary answer satisfying both criteria. Only stems, choices and actual figure pixels are student-visible; figure_data, answers, citations and grading context are private. Reference any contextual facts required for a novel case in its stem, not private metadata. Synthetic records are not patient data or diagnostic standards. Never imply one measurement establishes a clinical diagnosis. Schematic anatomy is not a histology micrograph. Linked subparts may build on a concept, but must not print another item's exact requested answer. At least five questions genuinely require interpreting the figure; attaching an irrelevant figure does not count. Avoid trivial copy-the-label items and gratuitous specialist detail beyond rules. Include intermediate application and harder unfamiliar transfer, with a minority of foundational checks. All citations must use the supplied primary_sources URLs. Do not copy source passages. Return JSON {items:[{stem,question_type,choices:[str],correct_index:int|null,answer:str,explanation:str,points:int,rubric_criteria:[str],tolerance:number|null,science_source:str,tier:"easy"|"medium"|"hard",data_interpretation:bool,coverage:[str]}],coverage:[str],limitations:[str]}. Keep criteria empty for one-point items. Return exactly ten items, not a whole paper.'''

def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def main():
 p=argparse.ArgumentParser();p.add_argument('--only');p.add_argument('--assemble-only',action='store_true');a=p.parse_args()
 for k in ['OPENAI_API_KEY','OPENAI_COMPATIBLE_BASE_URL','OPENAI_MODEL']:
  v=dotenv_values(ROOT/'.env').get(k)
  if v:os.environ[k]=v
 from app.core.config import get_settings
 get_settings.cache_clear();provider=OpenAICompatibleProvider()
 parts=FOLDER/'exam-drafts';parts.mkdir(parents=True,exist_ok=True)
 from scripts.build_anatomy_course import CACHE
 index=json.load(open(CACHE/'index.json'));rules=(ROOT/'docs/season_2027/manual_scope/anatomy-and-physiology.md').read_text()
 def run(v,c):
  kind,lesson,title,singles,target=c;name=f'{v}-{kind}';l=json.load(open(FOLDER/'lesson-drafts'/(lesson+'.json')))['draft']
  refs=[]
  for citation in l['citations']:
   u=citation['url'];r=index[u];assert r['usable'];refs.append({'url':u,'title':r['title'],'text':(CACHE/r['text_file']).read_text()[:26000]})
  payload={'rules':rules,'paper_variant':v,'cluster':title,'one_point_count':singles,'two_point_count':10-singles,'item_points_in_order':[1]*singles+[2]*(10-singles),'required_coverage':target,'figure_data_private':datasets(v+1)[kind],'primary_sources':refs,'training_draft_for_avoidance_only':l}
  sha=digest([SYSTEM,payload]);path=parts/(name+'.json')
  if path.exists()and json.load(open(path)).get('input_sha256')==sha:return name
  (parts/(sha+'-input.json')).write_text(json.dumps(payload,indent=1)+'\n')
  correction=None;r={}
  for attempt in range(3):
   try:
    request=payload if not correction else {**payload,'rejected_draft':r,'required_correction':correction}
    r=provider.generate_json(SYSTEM,json.dumps(request,ensure_ascii=False)).payload
    (parts/(name+'-'+sha+'-raw-'+str(time.time_ns())+'.json')).write_text(json.dumps(r,indent=1)+'\n')
    assert len(r['items'])==10,'Exactly ten items required'
    assert sum(i['points']==1 for i in r['items'])==singles,'One-point item count incorrect'
    for i in r['items']:
     assert i['science_source']in {c['url']for c in refs},'Unverified scientific citation: '+i['science_source']
     if i['points']==2:assert i['question_type']=='short_answer'and len(i['rubric_criteria'])==2,'Two independent written criteria required'
     else:
      assert i['points']==1 and i['question_type']in ['single_choice','numeric'],'Invalid one-point question'
      if i['question_type']=='single_choice':assert len(set(i['choices']))==4 and 0<=i['correct_index']<4,'Four choices and valid key required'
      else:float(i['answer']);assert i['tolerance']is not None,'Numeric tolerance required'
    assert sum(i['data_interpretation']for i in r['items'])>=5,'At least five actual figure questions required'
    path.write_text(json.dumps({'input_sha256':sha,'draft':r},indent=2)+'\n');return name
   except Exception as exc:
    if attempt==2:raise
    correction=str(exc);time.sleep(2)
 with ThreadPoolExecutor(max_workers=3)as pool:
  fs={pool.submit(run,v,c):(v,c[0])for v in [1,2]for c in CLUSTERS if not a.assemble_only and(not a.only or a.only in f'{v}-{c[0]}')}
  for f in as_completed(fs):
   try:print(json.dumps({'completed':f.result()}),flush=True)
   except Exception as exc:print(json.dumps({'cluster':fs[f],'error':str(exc)}),flush=True)
 if a.only:return
 tests=[]
 for v in[1,2]:
  tid=f'ap-2027-regional-evidence-{v}';items=[];scenarios=[]
  for number,(kind,lesson,title,singles,target)in enumerate(CLUSTERS,1):
   draft=json.load(open(parts/f'{v}-{kind}.json'))['draft'];fig=asset(kind,v+1);inline={**fig,'content_type':'image/png','url':'data:image/png;base64,'+base64.b64encode((ROOT/fig['file']).read_bytes()).decode()};positions=[]
   for local,i in enumerate(draft['items']):
    i=copy.deepcopy(i);pos=len(items)+1;positions.append(pos);choices=i.get('choices')or[]
    item_inline=inline
    if i.get('micrograph_key'):
     from app.services.anatomy_content import micrograph
     photo=micrograph(i['micrograph_key'])
     item_inline={**photo,'url':'data:image/jpeg;base64,'+base64.b64encode((ROOT/photo['file']).read_bytes()).decode()}
    for field in ['stem','answer','explanation']:
     i[field]=i[field].replace('Figure 1',f'Figure {number}').replace('figure 1',f'figure {number}')
    i['rubric_criteria']=[c.replace('Figure 1',f'Figure {number}').replace('figure 1',f'figure {number}')for c in i['rubric_criteria']]
    i['science_sources']=list(dict.fromkeys([i['science_source'],*i.get('science_sources',[])]))
    if i['question_type']=='single_choice':
     answer=choices[i['correct_index']];random.Random(tid+'-'+str(pos)).shuffle(choices);i['correct_index']=choices.index(answer);i['answer']=answer
    i.update(position=pos,choices=choices,accepted=[i['answer']]if i['question_type']=='short_answer'else[],rubric='One point for each independently satisfied criterion. Accept equivalent scientific language and methods. '+' '.join(i['rubric_criteria']),grading_context={'figure_data':datasets(v+1)[kind],'reference_source':i['science_source'],'reference_sources':i['science_sources'],'criteria':i['rubric_criteria']},assets=[item_inline]if i['data_interpretation']else[],scenario=tid+'-'+kind,section=title,topic='ap_'+lesson.replace('-','_'),kind=kind,ask='evidence'if i['data_interpretation']else'concept',key_value=i['answer'],tiebreaker=pos in[30,60,90],estimated_seconds=20 if i['points']==1 else 60,spec={'original':True,'variant':v,'coverage':i['coverage'],'level':'regional'})
    items.append(i)
   scenarios.append({'scenario':tid+'-'+kind,'kind':kind,'data':datasets(v+1)[kind],'figure_no':number,'figure':fig,'items':positions})
  assert len(items)==90 and sum(i['points']for i in items)==120
  tests.append({'test_id':tid,'title':f'Anatomy & Physiology B 2027: Regional Evidence Paper {v}','duration_minutes':50,'strict_timer':True,'level':'regional','individual_blind_topics':['ap_resp_transport','ap_immune_disorders','ap_resp_structure'] if v==2 else ['ap_immune_organization'],'instructions':'50 minutes; team of up to two. One double-sided 8.5 × 11-inch reference sheet and two Class II calculators. 90 questions, 120 points, with 40 points per system. Questions 30, 60 and 90 are preselected tiebreakers in that order. Show requested setup, evidence and reasoning for written partial credit. Numeric-only fields score the final answer in requested units. Original diagrams and synthetic records are educational evidence, not diagnostic standards. Timer continues while away; answers lock at the server deadline.','replaces_exam_id':273 if v==1 else 274,'items':items,'scenarios':scenarios,'profile':{'items':90,'total_points':120,'systems':3,'points_per_system':40,'one_point_items':60,'two_point_written_items':30,'data_interpretation_questions':sum(i['data_interpretation']for i in items),'format_basis':'Inspected Division B ATX 2025 and Rickards 2026 covers and actual figure pages: mixed brief objective/identification items and multi-part written explanations. Prior rotations inform format only. Editorial 90-item target is not an official minimum or empirical difficulty calibration.'},'timing_target':{'estimated_work_seconds':sum(i['estimated_seconds']for i in items),'student_calibrated':False},'human_sme_approved':False})
 (FOLDER/'exams.json').write_text(json.dumps({'meta':{'generator_version':'anatomy-regional-2027-v1','method_credit':True,'subject':'Anatomy & Physiology B','rules_path':'docs/season_2027/manual_scope/anatomy-and-physiology.md'},'tests':tests},indent=1)+'\n')
 print(json.dumps({'papers':len(tests),'questions':[len(t['items'])for t in tests]}),flush=True)

if __name__=='__main__':main()
