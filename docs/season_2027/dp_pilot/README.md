# Dynamic Planet timing pilot

This pilot checks the workload and clarity of the three 2027 Division B freshwater practice papers. The plan has nine pair slots, three per paper. It is ready to enroll students; no students have been recruited or counted as pilot evidence.

The frozen manifest identifies the exact exam, item versions, content fingerprints and screening policy. Keep that manifest unchanged. Store filled rosters and reports in `data/artifacts/pilots/`, which is ignored by Git. Use participant codes, with the coach keeping any name-to-code mapping separately.

## Coach preparation

Assign each pair one unseen paper. Aim for two prepared pairs and one developing or new pair on each paper; add more pairs if the first results are inconsistent. “Prepared” means the pair has already studied the freshwater topics and practiced the principal calculations and diagrams. Set this category before seeing their pilot score. Keep participants who have already seen any of the three forms outside this initial cohort.

Use fresh participants for a revised-paper retest. Neither a student nor their account may represent multiple independent observations in this initial pilot. A pair is one observation, not two. Existing staff QA, incomplete practice, previous exposures, accommodated sessions and interrupted sessions are excluded from the standard timing comparison. Keep accommodated or interrupted sessions as separate qualitative evidence.

Check the [current official rules and corrections](https://www.soinc.org/rules-2027) before running the pilot. The project's [2027 manual excerpt](../manual_scope/dynamic-planet.md) specifies up to two participants, approximately 50 minutes, two Class II calculators and a binder of any size. Use the official manual's exact conditions and the [freshwater event page](https://www.soinc.org/dynamic-planet-b); do not add coaching hints during the timed work.

One student uses their own account to enter the pair's answers while both partners collaborate. Do not share passwords. Reload the app immediately before starting and begin a new attempt after the pilot was frozen. An earlier “Resume Exam” session is not an unseen pilot session. A coach should observe the session and record the actual attempt ID after submission: the student's Results row shows “Attempt #” followed by that number, including when grading is pending. Choose the exact “Original Practice Test 1”, “2” or “3” assigned in the manifest from [Dynamic Planet Practice](https://science-olympiad.com/#practice?event=dynamic-planet-b-2027).

## Student briefing

Work with your partner for up to 50 minutes. Use the permitted reference materials and calculators. Divide the work as you normally would in competition, and enter the pair's answers in one account. Keep the exam visible while working; use the question map to move between items. Follow each question's units and rounding instructions.

Tell the observer when you have finished your answers and your final check. Submit when finished, or stop working at 50 minutes and follow the observer's submission instructions. Do not continue answering after the stop. If the app or connection fails, tell the observer immediately. Do not consult answer keys or other people during the session.

Afterward, flag question numbers with unclear wording, hard-to-read figures, excessive calculation work, or grading concerns. Record what confused you without copying your answer or another team's work into the feedback sheet.

## Observer recording

Start a separate stopwatch when the first question is visible. Record:

- `stop_seconds`: when work stopped, at or before 3,000 seconds. The five-second tolerance in the report is for observer recording precision, not extra working time.
- `finished_seconds`: when the pair declared that answers and checking were complete. Leave blank if unfinished at the stop; never enter 3,000 merely because the timer ended.
- Preparedness, prior exposure, standard conditions and any interruptions. Use `conditions_confirmed=yes`, `prior_exposure=no` and `interruptions=none` only when observed or confirmed.
- Both participant codes and the submitted attempt ID. A browser session left open without submission is not a completed observation. A pending written grade is still pending, not zero credit.

The app records response times and answers. Its server submission timestamp can include network, sync and grading delays, so use the observer stopwatch for paper-level pacing. The new visible-dwell telemetry saves time on question changes, submission and exit, including visited blanks. It excludes time while the page is hidden. Screen dwell is approximate and cannot measure both partners' simultaneous thinking.

The report leaves missing or older telemetry unknown. It cannot infer why a blank question was skipped; use the debrief to distinguish time pressure from uncertainty or a technical failure.

## Run the report

The pilot commands read the database only. They do not create students or attempts, submit exams, change grades, publish papers or accept calibration. Production reads use the project's usual Cloud SQL proxy and in-process Secret Manager connection; do not paste a database URL or credentials into a command or document.

From the repository root, copy the templates into a private working folder:

```sh
mkdir -p data/artifacts/pilots/dp-freshwater-2027-timing-v1
cp docs/season_2027/dp_pilot/roster-template.csv data/artifacts/pilots/dp-freshwater-2027-timing-v1/roster.csv
cp docs/season_2027/dp_pilot/feedback-template.csv data/artifacts/pilots/dp-freshwater-2027-timing-v1/feedback.csv
```

Fill the private copies after the sessions. Preparedness values are `prepared`, `developing` or `new`. Feedback categories are `wording`, `figure`, `calculation`, `time`, `grading` or `other`.

Start the proxy in a separate terminal:

```sh
/opt/homebrew/bin/cloud-sql-proxy --address 127.0.0.1 --port 5434 video-agent-493605:us-central1:soplat-pg
```

Generate the report:

```sh
.venv/bin/python -m scripts.dp_timing_pilot report --prod \
  --pilot docs/season_2027/dp_pilot \
  --roster data/artifacts/pilots/dp-freshwater-2027-timing-v1/roster.csv \
  --feedback data/artifacts/pilots/dp-freshwater-2027-timing-v1/feedback.csv
```

The default report goes to `data/artifacts/pilots/dp-freshwater-2027-timing-v1/report.json`. The same folder receives a readable `summary.txt` and CSV files for paper summaries, question metrics and shared-figure clusters. Blank cells mean unknown, not zero. Stop the proxy when finished. If a frozen question, figure reference, point value or duration changes, the report refuses to pool versions. Freeze a new pilot in another folder and retest with fresh pairs, for example:

```sh
.venv/bin/python -m scripts.dp_timing_pilot freeze --prod \
  --out docs/season_2027/dp_pilot_v2 --pilot-id dp-freshwater-2027-timing-v2
```

## Use the findings

Review each paper separately. The report includes observer finish times, unfinished prepared pairs, omissions, score fractions, question dwell, shared-figure cluster dwell, and participant feedback. It excludes unconfirmed or repeated observations and checks the immutable submission manifest before using answers.

Initial screening asks for at least three pairs per paper, including two prepared pairs. The report flags questions with at least 25% omissions or a median visible dwell of at least 180 seconds, and prepared pairs who are unfinished or omit over 10% of items. These are local review prompts, not official standards, automatic diagnoses or instructions to make every difficult item easier. Check sample sizes beside each metric.

Use the debrief to choose the smallest defensible correction: shorten redundant reading, clarify an ambiguous diagram, reduce an overloaded calculation, or change an unrealistic section workload. Keep purposeful challenging items and tiebreakers. Record the change and repeat the pilot on the revised version with fresh participants.

The small paired pilot provides directional workload evidence. Formal item calibration remains a separate process: the existing platform requires at least 30 unique individual students plus its other thresholds and an independent acceptance decision. Keep paired pilot attempt IDs available to the reviewer so collaborative sessions are not treated as individual evidence. Human scientific review and competition-ready release decisions remain separate. This pilot never changes those labels automatically.
