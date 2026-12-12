"""Release/rollback 16 core lessons; previous lessons become resumable references.

Dry-run by default. Production writes require --apply, SOPLAT_PROD_WRITE=1 and
SOPLAT_PROD_EXPOSE=1. Old lesson versions, progress, responses and exams are never edited.
"""
import argparse,copy,hashlib,json,os
from pathlib import Path
from sqlalchemy import create_engine,select,func,text
from sqlalchemy.orm import Session
from app.models.entities import AuditLog,Course,CourseUnit,CourseVersion,Event,Lesson,LessonVersion,LessonProgress,Skill,LessonSkill
from app.services.lesson_blocks import ungradeable_checkpoints,block_is_empty,student_safe
from scripts.build_rm_condensed_course import ROOT,FOLDER,REVISION
from scripts.review_rm_course_bridge import digest

ACTION='rm_condensed_course_20261129'
MODELS={m.__tablename__:m for m in [Course,CourseUnit,Lesson,Skill]}

def fingerprint(rows):
 return hashlib.sha256(json.dumps([{c.name:getattr(r,c.name) for c in r.__table__.columns} for r in rows],sort_keys=True,default=str).encode()).hexdigest()

def validate(plan,*,review=True):
 assert len(plan['lessons'])==16 and len(plan['units'])==4
 assert len({l['slug'] for l in plan['lessons']})==16
 assert set(s for u in plan['units'] for s in u['lessons'])=={l['slug'] for l in plan['lessons']}
 assert len(plan['reference_photo_inventory'])==150
 reports=json.load(open(FOLDER/'review.json'))['checks'] if review else {}
 rules=(ROOT/'docs/season_2027/manual_scope/rocks-and-minerals.md').read_text()
 for l in plan['lessons']:
  assert not ungradeable_checkpoints(l['blocks']),l['slug']
  assert l['citations']
  assert sum(b['type']=='checkpoint' for b in l['blocks'])>=2
  for i,b in enumerate(l['blocks']):
   assert not block_is_empty(b),(l['slug'],i)
   safe=student_safe(b,i)
   assert not any(k in safe for k in ['correct_index','answer_index','spec'])
   for a in b.get('images',[]):
    assert a.get('alt') and a.get('attribution') and a.get('license')
    assert hashlib.sha256((ROOT/'app'/a['url'].lstrip('/')).read_bytes()).hexdigest()==a['sha256']
  if review:
   r=reports[l['slug']];assert r['passed'] and r['input_sha256']==digest({'lesson':l,'rules':rules}),('Stale/failed critique',l['slug'])
 return plan['after']

def apply_course(db,plan,baseline,*,action=ACTION,revision=REVISION):
 event=db.scalar(select(Event).where(Event.slug==plan['event_slug'],Event.season==2027));assert event and event.division=='B'
 course=db.scalar(select(Course).where(Course.event_id==event.id));assert course
 existing=db.scalar(select(AuditLog).where(AuditLog.action==action).order_by(AuditLog.id.desc()))
 if existing and course.current_version==existing.details['course_version']:raise ValueError('Already released; inspect current state')
 old_by_slug={l['slug']:l for l in baseline['lessons'] if l['status']=='published'}
 old=list(db.scalars(select(Lesson).where(Lesson.event_id==event.id,Lesson.status=='published')))
 assert {l.slug for l in old}==set(old_by_slug),'Published inventory changed since audit'
 for l in old:
  v=db.scalar(select(LessonVersion).where(LessonVersion.lesson_id==l.id,LessonVersion.version==l.current_version))
  assert v.content==old_by_slug[l.slug]['version']['content'],('Content changed since audit',l.slug)
 old_ids=[l.id for l in old]
 progress=list(db.scalars(select(LessonProgress).where(LessonProgress.lesson_id.in_(old_ids)).order_by(LessonProgress.id)))
 old_versions=list(db.scalars(select(LessonVersion).where(LessonVersion.lesson_id.in_(old_ids)).order_by(LessonVersion.id)))
 before_work=fingerprint(progress);before_versions=fingerprint(old_versions)
 changes=[];created=[]
 def change(row,**after):
  before={k:copy.deepcopy(getattr(row,k)) for k in after}
  if before==after:return
  changes.append({'table':row.__tablename__,'id':row.id,'before':before,'after':after})
  for k,v in after.items():setattr(row,k,v)
 for l in old:change(l,status='reference')
 for u in db.scalars(select(CourseUnit).where(CourseUnit.course_id==course.id,CourseUnit.status!='withdrawn')):
  change(u,status='withdrawn')
 for s in db.scalars(select(Skill).where(Skill.course_id==course.id,Skill.status!='withdrawn')):
  change(s,status='withdrawn')
 lesson_ids={}
 for i,spec in enumerate(plan['lessons']):
  l=db.scalar(select(Lesson).where(Lesson.event_id==event.id,Lesson.slug==spec['slug']))
  if not l:
   l=Lesson(event_id=event.id,slug=spec['slug'],title=spec['title'],summary=spec['summary'],status='draft',disposition='pending_disposition',current_version=1,estimated_minutes=spec['estimated_minutes'])
   db.add(l);db.flush();created.append({'table':'lessons','id':l.id})
   db.add(LessonVersion(lesson_id=l.id,version=1,content=spec['blocks'],citations=spec['citations'],claim_ids=[],review_status='ai_draft'))
  else:
   v=db.scalar(select(LessonVersion).where(LessonVersion.lesson_id==l.id,LessonVersion.version==l.current_version))
   assert v and v.content==spec['blocks'],'A retained core edition differs; use a new revision'
  change(l,status='published',disposition='unreviewed_practice',disposition_version=l.current_version,sequence=(i+1)*10)
  lesson_ids[l.slug]=l.id
 for i,spec in enumerate(plan['units']):
  u=db.scalar(select(CourseUnit).where(CourseUnit.course_id==course.id,CourseUnit.slug==spec['slug']))
  if not u:
   u=CourseUnit(course_id=course.id,slug=spec['slug'],title=spec['title'],status='withdrawn');db.add(u);db.flush();created.append({'table':'course_units','id':u.id})
  count=len(spec['lessons'])
  change(u,title=spec['title'],sequence=(i+1)*10,status='review_required',summary=spec.get('summary',f"{count} core lesson{'s' if count!=1 else ''}. Learn the mechanism, compare evidence, then apply it."),prerequisites=[plan['units'][i-1]['slug']] if i else [])
  for j,slug in enumerate(spec['lessons']):
   l=db.get(Lesson,lesson_ids[slug]);s=db.scalar(select(Skill).where(Skill.course_id==course.id,Skill.slug==slug))
   if not s:
    s=Skill(course_id=course.id,unit_id=u.id,slug=slug,name=l.title,description=l.summary,status='withdrawn');db.add(s);db.flush();created.append({'table':'skills','id':s.id})
    db.add(LessonSkill(lesson_id=l.id,skill_id=s.id,is_primary=True))
   change(s,status='review_required',unit_id=u.id,sequence=j*10)
 n=(db.scalar(select(func.max(CourseVersion.version)).where(CourseVersion.course_id==course.id)) or 0)+1
 db.add(CourseVersion(course_id=course.id,version=n,review_status='ai_draft',objectives=[u['title'] for u in plan['units']],release_notes=revision))
 change(course,current_version=n,status='unreviewed_practice',summary=plan.get('course_summary','16 core lessons: the essential science, specimen comparisons and worked exam reasoning. Use Specimen reference & earlier lessons below for a lookup or saved work; those references do not count toward core progress.'))
 db.flush()
 stored_progress=list(db.scalars(select(LessonProgress).where(LessonProgress.lesson_id.in_(old_ids))
                                .order_by(LessonProgress.id).execution_options(populate_existing=True)))
 stored_versions=list(db.scalars(select(LessonVersion).where(LessonVersion.lesson_id.in_(old_ids))
                                .order_by(LessonVersion.id).execution_options(populate_existing=True)))
 assert fingerprint(stored_progress)==before_work and fingerprint(stored_versions)==before_versions
 details={'revision':revision,'input_sha256':digest(plan),'course_version':n,'changes':changes,'created':created,
  'old_progress_count':len(progress),'old_progress_sha256':before_work,'old_versions_count':len(old_versions),'old_versions_sha256':before_versions,
  'assurance':plan['assurance'],'archive_lesson_ids':old_ids,'new_lesson_ids':lesson_ids}
 db.add(AuditLog(action=action,entity_type='course',entity_id=str(course.id),details=details));db.flush()
 return {'course_id':course.id,'course_version':n,'core_lessons':len(lesson_ids),'new_lesson_ids':lesson_ids,'archived_references':len(old),
         'old_progress_count':len(progress),'old_progress_sha256':before_work,'old_versions_count':len(old_versions),'old_versions_sha256':before_versions}

def rollback(db,*,action=ACTION):
 audit=db.scalar(select(AuditLog).where(AuditLog.action==action).order_by(AuditLog.id.desc()));assert audit
 course=db.get(Course,int(audit.entity_id));assert course.current_version==audit.details['course_version'],'Later course revision exists'
 for c in reversed(audit.details['changes']):
  row=db.get(MODELS[c['table']],c['id'])
  assert {k:getattr(row,k) for k in c['after']}==c['after'],('Later metadata edit',c['table'],c['id'])
  for k,v in c['before'].items():setattr(row,k,v)
 # A student may have started the condensed edition after release. Keep that work
 # discoverable and resumable as a reference, even when restoring the old core.
 retained=[]
 for lid in audit.details['new_lesson_ids'].values():
  if db.scalar(select(LessonProgress.id).where(LessonProgress.lesson_id==lid).limit(1)):
   l=db.get(Lesson,lid);l.status='reference';l.disposition='unreviewed_practice';l.disposition_version=l.current_version;retained.append(lid)
 db.add(AuditLog(action=action+'_rollback',entity_type='course',entity_id=audit.entity_id,details={'release_audit_id':audit.id,'retained_started_lessons':retained}))
 db.flush();return {'restored_course_version':course.current_version,'started_new_lessons_retained_as_references':retained}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--apply',action='store_true');p.add_argument('--rollback',action='store_true');p.add_argument('--prod',action='store_true');p.add_argument('--db-url');args=p.parse_args()
 plan=json.load(open(FOLDER/'course.json'));baseline=json.load(open(ROOT/'output/rm-condensed-course-2026-11-29/before.json'))
 if not args.rollback:print(json.dumps(validate(plan)),flush=True)
 if not args.apply:print(json.dumps({'dry_run':True,'rollback':args.rollback}));return
 if args.prod:
  assert os.environ.get('SOPLAT_PROD_WRITE')=='1' and os.environ.get('SOPLAT_PROD_EXPOSE')=='1'
  from scripts.release_rm_index_mineral_lesson import connect
  engine=connect()
 else:
  assert args.db_url and args.db_url.startswith('sqlite:');engine=create_engine(args.db_url)
 with Session(engine) as db:
  if args.prod:db.execute(text('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ'))
  result=rollback(db) if args.rollback else apply_course(db,plan,baseline);db.commit()
 engine.dispose();print(json.dumps(result),flush=True)
 out=ROOT/'output/rm-condensed-course-2026-11-29';out.mkdir(exist_ok=True,parents=True)
 (out/(('production-' if args.prod else 'local-')+('rollback' if args.rollback else 'release')+'.json')).write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':main()
