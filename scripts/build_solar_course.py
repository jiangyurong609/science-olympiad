"""Author a condensed exact-scope Solar System course. No database writes or publication."""
import argparse,hashlib,json,math,os,random,time
from concurrent.futures import ThreadPoolExecutor,as_completed
from dotenv import dotenv_values
from app.services.solar_content import ROOT,FOLDER,asset,datasets
from app.services.model_provider import OpenAICompatibleProvider
from scripts.build_heredity_course import digest
CACHE=ROOT/'data/review/academic-expansion-2027/scientific-sources'
N='https://science.nasa.gov/';M=N+'mission/';A='https://openstax.org/books/astronomy-2e/pages/';P='https://openstax.org/books/university-physics-volume-1/pages/';C='https://openstax.org/books/chemistry-2e/pages/';B='https://openstax.org/books/biology-2e/pages/'
SOURCES={
 'habitability':[N+'astrobiology/',N+'exoplanets/habitable-zone/',N+'saturn/moons/enceladus/'],
 'radiation':[A+'5-2-the-electromagnetic-spectrum',N+'exoplanets/habitable-zone/',N+'earth/earth-observatory/climate-and-earths-energy-budget/'],
 'atmospheres':[A+'3-3-newtons-universal-law-of-gravitation',P+'13-3-gravitational-potential-energy-and-total-energy',C+'9-2-relating-pressure-volume-amount-and-temperature-the-ideal-gas-law',M+'maven/',A+'10-3-the-massive-atmosphere-of-venus'],
 'orbits-tides':[A+'3-1-the-laws-of-planetary-motion',A+'3-3-newtons-universal-law-of-gravitation',P+'13-3-gravitational-potential-energy-and-total-energy',P+'13-4-satellite-orbits-and-energy',P+'13-6-tidal-forces'],
 'chemistry-life':[C+'12-5-collision-theory',C+'13-1-chemical-equilibria',C+'11-4-colligative-properties',B+'3-2-carbohydrates',B+'3-3-lipids',B+'3-4-proteins',B+'3-5-nucleic-acids',B+'22-3-prokaryotic-metabolism','https://www.usgs.gov/centers/whcmsc/science/gas-hydrates-primer',N+'biological-physical/investigations/cell-science-04/','https://ntrs.nasa.gov/api/citations/20205008330/downloads/POIWG_CS-04_Final_2020.10.06.pdf','https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:11539186%20AND%20SRC:MED&format=json&resultType=core'],
 'venus':[N+'venus/',A+'10-3-the-massive-atmosphere-of-venus',M+'davinci/',M+'veritas/'],
 'mars':[N+'mars/facts/',A+'10-4-the-geology-of-mars',A+'10-5-water-and-life-on-mars',M+'maven/',M+'mars-2020-perseverance/'],
 'jovian-oceans':[N+'solar-system/moons/europa/',N+'jupiter/moons/ganymede/',M+'galileo/galileo-science/',M+'europa-clipper/','https://www.esa.int/media/juice-s-instruments'],
 'saturn-habitats':[N+'saturn/moons/enceladus/',N+'saturn/moons/titan/facts/',M+'dragonfly/','https://www.nasa.gov/solar-system/nasa-cassini-data-reveals-building-block-for-life-in-enceladus-ocean/'],
 'small-bodies':[N+'dwarf-planets/makemake/',N+'solar-system/asteroids/101955-bennu/',N+'solar-system/comets/67p-churyumov-gerasimenko/','https://www.nasa.gov/news-release/nasas-asteroid-bennu-sample-reveals-mix-of-lifes-ingredients/','https://www.esa.int/missions/about-us/directorates/science/rosetta/rosetta'],
 'exoplanets':[N+'exoplanets/how-we-find-and-characterize/',N+'exoplanets/habitable-zone/',A+'5-6-the-doppler-effect',N+'blogs/webb/2024/06/05/reconnaissance-of-potentially-habitable-worlds-with-nasas-webb/','https://www.nasa.gov/news-release/nasas-kepler-mission-discovers-bigger-older-cousin-to-earth/'],
 'inner-missions':[M+s+'/'for s in ['venus-express','davinci','veritas','mars-2020-perseverance','mars-reconnaissance-orbiter','maven']],
 'ocean-missions':[M+s+'/'for s in ['galileo','europa-clipper','juice','cassini','dragonfly']]+['https://www.esa.int/media/juice-s-instruments'],
 'samples-telescopes':[M+s+'/'for s in ['osiris-rex','kepler','webb','roman-space-telescope']]+['https://www.esa.int/nb/articles/about-us/directorates/science/rosetta/rosetta-factsheet',A+'5-3-spectroscopy-in-astronomy',N+'mission/roman-space-telescope/introducing-the-roman-space-telescope/',N+'mission/roman-space-telescope/coronagraph-systems/'],
}
SOURCES['atmospheres'] += ['https://openstax.org/books/chemistry-2e/pages/9-5-the-kinetic-molecular-theory']
SOURCES['exoplanets'] += ['https://www.eso.org/public/news/eso1712/','https://www.nasa.gov/news-release/nasa-telescope-reveals-largest-batch-of-earth-size-habitable-zone-planets-around-single-star/']
FIGURES={'radiation':['energy'],'orbits-tides':['tides'],'exoplanets':['transit','rv','lensing','imaging'],'samples-telescopes':['spectra']}

def study_time(draft,slug):
 text=[draft['summary'],draft['worked_example']['prompt'],*draft['worked_example']['steps'],draft['transfer']['prompt'],*draft['transfer']['criteria']]
 for c in draft['cards']:text.extend([c['title'],c['body']])
 for c in draft['checks']:text.extend([c['question'],*c['choices'],c['explanation']])
 words=sum(len(s.split())for s in text)
 if slug=='chemistry-life':work,transfer,check=360,420,90
 elif slug in ['radiation','atmospheres','orbits-tides','exoplanets']:work,transfer,check=300,360,90
 elif slug in ['inner-missions','ocean-missions','samples-telescopes']:work,transfer,check=240,300,90
 else:work,transfer,check=240,300,60
 reading=math.ceil(words/160*60);minutes=5*math.ceil((reading+work+transfer+3*check)/300)
 return minutes,{'basis':'Editorial design estimate, not empirical student timing. Optional focused reading excluded.','visible_words':words,'reading_words_per_minute':160,'reading_seconds':reading,'worked_reasoning_seconds':work,'transfer_reasoning_seconds':transfer,'seconds_per_checkpoint':check,'rounding':'Up to next5minutes'}
SYSTEM='''Write one condensed, useful Science Olympiad Solar System Division B 2027 lesson. The exact official rules and supplied scientific text control scope. Teach mechanisms, assumptions, uncertainty and practical interpretation, with concise prose rather than encyclopedia trivia. Return JSON {summary:str,estimated_minutes:int,cards:[{title:str,body:str}],worked_example:{prompt:str,steps:[str]},reading:[{url:str,what_to_read:str,what_to_extract:str}],transfer:{prompt:str,criteria:[str]},checks:[{question:str,choices:[str],correct_index:int,explanation:str,image_kinds:[str]}],citations:[{url:str,title:str}],scope_coverage:[str],limitations:[str]}. Exactly three independently answerable single-best-answer checks, each four distinct plausible options, mechanism/data reasoning rather than name/date trivia. Four to six concise cards must teach every required topic for this lesson, linking each named mission to a supported science objective, instrument class and practical tradeoff where relevant. One fully worked unfamiliar task, plus a different transfer prompt with complete self-check reasoning. These written tasks are not app-scored or saved; only the three MC checks are scored. Target 500–800 words and20–35minutes including practice, with a12–22word summary. ALL calculations must be feasible without a calculator: simple ratios, integer powers, exact fractional/radical forms, estimation, dimensional reasoning or qualitative graphs. State equations, fixed quantities, units, assumptions and precision when needed; temperatures in physical equations use kelvin. No advanced numerical exponent/logarithm evaluation. Put all necessary data in each question or its actual supplied figure; never reference a missing picture. A check may set image_kinds only to supplied figure_data keys. Otherwise restate its data in readable text. Model charts are explicitly synthetic, not real measurements or laboratory spectra. Do not invent mission instrument specifications, measured quantities, resolved Makemake surface images or atmospheric/life discoveries. Do not teach transient launch forecasts/statuses or claim that a2024report establishes the current atmosphere status of a system; date evidence and qualify models. Detailed factual tasks may concern only the nine listed Solar System objects and three listed extrasolar systems and the sixteen permitted missions. General hypothetical math scenarios and provided reference units are legitimate; do not demand encyclopedic facts about unlisted worlds. More weight goes to Solar System objects than extrasolar worlds. Habitability, organic compounds, water or atmospheric hints are not proof of life. Cite only supplied substantive source URLs; specify1–2optional focused readings, not a homework wall. Paraphrase sources. Report unsupported coverage rather than inventing it. No human-expert approval or empirical difficulty calibration claims.'''

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--only');parser.add_argument('--assemble-only',action='store_true');parser.add_argument('--draft-only',action='store_true');a=parser.parse_args()
 FOLDER.mkdir(exist_ok=True,parents=True);parts=FOLDER/'lesson-drafts';parts.mkdir(exist_ok=True)
 outline=json.load(open(FOLDER/'course-outline.json'));prior=json.load(open(ROOT/'output/academic-expansion-2026-11-29/solar-system/before.json'));old={l['slug']:l for l in prior['lessons']};rules=(ROOT/outline['rules']).read_text();index=json.load(open(CACHE/'index.json'))
 assert set(SOURCES)=={l['slug']for l in outline['lessons']}
 for k in ['OPENAI_API_KEY','OPENAI_COMPATIBLE_BASE_URL','OPENAI_MODEL']:
  value=dotenv_values(ROOT/'.env').get(k)
  if value:os.environ[k]=value
 from app.core.config import get_settings
 get_settings.cache_clear();provider=OpenAICompatibleProvider()
 def run(lesson):
  slug=lesson['slug'];refs=[]
  for url in SOURCES[slug]:
   r=index[url];assert r.get('usable')and r['status']==200,('Missing substantive source',slug,url)
   refs.append({'url':url,'title':r['title'],'text':(CACHE/r['text_file']).read_text()[:18000]})
  payload={'official_rules':rules,'lesson':lesson,'primary_sources':refs,'figure_data':{k:datasets()[k]for k in FIGURES.get(slug,[])},'old_lessons_repair_context':[old[s]for s in lesson['prior']],'source_cautions':json.load(open(FOLDER/'source-cautions.json'))};sha=digest([SYSTEM,payload]);path=parts/(slug+'.json')
  if path.exists()and json.load(open(path)).get('input_sha256')==sha:return slug
  if path.exists():(parts/(slug+'-superseded-'+str(time.time_ns())+'.json')).write_bytes(path.read_bytes())
  (parts/(sha+'-input.json')).write_text(json.dumps(payload,indent=1)+'\n');draft={};error=None
  for attempt in range(3):
   try:
    draft=provider.generate_json(SYSTEM,json.dumps(payload if not error else{**payload,'rejected_draft':draft,'repair_requirement':error},ensure_ascii=False)).payload
    (parts/(slug+'-raw-'+str(time.time_ns())+'.json')).write_text(json.dumps(draft,indent=1)+'\n')
    assert len(draft['checks'])==3 and 4<=len(draft['cards'])<=6 and 20<=draft['estimated_minutes']<=35
    assert all(len(c['choices'])==4 and len(set(c['choices']))==4 and isinstance(c['correct_index'],int)and 0<=c['correct_index']<4 and set(c.get('image_kinds',[]))<=set(FIGURES.get(slug,[]))for c in draft['checks'])
    assert draft['citations']and all(c['url']in SOURCES[slug]for c in draft['citations']+draft['reading'])
    path.write_text(json.dumps({'input_sha256':sha,'draft':draft},indent=2)+'\n');return slug
   except Exception as exc:
    error=str(exc)
    if attempt==2:raise
    time.sleep(2)
 if not a.assemble_only:
  with ThreadPoolExecutor(max_workers=3)as pool:
   jobs={pool.submit(run,l):l for l in outline['lessons']if not a.only or a.only in l['slug']}
   for job in as_completed(jobs):
    try:print(json.dumps({'completed':job.result()}),flush=True)
    except Exception as exc:print(json.dumps({'lesson':jobs[job]['slug'],'error':str(exc)}),flush=True)
 if a.draft_only or a.only:return
 photos=json.load(open(FOLDER/'photos.json'))if(FOLDER/'photos.json').exists()else{}
 lessons=[]
 for spec in outline['lessons']:
  slug=spec['slug'];d=json.load(open(parts/(slug+'.json')))['draft'];full='solar-core-2027-'+slug
  images=[asset(k)for k in FIGURES.get(slug,[])]+photos.get(slug,[])
  blocks=[{'type':'opening','heading':spec['title'],'body':d['summary']+' Three scored checks sample understanding. Written self-checks are not scored or saved.'},{'type':'property_cards','heading':'Understand the science','cards':d['cards']}]
  if images:blocks.append({'type':'image_gallery','heading':'Read the evidence','body':'Use each figure’s caption and source. Original model charts are explicitly synthetic; spacecraft images are observations or labeled reconstructions.','images':images})
  blocks +=[{'type':'worked_example','heading':'Work through an example',**d['worked_example']},{'type':'opening','heading':'Try unfamiliar evidence','body':d['transfer']['prompt']},{'type':'steps','heading':'Written self-check (not app-scored)','steps':[{'label':str(n+1),'detail':text}for n,text in enumerate(d['transfer']['criteria'])]}]
  for n,original in enumerate(d['checks']):
   c=dict(original);order=list(range(4));random.Random(full+str(n)).shuffle(order);c['choices']=[c['choices'][i]for i in order];c['correct_index']=order.index(c['correct_index']);own=[asset(k)for k in c.pop('image_kinds',[])]
   blocks.append({'type':'checkpoint','id':full+'-check-'+str(n+1),'heading':'Check your understanding',**c,**({'images':own}if own else{})})
  blocks.append({'type':'steps','heading':'Optional focused reading','steps':[{'label':r['what_to_read'],'detail':r['what_to_extract']+' Source: '+r['url']}for r in d['reading']]})
  citations=list(d['citations'])
  cited={c['url']for c in citations}
  citations += [{'url':url,'title':index[url]['title']}for url in SOURCES[slug]if url not in cited]
  support=[]
  for citation in citations:
   r=index[citation['url']];text=(CACHE/r['text_file']).read_text();support.append({'url':citation['url'],'title':r['title'],'source_sha256':r['sha256'],'text_file':r['text_file'],'text_sha256':hashlib.sha256(text.encode()).hexdigest(),'text_start':0,'text_end':min(18000,len(text))})
  minutes,time_basis=study_time(d,slug)
  lessons.append({'slug':full,'title':spec['title'],'summary':d['summary'],'estimated_minutes':minutes,'study_time_basis':time_basis,'source_lessons':spec['prior'],'blocks':blocks,'citations':citations,'scientific_source_support':support,'topic':'solar_'+slug.replace('-','_'),'level':'regional','scope_coverage':d['scope_coverage'],'author_limitations':d['limitations'],'review_context':spec['coverage'],'blind_review_protocol':'one_checkpoint_per_call','review_protocol_notes':'Exact2027Bhabitability scope. No calculators; use exact ratios/radicals, algebra and simple powers. Detailed factual tasks only for listed objects/systems and missions; general hypothetical math is permitted. No unqualified current exoplanet-atmosphere or launch-status claims from dated source text. No proof of life inferred from organics, water or habitability. Original charts are synthetic, not real spectra/observations. Source photos/reconstructions need accurate captions, readable proportions and source credit. Only MC checks are scored; written self-checks are unsaved/unscored.'})
 for lesson in lessons:
  if lesson['slug']=='solar-core-2027-ocean-missions':
   basis=lesson['study_time_basis'];total=basis['reading_seconds']+basis['worked_reasoning_seconds']+basis['transfer_reasoning_seconds']+3*basis['seconds_per_checkpoint']
   lesson['review_protocol_notes']+=f' Editorial timing rounds UP, not to nearest: {total}seconds/300 is greater than4 when total exceeds1200; ceiling(total/300)*5={lesson["estimated_minutes"]}minutes.'
 plan={'revision':'solar-condensed-2027-v1','event_slug':outline['event_slug'],'season':2027,'rules_path':outline['rules'],'lessons':lessons,'units':[{'slug':'solar-reasoning-2027','title':'Reason about habitable conditions','lessons':[l['slug']for l in lessons[:5]]},{'slug':'solar-worlds-2027','title':'Compare worlds from evidence','lessons':[l['slug']for l in lessons[5:11]]},{'slug':'solar-missions-2027','title':'Choose observations and instruments','lessons':[l['slug']for l in lessons[11:]]}],'reference_only':[s for s in old if s.startswith('video-')],'course_summary':'Fourteen focused lessons: explain habitable conditions, compare the listed worlds, and choose observations. Practice with calculator-free reasoning and evidence.','after':{'lessons':14,'checks':42,'estimated_minutes':sum(l['estimated_minutes']for l in lessons)},'assurance':'Unpublished drafts. Scientific, image, key, grading and user-experience checks required before release.'}
 (FOLDER/'course.json').write_text(json.dumps(plan,indent=1)+'\n');print(json.dumps(plan['after']),flush=True)
if __name__=='__main__':main()
