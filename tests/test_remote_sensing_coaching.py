"""Water topics stay private during photo identification and useful to teachers."""
import copy,json
from pathlib import Path
import pytest
from sqlalchemy import select
from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.models.entities import Event,Exam,ExamItem,Question,User
from app.services import academic_exam_loader as loader
from app.services.remote_sensing_coaching import LABELS,coverage,recommendation
from app.services.academic_assessment_evidence import protocol_for
from tests.test_academic_exam_loader import fixture_test


def test_coaching_destinations_do_not_invent_unassessed_mastery():
    outline=json.loads(Path('data/review/remote-sensing-2027/course-outline.json').read_text())
    assert {v[1]for v in LABELS.values()}=={'remote-core-2027-'+l['slug']for l in outline['lessons']}
    data=coverage([{'topic':'remote_radar_elevation','state':'partial'},{'topic':'remote_thermal_surfaces','state':'pending'}])
    assert len(data)==16 and sum(r['graded']for r in data)==1
    assert next(r['graded']for r in data if r['topic']==LABELS['remote_thermal_surfaces'][0])==0
    assert recommendation('remote_radar_elevation')['url'].endswith('/remote-core-2027-radar-elevation')


def test_specific_coaching_topic_is_private_but_teacher_annotation_is_retained(client):
    test,meta=fixture_test()
    for i in test['items']:
        i['topic']='remote_data_analysis';i['coaching_topic']='remote_radar_elevation'
    meta['reviewed_spec_sha256']=loader.spec_sha256(test)
    for r in meta['item_evidence'].values():r['protocol']=protocol_for('remote-sensing-b-2027')
    with SessionLocal()as db:
        event=Event(slug='remote-sensing-b-2027',name='Remote Sensing',division='B',season=2027,season_status='current');db.add(event)
        learner=User(email='remote-fixture@example.com',full_name='Remote fixture',role='student',division='B',is_active=True);db.add(learner);db.flush()
        bad=copy.deepcopy(test);bad['items'][0]['coaching_topic']='solar_radiation'
        with pytest.raises(ValueError,match='teaching topic'):loader.load_test(db,event,bad,meta)
        result=loader.load_test(db,event,test,meta);exam=db.get(Exam,result['exam_id']);assert exam.disposition=='machine_practice'
        exam.published=True;db.commit();eid,uid=exam.id,learner.id
        for row in db.scalars(select(ExamItem).where(ExamItem.exam_id==eid)):
            q=db.get(Question,row.question_id)
            assert q.generation_provenance['coaching_subtopic']=='remote_radar_elevation'
            assert row.snapshot['presentation']['topic']=='remote_data_analysis'
    response=client.post(f'/api/exams/{eid}/start',headers={'Authorization':'Bearer '+create_access_token(str(uid))})
    assert response.status_code==200
    assert response.json()['strict_timer']and not response.json()['pausable']
    assert 'radar_elevation'not in json.dumps(response.json())
