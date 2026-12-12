"""Assemble original Botany papers from retained clusters; no DB writes."""
import copy,json,random,time
from app.services.botany_content import ROOT,FOLDER,records
from scripts.build_botany_exam_sections import figures_for
from app.services.scientific_text import ensure_readable

def main():
 outline=json.load(open(FOLDER/'course-outline.json'));tests=[]
 for v in[1,2]:
  tid=f'botany-2027-evidence-{v}';items=[];scenarios=[]
  for chapter,l in enumerate(outline['lessons'],1):
   d=json.load(open(FOLDER/'exam-drafts'/f"{v}-{l['slug']}.json"))['draft'];figures=figures_for(l['slug'],v);scene=tid+'-'+l['slug'];positions=[]
   for authored in d['items']:
    i=copy.deepcopy(authored);position=len(items)+1;i.update(position=position,topic='botany_'+l['slug'].replace('-','_'),kind=l['slug'],scenario=scene,section=f'Section {chapter} · '+l['title'],assets=[figures[k]for k in i['figures']],rubric='One point for each of the two explicitly requested components; accept scientifically equivalent reasoning and unambiguous minor spelling errors.'if i['question_type']=='short_answer'else'Correct selection or requested numeric result.',grading_context={'criteria':i['rubric_criteria'],'reference_sources':i['science_sources'],'figure_data':records(v)[l['slug']]},key_value=i['answer'],ask='evidence'if i['data_interpretation']else'concept',tiebreaker=position in[32,60,64],estimated_seconds=65 if i['question_type']=='short_answer'else 40 if i['question_type']=='numeric'else 25,spec={'original':True,'variant':v,'level':'regional','coverage':i['coverage']})
    if i['question_type']=='single_choice':
     answer=i['answer'];random.Random(tid+str(position)).shuffle(i['choices']);i['correct_index']=i['choices'].index(answer);i['rubric_criteria']=[]
    elif i['question_type']=='numeric':i['rubric_criteria']=[]
    i.setdefault('accepted',[]);items.append(i);positions.append(position)
   scenarios.append({'scenario':scene,'kind':l['slug'],'items':positions,'figure_no':None,'data':records(v)[l['slug']],'figures':figures})
  counts={k:sum(i['question_type']==k for i in items)for k in ['single_choice','numeric','short_answer']};assert counts=={'single_choice':40,'numeric':8,'short_answer':16}and len(items)==64 and sum(i['points']for i in items)==80
  work=sum(i['estimated_seconds']for i in items)
  instructions=('50 minutes; team of up to two. Two Class II calculators and one 8.5 × 11-inch double-sided reference sheet are permitted. '
   '64 entries,80 points:40 choice questions and8 numeric results worth1 point each;16 short explanations worth2 points each. '
   'Written questions ask for two components; each can earn1 point. Scientifically equivalent reasoning and unambiguous minor spelling variations are accepted. Numeric fields score the requested result in the stated units. '
   'Micrographs are real stained sections with retained source credits; stain colors are preparation choices. No physical scale is implied when no scale bar is supplied. Diagrams and experimental records marked synthetic are original practice models. '
   'The paper assesses biological reasoning from supplied images and data; actual microscope operation and live specimen handling require separate in-person practice. '
   'Tiebreakers: questions32,60 and64, in that order. The server timer continues while away; saved responses are submitted automatically after the deadline and late edits are blocked.')
  tests.append({'test_id':tid,'title':f'Botany B 2027: Plant Structure and Evidence Paper {v}','duration_minutes':50,'strict_timer':True,'level':'regional','instructions':instructions,'items':items,'scenarios':scenarios,'profile':{'items':64,'total_points':80,**counts,'two_component_written':16,'physical_microscope_credit_awarded':False,'format_basis':'Retained UT2023Invitational B:49mainentries73points; UT2022Regional B:54mainentries65points plus multipart responses. Original papers use64separateentries, actual different micrographs, anatomy/physiology/data clusters and bounded explanations; count is not timing calibration.'},'timing_target':{'estimated_work_seconds':work,'checking_reserve_seconds':3000-work,'reading_included':True,'student_calibrated':False,'allowance_definition':'Editorial estimate:25seconds per choice,40pernumeric,65per two-component explanation including reading/entry. Not observed student timing.'},'human_sme_approved':False})
 suite={'meta':{'generator_version':'botany-evidence-2027-v1','rules_path':outline['rules'],'subject':'Botany B','method_credit':True},'tests':tests};ensure_readable(suite);p=FOLDER/'exams.json'
 if p.exists():history=FOLDER/'assembly-history';history.mkdir(exist_ok=True);(history/(str(time.time_ns())+'.json')).write_bytes(p.read_bytes())
 p.write_text(json.dumps(suite,indent=1)+'\n');print(json.dumps({'papers':2,'items':64,'points':80}))
if __name__=='__main__':main()
