"""Retain image-aware machine critiques of immutable audit-repair drafts; no human approval."""
import argparse,base64,copy,hashlib,io,json,os,sys,time
from concurrent.futures import ThreadPoolExecutor,as_completed
from datetime import datetime,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from dotenv import dotenv_values
for key in ['OPENAI_API_KEY','OPENAI_COMPATIBLE_BASE_URL','OPENAI_MODEL']:
    value=dotenv_values('.env').get(key)
    if value:os.environ[key]=value
from PIL import Image
from app.services.model_provider import OpenAICompatibleProvider
from scripts.release_rm_audit_repairs import review_parts, review_payload, review_hash
ROOT=Path.cwd();FOLDER=ROOT/'data/review/rm-audit-fixes-2026-11-29'
def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def prepare(plan):
    reviewed=[];assets={}
    for row in plan['items']:
        if not row.get('changed'):continue
        row=copy.deepcopy(row);row.pop('question_id',None)
        for a in row['snapshot'].get('assets',[]):
            if a.get('sha256'):assets.setdefault(a['sha256'],copy.deepcopy(a))
            if a.get('url','').startswith('data:'):a['url']='inline image '+a['sha256']
        reviewed.append(row)
    payload={'title':plan['title'],'whole_paper_profile':plan['profile'],'instructions':plan['instructions'],'changed_items':reviewed,'figure_order':list(assets)}
    photos=[]
    for a in assets.values():
        url=a.get('url','');raw=base64.b64decode(url.split(',',1)[1]) if url.startswith('data:') else (ROOT/'app'/url.lstrip('/')).read_bytes()
        if a.get('sha256'):assert hashlib.sha256(raw).hexdigest()==a['sha256'],url
        if raw.lstrip().startswith(b'<svg'):
            import cairosvg
            raw=cairosvg.svg2png(bytestring=raw)
        im=Image.open(io.BytesIO(raw)).convert('RGB');im.thumbnail((1300,1300));b=io.BytesIO();im.save(b,format='JPEG',quality=90);photos.append(b.getvalue())
    return payload,photos
SYSTEM='''Audit the supplied revised Science Olympiad Rocks and Minerals Division B practice questions. Check scientific answers and aliases, numerical arithmetic, stimulus sufficiency (student sees stem, presentation, and actual figures), partial-credit criteria, current official scope, correct photograph/diagram pairing and realistic reasoning demand. A synthetic record is a given, not claimed recovered original data. Figures are ordered by figure_order hash; items carry matching sha256. Do not demand identification from photographs alone when the question supplies diagnostic observations. Every scientifically equivalent answer may earn semantic rubric credit; exact aliases are only positive-credit shortcuts. Flag accepted aliases that would wrongly grant full credit to an incomplete answer. The private reference/rubric/provenance is not shown before submission. Only changed_items are supplied, not the entire paper; do not invent missing sections from that subset. The whole-paper count/point profile describes all items. Difficulty is explicitly uncalibrated: do not approve empirical difficulty claims. Return JSON {"passed":bool,"errors":[{"position":int,"issue":str,"fix":str}],"warnings":[str]}. Errors must be concrete scientific/stimulus/grading defects, not stylistic preferences. This is a machine critique, not human expert approval. Exact current scope follows:\n'''
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--only');args=ap.parse_args()
    plans=json.loads((FOLDER/'candidates.json').read_text())['plans'];rules=(ROOT/'docs/season_2027/manual_scope/rocks-and-minerals.md').read_text();provider=OpenAICompatibleProvider()
    out=FOLDER/'review.json';saved=json.loads(out.read_text()) if out.exists() else {'checks':{}}
    work=[]
    for p in plans:
        key=str(p['old_exam_id'] or 'new-13')
        if args.only and key!=args.only:continue
        partitions=review_parts(p)
        for number,part in enumerate(partitions,1):
            part_key=key if len(partitions)==1 else key+'/'+str(number)
            payload,photos=prepare(part);assert payload==review_payload(part);h=review_hash(part);current=saved['checks'].get(part_key,{})
            if current.get('input_sha256')==h and current.get('result',{}).get('passed'):continue
            inputs=FOLDER/'review-inputs';inputs.mkdir(exist_ok=True);(inputs/(h+'-'+str(number)+'.json')).write_text(json.dumps(payload,indent=2)+'\n')
            work.append((part_key,payload,photos,h))
    def run(job):
        key,payload,photos,h=job
        for retry in range(4):
            try:
                result=provider.generate_json_vision(SYSTEM+rules,json.dumps(payload,ensure_ascii=False),photos,mime='image/jpeg',timeout=180).payload
                break
            except Exception as exc:
                if retry==3 or not any(code in str(exc) for code in ['500','502','503','timed out']):raise
                time.sleep(2*(retry+1))
        return key,{'input_sha256':h,'result':result,'model':provider.model,'checked_at':datetime.now(timezone.utc).isoformat()}
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures={pool.submit(run,j):j for j in work}
        for f in as_completed(futures):
            j=futures[f]
            try:key,r=f.result()
            except Exception as exc:key=j[0];r={'input_sha256':j[3],'error':str(exc)[:250]}
            saved['checks'][key]=r;out.write_text(json.dumps(saved,indent=2)+'\n');history=FOLDER/'review-history';history.mkdir(exist_ok=True);(history/(j[3]+'-'+key.replace('/','_')+'-'+str(time.time_ns())+'.json')).write_text(json.dumps(r,indent=2)+'\n');print(key,json.dumps(r.get('result',r.get('error'))),flush=True)
if __name__=='__main__':main()
