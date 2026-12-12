"""A course restructure must not replace the version a learner actually studied."""
from copy import deepcopy
from sqlalchemy import select
from app.core.database import SessionLocal
from app.core.security import create_access_token,hash_password
from app.models.entities import Course,CourseVersion,CourseUnit,Event,Lesson,LessonVersion,LessonProgress,LessonSkill,Skill,User
from scripts.release_rm_course_bridge import apply_course,rollback

def test_restructure_preserves_studied_version_and_rollback_keeps_new_work(client):
    old=[{'type':'opening','heading':'Old evidence','body':'Original studied text.'},
         {'type':'checkpoint','id':'old-check','question':'Which test measures scratch resistance?',
          'choices':['Hardness','Color'],'correct_index':0}]
    revised=[dict(old[0],body='Historical directions apply only to the cited example.'),old[1]]
    with SessionLocal() as db:
        e=Event(slug='rocks-and-minerals-b-2027',name='Rocks and Minerals',division='B',season=2027,season_status='current',category='Earth Science');db.add(e);db.flush()
        c=Course(event_id=e.id,slug=e.slug,title=e.name,status='review_required',current_version=1);db.add(c);db.flush()
        db.add(CourseVersion(course_id=c.id,version=1,objectives=['Original objective']))
        u=CourseUnit(course_id=c.id,slug='old-unit',title='Old unit',status='review_required');db.add(u);db.flush()
        l=Lesson(event_id=e.id,slug='historical',title='Old title',summary='Old summary',status='published',disposition='unreviewed_practice',disposition_version=3,current_version=3);db.add(l);db.flush()
        for v in [2,3]:db.add(LessonVersion(lesson_id=l.id,version=v,content=old,review_status='ai_draft'))
        s=Skill(course_id=c.id,unit_id=u.id,slug=l.slug,name=l.title,status='review_required');db.add(s);db.flush()
        db.add(LessonSkill(lesson_id=l.id,skill_id=s.id,is_primary=True))
        student=User(email='bridge@example.com',full_name='Bridge Learner',password_hash=hash_password('LocalOnly123!'),role='student',division='B');db.add(student);db.flush()
        progress=LessonProgress(user_id=student.id,lesson_id=l.id,lesson_version=2,status='completed',checkpoint_results={'old-check':{'correct':True}});db.add(progress);db.commit()
        uid,lid,unit_id,course_id=student.id,l.id,u.id,c.id
        token=create_access_token(str(uid))
    plan={'revision':'test','assurance':'No human approval asserted',
      'units':[{'slug':'application','title':'Apply evidence','summary':'Compare then explain','lessons':['historical','bridge-new']}],
      'lessons':[{'slug':'bridge-new','title':'New application','summary':'Unfamiliar evidence','estimated_minutes':12,'blocks':deepcopy(old),'citations':[{'title':'Primary source','url':'https://www.soinc.org/rocks-and-minerals-b'}]}],
      'historical_revision':{'slug':'historical','expected_version':3,'title':'Historical example','summary':'Current directions govern','blocks':revised}}
    with SessionLocal() as db:
        result=apply_course(db,plan);db.commit();new_id=result['new_lesson_ids']['bridge-new']
        p=db.scalar(select(LessonProgress).where(LessonProgress.user_id==uid,LessonProgress.lesson_id==lid))
        assert (p.lesson_version,p.status,p.checkpoint_results)==(2,'completed',{'old-check':{'correct':True}})
        assert db.get(Lesson,lid).current_version==4
        assert db.get(CourseUnit,unit_id).status=='withdrawn'
    headers={'Authorization':'Bearer '+token}
    course=client.get('/api/courses/2027/rocks-and-minerals-b-2027',headers=headers)
    assert course.status_code==200
    rows=course.json()['units'][0]['skills']
    assert [r['lessons'][0]['progress']['status'] for r in rows]==['completed','not_started']
    # The saved lesson still serves the exact old content, despite a newer current pointer.
    prior=client.post(f'/api/lessons/{lid}/start',headers=headers)
    assert prior.status_code==200 and prior.json()['version']==2
    assert prior.json()['content'][0]['body']=='Original studied text.'
    with SessionLocal() as db:
        db.add(LessonProgress(user_id=uid,lesson_id=new_id,lesson_version=1,status='in_progress',checkpoint_results={'old-check':{'attempts':1,'correct':False}}));db.commit()
        rollback(db);db.commit()
        assert db.get(Course,course_id).current_version==1
        assert db.get(CourseUnit,unit_id).status=='review_required'
        assert db.get(Lesson,lid).current_version==3
        # Rollback hides new starts, while retaining new rows, immutable versions and saved work.
        assert db.get(Lesson,new_id).status=='draft'
        assert db.scalar(select(LessonVersion).where(LessonVersion.lesson_id==lid,LessonVersion.version==4))
        assert db.scalar(select(LessonProgress).where(LessonProgress.lesson_id==new_id)).checkpoint_results=={'old-check':{'attempts':1,'correct':False}}
