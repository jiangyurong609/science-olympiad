# Rocks and Minerals: condensed course, 2026-11-29

The live course now has 16 core lessons in four units, replacing the required 72-lesson path. Repeated definitions, separate photo lessons and overlapping explanations have been merged. Core student-visible text fell from 79,092 to 13,397 words (83.1%). Estimated reading/work time fell from 1,174 to 319 minutes; these are authored estimates, not measured learning outcomes.

| Unit | Lessons | Purpose |
| --- | ---: | --- |
| Read mineral evidence | 3 | Use measurements, describe habit, explain chemistry and formation |
| Identify mineral families | 5 | Compare diagnostic properties, look-alikes, groups and gem materials |
| Explain and identify rocks | 7 | Connect the rock cycle, textures, compositions, environments and specimen evidence |
| Work a complete paper | 1 | Budget time, write to the evidence and diagnose an exam result |

Each lesson contains concise teaching, a worked example, a new written task with explicit criteria and scored knowledge checks. The course has 33 scored multiple-choice checks and 16 written self-check tasks. Written tasks are completed on paper and compared with a model; the platform does not save or grade those written responses. Core completion alone does not certify tournament readiness. Full mock exams remain the broader timed assessment.

The existing 150 specimen photographs remain available through 23 optional specimen-reference lessons. A single collapsed **Specimen reference & earlier lessons** panel provides search, a separate history view and eight results per page. It loads on demand and does not inflate core progress. Saved earlier lessons remain accessible through their original links and version-pinned progress. New core lessons have distinct IDs; earlier completions are not silently reassigned to new work.

## Content checks

The scope ledger and all 72 original-to-core curation decisions are in `output/rm-condensed-course-2026-11-29/audit.json`. The authoring source is `data/review/rm-condensed-course-2026-11-29/course.json`. Exact current Division B scope is recorded in `manual_scope/rocks-and-minerals.md`.

All 16 lessons passed image-aware automated critique and independent blind checkpoint solving. Incorrect inherited metamorphic-grade labels, ambiguous core photographs and unsupported identification shortcuts were removed or corrected. Chemistry, cleavage, hardness inequalities, grain sizes, formation settings and numerical examples were checked explicitly. The 50 displayed core figures were verified live against reviewed file hashes.

This is labelled practice content: automated checks have passed, but no human subject expert approval has been asserted. Broader syllabus coverage does not establish empirical difficulty equivalence with a tournament paper.

## Release and verification

Production course 1 is version 3, published with `scripts/release_rm_condensed_course.py`. Runtime revision `soplat-web-00203-8cs` receives all traffic. Production release preserved all 96 pre-existing progress rows and 180 original lesson versions with exact transaction-level fingerprints. No exams, attempts, scores or responses were changed.

Checks completed:

- Full backend deploy preflight and 57 frontend tests passed.
- Local student account completed all 33 scored checks; all 16 completions persisted.
- Local rollback restored the previous core while keeping newly completed work resumable as references; re-release retained those completions.
- Actual local student browser verified the core map, separate history, old-link reload and specimen comparison layout.
- Read-only production checks with student 16 confirmed four units, 16 visible core lessons, 23 specimen references, 64 earlier completions, preserved historic links and hidden answer keys. B086 attempt 94 remained 110/375.
- The production domain serves the exact verified runtime assets; protected endpoints still reject unauthenticated requests.

Evidence is under `output/rm-condensed-course-2026-11-29/`, including `production-release.json`, `production-student-verification.json`, `local-student-grading.json`, `rollback-student-proof.json`, `live-assets.json` and `live-figures.json`.

## Reversible restoration

Dry run: `PYTHONPATH=. .venv/bin/python scripts/release_rm_condensed_course.py --prod --rollback`

Apply only when restoration is intended: `SOPLAT_PROD_WRITE=1 SOPLAT_PROD_EXPOSE=1 PYTHONPATH=. .venv/bin/python scripts/release_rm_condensed_course.py --prod --rollback --apply`.

Rollback restores the earlier course structure and metadata, retains immutable content and progress, and leaves any started new core lesson discoverable as a reference. It refuses to overwrite later course revisions or metadata changes.
