"""Publish the reviewed cycle lesson as a new immutable edition; retain every saved response."""
import argparse,copy,json,os
from pathlib import Path
from sqlalchemy import create_engine,select,func,text
from sqlalchemy.orm import Session
from app.models.entities import Lesson,LessonVersion,LessonProgress,Course,CourseVersion,AuditLog
from scripts.release_botany_course import FOLDER,OUT,validate
from scripts.release_rm_condensed_course import fingerprint
ACTION='botany_cycles_edition_20261201';SLUG='botany-core-2027-global-cycles'
def run(db,plan,undo=False):
 l=db.scalar(select(Lesson).where(Lesson.slug==SLUG,Lesson.event_id==56));assert l and l.status=='published';course=db.get(Course,13);assert course.event_id==l.event_id
 ids=list(db.scalars(select(LessonVersion.id).where(LessonVersion.lesson_id==l.id)));before_versions=fingerprint(list(db.scalars(select(LessonVersion).where(LessonVersion.id.in_(ids)).order_by(LessonVersion.id))))
 progress=list(db.scalars(select(LessonProgress).where(LessonProgress.lesson_id==l.id).order_by(LessonProgress.id)));pids=[p.id for p in progress];before_progress=fingerprint(progress)
 if undo:
  audit=db.scalar(select(AuditLog).where(AuditLog.action==ACTION).order_by(AuditLog.id.desc()));assert audit
  details=audit.details;assert l.current_version==details['new_version']and course.current_version==details['new_course_version'],'A later edition exists'
  for k,v in details['old_lesson_metadata'].items():setattr(l,k,v)
  course.current_version=details['old_course_version'];result={'rolled_back':True,'lesson_id':l.id,'restored_version':l.current_version,'retained_new_edition':details['new_version']}
 else:
  validate(plan);spec=next(s for s in plan['lessons']if s['slug']==SLUG);oldplan=json.load(open(FOLDER/'course-before-cycle-revision.json'));oldspec=next(s for s in oldplan['lessons']if s['slug']==SLUG)
  current=db.scalar(select(LessonVersion).where(LessonVersion.lesson_id==l.id,LessonVersion.version==l.current_version));assert current.content==oldspec['blocks']and current.citations==oldspec['citations'],'Current edition changed since the retained baseline'
  metadata={k:copy.deepcopy(getattr(l,k))for k in ['current_version','disposition_version','estimated_minutes','summary']};oldcv=course.current_version
  n=(db.scalar(select(func.max(LessonVersion.version)).where(LessonVersion.lesson_id==l.id))or 0)+1
  db.add(LessonVersion(lesson_id=l.id,version=n,content=spec['blocks'],citations=spec['citations'],claim_ids=[],review_status='ai_draft'));l.current_version=n;l.disposition_version=n;l.estimated_minutes=spec['estimated_minutes'];l.summary=spec['summary']
  cv=(db.scalar(select(func.max(CourseVersion.version)).where(CourseVersion.course_id==course.id))or 0)+1;previous=db.scalar(select(CourseVersion).where(CourseVersion.course_id==course.id,CourseVersion.version==oldcv));db.add(CourseVersion(course_id=course.id,version=cv,review_status='ai_draft',objectives=previous.objectives,release_notes='Add reviewed phosphorus-cycle and nitrate-stock reasoning; prior saved lesson editions retained.'));course.current_version=cv
  result={'lesson_id':l.id,'new_version':n,'old_lesson_metadata':metadata,'old_course_version':oldcv,'new_course_version':cv,'old_versions_sha256':before_versions,'saved_progress_sha256':before_progress}
 db.flush();db.expire_all()
 assert before_versions==fingerprint(list(db.scalars(select(LessonVersion).where(LessonVersion.id.in_(ids)).order_by(LessonVersion.id))))
 assert before_progress==fingerprint(list(db.scalars(select(LessonProgress).where(LessonProgress.id.in_(pids)).order_by(LessonProgress.id))))
 db.add(AuditLog(action=ACTION+'_rollback'if undo else ACTION,entity_type='lesson',entity_id=str(l.id),details=result));db.commit();return result

def main():
 p=argparse.ArgumentParser();p.add_argument('--prod',action='store_true');p.add_argument('--db-url');p.add_argument('--apply',action='store_true');p.add_argument('--rollback',action='store_true');a=p.parse_args();plan=json.load(open(FOLDER/'course.json'))
 if not a.rollback:validate(plan)
 if not a.apply:print(json.dumps({'dry_run':True,'rollback':a.rollback}));return
 if a.prod:
  assert os.environ.get('SOPLAT_PROD_WRITE')=='1'and os.environ.get('SOPLAT_PROD_EXPOSE')=='1'
  from scripts.release_rm_station_exam import connect
  e=connect()
 else:assert a.db_url and a.db_url.startswith('sqlite:');e=create_engine(a.db_url)
 with Session(e)as db:
  if a.prod:db.execute(text('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ'))
  r=run(db,plan,a.rollback)
 e.dispose();path=OUT/f"{'prod'if a.prod else'local'}-cycle-{'rollback'if a.rollback else'edition'}.json";path.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
if __name__=='__main__':main()
