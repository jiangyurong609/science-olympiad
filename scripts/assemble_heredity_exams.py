"""Freeze twelve draft sections into two unpublished exact-content review specifications."""
import base64,copy,json,random
from app.services.heredity_content import ROOT,FOLDER,asset,datasets
from app.services.heredity_images import chromosome_photo,ROWS
from scripts.build_heredity_exam_sections import GROUPS

TITLES={'mendel':'Mendelian crosses and pedigrees','division':'Division and chromosome evidence','dna':'DNA structure, replication and mutation','expression':'Gene expression and protein synthesis','population':'Population change and Hardy–Weinberg models','pcr':'PCR design and experimental controls'}

def main():
 tests=[]
 for variant in[1,2]:
  tid=f'heredity-2027-regional-evidence-{variant}';items=[];scenarios=[]
  for domain,count,singles,kinds,slugs,scope in GROUPS:
   draft=json.load(open(FOLDER/'exam-drafts'/f'{variant}-{domain}.json'))['draft'];assert len(draft['items'])==count
   figures={kind:asset(kind,variant+1)for kind in kinds};positions=[]
   for original in draft['items']:
    i=copy.deepcopy(original);position=len(items)+1;positions.append(position);assets=[]
    # A comparison with the karyotype model needs both images on the active item.
    if i.get('photo_key')=='exam-spread':i['figures']=['division']
    for kind in i['figures']:
     fig=figures[kind];assets.append({**fig,'url':'data:image/png;base64,'+base64.b64encode((ROOT/fig['file']).read_bytes()).decode()})
    photo_context=None
    if i.get('photo_key'):
     photo=chromosome_photo(i['photo_key']);assets.append({**photo,'url':'data:image/jpeg;base64,'+base64.b64encode((ROOT/photo['file']).read_bytes()).decode()});photo_context=ROWS[i['photo_key']][2]
    if i['question_type']=='single_choice':
     answer=i['choices'][i['correct_index']];assert i['answer']==answer;random.Random(tid+str(position)).shuffle(i['choices']);i['correct_index']=i['choices'].index(answer)
    i['science_sources']=list(dict.fromkeys([i['science_source'],*i['science_sources']]))
    i.update(position=position,topic=i['teaching_topic'],kind=domain,scenario=tid+'-'+domain,section=TITLES[domain],assets=assets,accepted=[i['answer']]if i['question_type']=='short_answer'else[],rubric='One point per independent criterion. Accept equivalent scientific wording and methods. '+' '.join(i['rubric_criteria']),grading_context={'figure_data':{k:datasets(variant+1)[k]for k in i['figures']},'photo_observations':photo_context,'criteria':i['rubric_criteria'],'reference_sources':i['science_sources']},key_value=i['answer'],ask='evidence'if i['data_interpretation']else'concept',tiebreaker=position in[13,26,40],estimated_seconds=25 if i['points']==1 else {11:90,13:90,24:60,26:45,38:45,40:45,52:45,54:30,65:90,67:60,78:90,80:30}[position],spec={'original':True,'variant':variant,'level':'regional','coverage':i['coverage']})
    items.append(i)
   # Questions name their diagrams by type. Multiple different figures can
   # occur in one domain; inventing one shared figure number would mislabel them.
   scenarios.append({'scenario':tid+'-'+domain,'kind':domain,'items':positions,'figure_no':None,'data':{k:datasets(variant+1)[k]for k in kinds},'figures':figures})
  assert len(items)==80 and sum(i['points']for i in items)==92
  assert [sum(i['points']for i in items if i['kind']==g[0])for g in GROUPS]==[15,15,16,16,15,15]
  tests.append({'test_id':tid,'title':f'Heredity B 2027: Regional Evidence Paper {variant}','duration_minutes':50,'strict_timer':True,'level':'regional','instructions':'50 minutes; team of up to two. One double-sided 8.5 × 11-inch reference sheet and two Class II calculators. 80 questions, 92 points across all six Regional domains. Each item displays its required figures; diagrams are named by type. Show requested calculations and evidence for written partial credit; numeric-only fields score the result in requested units. Preselected tiebreakers: questions 13, 26 and 40 in that order. Original diagrams and synthetic experiments are educational models. CDC photographs are unchanged historical chromosome imagery; do not infer clinical outcomes. The server timer continues while away and locks answers at the deadline.','items':items,'scenarios':scenarios,'profile':{'items':80,'total_points':92,'domains':6,'points_by_domain':[15,15,16,16,15,15],'one_point_items':68,'two_point_written_items':12,'data_interpretation_questions':sum(i['data_interpretation']for i in items),'items_with_displayed_figures':sum(bool(i['assets'])for i in items),'format_basis':'Inspected Rickards Invitational Division B 2026 export: 80 mixed questions across 16 pages, with objective and written tasks. Prior advanced trivia and keys do not establish the 2027 Regional syllabus or scientific truth. Original figures use separate course/exam data.'},'timing_target':{'estimated_work_seconds':2420,'reading_included':True,'checking_reserve_seconds':580,'allowance_definition':'The 25-second objective allowances and task-specific written allowances include reading, interpreting the displayed stimulus and entering a response. The remaining 580 seconds are for checking and delays; this is not student calibration.','student_calibrated':False},'human_sme_approved':False})
 suite={'meta':{'generator_version':'heredity-regional-2027-v3','rules_path':'docs/season_2027/manual_scope/heredity.md','subject':'Heredity B','method_credit':True},'tests':tests};(FOLDER/'exams.json').write_text(json.dumps(suite,indent=1)+'\n');print(json.dumps({'papers':2,'items':[80,80],'points':[92,92],'private_assets':len({a['sha256']for t in tests for i in t['items']for a in i['assets']})}))

if __name__=='__main__':main()
