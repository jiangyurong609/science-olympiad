"""Condensing a course must preserve saved editions and enforce the same visibility gates."""
from sqlalchemy import select
from app.core.database import SessionLocal
from app.core.security import create_access_token,hash_password
from app.models.entities import Course,CourseVersion,CourseUnit,Event,Lesson,LessonVersion,LessonProgress,LessonSkill,Skill,User
from scripts.release_rm_condensed_course import apply_course,rollback

def test_core_reference_history_and_rollback_preserve_student_work(client):
    blocks=[{'type':'opening','heading':'Evidence','body':'Original lesson text.'},
            {'type':'checkpoint','id':'measure','question':'Which property describes scratch resistance?','choices':['Hardness','Color'],'correct_index':0}]
    with SessionLocal() as d:
        event=Event(slug='rocks-and-minerals-b-2027',name='Rocks and Minerals',season=2027,division='B',category='Earth Science',season_status='current');d.add(event);d.flush()
        course=Course(event_id=event.id,slug=event.slug,title=event.name,status='review_required',current_version=1);d.add(course);d.flush()
        d.add(CourseVersion(course_id=course.id,version=1,objectives=['Earlier course']))
        unit=CourseUnit(course_id=course.id,slug='old',title='Earlier unit',status='review_required');d.add(unit);d.flush()
        old=[]
        for slug in ['old-evidence','photo-lab-test']:
            l=Lesson(event_id=event.id,slug=slug,title=slug,status='published',disposition='unreviewed_practice',disposition_version=2,current_version=2);d.add(l);d.flush()
            d.add_all([LessonVersion(lesson_id=l.id,version=v,content=blocks,review_status='ai_draft') for v in [1,2]])
            skill=Skill(course_id=course.id,unit_id=unit.id,slug=slug,name=slug,status='review_required');d.add(skill);d.flush();d.add(LessonSkill(lesson_id=l.id,skill_id=skill.id,is_primary=True));old.append(l)
        user=User(email='condensed@example.com',full_name='Condensed Learner',password_hash=hash_password('LocalOnly123!'),role='student',division='B');d.add(user);d.flush()
        d.add(LessonProgress(user_id=user.id,lesson_id=old[0].id,lesson_version=1,status='completed',checkpoint_results={'measure':{'correct':True}}))
        for slug,status,disposition in [('draft-test','draft','unreviewed_practice'),('withdrawn-test','withdrawn','unreviewed_practice'),('photo-lab-held','reference','pending_disposition')]:
            l=Lesson(event_id=event.id,slug=slug,title=slug,status=status,disposition=disposition,current_version=1,disposition_version=1);d.add(l);d.flush();d.add(LessonVersion(lesson_id=l.id,version=1,content=blocks,review_status='ai_draft'))
        d.commit();eid,cid,uid,oldid,unitid=event.id,course.id,user.id,old[0].id,unit.id
        baseline={'lessons':[{'slug':l.slug,'status':'published','version':{'content':blocks}} for l in old]}
    plan={'event_slug':'rocks-and-minerals-b-2027','assurance':'Machine checked; not human approved',
          'units':[{'slug':'condensed-test','title':'Essential evidence','lessons':['core-one','core-two']}],
          'lessons':[{'slug':s,'title':s,'summary':'Compare evidence','estimated_minutes':15,'blocks':blocks,'citations':[{'title':'Primary source','url':'https://www.soinc.org/rocks-and-minerals-b'}]} for s in ['core-one','core-two']]}
    with SessionLocal() as d:
        release=apply_course(d,plan,baseline);d.commit();newid=release['new_lesson_ids']['core-one']
        assert d.get(Lesson,oldid).status=='reference'
        p=d.scalar(select(LessonProgress).where(LessonProgress.user_id==uid,LessonProgress.lesson_id==oldid))
        assert (p.lesson_version,p.status,p.checkpoint_results)==(1,'completed',{'measure':{'correct':True}})
    h={'Authorization':'Bearer '+create_access_token(str(uid))}
    core=client.get(f'/api/events/{eid}/lessons',headers=h);assert core.status_code==200 and len(core.json())==2
    refs=client.get(f'/api/events/{eid}/lessons?collection=reference',headers=h)
    assert {r['slug'] for r in refs.json()}=={'old-evidence','photo-lab-test'}
    assert all(r['is_reference'] for r in refs.json())
    course=client.get('/api/courses/2027/rocks-and-minerals-b-2027',headers=h).json()
    assert course['has_references'] and len(course['units'])==1
    lookup=client.get(f'/api/events/{eid}/lessons/lookup/old-evidence',headers=h);assert lookup.json()['id']==oldid
    resumed=client.post(f'/api/lessons/{oldid}/start',headers=h).json()
    assert resumed['version']==1 and resumed['is_reference'] and resumed['progress']['status']=='completed'
    assert 'correct_index' not in resumed['content'][1]
    for slug in ['draft-test','withdrawn-test','photo-lab-held']:
        assert client.get(f'/api/events/{eid}/lessons/lookup/{slug}',headers=h).status_code==404
    assert client.get(f'/api/events/{eid}/lessons?collection=other',headers=h).status_code==422
    assert client.get(f'/api/events/{eid}/lessons/lookup/old-evidence').status_code==401
    started=client.post(f'/api/lessons/{newid}/start',headers=h);assert started.status_code==200
    graded=client.post(f'/api/lessons/{newid}/checkpoint',headers=h,json={'checkpoint_id':'measure','selected_index':0})
    assert graded.status_code==200 and graded.json()['correct']
    with SessionLocal() as d:
        restored=rollback(d);d.commit()
        assert d.get(Course,cid).current_version==1 and d.get(CourseUnit,unitid).status=='review_required'
        assert d.get(Lesson,oldid).status=='published'
        assert newid in restored['started_new_lessons_retained_as_references']
        assert d.get(Lesson,newid).status=='reference'
        assert d.scalar(select(LessonProgress).where(LessonProgress.lesson_id==newid)).status=='completed'
    # Work from the rolled-back condensed edition is still accessible as saved history.
    assert client.get(f'/api/events/{eid}/lessons/lookup/core-one',headers=h).status_code==200
    assert client.post(f'/api/lessons/{newid}/start',headers=h).json()['progress']['status']=='completed'
