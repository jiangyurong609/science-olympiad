"""Author a condensed exact-scope marine/estuary Water Quality course. No database writes or publication."""
import argparse,hashlib,json,math,os,random,time
from concurrent.futures import ThreadPoolExecutor,as_completed
from dotenv import dotenv_values
from app.services.water_quality_content import ROOT,FOLDER,asset,datasets
from app.services.model_provider import OpenAICompatibleProvider
from scripts.build_heredity_course import digest
CACHE=ROOT/'data/review/academic-expansion-2027/scientific-sources'
O='https://oceanservice.noaa.gov/';E='https://www.epa.gov/';H='https://soinc.org/sites/default/files/uploaded_files/';B='https://openstax.org/books/biology-2e/pages/';F='https://www.fisheries.noaa.gov/species/'
HANDOUTS={
 'general':H+'2-27-WQ_HANDOUT-GENERAL.pdf',
 'estuary':H+'3-WQ_HANDOUT-P1-ESTUARY.pdf',
 'marine':H+'4-WQ_HANDOUT-P1-MARINE.pdf',
 'reef':H+'5-WQ_HANDOUT-P2-CORAL-REEF.pdf',
 'chemistry':H+'6-WQ_HANDOUT-P3-MARINE%20CHEM.pdf',
 'device':H+'7-WQ-HANDOUT-P4-SALINOMETER.pdf',
 'organisms':H+'13-REEF_INDICATOR_ORGANISMS.pdf',
}
MONITOR=O+'education/tutorial_estuaries/est10_monitor.html'
OXYGEN='https://www.usgs.gov/water-science-school/science/dissolved-oxygen-and-water'
BIO={k:B+v for k,v in {
 'algae':'23-3-groups-of-protists','sponge':'28-1-phylum-porifera',
 'coral':'28-2-phylum-cnidaria','mollusc':'28-4-superphylum-lophotrochozoa-molluscs-and-annelids',
 'arthropod':'28-6-superphylum-ecdysozoa-arthropods','echinoderm':'28-7-superphylum-deuterostomia','fish':'29-2-fishes'}.items()}
SOURCES={
 'estuary-pathways':[HANDOUTS['estuary'],O+'education/tutorial_estuaries/est01_whatis.html',O+'education/tutorial_estuaries/est05_circulation.html','https://www.usgs.gov/water-science-school/science/water-cycle'],
 'food-webs-nutrients':[HANDOUTS['marine'],HANDOUTS['general'],E+'nutrientpollution',OXYGEN],
 'pollution-management':[HANDOUTS['general'],HANDOUTS['estuary'],E+'pfas/pfas-explained',E+'nutrientpollution','https://marinedebris.noaa.gov/discover-marine-debris/garbage-patches'],
 'water-treatment':[HANDOUTS['general'],E+'ground-water-and-drinking-water/basic-information-about-your-drinking-water',E+'npdes/municipal-wastewater'],
 'salinity-oxygen':[HANDOUTS['chemistry'],OXYGEN,'https://www.epa.gov/sites/production/files/2015-09/documents/2009_03_13_estuaries_monitor_chap9.pdf'],
 'carbonate-chemistry':[HANDOUTS['chemistry'],O+'facts/acidification.html'],
 'monitoring-methods':[HANDOUTS['chemistry'],MONITOR,'https://coast.noaa.gov/data/estuaries/pdf/water-quality-parameters-information-sheet.pdf','https://archive.epa.gov/water/archive/web/html/vms52.html'],
 'monitoring-evidence':[MONITOR,HANDOUTS['chemistry'],'https://archive.epa.gov/water/archive/web/html/vms52.html'],
 'reef-health':[HANDOUTS['reef'],BIO['coral'],O+'education/tutorial_corals/coral02_zooxanthellae.html',O+'education/tutorial_corals/coral04_reefs.html',O+'education/tutorial_corals/coral10_disease.html'],
 'reef-grazers':[HANDOUTS['organisms'],BIO['algae'],BIO['echinoderm'],'https://animaldiversity.org/accounts/Diadema_antillarum/','https://www.floridamuseum.ufl.edu/discover-fish/species-profiles/stoplight-parrotfish/','https://fishesofaustralia.net.au/home/species/387'],
 'reef-fishes':[HANDOUTS['organisms'],BIO['fish'],'https://australian.museum/learn/animals/fishes/triangular-butterflyfish-chaetodon-baronessa/','https://fishesofaustralia.net.au/Home/species/4670','https://animaldiversity.org/accounts/Gymnothorax_funebris/','https://www.floridamuseum.ufl.edu/discover-fish/species-profiles/gray-snapper/','https://fishesofaustralia.net.au/Home/species/2440'],
 'regional-reef-fishes':[HANDOUTS['organisms'],BIO['fish'],'https://fishesofaustralia.net.au/home/species/4661','https://www.floridamuseum.ufl.edu/discover-fish/species-profiles/humphead-wrasse/',F+'nassau-grouper'],
 'reef-invertebrates':[HANDOUTS['organisms'],BIO['arthropod'],BIO['echinoderm'],BIO['mollusc'],F+'caribbean-spiny-lobster','https://sta.uwi.edu/fst/lifesciences/sites/default/files/lifesciences/documents/ogatt/Stenopus_hispidus%20-%20Red-banded%20Coral%20Shrimp.pdf','https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:28082215%20AND%20SRC:MED&format=json&resultType=core'],
 'reef-colonies-clams':[HANDOUTS['organisms'],BIO['coral'],BIO['sponge'],BIO['mollusc'],F+'fluted-giant-clam','https://sta.uwi.edu/fst/lifesciences/sites/default/files/lifesciences/documents/ogatt/Gorgonia_ventalina%20-%20Purple%20Sea%20Fan.pdf'],
 'reef-survey':[HANDOUTS['organisms'],HANDOUTS['reef'],F+'nassau-grouper'],
 'salinometer':[HANDOUTS['device']],
}
FIGURES={'estuary-pathways':['estuary'],'food-webs-nutrients':['enrichment'],'pollution-management':['monitoring'],'salinity-oxygen':['oxygen'],'carbonate-chemistry':['diel','carbonate'],'monitoring-evidence':['monitoring'],'reef-survey':['reef_survey'],'salinometer':['salinometer']}
SOURCES['water-treatment'] += ['https://www.cdc.gov/drinking-water/about/how-water-treatment-works.html']
SOURCES['water-treatment'] += ['https://www.epa.gov/sites/default/files/2015-09/documents/primer.pdf']
SOURCES['monitoring-methods'] += ['https://pubs.usgs.gov/circ/circ1225/html/concentration.html']
SOURCES['estuary-pathways'] += ['https://coast.noaa.gov/data/estuaries/pdf/nutrients-in-an-estuary-teacher-guide.pdf']

def source_refs(url,index):
 record=index[url];text=(CACHE/record['text_file']).read_text()
 return [{'url':url,'title':record['title'],'text':text[start:start+35000],'text_start':start,'text_end':min(start+35000,len(text))}for start in range(0,len(text),35000)]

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
 return minutes,{'basis':'Editorial design estimate, not empirical student timing. Optional focused reading excluded.','visible_words':words,'reading_words_per_minute':160,'reading_seconds':reading,'worked_reasoning_seconds':work,'transfer_reasoning_seconds':transfer,'seconds_per_checkpoint':check,'total_seconds_including_reading':reading+work+transfer+3*check,'sum_note':'Reading is already included once in the total; do not add it again.','rounding':'Up to next5minutes'}
SYSTEM="Write one condensed, useful Science Olympiad Water Quality Division B 2027 lesson on MARINE/ESTUARY science. Exact effective rules include the November6correction: SPINY LOBSTERS(Palinuridae), not clawed Nephropidae. Return JSON {summary:str,estimated_minutes:int,cards:[{title:str,body:str}],worked_example:{prompt:str,steps:[str]},reading:[{url:str,what_to_read:str,what_to_extract:str}],transfer:{prompt:str,criteria:[str]},checks:[{question:str,choices:[str],correct_index:int,explanation:str,image_kinds:[str]}],citations:[{url:str,title:str}],scope_coverage:[str],limitations:[str]}. Exactly THREE independently answerable single-best-answer checks, four distinct plausible options each; mechanism, unfamiliar data or comparison, not trivia. Four to six concise cards, each may include clear short paragraphs; teach EVERY listed coverage point with causal explanations, conditional assumptions, useful comparisons and misconceptions. Target650–1000words,20–35minutes; organism-comparison lessons may need1000–1300words to teach5groups properly. Summary12–22words. Include a fully worked unfamiliar task and a different transfer task with complete self-check criteria. Only three MC checks are app-scored/saved; written self-checks explicitly are not. Supply all data/equations/units/precision needed for a task. Charts are explicitly synthetic. Set image_kinds only to supplied figure_data keys; otherwise include data as text, NEVER refer to a missing organism photograph or unspecified picture. Organism galleries will be added later and independently image reviewed: teach diagnostic common-name comparisons in prose now. For five-organism lessons: teach EACH group's recognition, ecological role, a representative supported life cycle, and limits of indicator inference; distinguish broad-group traits from a particular species. No universal sex-change claim for groupers; giant-clam symbionts do not replace all feeding; flamingo-tongue color is its mantle, not shell paint; spiny lobster is not a true clawed lobster. Phaeophyta/Scarinae/Eucidaris/Octocorallia per corrected manual. Group headings do not prove all taxa occur globally; crown-of-thorns is Indo-Pacific. Most-specific listed names resolve overlapping grouper/parrotfish categories; measured synthetic survey lengths establish thresholds, NEVER photo pixels without a scale. Explain reef-health confounders and normalized sampling area, no unique pollution diagnosis from abundance. Scientific sources control truth, official training handouts may contain documented errors: read source_cautions carefully. No universal oxygen fatal threshold, no pH-only derivation of aragonite saturation, no assumption thermodynamic undersaturation guarantees a biological dissolution rate. Nitrogen/phosphorus/oxygen units must be precise; mgN differs from mg nitrate; fecal indicators are not proof of a specific pathogen. Distinguish total/suspended/dissolved solids and BOD test from instantaneous DO. Carbonate equilibria conceptual, no unsupported constants. Salinometer1–10%NaCl MASS/VOLUME(final solution volume), nearest0.1percentagepoint; ±1Regional,±.5State/Nats,400–600mLbeaker≥400mLsolution,CategoryCeyeprotection; no programmable/communicating device. Online written practice cannot award physical demonstration credit. Written paper90points30/30/30; physical10separate. Distinguish drinking and wastewater treatment, and treatment limits for PFAS/pharmaceuticals. Do not copy dated projections as current facts or infer water safety from clarity. Cite ONLY supplied substantive source URLs, paraphrase, pick1–2specific optional readings. Flag unsupported facts rather than inventing. No human-SME approval or empirical difficulty claims."

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--only');parser.add_argument('--assemble-only',action='store_true');parser.add_argument('--draft-only',action='store_true');parser.add_argument('--recover-raw',action='store_true');a=parser.parse_args()
 FOLDER.mkdir(exist_ok=True,parents=True);parts=FOLDER/'lesson-drafts';parts.mkdir(exist_ok=True)
 outline=json.load(open(FOLDER/'course-outline.json'));prior=json.load(open(ROOT/'output/academic-expansion-2026-11-29/water-quality/before.json'));old={l['slug']:l for l in prior['lessons']};rules=(ROOT/outline['rules']).read_text();index=json.load(open(CACHE/'index.json'))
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
   refs.extend(source_refs(url,index))
  payload={'official_rules':rules,'lesson':lesson,'primary_sources':refs,'figure_data':{k:datasets()[k]for k in FIGURES.get(slug,[])},'old_lessons_repair_context':[old[s]for s in lesson['prior']],'source_cautions':json.load(open(FOLDER/'source-cautions.json'))};sha=digest([SYSTEM,payload]);path=parts/(slug+'.json')
  if path.exists()and json.load(open(path)).get('input_sha256')==sha:return slug
  if path.exists():(parts/(slug+'-superseded-'+str(time.time_ns())+'.json')).write_bytes(path.read_bytes())
  (parts/(sha+'-input.json')).write_text(json.dumps(payload,indent=1)+'\n');draft={};error=None
  for attempt in range(3):
   try:
    retained=sorted(parts.glob(slug+'-raw-*.json'))if a.recover_raw else[]
    draft=json.load(open(retained[-1]))if retained and attempt==0 else provider.generate_json(SYSTEM,json.dumps(payload if not error else{**payload,'rejected_draft':draft,'repair_requirement':error},ensure_ascii=False)).payload
    (parts/(slug+'-raw-'+str(time.time_ns())+'.json')).write_text(json.dumps(draft,indent=1)+'\n')
    assert len(draft['checks'])==3 and 4<=len(draft['cards'])<=6 and 20<=draft['estimated_minutes']<=35
    assert all(len(c['choices'])==4 and len(set(c['choices']))==4 and isinstance(c['correct_index'],int)and 0<=c['correct_index']<4 and set(c.get('image_kinds',[]))<=set(FIGURES.get(slug,[]))for c in draft['checks'])
    assert draft['citations']and all(c['url']in SOURCES[slug]+['https://www.soinc.org/events/rules-corrections','https://soinc.org/events/rules-corrections']for c in draft['citations']),'Do not reuse links embedded in source footnotes. Remove unsupplied citations and any unsupported claims. Allowed scientific URLs: '+repr(SOURCES[slug])+'; the supplied effective rules and correction are separately bound. No Wikipedia references.'
    assert all(c['url']in SOURCES[slug]for c in draft['reading']),'Replace optional reading links with exact supplied substantive URLs. Do not select footnote Wikipedia or rules links. Allowed reading URLs: '+repr(SOURCES[slug])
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
  slug=spec['slug'];d=json.load(open(parts/(slug+'.json')))['draft'];full='water-core-2027-'+slug
  images=[asset(k)for k in FIGURES.get(slug,[])]+photos.get(slug,[])
  blocks=[{'type':'opening','heading':spec['title'],'body':d['summary']+' Three scored checks sample understanding. Written self-checks are not scored or saved.'},{'type':'property_cards','heading':'Understand the science','cards':d['cards']}]
  if images:blocks.append({'type':'image_gallery','heading':'Read the evidence','body':'Use each figure’s caption and source. Original model charts are explicitly synthetic; organism photographs show teaching examples, not measured survey sizes.','images':images})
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
   if citation['url']in ['https://www.soinc.org/events/rules-corrections','https://soinc.org/events/rules-corrections']:continue # separately bound effective rules + correction overlay; never fake a cached200source
   r=index[citation['url']];text=(CACHE/r['text_file']).read_text()
   for ref in source_refs(citation['url'],index):support.append({'url':citation['url'],'title':r['title'],'source_sha256':r['sha256'],'text_file':r['text_file'],'text_sha256':hashlib.sha256(text.encode()).hexdigest(),'text_start':ref['text_start'],'text_end':ref['text_end']})
  minutes,time_basis=study_time(d,slug)
  lessons.append({'slug':full,'title':spec['title'],'summary':d['summary'],'estimated_minutes':minutes,'study_time_basis':time_basis,'source_lessons':spec['prior'],'blocks':blocks,'citations':citations,'scientific_source_support':support,'topic':'water_'+slug.replace('-','_'),'level':'regional','scope_coverage':d['scope_coverage'],'author_limitations':[x for x in d['limitations']if not any(word in x.lower()for word in ['photograph','photos','image_kinds'])]+['Photos are attached in this assembled edition; their exact source/pixel review is a separate release gate.'],'review_context':spec['coverage'],'blind_review_protocol':'one_checkpoint_per_call', 'review_protocol_notes':'This is ONE chapter of a16lesson course; evaluate its specified review_context, not the entire manual in each lesson. Monitoring-methods teaches all11parameters; monitoring-evidence applies selected data. Organism chapters teach their explicitly named3–5groups; all23are taught across the course. Source-provided autogenerated access dates can use Australian/UTC rather than Pacific dates and are not a claimed student activity. Exact corrected2027Bmarine/estuary scope, not freshwater. Two ClassIIcalculators permitted.30/30/30writtenpoints and10physicaldevicepoints; online never awards device attendance/accuracy. Course teaches all23corrected common-name groups, life cycles/feeding, conditional indicator interpretation, all11monitoring parameters. No universal DO fatal threshold, no pH-alone saturation inference, no thermodynamic guarantee of biological rate. g/100mLNaCl FINAL solution for device calibration; marine g/kg is a distinct convention. Size cutoffs require supplied measurements, not photographic scale. Labeled teaching photos are permitted, source/license retained. OnlyMCchecks scored; written tasks unsaved/unscored. No human-SME or empirical difficulty claims.' })
 plan={'revision':'water-condensed-2027-v1','event_slug':outline['event_slug'],'season':2027,'rules_path':outline['rules'],'rules_original':outline['rules_original'],'rule_overlays':outline['rule_overlays'],'lessons':lessons,'units':[{'slug':'water-ecology-2027','title':'Explain coastal systems and pollution','lessons':[l['slug']for l in lessons[:4]]},{'slug':'water-monitoring-2027','title':'Interpret water-quality evidence','lessons':[l['slug']for l in lessons[4:8]]},{'slug':'water-reef-2027','title':'Recognize organisms and evaluate reef health','lessons':[l['slug']for l in lessons[8:15]]},{'slug':'water-device-2027','title':'Prepare your physical salinometer','lessons':[lessons[-1]['slug']]}],'reference_only':[s for s in old if s.startswith('video-')],'course_summary':'Sixteen focused lessons on marine and estuary ecology, reef organisms and monitoring. Prepare separately for the physical salinometer demonstration.','after':{'lessons':16,'checks':48,'estimated_minutes':sum(l['estimated_minutes']for l in lessons)},'assurance':'Unpublished drafts. Scientific, image, key, grading and user-experience checks required before release.'}
 (FOLDER/'course.json').write_text(json.dumps(plan,indent=1)+'\n');print(json.dumps(plan['after']),flush=True)
if __name__=='__main__':main()
