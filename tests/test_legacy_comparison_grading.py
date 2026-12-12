"""An accepted property label must not bypass its saved comparison rubric."""
import pytest
from app.services import answer_grading as grading


def legacy_spec():
    return {'answer':'grain roundedness','accepted':['grain roundedness','angularity'], 'points':2,
            'rubric':'Full credit requires property and correct specimen contrast. Naming a property without the contrast earns half.'}


@pytest.mark.parametrize('answer',['grain roundedness','Angularity'])
def test_property_only_gets_explicit_half_credit_without_model(monkeypatch,answer):
    monkeypatch.setattr(grading,'grade_batch',lambda *_:pytest.fail('Known partial alias needs no model'))
    correct,points,diagnostic=grading.grade_single({'question_type':'short_answer','answer_spec':legacy_spec()},{'text':answer})
    assert not correct and points==1 and diagnostic['credit']==0.5
    assert 'contrast is missing' in diagnostic['rationale']


def test_full_comparison_still_uses_semantic_grading(monkeypatch):
    monkeypatch.setattr(grading,'grade_batch',lambda items:{0:{'credit':1,'verdict':'correct','rationale':'Correct specimen contrast'}})
    result=grading.grade_single({'question_type':'short_answer','answer_spec':legacy_spec(),'stem':'Compare A and B'},
                              {'text':'A has angular grains while B has rounded grains.'})
    assert result[0] and result[1]==2 and result[2]['grader']=='llm'


def test_ordinary_identity_alias_keeps_full_credit():
    spec={'answer':'Quartz','accepted':['rock crystal'],'points':3,'rubric':'Identify the specimen.'}
    assert grading.grade_single({'question_type':'short_answer','answer_spec':spec},{'text':'rock crystal'})[1]==3


def test_submission_path_keeps_finalized_grades_and_fixes_new_property_answers(client):
    from app.core.database import SessionLocal
    from app.models.entities import User,Event,Question,Exam,ExamItem,Attempt,Response
    with SessionLocal() as db:
        user=User(email='legacy-comparison@example.com',full_name='Test learner',role='student')
        event=Event(slug='legacy-comparison',name='Comparison',division='B',season=2027)
        db.add_all([user,event]);db.flush()
        q=Question(event_id=event.id,stem='Compare the specimens',question_type='short_answer',answer_spec=legacy_spec());db.add(q);db.flush()
        exam=Exam(event_id=event.id,title='Comparison',question_ids=[q.id]);db.add(exam);db.flush()
        db.add(ExamItem(exam_id=exam.id,question_id=q.id,position=0,snapshot={'stem':q.stem,'question_type':q.question_type,'answer_spec':q.answer_spec}))
        attempt=Attempt(exam_id=exam.id,user_id=user.id);db.add(attempt);db.flush()
        response=Response(attempt_id=attempt.id,question_id=q.id,answer={'text':'grain roundedness'})
        db.add(response);db.flush()
        rows=grading._short_answer_items(db,attempt)
        assert rows[0]['saved_grade'][1]==1
        overrides=grading.grade_attempt_overrides(db,attempt)
        assert overrides[q.id][1]==1
        response.is_correct=True;response.points_awarded=2;response.diagnostic={'grader':'accepted_key','rationale':'Historical grade'};db.flush()
        assert grading._short_answer_items(db,attempt)[0]['saved_grade'][1]==2


def test_multiword_property_is_not_mistaken_for_a_complete_contrast():
    spec=legacy_spec();spec['answer']='reaction to dilute hydrochloric acid';spec['accepted']=[spec['answer']]
    result=grading.grade_single({'question_type':'short_answer','answer_spec':spec},{'text':spec['answer']})
    assert result[1]==1 and not result[0]
