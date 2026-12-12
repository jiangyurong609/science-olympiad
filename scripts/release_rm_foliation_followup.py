"""Versioned correction to the retained metamorphic photo lesson; dry-run by default."""
import argparse,copy,json,os
from sqlalchemy import select,func,text
from sqlalchemy.orm import Session
from app.models.entities import AuditLog,Lesson,LessonVersion,LessonProgress
from app.services.lesson_blocks import ungradeable_checkpoints
from scripts.release_rm_index_mineral_lesson import connect
from scripts.release_rm_course_bridge import FOLDER,ROOT
from scripts.review_rm_course_bridge import digest

ACTION='rm_foliation_course_correction_20261129'

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--apply',action='store_true');p.add_argument('--rollback',action='store_true');args=p.parse_args()
 if args.apply:assert os.environ.get('SOPLAT_PROD_WRITE')=='1' and os.environ.get('SOPLAT_PROD_EXPOSE')=='1'
 spec=json.load(open(FOLDER/'foliation-followup.json'))['lessons'][0]
 if not args.rollback:
  r=json.load(open(FOLDER/'review.json'))['checks'][spec['slug']]
  rules=(ROOT/'docs/season_2027/manual_scope/rocks-and-minerals.md').read_text()
  assert r['passed'] and r['input_sha256']==digest({'lesson':spec,'rules':rules})
  assert not ungradeable_checkpoints(spec['blocks'])
 engine=connect()
 with Session(engine) as db:
  if not args.apply:db.execute(text('SET TRANSACTION READ ONLY'))
  lesson=db.scalar(select(Lesson).where(Lesson.event_id==61,Lesson.slug==spec['slug']));assert lesson
  if args.rollback:
   audit=db.scalar(select(AuditLog).where(AuditLog.action==ACTION).order_by(AuditLog.id.desc()));assert audit
   assert lesson.current_version==audit.details['new_version']
   if args.apply:
    for key,value in audit.details['before'].items():setattr(lesson,key,value)
    db.add(AuditLog(action=ACTION+'_rollback',entity_type='lesson',entity_id=str(lesson.id),details={'release_audit_id':audit.id,'retained_version':audit.details['new_version']}))
   result={'rollback':True,'restored_version':audit.details['before']['current_version']}
  else:
   assert lesson.current_version==spec['expected_version'],'Lesson changed since audit'
   n=(db.scalar(select(func.max(LessonVersion.version)).where(LessonVersion.lesson_id==lesson.id)) or 0)+1
   progress=list(db.scalars(select(LessonProgress).where(LessonProgress.lesson_id==lesson.id)))
   before_progress=digest([{c.name:getattr(row,c.name) for c in row.__table__.columns if c.name not in {'started_at','last_viewed_at','completed_at'}} for row in progress])
   if args.apply:
    current=db.scalar(select(LessonVersion).where(LessonVersion.lesson_id==lesson.id,LessonVersion.version==lesson.current_version))
    before={k:copy.deepcopy(getattr(lesson,k)) for k in ['current_version','disposition_version','title','summary']}
    db.add(LessonVersion(lesson_id=lesson.id,version=n,content=spec['blocks'],citations=spec['citations'],claim_ids=current.claim_ids,review_status='ai_draft'))
    lesson.current_version=n;lesson.disposition_version=n;lesson.title=spec['title'];lesson.summary=spec['summary']
    db.add(AuditLog(action=ACTION,entity_type='lesson',entity_id=str(lesson.id),details={'before':before,'new_version':n,'input_sha256':digest(spec),'old_progress_count':len(progress),'old_progress_digest':before_progress,'assurance':'Machine critique; no human approval asserted'}))
   result={'lesson_id':lesson.id,'new_version':n,'old_progress_count':len(progress),'old_progress_digest':before_progress,'prior_versions_retained':True}
  if args.apply:db.commit()
  else:db.rollback()
 engine.dispose();result['dry_run']=not args.apply
 print(json.dumps(result))
 if args.apply:
  (ROOT/'output/rm-course-revamp-2026-11-29'/('foliation-rollback.json' if args.rollback else 'foliation-release.json')).write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':main()
