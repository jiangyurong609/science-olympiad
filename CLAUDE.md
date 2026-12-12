# science-olympiad-platform

Students practise Science Olympiad events here. Real students use it, so a mistake costs a student's work. The owner has said: **"we cannot afford mistake anymore."**

## Release rules (live exams and content)

- **One exam at a time.** Publish one, check it, then publish the next. Never publish in bulk.
- **Check each exam server-side before it is published:** it starts (`can_start_new_attempt`), every figure URL on the live site returns an image, every question has a key and a topic tag, and the points add up to the paper's total.
- **Write a rollback command for every change and test it.** For exams, rollback is unpublish. Retire exams by marking them, never delete rows.
- **Topic gate.** A Dynamic Planet exam is offered as 2027 practice only if its questions are on 2027 hydrology (Earth's Fresh Waters). Glacier, ocean and plate-tectonics papers are format-only.
- **Publishing is the owner's decision.** Importing unpublished is fine. Flipping exams live needs a go-ahead.
- **Never set `Exam.disposition` by hand** to get around the classifier. The one exception is the established policy that `build_exam` gives every transcribed past test `imported_practice`.
- **Say what was and was not seen.** A passing test is not proof the screen works. If no browser was used, say so.
- **Real-browser check.** Run a real student session before and after each publish when BrowserSkill has a browser connected. If `bsk doctor` says `0 browsers connected`, tell the owner and do not fall back to CDP.

## Deploy

- `scripts/deploy.sh --tag <tag>` runs the full pytest preflight, a node syntax check, a Cloud Build image and `gcloud run deploy`. Cloud Run service `soplat-web`, project `video-agent-493605`, region us-central1.
- Deploy from the main folder. Untracked files only exist there, and a clean worktree deploy once shipped production without figures. Media must be tracked in git (`app/static/media/...`).
- Rollback: `gcloud run services update-traffic soplat-web --region us-central1 --to-revisions <previous-revision>=100`.
- Bump the `?v=` numbers in `app/static/index.html` when `app.js` or `styles.css` change.

## Production database

- Reach it through the proxy: `/opt/homebrew/bin/cloud-sql-proxy --address 127.0.0.1 --port 5434 video-agent-493605:us-central1:soplat-pg`. Build the URL in-process from Secret Manager `soplat-database-url`. Never print it. Stop the proxy when done.
- Investigations are read-only (`set_session(readonly=True)`). A write needs the owner's explicit ask. Audit every write.
- Scripts that write to prod default to dry-run and need `--apply` plus `SOPLAT_PROD_WRITE=1`.

## LLM calls

- Azure OpenAI `gpt-5.6-luna` runs on resource `scienceolympiad` (eastus), subscription `f48f5b93-064f-408c-aad9-ac25d2e07d20` for `jiangyurong609@gmail.com`. Production uses Secret Manager `AZURE_OPENAI_SCIENCEOLYMPIAD_KEY` and `https://scienceolympiad.openai.azure.com/openai/v1`; local credentials are in `.env`. The old `soplat-llm` subscription was disabled on 2026-12-03; do not restore its endpoint/key in a deploy. The shell's `OPENAI_API_KEY` shadows `.env`, so scripts must load `OPENAI_API_KEY`, `OPENAI_COMPATIBLE_BASE_URL` and `OPENAI_MODEL` from `.env` explicitly. A 401 usually means the wrong key.
- Exam short answers use rubric-based semantic grading. Exact normalized accepted-key equality may establish positive credit without a model; a nonmatch must never establish a finalized zero during an outage. Save submitted prose as grading-pending, show that status, and permit retry without changing the immutable submission. Remediation checks have a separate grading path.

## Real past papers

- Every multipart answer field must include its shared parent setup, measurements and tables. Compare all written parts directly with the source, and open a calculation as a student before release; a complete question count and a correct key do not establish answerability.

- The old text-only importer dropped specimen-photo and visually-keyed items (Kraemer 2018 served 6 of 48). Use `scripts/vision_import_past_test.py` (`--target prod-unpublished`). Papers go in unpublished.
- Take the division from the paper's own cover page, not the folder. The BullSO "Division B" folder holds byte-identical Division C papers. Pair keys by division.
- Dynamic Planet 2027 is Earth's Fresh Waters (hydrology). Real freshwater papers exist from 2021 to 2023.
- Rocks and Minerals specimen photos: `app/static/media/rocks-and-minerals/`, all 150 on the 2027 list. Only open licences (no NC or ND). CC BY and CC BY-SA need visible credit.
- Docs: `docs/season_2027/real_paper_import_report.md`, `real_paper_prod_import.md`, `specimen-image-audit.md`.

## Course and assessment authoring

- Start from the current official rules for the exact division and season. Map every required topic to teaching and assessment. Past papers inform task structure and difficulty; they do not establish the syllabus or scientific truth.
- Check the current official Rules Corrections and event clarifications as well as the downloaded manual. Retain dated source evidence and apply corrections as explicit overlays; do not silently rewrite the original manual excerpt. Event handouts and sample keys can contain simplifications or errors and still require scientific verification.
- Ground explanations in named scientific sources, preferably primary agencies or disciplinary references. Teach mechanisms, assumptions, uncertainty, and common misconceptions; a keyword match or a citation alone does not demonstrate adequate teaching.
- Use one clear core learning path. Give specific reading assignments, worked reasoning, and unfamiliar transfer tasks. Archive overlapping lesson sets reversibly and retain saved versions and student work.
- For visual questions, supply the actual readable figure beside the question. Learning exercises and exams must use different data. Independently rederive computed keys and check the rendered figure, units, labels, and rounding.
- Match original exams to measured, topic-appropriate real-paper structure: shared-figure clusters, identification, calculations, and explanation. Follow the current manual's time and equipment parameters. Give explicit partial-credit criteria and accept scientifically equivalent answers; test actual grading behavior.
- Inspect past-paper cover pages and actual figure pages when comparing formats. Oceanography archives inform form only. Keep points, shared-figure labels, readable natural image proportions, and text/data explanation tasks visible. Operational grading must receive the verified figure data needed to judge any promised method credit.
- Record automated critiques and every rejected input. Repair substantive findings before release. Model review is not human expertise: never manufacture editor/SME approval, approve claims merely to pass a gate, or label machine-checked content expert-reviewed.
- Dynamic Planet revision workflow: `scripts/build_fw_revision.py`, `scripts/review_fw_revision.py`, and `scripts/release_dp_2027_revision.py`. The release refuses stale or failed review, checks live asset bytes, and writes an exact rollback manifest. Publish exams individually with student-browser checks before and after.

## Student-facing behaviour worth knowing

- The Submit button is shared by every exam in a page session. Release its busy state on success as well as on failure (`tests/frontend/submit_button.test.mjs`).
- Browser breadcrumbs go to `POST /api/client-events` and appear in Cloud Run logs as `client_event`. Search for them when a student says something "didn't work" but the server log is silent.
- `GET /api/me/attempts` lists submitted attempts only. The Results tab and the exam cards' "View your submission" button read from it. The `soplat-deadlines` Cloud Run Job runs through `soplat-deadline-schedule` every minute, freezes expired unpaused active-account attempts from saved responses, and grades/retries pending prose without an open browser. Server deadlines still reject late edits immediately. Automatic submissions use the deadline as their finish time. Disabled QA accounts and genuinely paused clocks are excluded. Keep the worker image aligned with each web deploy; `scripts/configure_deadline_job.py` copies the verified web image/configuration without exposing credentials. Pause the schedule to roll back the automation; retain immutable submissions.
