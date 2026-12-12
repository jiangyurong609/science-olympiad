"""Independent quantitative/coverage regressions for the unpublished Botany revision."""
import json
from fractions import Fraction
from pathlib import Path
import pytest
from app.services import academic_exam_loader as loader
from app.services.botany_coaching import LABELS
from app.services.scoring import is_servable
FOLDER=Path('data/review/botany-2027')

@pytest.fixture
def suite():return json.loads((FOLDER/'exams.json').read_text())

@pytest.mark.parametrize('paper,expected',[(0,{3:35,15:Fraction(1,20),19:Fraction(3,2),27:11,39:70,43:80,47:300,51:25}),(1,{3:400,15:3,19:Fraction(9,25),27:50,39:27,43:14,47:4,51:208})])
def test_numeric_results_follow_independent_physical_and_biological_balances(suite,paper,expected):
 # Values here are independently solved, rather than read from renderer/private keys.
 assert Fraction(120,240)*70==35
 assert (Fraction('112.4')-Fraction('110.6')-Fraction('.3'))/30==Fraction(1,20)
 assert Fraction('0.12')*Fraction('0.05')*60==Fraction(9,25)
 assert 40+Fraction(1,4)*(80-40)==50
 assert 9*3==27 and 28//2==14
 assert 10+7-8-3-2==4
 assert Fraction(12*6+8*4,Fraction(1,2))==208
 for pos,answer in expected.items():
  i=suite['tests'][paper]['items'][pos-1]
  assert i['question_type']=='numeric'
  assert abs(Fraction(i['answer'])-answer)<=Fraction(str(i['tolerance']))


def test_written_components_and_context_are_local_to_each_question(suite):
 for t in suite['tests']:
  assert len(t['items'])==64 and sum(i['points']for i in t['items'])==80
  assert t['strict_timer']and t['duration_minutes']==50
  assert [i['position']for i in t['items']]==list(range(1,65))
  assert len({i['kind']for i in t['items']})==16
  for i in t['items']:
   assert i['tier'] in {'easy','medium','hard'}
   assert i.get('coaching_topic',i['topic'])in LABELS
   assert is_servable(i['question_type'],loader.answer_spec(i),i['stem'],i['assets'])
   if i['question_type']=='short_answer':
    assert len(i['rubric_criteria'])==i['points']==2
    assert i['grading_context']['criteria']==i['rubric_criteria']
   if not i['assets']:assert 'figure_data'not in i['grading_context']
   if i['question_type']!='numeric':assert 'numeric_inputs'not in i['grading_context']
  assert sum(i['question_type']=='numeric'for i in t['items'])==8
  assert sum(i['question_type']=='single_choice'for i in t['items'])==40


def test_remediation_routes_the_new_seed_ploidy_question_to_fertilization(suite):
 i=suite['tests'][1]['items'][38]
 assert i['coaching_topic']=='botany_flowers_fertilization'
 assert 'endosperm'in i['stem']and i['answer']=='27'
