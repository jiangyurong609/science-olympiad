"""Assemble two original65-question100-point papers; no approval/publication."""
import copy,hashlib,json,math,random
from app.services.remote_sensing_content import ROOT,FOLDER,asset,datasets
from app.services.remote_sensing_coaching import LABELS
from app.services.scientific_text import ensure_readable
from scripts.build_remote_sensing_exam_sections import CLUSTERS,scene_assets
from scripts.format_remote_course_copy import readable


def main():
 tests=[]
 for v in[1,2]:
  assert all((FOLDER/'exam-drafts'/f'{v}-{c[0]}-{c[1]}.json').exists()for c in CLUSTERS),'Complete both papers before assembly'
  tid=f'remote-sensing-2027-evidence-{v}';items=[];scenarios=[];photos,contexts=scene_assets(v)
  for category,key,slugs,kinds,types,points,focus in CLUSTERS:
   d=json.load(open(FOLDER/'exam-drafts'/f'{v}-{category}-{key}.json'))['draft'];assert len(d['items'])==5
   assert[i['points']for i in d['items']]==points and[i['question_type']for i in d['items']]==types
   figures={k:photos[k]if k in photos else asset(k,v+1,private=True)for k in kinds};scene=tid+'-'+category+'-'+key
   for original in d['items']:
    i=copy.deepcopy(original);assert i['teaching_topic']in LABELS
    for field in ['stem','answer','explanation']:i[field]=readable(i[field])if i['question_type']!='numeric'or field!='answer'else i[field]
    i['choices']=[readable(s)for s in i['choices']];i['rubric_criteria']=[readable(s)for s in i['rubric_criteria']]
    if i['question_type']=='numeric':assert math.isfinite(float(i['answer']))and math.isfinite(float(i['tolerance']))and float(i['tolerance'])>=0
    i['science_sources']=list(dict.fromkeys([i['science_source'],*i['science_sources']]))
    i['assets']=[copy.deepcopy(figures[k])for k in i['figures']]
    for number,(figure_key,figure)in enumerate(zip(i['figures'],i['assets']),1):
     figure['label']=f'Figure {number} · {figure_key}'
     if figure['kind']!='photo':figure['note']='Original synthetic exercise; use the displayed values, labels and conditions stated in the question.'
    i['accepted']=[i['answer']]if i['question_type']=='short_answer'else[]
    if i['question_type']=='short_answer':
     i['rubric_criteria']=[s if s.lower().startswith('1 point:')else'1 point: '+s for s in i['rubric_criteria']]
     rubric='One point per independent requested component; accept scientifically equivalent reasoning. '+' '.join(i['rubric_criteria'])
    else:i['rubric_criteria']=[];rubric='Full credit for the requested numeric result in the stated units and precision.'if i['question_type']=='numeric'else'Full credit for the correct selection.'
    i.update(topic='remote_concepts'if category=='concepts'else'remote_data_analysis',coaching_topic=i['teaching_topic'],kind=category+'-'+key,scenario=scene,section='Part I · Remote-sensing concepts'if category=='concepts'else'Part II · Images, maps and data',rubric=rubric,key_value=i['answer'],ask='evidence'if category=='data'else'concept',tiebreaker=False,estimated_seconds=25 if i['question_type']=='single_choice'else 40 if i['question_type']=='numeric'else 55 if i['points']==2 else 80,spec={'original':True,'variant':v+1,'paper_number':v,'level':'regional','coverage':i['coverage'],'cluster_focus':focus},grading_context={'figure_data':{k:datasets(v+1)[k]for k in i['figures']if k not in photos},'image_source_records':{k:contexts[k]for k in i['figures']if k in photos},'criteria':i['rubric_criteria'],'reference_sources':i['science_sources']})
    items.append(i)
   scenarios.append({'scenario':scene,'kind':category+'-'+key,'items':[],'figure_no':None,'data':{k:datasets(v+1)[k]for k in kinds if k not in photos},'figures':figures})
  for n,i in enumerate(items,1):
   i['position']=n;i['tiebreaker']=n in[25,45,65]
   if i['question_type']=='single_choice':
    answer=i['choices'][i['correct_index']];assert answer==i['answer'];random.Random(tid+str(n)).shuffle(i['choices']);i['correct_index']=i['choices'].index(answer)
  for s in scenarios:s['items']=[i['position']for i in items if i['scenario']==s['scenario']]
  assert len(items)==65 and sum(i['points']for i in items)==100
  assert sum(i['points']for i in items if i['kind'].startswith('concepts-'))==30
  assert sum(i['points']for i in items if i['kind'].startswith('data-'))==70
  assert all(i['data_interpretation']for i in items if i['kind'].startswith('data-'))
  counts={t:sum(i['question_type']==t for i in items)for t in['single_choice','numeric','short_answer']};assert counts=={'single_choice':40,'numeric':10,'short_answer':15}
  instructions=('50 minutes; team of up to two. One three-ring binder of any size with information attached using its rings, two Class II calculators, two rulers and two protractors are permitted. '
   '65 questions, 100 points: 30 remote-sensing concepts and70 image/map/data interpretation. Twelve marked choice questions earn2points each; the other28choices and ten numeric questions earn1point each; eleven concise written responses earn2points each and four earn4points each. '
   'Give each requested written component; scientifically equivalent answers are accepted. Correct method can earn a requested method component despite a later arithmetic error. Numeric fields score only the requested result in the stated units and precision. '
   'Original model figures are labelled synthetic; NASA scenes retain source credits and verified context. Do not infer an image’s acquisition details, physical scale or historical change rate unless the stimulus supplies that evidence. '
   'Only the listed2027DivisionB missions and quantitative equations are assessed. Physics calculations use the wave equation, Wien’s law or radar-altimetry range; ordinary map and data arithmetic is also used. '
   'Tiebreakers are questions25,45and65, in that order. The server timer continues while away and locks responses at the deadline.')
  work=sum(i['estimated_seconds']for i in items);tests.append({'test_id':tid,'title':f'Remote Sensing B 2027: Map and Image Evidence Paper {v}','duration_minutes':50,'strict_timer':True,'level':'regional','instructions':readable(instructions),'items':items,'scenarios':scenarios,'profile':{'items':65,'total_points':100,'concept_points':30,'data_points':70,'written_two_component_items':11,'written_four_component_items':4,**counts,'format_basis':'The retained2026Rickards DivisionB paper has63numbered entries,109points and50minutes. This original uses comparable separate-response entry burden while correcting the old paper’s concept-heavy balance to the2027manual30/70weight. Raw counts are not difficulty or timing calibration.'},'timing_target':{'estimated_work_seconds':work,'checking_reserve_seconds':3000-work,'reading_included':True,'student_calibrated':False,'allowance_definition':'Editorial estimate including reading/entry:25seconds per choice,40per numeric,55per two-component and80per four-component response. Remaining margin is for checking and slower tasks; not empirically calibrated.'},'human_sme_approved':False})
 suite={'meta':{'generator_version':'remote-sensing-evidence-2027-v1','rules_path':'docs/season_2027/manual_scope/remote-sensing.md','subject':'Remote Sensing B','method_credit':True},'tests':tests};ensure_readable(suite);target=FOLDER/'exams.json'
 if target.exists():
  raw=target.read_bytes();h=FOLDER/'assembly-history';h.mkdir(exist_ok=True);(h/(hashlib.sha256(raw).hexdigest()+'.json')).write_bytes(raw)
 target.write_text(json.dumps(suite,indent=1)+'\n');print(json.dumps({'papers':2,'items':[65,65],'points':[100,100],'concept_data_weights':[30,70]}))
if __name__=='__main__':main()
