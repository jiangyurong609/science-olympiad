# Anatomy & Physiology 2027 revision

Status: live, verified 2026-11-30. Course 11 version 2 has 15 lessons; Regional Papers 1 and 2 are exams 511 and 509. Runtime revision 212 serves the main domain and verification hostnames. Nineteen incomplete/prior-rotation papers are retired for new attempts; historical work remains. See `output/academic-expansion-2026-11-29/anatomy/prod-final-verification.json`.

## Controlling scope and format

The exact 2027 Division B manual controls: respiratory, digestive and immune systems; team of two; 50 minutes; one double-sided 8.5×11-inch sheet; two Class II calculators. Regional content is separated from the State/Nationals extensions. Respiratory treatments, digestive treatments and immune treatments belong in the extensions even when the underlying disorder is Regional.

The new learning path condenses 34 previous lessons into 12 Regional lessons and three extension lessons. Previous versions and saved work remain accessible as references. Three scored checks in each lesson sample understanding; they do not certify every taught skill. Written self-checks are explicitly unsaved and unscored. Separate exam questions use different figures, data and cases.

Both original papers have 90 items, 120 points, 50-minute server-enforced timing, 40 points per system, 60 one-point objective questions and 30 two-point written questions. They assess Regional content; they are not advertised as State/Nationals papers. Written method/result criteria require semantic grading, including when the student answer equals a short numeric reference. An unavailable grader leaves prose pending rather than finalizing an unsupported zero.

Actual past-paper inspection: Gopher 2018 B has 18 pages and 130 points (70 multiple-choice points, 60 written points), including a real alimentary-wall micrograph. The existing ten-item import is incomplete. ATX 2025 B and Rickards 2026 B show mixed objective, identification and written formats, but use prior system rotations. The UT source has conflicting division labels and is not a verified B benchmark. These sources inform format only, not current syllabus or scientific truth. No student-outcome difficulty calibration or human SME approval is claimed.

## Regional coverage map

Positions refer to the two original Regional papers. A range indicates relevant evidence across a cluster, not that every item tests every listed concept.

| Manual clause | Core lesson(s), suffix after `ap-core-2027-` | Paper 1 | Paper 2 |
|---|---|---|---|
| 3.a.i anatomy/function | resp-structure | 1–4, 7, 9 | 1–4, 6, 9–10 |
| 3.a.ii ventilation/measures | resp-measurement | 11–20 | 11–20 |
| 3.a.iii breathing patterns | resp-measurement, resp-disorders | 12, 17, 19 | 19–20 |
| 3.a.iv spirograms | resp-measurement | 11, 13–16, 20 | 11–18 |
| 3.a.v gas exchange/O2 curves | resp-transport | 5–8, 21–29 | 5, 8, 21–29 |
| 3.a.vi exercise/altitude | resp-transport | 21, 25, 29–30 | 22, 26, 30 |
| 3.a.vii six respiratory disorders | resp-disorders | 4, 10, 17, 19 | 3, 7, 20 |
| 3.b.i digestive anatomy/function | digest-structure | 31–40 | 31–40 |
| 3.b.ii canal/accessories | digest-structure | 31–40 | 31–40 |
| 3.b.iii four wall layers | digest-structure | 43, 46, 48 | 37, 45, 48 |
| 3.b.iv four regional linings | digest-structure | 41–46 | 41–46 |
| 3.b.v physical/chemical digestion | digest-structure, digest-processes | 38–39, 53–55 | 36, 39, 53, 60 |
| 3.b.vi macronutrient digestion | digest-processes | 51–60 | 51–60 |
| 3.b.vii exercise/obesity | digest-disorders | 50 | 50 |
| 3.b.viii required digestive disorders | digest-disorders | 36, 46–50 | 38, 47–50 |
| 3.c.i immune organs/functions | immune-organization | 61–65, 68 | 61–65, 68 |
| 3.c.ii innate defense | immune-organization | 66–70 | 66–69 |
| 3.c.iii adaptive defense | immune-adaptive, immune-disorders | 71–80 | 71–80 |
| 3.c.iv response/allergy | immune-adaptive, immune-hypersensitivity | 81–90 | 81–90 |
| 3.c.v required immune disorders | immune-disorders, immune-hypersensitivity | 69, 76–79, 81–90 | 70, 79, 81–90 |

Respiratory disorder sampling includes CF mucus/airway mechanisms, pneumonia versus emphysema, asthma airway narrowing and obstructive sleep apnea. Digestive sampling includes ulcers, cancers, diarrhea, lactose intolerance, hepatitis and appendicitis. Immune sampling includes the three named immunodeficiencies, RA/MS, thyroid autoimmunity, all four hypersensitivity types and their named examples. Educational profiles identify a mechanism within the named Regional set; they do not establish a unique patient diagnosis from a short vignette.

## Advanced teaching boundaries

- `advanced-respiratory`: 3.a.viii–x, additional disorders, regulation and treatments/preventions.
- `advanced-digestive`: 3.b.ix–xi, additional disorders, deeper liver/pancreas including Kupffer cells, and treatments/preventions.
- `advanced-immune`: 3.c.vi–ix, transplant/rejection, immunotherapies, additional disorders and treatments/preventions.

Advanced lessons are labelled and receive separate checkpoint sampling. These two Regional papers do not certify advanced assessment coverage.

## Visual and grading evidence

Nine original chart/schematic families use independent training and exam datasets. Real gastric tissue supports course instruction; two different unchanged public-domain/CC0 originals support exam tissue questions. Full image provenance and license verification are retained in `data/review/anatomy-2027/micrographs/`. Exam figures remain private and are uploaded by content hash; organ-bearing source filenames are not student-visible during attempts.

Retained reviews include blind solutions, source excerpts, actual image inputs, rejected drafts and critiques. Source support is per item, including multiple references for comparisons. Numeric fields and written calculation references have independently computed checks. Seven real Azure grading probes cover full/partial/wrong answers, method credit, arithmetic errors, wrong units and instruction injection.

Browser checks cover the concise course map, actual loaded chart and tissue sections, phone layout, checkpoint retry, saved-position resume and teacher pagination/topic coverage. Production verification includes both papers’ actual student-browser submissions, correct objective grading, rubric-based full and partial written credit, private tissue-image loading, teacher select-all across pages, private assignment preview/start/submit and assignment-relative figure captions. Synthetic attempts 106–112 are retained; the synthetic student and its Firebase identity are disabled and both test assignments retired. Student API checks refuse teacher insight access and another learner’s answers. One observed start request improved from 7081.4 to 1253.8 ms, and an answer-review request from about 5055 to 312.5 ms; these are individual observations, not a general benchmark.

## Rollback

Runtime: restore preceding revision 211 if the assignment-caption change needs rollback; revision 210 predates the image-signing performance changes. A runtime rollback does not undo content release metadata.
Course: `SOPLAT_PROD_WRITE=1 SOPLAT_PROD_EXPOSE=1 PYTHONPATH=. .venv/bin/python -m scripts.release_anatomy_2027 course --prod --apply --rollback`.
Exam: same command with `exam --test-id ap-2027-regional-evidence-1` or `-2` and `--rollback`; one paper per invocation.
Historical metadata: `scripts.retire_anatomy_historical --exam-id ID --prod --apply --rollback` with the same production opt-ins. Exact prior metadata is restored only if no later metadata has superseded it. No snapshots, responses, attempts or grades are deleted or rewritten.
