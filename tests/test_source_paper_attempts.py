"""The full source paper saves/resumes/submits/retakes without scoring held items."""
import json

from sqlalchemy import select, func

from app.core.database import SessionLocal
from app.models.entities import Attempt, Event, Exam, ExamItem, Question, Response
from app.services.student_visibility import can_start_new_attempt, classify_exam
from scripts.import_rm_b086 import SPEC, build_draft
from scripts.release_rm_b086_attempts import release, rollback


def make_paper():
    spec = json.loads(SPEC.read_text())
    with SessionLocal() as db:
        event = Event(id=61, name="Rocks and Minerals", slug="rocks-and-minerals-b-2027", division="B", season=2027)
        db.add(event)
        db.flush()
        keys = {f['sha256']: 'private/' + f['sha256'] for f in spec['figures'].values()}
        built = build_draft(db, event, spec, keys)
        db.flush()
        result = release(db, built['exam_id'])
        db.commit()
        return result['exam_id']


def test_student_can_save_resume_submit_and_start_a_fresh_repeat(client, student_token):
    eid = make_paper()
    auth = {'Authorization': f'Bearer {student_token}'}
    catalog = next(e for e in client.get('/api/exams', headers=auth).json() if e['id'] == eid)
    assert catalog['startable'] and catalog['paper_preview_url'] is None
    assert catalog['release_class'] == 'source_paper_practice'
    first = client.post(f'/api/exams/{eid}/start', headers=auth)
    assert first.status_code == 200, first.text
    body = first.json()
    assert len(body['questions']) == 86
    assert body['scoring_summary'] == {'scored_points': 224.0, 'original_points': 375.0, 'unscored_count': 25}
    assert sum(q['scored'] is False for q in body['questions']) == 25
    assert body['questions'][56]['figure_missing']
    assert all('answer_spec' not in q and 'reference_answer' not in q for q in body['questions'])
    assert all(a['url'].startswith('/static/papers/') for q in body['questions'] for a in q['assets'])
    aid = body['attempt_id']
    held_id, keyed_id = body['questions'][85]['id'], body['questions'][12]['id']
    with SessionLocal() as db:
        key = db.scalar(select(ExamItem).where(ExamItem.exam_id == eid, ExamItem.question_id == keyed_id)).snapshot['answer_spec']['answer']
    for qid, answer in [(held_id, 'My specimen observations'), (keyed_id, key)]:
        saved = client.put(f'/api/attempts/{aid}/responses', headers=auth,
                           json={'question_id': qid, 'answer': {'text': answer}, 'sequence_number': 1,
                                 'idempotency_key': f'past-paper-save-{qid}', 'time_spent_seconds': 34})
        assert saved.status_code == 200, saved.text
    paused = client.post(f'/api/attempts/{aid}/pause', headers=auth)
    assert paused.status_code == 409, paused.text
    resumed = client.post(f'/api/exams/{eid}/start', headers=auth).json()
    assert resumed['attempt_id'] == aid
    assert resumed['questions'][85]['saved_answer'] == {'text': 'My specimen observations'}
    assert resumed['questions'][85]['saved_time_spent_seconds'] == 34
    submitted = client.post(f'/api/attempts/{aid}/submit', headers=auth)
    assert submitted.status_code == 200, submitted.text
    assert submitted.json()['max_score'] == 224
    assert submitted.json()['score'] == 1
    reviewed = client.get(f'/api/attempts/{aid}/answers', headers=auth).json()['questions']
    assert reviewed[85]['scored'] is False and reviewed[85]['correct'] is None
    second = client.post(f'/api/exams/{eid}/start', headers=auth).json()
    assert second['attempt_id'] != aid
    assert all(q['saved_answer'] is None for q in second['questions'])
    with SessionLocal() as db:
        assert db.scalar(select(func.count(Attempt.id)).where(Attempt.exam_id == eid)) == 2
        assert db.scalar(select(Response).where(Response.attempt_id == aid, Response.question_id == held_id)).answer['text'] == 'My specimen observations'
        rollback(db, eid)
        db.flush()
        assert not db.get(Exam, eid).published
        assert db.scalar(select(func.count(ExamItem.id)).where(ExamItem.exam_id == eid)) == 86


def test_classifier_refuses_a_changed_snapshot_or_fabricated_held_key():
    eid = make_paper()
    with SessionLocal() as db:
        exam = db.get(Exam, eid)
        assert exam.disposition == 'pending_disposition'
        assert classify_exam(db, exam) == 'source_paper_practice'
        item = db.scalar(select(ExamItem).where(ExamItem.exam_id == eid).order_by(ExamItem.position))
        item.snapshot = {**item.snapshot, 'answer_spec': {'answer': 'invented key', 'points': 2}}
        db.flush()
        assert not can_start_new_attempt(db, exam)[0]


def test_rollback_before_any_attempt_restores_source_snapshots_and_keeps_rows():
    eid = make_paper()
    with SessionLocal() as db:
        rollback(db, eid)
        db.flush()
        exam = db.get(Exam, eid)
        assert not exam.published and exam.disposition == 'pending_disposition'
        assert not exam.blueprint.get('source_paper_release')
        assert db.scalar(select(func.count(Question.id))) == 86
