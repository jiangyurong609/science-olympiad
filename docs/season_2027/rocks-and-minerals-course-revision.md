# Rocks and Minerals course revision — 2026-11-29

This describes the earlier expansion. The live required path has since been condensed to 16 lessons; see [the condensed-course release](rocks-and-minerals-condensed-course.md).

The course needed a stronger connection between studying a fact and answering an unfamiliar question. Its existing breadth was useful: 64 published lessons included the mineral families, listed rock types, properties, processes and 23 specimen-photo lessons. However, the map separated theory from those specimens across 19 units. All scored lesson checkpoints were multiple choice. Finishing them did not demonstrate the written explanations, evidence selection or pacing required in a full paper.

The score gap between familiar practice and B086 supports investigating transfer and completion. It does not, by itself, establish that the mocks have tournament-equivalent difficulty or that instruction alone caused the gap. Historical papers also contain material outside the current Division B scope.

## Revised path

| Unit | Learning task | New application work |
| --- | --- | --- |
| Observe, measure and identify | Use properties, scratch references and the listed habits | Defend an identification; describe shape without guessing identity |
| Non-silicate minerals | Study each family alongside its specimen photos | Apply the identification routine to different families |
| Silicates, quartz and gem materials | Connect chemistry and structure to look-alike comparisons | Distinguish varieties, groups and gem materials |
| Mineral chemistry and formation | Explain origin and useful properties | Polymorphs, diagnostic evidence and non-unique formation settings |
| Igneous rocks | Separate texture, composition and setting | Two-stage histories and original mass-balance data |
| Sedimentary rocks | Combine grains, structures and context | Interpret an original section, with limits on the inference |
| Metamorphic rocks | Combine protolith, fabric, assemblage and field context | Explain why a missing index mineral does not establish lower grade |
| Rock cycle and useful materials | Explain processes and material selection | Trace state/process changes and justify a use |
| Competition | Apply the current rules and actual paper directions | Budget time and distinguish blank marks from attempted-point performance |

All 64 prior lessons remain available; the previously unlinked event briefing now appears in the map. Eight new application lessons have new IDs, so students who completed the earlier course see new work. The map has nine units and 72 lessons. Existing specimen-photo lessons are placed beside the corresponding science instead of in a second sequence of photo-only units.

Each application lesson includes instruction, a worked example, a four-minute paper-and-pencil written task, a model with four self-check criteria, and scored knowledge checks. There are 17 new scored checks and two original diagrams. Written exercises are deliberately labeled self-checks: their answers and self-scores are not stored or automatically graded. Teachers should use a submitted exam or assignment when they need recorded written-performance evidence.

The historical station lesson now distinguishes its example schedule from current requirements. Under the 2027 rules, rotation is used where possible, station times are announced, and participants may not return to stations during rotation but may edit earlier responses while at other stations. Written acid observations may be interpreted; HCl and taste tests are not performed.

## Validation and preservation

New keys were solved independently, and complete lessons and diagrams received retained machine critiques. Scientific, stimulus and rubric findings were repaired; earlier critiques remain in the review history. The training diagrams and question stems were checked against the revised exam bank for exact reuse. Numerical keys were also re-derived independently.

An isolated student account exercised all 17 new scored checks and saved completion of all eight lessons. Browser checks covered the course map, navigation, a rendered figure and checkpoint feedback. A separate preservation test verifies that a completed learner continues to receive the exact lesson version previously studied. Local rollback and re-release were exercised without deleting progress or immutable content.

The retained foliated-metamorphic photo lesson also received a corrected immutable version. Invented “grade 1–4” labels were removed; sheen, cleavage, schistosity, banding, composition and context now support the comparisons. The lesson explains that garnet schist and mica schist overlap, distinguishes shale bedding from metamorphic cleavage, and keeps teaching galleries labeled. Its five revised checks passed independent solutions and an isolated student grading check. Its release, rollback and re-release retained all prior versions.

The course completion meter and unit counters now count saved lesson completion, with shared lesson links counted once. They do not substitute a skill-mastery estimate for completion or label a finished lesson “Not started” because it lacks concept-level mastery evidence.

The release records mutable metadata changes in an audit log. It does not update prior lesson-version content, student progress, exam snapshots, attempts, responses, user roles or human review decisions. Course and application lessons remain labeled unreviewed practice; no human subject-expert certification or empirical difficulty equivalence is asserted.

For a student who finished the old course, begin with **Identify an unknown and defend the tests** and **Plan a timed paper and diagnose your result**. Then choose the application lesson matching the student's missed evidence or process. After revision, use an unfamiliar, unassisted timed paper and inspect both lost attempted marks and blank marks.

Evidence: `data/review/rm-course-bridge-2026-11-29/` retains the course specification, blind solutions and critique history. `output/rm-course-revamp-2026-11-29/` retains the audit, local grading, rollback, deployment and production-preservation results.

Rollback: `SOPLAT_PROD_WRITE=1 SOPLAT_PROD_EXPOSE=1 .venv/bin/python -m scripts.release_rm_course_bridge --prod --rollback --apply`. Rollback restores the prior structure and version pointers while retaining new rows and any student work. App rollback is Cloud Run revision `soplat-web-00200-sqv`.

The photo-lesson correction has a separate rollback: `SOPLAT_PROD_WRITE=1 SOPLAT_PROD_EXPOSE=1 .venv/bin/python -m scripts.release_rm_foliation_followup --rollback --apply`. Restore the course before rolling the app back to a revision that lacks the new diagrams.

Primary scope reference: [Science Olympiad Rocks and Minerals](https://www.soinc.org/rocks-and-minerals-b), with the retained 2027 Division B manual extract in `manual_scope/rocks-and-minerals.md`. The current manual takes precedence over resource pages and older tests.
