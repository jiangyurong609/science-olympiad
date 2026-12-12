"""New exam/question identities must never carry prior saved/completed answers."""
from sqlalchemy import select

from app.core.database import SessionLocal
from app.models.entities import Exam, ExamItem, Response
from scripts.create_fresh_rm_b086_exam import create_fresh, rollback
from test_source_paper_attempts import make_paper


def test_fresh_exam_starts_blank_and_keeps_earlier_work(client, student_token):
    old_id = make_paper()
    auth = {'Authorization': f'Bearer {student_token}'}
    old_attempt = client.post(f'/api/exams/{old_id}/start', headers=auth).json()
    qid = old_attempt['questions'][12]['id']
    assert client.put(f"/api/attempts/{old_attempt['attempt_id']}/responses", headers=auth,
        json={'question_id': qid, 'answer': {'text': 'earlier independent response'},
              'sequence_number': 1, 'idempotency_key': 'earlier-response-00001'}).status_code == 200
    with SessionLocal() as db:
        result = create_fresh(db, old_id)
        db.commit()
        new_id = result['exam_id']
        old, new = db.get(Exam, old_id), db.get(Exam, new_id)
        assert not old.published and new.published
        assert not set(old.question_ids) & set(new.question_ids)
        assert create_fresh(db, old_id)['exam_id'] == new_id
    catalog = client.get('/api/exams', headers=auth).json()
    assert all(e['id'] != old_id for e in catalog)
    card = next(e for e in catalog if e['id'] == new_id)
    assert card['startable'] and card['open_attempt'] is None
    fresh = client.post(f'/api/exams/{new_id}/start', headers=auth)
    assert fresh.status_code == 200, fresh.text
    body = fresh.json()
    assert len(body['questions']) == 86
    assert body['restored_response_count'] == 0
    assert all(q['saved_answer'] is None and q['saved_confidence'] is None and q['saved_time_spent_seconds'] == 0
               for q in body['questions'])
    assert all('Your Answer:' not in q['stem'] and 'Expected Answer:' not in q['stem'] for q in body['questions'])
    with SessionLocal() as db:
        assert db.scalar(select(Response).where(Response.attempt_id == old_attempt['attempt_id'], Response.question_id == qid)).answer == {'text': 'earlier independent response'}
        rollback(db, new_id)
        db.flush()
        assert db.get(Exam, old_id).published and not db.get(Exam, new_id).published
        assert len(db.scalars(select(ExamItem).where(ExamItem.exam_id == new_id)).all()) == 86
