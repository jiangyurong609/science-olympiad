"""Assemble original Circuit Lab papers from retained clusters; no DB writes."""
import copy,json,random,time
from app.services.circuit_lab_content import ROOT,FOLDER
from app.services.circuit_lab_models import records
from scripts.build_circuit_lab_exam_sections import figures_for
from app.services.scientific_text import ensure_readable

def main():
 outline=json.load(open(FOLDER/'course-outline.json'));tests=[]
 for v in[1,2]:
  tid=f'circuit-lab-2027-evidence-{v}';items=[];scenarios=[]
  for chapter,l in enumerate([l for l in outline['lessons'] if l['level']=='regional'],1):
   d=json.load(open(FOLDER/'exam-drafts'/f"{v}-{l['slug']}.json"))['draft'];figures=figures_for(l['slug'],v);scene=tid+'-'+l['slug'];positions=[]
   for authored in d['items']:
    i=copy.deepcopy(authored);position=len(items)+1;i.update(position=position,topic='circuit_lab_'+l['slug'].replace('-','_'),kind=l['slug'],scenario=scene,section=f'Section {chapter} · '+l['title'],assets=[figures[k]for k in i['figures']],rubric='One point for each of the two explicitly requested components; accept scientifically equivalent reasoning and unambiguous minor spelling errors.'if i['question_type']=='short_answer'else'Correct selection or requested numeric result.',grading_context={'criteria':i['rubric_criteria'],'reference_sources':i['science_sources'],'figure_data':records(v).get(l['slug'],{})},key_value=i['answer'],ask='evidence'if i['data_interpretation']else'concept',tiebreaker=position in[28,52,60],estimated_seconds=65 if i['question_type']=='short_answer'else 40 if i['question_type']=='numeric'else 25,spec={'original':True,'variant':v,'level':'regional','coverage':i['coverage']})
    if i['question_type']=='single_choice':
     answer=i['answer'];random.Random(tid+str(position)).shuffle(i['choices']);i['correct_index']=i['choices'].index(answer);i['rubric_criteria']=[]
    elif i['question_type']=='numeric':i['rubric_criteria']=[]
    i.setdefault('accepted',[]);items.append(i);positions.append(position)
   scenarios.append({'scenario':scene,'kind':l['slug'],'items':positions,'figure_no':None,'data':records(v).get(l['slug'],{}),'figures':figures})
  counts={k:sum(i['question_type']==k for i in items)for k in ['single_choice','numeric','short_answer']};assert counts=={'single_choice':36,'numeric':9,'short_answer':15}and len(items)==60 and sum(i['points']for i in items)==75
  work=sum(i['estimated_seconds']for i in items)
  instructions=('50 minutes; team of up to two. Two Class III calculators and organized paper references are permitted. '
   '60 entries, 75 points: 36 choice questions and 9 numeric results worth 1 point each; 15 short explanations worth 2 points each. '
   'Each written question requests two components, worth 1 point each. Scientifically equivalent reasoning and unambiguous minor spelling variations are accepted. Numeric fields score the requested result in the stated units. '
   'This is a Regional written-only rehearsal. Its 50-minute allocation is a practice choice, not the official written-time split. At an official tournament, the whole event lasts about 50 minutes with a physical practical worth 25–50% and written test worth 50–75%. '
   'These diagrams and supplied measurements are original idealized models. This online paper awards no physical practical, construction, meter-handling or combined event score. Prepare practical skills separately using supervised isolated low-power DC equipment. '
   'State/Nationals Kirchhoff-law calculations are excluded; historical attribution to Kirchhoff remains included. '
   'Tiebreakers: questions 28, 52 and 60, in that order. The server timer continues while away; saved responses are submitted automatically after the deadline and late edits are blocked.')
  tests.append({'test_id':tid,'title':f'Circuit Lab B 2027: Circuits and Logic Paper {v}','duration_minutes':50,'strict_timer':True,'level':'regional','instructions':instructions,'items':items,'scenarios':scenarios,'profile':{'items':60,'total_points':75,**counts,'two_component_written':15,'physical_practical_credit_awarded':False,'combined_event_score':False,'format_basis':'Retained UT2021 Regional B:60 scored main entries in four sections including six multipart free responses; another UT Regional B:64 main entries including nine free responses and a practical. Original written-only papers use60 entries with circuit, meter and logic clusters. Historical practical time split is not a2027 rule.'},'timing_target':{'estimated_work_seconds':work,'checking_reserve_seconds':3000-work,'reading_included':True,'student_calibrated':False,'allowance_definition':'Editorial estimate:25seconds per choice,40per numeric,65per two-component explanation including reading/entry. Not observed student timing.'},'human_sme_approved':False})
 suite={'meta':{'generator_version':'circuit_lab-evidence-2027-v1','rules_path':outline['rules'],'subject':'Circuit Lab B','method_credit':True},'tests':tests};ensure_readable(suite);p=FOLDER/'exams.json'
 if p.exists():history=FOLDER/'assembly-history';history.mkdir(exist_ok=True);(history/(str(time.time_ns())+'.json')).write_bytes(p.read_bytes())
 p.write_text(json.dumps(suite,indent=1)+'\n');print(json.dumps({'papers':2,'items':60,'points':75}))
if __name__=='__main__':main()
