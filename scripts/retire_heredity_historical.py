"""Reversibly retire ONE audited prior-rotation or incomplete Heredity import.

Dry-run by default. Snapshots, questions, attempts, responses and grades are never
changed. Rollback restores exact publication metadata with drift protection.
"""
import argparse,copy,json,os
from pathlib import Path
from sqlalchemy import create_engine,select,text
from sqlalchemy.orm import Session
from app.models.entities import AuditLog,Exam,ExamItem
from scripts.repair_dp_historical_metadata import protected,restore
ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/'data/review/heredity-2027';OUT=ROOT/'output/academic-expansion-2026-11-29/heredity'

def archive(db,ex,inventory,audit):
 assert ex.event_id==55 and audit['exam_id']==ex.id
 snapshots=list(db.scalars(select(ExamItem).where(ExamItem.exam_id==ex.id).order_by(ExamItem.position)))
 assert len(snapshots)==len(inventory['items'])==audit['served_items']
 for saved,expected in zip(snapshots,inventory['items']):
  assert all(saved.snapshot.get(k)==v for k,v in expected.items()),'Served paper changed since audit'
 assert audit['counts']['outside_scope']>0,'No demonstrated scope issue'
 reason=('Historical paper replaced in the main practice path by current-scope original Regional papers. '
         f"The served-content audit flagged {audit['counts']['outside_scope']} item(s) outside the exhaustive 2027 scope; "
         'saved submissions and feedback are retained. The audit does not establish image or answer-key fidelity.')
 assert ex.published,'Already unpublished; inspect current metadata before changing it'
 before={'published':ex.published,'blueprint':copy.deepcopy(ex.blueprint or{})}
 ex.published=False;ex.blueprint={**(ex.blueprint or{}),'retired':True,'retired_reason':reason,'historical_import_audit':'heredity-2026-11-30','heredity_scope_audit_sha256':audit['input_sha256']}
 return{'exam':{'before':before,'after':{'published':False,'blueprint':copy.deepcopy(ex.blueprint)}}}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--exam-id',type=int,required=True);p.add_argument('--apply',action='store_true');p.add_argument('--rollback',action='store_true');p.add_argument('--prod',action='store_true');p.add_argument('--db-url');a=p.parse_args()
 inventory=next(x for x in json.load(open(ROOT/'output/academic-expansion-2026-11-29/inventory.json'))if x['id']==55)
 source=next(x for x in inventory['exams']if x['id']==a.exam_id);assert a.exam_id not in[36,309]
 audit=json.load(open(FOLDER/'historical-scope'/f'{a.exam_id}.json'))
 if a.prod:
  from scripts.release_rm_station_exam import connect
  engine=connect()
 else:assert a.db_url and a.db_url.startswith('sqlite:');engine=create_engine(a.db_url)
 action=f'heredity_historical_retirement_20261130_{a.exam_id}'
 with Session(engine)as db:
  if a.prod:
   db.execute(text('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ'))
   if not a.apply:db.execute(text('SET TRANSACTION READ ONLY'))
  ex=db.get(Exam,a.exam_id);assert ex and ex.event_id==55;before=protected(db,ex.id)
  with db.no_autoflush:
   if a.rollback:
    prior=db.scalar(select(AuditLog).where(AuditLog.action==action).order_by(AuditLog.id.desc()));assert prior
    restore(db,ex,prior.details);details={'restored_audit_id':prior.id}
   else:details=archive(db,ex,source,audit)
  result={'exam_id':ex.id,'dry_run':not a.apply,'rollback':a.rollback,'protected':before,'reason':ex.blueprint.get('retired_reason')}
  if a.apply:
   if a.prod:assert os.getenv('SOPLAT_PROD_WRITE')=='1'and os.getenv('SOPLAT_PROD_EXPOSE')=='1'
   db.flush();db.expire_all();assert before==protected(db,ex.id)
   db.add(AuditLog(action=action+('_rollback'if a.rollback else''),entity_type='exam',entity_id=str(ex.id),details={**details,'protected':before}));db.commit()
  else:db.rollback()
 engine.dispose();OUT.mkdir(exist_ok=True);(OUT/f"{'prod'if a.prod else'local'}-historical-{a.exam_id}-{'rollback'if a.rollback else'release'if a.apply else'plan'}.json").write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
