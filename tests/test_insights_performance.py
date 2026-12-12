"""Bound query counts and keep overview statistics identical to saved-answer detail."""
from copy import deepcopy
from sqlalchemy import event as sql_event, select
from app.core.database import SessionLocal, engine
from app.models.entities import Lesson, LessonProgress, LessonVersion, User
from app.services import teaching_insights as ti
from test_teaching_drilldowns import setup_evidence, auth


def test_overview_matches_full_and_never_signs_figures(client, admin_token, monkeypatch):
    ids=setup_evidence();base=f"/api/content/insights/{ids['event']}/students/{ids['student']}"
    full=client.get(base,headers=auth(admin_token));assert full.status_code==200
    def forbidden(*args,**kwargs):
        raise AssertionError('Overview must not load detailed course versions, assignment eligibility or media signing')
    monkeypatch.setattr(ti,'course_details',lambda db,courses,student_id: [] if not courses else forbidden())
    monkeypatch.setattr(ti,'question_rows',forbidden)
    from app.services import targeted_assignments as ta
    monkeypatch.setattr(ta,'eligibility_cache',forbidden)
    thin=client.get(base+'?section=overview',headers=auth(admin_token));assert thin.status_code==200,thin.text
    data=thin.json();original=full.json()
    for field in ['summary','topics','attempts','assignments','counts']:
        assert data[field]==original[field],field
    assert data['questions']==data['lessons']==[]
    assert data['counts']=={'questions':4,'lessons':1,'attempts':1,'assignments':0}
    assert len(thin.content)<len(full.content)/2
    assert client.get(base+'?section=invalid',headers=auth(admin_token)).status_code==422
    for token in [ids['student_token'],ids['other_token']]:
        assert client.get(base+'?section=overview',headers=auth(token)).status_code==403


def test_compact_evidence_matches_full_for_latest_versions_and_grading_states(client):
    ids=setup_evidence()
    with SessionLocal() as db:
        full=ti.exam_evidence(db,ids['event'],student_id=ids['student'])
        compact=ti.exam_summary_evidence(db,ids['event'],ids['student'])
    assert ti.summary(compact)==ti.summary(full)
    assert ti.topic_rows(compact)==ti.topic_rows(full)
    assert len(compact)==len(full)==4


def test_course_details_use_two_queries_for_many_courses_and_exact_studied_versions(client):
    ids=setup_evidence()
    with SessionLocal() as db:
        original=db.get(Lesson,ids['lesson']);courses=[original]
        for i in range(24):
            lesson=Lesson(event_id=ids['event'],slug=f'course-{i}',title=f'Course {i}',current_version=3)
            db.add(lesson);db.flush();courses.append(lesson)
            for version in [1,2,3]:
                db.add(LessonVersion(lesson_id=lesson.id,version=version,content=[{'id':'check','type':'checkpoint','prompt':f'Version {version}', 'choices':['A','B'],'correct_index':0}]))
            db.add(LessonProgress(user_id=ids['student'],lesson_id=lesson.id,lesson_version=1,status='completed',checkpoint_results={'check':{'correct':True,'attempts':2,'selected_index':0}}))
        db.commit()
        expected=[ti.course_detail(db,lesson,ids['student']) for lesson in courses]
        statements=[]
        def count(*args):statements.append(args[2])
        sql_event.listen(engine,'before_cursor_execute',count)
        try: actual=ti.course_details(db,courses,ids['student'])
        finally:sql_event.remove(engine,'before_cursor_execute',count)
        assert actual==expected
        assert len(statements)==2
        assert len(actual)==25
        for course in actual[1:]:
            assert {c['version'] for c in course['checkpoints']}=={1,3}
            assert course['checkpoints'][0]['first_try_correct']==0
            assert course['checkpoints'][0]['correct']==1


def test_batched_materials_keep_latest_snapshot_and_visibility(client, student_token):
    from datetime import datetime, timezone, timedelta
    from app.api.routes import WITHHELD_MATERIAL_PURPOSES
    from app.models.entities import Event, Source, SourceSnapshot, EventSourceMap, RawArtifact
    now=datetime.now(timezone.utc)
    with SessionLocal() as db:
        event=Event(slug='resource-batch',name='Resources',division='B',season=2027)
        db.add(event);db.flush();eid=event.id
        for i,(approved,purpose) in enumerate([(True,'reading'),(False,'reading'),(True,next(iter(WITHHELD_MATERIAL_PURPOSES)))]):
            source=Source(url=f'https://example.org/batch-{i}',title=f'Source {i}',approved=approved)
            db.add(source);db.flush()
            db.add(EventSourceMap(event_id=eid,source_id=source.id,purpose=purpose,source_tier=1,source_universe_version='test'))
            for offset,body in [(0,'old'),(2,'\u2003'*1200+'Actual text'),(1,'later inserted but older')]:
                snap=SourceSnapshot(source_id=source.id,final_url=source.url,content_hash=str(offset),extracted_text=body,created_at=now+timedelta(days=offset),byte_count=42)
                db.add(snap);db.flush()
                if offset==2:db.add(RawArtifact(snapshot_id=snap.id,storage_key='test',content_hash='test',byte_count=64,detected_media_type='application/pdf'))
        db.commit()
    result=client.get(f'/api/events/{eid}/materials',headers=auth(student_token))
    assert result.status_code==200,result.text
    assert result.json()['material_count']==1
    material=result.json()['materials'][0]
    assert material['excerpt']=='\u2003'*1200
    assert material['has_text'] is True
    assert material['text_chars']==1211
    assert material['byte_count']==64
    assert material['media_type']=='application/pdf'
