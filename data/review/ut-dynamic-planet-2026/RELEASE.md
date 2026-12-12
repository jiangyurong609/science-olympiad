# UT Invitational Dynamic Planet B/C — November 14, 2026

Published and verified: production **exam 530**, Dynamic Planet Division B event 58, on 2026-12-12 following the owner's explicit request. Student link: https://science-olympiad.com/#practice?event=dynamic-planet-b-2027. No real student attempt, response or score was changed.

Teacher review: https://science-olympiad.com/#insights/subjects/58/exams/530?tab=questions

The paper contains 60 numbered questions: 50 original multiple-choice questions (including one select-all) and 10 multipart written questions. The web version retains 89 answer fields, 115 points and a strict, unpausable 50-minute timer. Multipart source labels and original A–D/E–H choices remain visible. The select-all question uses a typed list with all six correct letter orderings accepted. All topic tags are mapped to the existing freshwater teaching taxonomy.

The cover's 108-point claim conflicts with the key and individual points, which sum to 50 + 65 = 115. The import uses 115 and retains the discrepancy in its blueprint. The paper remains labeled B/C and retains original breadth, including an evaporite question; it is not represented as a new official or universally syllabus-matched Division B paper.

Question 55(d)'s key overclaims what can be read beyond the horizontal extent of its diagram. The question is unchanged; the recorded grading overlay accepts a scientifically justified statement that the chart cannot give an exact threshold for a 1.2 m boulder. Original question and key files are retained privately, alongside the answer sheet.

Both diagrams are clean crops of original PDF bytes. The generic importer's added-caption overlays were rejected after visual inspection. Initial unpublished draft 528 was retired reversibly; its snapshots were retained and it had no student attempts. Replacement 529 had the corrected private assets, but the subsequent student start exposed a missing parent setup in a written question. It was unpublished and retired; only synthetic QA attempt 141 existed. Final replacement 530 includes source-extracted parent context and data in all 39 written parts, checked directly against the PDF. Three regression tests cover completeness, grading/retake, publish rollback and source-context data. The teacher browser loaded and displayed both images from the production application. Screenshots and detailed verification are in `output/ut-dynamic-planet-2026/`.

Validation: all 89 production snapshots match the prepared text, choices, keys, points and asset hashes. Twelve arithmetic results were independently derived. Six real model/accepted-key grading cases verified full, partial, incorrect and select-all judgments. The local API integration verifies draft access refusal, full-credit submission of all 89 answers (115/115), strict timing/no pause, answer-key concealment, blank retake and unchanged prior submission hash. Seven existing source-paper, timer and deferred-grading regression tests passed. No new application image or runtime change was needed.

Rollback (tested on local draft 1, then production draft 528):

```sh
SOPLAT_PROD_WRITE=1 .venv/bin/python -m scripts.publish_ut_dynamic_planet_2026 --exam-id 530 --rollback --apply
```

This unpublishes the exam without deleting questions or student work. Import defaults to dry-run and requires `--apply` plus the production-write guard for production changes. The owner authorized publication after import. Final live verification is in `output/ut-dynamic-planet-2026/final-live-verification.json`: primary-domain student catalog startability, all 89 canonical snapshot checks, exact 3,000-second deadlines, live student browser starts, production partial credit (QA 142: 1/115), and a blank retake (QA 143: 0/115). QA identities were disabled again, the owned browser session stopped, and temporary `utpublishcheck` removed. Existing student submissions were preserved.
