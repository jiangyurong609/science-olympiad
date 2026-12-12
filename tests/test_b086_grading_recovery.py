"""Regression coverage for a real submission blocked by ordinary prose formatting."""
import pytest
from app.services import answer_grading as grading
from app.services.model_provider import ModelProviderError


def test_prose_parts_keep_specimen_sentence_and_descriptive_headings(monkeypatch):
    spec={'points':3,'answer':'A: tuff; B: basalt; C: rhyolite','labeled_parts':{
        'A':{'answer':'tuff','rubric':'Define ash-flow tuff and name specimen B.'},
        'B':{'answer':'basalt','rubric':'Identify basalt.'},
        'C':{'answer':'rhyolite','rubric':'Identify rhyolite.'}}}
    text='(a) This ash-flow tuff is Specimen B.\nB (Second rock): basalt\nC (Third rock): rhyolite'
    def judge(items):
        assert len(items)==3
        assert all(i['student_answer']==text for i in items)
        assert all('original question' in i['question'] for i in items)
        return {i['id']:{'credit':1,'verdict':'correct','rationale':'Explicit evidence supplied.'} for i in items}
    monkeypatch.setattr(grading,'grade_batch',judge)
    correct,points,diagnostic=grading._grade_specimen_grid(spec,text,'original question')
    assert correct and points==3 and diagnostic['label_credit']=={'A':1,'B':1,'C':1}


def test_mapping_can_earn_its_rubric_credit_without_invented_extra_label(monkeypatch):
    spec={'points':4,'answer':'A: tuff; B: andesite; C: rhyolite; D: B,A,D','labeled_parts':{
        'A':{'answer':'tuff','rubric':'Outcrop A is tuff.'},
        'B':{'answer':'andesite','rubric':'Outcrop B is andesite.'},
        'C':{'answer':'rhyolite','rubric':'Outcrop C is rhyolite.'},
        'D':{'answer':'B,A,D','rubric':'Specimen mapping for outcrops A,B,C respectively.'}}}
    answer='Outcrop A: tuff — specimen B\nOutcrop B: andesite — specimen A\nOutcrop C: rhyolite — specimen D'
    def judge(items):
        assert len(items)==4 and all(i['student_answer']==answer for i in items)
        return {i['id']:{'credit':1,'verdict':'correct','rationale':'Mapping explicitly written.'} for i in items}
    monkeypatch.setattr(grading,'grade_batch',judge)
    assert grading._grade_specimen_grid(spec,answer)[1]==4


def test_identity_grid_still_handles_exact_aliases_without_provider(monkeypatch):
    def forbidden(items): raise AssertionError('Exact identities should not require a provider')
    monkeypatch.setattr(grading,'grade_batch',forbidden)
    spec={'points':2,'answer':'A: K-feldspar; B: quartz','specimen_grid':{'aliases':{'A':['K-feldspar'],'B':['quartz']}}}
    assert grading._grade_specimen_grid(spec,'A: K-feldspar; B: quartz')[1]==2


@pytest.mark.parametrize('answer',[
    'u-quartz\n', 'U - Quartz', 'U–quartz', 'U—quartz',
    'U:quartz', 'U=quartz', 'U.quartz', 'U)quartz',
    '(U) quartz', '(u): quartz', 'Specimen U-quartz', 'A:\nu-quartz\n',
])
def test_partial_identity_grid_accepts_ordinary_label_formatting(answer,monkeypatch):
    def unavailable(items):
        raise AssertionError('An exact labeled identity does not need a model')
    monkeypatch.setattr(grading,'grade_batch',unavailable)
    aliases={chr(65+n):['Calcite']for n in range(25)}
    aliases['U']=['Quartz']
    spec={'points':50,'specimen_grid':{'aliases':aliases}}
    correct,points,diagnostic=grading._grade_specimen_grid(spec,answer)
    assert not correct and points==2
    assert diagnostic['label_credit']['U']==1
    assert sum(diagnostic['label_credit'].values())==1


@pytest.mark.parametrize('answer',['U-quartz; U-calcite','Z-quartz','quartz'])
def test_identity_grid_keeps_ambiguous_or_unassigned_answers_pending(answer):
    spec={'points':2,'specimen_grid':{'aliases':{'U':['Quartz']}}}
    with pytest.raises(ModelProviderError):
        grading._grade_specimen_grid(spec,answer)


def test_one_unavailable_grid_does_not_block_other_written_grades(monkeypatch,caplog):
    rows=[{'question_id':1,'spec':{'specimen_grid':{'aliases':{'A':['quartz']}}},'payload':{'id':0,'student_answer':'A: something','question':'Grid'},'saved_grade':None,'reference':'quartz','max_points':1},
          {'question_id':2,'spec':{'rubric_criteria':['State a valid observation.'],'points':1},'payload':{'id':1,'student_answer':'An observation','question':'Explain'},'saved_grade':None,'reference':'Observation','max_points':1}]
    monkeypatch.setattr(grading,'_short_answer_items',lambda *args:rows)
    monkeypatch.setattr(grading,'_grade_specimen_grid',lambda *args: (_ for _ in ()).throw(ModelProviderError('temporary outage')))
    monkeypatch.setattr(grading,'grade_batch',lambda items:{i['id']:{'credit':1,'verdict':'correct','rationale':'Observation supplied'} for i in items})
    result=grading.grade_attempt_overrides(None,None)
    assert 1 not in result and result[2][1]==1
    record=next(r for r in caplog.records if r.message=='specimen_grid_grading_pending')
    assert record.question_id==1 and 'something'not in record.message


def test_successful_batch_survives_later_provider_failure(monkeypatch):
    class Provider:
        configured=True
        calls=0
        def generate_json(self, system, user):
            import json
            self.calls+=1
            if self.calls>1: raise ModelProviderError('later chunk unavailable')
            class Result: pass
            result=Result();result.payload={'grades':[{'id':i['id'],'credit':1,'verdict':'correct','rationale':'Accepted'} for i in json.loads(user)['items']]}
            return result
    monkeypatch.setattr(grading,'OpenAICompatibleProvider',Provider)
    result=grading.grade_batch([{'id':i} for i in range(grading.BATCH_SIZE+1)])
    assert len(result)==grading.BATCH_SIZE and grading.BATCH_SIZE not in result


def test_admin_recovery_and_rollback_preserve_original_submission(admin_token):
    from app.core.database import SessionLocal
    from app.models.entities import (User,Event,Question,Exam,ExamItem,Attempt,Response,AttemptSubmission,AuditLog)
    from scripts import recover_pending_grading as recovery
    from sqlalchemy import select,func
    from datetime import datetime,timezone
    with SessionLocal() as db:
        actor=db.scalar(select(User).where(User.role=='admin'))
        student=User(email='recover@example.com',full_name='Recovery learner',role='student')
        event=Event(slug='recover-evidence',name='Recovery event',division='B',season=2027)
        db.add_all([student,event]);db.flush()
        q=Question(event_id=event.id,stem='Identify the rock',question_type='short_answer',answer_spec={'answer':'basalt','points':2})
        db.add(q);db.flush()
        exam=Exam(event_id=event.id,title='Recovery exam',question_ids=[q.id]);db.add(exam);db.flush()
        db.add(ExamItem(exam_id=exam.id,question_id=q.id,position=1,snapshot={'stem':q.stem,'question_type':q.question_type,'answer_spec':q.answer_spec}))
        attempt=Attempt(user_id=student.id,exam_id=exam.id,status='submitted',score=None,max_score=2,submitted_at=datetime.now(timezone.utc))
        db.add(attempt);db.flush()
        response=Response(attempt_id=attempt.id,question_id=q.id,answer={'text':'basalt'},is_correct=None,points_awarded=0,diagnostic={'grading_pending':True})
        db.add(response)
        db.add(AttemptSubmission(attempt_id=attempt.id,response_manifest=[{'unchanged':True}],manifest_hash='original-manifest',submission_kind='student'))
        db.commit()
        prepared=recovery.prepare(db,attempt.id)
        assert prepared['complete']
        before=recovery.fingerprint(db,attempt)
        result=recovery.apply(db,prepared,actor.id)
        assert result['score']==2 and recovery.fingerprint(db,attempt)==before
        assert db.get(Response,response.id).answer=={'text':'basalt'}
        recovery.rollback(db,result,actor.id)
        assert db.get(Attempt,attempt.id).score is None and recovery.fingerprint(db,attempt)==before
        assert db.scalar(select(func.count()).select_from(AuditLog))==2


def test_canonical_labeled_answer_still_has_positive_offline_grade():
    spec={'answer':'A: tuff; B: basalt','points':2,'labeled_parts':{'A':{'answer':'tuff','rubric':'Identify tuff'},'B':{'answer':'basalt','rubric':'Identify basalt'}}}
    result=grading.grade_single({'question_type':'short_answer','answer_spec':spec},{'text':'A: tuff; B: basalt'})
    assert result[0] is True and result[1]==2
