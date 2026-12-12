"""Apply concrete independent-review corrections; never edits review verdicts."""
import copy,json,time
from pathlib import Path
from app.services.disease_content import FOLDER

def main():
 folder=FOLDER/'course-repair';folder.mkdir(exist_ok=True)
 def change(slug,edit):
  p=FOLDER/'lesson-drafts'/f'{slug}.json';old=p.read_bytes();x=json.loads(old);edit(x['draft']);x['editorial_repair']='Concrete review2 corrections; still requires fresh independent review.'
  (folder/f'{slug}-curation-before-{time.time_ns()}.json').write_bytes(old);p.write_text(json.dumps(x,indent=2)+'\n')
 def cite(d,url,title):
  if not any(c['url']==url for c in d['citations']):d['citations'].append({'url':url,'title':title})
 def foundations(d):
  d['transfer']['criteria'][0]='Call this an apparent increase in reported visits, not an established epidemic. Reporting changed at the same time; grouping in place and time has not been supplied to establish a cluster.'
  cite(d,'https://archive.cdc.gov/www_cdc_gov/csels/dsepd/ss1978/lesson1/section4.html','CDC: Core Epidemiologic Functions')
 def natural(d):
  for card in d['cards']:
   if card['title']=='Natural history and spectrum':card['body']=card['body'].replace('susceptibility and exposure, subclinical pathologic change, clinical disease, and an outcome such as recovery, disability, or death.','a susceptible person is exposed; if this initiates disease, subclinical pathologic changes occur, followed by clinical disease in some people and an outcome such as recovery, disability, or death.')
   if card['title']=='Break the chain':card['body']=card['body'].replace('crosses a crowded room in short-range droplets','passes between nearby people in short-range droplets').replace('ventilation targets the environment and mode;','reducing close contact and source masking target the stipulated droplet route;')
 def surveillance(d):
  d['checks'][2]['explanation']='For the week-5 signal, week 4 has 4 reports / 4 clinics = 1.00 report per clinic; week 5 has 12 reports / 8 clinics = 1.50 reports per clinic. Compare and communicate this descriptive signal with the participation change, then seek population or case-level information. Reports per clinic do not establish population incidence.'
 def curves(d):
  d['checks'][0]['correct_index']=d['checks'][0]['choices'].index('Hours 2 through 3')
  d['checks'][0]['explanation']='Using the supplied exact onset bounds, [L − M, E − m] = [8 − 6, 5 − 2] = [2, 3] hours. Every stated case could share an exposure in that interval under the supplied incubation model.'
  d['worked_example']['prompt']=d['worked_example']['prompt'].replace('equal one-hour onset bins contain','the following synthetic records give exact onset times in whole hours, with counts of').replace('for hours 0–7.','at exact hours 0–7. This is an exact-time exercise; do not infer exact onsets from a histogram bin start.')
  d['transfer']['prompt']='Treat the explicitly listed hours as exact onset times, not interval labels. '+d['transfer']['prompt']
  cite(d,'https://archive.cdc.gov/www_cdc_gov/csels/dsepd/ss1978/lesson1/section11.html','CDC: Epidemic Disease Occurrence and Curve Patterns')
  d['limitations']=[v for v in d['limitations']if 'source'not in v.lower()or'not diagnostic'in v.lower()]
 def descriptive(d):
  d['cards'].append({'title':'Read a subdivided exposure table','body':'Synthetic illness records are divided by venue and food exposure. Each row lists ill and well attendees: Venue A exposed, 6 ill and 14 well; Venue A unexposed, 2 ill and 18 well; Venue B exposed, 8 ill and 12 well; Venue B unexposed, 4 ill and 16 well. Each exposure group has 20 attendees. Read the illness and denominator from compatible cells in the same venue and exposure group. For Venue B unexposed attendees, risk = 4 / (4 + 16) = 20%. A venue label identifies a subgroup; its counts must not be swapped with another venue’s denominator.'})
  d['transfer']['prompt']+=' Using the synthetic subdivided table in the teaching card, also give the numerator, denominator and incidence proportion for Venue B unexposed attendees.'
  d['transfer']['criteria'].append('Venue B unexposed: 4 ill among 4 + 16 = 20 at-risk attendees, so 4 / 20 = 0.20 = 20%; read all cells within that subgroup.')
 def molecular(d):
  cite(d,'https://wwwnc.cdc.gov/eid/article/7/3/01-7303_article','CDC original PulseNet molecular-subtyping paper, 2001')
  cite(d,'https://www.cdc.gov/pulsenet/php/wgs/index.html','CDC: About Whole Genome Sequencing')
  cite(d,'https://stacks.cdc.gov/view/cdc/146307/cdc_146307_DS1.pdf','CDC: Whole-genome SNP analysis')
  for c in d['cards']:
   if c['title']=='PulseNet connects laboratories':c['body']+=' PulseNet now uses whole-genome sequencing as its standard; PFGE remains important for understanding historical fingerprint records.'
  d['limitations']=[v for v in d['limitations']if 'not directly'in v or 'source'not in v.lower()]
 def causality(d):
  d['citations']=[c for c in d['citations']if 'PMC2595276/fullTextXML'not in c['url']]
  dedup={c['url']:c for c in d['citations']};d['citations']=list(dedup.values())
  cite(d,'https://www.igaciencia.org/crecexpo/koch/yjbm00143-0072.pdf','Alfred S. Evans (1976), original Yale article, verified PDF mirror; Table 13')
  cite(d,'https://gdt.gradepro.org/app/handbook/handbook.html','GRADE Handbook')
 def prevention(d):
  for c in d['cards']:
   c['body']=c['body'].replace('Optional primordial prevention acts even earlier by preventing risk conditions from emerging, such as safer neighborhood design. ','')
   c['body']=c['body'].replace('Period prevalence is people who had the condition at any time during an interval divided by the appropriate interval population.','Period prevalence is people who had the condition at any time during an interval divided by the average or mid-interval population, unless the problem supplies another appropriate denominator.')
 for slug,edit in [('foundations',foundations),('natural-history',natural),('surveillance-process',surveillance),('curves',curves),('descriptive',descriptive),('molecular',molecular),('causality',causality),('prevention',prevention)]:change(slug,edit)
if __name__=='__main__':main()
