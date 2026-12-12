"""Apply concrete, independently adjudicated science/figure repairs, retaining originals."""
import copy,json,time
from scripts.build_anatomy_course import ROOT,FOLDER,CACHE,digest

REVISION='anatomy-precision-20261129-v1'
def main():
 folder=FOLDER/'lesson-drafts';history=FOLDER/'course-repair';index=json.load(open(CACHE/'index.json'))
 def replace(value,old,new):
  if isinstance(value,str):return value.replace(old,new)
  if isinstance(value,list):return[replace(v,old,new)for v in value]
  if isinstance(value,dict):return{k:replace(v,old,new)for k,v in value.items()}
  return value
 def source(d,url):
  r=index[url];assert r.get('usable'),url
  if not any(c['url']==url for c in d['citations']):d['citations'].append({'url':url,'title':r['title']})
 for slug in ['resp-measurement','resp-disorders','digest-structure','digest-processes','digest-disorders','immune-adaptive','advanced-respiratory','advanced-immune']:
  path=folder/(slug+'.json');saved=json.load(open(path))
  if saved.get('precision_revision')==REVISION:continue
  before=copy.deepcopy(saved);d=saved['draft']
  if slug=='resp-measurement':
   for old,new in [('reference trace','Record A'),('comparison trace','Record B'),('Record R','Record A'),('Record C','Record B')]:d=replace(d,old,new)
   d['transfer']['prompt']='Use the supplied cumulative forced-expiration records: Record A is the reference, and Record B is the comparison. At 1 second, A = 3.2 L and B = 1.8 L; both reach 4.0 L by 6 seconds. Calculate each FEV1/FVC-style ratio and compare early emptying with final expired volume. Do not name a disease.'
   for c in d['cards']:
    if c['name']=='Reading the supplied synthetic record':c['detail']=c['detail'].replace('reference and comparison','Record A (reference) and Record B (comparison)')
  elif slug=='resp-disorders':
   d=replace(d,'Record B fills more slowly','Record B accumulates expired volume more slowly during forced expiration')
   d=replace(d,'Gas exchange occurs mainly across alveolar surfaces.','Gas exchange occurs across the alveolar-capillary membrane.')
   d=replace(d,'dead space is 150 mL','assumed anatomical dead space is 150 mL')
   d=replace(d,'Record A has volumes','Record A has cumulative expired volumes')
   d['transfer']['prompt']='The following are cumulative expired volumes during forced expiration in two new synthetic records. '+d['transfer']['prompt']
   d=replace(d,'what is the Record B volume','what is the Record B cumulative expired volume')
  elif slug=='digest-structure':
   d=replace(d,'Mechanical digestion changes food size or movement without chemically breaking molecules: teeth chew, the stomach churns, and intestinal segmentation mixes chyme. Chemical digestion uses acids, bile, and enzymes to split large food molecules into absorbable products.','Mechanical digestion physically breaks food apart or mixes it: teeth chew, the stomach churns, and intestinal segmentation mixes chyme. Propulsion moves contents along the tract. Digestive enzymes hydrolyze nutrients; gastric acid denatures proteins and activates pepsin, while bile emulsifies fat and bicarbonate buffers acid. These supporting actions do not all split nutrient molecules.')
   for c in d['cards']:
    if c['name']=='Mechanical versus chemical digestion':c['detail']='Chewing, gastric churning and segmentation physically break apart or mix food. Peristalsis primarily propels contents and is classified as motility/propulsion. Digestive enzymes hydrolyze molecules: amylases act on carbohydrates, proteases on proteins and lipases on lipids. Gastric acid denatures proteins and enables pepsin activation; bile emulsifies fat into smaller droplets without hydrolyzing it. Distinguish supporting chemical changes from enzymatic chemical digestion.'
   d['worked_example']['prompt']=d['worked_example']['prompt'].replace('Classify each named action as mechanical or chemical','Distinguish physical processing, enzymatic hydrolysis, and supporting chemical changes for each named action')
   d['worked_example']['steps'][3]='Acid denatures proteins and enables pepsin activation. These chemical changes support digestion; acid is not itself the protease that hydrolyzes peptide bonds.'
  elif slug=='digest-processes':
   d['transfer']['prompt']='Both vessels receive equal amounts of starch, protein and triglyceride and identical pancreatic-enzyme preparations. '+d['transfer']['prompt']+' Also distinguish peristaltic propulsion from segmentation and explain which increases mixing.'
  elif slug=='digest-disorders':
   source(d,'https://www.niddk.nih.gov/health-information/digestive-diseases/constipation/treatment')
   source(d,'https://openstax.org/books/anatomy-and-physiology-2e/pages/23-2-digestive-system-processes-and-regulation')
   d['cards'].append({'name':'Exercise: movement, autonomic control and context','detail':'Regular physical activity can support bowel function; NIDDK includes it among measures that may help constipation. Neural effects vary with context: sympathetic activation generally inhibits gastrointestinal motility and secretion, while parasympathetic activity generally promotes them. Thus increased sympathetic drive during demanding activity need not increase digestion just because muscles need more energy. This is a mechanism-based inference, not a claim that every exercise bout has the same digestive effect. Intensity, timing and individual conditions matter. Exercise also contributes to energy balance; neither this association nor a single observation proves prevention of every digestive disorder.'})
  elif slug=='immune-adaptive':
   d['checks'][0]['question']=d['checks'][0]['question'].replace('on day 21','on day 28')
   d['checks'][1]['choices']=[c.replace('Native soluble antigen; no B-cell receptor; CD4+ helper T cell','Protein made inside an infected cell; MHC II; CD4+ helper T cell')for c in d['checks'][1]['choices']]
  elif slug=='advanced-respiratory':
   source(d,'https://www.nhlbi.nih.gov/health/copd/treatment')
   source(d,'https://www.cdc.gov/tb/treatment/index.html')
   d['cards'].append({'name':'Explicit COPD, emphysema and TB management links','detail':'COPD: reducing smoking and harmful inhaled exposure prevents further injury; bronchodilators address airflow limitation, with selected anti-inflammatory therapy, pulmonary rehabilitation and oxygen when clinically indicated. Emphysema: lost alveolar walls and recoil are not restored by a bronchodilator; exposure cessation, rehabilitation and supportive treatment address remaining function, with lung-volume-reduction procedures or transplant considered in selected severe cases. Active TB generally needs multidrug antimycobacterial treatment; drug susceptibility determines resistant-disease regimens. Eligible latent/inactive infection uses preventive treatment rather than being equated with active disease. Adherence, public-health follow-up and airborne infection control address transmission and resistance. These are educational categories, not prescriptions.'})
  elif slug=='advanced-immune':
   url='https://www.cdc.gov/pinkbook/hcp/table-of-contents/chapter-7-diphtheria.html';source(d,url)
   for c in d['cards']:
    if c['name']=='Hypersensitivity mechanism map':
     c['detail']=c['detail'].replace('urticaria and anaphylaxis are examples','allergic IgE-mediated urticaria and anaphylaxis are examples').replace('The supplied sources do not establish a specific prevention protocol for every Arthus-reaction context.','An Arthus reaction is a localized immune-complex response. Prevention includes avoiding inappropriate repeat exposure to the implicated antigen. For the specific context of a prior Arthus-type reaction after tetanus/diphtheria toxoid, CDC lists a precaution that defers these vaccines until at least ten years after the last tetanus-toxoid dose. This is not a blanket rule for all allergies or all vaccines; clinicians apply exposure-specific precautions.')
    if c['name']=='Targeted cancer immunotherapy':c['detail']+=' Checkpoint-inhibitor antibodies instead block inhibitory immune signals, such as PD-1/PD-L1 or CTLA-4 pathways, allowing stronger T-cell activity; this can also cause immune-related inflammation of healthy tissues.'
   d['worked_example']['prompt']='In a hypothetical educational case, '+d['worked_example']['prompt'][0].lower()+d['worked_example']['prompt'][1:]
   d['worked_example']['steps'][3]="The recipient serum's reaction against donor cells is crossmatch-like evidence of pre-existing donor-reactive antibodies, showing why crossmatching and antibody screening can identify a high-risk pairing before transplantation."
   d['author_limitations']=[s for s in d.get('author_limitations',[])if 'Arthus'not in s]
   d['transfer']['criteria'][2]='C is Type III. Serum sickness or an Arthus reaction is an acceptable example. For serum sickness, identifying/removing the trigger when clinically appropriate and symptom-directed care are categories. For an Arthus reaction, use exposure-specific precautions against inappropriate repeat antigen exposure, not a universal ban on vaccines.'
  saved.update(draft=d,precision_revision=REVISION,repair_sha256=digest([REVISION,d]))
  (history/(slug+'-'+str(time.time_ns())+'-precision-before.json')).write_text(json.dumps(before,indent=2)+'\n')
  path.write_text(json.dumps(saved,indent=2)+'\n')
  print(slug)

if __name__=='__main__':main()
