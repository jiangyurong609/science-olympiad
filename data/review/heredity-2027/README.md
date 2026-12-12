# Final Heredity release inputs

The frozen final course is `course.json`; the frozen final papers are `exams.json` (80 questions, 92 points each). Canonical exam section drafts are in `exam-drafts/`. `assemble_heredity_exams.py` assembles them; earlier builder/refinement scripts document superseded authoring stages and must not overwrite the final content casually.

Final source/figure evidence is in `exam-review/review.json`, course evidence in `course-review/review.json`, and student-visible whole-paper evidence in `experience-review/`. Exact content hashes bind these gates. Editing a key, stem, figure or rubric requires fresh applicable reviews. Earlier author input hashes describe draft provenance, not approval of later edits.

Reviews and retained rejections are automated evidence, not human SME approval. Deterministic sequence/math derivations disclose their implementation and use only student-visible premises. Whole-paper export excludes private keys, grading data and unprinted figure notes. Public learning figures and private assessment figures use separate data.

Live IDs and reversible commands are recorded in `docs/season_2027/heredity-revision-2026-11-30.md`; production evidence is under `output/academic-expansion-2026-11-29/heredity/`.
