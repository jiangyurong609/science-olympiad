"""A photo item missed in a practice lab must still show its photo when it comes back as a transfer check.

The Error Notebook rebuilds a missed practice item from a snapshot. The snapshot kept the stem and the choices
only, so a miss on "Identify the rock or mineral shown." came back as a question about a picture that was not
there. It now carries `figures` through the snapshot, the transfer check and the delayed retention check.
"""
from datetime import datetime, timedelta, timezone

from app.core.database import SessionLocal
from app.models.entities import Concept, Event, PracticeSet, PracticeSetVersion, RemediationCase

FIGURE = {"url": "/static/media/rocks-and-minerals-b-practice/0084b980f85a20e28691.jpg",
          "alt": "Unlabeled specimen photograph", "label": "", "credit": "Photo: Jane Roe", "license": "CC BY-SA 4.0"}


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def make_set():
    with SessionLocal() as db:
        event = Event(slug="photo-rocks", name="Rocks", division="B", season=2027)
        db.add(event)
        db.flush()
        concept = Concept(event_id=event.id, name="Photo identification")
        db.add(concept)
        db.flush()
        ps = PracticeSet(event_id=event.id, concept_id=concept.id, slug="speed", title="Speed-ID", summary="",
                         status="published", current_version=1)
        db.add(ps)
        db.flush()
        db.add(PracticeSetVersion(practice_set_id=ps.id, version=1, review_status="machine_validated", claim_ids=[],
                                  citations=[], items=[{
            "id": "p1", "prompt": "Identify the rock or mineral shown.", "property_profile": [], "figures": [FIGURE],
            "choices": ["Galena", "Silver"], "correct_index": 1, "explanation": "Silver.",
            "misconception_by_choice": {"0": "That is Galena."}}]))
        db.commit()
        return ps.id


def test_missed_photo_item_returns_with_its_photo_in_the_transfer_and_delayed_checks(client, student_token):
    ps_id = make_set()
    session = client.post(f"/api/practice-sets/{ps_id}/start", headers=auth(student_token), json={"mode": "study"}).json()
    served = session["current_item"]
    assert served["figures"] == [FIGURE] and "correct_index" not in served and "explanation" not in served
    miss = client.post(f"/api/practice/sessions/{session['session_id']}/answer", headers=auth(student_token),
                       json={"item_id": "p1", "selected_index": 0}).json()
    case_id = miss["remediation_case_id"]
    with SessionLocal() as db:
        assert db.get(RemediationCase, case_id).diagnosis["transfer_source"]["figures"] == [FIGURE]
    client.put(f"/api/remediation/{case_id}/reflection", headers=auth(student_token),
               json={"reflection": "I guessed the common metal instead of reading the luster and tarnish."})
    transfer = client.post(f"/api/remediation/{case_id}/transfer", headers=auth(student_token)).json()
    assert transfer["question"]["figures"] == [FIGURE]
    from app.models.entities import TransferAttempt
    with SessionLocal() as db:
        correct = db.get(TransferAttempt, transfer["transfer_id"]).question_payload["answer_spec"]["correct_index"]
    ok = client.post(f"/api/remediation/transfer/{transfer['transfer_id']}/submit", headers=auth(student_token),
                     json={"answer": {"selected_index": correct}}).json()
    assert ok["correct"] is True
    with SessionLocal() as db:
        case = db.get(RemediationCase, case_id)
        case.plan = {**case.plan, "next_review_at": (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()}
        db.commit()
    delayed = client.post(f"/api/remediation/{case_id}/delayed-review", headers=auth(student_token)).json()
    assert delayed["question"]["figures"] == [FIGURE]


def test_an_item_without_figures_still_round_trips(client, student_token):
    """Nothing changes for the existing text-only labs."""
    ps_id = make_set()
    with SessionLocal() as db:
        v = db.query(PracticeSetVersion).filter_by(practice_set_id=ps_id).one()
        v.items = [{**v.items[0], "figures": []}]
        db.commit()
    session = client.post(f"/api/practice-sets/{ps_id}/start", headers=auth(student_token), json={"mode": "study"}).json()
    miss = client.post(f"/api/practice/sessions/{session['session_id']}/answer", headers=auth(student_token),
                       json={"item_id": "p1", "selected_index": 0}).json()
    client.put(f"/api/remediation/{miss['remediation_case_id']}/reflection", headers=auth(student_token),
               json={"reflection": "I guessed the common metal instead of reading the luster and tarnish."})
    transfer = client.post(f"/api/remediation/{miss['remediation_case_id']}/transfer", headers=auth(student_token)).json()
    assert transfer["question"]["figures"] == []
