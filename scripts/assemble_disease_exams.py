"""Assemble six original domain drafts into two unpublished 66-item specifications."""
import copy,json,random
from app.services.disease_content import ROOT,FOLDER,asset,datasets
from scripts.build_disease_exam_sections import GROUPS

def main():
 tests=[]
 for v in[1,2]:
  tid=f'disease-2027-regional-evidence-{v}';items=[];scenarios=[]
  for domain,title,slugs,kinds,scope in GROUPS:
   draft=json.load(open(FOLDER/'exam-drafts'/f'{v}-{domain}.json'))['draft'];assert len(draft['items'])==22
   figures={k:asset(k,v+1,private=True)for k in kinds};positions=[]
   for original in draft['items']:
    i=copy.deepcopy(original);pos=len(items)+1;positions.append(pos);images=[figures[k]for k in i['figures']]
    if i['question_type']=='single_choice':
     answer=i['choices'][i['correct_index']];assert i['answer']==answer;random.Random(tid+str(pos)).shuffle(i['choices']);i['correct_index']=i['choices'].index(answer)
    i['science_sources']=list(dict.fromkeys([i['science_source'],*i['science_sources']]))
    i.update(position=pos,topic=i['teaching_topic'],kind=domain,scenario=tid+'-'+domain,section=title,assets=images,accepted=[i['answer']]if i['question_type']=='short_answer'else[],rubric=('One point per independent criterion. Accept equivalent scientifically correct reasoning. '+' '.join(i['rubric_criteria']))if i['question_type']=='short_answer'else'One point for the correct selection or numeric result. Numeric-only fields do not award written-method credit.',grading_context={'figure_data':{k:datasets(v+1)[k]for k in i['figures']},'criteria':i['rubric_criteria'],'reference_sources':i['science_sources']},key_value=i['answer'],ask='evidence'if i['data_interpretation']else'concept',tiebreaker=pos in[22,44,66],estimated_seconds=i.get('estimated_seconds_override',25 if i['points']==1 else 60),spec={'original':True,'variant':v,'level':'regional','coverage':i['coverage']})
    items.append(i)
   scenarios.append({'scenario':tid+'-'+domain,'kind':domain,'items':positions,'figure_no':None,'data':{k:datasets(v+1)[k]for k in kinds},'figures':figures})
  assert len(items)==66 and sum(i['points']for i in items)==78
  assert [sum(i['points']for i in items if i['kind']==g[0])for g in GROUPS]==[26,26,26]
  tests.append({'test_id':tid,'title':f'Disease Detectives B 2027: Regional Investigation Paper {v}','duration_minutes':50,'strict_timer':True,'level':'regional','instructions':'50 minutes; team of up to two. One 8.5 × 11-inch sheet with information on both sides and two Class II calculators. No affixed labels or multiple reference sheets. 66 questions, 78 points: Background & Surveillance, 26; Outbreak Investigation, 26; Patterns, Control & Prevention, 26. Required figures appear beside each item. All case data and molecular patterns are synthetic educational models. Clinical/incubation details needed for inference are supplied; pathogen matching is not tested. Write the requested setup, evidence and result for partial credit. Numeric-only fields score the result in requested units/precision. Preselected tiebreakers: questions 22, 44 and 66, in that order. The server timer keeps running while away and locks responses at the deadline.','items':items,'scenarios':scenarios,'profile':{'items':66,'total_points':78,'domains':3,'points_by_domain':[26,26,26],'one_point_items':54,'two_point_written_items':12,'data_interpretation_questions':sum(i['data_interpretation']for i in items),'items_with_displayed_figures':sum(bool(i['assets'])for i in items),'format_basis':'BullSO2026 Invitational Disease Detectives B own cover and actual response pages inspected:17pages,76MC,20matching terms and54writtenpoints. Original papers emphasize shared-data interpretation and concise explanations. Past keys and advanced/off-scope items are not syllabus authority.'},'timing_target':{'estimated_work_seconds':sum(i['estimated_seconds']for i in items),'reading_included':True,'checking_reserve_seconds':3000-sum(i['estimated_seconds']for i in items),'allowance_definition':'Editorial allowances include reading, ordinary figure interpretation, calculation/reasoning and entry: 25 seconds per objective/numeric task, 20 seconds for concise prevention classifications, and 60 seconds per written response. The remaining time is the buffer for navigation, re-reading, calculator delays, slower items and checking. It is not additional work or time outside the 50-minute limit. These are design estimates, not empirical calibration.','student_calibrated':False},'human_sme_approved':False})
 suite={'meta':{'generator_version':'disease-regional-2027-v2','rules_path':'docs/season_2027/manual_scope/disease-detectives.md','subject':'Disease Detectives B','method_credit':True},'tests':tests};(FOLDER/'exams.json').write_text(json.dumps(suite,indent=1)+'\n');print(json.dumps({'papers':2,'items':[66,66],'points':[78,78],'private_assets':len({a['sha256']for t in tests for i in t['items']for a in i['assets']})}))
if __name__=='__main__':main()
