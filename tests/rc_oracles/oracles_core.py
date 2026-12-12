"""Central oracles: the vetted rule-fact table.

A rule fact is a lookup, not a calculation: its key is the one statement of the four that the rule's own wording
supports. The independence comes from tests/test_rc_course_2027.py, which checks (a) that the numbers a true statement
prints appear in the verbatim rule quote and (b) that no false statement prints exactly the numbers and the opening
words of the true one.
"""
from app.services.rc_course import rulefacts


def rule_fact(inputs):
    return rulefacts.FACTS_BY_ID[inputs["fact"]]["true"]


ORACLES = {"rule_fact": rule_fact}
