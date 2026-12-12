# Dynamic Planet exams unpublished 2026-10-17

2027 Dynamic Planet is Earth's Fresh Waters (hydrology). These 17 published exams on event 58 were glaciers, oceanography, plate tectonics or mixed, plus one junk exam, so they were set to `published = false` (not deleted). Each has `blueprint.hidden_reason` and an audit row `exam_unpublished_off_topic`.

IDs: 25, 157, 217, 233, 249, 365, 366, 367, 368, 369, 370, 371, 372, 373, 375, 376, 377.
Left live (on topic): 266, 268 (generated mocks), 374 (Test Exchange 2022 thenerdicat, 84% hydrology).
Only unsubmitted attempt on them: attempt 30 (user 2, exam 377), expired 2026-09-21. Submitted attempts are untouched.

Rollback (restores the list):
    UPDATE exams SET published = true WHERE id IN (25,157,217,233,249,365,366,367,368,369,370,371,372,373,375,376,377);
