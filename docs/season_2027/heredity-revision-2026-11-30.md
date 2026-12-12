# Heredity revision — 2026-11-30

Status: course16/version2 and both revised Regional papers are live. Paper 1 is exam513; Paper 2 is exam514. Runtime revision `soplat-web-00215-fxl` serves the main site and all verification tags. All 17 lessons and 172 blocks passed the production render audit; actual student and teacher BrowserSkill checks are retained.

The exact 2027 Division B manual is retained at `manual_scope/heredity.md`. Regional includes population genetics and PCR. Non-Mendelian inheritance, linkage, UV repair, lac, additive traits and Sanger are State/Nationals; trp is Nationals only. Past-paper format is evidence about task design, not authority for scope or scientific keys.

The condensed course has 17 lessons and 51 scored checks: 10 Regional, six State/Nationals and one Nationals. Thirty-one earlier lessons become references, with saved versions and progress retained. Local release, rollback and reapplication preserved both earlier and newly saved work. The exact final course passed blind checkpoint solving and source/figure critique. Student-browser checks covered an incorrect answer, successful retry, saved-position restoration, readable figures and a narrow layout. Teacher-browser checks covered named topic coverage, lesson destinations, pagination and the record of a non-first-try success.

The final papers each have 80 questions and 92 points: 68 one-point objective/numeric tasks and 12 concise two-point written responses. The six domain totals are 15, 15, 16, 16, 15 and 15. Whole-paper review rejected earlier drafts with excessive repetition and written workload. The planned 2,420 seconds includes reading and responding, leaving 580 seconds for checking. This is an editorial estimate without student timing calibration. The server deadline is exactly 3,000 seconds and cannot pause.

Retained review findings include incorrect exon-joining keys, an ambiguous conditional probability, incorrectly typed multi-part numeric fields, incomplete method-credit rules, repeated or revealed answers, unsupported source associations and an underspecified reverse primer. Rejected drafts and reviews remain under `data/review/heredity-2027`. Both final papers passed matching independent source/figure reviews and student-visible whole-paper reviews. Production synthetic attempts113 and114 each earned the expected 6/92, including rounded numeric answers and method credit with an incorrect result. All eight private figures per paper returned verified image bytes.

Diagrams and synthetic records are original. Three unchanged CDC-provided chromosome-image renditions have recorded public-domain provenance. The teaching image and the two exam photographs are different. Questions respect the limited resolution and do not infer clinical outcomes. Superseded public drafts are retained privately, leaving only the 18 current course figures in the public media directory. Exam figures remain private.

The runtime registers a distinct Heredity evidence protocol. Anatomy evidence cannot authorize Heredity. Served snapshots, versions, source bindings and independent reviewer agreement are required. Short written answers use criterion-based grading and preserve requested method credit; an outage must leave grading pending rather than finalize an unsupported zero.

Rollback commands:

- Course: `SOPLAT_PROD_WRITE=1 SOPLAT_PROD_EXPOSE=1 PYTHONPATH=. .venv/bin/python -m scripts.release_heredity_course --prod --apply --rollback`
- One paper: `SOPLAT_PROD_WRITE=1 SOPLAT_PROD_EXPOSE=1 PYTHONPATH=. .venv/bin/python -m scripts.release_heredity_exams --prod --apply --rollback --test-id heredity-2027-regional-evidence-1` (use `-2` for Paper 2).
- Runtime: route traffic back to `soplat-web-00214-vmz` using `gcloud run services update-traffic` with the project and region from `CLAUDE.md`.

No human SME approval or empirical difficulty calibration is claimed. These two papers are Regional practice; they do not provide complete advanced-level exam preparation.

Teacher verification selected all 76 missed questions across pages and built a 76-question, 87-point private assignment. The target student opened it with 0/76 answered and a running strict 50-minute timer. Historical paper retirement preserved snapshots, attempts, responses and scores, including B086 attempt94 at110/375. See `output/academic-expansion-2026-11-29/heredity/` for production release, grading, verification and cleanup evidence.
