"""Release safeguards for defects found during the original Circuit Lab paper review."""
import copy
import json

import pytest

from app.services.circuit_lab_content import FOLDER
from scripts.release_circuit_lab_exams import validate_exam


def paper():
    return json.loads((FOLDER / 'exams.json').read_text())['tests'][0]


def test_rejects_multiple_answers_in_one_numeric_field():
    test = paper()
    item = next(i for i in test['items'] if i['question_type'] == 'numeric')
    item['answer'] = '450; 0.020'
    with pytest.raises((AssertionError, ValueError)):
        validate_exam(test)


def test_rejects_choice_options_in_a_numeric_entry_question():
    test = paper()
    item = next(i for i in test['items'] if i['question_type'] == 'numeric')
    item['choices'] = ['1', '2', '3', '4']
    with pytest.raises(AssertionError, match='must not carry choice options'):
        validate_exam(test)


def test_rejects_hidden_two_point_rubric_for_one_point_choice():
    test = paper()
    item = next(i for i in test['items'] if i['question_type'] == 'single_choice')
    item['grading_context']['criteria'] = ['One point for current.', 'One point for direction.']
    with pytest.raises(AssertionError, match='conflicting written scoring'):
        validate_exam(test)


def test_rejects_copied_scenario_answer_in_another_question_context():
    test = paper()
    test['items'][0]['grading_context']['figure_data']['numeric_answer'] = 9
    with pytest.raises(AssertionError, match='Shared answer'):
        validate_exam(test)
