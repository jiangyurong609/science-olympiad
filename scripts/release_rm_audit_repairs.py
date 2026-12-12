"""Publish one validated immutable repair edition; default read-only, with audited rollback."""
import argparse,base64,copy,hashlib,json,os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from sqlalchemy import select,text
from sqlalchemy.orm import Session
from app.models.entities import AuditLog,Exam,ExamItem,Question,Attempt
from app.services import student_visibility as sv
from app.services.scoring import is_gradeable
from scripts.release_rm_station_exam import connect
ROOT=Path.cwd();FOLDER=ROOT/'data/review/rm-audit-fixes-2026-11-29';ACTION='rm_audit_repair_20261129'
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def input_hash(plan):return digest({'plan':plan,'rules':(ROOT/'docs/season_2027/manual_scope/rocks-and-minerals.md').read_text()})
def check_plan(plan):
    points=sum(float(i['snapshot']['answer_spec']['points']) for i in plan['items'])
    assert points==plan['profile']['points'] and len(plan['items'])==plan['profile']['questions']
    id_points=sum(float(i['snapshot']['answer_spec']['points']) for i in plan['items'] if i['provenance'].get('category')=='identify')
    assert abs(id_points/points-plan['profile']['identification_point_share'])<1e-9
    assert 0.3<=id_points/points<=0.5
    assert plan['duration_minutes']==50 and plan['profile']['strict_timer'] is True
    assert [i['position'] for i in plan['items']]==list(range(1,len(plan['items'])+1))
    seen=set()
    for i in plan['items']:
        s=i['snapshot'];assert s['stem'] and is_gradeable(s['question_type'],s['answer_spec']),i['position']
        assert i['provenance'].get('topic_tags') and s.get('citations'),i['position']
        assert (i['provenance'].get('original') and i['provenance'].get('answer_computed_from')),i['position']
        key=(s['stem'],tuple(a.get('sha256') for a in s.get('assets',[])))
        assert key not in seen,('duplicate task',i['position']);seen.add(key)
    return {'questions':len(plan['items']),'points':points}
def review_parts(plan):
    return [plan] if len([i for i in plan['items'] if i.get('changed')])<=30 else [dict(plan,items=plan['items'][n:n+16]) for n in range(0,len(plan['items']),16)]
def review_payload(plan):
    reviewed=[];assets={}
    for row in plan['items']:
        if not row.get('changed'):continue
        row=copy.deepcopy(row);row.pop('question_id',None)
        for a in row['snapshot'].get('assets',[]):
            if a.get('sha256'):assets.setdefault(a['sha256'],copy.deepcopy(a))
            if a.get('url','').startswith('data:'):a['url']='inline image '+a['sha256']
        reviewed.append(row)
    return {'title':plan['title'],'whole_paper_profile':plan['profile'],'instructions':plan['instructions'],'changed_items':reviewed,'figure_order':list(assets)}
def review_hash(part):
    return digest({'payload':review_payload(part),'rules':(ROOT/'docs/season_2027/manual_scope/rocks-and-minerals.md').read_text()})
def require_review(plan):
    key=str(plan['old_exam_id'] or 'new-13');saved=json.loads((FOLDER/'review.json').read_text())['checks'];parts=review_parts(plan)
    for n,part in enumerate(parts,1):
        r=saved.get(key if len(parts)==1 else key+'/'+str(n),{})
        assert r.get('input_sha256')==review_hash(part) and r.get('result',{}).get('passed') and not r.get('result',{}).get('errors'),('Unresolved or stale critique',key,n)
    calibration=json.loads((FOLDER/'grading-calibration.json').read_text())
    assert calibration.get('plan_hashes',{}).get(key)==input_hash(plan) and calibration.get('passed'), 'Missing/stale grading calibration'
def live_assets(plan,*,upload=False):
    import httpx
    from concurrent.futures import ThreadPoolExecutor
    assets={a['sha256']:a for i in plan['items'] for a in i['snapshot'].get('assets',[])}
    keys={}
    if upload:
        from scripts.build_rm_expanded_mocks import store_inline_assets
        adapted={'items':[{'assets':[a for a in i['snapshot'].get('assets',[]) if a.get('url','').startswith('data:')]} for i in plan['items']]}
        keys=store_inline_assets(adapted,namespace='rm-audit-2027')
        manifest=FOLDER/'asset-storage.json';known=json.load(open(manifest)) if manifest.exists() else {};known.update(keys);manifest.write_text(json.dumps(known,indent=2)+'\n')
    def check(pair):
        sha,a=pair;url=a.get('url','')
        if url.startswith('data:'):
            assert hashlib.sha256(base64.b64decode(url.split(',',1)[1])).hexdigest()==sha
            return
        if a.get('storage_key'):
            from app.services.media_storage import playback_url
            url=playback_url(a['storage_key'])
        elif url.startswith('/static/'):url='https://science-olympiad.com'+url
        else:raise ValueError('Unexpected figure transport')
        r=httpx.get(url,timeout=30);r.raise_for_status()
        assert r.headers.get('content-type','').startswith('image/') and hashlib.sha256(r.content).hexdigest()==sha,url
    with ThreadPoolExecutor(max_workers=6) as pool:list(pool.map(check,assets.items()))
    return keys

def assert_retirement_safe(db, old):
    from app.api.routes import _attempt_expired, _has_saved_answers
    active=db.scalars(select(Attempt).where(Attempt.exam_id==old.id,Attempt.status.in_(['in_progress','content_hold']))).all()
    for attempt in active:
        if not _attempt_expired(attempt) or _has_saved_answers(db,attempt):
            raise ValueError(f'Cannot retire exam {old.id}: attempt {attempt.id} has ongoing or saved work. Provide a visible resumption path before replacing this paper.')

def publish(db,plan,keys, *, audited_snapshots=None):
    check_plan(plan);sha=input_hash(plan);old=db.get(Exam,plan['old_exam_id']) if plan['old_exam_id'] else None
    existing=next((e for e in db.scalars(select(Exam).where(Exam.event_id==61)) if (e.blueprint or {}).get('audit_repair',{}).get('input_sha256')==sha),None)
    if existing:raise ValueError(f'Edition already exists: {existing.id}')
    if old and not old.published:raise ValueError('Prior edition no longer published; inspect current state')
    if old:assert_retirement_safe(db,old)
    if old:
        retained=db.scalars(select(ExamItem).where(ExamItem.exam_id==old.id).order_by(ExamItem.position)).all()
        if audited_snapshots is None:
            baseline=next(e for e in json.load(open(ROOT/'output/rm-mock-audit-2026-11-29/live-exams.json')) if e['id']==old.id);audited_snapshots=[i['snapshot'] for i in baseline['items']]
        expected=audited_snapshots
        assert digest([r.snapshot for r in retained])==digest(expected), 'Source edition changed since audit'
    before={'published':old.published,'blueprint':copy.deepcopy(old.blueprint)} if old else None
    questions=[];snapshots=[]
    for row in plan['items']:
        s=copy.deepcopy(row['snapshot']);provenance=copy.deepcopy(row['provenance']);provenance['spec_sha256']=sha
        for a in s.get('assets',[]):
            if a.get('url','').startswith('data:'):
                a.pop('url');a['storage_key']=keys[a['sha256']]
        q=Question(event_id=61,status='draft',version=1,stem=s['stem'],question_type=s['question_type'],choices=s.get('choices',[]),assets=s.get('assets',[]),answer_spec=s['answer_spec'],explanation=s.get('explanation',''),citations=s.get('citations',[]),concept_id=s.get('concept_id'),estimated_seconds=s.get('estimated_seconds',45),generation_provenance=provenance)
        db.add(q);db.flush();questions.append(q);snapshots.append(s)
    bp=copy.deepcopy(plan.get('blueprint') or {})
    for field in ['retired','replaced_by_exam_id','retired_reason','target_student_id','repair_release']:bp.pop(field,None)
    bp.update(strict_timer=True,instructions=plan['instructions'],question_count=len(questions),total_points=plan['profile']['points'],difficulty_calibration='not_yet_student_calibrated',audit_repair={'input_sha256':sha,'old_exam_id':old.id if old else None},profile=plan['profile'])
    new=Exam(event_id=61,title=plan['title'],duration_minutes=50,question_ids=[q.id for q in questions],published=False,release_class='machine_practice',blueprint=bp)
    db.add(new);db.flush()
    for pos,(q,s) in enumerate(zip(questions,snapshots)):
        db.add(ExamItem(exam_id=new.id,question_id=q.id,question_version=1,position=pos,snapshot=s))
    db.flush();new.disposition=sv.classify_exam(db,new)
    if new.disposition!=sv.DISPOSITION_MACHINE_PRACTICE:raise ValueError('Computed-key gate refused revised paper')
    audit=AuditLog(action=ACTION,entity_type='exam',entity_id=str(new.id),details={'old_exam_id':old.id if old else None,'before':before,'input_sha256':sha,'new_exam_id':new.id,'rollback':f'SOPLAT_PROD_WRITE=1 .venv/bin/python scripts/release_rm_audit_repairs.py rollback --exam-id {new.id} --apply'})
    db.add(audit);db.flush();new.blueprint={**new.blueprint,'audit_repair':{**new.blueprint['audit_repair'],'audit_id':audit.id}}
    new.published=True
    if old:old.published=False;old.blueprint={**old.blueprint,'retired':True,'replaced_by_exam_id':new.id,'retired_reason':'Superseded by audit-revised edition; saved student work retained'}
    db.flush();assert sv.can_start_new_attempt(db,new)[0]
    assert not old or not(set(new.question_ids)&set(old.question_ids))
    return {'exam_id':new.id,'old_exam_id':old.id if old else None,'audit_id':audit.id,'questions':len(questions),'points':plan['profile']['points'],'classification':new.disposition,'rollback':audit.details['rollback']}
def rollback(db,eid):
    new=db.get(Exam,eid);audit=db.get(AuditLog,(new.blueprint or {}).get('audit_repair',{}).get('audit_id')) if new else None
    if not audit or audit.action!=ACTION:raise ValueError('Missing release audit')
    old=db.get(Exam,audit.details['old_exam_id']) if audit.details['old_exam_id'] else None
    if old:old.published=audit.details['before']['published'];old.blueprint=audit.details['before']['blueprint']
    new.published=False;new.blueprint={**new.blueprint,'retired':True,'retired_reason':'Audit revision rollback; work retained'}
    db.add(AuditLog(action=ACTION+'_rollback',entity_type='exam',entity_id=str(eid),details={'restored_exam_id':old.id if old else None}))
    return {'retained_unpublished_exam_id':eid,'restored_exam_id':old.id if old else None}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('command',choices=['check','publish','rollback']);ap.add_argument('--old-exam-id',type=int);ap.add_argument('--exam-id',type=int);ap.add_argument('--apply',action='store_true');args=ap.parse_args()
    plans=json.loads((FOLDER/'candidates.json').read_text())['plans'];plan=next((p for p in plans if p['old_exam_id']==args.old_exam_id),None)
    if args.command=='check':print(json.dumps([dict(old_exam_id=p['old_exam_id'],**check_plan(p)) for p in plans]));return
    if args.command=='publish':
        if plan is None:raise ValueError('Choose an existing candidate')
        check_plan(plan);require_review(plan)
    if args.apply and os.environ.get('SOPLAT_PROD_WRITE')!='1':raise ValueError('Set SOPLAT_PROD_WRITE=1')
    if args.command=='publish' and args.apply and os.environ.get('SOPLAT_PROD_EXPOSE')!='1':raise ValueError('Set SOPLAT_PROD_EXPOSE=1')
    if not args.apply:print(json.dumps({'dry_run':True,'command':args.command,'old_exam_id':args.old_exam_id,'exam_id':args.exam_id}));return
    keys=live_assets(plan,upload=True) if args.command=='publish' else {}
    engine=connect()
    with Session(engine) as db:
        result=publish(db,plan,keys) if args.command=='publish' else rollback(db,args.exam_id);db.commit()
    engine.dispose();folder=ROOT/'output/rm-audit-fixes-2026-11-29';folder.mkdir(exist_ok=True,parents=True);(folder/(args.command+'-'+str(result.get('exam_id',args.exam_id))+'.json')).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
