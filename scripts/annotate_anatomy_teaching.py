"""Classify one original paper's teaching destinations without changing saved content or grades."""
import argparse,copy,hashlib,json,os
from sqlalchemy import select,text
from sqlalchemy.orm import Session
from app.models.entities import Exam,ExamItem,Question,AuditLog
from app.services.anatomy_coaching import assessment_topic
from app.services.academic_assessment_evidence import question_snapshot
from app.services.student_visibility import classify_exam
from scripts.repair_dp_historical_metadata import protected
from scripts.release_rm_station_exam import connect


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--exam-id',type=int,required=True);p.add_argument('--apply',action='store_true');p.add_argument('--rollback',action='store_true');a=p.parse_args()
 engine=connect();action=f'anatomy_teaching_annotation_20261130_{a.exam_id}'
 with Session(engine)as db:
  db.execute(text('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ'))
  if not a.apply:db.execute(text('SET TRANSACTION READ ONLY'))
  ex=db.get(Exam,a.exam_id);assert ex and ex.event_id==53
  tid=(ex.blueprint.get('generated_original')or{}).get('test_id');assert tid in['ap-2027-regional-evidence-1','ap-2027-regional-evidence-2']
  before=protected(db,ex.id);classification=classify_exam(db,ex);changes=[]
  with db.no_autoflush:
   if a.rollback:
    audit=db.scalar(select(AuditLog).where(AuditLog.action==action).order_by(AuditLog.id.desc()));assert audit
    for c in audit.details['changes']:
     q=db.get(Question,c['id']);assert q.version==c['version']and q.generation_provenance==c['after']
     q.generation_provenance=c['before'];changes.append(c)
   else:
    for n,item in enumerate(db.scalars(select(ExamItem).where(ExamItem.exam_id==ex.id).order_by(ExamItem.position)),1):
     q=db.get(Question,item.question_id);assert q and q.version==item.question_version and question_snapshot(q)==item.snapshot
     prior=copy.deepcopy(q.generation_provenance);after={**prior,'coaching_subtopic':assessment_topic(tid,n,prior['subtopic']),'teaching_topic_annotation':{'question_version':q.version,'revision':'anatomy-teaching-20261130','stem_sha256':hashlib.sha256(q.stem.encode()).hexdigest(),'method':'Curated assessed mechanism and matching course destination; not scientific key approval'}}
     if prior!=after:changes.append({'id':q.id,'version':q.version,'before':prior,'after':after});q.generation_provenance=after
     assert question_snapshot(q)==item.snapshot
  if a.apply:
   assert os.getenv('SOPLAT_PROD_WRITE')=='1'
   db.flush();db.expire_all();assert protected(db,ex.id)==before and classify_exam(db,ex)==classification
   db.add(AuditLog(action=action+('_rollback'if a.rollback else''),entity_type='exam',entity_id=str(ex.id),details={'changes':changes,'protected':before,'source_classification':classification}));db.commit()
  else:db.rollback()
 print(json.dumps({'exam_id':a.exam_id,'changed_annotations':len(changes),'dry_run':not a.apply,'rollback':a.rollback,'protected_unchanged':True}));engine.dispose()
if __name__=='__main__':main()
