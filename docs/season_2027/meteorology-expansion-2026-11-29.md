# Meteorology: first academic-event rollout

2027 Division B, Severe Weather & Storms. This is the first completed subject in the broader academic-event expansion, after Rocks and Minerals and Dynamic Planet. Other subjects remain queued in `academic-expansion.md`.

## Teaching and assessment

- Four units, 14 core lessons, 28 scored knowledge checks. Thirteen lessons cover regional material; the final unit is explicitly State/Nationals only. Written exercises have worked reasoning and independent self-check criteria, clearly labelled as unsaved and ungraded.
- Earlier 27 lessons become references. Their original versions, progress and checkpoint results are retained. No claim that completing the short MC checks demonstrates written mastery.
- Two original regional evidence papers, each 50 questions / 100 points / strict 50 minutes. Thirty-five questions (70%) per paper actually interpret supplied weather data. Ten distinct figures per paper include independently parameterized observations and a separate NOAA cloud photograph. Course observations and photos differ from exam stimuli.
- Surface observations/METAR, radar reflectivity/velocity/CC, Stüve-coordinate profiles, hodographs, temperature-layer precipitation, satellite channels, rainfall/wind/hail records, surge/tide, lake-effect/blizzard records and supplied NHC cases. State/Nationals-only Skew-T/LCL/CAPE/IDF assessment is excluded from the regional papers.
- Setup criteria explicitly preserve method credit after a subsequent arithmetic error. Final-answer numeric fields identify their required units and rounding. Written criteria accept equivalent scientific reasoning.
- Teacher topic guidance covers 14 groups with specific lesson destinations. Counts require actual finalized evidence; missing observations do not invent strengths or weaknesses. The existing private missed-question assignment workflow is supported.

A rule-group map is retained in `data/review/meteorology-2027/scope-map.json`. This is an initial regional assessment set, not an exhaustive bank for every listed subskill. Dedicated forecast-model comparisons, more cloud families and time-sequence radar tasks are useful next additions; no advanced paper is released here.

## Sources and review

Controlling scope: official 2027 Division B manual B35–B36 and https://www.soinc.org/meteorology-b. The official 2027 event slate controls the expansion priorities. The 2024 UT Austin cover and question pages informed format only; their climate rotation does not define the current syllabus.

Scientific references are retained in `app/services/meteorology_content.py`, course citations and question metadata. NHC post-storm reports supply Ian's 140 kt peak / 130 kt landfall and Helene's 120 kt peak / 60 kt later inland estimates; values, stages and timestamps are given to students. NOAA/NSSL cloud-photo originals and public-domain evidence are retained in `data/review/meteorology-2027/cloud-photos.json`. Private photo descriptions are stripped from served assets.

Exact-content, image-aware model reviews cover all 14 lessons (including blind solutions for 28 checks) and 26 paper/topic sections. Rejected inputs and later repairs remain in review history. Models are fallible: hashes, independent numeric oracles, visual inspection and operational grading tests supplement their critique. This is labelled machine-checked practice, without human SME approval or empirical student difficulty calibration.

## Verification and preservation

Evidence: `output/meteorology-2026-11-29/`.

- Full deployment backend preflight: 995 passing test cases; client syntax check passed. Final authored-content checks rerun after rubric changes.
- A read-only production rendering audit inspected 946 published lessons / 12,196 blocks before release: zero lessons with fewer than three readable steps.
- Isolated real student API: all 28 checkpoints graded and all 14 completions persisted; all course images and 20 exam figures matched reviewed bytes. Exams started with 50 blank questions, private keys and exactly 3,000-second deadlines.
- Actual production-configured Azure model: 18 synthetic full/partial/incorrect judgments passed. An isolated normal submission produced 3/100 from one full answer, one correct setup with an arithmetic error, and one wrong answer; all other questions were unanswered. Synthetic tests never modify a real student's work.
- A live production staff-only submission independently confirmed setup credit: `34 mm / 0.5 hour = 64 mm/hour` earned 1/2 overall: 1/1 for the valid setup and 0/1 for the incorrect result (68 mm/hour). The test attempt is excluded from student insights. A separate blank staff submission finalized at 0/100.
- After release, the rendering audit inspected 933 lessons / 12,024 blocks with zero unusable lessons.
- Teacher coverage and private assignment checks passed; a different synthetic student received 404 when trying to start the private exam. Student access to teacher insights received 403. BrowserSkill inspected the actual lesson gallery and timed exam/photo rendering.

The release replaces only generated mocks 269 and 270. Older historical Meteorology papers have not received a full scientific or scope audit in this rollout; their existing visibility gates and history remain. Previous-rotation material must not be described as current severe-weather coverage.

## Release and rollback

Live runtime is `soplat-web-00208-8lc` (100% traffic), with JavaScript v91 and a subject-neutral “Topic coverage” heading. The immediately preceding compatible runtime is `soplat-web-00207-rjs`. Course 9 is version 2; the new paper IDs are 503 and 505. All five retained preview tags point to the current runtime. Runtime, course version, new exam IDs and production verification are recorded in `production-verification.json` alongside individual release manifests. Runtime rollback before this rollout is Cloud Run revision `soplat-web-00206-8nk`.

Course rollback (after restoring a compatible runtime if necessary):

```sh
SOPLAT_PROD_WRITE=1 SOPLAT_PROD_EXPOSE=1 PYTHONPATH=. .venv/bin/python -m scripts.release_meteorology_2027 course --prod --apply --rollback
```

Exam rollback, separately for paper 1 and paper 2:

```sh
SOPLAT_PROD_WRITE=1 SOPLAT_PROD_EXPOSE=1 PYTHONPATH=. .venv/bin/python -m scripts.release_meteorology_2027 exam --test-id met-2027-regional-evidence-1 --prod --apply --rollback
SOPLAT_PROD_WRITE=1 SOPLAT_PROD_EXPOSE=1 PYTHONPATH=. .venv/bin/python -m scripts.release_meteorology_2027 exam --test-id met-2027-regional-evidence-2 --prod --apply --rollback
```

Rollback retains started lessons, question snapshots and student attempts. The old generated paper's publication metadata is restored from the exact manifest. Do not clear saved student work or assert approval merely to expose an exam.
