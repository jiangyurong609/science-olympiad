# Freshwater optimization — 29 November 2026

The core course remains the condensed 17-lesson path. This revision improves the bridge from its worked examples to written exams: method credit, transfer tasks, explicit physical assumptions and a defensible format benchmark.

## What changed

Six new immutable editions replace authored exams 468–473 for new practice. Each retains its 55–57 questions, 126–130 points, shared figures, 12 topic groups and strict 50-minute server deadline. Earlier exams, snapshots, submissions and grades are retained; an existing attempt can resume against its original edition.

A total of **52 calculation questions** now use written working instead of answer-only fields. Two-point items award setup and result-with-units separately. Three-point items award the relationship in symbols/words, numerical substitution/conversion, and result-with-units separately. A correct bare result earns one point; valid preceding work survives an arithmetic error. A numerical expression alone does not meet the explicitly requested relationship-explanation criterion on a three-point question. Equivalent methods, appropriate extra precision and equivalent units are accepted. Every revised calculation is independently recomputed from its saved parameters; the verified equation, substitution, units, unrounded result and tolerance reach the semantic grader. The lake budget asks for direction as well as magnitude.

Other improvements include an omitted fifth reach option, the distinction between the deepest measured lake temperature and actual lake bottom, independent temperature/flowing-well criteria, an explicit hydraulic-connection assumption, correct mass-load terminology, formula selection on selected calculations, and cross-bed interpretation without a supplied rule. The first question carries a short resource/answer-format note in its context, not in an oversized question heading. Private assignments inherit the same keys and criteria.

The rules allow a binder and two Class II calculators. Looking up relationships is part of the task; these papers do not require unaided formula memorization.

## Benchmark correction

`data/review/dp-method-2027/benchmark.json` records source paths, hashes and counting conventions from original PDFs:

| Source | Main numbers | Separately point-bearing response units | Printed points |
|---|---:|---:|---:|
| UT Invitational Division B, 29 October 2022 | 47 | 61 | 90 |
| UT Regional 2023, B portion only | 50 | 50 | 132 |
| Rickards Division B, 6 November 2021 | 90 | 90 | 101 |

UT 2022 has shared figures A–G and multi-part calculations. UT 2023 question 51 is explicitly Division C and is excluded. The live Rickards import omits source question 57 and contains 89 questions/100 points; it is an excerpt, not a complete benchmark. Earlier served-import measurements remain in the code only for audit reproducibility and are explicitly marked invalid for difficulty benchmarking. The incomplete SSSS import is also excluded.

These measurements establish format variation, not a difficulty scale or scientific authority. Historical permafrost, cryosphere or other extra topics do not expand the current Division B syllabus. Scientific answers and 2027 scope are checked independently against the manual and named sources.

## Review and grading limits

Exact-content image-aware model reviews retain their input hashes, critiques and previous rejected versions. A critique incorrectly proposed lowering one stream-network key from 4 to 3. A full node-by-node trace and inspection of the actual image confirmed the two third-order tributaries that produce order 4; the correct key was retained, and the disagreement is preserved. Automated review is not human subject-expert approval.

The first stress batch repeated five synthetic answers to the same question together. It produced one false method-credit award in 65 cases; a separate isolated call awarded that answer zero. This result is retained in `grading-repeated-question-stress.json`, not discarded or represented as a clean pass. Production-style checks use one answer per question per batch. Semantic grading remains a model judgment, with teacher-visible criterion rationales; it is not a guarantee of error-free scoring. Provider failure leaves prose pending rather than assigning a finalized zero.

No representative timed student-pair trial or human SME review has occurred. The timing estimates remain labelled estimates. The pilot tool can freeze explicitly selected current exam IDs, so new evidence will not mix versions. Three independently observed pairs per paper, including two prepared pairs, are a local screening minimum, not an official calibration standard. Record binder/calculator conditions, prior exposure, interruptions, completion time, omissions, question dwell and substantive feedback before adjusting difficulty again. Student pairs are one observation each.

## Release and restoration

Prepare, publish and verify one paper at a time with `scripts/build_dp_coach_mocks.py --spec-path data/review/dp-method-2027/tests.json`. Publication requires a fresh passed review and verifies figure bytes, keys, points, startability and preserved old student-work fingerprints. Rollback uses the same command with action `rollback`, the selected `--test-id`, `--apply` and `SOPLAT_PROD_WRITE=1`; it unpublishes the new edition and restores the preceding paper's publication metadata. Never delete attempts or recompute previous grades as part of this release.

Changes are content and authoring tools. The deployed runtime already supports independent criterion scoring and question context; no client or grading-runtime deployment is needed for these editions. Production publication and live verification evidence belong in `output/dp-method-2026-11-29/`.


## Verified live result

Published sequentially as exams **497–502**, replacing **471, 472, 473, 468, 469, 470** respectively for new starts. All **336 questions**, **52 working-credit calculations** and **66 unique figure assets** match the reviewed specifications. Each paper has a strict 50-minute server deadline. Live catalog verification showed one card per paper, all seven current papers startable; the read-only catalog service for the actual production student returned in **0.401 seconds**. The application remains on runtime `soplat-web-00206-8nk`; this is a published content change, not an undeployed draft.

The backend full suite passed **986 tests**; focused authoring, publication/rollback and pilot checks also pass. All **72 exact-content review sections** pass. Production-style grading checks passed **65/65 synthetic cases**. An actual isolated student API submission returned the expected **5/128** after a full worked answer, a bare correct result and a valid-method/arithmetic-error answer; all remaining questions were deliberately unanswered. Private-assignment checks preserved all scoring criteria, began blank, enforced a seven-minute deadline and denied the student access to teacher insights. These are synthetic operational checks, not student difficulty evidence.

Browser validation used the isolated real student role for writing, saving, figures and the running timer, and the production staff student preview before/after each catalog release. Production student catalog and insight services were checked read-only; no real student attempt was created. The protected fingerprints for each previous paper remain in the individual release manifests.

The version-frozen six-paper pilot is in [dp_method_pilot/manifest.json](dp_method_pilot/manifest.json); its [roster template](dp_method_pilot/roster-template.csv) contains 18 empty planned pair slots. The report correctly says `awaiting_students`, zero eligible pairs, and no formal calibration. To update it after genuine observations, copy the roster to a private file, fill the confirmed attempts/conditions, then use `python -m scripts.dp_timing_pilot report --prod --pilot docs/season_2027/dp_method_pilot --roster <private-roster.csv>`. Do not edit the frozen manifest or pool old versions.

For one-paper rollback, for example: `SOPLAT_PROD_WRITE=1 PYTHONPATH=. .venv/bin/python -m scripts.build_dp_coach_mocks rollback --spec-path data/review/dp-method-2027/tests.json --test-id dp-2027-freshwater-mock-4-working-v1 --apply`. Rickards label restoration uses `scripts/repair_dp_historical_metadata.py label --exam-id 438 --prod --rollback --apply` with both production environment guards. These commands restore availability metadata and retain student work.
