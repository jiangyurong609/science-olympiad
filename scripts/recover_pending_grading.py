"""Prepare judgments read-only, then audit and apply them to an unchanged submission.

No answers, response revisions, deadlines, or submission manifests are rewritten.
Default is read-only. Applying/rolling back requires --apply and SOPLAT_PROD_WRITE=1.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
from datetime import datetime,timezone
from sqlalchemy import select,text
from sqlalchemy.orm import Session
from app.models.entities import Attempt,AttemptSubmission,AuditLog,ExamItem,RemediationCase,Response,User
from app.services.answer_grading import grade_attempt_overrides
from app.services.scoring import finalize_attempt


def fingerprint(db, attempt):
    responses=db.scalars(select(Response).where(Response.attempt_id==attempt.id).order_by(Response.question_id)).all()
    items=db.scalars(select(ExamItem).where(ExamItem.exam_id==attempt.exam_id).order_by(ExamItem.position)).all()
    submission=db.scalar(select(AttemptSubmission).where(AttemptSubmission.attempt_id==attempt.id))
    value=dict(attempt_id=attempt.id,exam_id=attempt.exam_id,user_id=attempt.user_id,
               submitted_at=str(attempt.submitted_at),deadline_at=str(attempt.deadline_at),
               responses=[dict(id=r.id,qid=r.question_id,answer=r.answer,confidence=r.confidence,
                               sequence=r.sequence_number,seconds=r.time_spent_seconds) for r in responses],
               items=[dict(id=i.id,question_id=i.question_id,version=i.question_version,snapshot=i.snapshot) for i in items],
               submission_hash=submission.manifest_hash if submission else None)
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def prepare(db, attempt_id):
    attempt=db.get(Attempt,attempt_id)
    if not attempt or not attempt.submitted_at or attempt.score is not None:
        raise ValueError('Expected an existing submitted attempt waiting for grading')
    before=fingerprint(db,attempt)
    pending={r.question_id for r in db.scalars(select(Response).where(Response.attempt_id==attempt.id))
             if (r.diagnostic or {}).get('grading_pending')}
    overrides=grade_attempt_overrides(db,attempt)
    missing=sorted(pending-set(overrides))
    result=dict(attempt_id=attempt.id,exam_id=attempt.exam_id,user_id=attempt.user_id,fingerprint=before,
                prepared_at=datetime.now(timezone.utc).isoformat(),overrides=overrides,pending_before=len(pending),
                missing_question_ids=missing,complete=not missing)
    if fingerprint(db,attempt)!=before:
        raise ValueError('Submission changed during preparation')
    return result


def apply(db, prepared, actor_id):
    actor=db.get(User,actor_id)
    attempt=db.scalar(select(Attempt).where(Attempt.id==prepared['attempt_id']).with_for_update())
    if not actor or actor.role!='admin' or not actor.is_active:
        raise ValueError('Recovery requires an active admin actor')
    if not prepared.get('complete') or not attempt or attempt.score is not None or fingerprint(db,attempt)!=prepared['fingerprint']:
        raise ValueError('Prepared grades are incomplete, outdated, or already applied')
    previous=dict(status=attempt.status,score=attempt.score,max_score=attempt.max_score,
        responses=[dict(id=r.id,is_correct=r.is_correct,points_awarded=r.points_awarded,diagnostic=r.diagnostic)
                   for r in db.scalars(select(Response).where(Response.attempt_id==attempt.id))],
        remediation_ids=list(db.scalars(select(RemediationCase.id).where(RemediationCase.attempt_id==attempt.id))))
    db.add(AuditLog(actor_user_id=actor.id,action='attempt.admin_grading_recovery',entity_type='attempt',entity_id=str(attempt.id),
        details={'fingerprint':prepared['fingerprint'],'old_state':previous,'pending_count':prepared['pending_before'],
                 'reason':'Owner reported a submitted exam waiting for grading; recover the unchanged saved submission using the corrected grading path.'}))
    finalize_attempt(db,attempt,submission_kind='grading_retry',overrides={int(k):tuple(v) for k,v in prepared['overrides'].items()},defer_ungraded_short=True)
    if fingerprint(db,attempt)!=prepared['fingerprint']:
        raise RuntimeError('Immutable submission changed unexpectedly')
    return dict(attempt_id=attempt.id,score=attempt.score,max_score=attempt.max_score,status=attempt.status,
                previous=previous,fingerprint=prepared['fingerprint'])


def rollback(db, record, actor_id):
    attempt=db.scalar(select(Attempt).where(Attempt.id==record['attempt_id']).with_for_update())
    actor=db.get(User,actor_id)
    if not actor or actor.role!='admin' or fingerprint(db,attempt)!=record['fingerprint']:
        raise ValueError('Rollback identity or submission mismatch')
    if attempt.score!=record['score'] or attempt.status!=record['status']:
        raise ValueError('Grades changed since recovery; refuse to overwrite later work')
    previous=record['previous']
    for state in previous['responses']:
        response=db.get(Response,state['id'])
        response.is_correct=state['is_correct'];response.points_awarded=state['points_awarded'];response.diagnostic=state['diagnostic']
    for case in db.scalars(select(RemediationCase).where(RemediationCase.attempt_id==attempt.id)):
        if case.id not in previous['remediation_ids']:
            case.status='void_content_correction'
    attempt.status=previous['status'];attempt.score=previous['score'];attempt.max_score=previous['max_score']
    db.add(AuditLog(actor_user_id=actor.id,action='attempt.admin_grading_recovery.rollback',entity_type='attempt',entity_id=str(attempt.id),details={'fingerprint':record['fingerprint']}))
    db.commit()
    return dict(attempt_id=attempt.id,rolled_back=True)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--attempt-id',type=int);parser.add_argument('--actor-id',type=int,default=8)
    parser.add_argument('--prepare',type=Path);parser.add_argument('--grades',type=Path);parser.add_argument('--rollback',type=Path)
    parser.add_argument('--apply',action='store_true');parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.apply and os.environ.get('SOPLAT_PROD_WRITE')!='1':
        raise SystemExit('Applying requires SOPLAT_PROD_WRITE=1')
    from scripts.release_rm_station_exam import connect
    engine=connect()
    try:
        with Session(engine) as db:
            if not args.apply:
                db.execute(text('SET TRANSACTION READ ONLY'))
            if args.prepare:
                from app.core.config import get_settings
                settings=get_settings()
                # Read the ready runtime's matching endpoint/model/secret pair;
                # a provider migration must not leave recovery on stale credentials.
                runtime=json.loads(subprocess.check_output(['gcloud','run','services','describe','soplat-web','--region=us-central1','--project=video-agent-493605','--format=json'],text=True))
                env={entry['name']:entry for entry in runtime['spec']['template']['spec']['containers'][0]['env']}
                key_ref=env['OPENAI_API_KEY']['valueFrom']['secretKeyRef']
                settings.openai_api_key=subprocess.check_output(['gcloud','secrets','versions','access',key_ref['key'],'--secret='+key_ref['name'],'--project=video-agent-493605'],text=True).strip()
                settings.openai_compatible_base_url=env['OPENAI_COMPATIBLE_BASE_URL']['value'];settings.openai_model=env['OPENAI_MODEL']['value']
                result=prepare(db,args.attempt_id)
                args.prepare.parent.mkdir(parents=True,exist_ok=True);args.prepare.write_text(json.dumps(result,indent=2))
                result={k:v for k,v in result.items() if k!='overrides'}
            elif args.rollback and args.apply:
                result=rollback(db,json.loads(args.rollback.read_text()),args.actor_id)
            elif args.grades and args.apply:
                result=apply(db,json.loads(args.grades.read_text()),args.actor_id)
            else:
                attempt=db.get(Attempt,args.attempt_id)
                result=dict(attempt_id=attempt.id,status=attempt.status,score=attempt.score,max_score=attempt.max_score,fingerprint=fingerprint(db,attempt))
            args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2))
            print(json.dumps({k:v for k,v in result.items() if k!='previous'}))
    finally:
        engine.dispose()


if __name__=='__main__': main()
