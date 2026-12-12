"""Author original calculator-free Solar System clusters; no DB writes/publication."""
import argparse,base64,hashlib,io,json,os,time
from concurrent.futures import ThreadPoolExecutor,as_completed
from dotenv import dotenv_values
from PIL import Image
from app.services.solar_content import ROOT,FOLDER,asset,datasets
from app.services.model_provider import OpenAICompatibleProvider
from scripts.build_solar_course import CACHE,SOURCES
from scripts.build_heredity_course import digest

# category, key, lesson sources/topics, permitted model figures, precise focus
CLUSTERS=[
 ('concept','conditions',['habitability','atmospheres'],[], 'Compare Venus/Mars/Europa habitability, atmospheric retention versus gravity/thermal escape; stable liquid versus temperature alone; explicitly supplied hypothetical evidence, not trivia.'),
 ('concept','biochemistry',['chemistry-life'],[], 'Five distinct application tasks: protein vs nucleic-acid/lipid/carbohydrate function; amorphous vs crystalline ice; brine freezing; clathrate guest trapping; chemolithoautotrophy versus dormant tardigrade survival. Supply context, not specialist facts.'),
 ('concept','inner-worlds',['venus','mars'],[], 'Venus greenhouse versus absorbed sunlight, surface/atmospheric evidence and Mars past-water inference versus modern habitability. No life proof. No invented discovery; date evidence where needed.'),
 ('concept','outer-worlds',['jovian-oceans','saturn-habitats','small-bodies'],[], 'Ganymede versus Europa ocean evidence; Enceladus chemical disequilibrium; Titan methane/ethane liquids versus water; Makemake atmosphere/volatile uncertainty; Bennu versus67P delivery and alteration. Each task distinct; all9objects must be covered across the paper.'),
 ('concept','inner-instruments',['inner-missions'],[], 'Use all six permitted Venus/Mars missions across five tasks: Venus Express atmospheric science, DAVINCI in situ descent, VERITAS radar mapping, Perseverance sample context, MRO orbital surface/mineral context, MAVEN atmospheric escape. Compare observation/instrument tradeoffs, no dates or status trivia.'),
 ('concept','outer-instruments',['ocean-missions','samples-telescopes'],[], 'Five tasks collectively compare Galileo, Europa Clipper, JUICE, Cassini-Huygens, Dragonfly, OSIRIS-REx, Rosetta, Kepler, JWST, Roman. Supplied proposal scenarios, supported objective/instrument categories and tradeoffs; no unlisted missions or current launch forecasts.'),
 ('math','radiation',['radiation','venus'],['energy'], 'Five independent tasks: inverse-square flux; albedo absorption; equilibrium-temperature fourth-root ratio using actual attached absorbed-flux table; Stefan-Boltzmann luminosity with stellar radius and temperature; Wien peak-wavelength inverse ratio. No repeated ratio and no requiring numeric nonperfect roots.'),
 ('math','dynamics',['orbits-tides','atmospheres'],['tides'], 'Five distinct tasks: Newton force on equal-mass moons from attached table; tidal-gradient comparison with same small radii; Kepler period exact integer ratio; escape-speed sqrt(M/R) ratio; kinetic/potential/total circular orbital energy or bound/escape sign. No heating-power inference from gradient alone.'),
 ('math','chemistry',['chemistry-life','atmospheres'],[], 'Five distinct calculator-free tasks: ideal-gas fixed-n or hydrostatic vs container distinction; Arrhenius exponential ratio using supplied exact exponential value or cancellation; equilibrium quotient versus K with supplied reaction; dimensional consistency of rate/energy relation; algebraic rearrangement and qualitative graph interpretation. Two numeric and three written setup/reason/result tasks. State kelvin and all assumptions.'),
 ('math','measurement',['exoplanets','radiation'],['transit','rv','imaging'], 'Five distinct tasks: transit depth-radius square root with full uniform-star geometry; Doppler fractional shift with exact ratios and nonrelativistic speed; stellar RV period/semiamplitude from actual plot, distinguish minimum mass; projected angular separation AU/pc using actual imaging table; energy/flux dimensions or instrument tradeoff ratio. No calculator.'),
 ('written','synthesis',['habitability','chemistry-life','small-bodies','ocean-missions','exoplanets'],[], 'Five short three-component reasoning tasks: Mars geological evidence/alternative/test; Enceladus ocean chemistry/abiotic alternative/follow-up; Bennu or67P sample provenance/contamination/delivery inference; design instrument tradeoff for a listed world; contrast TRAPPIST-1,LHS1140,Kepler452 host/detection/uncertainty using a dated source or supplied data. Never assume a current atmosphere result from2024. Explicitly request exactly3independent concise components.'),
 ('visual','venus',['venus','inner-missions'],['photo_venus'], 'Five distinct image-linked tasks on Venus, explicitly named in stem. Actual radar-derived processed reconstruction, not natural color. Surface form, radar limits, geological process alternatives, mission follow-up and greenhouse versus appearance. Do not ask for world identity already disclosed by credit.'),
 ('visual','mars',['mars','inner-missions'],['photo_mars'], 'Five distinct image-linked tasks on Mars, explicitly named. Respect whether actual image is delta outcrop vs annotated map. Evidence for deposition/erosion, sediment history alternatives, sampling, remote versus in situ measurements and habitability limitations. No answer from printed labels.'),
 ('visual','jovian',['jovian-oceans','ocean-missions'],['photo_europa','photo_ganymede'], 'Five distinct image tasks compare explicitly named Europa and Ganymede. Visible surface evidence versus internal ocean model, geophysics/composition needed, resolution/illumination and instrument choices. Captions may identify world: never ask world ID. Composite imagery accurately described.'),
 ('visual','saturn',['saturn-habitats','ocean-missions'],['photo_enceladus','photo_titan'], 'Five distinct tasks on explicitly named Enceladus plume and Titan radar. Distinguish false color/contrast processing, geometric appearance from composition, radar-dark lakes versus hydrocarbon inference, plume sampling and instrument tradeoffs; no life claims.'),
 ('visual','small-spectra',['small-bodies','samples-telescopes'],['spectra'], 'Five distinct tasks use actual synthetic reflectance spectrum with supplied W/M reference-band positions. If W/M assigned chemical identities, state those identities as stipulated educational templates not actual lab spectra. Match multiple bands; mixed absorption, limits, independent confirmation, sample versus remote measurement, connect to Bennu/67P/Makemake without asserting real plotted measurements.'),
 ('visual','exo-detection',['exoplanets','samples-telescopes'],['transit','rv','lensing','imaging'], 'Five distinct figure tasks collectively address all four permitted detection methods and all three listed systems through supplied hypothetical observing proposals. Real plots are synthetic; period/depth, RV versus atmospheric inference, lens anomaly not unique proof, direct imaging both separation and contrast limits. At least one task per method; no unique planet mass from lone lens plot.')
]
SYSTEM='''Author only the requested cluster of an ORIGINAL Solar System Division B2027 paper. Exact official manual controls. Full format85questions/195points/50minutes:30MC at2points,20math at3points,5concise written at3points,30visual at2points; informed by actual BullSO2026 cover/test/images, not its off-scope targets or keys. NO CALCULATORS. Two double-sided8.5x11reference sheets; team up to2. More focus on9listed Solar System objects than3extrasolar systems. Minimize trivia. Unfamiliar evidence and multi-step reasoning, not keyword recognition. No empirical calibration or human-expert approval claims.
Return JSON {items:[{stem:str,question_type:"single_choice"|"numeric"|"short_answer",choices:[str],correct_index:int|null,answer:str,explanation:str,points:int,rubric_criteria:[str],tolerance:number|null,science_source:str,science_sources:[str],tier:"easy"|"medium"|"hard",data_interpretation:bool,figures:[str],teaching_topic:str,coverage:[str]}],coverage:[str],limitations:[str]}.
EXACT5items and exact supplied question types/points order. MC exactly4distinct options, one best; answer exact correct option text. Numeric one finite number in requested units and stated precision, tolerance half last requested digit or zero for exact integers. Numeric-only fields score result only, no promised method credit. Written exactly3independent one-point criteria: explicitly ask three components. Math written may assess setup, application/substitution, and result/interpretation independently; accept correct method despite arithmetic error, no twice rewarding same fact. Concise exemplar, scientific equivalents accepted. All facts sourced in supplied primary text; synthetic data explicitly hypothetical, internally consistent, not empirical discoveries. Only permitted figure keys; attach exactly the figures needed to solve that task. Nonattached data must appear in each stem. Private records and metadata are NOT student-visible. Refer to own attached figures by descriptive name, not unassigned figure numbers. Every needed number readable in attached pixels or text. Do not repeat an answer in another question, copy training data, require numerical logarithm/exponential evaluation, or use a calculator. Use exact integer ratios/powers/roots, algebra, dimensional analysis and qualitative graphs. State fixed quantities, geometry, thermal assumptions, kelvin and signed Doppler convention. Distinguish force from acceleration, gradient from heating, flux from luminosity, equilibrium from surface temperature. Never infer habitability or life from one molecule, liquid hint or atmospheric signal. No unlisted world/mission detailed factual questions. Photo credits/captions are visible, so do not test identity disclosed there. Images are genuine source images or explicitly synthetic charts; use accurate processing and limitations. Every item tagged to one supplied lesson topic and source URL verbatim. Keep stems concise enough for timed use; avoid full textbook paragraphs. At most1easy task per cluster; aim application/analysis without unsupported specialist knowledge.'''

PHOTO_KEYS={
 'photo_venus':['PIA00257','PIA00478'], 'photo_mars':['PIA24802','PIA25325'],
 'photo_europa':['PIA00723','PIA00502'],'photo_ganymede':['PIA00278','PIA00580'],
 'photo_enceladus':['PIA07758','PIA07759'],'photo_titan':['PIA08630','PIA12162']}
PHOTO_NOTES={
 'PIA00257':'Venus: radar mosaics mapped onto a simulated globe; artificial display color, not an optical photograph.',
 'PIA00478':'Venus: radar mosaics on a simulated globe with a coordinate grid; data gaps include other orbital data or a constant fill value.',
 'PIA24802':'Mars: enhanced-color Perseverance camera image of a layered outcrop. Color bands were processed to improve contrast.',
 'PIA25173':'Mars: annotated orbital map with a proposed rover route; printed labels are context, not an identification test.',
 'PIA25325':'Mars: a Perseverance hazard-camera view of a banded rocky outcrop, with rover hardware and shadows in the frame. No physical scale is supplied.',
 'PIA00723':'Europa: a higher-resolution Galileo mosaic inset into an earlier low-resolution global optical view; this is a composite with different image scales.',
 'PIA00502':'Europa: approximate natural color at left and a false-color violet/green/infrared composite at right.',
 'PIA00278':'Ganymede: close spacecraft optical view of dark terrain in Galileo Regio.',
 'PIA00580':'Ganymede: a high-resolution Galileo Regio optical mosaic shown within broader context.',
 'PIA07758':'Enceladus: backlit Cassini optical image of material above the limb; brightness is scattered light.',
 'PIA07759':'Enceladus: strongly enhanced and artificially colorized backlit Cassini optical image; the colors are display values, not separate chemical measurements.',
 'PIA08630':'Titan: Cassini radar-return image of northern lake-like terrain; brightness is radar return, not natural color.',
 'PIA12162':'Titan: Cassini synthetic-aperture radar mosaic of a dark region; low return alone does not determine its material or origin.',
}

def figure(kind,paper):
 if not kind.startswith('photo_'):return asset(kind,paper+1,private=True)
 record=json.load(open(FOLDER/'photo-candidates'/(PHOTO_KEYS[kind][paper-1]+'.json')));raw=(ROOT/record['file']).read_bytes();assert hashlib.sha256(raw).hexdigest()==record['sha256']
 image_key=PHOTO_KEYS[kind][paper-1]
 return {'file':record['file'],'url':'data:image/jpeg;base64,'+base64.b64encode(raw).decode(),'sha256':record['sha256'],'width':record['width'],'height':record['height'],'content_type':'image/jpeg','kind':'photo','purpose':'question','label':kind[6:].capitalize()+' · '+image_key,'note':PHOTO_NOTES[image_key],'alt':PHOTO_NOTES[image_key],'attribution':record['attribution'],'attribution_url':record['source_url'],'license':'NASA/JPL image-use policy','license_url':'https://www.jpl.nasa.gov/jpl-image-use-policy/'}

def main():
 p=argparse.ArgumentParser();p.add_argument('--only');a=p.parse_args()
 for k in ['OPENAI_API_KEY','OPENAI_COMPATIBLE_BASE_URL','OPENAI_MODEL']:
  v=dotenv_values(ROOT/'.env').get(k)
  if v:os.environ[k]=v
 from app.core.config import get_settings
 get_settings.cache_clear();provider=OpenAICompatibleProvider();index=json.load(open(CACHE/'index.json'));rules=(ROOT/'docs/season_2027/manual_scope/solar-system.md').read_text();parts=FOLDER/'exam-drafts';parts.mkdir(exist_ok=True)
 def run(paper,c):
  category,key,slugs,kinds,focus=c;name=f'{paper}-{category}-{key}';training=[json.load(open(FOLDER/'lesson-drafts'/(s+'.json')))['draft']for s in slugs]
  urls=list(dict.fromkeys(u for s in slugs for u in SOURCES[s]));refs=[{'url':u,'title':index[u]['title'],'text':(CACHE/index[u]['text_file']).read_text()[:18000]}for u in urls];assert all(index[u]['usable']for u in urls)
  figs={k:figure(k,paper)for k in kinds};photos=[]
  for f in figs.values():
   im=Image.open(ROOT/f['file']).convert('RGB');im.thumbnail((1500,1500));buf=io.BytesIO();im.save(buf,format='JPEG',quality=94);photos.append(buf.getvalue())
  types=(['numeric']*3+['short_answer']*2)if category=='math'and key!='chemistry'else(['numeric']*2+['short_answer']*3)if category=='math'else['short_answer']*5 if category=='written'else['single_choice']*5
  points=[3 if category in ['math','written']else 2]*5
  payload={'rules':rules,'paper':paper,'cluster':key,'cluster_count':5,'focus':focus,'question_types_in_order':types,'points_in_order':points,'primary_sources':refs,'figure_order':kinds,'private_model_records':{k:datasets(paper+1)[k]for k in kinds if not k.startswith('photo_')},'photo_source_metadata':{k:json.load(open(FOLDER/'photo-candidates'/(PHOTO_KEYS[k][paper-1]+'.json')))['metadata']for k in kinds if k.startswith('photo_')},'teaching_topics':['solar_'+s.replace('-','_')for s in slugs],'training_for_avoidance_only':training,'paper_variation':'Use different new scenarios and arithmetic from the other paper, not superficial renaming. Paper1 targets evidence selection and forward inference; Paper2 targets competing hypotheses, inverse inference and error diagnosis.'}
  sha=digest([SYSTEM,payload]);path=parts/(name+'.json')
  if path.exists()and json.load(open(path)).get('input_sha256')==sha:return name
  (parts/(sha+'-input.json')).write_text(json.dumps(payload,indent=1)+'\n');draft={};error=None
  for attempt in range(4):
   try:
    draft=provider.generate_json_vision(SYSTEM,json.dumps(payload if error is None else{**payload,'rejected_draft':draft,'repair_requirement':error},ensure_ascii=False),photos,mime='image/jpeg',timeout=180).payload
    (parts/(name+'-raw-'+str(time.time_ns())+'.json')).write_text(json.dumps(draft,indent=2)+'\n')
    assert len(draft['items'])==5,'Exactly5items'
    assert [i['question_type']for i in draft['items']]==types,types
    assert [i['points']for i in draft['items']]==points,points
    for i in draft['items']:
     assert i['science_source']in urls and set(i['science_sources'])<=set(urls),'Exact supplied scientific URLs only'
     assert i['teaching_topic']in payload['teaching_topics']and set(i['figures'])<=set(kinds),'Allowed topics and figures only'
     if category=='visual':assert i['figures'],'Every visual task must use displayed evidence'
     if i['question_type']=='short_answer':assert len(i['rubric_criteria'])==3,'Exactly3independent criteria'
     elif i['question_type']=='single_choice':assert len(set(i['choices']))==4 and i['answer']==i['choices'][i['correct_index']],'Fourdistinctchoices and exact key'
     else:float(i['answer']);assert i['tolerance']is not None
    if path.exists():(parts/(name+'-before-'+str(time.time_ns())+'.json')).write_bytes(path.read_bytes())
    path.write_text(json.dumps({'input_sha256':sha,'draft':draft},indent=2)+'\n');return name
   except Exception as exc:
    error=type(exc).__name__+': '+str(exc)
    if attempt==3:raise
    time.sleep(2)
 with ThreadPoolExecutor(max_workers=3)as pool:
  fs={pool.submit(run,v,c):(v,c[0],c[1])for v in[1,2]for c in CLUSTERS if not a.only or a.only in f'{v}-{c[0]}-{c[1]}'}
  for f in as_completed(fs):
   try:print(json.dumps({'completed':f.result()}),flush=True)
   except Exception as exc:print(json.dumps({'cluster':fs[f],'error':str(exc)}),flush=True)
if __name__=='__main__':main()
