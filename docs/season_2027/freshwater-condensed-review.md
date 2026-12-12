# What the audits taught us, and the freshwater revision

## Lessons carried forward

1. A large catalog does not make a coherent course. Use one short required path, merge repeated explanations and keep optional references and earlier work separate from completion.
2. Familiar multiple-choice success does not establish tournament readiness. Teach mechanisms, measurements, assumptions and written reasoning, then assess unfamiliar shared-figure tasks under the actual event parameters.
3. Current division/season rules define the syllabus. Past papers inform structure, and their own covers establish division. Oceanography results do not measure freshwater readiness.
4. Check every required figure, numerical key, unit conversion and rubric. A model can make arithmetic mistakes or return an option index inconsistent with its own reasoning; retain critiques and resolve them with independent work.
5. Completion, first-try success, retries, revealed answers, partial credit, omissions and pending grades are different evidence. Do not turn any one of them into an unsupported mastery claim.
6. A teacher needs a short overview with specific next actions, shareable links, a way back, filters and pagination. Detailed answers and history belong in deliberate drilldowns.
7. Follow-up assignments must start blank, stay private, retain verified figures and use strict deadlines. Withdrawn or unresolved source questions must not be reassigned merely to make a selection button work.
8. Preserve immutable student work and prove rollback. Validate the deployed user experience before calling a change complete; a build or passing model critique alone is insufficient.

## Freshwater course

The old catalog listed 35 freshwater lessons plus an optional overview video. Those 36 published entries have been replaced in the core path by **17 lessons in three units**, with **47 scored checks and 17 written self-check tasks**. Visible core text fell from 64,931 to 11,133 words, an **82.9% reduction**. Authored time estimates fell from 859 to 360 minutes; these are not measured learning outcomes.

| Unit | Lessons | Skills |
| --- | ---: | --- |
| Water budgets, basins and measurement | 6 | Budgets, climatic controls, networks, gauging, open-channel flow and flood probability |
| Sediment, channels and groundwater | 6 | Transport, landforms, aquifer properties, head/Darcy calculations, stream exchange and karst |
| Lakes, wetlands and environmental evidence | 5 | Lake budgets/mixing, wetlands, paleohydrology, human impacts/water quality and unfamiliar maps/data |

Every current 2027 B20–B21 topic is mapped into this path. Worked examples and written tasks use different numerical data. Twelve retained visual-transfer checks and a new paired rainfall/discharge figure provide actual stimuli. The core corrects overstatements about tracer velocities, groundwater-gradient vectors, deep-lake oxygen, palaeodischarge reconstruction, wetland flood effects and sediment inference.

All 17 final lessons passed image-aware scientific critique and independent blind checkpoint solving. Rejected inputs and model arithmetic errors are retained in the review history. This is automated assurance, not human SME approval. Written tasks are performed on paper and self-checked; the platform scores the knowledge checks, not those written responses.

Production course 7 is version 3. The release preserved all **40 earlier progress records and 78 saved lesson versions**, with exact transaction-level fingerprints. Earlier work and bookmarks remain accessible outside core progress. A teacher preview must use the active course map for counts and the next lesson, so withdrawn drafts do not become learning suggestions.

## Exams

The six authored freshwater papers contain **55–57 questions**, **126–130 points**, calculations, written explanations, shared figures and coverage of all 12 teaching/assessment topic groups. Their exact live stems, choices and keys match all 72 previously passed topic-section critiques. All nine previously published papers passed operational start/key checks and all **111 unique figure URLs** returned images with matching hashes.

Source comparison then found defects that gradeability checks cannot detect:

- Exam 374 is a text-only 55-item, 191-point import of a **231-point** source, omitting visual tasks. It also contains scientifically unreliable universal-depth questions.
- Exam 436 repeats source tasks and includes the original paper's explicitly **DIV C ONLY** final calculation.

Both imports are now archived from new practice. All their prior submissions, question snapshots, answers and grades remain unchanged. The six reviewed authored papers and Rickards November 2021 Division B paper remain available with strict 50-minute timers. The Rickards source is historical practice; its original extra material does not redefine the 2027 syllabus.

Timing and format targets are grounded in real freshwater papers, but tournament-equivalent difficulty has not been empirically established. Numeric fields score final answers; written responses receive semantic rubric credit. A provider outage leaves prose pending rather than finalizing a false zero. Synthetic full/partial/wrong-response checks passed using production model credentials.

## Teacher insights

- Concise freshwater labels replace instruction paragraphs as topic names.
- 210 historical question versions have content-based topic annotations; five unrelated items remain unclassified. Metadata annotations do not alter keys, snapshots or marks.
- Current lessons and saved earlier lessons are separate paginated collections. Unstarted current lessons are visible to the teacher.
- Weak observed topics link to specific lessons. A collapsed coverage view identifies topics with fewer than three graded observations; these are not called strengths or weaknesses.
- Prior-season and demonstrably flawed-import evidence stays in history and detailed review, with an explicit reason for exclusion from current-topic accuracy/readiness. Alex's prior history contains 28 prior-season observations and 53 observations from the defective import; neither should distort current freshwater readiness.
- Private assignments work from eligible current questions, preserve figures, begin blank and use server deadlines. Archived unsafe imports are review-only until corrected; teachers should use a current freshwater diagnostic to obtain usable new evidence.

## Verification and restoration

Evidence is in `output/dp-condensed-2026-11-29/`: course curation and word counts, exact review results, 111 live exam figures, 13 live course figures, protected-row fingerprints, local student grading, rollback/resumption proof, synthetic grading cases and teacher-assignment verification. Real local student and teacher browser sessions checked the course, earlier-work collection, hydrograph and bounded teacher drilldowns.

The deployment workflow runs the full backend preflight and client syntax checks; frontend regression coverage includes course-map filtering, separate earlier work, private assignments, topic guidance and pagination. Backend tests prove matching compact/detailed insight statistics, exact-version tags, excluded historical evidence and unchanged stored diagnostics. Backend pytest invocations must run serially because the current test fixture shares a SQLite database and artifact directory.

Final runtime `soplat-web-00206-8nk` serves 100% of traffic with client version 90. All 61 frontend regressions pass. Live browser verification confirmed 17 lessons and the correct next lesson through a direct teacher course URL, concise topic guidance and historical-exclusion explanations, and the seven-paper practice catalog. Exact deployed assets match the tested workspace. Historical paper labels now identify their tournament/date and archival state instead of raw filenames; label changes are audited and reversible through the same metadata script using action `label`.

Course restoration: `SOPLAT_PROD_WRITE=1 SOPLAT_PROD_EXPOSE=1 PYTHONPATH=. .venv/bin/python scripts/release_dp_condensed_course.py --prod --rollback --apply`. Local rollback was tested after completing all 17 lessons; all completions remained resumable, and re-release retained them.

Historical metadata restoration is one paper/action at a time: `SOPLAT_PROD_WRITE=1 SOPLAT_PROD_EXPOSE=1 PYTHONPATH=. .venv/bin/python scripts/repair_dp_historical_metadata.py tag --exam-id 436 --prod --rollback --apply`; replace `tag` with `archive` to restore that paper's prior publication metadata only if its defects have been resolved. The scripts reject later metadata changes and preserve snapshots, attempts and responses.


## Subsequent calculation-credit optimization

See [freshwater-method-credit-review.md](freshwater-method-credit-review.md). The subsequent revision replaces all six authored papers for new starts, adds independent method criteria to 52 calculations, strengthens selected transfer questions and repairs the format benchmark using original PDFs. The statements above about numeric answer-only grading and the old active exam IDs describe the preceding release, not the new working-credit editions. The Rickards import is now explicitly labelled an 89-question excerpt of a 90-question source. Earlier student work remains unchanged.
