"""Author two balanced, original Regional papers as unpublished reviewed drafts."""
import argparse,hashlib,io,json,os,time
from concurrent.futures import ThreadPoolExecutor,as_completed
from dotenv import dotenv_values
from PIL import Image
from app.services.disease_content import ROOT,FOLDER,datasets,asset
from app.services.model_provider import OpenAICompatibleProvider
from scripts.build_disease_course import CACHE,GROUPS as LESSONS,digest
from scripts.repair_disease_course import EXTRA
GROUPS=[
 ('background','Background & Surveillance',['foundations','natural-history','surveillance-process','surveillance-quality'],['surveillance'], 'Clinical/population approach, history as use of evidence (not date trivia), roles and health problem-solving, natural history/spectrum; infectious classes and noninfectious injury/exposure in broad terms, basic glossary. Surveillance purpose, five-step PublicHealth101 process, collection/analysis/interpretation/dissemination/link to action; planning/evaluation alongside it. Active/passive/sentinel/syndromic overlap, sensitivity/PPV from fully specified unique records, timeliness/representativeness/flexibility/stability and appropriate tradeoffs. Changing participation and ascertainment do not automatically imply incidence change. No pathogen-disease matching or memorized symptoms/incubation.'),
 ('investigation','Outbreak Investigation',['study-design','outbreak','curves','cohort','case-control','molecular','causality'],['line_list','curve','cohort','case_control','molecular'], 'Hypothetical case reasoning; choose/compare experimental, cohort, case-control, cross-sectional, ecological designs from selection and units. Iterative outbreak steps; case definition using person/place/time/clinical/lab conditions, independent of suspected exposure; apply line list and update hypothesis. Actual onset curve, supplied incubation-window data if needed; point/common/propagated qualified inference. Attack rates/RR/OR with complete labeled denominators and no automatic causal claims. Agent-host-environment and transmission chain. Interpret actual PFGE-like patterns, symmetric SNP matrix and an explicit tiny SNP coordinate map printed in a stem; PulseNet/WGS vs historicalPFGE. BradfordHill viewpoints, Koch and Evans limits/comparison, simple DAG and necessary/sufficient component causal pathways supplied in prose, GRADE certainty vs recommendation. Do NOT assess detailed study bias/confounding, herd thresholds or vaccine effectiveness; they are State/Nationals. Avoid specialist trivia or mechanistic pathogen recall.'),
 ('patterns','Patterns, Control & Prevention',['frequency','descriptive','prevention'],['frequency','map','cluster'], 'Interpret actual counts/graphs/tables/maps with denominators and periods; compute ratio, proportion, incidence proportion, person-time incidence rate, point prevalence, crude/cause-specific mortality, case fatality using a separately stated followed case cohort. At-risk vs total population, person-time, units/scaling/rounding. Trend interpretation and data needed to distinguish changing incidence from duration/reporting; no end-period prevalence without recovery/death records. Read a self-contained subdivided table and one explicit time-series beyond the case map. Primary/secondary/tertiary prevention in infectious and noninfectious injury/toxicity scenarios; control reservoir, exit, transmission, entry, host with supplied mechanism; isolation vs quarantine concept (no medical/legal advice). Choose justified immediate control before certainty, evaluate stable-definition rates and communicate limitations. Do not require memorized disease-pathogen associations, symptoms/incubation/infectiousdose, detailed bias/confounding, vaccines or herd thresholds. Diverse transfer problems, not repeated formula substitutions.')
]
SYSTEM='''Return ONLY the requested domain section of an original 2027 Science Olympiad Division B REGIONAL Disease Detectives paper. Exact official manual controls. Each of the three domains has25items/30points:20one-point objective/numeric and5two-point concise written. Complete paper75items/90points/strict50min. Paper structure informed by actual BullSO2026 B cover and response pages (76MC,20matching terms,54writtenpoints), not its incorrect keys or out-of-scope questions. Use substantial application/data reasoning, no empirical calibration or expert endorsement.
Return JSON {items:[{stem:str,question_type:"single_choice"|"numeric"|"short_answer",choices:[str],correct_index:int|null,answer:str,explanation:str,points:int,rubric_criteria:[str],tolerance:number|null,science_source:str,science_sources:[str],tier:"easy"|"medium"|"hard",data_interpretation:bool,figures:[str],teaching_topic:str,coverage:[str]}],coverage:[str],limitations:[str]}.
EXACT25items in supplied points order, with no headings as items. All invented case data clearly synthetic/hypothetical, including lab models, and all required facts supplied. Numeric key one finite number; specify units and precision in stem, tolerance half last requested digit. MC exactly4distinct choices and1best; answer exact chosen text; unit-equivalent correct distractors forbidden. Written exactly2independent one-point criteria, concise full exemplar, explicit prompt requesting both components. Calculation asks setup+result; bare result earns only result credit; correct method with arithmetic error keeps method credit. Equivalent scientifically valid alternatives accepted, not keywords alone. No paragraph walls or repeated model-answer conclusions. Every statement sourced in supplied primary scientific text; hypothetical numerical records need consistent arithmetic, not an invented clinical citation. Do not claim genuine lab photographs: stimuli are synthetic diagrams. At most2easy recall items/domain; at least12tasks/domain use unfamiliar explicit data/evidence. At least5tasks/domain genuinely need attached figures, but do not repeat identical inference/calculation. A figure is required only when explicitly listed; otherwise put all needed facts/tables in the stem. Private data are not student-visible. No borrowing training counts/questions or revealing an earlier answer later. Each item matches one supplied lesson topic.
Use ONLY current Regional content. State/Nationals detailed bias/confounding, herd immunity and vaccine-efficacy/effectiveness are excluded. Provide any required clinical/incubation facts; no pathogen-disease matching. Basic causal limits and design advantages/disadvantages remain Regional. Keep a broad, basic event level with rigorous evidence interpretation, not specialist trivia. Shared case follow-ups must make distinct inferences. Written tasks accept text tables/ASCII/explicit counted records; do not claim the app can grade a drawing.'''

CHUNKS={
 'background':[(5,1,['foundations'],[], 'Clinical/population question, historical evidence, core roles and qualified baseline comparisons.'),
 (5,1,['natural-history'],[], 'Natural history/spectrum, broad infectious/noninfectious impact and fully supplied transmission-chain scenarios.'),
 (5,1,['surveillance-process'],['surveillance'],'Five-step process, purpose/planning/evaluation, changing participation; at least2distinct chart interpretations.'),
 (5,1,['surveillance-quality'],[], 'Compare active/passive/sentinel/syndromic systems using distinct case scenarios and attributes.'),
 (5,1,['surveillance-quality'],['surveillance'],'Unique true-case/report counts for sensitivity/PPV, timeliness/stability/representativeness; avoid repeating chunk3 calculations.')],
 'investigation':[(4,1,['study-design'],[], 'Select experimental/cohort/case-control/cross-sectional/ecological designs from explicit selection and unit; compare advantages/limits.'),
 (4,1,['outbreak'],['line_list'],'Apply fully defined cases to line list; iteration, exclusion of suspected exposure from case definition, revise hypothesis.'),
 (4,0,['curves','natural-history'],['curve'],'Read onset pattern, calculate supplied incubation exposure interval, agent-host-environment/chain using stipulated facts.'),
 (5,1,['cohort','case-control'],['cohort','case_control'],'Derive attack rates/RR and OR, select denominator, interpret association not cause; distinct tasks and method/result written credit.'),
 (4,1,['molecular'],['molecular'],'PFGE/WGS SNP comparison, PulseNet, explicit supplied genomic coordinate change map in one stem; similarity not proof of source or transmission.'),
 (4,1,['causality'],[], 'Bradford Hill temporal/non-checklist logic; compare Koch and Evans; simple fully described DAG and sufficient-component causal pathways; GRADE certainty versus recommendation.')],
 'patterns':[(5,1,['frequency'],['frequency'],'Incidence proportion/person-time rate, prevalence and time/denominator distinctions, unrounded intermediates.'),
 (5,1,['frequency'],[], 'Different new synthetic closed-cohort records: crude/cause-specific mortality with stipulated denominators, case fatality with followed case cohort; ratios/proportions.'),
 (5,1,['descriptive'],['map'],'District per-capita comparisons, explicit subdivided table and time-series values/axis interpretation; not mere raw counts.'),
 (5,1,['prevention'],[], 'Primary/secondary/tertiary prevention across distinct infectious/noninfectious scenarios; isolation/quarantine concepts; mechanism-specific control.'),
 (5,1,['prevention','descriptive'],[], 'Evaluate control with supplied stable-definition denominators and chart time-series, communicate uncertainty and propose justified next evidence.')]
}

def source_excerpt(url,record):
 import re
 text=(CACHE/record['text_file']).read_text()
 if 'igaciencia.org'in url:
  m=re.search(r'TABLE\s*13',text);at=m.start()if m else max(0,len(text)-20000)
  return text[:4500]+'\n'+text[max(0,at-700):at+8500]
 return text[:18000]

def main():
 p=argparse.ArgumentParser();p.add_argument('--only');a=p.parse_args()
 for k in ['OPENAI_API_KEY','OPENAI_COMPATIBLE_BASE_URL','OPENAI_MODEL']:
  v=dotenv_values(ROOT/'.env').get(k)
  if v:os.environ[k]=v
 from app.core.config import get_settings
 get_settings.cache_clear();provider=OpenAICompatibleProvider();index=json.load(open(CACHE/'index.json'));rules=(ROOT/'docs/season_2027/manual_scope/disease-detectives.md').read_text();parts=FOLDER/'exam-drafts';parts.mkdir(exist_ok=True)
 system=('The science_source field is exactly one full URL copied verbatim from primary_sources, NEVER a title. science_sources is a list of exact full URLs copied verbatim from primary_sources, not invented or shortened paths. Write ONLY the requested cluster of4or5items, not the full domain or paper. The cluster_count and points order below are exact. Give each object a local_position1through cluster_count. '+SYSTEM).replace('EXACT25items in supplied points order','EXACT cluster_count items in supplied points order')
 def run(v,g,n,c):
  domain,title,_,_,scope=g;count,written,slugs,kinds,focus=c;name=f'{v}-{domain}-cluster{n}';photos=[]
  drafts=[json.load(open(FOLDER/'lesson-drafts'/f'{slug}.json'))['draft']for slug in slugs]
  urls=list(dict.fromkeys(u['url']for d in drafts for u in d['citations']))
  if domain=='investigation'and slugs==['causality']:
   urls=list(dict.fromkeys([*[u for u in index if index[u].get('usable')and any(k in u for k in ['igaciencia.org','PMC8206235/fullTextXML','gradepro.org'])],*urls]))
  refs=[{'url':u,'title':index[u]['title'],'text':source_excerpt(u,index[u])}for u in urls if index.get(u,{}).get('usable')][:5]
  assert refs,name
  for kind in kinds:
   fig=asset(kind,v+1,private=True);im=Image.open(ROOT/fig['file']).convert('RGB');im.thumbnail((1500,1500));buf=io.BytesIO();im.save(buf,format='JPEG',quality=94);photos.append(buf.getvalue())
  points=[1]*(count-written)+[2]*written
  payload={'rules':rules,'paper':v,'domain':domain,'cluster_number':n,'cluster_count':count,'required_cluster_focus':focus,'domain_context_only':scope,'item_points_in_order':points,'figure_order':kinds,'private_figure_records':{k:datasets(v+1)[k]for k in kinds},'primary_sources':refs,'teaching_topics':['disease_'+s.replace('-','_')for s in slugs],'training_for_avoidance_only':drafts,'limits':'Only this cluster; do not teach or assess all other domain topics here. At most1easy recall task, remaining application/analysis. At least2data/evidence tasks using new supplied cases. Figure use only when required; do not force a chart onto unrelated prose.'}
  sha=digest([system,payload]);path=parts/(name+'.json')
  if path.exists()and json.load(open(path)).get('input_sha256')==sha:return name
  (parts/(sha+'-input.json')).write_text(json.dumps(payload,indent=1)+'\n');draft={};error=None
  for attempt in range(4):
   try:
    draft=provider.generate_json_vision(system,json.dumps(payload if error is None else {**payload,'rejected_draft':draft,'required_repair':error},ensure_ascii=False),photos,mime='image/jpeg',timeout=180).payload;(parts/(name+'-raw-'+str(time.time_ns())+'.json')).write_text(json.dumps(draft,indent=2)+'\n')
    assert len(draft['items'])==count,f'Exactly{count}items required, returned{len(draft["items"])}. One object per local_position.'
    assert [i['points']for i in draft['items']]==points,f'Exact points order{points}'
    for i in draft['items']:
     assert i['science_source']in{r['url']for r in refs},f'science_source must be exact URL, not title. Got {i["science_source"]!r}. Allowed URLs: {[r["url"]for r in refs]}'
     assert all(u in{r['url']for r in refs}for u in i['science_sources']),f'science_sources must use only these exact URLs: {[r["url"]for r in refs]}; got {i["science_sources"]}'
     assert i['teaching_topic']in payload['teaching_topics'],'Use supplied teaching topic'
     assert set(i['figures'])<=set(kinds),'Only supplied figure kinds'
     if i['points']==2:assert i['question_type']=='short_answer'and len(i['rubric_criteria'])==2,'Written needs2independent criteria'
     if i['question_type']=='single_choice':assert len(set(i['choices']))==4 and i['answer']==i['choices'][i['correct_index']],'MC needs4choices and exact key text'
     elif i['question_type']=='numeric':float(i['answer']);assert i['tolerance']is not None,'Numeric needs tolerance'
     else:assert i['question_type']=='short_answer'and i['points']==2,'Unsupported response type'
    if path.exists():(parts/(name+'-before-'+str(time.time_ns())+'.json')).write_bytes(path.read_bytes())
    path.write_text(json.dumps({'input_sha256':sha,'draft':draft},indent=2)+'\n');return name
   except Exception as exc:
    if attempt==3:raise
    error=type(exc).__name__+': '+str(exc);time.sleep(2)
 with ThreadPoolExecutor(max_workers=3)as pool:
  fs={pool.submit(run,v,g,n,c):(v,g[0],n)for v in[1,2]for g in GROUPS for n,c in enumerate(CHUNKS[g[0]],1)if not a.only or a.only in f'{v}-{g[0]}-cluster{n}'}
  for f in as_completed(fs):
   try:print(json.dumps({'completed':f.result()}),flush=True)
   except Exception as exc:print(json.dumps({'cluster':fs[f],'error':type(exc).__name__+': '+str(exc)}),flush=True)
 for v in[1,2]:
  for g in GROUPS:
   paths=[parts/f'{v}-{g[0]}-cluster{n}.json'for n in range(1,len(CHUNKS[g[0]])+1)]
   if not all(p.exists()for p in paths):continue
   records=[json.load(open(p))for p in paths];combined={'items':[i for r in records for i in r['draft']['items']],'coverage':[c for r in records for c in r['draft'].get('coverage',[])],'limitations':[c for r in records for c in r['draft'].get('limitations',[])]}
   assert len(combined['items'])==25 and sum(i['points']for i in combined['items'])==30
   target=parts/f'{v}-{g[0]}.json'
   if target.exists():(parts/f'{v}-{g[0]}-superseded-{time.time_ns()}.json').write_bytes(target.read_bytes())
   target.write_text(json.dumps({'input_sha256':digest([r['input_sha256']for r in records]),'draft':combined},indent=2)+'\n')
if __name__=='__main__':main()
