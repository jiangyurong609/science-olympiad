"""Tag saved freshwater evidence and retire demonstrably incomplete imports.

Never edit ExamItem snapshots, answer keys, attempts or responses. Default dry-run;
--rollback restores the exact preceding metadata. One historical paper per command.
"""
import argparse,copy,hashlib,json,os
from pathlib import Path
from sqlalchemy import create_engine,select,text
from sqlalchemy.orm import Session
from app.models.entities import AuditLog,Question,Exam,ExamItem,Attempt,Response
from scripts.release_rm_condensed_course import fingerprint
ROOT=Path(__file__).resolve().parent.parent
FOLDER=ROOT/'data/review/dp-condensed-2026-11-29'
OUT=ROOT/'output/dp-condensed-2026-11-29'

def protected(db,eid):
 return {cls.__tablename__:fingerprint(list(db.scalars(query.order_by(cls.id)))) for cls,query in [
  (ExamItem,select(ExamItem).where(ExamItem.exam_id==eid)),
  (Attempt,select(Attempt).where(Attempt.exam_id==eid)),
  (Response,select(Response).join(Attempt,Attempt.id==Response.attempt_id).where(Attempt.exam_id==eid))]}

def annotate(db,eid,rows):
 changes=[]
 for row in rows:
  if row['exam_id']!=eid or not row['topic']:continue
  q=db.get(Question,row['question_id']);assert q and q.version==row['version']
  assert hashlib.sha256(q.stem.encode()).hexdigest()==row['stem_sha256'],'Question changed since topic audit'
  before=copy.deepcopy(q.generation_provenance or {})
  if before.get('subtopic')==row['topic']:continue
  after={**before,'subtopic':row['topic'],'teaching_topic_annotation':{'revision':'freshwater-2026-11-29','method':'Classification by saved question content and paper context; not scientific key approval','stem_sha256':row['stem_sha256']}}
  changes.append({'question_id':q.id,'before':before,'after':after});q.generation_provenance=after
 return {'questions':changes}

def archive(db,ex,reason):
 before={'published':ex.published,'blueprint':copy.deepcopy(ex.blueprint or {})}
 assert ex.published,'Paper already unpublished; inspect state'
 ex.published=False;ex.blueprint={**(ex.blueprint or {}),'retired':True,'retired_reason':reason,'historical_import_audit':'freshwater-2026-11-29'}
 return {'exam':{'before':before,'after':{'published':False,'blueprint':copy.deepcopy(ex.blueprint)}}}

def label(ex,title):
 before=ex.title;ex.title=title
 return {'title':{'before':before,'after':title}}

def restore(db,ex,details):
 if details.get('title'):
  c=details['title'];assert ex.title==c['after'],'Later source title exists';ex.title=c['before']
 for c in details.get('questions',[]):
  q=db.get(Question,c['question_id']);assert q.generation_provenance==c['after'],'Later topic annotation exists'
  q.generation_provenance=c['before']
 if details.get('exam'):
  c=details['exam'];assert ex.published==c['after']['published'] and ex.blueprint==c['after']['blueprint'],'Later exam metadata exists'
  ex.published=c['before']['published'];ex.blueprint=c['before']['blueprint']

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['tag','archive','label']);p.add_argument('--exam-id',type=int,required=True);p.add_argument('--apply',action='store_true');p.add_argument('--rollback',action='store_true');p.add_argument('--prod',action='store_true');p.add_argument('--db-url');a=p.parse_args()
 assert a.exam_id in [266,374,436,438]
 if a.action=='archive':assert a.exam_id in [374,436]
 if a.action=='label':assert a.exam_id in [374,436,438]
 rows=json.load(open(FOLDER/'historical-topics.json'))['rows']
 reasons={374:'Incomplete text-only import: 55 served items worth 191 points versus the 231-point source; visual tasks omitted. Historical submissions retained. Not a complete paper for new attempts.',436:'Import fidelity failure: repeated source questions in served positions 24–28 and 29–33; source labels the last calculation DIV C ONLY. Retained for historical submissions; removed from new Division B practice.'}
 titles={374:'Dynamic Planet — SSSS Freshwater Paper (archived incomplete import)',436:'Dynamic Planet B/C — UT Regional 2023 (archived import)',438:'Dynamic Planet B — Rickards Invitational, November 2021 (89-question excerpt)'}
 if a.prod:
  from scripts.release_rm_index_mineral_lesson import connect
  eng=connect()
 else:
  assert a.db_url and a.db_url.startswith('sqlite:');eng=create_engine(a.db_url)
 action=f'dp_historical_{a.action}_20261129_{a.exam_id}'
 with Session(eng) as db:
  if a.prod:db.execute(text('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ'))
  if a.prod and not a.apply:db.execute(text('SET TRANSACTION READ ONLY'))
  ex=db.get(Exam,a.exam_id);assert ex and ex.event_id==58
  before=protected(db,ex.id)
  with db.no_autoflush:
   if a.rollback:
    audit=db.scalar(select(AuditLog).where(AuditLog.action==action).order_by(AuditLog.id.desc()));assert audit
    restore(db,ex,audit.details);details={'restored_audit_id':audit.id}
   elif a.action=='tag':details=annotate(db,ex.id,rows)
   elif a.action=='archive':details=archive(db,ex,reasons[ex.id])
   else:details=label(ex,titles[ex.id])
  result={'action':action,'rollback':a.rollback,'dry_run':not a.apply,'question_annotations':len(details.get('questions',[])),'protected':before,'exam_id':ex.id,'reason':reasons.get(ex.id) if a.action=='archive' else None}
  if a.apply:
   if a.prod:assert os.getenv('SOPLAT_PROD_WRITE')=='1' and os.getenv('SOPLAT_PROD_EXPOSE')=='1'
   db.flush();db.expire_all();assert before==protected(db,ex.id),'Protected student work or exam snapshot changed'
   db.add(AuditLog(action=action+('_rollback' if a.rollback else ''),entity_type='exam',entity_id=str(ex.id),details={**details,'protected':before}));db.commit()
  else:db.rollback()
 eng.dispose();print(json.dumps(result),flush=True)
 (OUT/f"historical-{a.action}-{a.exam_id}-{'rollback' if a.rollback else 'release' if a.apply else 'plan'}.json").write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
