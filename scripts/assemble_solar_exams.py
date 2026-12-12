"""Assemble retained original Solar clusters into two unpublished specifications."""
import copy,json,random
from app.services.solar_content import ROOT,FOLDER,datasets
from scripts.build_solar_exam_sections import CLUSTERS,PHOTO_KEYS,PHOTO_NOTES,figure
from scripts.curate_solar_papers import curate

def photo_record(kind,variant):
 key=PHOTO_KEYS[kind][variant-1];record=json.load(open(FOLDER/'photo-candidates'/(key+'.json')))
 # Retain original acquisition/workflow records privately. Grading needs the
 # scientific context, not stale candidate-review statuses or filesystem paths.
 return {**{k:record[k]for k in ['nasa_id','source_url','sha256','width','height','title','description','attribution']},'processing_context':PHOTO_NOTES[key]}

def main():
 tests=[]
 for v in [1,2]:
  if not all((FOLDER/'exam-drafts'/f'{v}-{c[0]}-{c[1]}.json').exists()for c in CLUSTERS):continue
  tid=f'solar-2027-evidence-{v}';items=[];scenarios=[]
  for category,key,slugs,kinds,focus in CLUSTERS:
   draft=json.load(open(FOLDER/'exam-drafts'/f'{v}-{category}-{key}.json'))['draft'];assert len(draft['items'])==5
   figures={k:figure(k,v)for k in kinds};positions=[];sid=tid+'-'+category+'-'+key
   for original in draft['items']:
    i={k:copy.deepcopy(original[k])for k in ['stem','question_type','choices','correct_index','answer','explanation','points','rubric_criteria','tolerance','science_source','science_sources','tier','data_interpretation','figures','teaching_topic','coverage']};pos=len(items)+1;positions.append(pos)
    if i['question_type']!='short_answer':i['rubric_criteria']=[]
    if i['question_type']=='single_choice':
     answer=i['choices'][i['correct_index']];assert i['answer']==answer;random.Random(tid+str(pos)).shuffle(i['choices']);i['correct_index']=i['choices'].index(answer)
    i['science_sources']=list(dict.fromkeys([i['science_source'],*i['science_sources']]))
    own=[figures[k]for k in i['figures']]
    i.update(position=pos,topic=i['teaching_topic'],kind=category+'-'+key,scenario=sid,section={'concept':'Concepts and instruments','math':'Calculator-free reasoning','written':'Explain the evidence','visual':'Images and data'}[category],assets=own,accepted=[i['answer']]if i['question_type']=='short_answer'else[],rubric=('One point per independent requested component; accept scientifically equivalent reasoning and preserve correct method despite later arithmetic error. '+' '.join(i['rubric_criteria']))if i['question_type']=='short_answer'else'Full points for the correct selection or numeric result. Numeric-only fields score the result; no written-method credit is promised.',grading_context={'figure_data':{k:datasets(v+1)[k]for k in i['figures']if not k.startswith('photo_')},'image_source_records':{k:photo_record(k,v)for k in i['figures']if k.startswith('photo_')},'criteria':i['rubric_criteria'],'reference_sources':i['science_sources']},key_value=i['answer'],ask='evidence'if i['data_interpretation']else'concept',tiebreaker=pos in[55,45,85],estimated_seconds=65 if i['question_type']=='short_answer'else 25,spec={'original':True,'variant':v,'level':'regional','coverage':i['coverage'],'cluster_focus':focus})
    items.append(i)
   scenarios.append({'scenario':sid,'kind':category+'-'+key,'items':positions,'figure_no':None,'data':{k:datasets(v+1)[k]for k in kinds if not k.startswith('photo_')},'figures':figures})
  assert len(items)==85 and sum(i['points']for i in items)==195
  items,curation=curate(items,v,tid)
  for scene in scenarios:
   children=[i for i in items if i['scenario']==scene['scenario']]
   scene['items']=[i['position']for i in children]
   used={a['sha256']for i in children for a in i['assets']}
   scene['figures']={k:a for k,a in scene['figures'].items()if a['sha256']in used}
   scene['data']={k:d for k,d in scene['data'].items()if k in scene['figures']}
  counts={q:sum(i['question_type']==q for i in items)for q in ['single_choice','numeric','short_answer']}
  total=sum(i['points']for i in items);long_count=sum(i['points']==3 for i in items);two_count=sum(i['points']==2 for i in items);brief_count=sum(i['question_type']=='short_answer'and i['points']==1 for i in items)
  ties=[next(i['position']for i in items if i.get('draft_position_before_condensing')==old)for old in[55,49]]+[60]
  instructions=('50 minutes; team of up to two. NO CALCULATORS. Two 8.5 × 11-inch reference sheets, information on both sides; sheets may be laminated or in taped/sealed protectors, with no affixed annotations or labels. '
   f"60 questions, {total} points: {counts['single_choice']} choice questions, 11 numeric responses, {brief_count} brief answers worth one point each, {long_count} written responses worth three points each"+(f', and {two_count} focused responses worth two points each. 'if two_count else'. ')+
   'Required figures appear beside each item. Charts are explicitly synthetic; separate exercises describe independent model systems unless a shared system is stated. Spacecraft images retain source credits and processing context. '
   'Exact fractions or radical forms are accepted in written answers. Give each requested component in multi-point responses for partial credit. One-point answers and numeric fields score the requested result. '
   f'Tiebreakers: questions {ties[0]}, {ties[1]} and {ties[2]}, in that order. The server timer continues while away and locks responses at the deadline.')
  work=sum(i['estimated_seconds']for i in items)
  tests.append({'test_id':tid,'title':f'Solar System B 2027: Habitability Evidence Paper {v}',
   'duration_minutes':50,'strict_timer':True,'level':'regional','instructions':instructions,
   'items':items,'scenarios':scenarios,'curation':curation,
   'profile':{'items':60,'total_points':total,'concept_items':22,'math_items':20,'explanation_items':5,'visual_items':13,
    'choice_items':counts['single_choice'],'numeric_items':counts['numeric'],'brief_answer_items':brief_count,'three_point_written_items':long_count,'two_point_written_items':two_count,
    'short_answer_items':counts['short_answer'],'data_interpretation_questions':sum(i['data_interpretation']for i in items),
    'items_with_displayed_figures':sum(bool(i['assets'])for i in items),
    'format_basis':f'BullSO 2026 Invitational Solar System B: actual 13-page test, cover and 2-page image sheet inspected; original has 85 questions/195 points. This original 2027 adaptation has 60 questions/{total} points, with shared images/data, substantial calculator-free reasoning and written answers. Repetition was removed to accommodate the written workload within 50 minutes. Prior-rotation objects, missions and unverified keys are not adopted.'},
   'timing_target':{'estimated_work_seconds':work,'checking_reserve_seconds':3000-work,'reading_included':True,
    'allowance_definition':'Editorial estimates include reading, ordinary figure interpretation, reasoning and entry: 25 seconds per choice/numeric response, 35 per brief answer and 65 per three-component response and 50 per two-component response. The remaining time allows slower tasks, navigation and checking. These are design estimates, not empirical student timing.',
    'student_calibrated':False},'human_sme_approved':False})
 suite={'meta':{'generator_version':'solar-evidence-2027-v2','rules_path':'docs/season_2027/manual_scope/solar-system.md','subject':'Solar System B','method_credit':True},'tests':tests}
 current=FOLDER/'exams.json'
 if current.exists():
  import hashlib
  history=FOLDER/'assembly-history';history.mkdir(exist_ok=True);raw=current.read_bytes();(history/(hashlib.sha256(raw).hexdigest()+'.json')).write_bytes(raw)
 (FOLDER/'exams.json').write_text(json.dumps(suite,indent=1)+'\n');print(json.dumps({'papers':len(tests),'items':[len(t['items'])for t in tests],'points':[sum(i['points']for i in t['items'])for t in tests]}))
if __name__=='__main__':main()
