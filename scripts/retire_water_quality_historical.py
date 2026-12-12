"""Reversibly retire ONE superseded Water Quality practice paper.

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
FOLDER=ROOT/'data/review/water-quality-2027';OUT=ROOT/'output/academic-expansion-2026-11-29/water-quality'

def archive(db,ex,inventory,audit):
 assert ex.event_id==57 and audit['exam_id']==ex.id
 snapshots=list(db.scalars(select(ExamItem).where(ExamItem.exam_id==ex.id).order_by(ExamItem.position)))
 assert len(snapshots)==len(inventory['items'])==audit['served_items']
 for saved,expected in zip(snapshots,inventory['items']):
  assert all(saved.snapshot.get(k)==v for k,v in expected.items()),'Served paper changed since audit'
 # Editorial retirement is intentionally distinct from a scientific rejection.
 # Require both exact reviewed replacements to be available first.
 from app.services import academic_exam_loader as loader
 from app.services.student_visibility import can_start_new_attempt
 from scripts.release_water_quality_exams import validate_exam, evidence_meta
 from app.models.entities import Event
 suite=json.load(open(FOLDER/'exams.json'))
 report=json.load(open(FOLDER/'exam-review/review.json'))
 event=db.get(Event,57)
 for test in suite['tests']:
  validate_exam(test);evidence_meta(test,suite,report)
  live=[e for e in loader.find_existing(db,event,test['test_id'])if e.published and not(e.blueprint or{}).get('retired')]
  assert len(live)==1 and can_start_new_attempt(db,live[0])[0], 'Both reviewed replacements must be available'
 reason=('Superseded by the reviewed original 2027 marine/estuary Water Quality papers. '
         'This older or partial import has not passed the current exact-content, image and coverage protocol. '
         'It is retained as historical material with all submissions and feedback; this is not a claim that every question is scientifically invalid.')
 assert ex.published,'Already unpublished; inspect current metadata before changing it'
 before={'published':ex.published,'blueprint':copy.deepcopy(ex.blueprint or{})}
 ex.published=False;ex.blueprint={**(ex.blueprint or{}),'retired':True,'retired_reason':reason,'historical_import_audit':'water-quality-editorial-2026-11-30'}
 return{'exam':{'before':before,'after':{'published':False,'blueprint':copy.deepcopy(ex.blueprint)}}}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--exam-id',type=int,required=True);p.add_argument('--apply',action='store_true');p.add_argument('--rollback',action='store_true');p.add_argument('--prod',action='store_true');p.add_argument('--db-url');a=p.parse_args()
 inventory=next(x for x in json.load(open(ROOT/'output/academic-expansion-2026-11-29/inventory.json'))if x['id']==57)
 source=next(x for x in inventory['exams']if x['id']==a.exam_id);assert a.exam_id in {51,63,156,247,358,359,360,361,362,363,364}
 audit={'exam_id':a.exam_id,'served_items':len(source['items'])}
 if a.prod:
  from scripts.release_rm_station_exam import connect
  engine=connect()
 else:assert a.db_url and a.db_url.startswith('sqlite:');engine=create_engine(a.db_url)
 action=f'water_historical_retirement_20261130_{a.exam_id}'
 with Session(engine)as db:
  if a.prod:
   db.execute(text('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ'))
   if not a.apply:db.execute(text('SET TRANSACTION READ ONLY'))
  ex=db.get(Exam,a.exam_id);assert ex and ex.event_id==57;before=protected(db,ex.id)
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
