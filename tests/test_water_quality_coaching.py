"""Water topics stay private during photo identification and useful to teachers."""
import copy,json
from pathlib import Path
import pytest
from sqlalchemy import select
from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.models.entities import Event,Exam,ExamItem,Question,User
from app.services import academic_exam_loader as loader
from app.services.water_quality_coaching import LABELS,coverage,recommendation
from app.services.academic_assessment_evidence import protocol_for
from tests.test_academic_exam_loader import fixture_test


def test_course_destinations_cover_all_corrected_organisms_without_inventing_mastery():
    outline=json.loads(Path('data/review/water-quality-2027/course-outline.json').read_text())
    assert {v[1]for v in LABELS.values()}=={'water-core-2027-'+l['slug']for l in outline['lessons']}
    assert len([k for k in LABELS if k.startswith('water_id_')])==23
    data=coverage([{'topic':'water_id_spiny_lobster','state':'partial'},{'topic':'water_id_triton','state':'pending'}])
    assert sum(r['graded']for r in data)==1
    assert next(r['graded']for r in data if r['topic']==LABELS['water_id_triton'][0])==0
    assert recommendation('water_id_spiny_lobster')['url'].endswith('/water-core-2027-reef-invertebrates')


def test_photo_key_topic_is_private_but_teacher_annotation_is_retained(client):
    test,meta=fixture_test()
    for i in test['items']:
        i['topic']='water_reef_identification';i['coaching_topic']='water_id_spiny_lobster'
    meta['reviewed_spec_sha256']=loader.spec_sha256(test)
    for r in meta['item_evidence'].values():r['protocol']=protocol_for('water-quality-b-2027')
    with SessionLocal()as db:
        event=Event(slug='water-quality-b-2027',name='Water Quality',division='B',season=2027,season_status='current');db.add(event)
        learner=User(email='water-fixture@example.com',full_name='Water fixture',role='student',division='B',is_active=True);db.add(learner);db.flush()
        bad=copy.deepcopy(test);bad['items'][0]['coaching_topic']='solar_radiation'
        with pytest.raises(ValueError,match='teaching topic'):loader.load_test(db,event,bad,meta)
        result=loader.load_test(db,event,test,meta);exam=db.get(Exam,result['exam_id']);assert exam.disposition=='machine_practice'
        exam.published=True;db.commit();eid,uid=exam.id,learner.id
        for row in db.scalars(select(ExamItem).where(ExamItem.exam_id==eid)):
            q=db.get(Question,row.question_id)
            assert q.generation_provenance['coaching_subtopic']=='water_id_spiny_lobster'
            assert row.snapshot['presentation']['topic']=='water_reef_identification'
    response=client.post(f'/api/exams/{eid}/start',headers={'Authorization':'Bearer '+create_access_token(str(uid))})
    assert response.status_code==200
    assert response.json()['strict_timer']and not response.json()['pausable']
    assert 'spiny_lobster'not in json.dumps(response.json())
