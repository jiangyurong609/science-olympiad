"""Electrical source terminals are student-visible circuit data, not absent readings."""
from app.services.course_quality import UNAVAILABLE_SOURCE
from app.services.lesson_blocks import student_safe
from scripts.audit_rendered_content import defects_for


def test_electrical_source_terminals_are_not_missing_reference_material():
    block = {
        'type': 'worked_example', 'heading': 'Voltage divider',
        'prompt': "A 9 V source has two resistors between the source's positive and negative nodes.",
        'steps': ['Use the stated voltage and resistances.'],
    }
    assert not defects_for(student_safe(block, 0), block)
    assert not UNAVAILABLE_SOURCE.search("Measure between the source's negative and positive terminals.")


def test_absent_source_example_still_requires_review():
    assert UNAVAILABLE_SOURCE.search("Use the source's 1500 C example.")
    assert UNAVAILABLE_SOURCE.search('According to the source packet, choose the mineral.')
