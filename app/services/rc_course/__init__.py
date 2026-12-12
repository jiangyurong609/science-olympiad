"""Roller Coaster B 2027 course: rules, scoring, physics, tuning, building and competition day.

Built the way the Rocks and Minerals photo-lab course is: every statement of a rule comes from the
RULES table (a verbatim quote of the 2027 Division B manual, checked against
docs/season_2027/manual_scope/roller-coaster.md by tests), every number comes from `derive.py`, and
every checkpoint key is computed by code and re-derived independently in tests/test_rc_course_2027.py.
No model drafts any prose or any key. A rule reading the manual leaves open is listed in
data/review/rc-course-2027/contested_facts.json and is never asserted.
"""
