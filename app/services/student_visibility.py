"""Phase 0 — the single rule deciding what a student may be served and scored on.

Four independent paths used to publish or serve unreviewed content: the catalog builder,
the mock-exam sampler (which deliberately drew `draft` items), the past-test importer, and
lesson generation's publish flag. Fixing any one of them closed nothing, so the rule lives
here and every path calls it.

The rule is deliberately narrow: an item is student-scoreable only once a human has taken
responsibility for it. Everything else may still be *shown* — labelled as unreviewed
practice — but it may not be presented as verified, and new exposure to it is refused.
"""
from __future__ import annotations

from sqlalchemy import select, tuple_
from sqlalchemy.orm import Session

from app.services import lesson_blocks
from app.models.entities import (
    Course, Exam, ExamItem, Lesson, LessonVersion, Question, QuestionStatus,
    ReviewDecision, User,
)

# Statuses that mean a human accepted the item. Anything below this is machine output.
STUDENT_READY_ITEM_STATUSES = {
    QuestionStatus.PUBLISHED.value,
    QuestionStatus.CALIBRATED.value,
}

# How an exam's exposure has been decided. No exam may sit in an implicit state.
DISPOSITION_REVIEWED = "reviewed"            # every item human-reviewed; fully serveable
DISPOSITION_UNREVIEWED_PRACTICE = "unreviewed_practice"  # historical; labelled, no new starts
DISPOSITION_WITHDRAWN = "withdrawn"          # not serveable at all
DISPOSITION_PENDING = "pending_disposition"  # default; treated as unsafe until decided
# Machine-gated but not human-read: every item cleared the deterministic validator, an
# independent blind solver, an independent verifier, and grounding in approved claims — and no
# subject expert has read it. Serveable and scoreable, but never presented as verified: the
# reader shows an explicit AI-generated banner and a report path.
#
# This is deliberately *not* `unreviewed_practice`. That covers historical content of unknown
# provenance, which is why it refuses new attempts. Collapsing the two would either strand this
# content or quietly re-open that one, and the distinction is what makes serving it honest.
DISPOSITION_MACHINE_PRACTICE = "machine_practice"
# A past test transcribed from a real paper. Not written here and not expert-reviewed, so it is
# never presented as verified — but every item in it is answerable and keyed, which is the bar
# for being scoreable at all. Held apart from `machine_practice` because the assurance is
# different in kind: that one cleared a solver and a verifier, this one is a faithful
# transcription whose questions someone else wrote.
DISPOSITION_IMPORTED_PRACTICE = "imported_practice"
DISPOSITION_SOURCE_PAPER_PRACTICE = "source_paper_practice"
DISPOSITIONS = {
    DISPOSITION_REVIEWED, DISPOSITION_UNREVIEWED_PRACTICE, DISPOSITION_MACHINE_PRACTICE,
    DISPOSITION_IMPORTED_PRACTICE, DISPOSITION_SOURCE_PAPER_PRACTICE, DISPOSITION_WITHDRAWN, DISPOSITION_PENDING,
}


class StudentVisibilityError(ValueError):
    """Raised when a path tries to make unreviewed content student-scoreable."""


def item_is_student_ready(question: Question) -> bool:
    return question.status in STUDENT_READY_ITEM_STATUSES


def unreviewed_item_ids(db: Session, question_ids: list[int]) -> list[int]:
    """Which of these items no human has accepted."""
    if not question_ids:
        return []
    rows = db.scalars(select(Question).where(Question.id.in_(question_ids))).all()
    found = {q.id for q in rows}
    missing = [qid for qid in question_ids if qid not in found]
    return sorted([q.id for q in rows if not item_is_student_ready(q)] + missing)


def assert_publishable(db: Session, question_ids: list[int], *, what: str = "exam") -> None:
    """Gate for every path that creates student-scoreable content."""
    unreviewed = unreviewed_item_ids(db, question_ids)
    if unreviewed:
        raise StudentVisibilityError(
            f"cannot publish {what}: {len(unreviewed)} item(s) have not been reviewed "
            f"(first: {unreviewed[:5]}). Publish it as unreviewed practice, or send the "
            f"items through review first."
        )


def exam_disposition(exam: Exam) -> str:
    value = getattr(exam, "disposition", None) or DISPOSITION_PENDING
    return value if value in DISPOSITIONS else DISPOSITION_PENDING


def can_start_new_attempt(db: Session, exam: Exam) -> tuple[bool, str]:
    return exam_start_policy(db, exam)[1]


def exam_start_policy(db: Session, exam: Exam) -> tuple[str, tuple[bool, str]]:
    """New exposure is stricter than resumption.

    A student part-way through an attempt keeps working from immutable ExamItem snapshots —
    withdrawing content must never strand saved work. But nobody new is sent into an exam
    whose items no human has accepted.
    """
    disposition = exam_disposition(exam)
    if not exam.published:
        return disposition, (False, "This exam is not published.")
    if (exam.blueprint or {}).get("publication_mode") == "ungraded_paper_preview":
        return disposition, (False, "Open the ungraded paper preview. Scoring is unavailable while the source and answer key are reviewed.")
    if disposition == DISPOSITION_WITHDRAWN:
        return disposition, (False, "This exam has been withdrawn while its content is corrected.")
    if disposition == DISPOSITION_PENDING:
        # Undecided is not a licence: classify from actual contents. An exam of reviewed
        # items is allowed; anything containing unreviewed items falls through to the
        # unreviewed-practice branch below and is refused.
        disposition = classify_exam(db, exam)
    if ((exam.blueprint or {}).get('import_kind') == 'source_reviewed_original_academic'
            and disposition == DISPOSITION_MACHINE_PRACTICE):
        # Re-check exact review/snapshot binding for each NEW attempt. Saved attempts
        # continue from their immutable snapshots even if a source is later edited.
        disposition = classify_exam(db, exam)
        if disposition != DISPOSITION_MACHINE_PRACTICE:
            return disposition, (False, 'This exam needs another content check before a new attempt can start.')
    if disposition == DISPOSITION_IMPORTED_PRACTICE:
        return disposition, (True, "")
    if disposition == DISPOSITION_SOURCE_PAPER_PRACTICE:
        return disposition, (True, "")
    if disposition == DISPOSITION_MACHINE_PRACTICE:
        # Serveable, and the client must say what it is. `is_unreviewed_practice` stays True
        # for this, so every surface that labels unreviewed content already labels this too.
        return disposition, (True, "")
    if disposition == DISPOSITION_UNREVIEWED_PRACTICE:
        return disposition, (False, (
            "This exam is historical practice whose items have not been reviewed, so it is "
            "no longer offered for new attempts."
        ))
    return disposition, (True, "")


def is_unreviewed_practice(exam: Exam) -> bool:
    """True when the UI must label the exam rather than present it as verified."""
    return exam_disposition(exam) != DISPOSITION_REVIEWED


# Generated exams whose answer keys are COMPUTED from data by deterministic code and re-derived by an
# independent oracle in the test suite (not guessed by a model). They carry no solver/verifier/claim
# evidence, so `item_clears_every_gate` refuses them; this narrower gate serves them, labelled as
# unreviewed machine practice, and nothing else. A question qualifies only with ALL of: a computed-key
# import kind, `original`, a recorded data source and spec hash, and a key the scorer can grade.
COMPUTED_KEY_IMPORT_KINDS = {"generated_original_station", "generated_original_hydrology", "generated_original_coaster", "generated_original_meteorology"}


def item_has_computed_key(question: Question) -> bool:
    from app.services.scoring import is_gradeable
    provenance = question.generation_provenance or {}
    return bool(
        provenance.get("import_kind") in COMPUTED_KEY_IMPORT_KINDS
        and provenance.get("original") is True
        and provenance.get("answer_computed_from")
        and provenance.get("spec_sha256")
        and is_gradeable(question.question_type, question.answer_spec or {})
    )


def classify_exam(db: Session, exam: Exam) -> str:
    """The disposition an exam earns from what it will actually serve.

    `start_exam` serves ExamItem snapshots, not `exam.question_ids`, so the classifier judges
    the ExamItem rows — including the exact `question_version` recorded — and fails closed on
    any divergence between the two. Judging the id list alone would let reviewed current
    questions authorise older or extra unreviewed snapshots.
    """
    if (exam.blueprint or {}).get("target_student_id"):
        from app.services.targeted_assignments import inherited_disposition
        return inherited_disposition(db, exam)
    declared = list(exam.question_ids or [])
    items = db.scalars(select(ExamItem).where(ExamItem.exam_id == exam.id)
                       .order_by(ExamItem.position)).all()
    if not declared and not items:
        return DISPOSITION_WITHDRAWN
    if not items:
        # nothing snapshotted to serve yet: judge the declared list, fail closed if unreviewed
        return (DISPOSITION_REVIEWED if not unreviewed_item_ids(db, declared)
                else DISPOSITION_UNREVIEWED_PRACTICE)

    served_ids = [i.question_id for i in items]
    if declared and sorted(served_ids) != sorted(declared):
        return DISPOSITION_UNREVIEWED_PRACTICE      # drift: fail closed
    if len(set(served_ids)) != len(served_ids):
        return DISPOSITION_UNREVIEWED_PRACTICE      # duplicates: fail closed

    questions = {q.id: q for q in db.scalars(
        select(Question).where(Question.id.in_(served_ids))
    ).all()} if served_ids else {}
    if (exam.blueprint or {}).get("publication_mode") == DISPOSITION_SOURCE_PAPER_PRACTICE:
        from app.services.source_paper_practice import release_passes
        return (DISPOSITION_SOURCE_PAPER_PRACTICE if release_passes(db, exam, items, questions)
                else DISPOSITION_UNREVIEWED_PRACTICE)
    machine_only = False
    for item in items:
        question = questions.get(item.question_id)
        if question is None:
            return DISPOSITION_UNREVIEWED_PRACTICE
        if not item_is_student_ready(question):
            # Not human-accepted. It may still be servable as labelled machine practice, but
            # only if it cleared every machine gate — the class is earned by measurement here,
            # never by setting a field. One item short of the gates and the whole exam falls
            # back to `unreviewed_practice`, which refuses new attempts.
            from scripts.build_launch_exams import item_clears_every_gate
            from app.services.academic_assessment_evidence import item_has_source_reviewed_key
            if not (item_clears_every_gate(question) or item_has_computed_key(question)
                    or item_has_source_reviewed_key(question, item, expected_event_id=exam.event_id)):
                return DISPOSITION_UNREVIEWED_PRACTICE
            machine_only = True
            continue
        # human acceptance applies to a specific version; a newer draft edit must not ride
        # in on an older approval, nor an old snapshot on a newer approval
        recorded = getattr(item, "question_version", None)
        if recorded is not None and recorded != question.version:
            return DISPOSITION_UNREVIEWED_PRACTICE
    return DISPOSITION_MACHINE_PRACTICE if machine_only else DISPOSITION_REVIEWED


# --------------------------------------------------------------- lessons

# Phase 0 centralised this question for exams and left lessons with the answer scattered across
# the API layer. That scattering is how three defects reached production in one session: a
# `student_preview` bypass that skipped the review check entirely (live: 16 lessons exposed),
# a video endpoint gated on `lesson.status` alone, and a tutor gated on
# `LessonVersion.review_status` — a different mechanism from the ReviewDecision rows used here.
# The three agreed only by coincidence of the current data. One definition, used by every path.
def automated_review_rejected(db: Session, lesson: Lesson, version: LessonVersion) -> bool:
    """Did the automated reviewer reject *this version* of this lesson?

    Scoped to the version so a repaired lesson is not held down by a verdict about the text it
    replaced — the same rule the `unreviewed_practice` grandfather learned the hard way.
    """
    return db.scalar(select(ReviewDecision).where(
        ReviewDecision.entity_type == "lesson",
        ReviewDecision.entity_id == lesson.id,
        ReviewDecision.entity_version == version.version,
        ReviewDecision.stage == "automated",
        ReviewDecision.decision == "reject",
    )) is not None


def lesson_is_student_visible(
    db: Session,
    user: User,
    lesson: Lesson,
    version: LessonVersion | None = None,
    *, review_decisions=None,
) -> bool:
    if user.role in {"admin", "editor", "sme", "calibrator"}:
        return True
    version = version or db.scalar(select(LessonVersion).where(
        LessonVersion.lesson_id == lesson.id,
        LessonVersion.version == lesson.current_version,
    ))
    if version is None:
        return False
    # A lesson holding a checkpoint nobody can answer correctly cannot be finished, so serving
    # it promises work that cannot be completed. Refusing here — rather than dropping the
    # checkpoint from the completion rule, which was the first attempt — keeps completion
    # meaning "the student did what the lesson asks" instead of "the student did the parts
    # that happened to be answerable". This runs ahead of the grandfather: that exemption is
    # about review having happened, not about the content being coherent.
    if lesson_blocks.ungradeable_checkpoints(version.content or []):
        return False
    # An automated review may *withhold* but never *grant*. Rejecting is a safety action and
    # the evidence for it is concrete — a named factual error a reviewer can check — so it
    # takes effect immediately. Approving is a claim of authority about what students are
    # taught, and that still requires editor and SME below. The asymmetry is the point: a
    # machine that finds "the basal ganglia are placed in the cerebral cortex" should be able
    # to pull the lesson without being able to bless the next one.
    if (automated_review_rejected(db, lesson, version) if review_decisions is None else
            any(stage == 'automated' and decision == 'reject' for stage, decision in review_decisions)):
        return False
    # Visibility was previously granted to every lesson on a pre-2027 event, so review
    # evidence was never consulted for most of the catalog. Legacy content is now
    # grandfathered by an explicit per-lesson decision instead of by season: a lesson marked
    # `unreviewed_practice` stays readable and is reported as unreviewed, while anything
    # undecided is hidden until a human decides. New lessons therefore fail closed.
    if getattr(lesson, "disposition", None) == DISPOSITION_UNREVIEWED_PRACTICE:
        # The grandfather covers the content it was granted for, not whatever the lesson later
        # becomes. Eight pilot lessons carried theirs through a split that cut them to
        # "Part 1 of N" and left model-written blocks behind, so students were served rewritten
        # content under an exemption nobody granted for it. Rows predating this column keep
        # their exemption: those decisions were made about the content as it then stood, and
        # withdrawing them would hide legitimate content with nobody deciding to.
        granted_for = getattr(lesson, "disposition_version", None)
        if granted_for is None or granted_for == lesson.current_version:
            return True
    # `student_preview` used to return True here, bypassing the review-evidence check below
    # entirely — so putting a course into preview made every unreviewed lesson on it readable.
    # That is the Phase 0 invariant inverted, and it fired: moving the pilot into preview to
    # correct an unrelated inconsistency exposed 24 unreviewed lessons, carrying 30 checkpoints
    # an independent verifier disputes and 13 blocks that read from figures the lesson never
    # shows. Grandfathered content is already handled explicitly above by the
    # `unreviewed_practice` disposition, so preview needs no exemption of its own: it governs
    # when a finished course becomes visible, not whether review happened.
    decisions = review_decisions if review_decisions is not None else db.execute(select(
        ReviewDecision.stage, ReviewDecision.decision,
    ).where(
        ReviewDecision.entity_type == "lesson",
        ReviewDecision.entity_id == lesson.id,
        ReviewDecision.entity_version == version.version,
    )).all()
    approved_stages = {
        stage for stage, decision in decisions if decision == "approved"
    }
    return {"editor", "sme"}.issubset(approved_stages)


def current_lesson_versions(db: Session, lessons):
    pairs = [(lesson.id, lesson.current_version) for lesson in lessons]
    return {v.lesson_id: v for v in db.scalars(select(LessonVersion).where(
        tuple_(LessonVersion.lesson_id, LessonVersion.version).in_(pairs)))} if pairs else {}


def visible_lessons(db: Session, user: User, lessons, versions=None):
    """The same version-specific gates, batched without weakening the rejection gate."""
    lessons = list(lessons)
    if user.role in {"admin", "editor", "sme", "calibrator"} or not lessons:
        return lessons
    versions = current_lesson_versions(db, lessons) if versions is None else versions
    pairs = [(l.id, versions[l.id].version) for l in lessons if l.id in versions]
    from collections import defaultdict
    decisions = defaultdict(list)
    if pairs:
        for row in db.execute(select(ReviewDecision.entity_id, ReviewDecision.entity_version,
                ReviewDecision.stage, ReviewDecision.decision).where(
                    ReviewDecision.entity_type == 'lesson',
                    tuple_(ReviewDecision.entity_id, ReviewDecision.entity_version).in_(pairs))):
            decisions[(row.entity_id, row.entity_version)].append((row.stage, row.decision))
    return [l for l in lessons if l.id in versions and lesson_is_student_visible(
        db, user, l, versions[l.id], review_decisions=decisions[(l.id, versions[l.id].version)])]
