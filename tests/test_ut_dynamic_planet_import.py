"""The imported UT paper must stay complete, scored, timed, and blank on retake."""
import json
from sqlalchemy import select
from app.core.database import SessionLocal
from app.models.entities import Event,Exam,ExamItem,AttemptSubmission
from scripts.import_ut_dynamic_planet_2026 import FOLDER,build


def test_complete_ut_paper_grades_without_dropping_parts(client,student_token):
    manifest=json.loads((FOLDER/'exam.json').read_text())
    with SessionLocal()as db:
        event=Event(name='Dynamic Planet',slug='dynamic-planet-b-2027',division='B',season=2027)
        db.add(event);db.flush();exam,created=build(db,event,manifest)
        assert created and not exam.published
        eid=exam.id;db.commit()
        items=db.scalars(select(ExamItem).where(ExamItem.exam_id==eid).order_by(ExamItem.position)).all()
        answers={i.question_id:({'selected_index':i.snapshot['answer_spec']['correct_index']}if i.snapshot['question_type']=='single_choice'else{'text':i.snapshot['answer_spec']['answer']})for i in items}
        assert len(items)==89 and sum(i.snapshot['answer_spec']['points']for i in items)==115
        assert len([i for i in items if i.snapshot['assets']])==9
    headers={'Authorization':'Bearer '+student_token}
    assert client.post(f'/api/exams/{eid}/start',headers=headers).status_code==404
    with SessionLocal()as db:db.get(Exam,eid).published=True;db.commit()
    started=client.post(f'/api/exams/{eid}/start',headers=headers)
    assert started.status_code==200,started.text
    body=started.json();aid=body['attempt_id']
    assert body['strict_timer'] and len(body['questions'])==89
    assert all('answer_spec'not in q for q in body['questions'])
    assert client.post(f'/api/attempts/{aid}/pause',headers=headers).status_code==409
    for qid,answer in answers.items():
        response=client.put(f'/api/attempts/{aid}/responses',headers=headers,json={'question_id':qid,'answer':answer,'sequence_number':1,'idempotency_key':f'ut-paper-save-{aid}-{qid}','time_spent_seconds':1})
        assert response.status_code==200,response.text
    submitted=client.post(f'/api/attempts/{aid}/submit',headers=headers)
    assert submitted.status_code==200,submitted.text
    assert submitted.json()['score']==115 and submitted.json()['max_score']==115
    with SessionLocal()as db:
        original=db.scalar(select(AttemptSubmission).where(AttemptSubmission.attempt_id==aid)).manifest_hash
    retake=client.post(f'/api/exams/{eid}/start',headers=headers).json()
    assert retake['attempt_id']!=aid and all(q['saved_answer']is None for q in retake['questions'])
    with SessionLocal()as db:assert db.scalar(select(AttemptSubmission).where(AttemptSubmission.attempt_id==aid)).manifest_hash==original


def test_ut_publish_rollback_preserves_original_snapshots():
    from scripts.publish_ut_dynamic_planet_2026 import change,validate
    from scripts.import_ut_dynamic_planet_2026 import sha
    with SessionLocal()as db:
        event=Event(id=58,name='Dynamic Planet',slug='dynamic-planet-b-2027',division='B',season=2027)
        db.add(event);db.flush()
        manifest=json.loads((FOLDER/'exam.json').read_text());exam,_=build(db,event,manifest)
        items=validate(db,exam,manifest)
        before=sha(json.dumps([i.snapshot for i in items],sort_keys=True).encode())
        change(db,exam,published=True)
        assert exam.published
        change(db,exam,published=False)
        assert not exam.published
        assert before==sha(json.dumps([i.snapshot for i in items],sort_keys=True).encode())
        db.commit()


def test_all_written_parts_retain_source_setup_and_data():
    manifest=json.loads((FOLDER/'exam.json').read_text())
    rows={r['label']:r for r in manifest['items']}
    for row in manifest['items']:
        if row['source_number']>50:
            assert row['source_context'] and row['source_context'] in row['stem']
    for label in ('51a','51b','51c','51d'):
        for given in ('500 km²','900 mm','600 mm','4.0 m³/s'):assert given in rows[label]['stem']
    for label in ('53a','53b','53c','53d'):
        for given in ('each 3 m wide','0.6 m','1.4 m','1.8 m','0.8 m','0.3 m/s','1.0 m/s','0.5 m/s'):assert given in rows[label]['stem']
    for label in ('57a','57b','57c','57d'):assert 'foresets dipping toward the southeast' in rows[label]['stem']
