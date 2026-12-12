"""A source paper can be read without exposing a key or creating a scored attempt."""
import json
from types import SimpleNamespace

from sqlalchemy import func, select

from app.core.database import SessionLocal
from app.models.entities import Attempt, Event, Exam, ExamItem, Question
from app.services.exam_preview import MODE, paper_preview_url
from app.services.student_visibility import can_start_new_attempt
from scripts.import_rm_b086 import SPEC, build_draft
from scripts.publish_rm_b086_preview import URL, publish, rollback


def test_preview_catalog_link_is_explicit_and_start_cannot_create_attempt(client, student_token):
    with SessionLocal() as db:
        event = Event(name="Rocks and Minerals", slug="rocks-and-minerals-b-2027", season=2027, division="B")
        db.add(event)
        db.flush()
        exam = Exam(event_id=event.id, title="Ungraded paper", published=True,
                    blueprint={"publication_mode": MODE, "paper_preview_url": URL})
        db.add(exam)
        db.commit()
        exam_id = exam.id
    headers = {"Authorization": f"Bearer {student_token}"}
    catalog = client.get('/api/exams', headers=headers)
    assert catalog.status_code == 200
    row = next(e for e in catalog.json() if e['id'] == exam_id)
    assert row['paper_preview_url'] == URL
    assert row['release_class'] == MODE and row['release_label'] == 'Ungraded Paper Preview'
    assert row['startable'] is False
    response = client.post(f'/api/exams/{exam_id}/start', headers=headers)
    assert response.status_code == 409
    assert 'ungraded paper preview' in response.json()['detail']
    with SessionLocal() as db:
        assert db.scalar(select(func.count(Attempt.id))) == 0


def test_native_web_figures_are_complete_and_no_key_or_student_score_is_served(client):
    spec = json.loads(SPEC.read_text())
    from scripts.import_rm_b086 import digest
    page = client.get(URL)
    assert page.status_code == 200
    assert page.text.count('data-question-index=') == 86
    assert 'Ungraded paper preview' in page.text
    for value in ['Expected Answer:', 'Awarded points:', 'Your Answer:', 'source_key', 'proposed_reference_answer', '15.50']:
        assert value not in page.text
    for figure in spec['figures'].values():
        response = client.get(URL.rsplit('/', 1)[0] + '/' + figure['file'])
        assert response.status_code == 200
        assert digest(response.content) == figure['sha256']


def test_preview_links_cannot_inject_external_or_script_urls():
    for url in ['javascript:alert(1)', '//evil.example/', 'https://evil.example/', '/static/papers/../answer-review.html', '/static/papers/x/index.html?next=evil']:
        assert paper_preview_url(SimpleNamespace(blueprint={'publication_mode': MODE, 'paper_preview_url': url})) is None
    assert paper_preview_url(SimpleNamespace(blueprint={'publication_mode': MODE, 'paper_preview_url': URL})) == URL
    assert paper_preview_url(SimpleNamespace(blueprint={'paper_preview_url': URL})) is None


def test_publishing_preview_does_not_promote_disposition_and_rollback_restores_draft():
    spec = json.loads(SPEC.read_text())
    with SessionLocal() as db:
        event = Event(id=61, name="Rocks and Minerals", slug="rocks-and-minerals-b-2027", season=2027, division="B")
        db.add(event)
        db.flush()
        keys = {f['sha256']: 'private/' + f['sha256'] for f in spec['figures'].values()}
        built = build_draft(db, event, spec, keys)
        db.flush()
        exam = db.get(Exam, built['exam_id'])
        original_blueprint, original_title = exam.blueprint, exam.title
        result = publish(db, exam.id, 25)
        db.flush()
        assert result['published'] and not result['scored_start_allowed']
        assert exam.disposition == 'pending_disposition'
        assert not can_start_new_attempt(db, exam)[0]
        rollback(db, exam.id)
        db.flush()
        assert exam.title == original_title and exam.blueprint == original_blueprint
        assert not exam.published
        assert db.scalar(select(func.count(Question.id))) == 86
        assert db.scalar(select(func.count(ExamItem.id))) == 86
