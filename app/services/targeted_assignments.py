"""Reassign exact, still-eligible question snapshots; never modify their source papers."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit, unquote
from sqlalchemy import select
from app.models.entities import Attempt, ContentChallenge, Exam, ExamItem, Question, Response, StudentAssignment
from app.services import student_visibility as sv
from app.services.scoring import is_servable


def digest(snapshot):
    return hashlib.sha256(json.dumps(snapshot, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def attempt_presentation(item, items):
    """Use the assignment's numbering while retaining original immutable figures."""
    presentation = deepcopy(item.snapshot.get('presentation') or {})
    figure = presentation.get('figure_no')
    assets = item.snapshot.get('assets') or []
    identity = lambda row: {a.get('storage_key') or a.get('url') for a in row.snapshot.get('assets') or []}
    if figure and assets:
        keys = identity(item)
        presentation['cluster_positions'] = [n for n, row in enumerate(items, 1)
            if (row.snapshot.get('presentation') or {}).get('figure_no') == figure
            and identity(row) == keys]
    return presentation


def eligibility_cache(db, rows):
    exam_ids = {r['exam_id'] for r in rows}
    question_ids = {r['question_id'] for r in rows}
    return dict(
        exams={e.id:e for e in db.scalars(select(Exam).where(Exam.id.in_(exam_ids)))},
        questions={q.id:q for q in db.scalars(select(Question).where(Question.id.in_(question_ids)))},
        items={(i.exam_id,i.question_id):i for i in db.scalars(select(ExamItem).where(ExamItem.exam_id.in_(exam_ids)))},
        challenges=set(db.execute(select(ContentChallenge.question_id, ContentChallenge.question_version).where(
            ContentChallenge.question_id.in_(question_ids), ContentChallenge.status.not_in(['resolved', 'dismissed']))).all()),
        allowed={})


def eligibility(db, row, cache=None):
    if row.get('later_state') == 'correct':
        return 'Answered correctly on a later attempt. The earlier answer remains available for review.'
    if row.get('later_state') in {'pending', 'excluded'}:
        return 'Later evidence is awaiting grading or is unscored. Review that result before reassigning.'
    if row['state'] not in {'incorrect', 'partial', 'unanswered'}:
        return 'Only finalized missed or partial-credit answers can be reassigned.'
    exam = cache['exams'].get(row['exam_id']) if cache else db.get(Exam, row['exam_id'])
    if not exam or (exam.blueprint or {}).get('target_student_id'):
        return 'Choose the original exam evidence, rather than another targeted assignment.'
    if cache is not None:
        if exam.id not in cache['allowed']:
            cache['allowed'][exam.id] = sv.can_start_new_attempt(db, exam)
        allowed, reason = cache['allowed'][exam.id]
    else:
        allowed, reason = sv.can_start_new_attempt(db, exam)
    if not allowed:
        return 'Original exam is no longer available: ' + reason
    item = cache['items'].get((exam.id, row['question_id'])) if cache else db.scalar(select(ExamItem).where(ExamItem.exam_id == exam.id, ExamItem.question_id == row['question_id']))
    question = cache['questions'].get(row['question_id']) if cache else db.get(Question, row['question_id'])
    if not question or question.version != row['version']:
        return 'This question has a newer revision. Review the corrected edition before reassigning.'
    snap = item.snapshot if item else {}
    if not snap or snap.get('figure_missing') or (snap.get('answer_spec') or {}).get('scored') is False:
        return 'Original item is unscored or incomplete.'
    if not is_servable(snap.get('question_type', ''), snap.get('answer_spec') or {}, snap.get('stem', ''), snap.get('assets') or []):
        return 'The saved item lacks a usable answer key or figure.'
    for asset in snap.get('assets') or []:
        if not isinstance(asset, dict):
            return 'The saved figure descriptor needs review.'
        if asset.get('storage_key'):
            continue
        if static_figure_path(asset.get('url', '')) is None:
            return 'A figure must be retained on the platform before this question can be reassigned.'
    challenge = (row['question_id'], row['version']) in cache['challenges'] if cache else db.scalar(select(ContentChallenge.id).where(
        ContentChallenge.question_id == row['question_id'], ContentChallenge.question_version == row['version'],
        ContentChallenge.status.not_in(['resolved', 'dismissed'])))
    if challenge:
        return 'A content report on this question version needs review.'
    return None


def inherited_disposition(db, exam):
    """Classifier path: exact manifests earn the original assurance, with no approval uplift."""
    bp = exam.blueprint or {}
    sources = bp.get('targeted_sources') or []
    items = db.scalars(select(ExamItem).where(ExamItem.exam_id == exam.id).order_by(ExamItem.position)).all()
    if not sources or len(sources) != len(items) or [i.question_id for i in items] != list(exam.question_ids or []):
        return sv.DISPOSITION_UNREVIEWED_PRACTICE
    if len(set(exam.question_ids or [])) != len(items):
        return sv.DISPOSITION_UNREVIEWED_PRACTICE
    cache_rows = [dict(exam_id=source.get('exam_id'), question_id=item.question_id, version=item.question_version)
                  for source, item in zip(sources, items)]
    cache = eligibility_cache(db, cache_rows)
    classes = []
    classified = {}
    for source, item in zip(sources, items):
        original = cache['exams'].get(source.get('exam_id'))
        source_item = cache['items'].get((source.get('exam_id'), item.question_id))
        if (not original or (original.blueprint or {}).get('target_student_id') or not source_item
                or source_item.id != source.get('item_id')
                or source_item.exam_id != original.id or source_item.question_id != item.question_id
                or source_item.question_version != item.question_version
                or digest(item.snapshot) != source.get('snapshot_hash')
                or digest(source_item.snapshot) != source.get('snapshot_hash')):
            return sv.DISPOSITION_UNREVIEWED_PRACTICE
        row = dict(state='incorrect', exam_id=original.id, question_id=item.question_id, version=item.question_version)
        if eligibility(db, row, cache):
            return sv.DISPOSITION_UNREVIEWED_PRACTICE
        if original.id not in classified:
            classification = sv.exam_disposition(original)
            if classification == sv.DISPOSITION_PENDING:
                classification = sv.classify_exam(db, original)
            classified[original.id] = classification
        classes.append(classified[original.id])
    if all(c == sv.DISPOSITION_REVIEWED for c in classes):
        return sv.DISPOSITION_REVIEWED
    if all(c in {sv.DISPOSITION_REVIEWED, sv.DISPOSITION_IMPORTED_PRACTICE} for c in classes):
        return sv.DISPOSITION_IMPORTED_PRACTICE
    # A mixture retains an explicit unreviewed practice badge; never claim expert review.
    return sv.DISPOSITION_MACHINE_PRACTICE


def static_figure_path(url):
    parsed = urlsplit(str(url))
    if parsed.scheme or parsed.netloc or parsed.query or parsed.fragment or not parsed.path.startswith('/static/'):
        return None
    root = Path(__file__).resolve().parents[1] / 'static'
    path = (root / unquote(parsed.path[len('/static/'):])).resolve()
    return path if path.is_relative_to(root) and path.is_file() else None


def verify_figures(rows):
    """Check actual retained image bytes before publication. Fail closed, no external URLs."""
    from io import BytesIO
    from xml.etree import ElementTree
    from PIL import Image
    from app.services import media_storage
    seen = set()
    live = []
    for row in rows:
        for asset in row.get('assets') or []:
            key = asset.get('storage_key') or asset.get('url')
            if not key or key in seen:
                continue
            seen.add(key)
            path = static_figure_path(asset.get('url', '')) if not asset.get('storage_key') else None
            try:
                content = media_storage.download_media(asset['storage_key']) if asset.get('storage_key') else path.read_bytes() if path else b''
                if not content:
                    raise ValueError('empty image')
                from app.core.config import get_settings
                if get_settings().environment.lower() == 'production':
                    live_url = media_storage.playback_url(asset['storage_key']) if asset.get('storage_key') else 'https://science-olympiad.com' + asset['url']
                    live.append((live_url, content))
                if content.lstrip().startswith((b'<svg', b'<?xml')):
                    if ElementTree.fromstring(content).tag.rsplit('}',1)[-1] != 'svg':
                        raise ValueError('not an SVG')
                else:
                    with Image.open(BytesIO(content)) as image:
                        image.verify()
            except Exception as error:
                raise ValueError('A selected figure could not be verified. Review its source before assigning.') from error
    if live:
        import httpx
        from concurrent.futures import ThreadPoolExecutor
        def check(pair):
            url, expected = pair
            with httpx.Client(timeout=15, follow_redirects=False) as client:
                response = client.get(url)
                response.raise_for_status()
                if not response.headers.get('content-type', '').startswith('image/') or response.content != expected:
                    raise ValueError('A selected live figure differs from the retained image. Review before assigning.')
        try:
            with ThreadPoolExecutor(max_workers=min(8, len(live))) as pool:
                list(pool.map(check, live))
        except Exception as error:
            raise ValueError('A selected figure is unavailable on the live site. Review before assigning.') from error


def create(db, *, actor, student, event_id, rows, title, minutes, instructions, due_at, request_key):
    verify_figures(rows)
    exam = Exam(event_id=event_id, title=title, duration_minutes=minutes, published=True,
                release_class='targeted_practice', question_ids=[r['question_id'] for r in rows],
                published_by_user_id=actor.id,
                blueprint={'strict_timer': True, 'target_student_id': student.id, 'targeted_sources': []})
    db.add(exam)
    db.flush()
    sources = []
    for pos, row in enumerate(rows):
        original = db.scalar(select(ExamItem).where(ExamItem.exam_id == row['exam_id'], ExamItem.question_id == row['question_id']))
        db.add(ExamItem(exam_id=exam.id, question_id=original.question_id, question_version=original.question_version,
                        position=pos, snapshot=deepcopy(original.snapshot)))
        sources.append(dict(exam_id=original.exam_id, item_id=original.id, response_id=row['response_id'],
                            attempt_id=row['attempt_id'], snapshot_hash=digest(original.snapshot)))
    exam.blueprint = {**exam.blueprint, 'targeted_sources': sources}
    db.flush()
    # Leave disposition pending: every start classifies these exact snapshots against their
    # still-live sources, so a later withdrawal/report also blocks new reassignment starts.
    if not sv.can_start_new_attempt(db, exam)[0]:
        raise ValueError('The selected source questions no longer pass the exposure gate.')
    assignment = StudentAssignment(student_id=student.id, exam_id=exam.id, event_id=event_id,
        created_by_user_id=actor.id, request_key=request_key, instructions=instructions, due_at=due_at)
    db.add(assignment)
    db.flush()
    return assignment


def for_student(db, user_id):
    assignments = db.scalars(select(StudentAssignment).where(StudentAssignment.student_id == user_id)
                             .order_by(StudentAssignment.created_at.desc())).all()
    if not assignments:
        return []
    exams = {e.id: e for e in db.scalars(select(Exam).where(Exam.id.in_([a.exam_id for a in assignments])))}
    attempts = db.scalars(select(Attempt).where(Attempt.user_id == user_id, Attempt.exam_id.in_(list(exams)))
                          .order_by(Attempt.id)).all()
    last = {a.exam_id: a for a in attempts}
    result = []
    for assignment in assignments:
        exam = exams[assignment.exam_id]
        attempt = last.get(exam.id)
        result.append(dict(id=assignment.id, title=exam.title, exam_id=exam.id, event_id=exam.event_id,
                           instructions=assignment.instructions, due_at=assignment.due_at,
                           duration_minutes=exam.duration_minutes, question_count=len(exam.question_ids),
                           strict_timer=True, status=attempt.status if attempt else 'not_started',
                           submitted=bool(attempt and attempt.submitted_at),
                           startable=sv.can_start_new_attempt(db, exam)[0],
                           score=attempt.score if attempt else None, max_score=attempt.max_score if attempt else None))
    return result


def student_assignment_rows(db, user_id):
    """Individual and team assignments with current progress; only this user's work."""
    from app.models.entities import Assignment, TeamMembership
    result = [{**a, 'assignment_kind': 'individual'} for a in for_student(db, user_id)]
    team_ids = db.scalars(select(TeamMembership.team_id).where(TeamMembership.user_id == user_id)).all()
    team_rows = db.scalars(select(Assignment).where(Assignment.team_id.in_(team_ids))) if team_ids else []
    for assignment in team_rows:
        exam = db.get(Exam, assignment.exam_id)
        # A team assignment cannot widen a private paper's audience.
        if not exam or (exam.blueprint or {}).get('target_student_id') not in {None, user_id}:
            continue
        result.append(dict(id=assignment.id, title=assignment.title, exam_id=exam.id, event_id=exam.event_id,
                           instructions=assignment.instructions, due_at=assignment.due_at,
                           duration_minutes=exam.duration_minutes, question_count=len(exam.question_ids or []),
                           strict_timer=True, assignment_kind='team', startable=sv.can_start_new_attempt(db,exam)[0]))
    exam_ids = {r['exam_id'] for r in result}
    exams = {e.id:e for e in db.scalars(select(Exam).where(Exam.id.in_(exam_ids)))}
    attempts = db.scalars(select(Attempt).where(Attempt.user_id == user_id, Attempt.exam_id.in_(exam_ids))
                         .order_by(Attempt.id)).all()
    latest, submitted = {}, {}
    for attempt in attempts:
        latest[attempt.exam_id] = attempt
        if attempt.submitted_at:
            submitted[attempt.exam_id] = attempt
    for row in result:
        exam = exams[row['exam_id']]
        attempt = latest.get(exam.id)
        finished = submitted.get(exam.id)
        row.update(event_name=exam.event.name, division=exam.event.division, season=exam.event.season,
                   status=attempt.status if attempt else 'not_started', attempt_id=attempt.id if attempt else None,
                   submitted=finished is not None, result_attempt_id=finished.id if finished else None,
                   score=finished.score if finished else None, max_score=finished.max_score if finished else None,
                   deadline_at=attempt.deadline_at if attempt and not attempt.submitted_at else None,
                   seconds=attempt.time_spent_seconds if attempt and attempt.submitted_at else None,
                   retired=not exam.published,
                   blocked_reason=sv.can_start_new_attempt(db, exam)[1])
    return result
