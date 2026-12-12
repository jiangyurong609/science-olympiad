"""Protect the real paper's completeness and keep unresolved grading off students."""
import copy
import json

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.models.entities import AuditLog, Base, Event, Exam, ExamItem, Question
from app.services.scoring import is_gradeable
from app.services.student_visibility import can_start_new_attempt
from scripts.import_rm_b086 import SPEC, build_draft, rollback, validate


@pytest.fixture(scope="module")
def paper():
    return json.loads(SPEC.read_text())


def test_all_source_items_and_figures_survive_without_student_grading(paper):
    report = validate(paper)
    assert report["items"] == 86 and report["points"] == 375
    assert report["native_figures"] == 24
    # Native PDF object order is NOT visual order: image 1 is the specimen table.
    assert paper["items"][0]["figure_files"] == ["p183-image-2.png"]
    assert paper["items"][2]["figure_files"] == ["p183-image-1.png"]
    assert paper["items"][23]["printed_number"] == "27"
    assert paper["items"][85]["points"] == 50
    assert "geothermal gradient" not in paper["items"][43]["stem"]
    assert "iron/copper thiosulfates" not in paper["items"][67]["stem"]
    assert "iron/copper thiosulfates" in paper["items"][63]["source_key"]
    assert "Barrovian" in paper["items"][40]["source_key"]
    assert "47. Geologists debate" not in paper["items"][40]["source_key"]
    for n in [41, 57, 86]:
        assert paper["items"][n - 1]["reference_answer"] == ""
        assert paper["items"][n - 1]["source_key"]


def test_point_loss_and_student_answer_contamination_are_rejected(paper):
    broken = copy.deepcopy(paper)
    broken["items"].pop()
    with pytest.raises(ValueError, match="86-item"):
        validate(broken)
    broken = copy.deepcopy(paper)
    broken["items"][0]["stem"] += " Your Answer: student text"
    with pytest.raises(ValueError, match="leaked"):
        validate(broken)


def test_draft_cannot_start_is_idempotent_and_rollback_retains_rows(paper):
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as db:
            event = Event(slug="rocks-and-minerals-b-2027", name="Rocks and Minerals",
                          division="B", season=2027)
            db.add(event)
            db.flush()
            keys = {f["sha256"]: "private-review/" + f["sha256"] + ".png"
                    for f in paper["figures"].values()}
            result = build_draft(db, event, paper, keys)
            db.flush()
            exam = db.get(Exam, result["exam_id"])
            assert exam.published is False
            assert exam.disposition == "pending_disposition"
            assert can_start_new_attempt(db, exam)[0] is False
            items = db.scalars(select(ExamItem).where(ExamItem.exam_id == exam.id)
                               .order_by(ExamItem.position)).all()
            assert len(items) == 86
            assert sum(i.snapshot["answer_spec"]["points"] for i in items) == 375
            for n in [41, 57, 86]:
                assert not is_gradeable(items[n - 1].snapshot["question_type"],
                                        items[n - 1].snapshot["answer_spec"])
            assert len(items[5].snapshot["assets"]) == 2
            assert items[5].snapshot["stem"].endswith(paper["items"][5]["stem"])
            again = build_draft(db, event, paper, keys)
            assert again["action"] == "already_imported" and again["exam_id"] == exam.id
            rollback(db, exam.id)
            db.flush()
            assert exam.blueprint["retired"] is True and exam.published is False
            assert db.scalar(select(func.count(Question.id))) == 86
            assert db.scalar(select(func.count(ExamItem.id))) == 86
            assert db.scalar(select(func.count(AuditLog.id))) == 2
    finally:
        engine.dispose()
