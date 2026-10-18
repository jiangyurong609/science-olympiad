# Real-paper production import (unpublished)

Applied 2026-10-17 with `scripts/vision_import_past_test.py --target prod-unpublished --apply`
(`SOPLAT_PROD_WRITE=1`). Nothing published, no existing row touched, no `--replace`, nothing deleted.

## Target events

The 2026 rows (ids 12 `dynamic-planet-b`, 15 `rocks-and-minerals-b`) hold no exams. The live 2027 events carry a
`-2027` slug suffix, so the old `--season 2026 --event-slug` assumption was wrong. Imports went to
**event 61** (`rocks-and-minerals-b-2027`, season 2027, B) and **event 58** (`dynamic-planet-b-2027`, 2027, B)
via a new `--event-id` flag (slug stays the media-directory slug; the flag refuses a slug-prefix or division mismatch).

## Exams created (all `published = False`)

| exam | event | paper | items served | points | held (not served) | disposition (classify_exam) |
|---|---|---|---|---|---|---|
| 424 | R&M B | Kraemer 2018 | 69 | 69 | 0 | unreviewed_practice |
| 425 | R&M B | Rickards 2026 | 153 | 283 | 8 | unreviewed_practice |
| 426 | R&M B | Rickards 2021 (Nov, scilympiad) | 91 | 107 | 20 | unreviewed_practice |
| 427 | R&M B | Rickards 2022 | 78 | 95 | 10 | unreviewed_practice |
| 428 | R&M B | UT Regional 2023 (B/C) | 91 | 93 | 2 | unreviewed_practice |
| 429 | DP B | BullSO 2025 | 52 | 52 | 7 | unreviewed_practice |
| 430 | DP B | ATX archive f11 | 124 | 141 | 12 | unreviewed_practice |
| 431 | DP B | ATX archive f12 | 67 | 74 | 22 | unreviewed_practice |
| 432 | DP B | UT Invitational 2019 | 94 | 162.75 | 19 | unreviewed_practice |
| 433 | DP B | UT Regional 2020 | 102 | 102 | 4 | unreviewed_practice |
| 434 | DP B | ATX Regional 2025 (B/C) | 56 | 56 | 10 | unreviewed_practice |
| 435 | DP B | ATX Regional 2023 (B/C) | 57 | 76 | 11 | unreviewed_practice |
| 436 | DP B | UT Regional 2023 (B/C) | 53 | 146 | 4 | unreviewed_practice |
| 437 | DP B | UT Regionals (ATX) 2026 (B/C) | 80 | 105 | 3 | unreviewed_practice |
| 438 | DP B | Rickards 2021 (Nov, scilympiad) | 89 | 100 | 1 | unreviewed_practice |
| 439 | DP B | Kraemer 2018 | 55 | 75 | 2 | unreviewed_practice |
| 440 | DP B | SSSS 2021 trevorbosh (B/C) | 75 | 97 | 2 | unreviewed_practice |

Verified read-only after each apply: `published = False`, ExamItem count equals the plan's served count, every
`/static/media/...-real/...` URL in the snapshots is in `git ls-files` (0 missing), and the stored disposition equals
`classify_exam` (the importer never sets it by hand).

## Not imported (and why)

Over-coverage / over-points: USC 2025, UT Invitational 2025 (R&M B and DP), Rickards 2026 DP, kg123456789,
UFlorida 2019 DP; also SSSS Celerity (105%) and thenerdicat (104%), held back conservatively (candidates for a
follow-up). Purdue 2025 DP (refused, 70% coverage). Weak photos: UF 2018 R&M, ATX Regionals 2026 R&M.
Division unverified: UW River Falls 2025 DP (cover prints no division), MIT 2022. BullSO 2026 DP ("B" folder) not imported.

## Will they be startable once published? NO, not as they stand

`student_visibility.can_start_new_attempt` refuses new attempts when the disposition is `unreviewed_practice`
(only `imported_practice`, `machine_practice` and `reviewed` start). `classify_exam` returns `unreviewed_practice`
for every one of these because the imported questions are `draft` and do not clear `item_clears_every_gate`.
Publishing any of them as-is would produce a catalogue card whose Start button is refused with 409
("historical practice whose items have not been reviewed").
The older text-import exams (for example 349, 350) are startable only because `past_test_import.build_exam` hard-codes
`disposition="imported_practice"`. Making these startable is a separate owner decision (a reviewed disposition
route or an explicit imported_practice promotion); it was deliberately not done here.

## Roll back / retire

Unpublished is already the state. There is no delete path (rows are never deleted). To retire:
re-run the same command with `--replace` (unpublishes, sets `blueprint.retired = true`, writes an audit row
`vision_import_exam_retired`, then rebuilds), or by SQL for one exam (reversible, no delete):

    UPDATE exams SET published = false,
      blueprint = blueprint::jsonb || '{"retired": true, "retired_reason": "manual"}'::jsonb
    WHERE id IN (424,...,440);

Reverse by clearing `blueprint.retired`. Creation audit rows: `vision_import_exam_created_unpublished`.

Command shape (per paper, from `python -m scripts.vision_import_batch --print-prod-commands`, with
`--season 2027 --event-id 61|58` in place of `--season 2026`; `DATABASE_URL` via the Cloud SQL proxy on 5434):

    SOPLAT_PROD_WRITE=1 PYTHONPATH=. python -m scripts.vision_import_past_test <paper args> \
      --event-slug rocks-and-minerals-b --event-id 61 --season 2027 --target prod-unpublished --apply

## Published 2026-10-17 (owner approved)
- Published: 424 (Kraemer 2018 R&M B, 69 q) then 425 (Rickards 2026 R&M B, 153 q, 283 pts). Each passed: startable, 0 ungradeable, all figure URLs 200 on the live site, points total checked.
- Retired (unpublished, not deleted): 349 and 350, the old short text imports. Their only unsubmitted attempts (48, 28) were expired with 0 responses.
- Rollback: `UPDATE exams SET published=false WHERE id IN (424,425); UPDATE exams SET published=true WHERE id IN (349,350);`
