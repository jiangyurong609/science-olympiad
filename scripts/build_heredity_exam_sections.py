"""Author unpublished papers; image-aware review and release are separate required gates."""
import argparse,hashlib,io,json,os,time
from concurrent.futures import ThreadPoolExecutor,as_completed
from dotenv import dotenv_values
from PIL import Image
from app.services.heredity_content import ROOT,FOLDER,asset,datasets
from app.services.model_provider import OpenAICompatibleProvider

CACHE=ROOT/'data/review/academic-expansion-2027/scientific-sources'
GROUPS=[
 ('mendel',13,8,['crosses','pedigree'],['crosses','dihybrid','pedigree'],'Laws/assumptions, mono/dihybrid Punnett construction in text row/column gamete form, conditional/product/sum/complement probabilities, finite test-cross inference, pedigree hypothesis tests and construction from a self-contained family description. Specify penetrance/no-new-variant assumptions; distinguish son among all children versus risk conditional on a son. No non-Mendelian/linkage/epistasis.'),
 ('division',13,8,['division'],['division'],'Actual A/B/C chromosome diagrams, homolog/sister/centromere/spindle, major mitosis/meiosis stages, chromosomes and TOTAL chromatids per cell versus per pole, timing relative to cytokinesis. Starting 2n is explicit. Karyotype count/notation/limits and chromosome/chromatid counts through normal divisions. No clinical phenotype inference from karyotype alone; diagrams are models, not micrographs.'),
 ('dna',14,9,['replication','mutation'],['replication','mutation'],'Nucleotides/backbone/base pairing/directionality; fork initiation/elongation/completion, primase/polymerase/ligase/topoisomerase/proofreading; packaging/chromatin/plasmids/chromosomes. Directed sequence and mutation classification on DNA and protein levels, including rearrangements and frameshift/in-frame. Print any codon entry needed beyond the actual supplied table. No UV-specific repair.'),
 ('expression',14,9,['transcription','translation'],['transcription','translation'],'Central dogma; transcription stages/polymerase/activator/repressor controlled assay; directed coding/template/mRNA conversion and eukaryotic maturation. Translation stages/ribosomal sites/rRNA/mRNA/tRNA/anticodon direction/stop factors. Print any additional needed code entries. No lac/trp assessment. Define short sequence models precisely; exons need not all be protein coding in real genes.'),
 ('population',13,8,['population'],['population'],'Direct allele counting without HWE assumption; p/q/HWE expectations with assumptions. Drift/founder/bottleneck/migration/relative fitness are REGIONAL. Compute replacement migration and genotype-weighted survival; interpret controlled evidence without proving a unique mechanism from frequency change. No q=sqrt(frequency) without conditions. Formal significance decisions require a supplied statistic and decision rule.'),
 ('pcr',13,8,['pcr'],['pcr'],'PCR steps, molecules and temperatures, ideal N0*2^n versus real efficiency, actual gel size/lanes/positive/NTC and sample-negative limits. Primer orientation with fully directed sequence supplied in the stem and independently rederived reverse complement. What experiment PCR can answer versus sequence/expression/clinical diagnosis. The shown 58C is assay-specific, not universal.')
]

SYSTEM='''Author one original 2027 Science Olympiad Division B REGIONAL Heredity section. The complete paper has 80 items, 110 points, strict 50 minutes: six exhaustive official domains get 18,18,19,19,18,18 points. Each section has EXACTLY five two-point written questions plus its supplied one-point count, in the supplied points order. Follow exact official rules, with no specialist trivia beyond the exhaustive Regional list. Linkage, incomplete/codominance/complementation/epistasis, UV-specific NER, lac, polygenic traits and Sanger are State/Nationals; trp is Nationals only. Hardy–Weinberg, drift, migration, fitness and PCR ARE Regional. Past Rickards B has 80 mixed items over 16 pages; use its substantial format, never its scientific keys or scope.
Use actual new figures/data and original unfamiliar transfer cases. Never copy training tasks or worked numbers. At least six items genuinely require displayed figure interpretation. Private data are not student-visible: include any arbitrary label mapping, sequence, assumption or value needed but not printed on the attached figure in the stem. List figure kind keys to attach; empty list means no figure and no reference to an absent one. Avoid leaking another item’s exact requested answer. Use supplied scientific source URLs with actual support, and several where comparisons require it. Tag each item to a supplied teaching_topic matching the assessed skill.
Return JSON {items:[{stem:str,question_type:"single_choice"|"numeric"|"short_answer",choices:[str],correct_index:int|null,answer:str,explanation:str,points:int,rubric_criteria:[str],tolerance:number|null,science_source:str,science_sources:[str],tier:"easy"|"medium"|"hard",data_interpretation:bool,figures:[str],teaching_topic:str,coverage:[str]}],coverage:[str],limitations:[str]}. Numeric answer is a finite number only; requested units/precision go in stem. MC has four scientifically distinct choices and one best answer. Written questions have exactly two independent one-point criteria and a full exemplar; request every credited component. Calculation stems explicitly request setup and result; correct setup keeps method credit despite arithmetic error, bare result earns only result credit. Accept equivalent scientific answers. At most two easy foundational checks per section; the rest require application, multi-step evidence and meaningful mechanism comparison. Drawing/construction can use scratch paper plus specified text family links or row/column genotype pairings; never claim a drawing is automatically graded. No empirical difficulty or human SME claim.'''

SYSTEM='Return ONLY the single requested domain section, never a complete paper or other domains. The exact item count equals the length of item_points_in_order. For MC, answer must be the exact selected choice text, not a letter. '+SYSTEM

def main():
 p=argparse.ArgumentParser();p.add_argument('--only');a=p.parse_args()
 for k in ['OPENAI_API_KEY','OPENAI_COMPATIBLE_BASE_URL','OPENAI_MODEL']:
  v=dotenv_values(ROOT/'.env').get(k)
  if v:os.environ[k]=v
 from app.core.config import get_settings
 get_settings.cache_clear();provider=OpenAICompatibleProvider();index=json.load(open(CACHE/'index.json'));course=json.load(open(FOLDER/'course.json'));lessons={l['slug'].removeprefix('heredity-core-2027-'):l for l in course['lessons']};rules=(ROOT/'docs/season_2027/manual_scope/heredity.md').read_text();parts=FOLDER/'exam-drafts';parts.mkdir(exist_ok=True)
 def run(v,group):
  domain,count,singles,kinds,slugs,scope=group;name=f'{v}-{domain}';refs=[];photos=[]
  for u in sorted({c['url']for slug in slugs for c in lessons[slug]['citations']}):
   row=index[u];assert row['usable'];refs.append({'url':u,'title':row['title'],'text':(CACHE/row['text_file']).read_text()[:35000]})
  for kind in kinds:
   fig=asset(kind,v+1);im=Image.open(ROOT/fig['file']).convert('RGB');im.thumbnail((1600,1600));buf=io.BytesIO();im.save(buf,format='JPEG',quality=94);photos.append(buf.getvalue())
  payload={'rules':rules,'paper':v,'domain':domain,'required_coverage':scope,'item_points_in_order':[1]*singles+[2]*5,'figure_order':kinds,'figure_data_private':{k:datasets(v+1)[k]for k in kinds},'primary_sources':refs,'teaching_topics':['heredity_'+s.replace('-','_')for s in slugs],'training_for_avoidance_only':[lessons[s]for s in slugs]};sha=hashlib.sha256(json.dumps([SYSTEM,payload],sort_keys=True).encode()).hexdigest();path=parts/(name+'.json')
  if path.exists()and json.load(open(path)).get('input_sha256')==sha:return name
  (parts/(sha+'-input.json')).write_text(json.dumps(payload,indent=1)+'\n');draft={};correction=None
  for attempt in range(3):
   try:
    request=payload if not correction else{**payload,'rejected_draft':draft,'required_correction':correction};draft=provider.generate_json_vision(SYSTEM,json.dumps(request),photos,mime='image/jpeg',timeout=180).payload
    (parts/(name+'-raw-'+str(time.time_ns())+'.json')).write_text(json.dumps(draft,indent=2)+'\n')
    assert len(draft['items'])==count,f'Write ONLY the {domain} section: exactly {count} items, not a complete paper. You returned {len(draft["items"])}.'
    assert [i['points']for i in draft['items']]==payload['item_points_in_order'],f'Use this exact points order: {payload["item_points_in_order"]}'
    assert sum(i['data_interpretation']and bool(i['figures'])for i in draft['items'])>=6,'At least six tasks must actually interpret attached figures; prose-data tasks alone do not satisfy the visual-task count.'
    for i in draft['items']:
     if i['points']==2:assert i['question_type']=='short_answer'and len(i['rubric_criteria'])==2
     assert i['science_source']in{r['url']for r in refs}and all(u in{r['url']for r in refs}for u in i['science_sources'])
     assert i['teaching_topic']in payload['teaching_topics']and set(i['figures'])<=set(kinds)
     if i['question_type']=='single_choice':assert len(set(i['choices']))==4 and i['answer']==i['choices'][i['correct_index']]
     elif i['question_type']=='numeric':float(i['answer']);assert i['tolerance']is not None
     else:assert i['question_type']=='short_answer'and i['points']==2 and len(i['rubric_criteria'])==2
    if path.exists():(parts/(name+'-superseded-'+str(time.time_ns())+'.json')).write_bytes(path.read_bytes())
    path.write_text(json.dumps({'input_sha256':sha,'draft':draft},indent=2)+'\n');return name
   except Exception as exc:
    if attempt==2:raise
    correction=str(exc);time.sleep(2)
 with ThreadPoolExecutor(max_workers=3)as pool:
  futures={pool.submit(run,v,g):(v,g[0])for v in[1,2]for g in GROUPS if not a.only or a.only in f'{v}-{g[0]}'}
  for f in as_completed(futures):
   try:print(json.dumps({'completed':f.result()}),flush=True)
   except Exception as exc:print(json.dumps({'section':futures[f],'error':str(exc)}),flush=True)

if __name__=='__main__':main()
