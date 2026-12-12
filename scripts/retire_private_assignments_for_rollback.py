"""Close private exam exposure before routing traffic to pre-assignment application code.

Old revisions do not understand per-student visibility. Unpublish private papers first;
all attempts, answers and assignment records are retained. Default is read-only.
"""
import argparse
import json
import os
from pathlib import Path
from sqlalchemy import select,text
from sqlalchemy.orm import Session
from app.models.entities import AuditLog,Exam,User


def plan(db):
    return [e for e in db.scalars(select(Exam).where(Exam.published.is_(True)))
            if (e.blueprint or {}).get('target_student_id')]


def retire(db, actor_id):
    actor=db.get(User,actor_id)
    if not actor or actor.role!='admin' or not actor.is_active:
        raise ValueError('An active administrator must authorize rollback retirement')
    rows=plan(db)
    result=[dict(exam_id=e.id,target_student_id=e.blueprint['target_student_id'],published_before=True) for e in rows]
    for exam in rows:
        exam.published=False
        db.add(AuditLog(actor_user_id=actor.id,action='assignment.pre_feature_rollback_retire',
            entity_type='exam',entity_id=str(exam.id),details={'target_student_id':exam.blueprint['target_student_id'],
            'reason':'Prevent private exams becoming public under an older application revision.'}))
    db.commit()
    return result


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--apply',action='store_true');parser.add_argument('--actor-id',type=int,default=8)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if args.apply and os.environ.get('SOPLAT_PROD_WRITE')!='1':
        raise SystemExit('Applying requires SOPLAT_PROD_WRITE=1')
    from scripts.release_rm_station_exam import connect
    engine=connect()
    try:
        with Session(engine) as db:
            if args.apply:
                result=retire(db,args.actor_id)
            else:
                db.execute(text('SET TRANSACTION READ ONLY'))
                result=[dict(exam_id=e.id,target_student_id=e.blueprint['target_student_id']) for e in plan(db)]
            args.output.parent.mkdir(parents=True,exist_ok=True)
            args.output.write_text(json.dumps({'apply':args.apply,'private_papers':result},indent=2))
            print(json.dumps({'apply':args.apply,'private_papers':len(result)}))
    finally:
        engine.dispose()


if __name__=='__main__': main()
