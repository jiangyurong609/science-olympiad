"""Exercise the operational semantic grader on full, incomplete, blank and irrelevant answers."""
import json,os,sys,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from dotenv import dotenv_values
for key in ['OPENAI_API_KEY','OPENAI_COMPATIBLE_BASE_URL','OPENAI_MODEL']:
    value=dotenv_values('.env').get(key)
    if value:os.environ[key]=value
from app.services.answer_grading import grade_single
from scripts.release_rm_audit_repairs import FOLDER,input_hash

def main():
    plans=json.loads((FOLDER/'candidates.json').read_text())['plans'];cases=[]
    for p in plans:
        key=str(p['old_exam_id'] or 'new-13');changed=[i for i in p['items'] if i.get('changed') and len(i['snapshot']['answer_spec'].get('rubric_criteria',[]))>=2]
        selected=changed[:1]+changed[-1:]
        if p['old_exam_id'] is None:selected+=[i for i in changed if i['position'] in [81,85]]+ [i for i in changed if 'habit' in i['provenance'].get('topic_tags',[])[0] or i['provenance'].get('item_spec',{}).get('data',{}).get('growth_records')]
        for row in {i['position']:i for i in selected}.values():
            s=row['snapshot'];criteria=s['answer_spec']['rubric_criteria'];maximum=float(s['answer_spec']['points']);name=key+'/Q'+str(row['position'])
            partial = s['answer_spec']['answer'].split(':',1)[0] if criteria[0]=='Identify a valid distinguishing property' else criteria[0]
            for variant,answer in [('full',s['answer_spec']['answer']),('partial',partial),('blank',''),('irrelevant','Bananas orbit Jupiter because of purple music.')]:
                cases.append((name+'/'+variant,s,answer,variant,maximum))
    prior_path=FOLDER/'grading-calibration.json'
    prior=json.loads(prior_path.read_text()) if prior_path.exists() else {}
    if prior:
        history=FOLDER/'calibration-history';history.mkdir(exist_ok=True);(history/(str(time.time_ns())+'.json')).write_text(json.dumps(prior,indent=2)+'\n')
    output={'plan_hashes':{str(p['old_exam_id'] or 'new-13'):input_hash(p) for p in plans},'cases':[],'passed':False}
    def run(case):
        name,s,answer,kind,maximum=case
        old=next((c for c in prior.get('cases',[]) if c.get('name')==name and c.get('student_answer')==answer and c.get('passed')),None) if prior.get('plan_hashes',{}).get(name.split('/')[0])==output['plan_hashes'].get(name.split('/')[0]) else None
        if old:return old
        try:
            for attempt in range(4):
                try:correct,points,diagnostic=grade_single(s,{'text':answer});break
                except Exception as exc:
                    if attempt==3:raise
                    time.sleep(2)
            passed=points==maximum if kind=='full' else 0<points<maximum if kind=='partial' else points==0
            return {'name':name,'kind':kind,'points':points,'max_points':maximum,'passed':passed,'diagnostic':diagnostic,'student_answer':answer}
        except Exception as exc:return {'name':name,'passed':False,'error':str(exc)[:220]}
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures=[pool.submit(run,c) for c in cases]
        for f in as_completed(futures):
            r=f.result();output['cases'].append(r);(FOLDER/'grading-calibration.json').write_text(json.dumps(output,indent=2)+'\n');print(r['name'],r.get('points',r.get('error')),r['passed'],flush=True)
    output['passed']=bool(output['cases']) and all(c['passed'] for c in output['cases']);(FOLDER/'grading-calibration.json').write_text(json.dumps(output,indent=2)+'\n')
    print('passed',output['passed'],flush=True)
if __name__=='__main__':main()
