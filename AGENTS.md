# Finish authorized work

Hard rule from the owner (2026-11-29): do not stop in the middle of an authorized task. Carry fixes through implementation, required validation, deployment or publication when authorized, and verification of the live user experience. Drafts, passing tests, or a successful build alone do not mean the task is finished.

When a new issue arrives, retain the unfinished work and return to it after handling the interruption. Keep an explicit record of what remains. Never describe an unpublished draft as a live fix.

If a concrete blocker prevents completion, state the blocker, the work still required, and the exact input or access needed. Do not skip scientific, grading, visibility, or student-work protections merely to finish faster.

Follow `CLAUDE.md` for release checks and production writes. Use BrowserSkill for browser work and stop owned sessions when finished.

Run backend pytest invocations serially. `tests/conftest.py` currently shares one SQLite database and artifact directory across runs; concurrent invocations can delete each other's fixtures. Do not launch focused pytest checks while the deploy preflight is running.
