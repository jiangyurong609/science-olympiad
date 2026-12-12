from datetime import datetime, timezone
from copy import deepcopy
from sqlalchemy import select, func
from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.models.entities import (User, Event, Question, Exam, ExamItem, Attempt, Response,
                                Lesson, LessonVersion, LessonProgress, StudentAssignment, AuditLog)


def auth(token):
    return {'Authorization': f'Bearer {token}'}


def setup_evidence():
    with SessionLocal() as db:
        student = User(email='learner@sample.test', full_name='Learner One', role='student', is_active=True)
        other = User(email='other@sample.test', full_name='Learner Two', role='student', is_active=True)
        event = Event(slug='drilldown', name='Drilldown', division='B', season=2027)
        db.add_all([student, other, event]); db.flush()
        questions=[]
        for i in range(4):
            q = Question(event_id=event.id, status='published', question_type='single_choice',
                         stem=f'Which property explains observation {i}?', choices=['hardness','color'],
                         answer_spec={'correct_index':0, 'points':2}, version=1)
            db.add(q); questions.append(q)
        db.flush()
        exam = Exam(event_id=event.id, title='Original paper', question_ids=[q.id for q in questions],
                    published=True, disposition='reviewed', duration_minutes=50)
        db.add(exam);db.flush()
        for i,q in enumerate(questions):
            snap = {k:deepcopy(getattr(q,k)) for k in ('stem','choices','question_type','answer_spec')}
            snap.update(assets=[{'url':'/static/media/rm-optimized-2027/08f7d0f335cf66f321b34e43248d6badb9fd6264c31fe3bee17fa48ba0cf1754.svg', 'attribution':'Test fixture'}],
                        explanation='Use a scratch test, rather than color alone.',
                        presentation={'section':'Physical properties','context':'Shared observations: scratches glass.'})
            db.add(ExamItem(exam_id=exam.id,question_id=q.id,question_version=1,position=i,snapshot=snap))
        attempt=Attempt(user_id=student.id,exam_id=exam.id,status='submitted',score=3,max_score=8,
                        submitted_at=datetime.now(timezone.utc),time_spent_seconds=145)
        db.add(attempt);db.flush()
        responses=[]
        for i,q in enumerate(questions):
            response=Response(attempt_id=attempt.id,question_id=q.id,answer={} if i==3 else {'selected_index':i%2},
                is_correct=True if i==0 else None if i==2 else False,points_awarded=2 if i==0 else 1 if i==1 else 0,
                diagnostic={'grading_pending':True} if i==2 else {},time_spent_seconds=12)
            db.add(response);responses.append(response)
        lesson=Lesson(event_id=event.id,slug='course-drill',title='Property course',current_version=1)
        db.add(lesson);db.flush()
        db.add(LessonVersion(lesson_id=lesson.id,version=1,content=[
            {'id':'check','type':'checkpoint','prompt':'Which property?', 'choices':['Hardness','Color'],
             'correct_index':0,'explanation':'Test scratch resistance.'}]))
        db.add(LessonProgress(user_id=student.id,lesson_id=lesson.id,lesson_version=1,status='completed',
             checkpoint_results={'check':{'correct':True,'attempts':2,'selected_index':0,'hint_used':True}}))
        db.commit()
        return dict(event=event.id,student=student.id,other=other.id,exam=exam.id,lesson=lesson.id,
                    attempt=attempt.id,responses=[r.id for r in responses],questions=[q.id for q in questions],
                    student_token=create_access_token(str(student.id)),other_token=create_access_token(str(other.id)))


def assign(client, admin_token, ids, **updates):
    body=dict(title='Review properties',response_ids=[ids['responses'][1],ids['responses'][3]],
              duration_minutes=7,instructions='Compare evidence with the reference before the retry.',
              request_key='targeted_request_000001')
    body.update(updates)
    return client.post(f"/api/content/insights/{ids['event']}/students/{ids['student']}/assignments",
                       headers=auth(admin_token),json=body)


def test_drilldown_partial_pending_and_course_retry_evidence(client,admin_token):
    ids=setup_evidence()
    base=f"/api/content/insights/{ids['event']}"
    data=client.get(f"{base}/students/{ids['student']}",headers=auth(admin_token)).json()
    assert data['summary']['earned']==3 and data['summary']['possible']==6
    assert data['summary']['score_pct']==50
    assert data['summary']['partial']==1 and data['summary']['pending']==1 and data['summary']['unanswered']==1
    assert data['topics'][0]['topic']=='Physical properties'
    assert data['attempts'][0]['seconds']==145
    assert sum(q['assignable'] for q in data['questions'])==2
    course=client.get(f"{base}/lessons/{ids['lesson']}",headers=auth(admin_token)).json()
    assert course['checkpoints'][0]['first_try_correct']==0
    assert course['checkpoints'][0]['correct']==1 and course['checkpoints'][0]['hint_used']==1
    assert course['learners'][0]['seconds'] is None
    exam=client.get(f"{base}/exams/{ids['exam']}",headers=auth(admin_token)).json()
    assert len(exam['questions'])==4 and exam['questions'][1]['responses'][0]['answer']=={'selected_index':1}
    for path in (f"students/{ids['student']}",f"exams/{ids['exam']}",f"lessons/{ids['lesson']}"):
        assert client.get(f'{base}/{path}',headers=auth(ids['student_token'])).status_code==403
    assert client.get(f"{base}/exams/99999",headers=auth(admin_token)).status_code==404


def test_assignment_private_blank_strict_and_immutable_idempotent(client,admin_token):
    ids=setup_evidence()
    result=assign(client,admin_token,ids)
    assert result.status_code==200,result.text
    payload=result.json();eid=payload['exam_id']
    again=assign(client,admin_token,ids)
    assert again.json()['id']==payload['id'] and again.json()['existing'] is True
    assert assign(client,admin_token,ids,title='Changed assignment').status_code==409
    assert assign(client,ids['student_token'],ids).status_code==403
    student_exams=client.get('/api/exams',headers=auth(ids['student_token'])).json()
    other_exams=client.get('/api/exams',headers=auth(ids['other_token'])).json()
    assert eid in [e['id'] for e in student_exams]
    assert eid not in [e['id'] for e in other_exams]
    assert client.post(f'/api/exams/{eid}/start',headers=auth(ids['other_token'])).status_code==404
    started=client.post(f'/api/exams/{eid}/start',headers=auth(ids['student_token']))
    assert started.status_code==200,started.text
    with SessionLocal() as db:
        exam=db.get(Exam,eid)
        assert exam.blueprint['strict_timer'] is True
        assert exam.duration_minutes==7 and exam.disposition=='pending_disposition'
        new_attempt=db.scalar(select(Attempt).where(Attempt.exam_id==eid))
        assert new_attempt.deadline_at is not None
        assert (new_attempt.deadline_at-new_attempt.started_at).total_seconds()==420
        assert db.scalar(select(func.count()).select_from(Response).where(Response.attempt_id==new_attempt.id))==0
        assert db.scalar(select(func.count()).select_from(StudentAssignment))==1
        assert db.scalar(select(func.count()).select_from(Response).where(Response.attempt_id==ids['attempt']))==4
        copied=db.scalars(select(ExamItem).where(ExamItem.exam_id==eid)).all()
        assert copied[0].snapshot['assets'][0]['url']=='/static/media/rm-optimized-2027/08f7d0f335cf66f321b34e43248d6badb9fd6264c31fe3bee17fa48ba0cf1754.svg'
        assert copied[0].snapshot['presentation']['context'].startswith('Shared observations')
    dash=client.get('/api/student/dashboard',headers=auth(ids['student_token'])).json()
    assert dash['targeted_assignments'][0]['exam_id']==eid
    assert client.get('/api/student/dashboard',headers=auth(ids['other_token'])).json()['targeted_assignments']==[]
    retired=client.post(f"/api/content/insights/{ids['event']}/students/{ids['student']}/assignments/{payload['id']}/retire",headers=auth(admin_token))
    assert retired.status_code==200
    # Retiring blocks new starts but preserves/resumes an existing timed attempt.
    assert client.post(f'/api/exams/{eid}/start',headers=auth(ids['student_token'])).status_code==200
    aid=started.json()['attempt_id']
    for index, question in enumerate(started.json()['questions']):
        assert not question.get('saved_answer')
        saved=client.put(f'/api/attempts/{aid}/responses',headers=auth(ids['student_token']),json={
            'question_id':question['id'],'answer':{'selected_index':0},'sequence_number':1,
            'idempotency_key':f'targeted-save-{index}','time_spent_seconds':10})
        assert saved.status_code==200,saved.text
    submitted=client.post(f'/api/attempts/{aid}/submit',headers=auth(ids['student_token']))
    assert submitted.status_code==200,submitted.text
    assert submitted.json()['score']==4 and submitted.json()['max_score']==4
    assert [q['position'] for q in client.get(f'/api/attempts/{aid}/answers',headers=auth(ids['student_token'])).json()['questions']]==[1,2]
    assert [q['position'] for q in client.get(f'/api/attempts/{aid}/review',headers=auth(ids['student_token'])).json()['challengeable_items']]==[1,2]
    assignment=client.get('/api/student/dashboard',headers=auth(ids['student_token'])).json()['targeted_assignments'][0]
    assert assignment['submitted'] is True and assignment['score']==4
    assert client.post(f'/api/exams/{eid}/start',headers=auth(ids['student_token'])).status_code==404


def test_cannot_select_correct_pending_or_another_students_answers(client,admin_token):
    ids=setup_evidence()
    for selection in ([ids['responses'][0]],[ids['responses'][2]],[99999],[ids['responses'][1]]*2):
        assert assign(client,admin_token,ids,response_ids=selection).status_code in {409,422}
    assert assign(client,admin_token,ids,duration_minutes=0).status_code==422
    assert assign(client,admin_token,ids,due_at='2020-01-01T00:00:00Z').status_code==422
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(StudentAssignment))==0


def test_later_success_removes_old_miss_from_assignment_candidates(client,admin_token):
    ids=setup_evidence()
    with SessionLocal() as db:
        attempt=Attempt(user_id=ids['student'],exam_id=ids['exam'],status='submitted',
            submitted_at=datetime.now(timezone.utc),score=2,max_score=2)
        db.add(attempt);db.flush()
        db.add(Response(attempt_id=attempt.id,question_id=ids['questions'][1],answer={'selected_index':0},is_correct=True,points_awarded=2))
        db.commit()
    assert assign(client,admin_token,ids).status_code==409


def test_source_withdrawal_and_snapshot_drift_block_new_assignment_starts(client,admin_token):
    ids=setup_evidence()
    created=assign(client,admin_token,ids).json()
    with SessionLocal() as db:
        source=db.get(Exam,ids['exam']);source.published=False;db.commit()
    assert client.post(f"/api/exams/{created['exam_id']}/start",headers=auth(ids['student_token'])).status_code==409
    with SessionLocal() as db:
        source=db.get(Exam,ids['exam']);source.published=True
        item=db.scalar(select(ExamItem).where(ExamItem.exam_id==created['exam_id']))
        item.snapshot={**item.snapshot,'stem':'Tampered question'};db.commit()
    assert client.post(f"/api/exams/{created['exam_id']}/start",headers=auth(ids['student_token'])).status_code==409


def test_assignments_tab_api_shows_only_own_work_and_completion(client,admin_token):
    ids=setup_evidence()
    created=assign(client,admin_token,ids).json()
    response=client.get('/api/student/assignments',headers=auth(ids['student_token']))
    assert response.status_code==200,response.text
    row=response.json()['assignments'][0]
    assert row['exam_id']==created['exam_id'] and row['assignment_kind']=='individual'
    assert row['status']=='not_started' and row['result_attempt_id'] is None
    assert row['effective_duration_minutes']==7 and row['strict_timer'] is True
    assert client.get('/api/student/assignments',headers=auth(ids['other_token'])).json()['assignments']==[]
    with SessionLocal() as db:
        attempt=Attempt(user_id=ids['student'],exam_id=created['exam_id'],status='submitted',
            submitted_at=datetime.now(timezone.utc),score=3,max_score=4)
        db.add(attempt);db.commit();aid=attempt.id
    row=client.get('/api/student/assignments',headers=auth(ids['student_token'])).json()['assignments'][0]
    assert row['submitted'] is True and row['result_attempt_id']==aid and row['score']==3


def test_team_assignment_cannot_widen_private_exam_audience(client,admin_token):
    from app.models.entities import Organization,Team,TeamMembership,Assignment
    ids=setup_evidence()
    eid=assign(client,admin_token,ids).json()['exam_id']
    with SessionLocal() as db:
        organization=Organization(name='Test organization',slug='private-test-org');db.add(organization);db.flush()
        team=Team(name='Test team',organization_id=organization.id,division='B',season=2027,created_by_user_id=ids['student']);db.add(team);db.flush()
        db.add(TeamMembership(team_id=team.id,user_id=ids['other'],membership_role='student'))
        db.add(Assignment(organization_id=organization.id,team_id=team.id,exam_id=eid,title='Must remain private',created_by_user_id=ids['student']))
        db.commit()
    for endpoint in ('/api/student/assignments','/api/student/dashboard'):
        payload=client.get(endpoint,headers=auth(ids['other_token'])).json()
        assert not payload['assignments']
    assert client.get('/api/assignments',headers=auth(ids['other_token'])).json()==[]


def test_revision_or_content_report_excludes_question_from_assignment(client,admin_token):
    from app.models.entities import ContentChallenge
    ids=setup_evidence()
    with SessionLocal() as db:
        question=db.get(Question,ids['questions'][1]);question.version=2;db.commit()
    assert assign(client,admin_token,ids).status_code==409
    with SessionLocal() as db:
        question=db.get(Question,ids['questions'][1]);question.version=1
        db.add(ContentChallenge(user_id=ids['student'],attempt_id=ids['attempt'],exam_id=ids['exam'],
            question_id=question.id,question_version=1,category='answer_key',description='Needs review',status='submitted'))
        db.commit()
    assert assign(client,admin_token,ids).status_code==409


def test_student_answer_review_breakdown_images_and_release_gates(client,admin_token):
    ids=setup_evidence()
    with SessionLocal() as db:
        item=db.scalar(select(ExamItem).where(ExamItem.exam_id==ids['exam'],ExamItem.question_id==ids['questions'][1]))
        item.snapshot={**item.snapshot,'question_type':'short_answer','answer_spec':{'answer':'Name and explain hardness','points':2,
            'rubric_criteria':['Identify scratch resistance.','Explain why color is less diagnostic.']}}
        response=db.get(Response,ids['responses'][1]);response.answer={'text':'Scratch resistance.'}
        response.is_correct=False;response.points_awarded=1
        response.diagnostic={'grader':'criterion_rubric','criterion_credit':[1,0],
            'criterion_rationales':['Named the property.','Did not explain color limitations.'],'rationale':'1 of 2 criteria credited.'}
        db.commit()
    endpoint=f"/api/attempts/{ids['attempt']}/answers"
    payload=client.get(endpoint,headers=auth(ids['student_token'])).json()
    partial=next(q for q in payload['questions'] if q['question_id']==ids['questions'][1])
    assert partial['answer_state']=='partial' and partial['assets']
    assert [p['points'] for p in partial['grading_breakdown']]==[1,0]
    assert partial['grading_breakdown'][1]['rationale']=='Did not explain color limitations.'
    assert partial['presentation']['context'].startswith('Shared observations')
    assert next(q for q in payload['questions'] if q['question_id']==ids['questions'][2])['answer_state']=='pending'
    assert next(q for q in payload['questions'] if q['question_id']==ids['questions'][3])['answer_state']=='unanswered'
    assert client.get(endpoint,headers=auth(ids['other_token'])).status_code==404
    with SessionLocal() as db:
        attempt=db.get(Attempt,ids['attempt']);attempt.status='in_progress';attempt.submitted_at=None;db.commit()
    assert client.get(endpoint,headers=auth(ids['student_token'])).status_code==409


def test_unfinished_exam_has_no_final_recorded_time(client,admin_token):
    ids=setup_evidence()
    with SessionLocal() as db:
        attempt=db.get(Attempt,ids['attempt']);attempt.status='in_progress';attempt.submitted_at=None;attempt.time_spent_seconds=0;db.commit()
    data=client.get(f"/api/content/insights/{ids['event']}/students/{ids['student']}",headers=auth(admin_token)).json()
    assert data['attempts'][0]['status']=='in_progress'
    assert data['attempts'][0]['seconds'] is None


def test_submitted_assignment_preserves_original_exam_review_and_latest_mastery(client, admin_token):
    ids = setup_evidence()
    created = assign(client, admin_token, ids)
    assert created.status_code == 200, created.text
    eid = created.json()['exam_id']
    started = client.post(f'/api/exams/{eid}/start', headers=auth(ids['student_token']))
    assert started.status_code == 200
    aid = started.json()['attempt_id']
    question = started.json()['questions'][0]
    saved = client.put(f'/api/attempts/{aid}/responses', headers=auth(ids['student_token']), json={
        'question_id': question['id'], 'answer': {'selected_index': 0},
        'sequence_number': 1, 'idempotency_key': 'assignment-mastered-response'})
    assert saved.status_code == 200
    submitted = client.post(f'/api/attempts/{aid}/submit', headers=auth(ids['student_token']))
    assert submitted.status_code == 200
    path = f"/api/content/insights/{ids['event']}/students/{ids['student']}"
    detail = client.get(path, headers=auth(admin_token)).json()
    original = [q for q in detail['questions'] if q['exam_id'] == ids['exam']]
    retry = [q for q in detail['questions'] if q['exam_id'] == eid]
    assert len(original) == 4 and len(retry) == 2
    assert sorted(q['position'] for q in original) == [0, 1, 2, 3]
    assert sorted(q['position'] for q in retry) == [0, 1]
    mastered = next(q for q in original if q['response_id'] == ids['responses'][1])
    still_missed = next(q for q in original if q['response_id'] == ids['responses'][3])
    assert mastered['state'] == 'partial' and mastered['later_state'] == 'correct'
    assert not mastered['assignable'] and 'later attempt' in mastered['assignment_blocked_reason']
    assert still_missed['state'] == 'unanswered' and still_missed['assignable']
    overview = client.get(path + '?section=overview', headers=auth(admin_token)).json()
    assert detail['summary'] == overview['summary']
    assert detail['summary']['earned'] == 4 and detail['summary']['possible'] == 6
    assert assign(client, admin_token, ids, response_ids=[ids['responses'][1]],
                  request_key='mastered_old_response_0001').status_code == 409
    assert assign(client, admin_token, ids, response_ids=[ids['responses'][3]],
                  request_key='still_missed_original_0001').status_code == 200
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Response).where(
            Response.attempt_id == ids['attempt'])) == 4
