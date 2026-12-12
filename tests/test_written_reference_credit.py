"""A concise reference cannot bypass separately required method credit."""
from unittest.mock import patch
import pytest
from app.services.answer_grading import grade_single
from app.services.model_provider import ModelProviderError

def snapshot():
 return{'question_type':'short_answer','stem':'Calculate and show setup and result.','answer_spec':{'answer':'44','accepted':['44'],'points':2,'exact_full_credit':False,'rubric_criteria':['Show 440 divided by 10; award setup despite later arithmetic errors.','Report 44 dimensionless fold.']}}

def test_matching_result_does_not_receive_an_omitted_method_point():
 with patch('app.services.answer_grading.grade_batch',return_value={0:{'credit':0,'rationale':'No setup.'},1:{'credit':1,'rationale':'Correct result.'}})as grade:
  correct,points,details=grade_single(snapshot(),{'text':'44'})
 assert grade.call_count==1 and not correct and points==1
 assert details['criterion_credit']==[0,1]

def test_matching_reference_remains_pending_when_required_semantics_are_unavailable():
 with patch('app.services.answer_grading.grade_batch',side_effect=ModelProviderError('Unavailable')):
  with pytest.raises(ModelProviderError):grade_single(snapshot(),{'text':'44'})

def test_existing_snapshot_positive_key_behavior_is_preserved():
 old=snapshot();old['answer_spec'].pop('exact_full_credit')
 with patch('app.services.answer_grading.grade_batch',side_effect=AssertionError('Unneeded provider call')):
  correct,points,_=grade_single(old,{'text':'44'})
 assert correct and points==2
