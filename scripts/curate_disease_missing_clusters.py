"""Curate schema-rejected drafts and four original tasks; all require blind review."""
import copy,json,time
from pathlib import Path
from scripts.build_disease_course import digest
from scripts.build_disease_exam_sections import CHUNKS,GROUPS
from app.services.disease_content import FOLDER
parts=FOLDER/'exam-drafts';history=FOLDER/'exam-repair';history.mkdir(exist_ok=True)

def save(name,draft,record):
 path=parts/(name+'.json')
 if path.exists():(history/(name+'-before-'+str(time.time_ns())+'.json')).write_bytes(path.read_bytes())
 path.write_text(json.dumps({'input_sha256':digest([record,draft]),'authoring_method':record,'draft':draft},indent=2)+'\n')
def latest(name):
 paths=sorted(parts.glob(name+'-raw-*.json'));assert paths
 return copy.deepcopy(json.load(open(paths[-1]))),str(paths[-1])

def main():
 name='2-background-cluster5';d,source=latest(name)
 for item in d['items']:
  item['teaching_topic']='disease_surveillance_quality'
  if item['question_type']=='numeric':
   item['answer']='70';item['stem']=item['stem'].replace(' Show the setup and result.',' Enter the percentage only.');item['rubric_criteria']=[]
 save(name,d,{'retained_draft':source,'edits':'Recognized course topic; independently derive PPV21/30=70%; numeric-only prompt makes no method-credit promise. No scientific approval is asserted.'})
 name='2-patterns-cluster2';d,source=latest(name);d['items']=[d['items'][n]for n in[0,1,2,4,3]]
 for n,item in enumerate(d['items'],1):
  item['local_position']=n;item['teaching_topic']='disease_frequency';item['points']=1 if n<5 else 2
  if n<5:item['rubric_criteria']=[]
  if item['question_type']=='numeric':item['stem']=item['stem'].replace(' Show the numerator, denominator, multiplier, and result.',' Enter the numerical result only.')
 last=d['items'][-1];last['stem']='Synthetic followed-case record: 240 people developed a condition during an investigation. Every member was followed until recovery or death, and 9 died from that condition. Show the case-fatality setup and calculate the percentage, rounded to the nearest 0.1%.'
 last['answer']='Case-fatality = (9 / 240) × 100 = 3.75%, which rounds to 3.8%.';last['rubric_criteria']=['Uses 9 deaths among the 240 fully followed cases: (9 / 240) × 100, or an equivalent setup. Award this point for a correct setup even if arithmetic is wrong.','Reports 3.8% to the requested precision; accept the mathematically equivalent unrounded 3.75% when clear. A bare correct numerical result earns this point only.']
 save(name,d,{'retained_draft':source,'edits':'Reorder to four objective tasks plus one two-point written calculation; topic annotations corrected; numeric-only field avoids unsupported method-credit promise; case-fatality9/240 independently derived.'})
 refs='https://archive.cdc.gov/www_cdc_gov/csels/dsepd/ss1978/'
 def item(stem,choices,correct,answer,explanation,topic,source,figures=(),numeric=False,tolerance=None):
  return {'stem':stem,'question_type':'numeric'if numeric else'single_choice','choices':choices,'correct_index':correct,'answer':answer,'explanation':explanation,'points':1,'rubric_criteria':[],'tolerance':tolerance,'science_source':source,'science_sources':[source],'tier':'medium','data_interpretation':True,'figures':list(figures),'teaching_topic':topic,'coverage':[topic]}
 curve=refs+'lesson1/section11.html';chain=refs+'lesson1/section10.html'
 d={'items':[
 item('Read the attached synthetic illness-onset histogram. Each bar covers the one-hour interval beginning at its horizontal-axis label. During which interval did the largest number of new cases begin illness?',['Hour 1 to hour 2','Hour 3 to hour 4','Hour 4 to hour 5','Hour 6 to hour 7'],2,'Hour 4 to hour 5','The tallest bar is at interval start4, with13new onsets, so it represents hours4to5. A peak is an onset pattern, not proof of an exposure time.','disease_curves',curve,['curve']),
 item('Synthetic exact-time case records have earliest onset at hour10 and latest onset at hour13. For every case, the stipulated incubation interval is4to8hours. Assume one shared exposure and use the intersection [latest onset−maximum incubation, earliest onset−minimum incubation]. The only possible exposure opportunity was hours4through5inclusive. What single hour satisfies both intervals? Enter the hour number only.',[],None,'5','The case-compatible shared interval is [13−8,10−4]=[5,6]. Intersecting it with the allowed opportunity [4,5] leaves hour5. These are exact-time records, not estimates inferred from histogram bins.','disease_curves',curve,numeric=True,tolerance=0),
 item('Synthetic onset records show peaks of2cases on day0,5on day3and12on day6, with few onsets between peaks. Investigators supply an approximate3-day generation interval. Which inference is best supported?',['The sequence is compatible with successive transmission generations, but timing alone does not prove the transmission route.','The pattern proves that one food remained continuously contaminated.','The pattern identifies a specific pathogen without laboratory data.','Any repeated peaks rule out person-to-person spread.'],0,'The sequence is compatible with successive transmission generations, but timing alone does not prove the transmission route.','Peaks spaced about one supplied generation interval apart are compatible with propagated spread. Repeated exposure or other processes may also generate peaks, so additional evidence is needed.','disease_curves',curve),
 item('In a fictional outbreak, an infectious agent multiplies in a well, survives in untreated drinking water, and enters people when they swallow that water. No insect intermediary is involved. Which action most directly interrupts the stated vehicle of transmission?',['Remove mosquitoes from nearby plants.','Treat the drinking water with a method validated to remove this agent before consumption.','Change the color of the water-storage tank without changing its contents.','Count reported cases without changing exposure.'],1,'Treat the drinking water with a method validated to remove this agent before consumption.','The water is the inanimate vehicle carrying the agent to susceptible hosts. Validated treatment interrupts that vehicle before ingestion. The stated chain gives no role to an insect vector.','disease_natural_history',chain)
 ],'coverage':['Onset histogram bins','Exact-time exposure-window intersection','Propagated-pattern inference and uncertainty','Vehicle-specific control'],'limitations':['Original synthetic cases; no pathogen matching or memorized incubation facts. Source/image-aware blind verification remains required.']}
 for i in d['items']:
  # Keep numerals and units readable in the actual student-facing prose.
  for key in ['stem','explanation']:
   replacements={'start4':'start 4','with13new':'with 13 new','hours4to5':'hours 4 to 5','hour10':'hour 10','hour13':'hour 13','is4to8hours':'is 4 to 8 hours','hours4through5inclusive':'hours 4 through 5, inclusive','hour5':'hour 5','of2cases':'of 2 cases','day0,5on day3and12on day6':'day 0, 5 on day 3 and 12 on day 6','approximate3-day':'approximate 3-day'}
   for old,new in replacements.items():i[key]=i[key].replace(old,new)
 save('2-investigation-cluster3',d,{'authoring_method':'Original editorial task authoring and independently derived exact-time interval [5,6]∩[4,5]={5}; required independent reviews not yet passed.'})
 for v in[1,2]:
  for g in GROUPS:
   records=[json.load(open(parts/f'{v}-{g[0]}-cluster{n}.json'))for n in range(1,len(CHUNKS[g[0]])+1)]
   combined={'items':[i for r in records for i in r['draft']['items']],'coverage':[c for r in records for c in r['draft'].get('coverage',[])],'limitations':[c for r in records for c in r['draft'].get('limitations',[])]}
   assert len(combined['items'])==25 and sum(i['points']for i in combined['items'])==30
   save(f'{v}-{g[0]}',combined,{'cluster_input_hashes':[r['input_sha256']for r in records]})
if __name__=='__main__':main()
