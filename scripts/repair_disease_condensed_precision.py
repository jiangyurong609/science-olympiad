import json,time
from pathlib import Path
f=Path('data/review/disease-2027');out=f/'exam-repair';BASE='https://archive.cdc.gov/www_cdc_gov/csels/dsepd/ss1978/'
for v in[1,2]:
 for k in['background','investigation','patterns']:
  p=f/'exam-drafts'/f'{v}-{k}.json';x=json.loads(p.read_text());(out/f'{v}-{k}-condensed-precision-before-{time.time_ns()}.json').write_bytes(p.read_bytes())
  for i in x['draft']['items']:
   n=i['draft_position_before_condensing']
   if(v,n)==(1,5):
    i.update(stem='Synthetic weekly clinic reports usually range from4to6. After a new electronic reporting system begins, reports are12,11and13for three weeks. Give (1) one reason this does not yet establish a true increase in population disease occurrence and (2) one appropriate verification step.',answer='The reporting change may have increased ascertainment or changed the case definition, so the count increase alone does not establish increased population occurrence. Verify one relevant element, such as consistent definitions, reporting completeness or whether records represent distinct new cases.',explanation='An apparent increase in reports needs verification against stable definitions and ascertainment before a population trend is inferred.',rubric_criteria=['Identifies a reporting/ascertainment or definition change that could account for the apparent count increase; does not claim an established epidemic from the reports alone.','Proposes any one scientifically appropriate verification or descriptive comparison tied to the limitation, such as checking definitions, completeness, distinct-case linkage, participating sites or the comparable prior baseline.'],figures=[])
   if(v,n)==(1,20):i['stem']='For System A, the selected clinics submit the described alerts routinely on their own initiative, without health-department solicitation. '+i['stem']
   if(v,n)==(1,44):i['answer']='10';i['explanation']='The displayed matrix gives A–C =2SNP differences and A–D =20. Relative separation =20/2=10, a ratio of the supplied genetic distances; it does not establish a transmission source.'
   if(v,n)==(1,71):i['stem']='Each week uses a different group of300 initially disease-free students; the weekly groups do not overlap and each student is counted at most once. '+i['stem']
   if(v,n)==(1,75):i['stem']='Each weekly denominator is a separate, comparable initially disease-free group of400 workers. Each numerator counts distinct people who newly met the case definition during that week. '+i['stem']
   if(v,n)==(2,5):i['science_source']=BASE+'lesson3/section3.html';i['science_sources']=[BASE+'lesson3/section3.html',BASE+'lesson3/section1.html']
   if(v,n)==(2,63):
    text='Reported cases rise from Monday through Wednesday, remain at7on Thursday and decline on Friday; a line graph is suitable for the ordered time pattern.';i['choices'][i['correct_index']]=text;i['answer']=text
   if(v,n)==(2,73):i['stem']='Assume the population size, age distribution and case/reporting definitions remained stable between the stated observations. '+i['stem']
   if any(term in i['stem'].lower()for term in ['relative risk','risk ratio','odds ratio']):
    u=BASE+'lesson3/section5.html'
    if u not in i['science_sources']:i['science_sources'].append(u)
  text=json.dumps(x,ensure_ascii=False)
  for a,b in {'from4to6':'from 4 to 6','are12,11and13for':'are 12, 11 and 13 for','A–C =2SNP':'A–C = 2 SNP','A–D =20':'A–D = 20','separation =20/2=10':'separation = 20 / 2 = 10','of300':'of 300','of400':'of 400','at7on':'at 7 on'}.items():text=text.replace(a,b)
  p.write_text(json.dumps(json.loads(text),indent=2)+'\n')
