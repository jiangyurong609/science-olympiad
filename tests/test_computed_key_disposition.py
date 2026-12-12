"""Computed-key generated exams are servable as machine practice, and only those.

The gate is narrow on purpose: every item must be an original generated one whose key was computed
from recorded data (a data source and a spec hash), must be gradeable, and the exam is classified —
never hand-set. One item short, or a look-alike without the computed-key provenance, and the whole
exam stays unreviewed practice, which refuses new attempts.
"""
from app.core.database import SessionLocal
from app.models.entities import Event, Exam, ExamItem, Question, QuestionStatus
from app.services import student_visibility as sv


def _provenance(**overrides):
    base = {"import_kind": "generated_original_station", "original": True,
            "answer_computed_from": "data/rocks_minerals/specimen_properties_2027.json",
            "spec_sha256": "abc123"}
    base.update(overrides)
    return base


def _exam(slug, provenances):
    with SessionLocal() as db:
        event = Event(slug=slug, name="CK", division="B", season=2027)
        db.add(event); db.flush()
        questions = []
        for i, prov in enumerate(provenances):
            q = Question(event_id=event.id, status=QuestionStatus.DRAFT.value, stem=f"q{i}",
                         choices=["A", "B"], answer_spec={"correct_index": 1},
                         generation_provenance=prov)
            db.add(q); questions.append(q)
        db.flush()
        exam = Exam(event_id=event.id, title="CK", question_ids=[q.id for q in questions],
                    published=True, disposition=sv.DISPOSITION_PENDING, duration_minutes=20)
        db.add(exam); db.flush()
        for pos, q in enumerate(questions):
            db.add(ExamItem(exam_id=exam.id, question_id=q.id, question_version=q.version,
                            position=pos, snapshot={"stem": q.stem}))
        db.commit()
        return exam.id


def test_computed_key_exam_is_machine_practice_and_startable():
    exam_id = _exam("ck-ok", [_provenance(), _provenance(import_kind="generated_original_hydrology")])
    with SessionLocal() as db:
        exam = db.get(Exam, exam_id)
        assert sv.classify_exam(db, exam) == sv.DISPOSITION_MACHINE_PRACTICE
        assert sv.can_start_new_attempt(db, exam)[0] is True
        assert sv.is_unreviewed_practice(exam) is True      # still labelled as unreviewed


def test_one_item_without_computed_key_provenance_refuses_the_exam():
    for bad in (_provenance(spec_sha256=""), _provenance(answer_computed_from=""),
                _provenance(original=False), _provenance(import_kind="past_test"),
                _provenance(import_kind="generated_from_material")):
        exam_id = _exam(f"ck-bad-{id(bad)}", [_provenance(), bad])
        with SessionLocal() as db:
            exam = db.get(Exam, exam_id)
            assert sv.classify_exam(db, exam) == sv.DISPOSITION_UNREVIEWED_PRACTICE
            assert sv.can_start_new_attempt(db, exam)[0] is False


def test_ungradeable_computed_item_refuses_the_exam():
    exam_id = _exam("ck-ungradeable", [_provenance()])
    with SessionLocal() as db:
        q = db.query(Question).filter(Question.event_id == db.get(Exam, exam_id).event_id).first()
        q.answer_spec = {}
        db.commit()
        assert sv.classify_exam(db, db.get(Exam, exam_id)) == sv.DISPOSITION_UNREVIEWED_PRACTICE


# ----------------------------------------------------------------------------- the Roller Coaster kind

def test_coaster_kind_is_in_the_narrow_gate_and_serves_as_machine_practice():
    assert "generated_original_coaster" in sv.COMPUTED_KEY_IMPORT_KINDS
    exam_id = _exam("ck-rc", [_provenance(import_kind="generated_original_coaster"), _provenance()])
    with SessionLocal() as db:
        exam = db.get(Exam, exam_id)
        assert sv.classify_exam(db, exam) == sv.DISPOSITION_MACHINE_PRACTICE
        assert sv.can_start_new_attempt(db, exam)[0] is True


def test_coaster_item_missing_source_hash_key_or_originality_refuses_the_exam():
    base = dict(import_kind="generated_original_coaster")
    for i, bad in enumerate((_provenance(**base, spec_sha256=""), _provenance(**base, answer_computed_from=""),
                             _provenance(**base, original=False), _provenance(**base, original=None),
                             _provenance(import_kind="generated_original_coaster_lookalike"))):
        exam_id = _exam(f"ck-rc-bad-{i}", [_provenance(**base), bad])
        with SessionLocal() as db:
            exam = db.get(Exam, exam_id)
            assert sv.classify_exam(db, exam) == sv.DISPOSITION_UNREVIEWED_PRACTICE
            assert sv.can_start_new_attempt(db, exam)[0] is False


def test_coaster_item_without_a_gradeable_key_refuses_the_exam():
    exam_id = _exam("ck-rc-ungradeable", [_provenance(import_kind="generated_original_coaster")])
    with SessionLocal() as db:
        q = db.query(Question).filter(Question.event_id == db.get(Exam, exam_id).event_id).first()
        q.answer_spec = {}
        db.commit()
        assert sv.classify_exam(db, db.get(Exam, exam_id)) == sv.DISPOSITION_UNREVIEWED_PRACTICE
