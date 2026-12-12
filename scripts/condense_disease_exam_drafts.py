import copy,json,time
from pathlib import Path
f=Path('data/review/disease-2027');out=f/'exam-repair';BASE='https://archive.cdc.gov/www_cdc_gov/csels/dsepd/ss1978/'
remove={1:{15,19,22,31,46,49,55,57,69},2:{19,20,24,32,38,46,52,57,75}}
for v in[1,2]:
 for k,start in [('background',0),('investigation',25),('patterns',50)]:
  p=f/'exam-drafts'/f'{v}-{k}.json';x=json.loads(p.read_text());assert len(x['draft']['items'])==25
  (out/f'{v}-{k}-before-condensing-{time.time_ns()}.json').write_bytes(p.read_bytes())
  for n,i in enumerate(x['draft']['items'],start+1):
   i['draft_position_before_condensing']=n
   if (v,n)in[(1,67),(2,69)]:
    i.update(stem='After an established injury, a rehabilitation program helps affected people regain movement and reduce lasting disability. Which prevention level best describes the stated purpose?',question_type='single_choice',choices=['Primary prevention','Secondary prevention','Tertiary prevention','No prevention because the injury already occurred'],correct_index=2,answer='Tertiary prevention',explanation='Tertiary prevention reduces disability or complications after disease or injury is established. It is distinct from preventing the first event or detecting an early silent condition.',rubric_criteria=[],tolerance=None,science_source='https://stacks.cdc.gov/view/cdc/142637/cdc_142637_DS1.pdf',science_sources=['https://stacks.cdc.gov/view/cdc/142637/cdc_142637_DS1.pdf'],figures=[],teaching_topic='disease_prevention',data_interpretation=True,estimated_seconds_override=20)
   if (v,n)in[(1,72),(2,67)]:
    i.update(stem='A screening program detects a defined condition before symptoms appear, so affected people can receive early evaluation and treatment to stop progression. Which prevention level is the main purpose?',question_type='single_choice',choices=['Primary prevention','Secondary prevention','Tertiary prevention','Surveillance with no preventive purpose'],correct_index=1,answer='Secondary prevention',explanation='Secondary prevention identifies and addresses disease early. The condition is already present but has not yet produced symptoms; this is not prevention of its initial occurrence or rehabilitation of established disability.',rubric_criteria=[],tolerance=None,science_source='https://stacks.cdc.gov/view/cdc/142637/cdc_142637_DS1.pdf',science_sources=['https://stacks.cdc.gov/view/cdc/142637/cdc_142637_DS1.pdf'],figures=[],teaching_topic='disease_prevention',data_interpretation=True,estimated_seconds_override=20)
   if(v,n)==(1,68):i['stem']='Synthetic dormitory records show 16 new cases among 320 initially at-risk people in week 1, and 12 new cases among 240 initially at-risk people in week 2. The periods, case definition and surveillance effort are comparable. '+i['stem'].replace('Using the same dormitory record,','')
  x['draft']['items']=[i for i in x['draft']['items']if i['draft_position_before_condensing']not in remove[v]]
  assert len(x['draft']['items'])==22 and sum(i['points']for i in x['draft']['items'])==26
  x['editorial_revision']='Condensed after whole-paper workload/repetition review; exact source/key and experience reviews still required.';p.write_text(json.dumps(x,indent=2)+'\n')
