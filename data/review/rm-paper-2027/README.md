# 2027 B written-paper release, 2026-11-28

Published exams: 475 (fresh B086 / Mock Exam 10), 476 (Mock 11), 477 (Mock 12).
All three have new question identities. Existing exams and student work are retained.

Mock 11 and Mock 12 are original State/National practice: 41 multipart questions,
250 points, 50 minutes; five 40-point sections and a 50-point 25-specimen grid.
Identification accounts for 100/250 points; rock topics account for 130/250 points.
Images are actual open-license specimen photographs with visible attribution.
The time budget is an authoring estimate, not a student-calibrated difficulty claim.
These papers are machine-checked practice, not official tests or human SME approvals.

Scope authority: official 2027 Division B manual B41–B45 and current Science Olympiad
corrections/FAQs; `docs/season_2027/manual_scope/rocks-and-minerals.md` retains the event text.
Named science references are attached to each question. B086 informs the written-paper
format, not the scientific authority or the Division B syllabus.

Validation: full deployment pytest preflight, 28 frontend checks, focused student API
lifecycle/strict-timer/grading checks, 12 exact-input image-aware section critiques,
82 blind-solved questions, and 14 actual-grader calibration cases. Rejected critiques
and the rejected model-only grid count are retained. Grid points are now added in code
from independently judged labeled identities. Unavailable or ambiguous semantic grading
remains pending rather than being finalized as a wrong answer.

B086 is preserved as a source paper: 86 items / 375 original points; only 61 items /
224 points have defensible resolved keys. The other 25 are explicitly unscored,
including unresolved source figures/keys. No answer was invented to fill these gaps.

All pre-existing 460 exam blueprints were updated under audit 9950. New ORM exams
always receive strict_timer=true. Deadlines and responses were not modified. The four
previously paused attempts preserve their remaining time until one resume, after which
no new pause is permitted. Server deadlines reject late saves, and the display uses
server time plus a monotonic clock. Empty expired attempts are submitted; a retake gets
a new attempt rather than resetting an existing deadline.

Deployment: Cloud Run soplat-web-00187-vw7; image sha256:e3af3c58978624c4fc26e490982f177f588d59e7a4fa26567b81a071d64012bc;
Cloud Build fd1bb4c9-9199-42e1-91d1-db3c7fd7db3d. Both existing revision tags point to
the current code, so an earlier tagged URL cannot offer the prior pause/reset behavior.

Rollback commands (tested locally; retain all work):

```sh
SOPLAT_PROD_WRITE=1 python -m scripts.retire_rm_paper_mock --exam-id 477 --apply
SOPLAT_PROD_WRITE=1 python -m scripts.retire_rm_paper_mock --exam-id 476 --apply
SOPLAT_PROD_WRITE=1 python -m scripts.create_fresh_rm_b086_exam rollback --exam-id 475 --apply
SOPLAT_PROD_WRITE=1 python -m scripts.enable_strict_exam_timers --rollback 9950 --apply
gcloud run services update-traffic soplat-web --project video-agent-493605 --region us-central1 --to-revisions soplat-web-00186-zrz=100
```

Publishing/reviewing SVG figures on this Mac uses DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib.
Production publication defaults to dry-run and requires both SOPLAT_PROD_WRITE=1 and
SOPLAT_PROD_EXPOSE=1 with --apply. Publish one exam, check the student browser, then the next.
