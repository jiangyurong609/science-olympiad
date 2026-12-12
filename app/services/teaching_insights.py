"""Staff-only evidence drilldowns. Never infer mastery from completion or pending grades."""
from collections import Counter, defaultdict
from datetime import timezone
from sqlalchemy import select, tuple_, case, func
from app.models.entities import (Attempt, Concept, ContentChallenge, Exam, ExamItem, Lesson,
                                LessonProgress, LessonVersion, Question, Response, User)
from app.services.scoring import is_gradeable


def iso(value):
    return value.replace(tzinfo=value.tzinfo or timezone.utc).isoformat() if value else None


def summary(rows):
    graded = [r for r in rows if r['state'] in {'correct', 'partial', 'incorrect', 'unanswered'}]
    maximum = sum(r['possible'] for r in graded)
    times = [r['seconds'] for r in rows if r['seconds'] is not None]
    return dict(observations=len(rows), graded=len(graded), pending=sum(r['state'] == 'pending' for r in rows),
                excluded=sum(r['state'] == 'excluded' for r in rows),
                earned=round(sum(r['earned'] for r in graded), 2), possible=round(maximum, 2),
                score_pct=round(100 * sum(r['earned'] for r in graded) / maximum, 1) if maximum else None,
                correct=sum(r['state'] == 'correct' for r in graded),
                partial=sum(r['state'] == 'partial' for r in graded),
                incorrect=sum(r['state'] == 'incorrect' for r in graded),
                unanswered=sum(r['state'] == 'unanswered' for r in graded),
                avg_seconds=round(sum(times) / len(times), 1) if times else None)


def guidance(rows):
    stats = summary(rows)
    if not stats['graded']:
        return 'No graded evidence yet. Ask the student to complete a short diagnostic before choosing a learning priority.'
    notes = []
    if stats['unanswered']:
        notes.append(f"{stats['unanswered']} unanswered item(s): practise pacing and return to skipped questions before submitting.")
    if stats['partial']:
        notes.append(f"{stats['partial']} partial-credit item(s): compare the response with each rubric requirement; practise supplying the missing evidence, units or reasoning.")
    if stats['incorrect']:
        notes.append(f"{stats['incorrect']} incorrect item(s): use the answer and explanation below to identify the first reasoning step that differs; then explain the correction without looking at the key.")
    if not notes:
        notes.append('Correct on the observed items. Check transfer with an unfamiliar example before treating this as secure mastery.')
    if stats['graded'] < 3:
        notes.append('Small sample: this is an observation, not a reliable mastery estimate.')
    return ' '.join(notes)


def response_state(answer, correct, earned, diagnostic, has_snapshot, figure_missing, question_type, spec):
    if diagnostic.get('grading_pending'):
        return 'pending'
    if (correct is None or not has_snapshot or figure_missing or spec.get('scored') is False
            or not is_gradeable(question_type, spec)):
        return 'excluded'
    if correct:
        return 'correct'
    if not any(v is not None and v != '' for v in (answer or {}).values()):
        return 'unanswered'
    return 'partial' if earned > 0 else 'incorrect'


def recorded_topics(db, event_id):
    # A provenance tag belongs to its exact Question.version. Never apply a later
    # rewrite's metadata to an older submitted snapshot.
    from app.services import academic_coaching as fw
    from app.models.entities import Event
    event=db.get(Event,event_id)
    labels=fw.labels_for(event.slug) if event else {}
    provenance=Question.generation_provenance
    subtopic=case((
        provenance['teaching_topic_annotation']['question_version'].as_integer()==Question.version,
        func.coalesce(provenance['coaching_subtopic'].as_string(),provenance['subtopic'].as_string())),
        else_=provenance['subtopic'].as_string())
    return {(qid, version): fw.topic(tag)
            for qid, version, tag in db.execute(select(
                Question.id, Question.version, subtopic
            ).where(Question.event_id == event_id,subtopic.in_(list(labels))))}


def evidence_topic(concept, recorded, *presentation):
    from app.services import academic_coaching as fw
    value = recorded or concept or next((p for p in presentation if p), None) or 'Topic not recorded'
    return fw.topic(value)


def historical_exclusion(season_fit,hidden_reason,import_audit=None):
    if import_audit in {'freshwater-2026-11-29', 'anatomy-2026-11-30'}:
        return 'Incomplete historical import: retained for reviewing past work, but excluded from current-topic accuracy and readiness until corrected.'
    if season_fit=='other_season_format_only' or str(hidden_reason or '').startswith('off-topic for 2027'):
        return 'Prior-season practice is retained in history but excluded from current-topic accuracy and readiness.'
    return None


def excluded_topic(reason):
    return 'Historical import (requires correction)' if reason.startswith('Incomplete historical import') else 'Prior-season practice (outside current scope)'


def exam_summary_evidence(db, event_id, student_id):
    """No question prose, figures, reference answers or signed URLs on an overview."""
    snapshot = ExamItem.snapshot
    presentation = snapshot['presentation']
    stmt = (select(
        Attempt.id.label('attempt_id'), User.id.label('student_id'), ExamItem.question_id,
        ExamItem.question_version, Response.answer, Response.is_correct, Response.points_awarded,
        Response.diagnostic, Response.time_spent_seconds,
        snapshot.is_not(None).label('has_snapshot'), snapshot['answer_spec'].as_json().label('spec'),
        snapshot['question_type'].as_string().label('question_type'),
        snapshot['figure_missing'].as_json().label('figure_missing'),
        snapshot['concept_id'].as_json().label('concept_id'),
        presentation['topic'].as_string().label('topic'), presentation['section'].as_string().label('section'),
        presentation['section_title'].as_string().label('section_title'),
        Exam.blueprint['season_fit'].as_string().label('season_fit'),
        Exam.blueprint['hidden_reason'].as_string().label('hidden_reason'),
        Exam.blueprint['historical_import_audit'].as_string().label('import_audit'),
        presentation['station_title'].as_string().label('station_title'))
        .join(Response, Response.attempt_id == Attempt.id)
        .join(ExamItem, (ExamItem.exam_id == Attempt.exam_id) & (ExamItem.question_id == Response.question_id))
        .join(User, User.id == Attempt.user_id).join(Exam, Exam.id == Attempt.exam_id)
        .where(Exam.event_id == event_id, Attempt.user_id == student_id,
               User.role == 'student', User.is_active.is_(True), Attempt.submitted_at.is_not(None))
        .order_by(Attempt.submitted_at, Attempt.id, ExamItem.position))
    concepts = dict(db.execute(select(Concept.id, Concept.name).where(Concept.event_id == event_id)).all())
    tagged = recorded_topics(db, event_id)
    latest = {}
    for row in db.execute(stmt):
        spec = row.spec or {}
        earned = float(row.points_awarded or 0)
        state = response_state(row.answer, row.is_correct, earned, row.diagnostic or {}, row.has_snapshot,
                               row.figure_missing, row.question_type or '', spec)
        exclusion=historical_exclusion(row.season_fit,row.hidden_reason,row.import_audit)
        if exclusion:state='excluded'
        latest[(row.student_id, row.question_id, row.question_version)] = dict(
            state=state, earned=earned, possible=float(spec.get('points', 1)),
            exclusion=exclusion,
            seconds=row.time_spent_seconds if row.time_spent_seconds and row.time_spent_seconds > 0 else None,
            topic=excluded_topic(exclusion) if exclusion and not row.import_audit else evidence_topic(concepts.get(row.concept_id), tagged.get((row.question_id,row.question_version)),
                                 row.topic,row.section,row.section_title,row.station_title))
    return list(latest.values())


def latest_question_evidence(rows):
    """One latest observation per learner and exact question edition for mastery."""
    latest = {}
    for row in sorted(rows, key=lambda r: (r.get('submitted_at') or '', r['attempt_id'])):
        latest[(row['student_id'], row['question_id'], row['version'])] = row
    return list(latest.values())


def exam_evidence(db, event_id, *, student_id=None, exam_id=None, per_exam=False):
    zero_based_exams = set(db.scalars(select(ExamItem.exam_id).join(Exam).where(
        Exam.event_id == event_id, ExamItem.position == 0)))
    stmt = (select(Attempt, Response, ExamItem, User, Exam)
            .join(Response, Response.attempt_id == Attempt.id)
            .join(ExamItem, (ExamItem.exam_id == Attempt.exam_id) & (ExamItem.question_id == Response.question_id))
            .join(User, User.id == Attempt.user_id).join(Exam, Exam.id == Attempt.exam_id)
            .where(Exam.event_id == event_id, User.role == 'student', User.is_active.is_(True),
                   Attempt.submitted_at.is_not(None))
            .order_by(Attempt.submitted_at, Attempt.id, ExamItem.position))
    if student_id is not None:
        stmt = stmt.where(Attempt.user_id == student_id)
    if exam_id is not None:
        stmt = stmt.where(Attempt.exam_id == exam_id)
    concepts = {c.id: c.name for c in db.scalars(select(Concept).where(Concept.event_id == event_id))}
    tagged = recorded_topics(db, event_id)
    # Exam review preserves each paper's latest attempt. Mastery still uses the latest
    # observation across papers, including targeted retries of the same saved question.
    latest = {}
    for attempt, response, item, user, exam in db.execute(stmt):
        snap = item.snapshot or {}
        spec = snap.get('answer_spec') or {}
        diagnostic = response.diagnostic or {}
        possible = float(spec.get('points', 1))
        earned = float(response.points_awarded or 0)
        state = response_state(response.answer, response.is_correct, earned, diagnostic, bool(snap), snap.get('figure_missing'), snap.get('question_type', ''), spec)
        exclusion=historical_exclusion((exam.blueprint or {}).get('season_fit'),(exam.blueprint or {}).get('hidden_reason'),(exam.blueprint or {}).get('historical_import_audit'))
        if exclusion:
            state='excluded';diagnostic={**diagnostic,'insight_exclusion':exclusion}
        presentation = snap.get('presentation') or {}
        topic = evidence_topic(concepts.get(snap.get('concept_id')),tagged.get((item.question_id,item.question_version)),
                               presentation.get('topic'),presentation.get('section'),presentation.get('section_title'),presentation.get('station_title'))
        if exclusion and not (exam.blueprint or {}).get('historical_import_audit'):topic=excluded_topic(exclusion)
        row = dict(response_id=response.id, attempt_id=attempt.id, exam_id=exam.id, exam_title=exam.title,
                   student_id=user.id, student_name=user.full_name, question_id=item.question_id,
                   version=item.question_version,
                   position=item.position if exam.id in zero_based_exams else item.position - 1,
                   topic=topic,
                   stem=snap.get('stem', 'Original question snapshot unavailable'),
                   choices=snap.get('choices', []), assets=snap.get('assets', []), presentation=presentation,
                   answer=response.answer, answer_spec=spec, explanation=snap.get('explanation', ''),
                   diagnostic=diagnostic, state=state, exclusion=exclusion, earned=earned, possible=possible,
                   seconds=response.time_spent_seconds if response.time_spent_seconds and response.time_spent_seconds > 0 else None,
                   submitted_at=iso(attempt.submitted_at))
        key = (user.id, item.question_id, item.question_version)
        latest[(*key, exam.id) if per_exam else key] = row
    rows = list(latest.values())
    if per_exam:
        current = {(r['student_id'], r['question_id'], r['version']): r
                   for r in latest_question_evidence(rows)}
        for row in rows:
            newest = current[(row['student_id'], row['question_id'], row['version'])]
            if newest['response_id'] != row['response_id']:
                row['later_state'] = newest['state']
                row['later_attempt_id'] = newest['attempt_id']
    return rows


def topic_rows(rows,event_slug=None):
    from app.services.academic_coaching import recommendation
    grouped = defaultdict(list)
    for row in rows:
        grouped[row['topic']].append(row)
    result = []
    for topic, evidence in grouped.items():
        stats = summary(evidence)
        pct = stats['score_pct']
        label = ('unmapped' if topic == 'Topic not recorded' else
                 'insufficient evidence' if stats['graded'] < 3 else
                 'strength' if pct is not None and pct >= 80 else
                 'priority' if pct is not None and pct < 60 else 'developing')
        result.append(dict(topic=topic, **stats, assessment=label, lesson=recommendation(topic,event_slug), guidance=('Topic tags were not recorded. These answers count toward totals but cannot identify a topic strength or weakness.' if label == 'unmapped' else guidance(evidence))))
    return sorted(result, key=lambda r: (r['score_pct'] is None, r['score_pct'] or 0, r['topic']))


def resolve_assets(assets, signed=None):
    from app.services import media_storage
    signed = signed if signed is not None else media_storage.playback_urls([
        a.get('storage_key') for a in assets if isinstance(a, dict) and not a.get('url')])
    return [{**a, 'url': a.get('url') or signed.get(a.get('storage_key'), '')}
            for a in assets if isinstance(a, dict)]


def question_rows(rows):
    grouped = defaultdict(list)
    for row in rows:
        grouped[(row['exam_id'], row['question_id'], row['version'])].append(row)
    from app.services import media_storage
    signed = media_storage.playback_urls([a.get('storage_key') for row in rows for a in row['assets']
                                          if isinstance(a, dict) and not a.get('url')])
    result = []
    for evidence in grouped.values():
        first = evidence[0]
        patterns = Counter()
        wrong_answers = Counter()
        for row in evidence:
            if row['state'] in {'incorrect', 'partial'}:
                answer = row['answer'] or {}
                chosen = answer.get('selected_index')
                choices = row['choices'] or []
                label = choices[chosen] if isinstance(chosen, int) and 0 <= chosen < len(choices) else answer.get('text') or str(answer)
                wrong_answers[str(label)] += 1
                error = (row['diagnostic'] or {}).get('error_type')
                if error:
                    patterns[str(error)] += 1
        result.append({**first, 'assets': resolve_assets(first['assets'], signed), 'stats': summary(evidence), 'guidance': guidance(evidence),
                       'patterns': dict(patterns), 'wrong_answers': [{'answer': a, 'count': n} for a,n in wrong_answers.most_common(5)], 'responses': evidence})
    return sorted(result, key=lambda r: r['position'])


def course_details(db, lessons, student_id=None):
    """Fetch just the current and studied versions in two queries for any course count."""
    lessons = list(lessons)
    if not lessons:
        return []
    ids = [lesson.id for lesson in lessons]
    stmt = select(LessonProgress, User).join(User, User.id == LessonProgress.user_id).where(
        LessonProgress.lesson_id.in_(ids), User.role == 'student', User.is_active.is_(True))
    if student_id is not None:
        stmt = stmt.where(User.id == student_id)
    progress_by_lesson = defaultdict(list)
    pairs = {(lesson.id, lesson.current_version) for lesson in lessons}
    for progress, user in db.execute(stmt):
        progress_by_lesson[progress.lesson_id].append((progress, user))
        pairs.add((progress.lesson_id, progress.lesson_version))
    versions_by_lesson = defaultdict(dict)
    for version in db.execute(select(LessonVersion.lesson_id, LessonVersion.version, LessonVersion.content)
                              .where(tuple_(LessonVersion.lesson_id, LessonVersion.version).in_(pairs))):
        versions_by_lesson[version.lesson_id][version.version] = version
    return [_course_detail(lesson, progress_by_lesson[lesson.id], versions_by_lesson[lesson.id])
            for lesson in lessons]


def course_detail(db, lesson, student_id=None):
    return course_details(db, [lesson], student_id)[0]


def _course_detail(lesson, progress_rows, versions):
    learners, grouped = [], defaultdict(list)
    from app.services.lesson_blocks import block_id, checkpoint_answer_index
    for progress, user in progress_rows:
        learners.append(dict(student_id=user.id, student_name=user.full_name, status=progress.status,
                             version=progress.lesson_version, last_active=iso(progress.last_viewed_at),
                             completed_at=iso(progress.completed_at), seconds=None))
        version = versions.get(progress.lesson_version)
        if not version:
            continue
        blocks = {block_id(b, i): b for i, b in enumerate(version.content or []) if b.get('type') == 'checkpoint'}
        for cid, value in (progress.checkpoint_results or {}).items():
            block = blocks.get(cid, {})
            choices = block.get('choices', [])
            selected = value.get('selected_index')
            answer_index = checkpoint_answer_index(block)
            grouped[(progress.lesson_version, cid)].append(dict(
                student_id=user.id, student_name=user.full_name, correct=value.get('correct'),
                attempts=value.get('attempts', 0), exhausted=bool(value.get('exhausted')),
                hint_used=bool(value.get('hint_used')), selected_index=selected,
                answer=choices[selected] if isinstance(selected, int) and 0 <= selected < len(choices) else None,
                prompt=block.get('prompt') or block.get('question') or block.get('text') or cid,
                explanation=block.get('explanation', ''), choices=choices,
                correct_index=answer_index))
    # Display even untouched checkpoints from the current version.
    current = versions.get(lesson.current_version)
    if current:
        for index, block in enumerate(current.content or []):
            if block.get('type') == 'checkpoint':
                grouped.setdefault((current.version, block_id(block, index)), [])
    checkpoints = []
    for (version, cid), evidence in grouped.items():
        if evidence:
            descriptor = {k: evidence[0][k] for k in ('prompt', 'explanation', 'choices', 'correct_index')}
        else:
            block = next(b for i,b in enumerate(versions[version].content) if block_id(b,i) == cid)
            descriptor = dict(prompt=block.get('prompt') or block.get('question') or cid,
                              explanation=block.get('explanation', ''), choices=block.get('choices', []),
                              correct_index=checkpoint_answer_index(block))
        checkpoints.append(dict(id=cid, version=version, **descriptor,
            answered=len(evidence), correct=sum(bool(e['correct']) for e in evidence),
            first_try_correct=sum(bool(e['correct']) and e['attempts'] == 1 for e in evidence),
            exhausted=sum(e['exhausted'] for e in evidence), hint_used=sum(e['hint_used'] for e in evidence),
            responses=evidence))
    return dict(kind='lesson', id=lesson.id, title=lesson.title, is_reference=lesson.status!='published', learners=learners, checkpoints=checkpoints,
                time_note='Active study time was not recorded for these lessons. Checkpoint records retain the latest choice, not earlier wrong choices. Completion alone does not measure mastery.',
                guidance='Review checkpoints with repeated misses or revealed answers first. Ask students to explain why their selected option fails, then try a new example. First-try success is reported separately from success after retries.')
