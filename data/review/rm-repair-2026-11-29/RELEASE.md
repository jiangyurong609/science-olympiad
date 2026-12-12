# Rocks and Minerals repair release — 2026-11-29

Published and verified on https://science-olympiad.com/#practice?event=rocks-and-minerals-b-2027

Cloud Run revision: soplat-web-00188-qch, 100% traffic. Client v76.
Build: a60f4f9c-87b6-470a-964a-ad9581634690.
Image: sha256:4f9e5733a46a2881b75a47a72ae0517aca6a6ad7a83b32fc486e55879110c6d7.
Previous revision: soplat-web-00187-vw7.

| Edition | New exam | Retained prior exam | Scored questions | Points | Strict minutes |
|---|---:|---:|---:|---:|---:|
| b086 | 478 | 475 | 86 | 375 | 50 |
| mock11 | 479 | 476 | 86 | 375 | 50 |
| mock12 | 480 | 477 | 86 | 375 | 50 |

Each replacement has fresh question identities and blank responses for a new attempt. Prior exams were retired, not deleted. All prior question IDs, snapshots, attempts, deadlines, responses, submissions and revisions compared identically before/after. No real student attempt was created for testing.

B086 is explicitly **Corrected Practice**. The original graded PDF and its source keys are preserved. Corrections and illustrative supplementary observations resolve clipped prompts, missing figures and ambiguous keys; these are not claimed to be recovered original measurements or an official answer key. Its historical advanced material may exceed current 2027 Division B scope.

Mocks 11 and 12 each add 25 substantive non-identification questions and split specimen identification into individual questions. Each paper has 50 specimen identities worth 150/375 points (40%). The 50-minute limit is an authored competition limit, not a student timing pilot. Automated review does not confer human SME approval.

Validation: full pytest deploy preflight and client syntax passed; 29 frontend checks passed; 18 exact-current-input image-aware content reviews passed; 29 actual-grader calibration cases passed. Local browser checked blank start, image/table rendering, exit/resume without extending the deadline, and Q1 scoring (2/375 with other answers blank). All 86 canonical B086 keys scored 375/375 through the actual API in the local integration test. The publish/rollback integration test retained prior attempts and new responses. Production browser verified each new card individually before proceeding to the next release. Live assets matched reviewed hashes; candidate and main-site JS matched exact bytes.

All 466 retained exams have strict_timer=true. Four legacy pauses predating the policy remain preserved; after their first resume no new pause is permitted. Tests verify no deadline reset, rejected late saves, and a server-synchronized monotonic countdown.

The production rendered-content audit passed its existing release gate (no published lesson with fewer than three readable steps). Its archived report still lists other pre-existing content flags; this release does not claim those were repaired.

## Rollback

Exam rollback restores the previous publication metadata without deleting any work. The generic rollback path was exercised by the local integration test. Run the relevant command from the project with the authorized production proxy available:

```sh
SOPLAT_PROD_WRITE=1 PYTHONPATH=. .venv/bin/python -m scripts.release_rm_repairs rollback --exam-id 478 --apply
SOPLAT_PROD_WRITE=1 PYTHONPATH=. .venv/bin/python -m scripts.release_rm_repairs rollback --exam-id 479 --apply
SOPLAT_PROD_WRITE=1 PYTHONPATH=. .venv/bin/python -m scripts.release_rm_repairs rollback --exam-id 480 --apply
```

For an application rollback, restore the affected editions first, then route traffic to the previous revision; preserve all retained attempts:

```sh
gcloud run services update-traffic soplat-web --project video-agent-493605 --region us-central1 --to-revisions soplat-web-00187-vw7=100
```

Review inputs, prior rejected critiques, final critiques, calibration cases, release audits, browser observations, runtime hashes and preservation comparisons are archived beside this report.
