# Public landing and course-entry redesign

Live revision: `soplat-web-00209-4p9`. Landing CSS/JS version 1; existing application scripts and authentication handlers retained.

The public homepage now introduces courses, timed exams and review before asking visitors to log in. A working independent freshwater calculation demonstrates the learning experience. Three featured events link to public previews; eleven additional 2027 academic events have concise entry pages on their existing course URLs. Teacher information explains question-level feedback and private assignments without displaying real student records or invented testimonials.

Existing registration, Google sign-in, under-13 guardian fields, password recovery, and role-based destinations remain in place. Staff access is explicitly described as administrator-enabled. Review assurance is described accurately; the page does not claim all content is expert-approved. Lab preparation is explicitly distinguished from hands-on work.

BrowserSkill verified desktop and 390px mobile layouts, a functioning sample question, Anatomy and Meteorology previews, existing synthetic-student login into the selected course, saved completion history, and logout back to the public homepage. No horizontal overflow was observed. Source hashes for both new assets match the live service; 995 backend and 61 frontend tests passed.

Evidence: `output/academic-expansion-2026-11-29/landing/`.

Rollback: `gcloud run services update-traffic soplat-web --project video-agent-493605 --region us-central1 --to-revisions soplat-web-00208-8lc=100`. If rolling back the preview tag too, point `landingcheck` at the same revision. This redesign makes no production database writes.

Content work remains separate: all 11 subject audits are retained, and curriculum/assessment replacements must still pass their subject-specific scientific, scope, rendering, grading and release checks. Public previews are not certification of those existing courses.
