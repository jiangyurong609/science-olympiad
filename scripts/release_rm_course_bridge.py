"""Release/rollback the R&M course bridge. Dry-run unless --apply; no student work changes.

Production: SOPLAT_PROD_WRITE=1 SOPLAT_PROD_EXPOSE=1 python -m
scripts.release_rm_course_bridge --prod --apply. Roll back with --rollback --apply.
"""
import argparse,copy,json,os
from pathlib import Path
from sqlalchemy import create_engine,select,func,text
from sqlalchemy.orm import Session
from app.models.entities import AuditLog,Course,CourseVersion,CourseUnit,Event,Lesson,LessonVersion,Skill,LessonSkill
from app.services.lesson_blocks import ungradeable_checkpoints,student_safe,block_is_empty
from scripts.build_rm_course_bridge import ROOT,FOLDER,REVISION
from scripts.review_rm_course_bridge import digest

ACTION='rm_course_bridge_20261129'
MODELS={m.__tablename__:m for m in [Course,CourseUnit,Lesson,Skill]}

def validate(plan,*,reviews=True):
 slugs=[s for u in plan['units'] for s in u['lessons']]
 assert len(slugs)==len(set(slugs)),'Duplicate mapped lesson'
 baseline=json.loads((ROOT/'output/rm-course-revamp-2026-11-29/before.json').read_text())
 old={l['slug'] for l in baseline['lessons'] if l['status']=='published'}
 assert set(slugs)==old|{l['slug'] for l in plan['lessons']},'Existing material omitted'
 rules=(ROOT/'docs/season_2027/manual_scope/rocks-and-minerals.md').read_text()
 report=json.loads((FOLDER/'review.json').read_text()) if reviews else {}
 for l in plan['lessons']+[plan['historical_revision']]:
  assert not ungradeable_checkpoints(l['blocks']),l['slug']
  assert l['citations']
  for i,b in enumerate(l['blocks']):
   assert not block_is_empty(b),(l['slug'],i)
   safe=student_safe(b,i)
   if b['type']=='checkpoint':assert 'correct_index' not in safe and 'answer_index' not in safe
   for img in b.get('images',[]):
    import hashlib
    assert hashlib.sha256((ROOT/'app'/img['url'].lstrip('/')).read_bytes()).hexdigest()==img['sha256']
  if reviews:
   r=report['checks'][l['slug']]
   assert r['input_sha256']==digest({'lesson':l,'rules':rules}) and r['passed'],('Stale or failed critique',l['slug'])
 return {'units':len(plan['units']),'new_lessons':len(plan['lessons']),'mapped_lessons':len(slugs)}

def apply_course(db,plan):
 event=db.scalar(select(Event).where(Event.slug=='rocks-and-minerals-b-2027',Event.season==2027))
 assert event and event.division=='B'
 course=db.scalar(select(Course).where(Course.event_id==event.id));assert course
 latest=db.scalar(select(AuditLog).where(AuditLog.action==ACTION).order_by(AuditLog.id.desc()))
 if latest and course.current_version==latest.details['course_version']:raise ValueError('Already released; inspect before repeating')
 changes=[];created=[]
 def change(row,**values):
  before={k:copy.deepcopy(getattr(row,k)) for k in values}
  if before==values:return
  changes.append({'table':row.__tablename__,'id':row.id,'before':before,'after':values})
  for k,v in values.items():setattr(row,k,v)
 lessons={l.slug:l for l in db.scalars(select(Lesson).where(Lesson.event_id==event.id))}
 previous_units=list(db.scalars(select(CourseUnit).where(CourseUnit.course_id==course.id)))
 units={u.slug:u for u in previous_units}
 skills={s.slug:s for s in db.scalars(select(Skill).where(Skill.course_id==course.id))}
 for spec in plan['lessons']:
  l=lessons.get(spec['slug'])
  if l is None:
   l=Lesson(event_id=event.id,slug=spec['slug'],title=spec['title'],summary=spec['summary'],status='draft',
    disposition='pending_disposition',current_version=1,estimated_minutes=spec['estimated_minutes'])
   db.add(l);db.flush();created.append({'table':'lessons','id':l.id});lessons[l.slug]=l
   db.add(LessonVersion(lesson_id=l.id,version=1,content=spec['blocks'],citations=spec['citations'],claim_ids=[],review_status='ai_draft'))
  else:
   v=db.scalar(select(LessonVersion).where(LessonVersion.lesson_id==l.id,LessonVersion.version==l.current_version))
   assert v and v.content==spec['blocks'],'Existing bridge content differs; create a new revision'
  change(l,status='published',disposition='unreviewed_practice',disposition_version=l.current_version)
 historical=plan['historical_revision'];l=lessons[historical['slug']]
 current=db.scalar(select(LessonVersion).where(LessonVersion.lesson_id==l.id,LessonVersion.version==l.current_version))
 if current.content!=historical['blocks']:
  assert l.current_version==historical['expected_version'],'Historical lesson changed since audit'
  n=(db.scalar(select(func.max(LessonVersion.version)).where(LessonVersion.lesson_id==l.id)) or 0)+1
  db.add(LessonVersion(lesson_id=l.id,version=n,content=historical['blocks'],citations=historical.get('citations',current.citations),claim_ids=current.claim_ids,review_status='ai_draft'))
  change(l,current_version=n,disposition_version=n)
 change(l,title=historical['title'],summary=historical['summary'])
 for u in previous_units:
  if not u.slug.startswith('bridge-unit-'):change(u,status='withdrawn')
 sequence=0
 for i,unit in enumerate(plan['units']):
  slug='bridge-unit-'+unit['slug'];u=units.get(slug)
  if not u:
   u=CourseUnit(course_id=course.id,slug=slug,title=unit['title'],summary=unit['summary'],status='withdrawn')
   db.add(u);db.flush();created.append({'table':'course_units','id':u.id})
  change(u,title=unit['title'],summary=unit['summary'],sequence=(i+1)*10,status='review_required',
   prerequisites=['bridge-unit-'+plan['units'][i-1]['slug']] if i else [],objectives=[unit['summary']])
  for j,lslug in enumerate(unit['lessons']):
   sequence+=10;l=lessons[lslug];s=skills.get(lslug)
   if not s:
    s=Skill(course_id=course.id,unit_id=u.id,slug=lslug,name=l.title,description=l.summary,concept_id=l.concept_id,status='withdrawn')
    db.add(s);db.flush();created.append({'table':'skills','id':s.id})
    db.add(LessonSkill(lesson_id=l.id,skill_id=s.id,is_primary=True))
   name=l.title
   if lslug.startswith('photo-lab-'):name=name.replace('Photo Lab:','Specimen practice:')
   if lslug=='photo-lab-foliated-metamorphic':name='Specimen practice: Foliated metamorphic rocks and their evidence'
   change(s,unit_id=u.id,sequence=j*10,status='review_required',name=name,prerequisites=[])
   change(l,sequence=sequence)
 n=(db.scalar(select(func.max(CourseVersion.version)).where(CourseVersion.course_id==course.id)) or 0)+1
 summary=('Follow nine units: learn the science, compare specimen photographs, then apply it to unfamiliar evidence. '
  'Eight new application lessons include calculations, write-first exercises with self-check rubrics, and scored knowledge checks. '
  'Already finished the earlier lessons? Start with the new application lessons. Written self-checks are not exam grades.')
 db.add(CourseVersion(course_id=course.id,version=n,objectives=[u['summary'] for u in plan['units']],review_status='ai_draft',release_notes=REVISION))
 change(course,current_version=n,summary=summary,status='unreviewed_practice')
 db.flush()
 details={'revision':REVISION,'input_sha256':digest(plan),'course_version':n,'changes':changes,'created':created,
  'student_work':'No lesson_progress, attempts, responses or prior lesson_versions updated.',
  'assurance':plan['assurance']}
 db.add(AuditLog(action=ACTION,entity_type='course',entity_id=str(course.id),details=details));db.flush()
 return {'course_id':course.id,'version':n,'new_lesson_ids':{s:lessons[s].id for s in [l['slug'] for l in plan['lessons']]},'changes':len(changes)}

def rollback(db):
 audit=db.scalar(select(AuditLog).where(AuditLog.action==ACTION).order_by(AuditLog.id.desc()));assert audit
 course=db.get(Course,int(audit.entity_id));assert course.current_version==audit.details['course_version'],'Later course changes exist'
 for c in reversed(audit.details['changes']):
  row=db.get(MODELS[c['table']],c['id'])
  assert {k:getattr(row,k) for k in c['after']}==c['after'],('Later edits',c['table'],c['id'])
  for k,v in c['before'].items():setattr(row,k,v)
 # Rows remain for saved-work history and future re-release.
 db.add(AuditLog(action=ACTION+'_rollback',entity_type='course',entity_id=audit.entity_id,details={'release_audit_id':audit.id,'retained_created_rows':audit.details['created']}))
 db.flush();return {'rolled_back':True,'course_id':course.id,'restored_version':course.current_version}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prod',action='store_true');p.add_argument('--db-url');p.add_argument('--apply',action='store_true');p.add_argument('--rollback',action='store_true');args=p.parse_args()
 plan=json.loads((FOLDER/'course.json').read_text())
 if not args.rollback:print(json.dumps(validate(plan)),flush=True)
 if not args.apply:print(json.dumps({'dry_run':True,'rollback':args.rollback}));return
 if args.prod:
  assert os.environ.get('SOPLAT_PROD_WRITE')=='1' and os.environ.get('SOPLAT_PROD_EXPOSE')=='1'
  from scripts.release_rm_index_mineral_lesson import connect
  engine=connect()
 else:
  assert args.db_url and args.db_url.startswith('sqlite:')
  engine=create_engine(args.db_url)
 with Session(engine) as db:
  result=rollback(db) if args.rollback else apply_course(db,plan);db.commit()
 engine.dispose();print(json.dumps(result),flush=True)

if __name__=='__main__':main()
