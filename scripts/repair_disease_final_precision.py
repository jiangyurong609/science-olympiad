"""Close denominator, method-credit and cross-question cueing findings."""
import json,time
from pathlib import Path
for v in[1,2]:
 p=Path(f'data/review/disease-2027/exam-drafts/{v}-patterns.json');x=json.loads(p.read_text());(p.parent.parent/'exam-repair'/f'{v}-patterns-before-final-precision-{time.time_ns()}.json').write_bytes(p.read_bytes())
 for i in x['draft']['items']:
  n=i['draft_position_before_condensing']
  if(v,n)==(1,73):i['stem']='Each denominator counts distinct workers initially injury-free and at risk at the start of the month. Each numerator counts distinct workers who sustained a new injury during that month; workers are counted at most once. '+i['stem']
  if(v,n)==(1,75):
   i['stem']=i['stem'].replace('the comparison of the two incidence proportions, including the percentage-point change','an expression that calculates the decrease in incidence proportions in percentage points (evaluating the arithmetic is optional)')
   i['answer']='Calculate 100 × [(20/400) − (8/400)] percentage points; evaluation gives a 3-percentage-point decrease. Further evidence could include several comparable follow-up weeks and verification that exposure opportunities, staffing and ascertainment remained comparable; an appropriate concurrent comparison would also help separate the change from other causes.'
   i['rubric_criteria'][0]='One point for a correct expression for the decrease in percentage points, such as 100 × [(20/400) − (8/400)], or equivalent correct component percentages and subtraction setup. Evaluation is optional; retain this setup point despite a later arithmetic error.'
  if(v,n)==(2,65):
   i.update(stem='A clinic network expects reports from four sites each day. A Friday total is lower than Thursday’s, but two Friday site files are blank. Give (1) one specific data-completeness verification needed before comparing days and (2) how the unresolved missing files could distort the apparent trend.',answer='Check whether each of the four sites submitted a complete Friday report using the same event-date definition, and reconcile late files or explicit zero-case reports. Missing files are not zero cases: omitting sites can reduce received counts and create a spurious apparent decline even if underlying illness occurrence did not decrease.',explanation='Check reporting completeness and comparable dates before inferring a disease trend. Distinguish an explicit zero-case report from no report; delayed or missing site data can make a preliminary count artificially low.',rubric_criteria=['Identifies a specific reporting-completeness or reconciliation check, such as obtaining each missing site file or confirming an explicit zero report for the same period/date definition.','Explains how missing or delayed reports can lower the received total and create an apparent decline without a demonstrated decrease in underlying occurrence.'],coverage=['nonreporting versus zero cases','completeness and timeliness','spurious temporal patterns'])
  if(v,n)==(2,72):
   i['stem']='A synthetic cohort contributes 6,000 disease-free person-years and develops 12 new cases. Calculate the incidence rate as cases per 1,000 person-years. Enter one number rounded to one decimal place.'
 p.write_text(json.dumps(x,indent=2)+'\n')
