# Source checkpoint — December 12, 2026

This checkpoint records the application, content definitions, media, release scripts and tests behind the recent platform work. It is committed on `honen-gap-closure`; pushing this branch does not itself deploy a new application image or publish additional exams.

## Review scope

The code review focused on staff-only insights, ownership checks on attempts and assignments, immutable submissions, strict server deadlines, deferred semantic grading, source/snapshot binding, figure retention and signed URLs. The frontend checks cover navigation, selection across pages, saving and submission states. The UT import additionally checks shared setup and measurements in every written-answer field.

The existing API route and browser application modules remain large. Splitting them into smaller feature modules is a maintainability follow-up, not part of this source checkpoint. Scientific review labels and unfinished-subject status are retained; this commit does not claim human subject-expert approval or completion of every course audit.

## Public repository boundary

The repository contains canonical authored course/exam definitions, source references, compact review manifests and the original generated figure inputs needed by the tests. Five named Solar System lesson definitions are retained as explicit exceptions to the general draft-cache exclusion because scientific regression checks read their exact stored answers. Original images retain attribution metadata.

Local operational reports, student records, browser captures, temporary credentials, downloaded reference archives, superseded drafts and large model caches are excluded. These files remain in the operator's workspace; they are not deleted. Authoring/review tools may require downloading their named reference inputs again before a fresh scientific review. They must not interpret a missing cache as approval.

Default secret detectors remain enabled. Narrow scanner exceptions cover document SHA-256 values and exact non-authentication content identifiers. A synthetic token canary verified that the default detector rules still reject credentials. No production credential values are included in the commit.

## Verification

The working workspace passed 1,144 backend checks and all 67 frontend checks. A separate export of the staged candidate is also tested to catch dependencies supplied only by local caches. Its first pass caught missing original freshwater figure inputs; those original inputs were added instead of accepting silently regenerated figures with different hashes. The complete separate-copy run exposed 14 failures from missing required content inputs; all 14 passed on recheck after adding the original B086 figures, course outlines, figure-text records and named lesson definitions. Four pre-existing database-backed export checks skip in this database-free copy; they pass in the working workspace. The final staged secret scan is clean. Detailed test outputs and the exact candidate tree are retained locally under `output/repo-sync-2026-12-12/`.

Student-facing publication is independent of source synchronization. The final UT Invitational Dynamic Planet B/C paper is production exam 530: 89 answer fields, 115 points and a strict 50-minute clock. Its student start, full setup, partial-credit submission and blank retake were verified in production. Earlier drafts were retired while retaining their snapshots and synthetic submissions.
