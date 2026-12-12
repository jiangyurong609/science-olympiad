"""Working-credit papers must survive publication without losing criteria or history."""
import copy
import json
from unittest.mock import patch

import pytest
from app.services import dp_exam_loader as loader, dp_exam_profile as profile
from app.services.dp_method_mocks import SPEC_PATH, SOURCE, generate_suite, workings
from app.services.answer_grading import grade_single, _accepted_key_grade
from app.services.model_provider import ModelProviderError


def test_working_editions_keep_scope_data_and_points_but_do_not_reuse_old_ids():
    suite = json.loads(SPEC_PATH.read_text())
    old = json.loads(SOURCE.read_text())
    assert generate_suite() == suite
    assert sum(t['profile']['method_credit_items'] for t in suite['tests']) == 52
    for t, before in zip(suite['tests'], old['tests']):
        assert t['test_id'] != before['test_id']
        assert t['scenarios'] == before['scenarios']
        assert len(t['items']) == len(before['items'])
        assert t['profile']['total_points'] == before['profile']['total_points']
        assert set(t['profile']['topic_count']) == set(profile.TOPIC_LABEL)
        assert profile.check_profile(t['profile']) == []
        assert t['strict_timer'] and t['duration_minutes'] == 50
        assert 0 < t['timing_target']['review_buffer_seconds'] < 500
        assert t['timing_target']['student_calibrated'] is False
        for item, prev in zip(t['items'], before['items']):
            assert item['points'] == prev['points']
            if item.get('method_credit'):
                spec = loader._answer_spec(item)
                assert len(spec['rubric_criteria']) == item['points']
                assert spec['grading_context']['verified_calculation']['params'] == item['spec']['params']
                assert 'number only' not in item['stem'].lower()
                assert _accepted_key_grade(spec, item['key_text']) is None
                assert _accepted_key_grade(spec, str(item['key_value'])) is None
                assert grade_single({'question_type':'short_answer','answer_spec':spec}, {'text':item['answer']})[1] == item['points']


def test_oracle_uses_exact_conversion_and_signed_storage_not_old_magnitude():
    assert workings('rational', {'C':.2,'i_mm_h':20,'A_km2':12})['unrounded_result'] == pytest.approx(13.3333333333)
    assert workings('lake_budget', {'inflow_Mm3':14,'outflow_Mm3':12,'area_km2':12,'precip_mm':900,'evap_mm':1400})['unrounded_result'] == pytest.approx(-333.3333333)
    assert workings('manning', {'width_m':10,'depth_m':2,'slope':.0004,'n':.04})['unrounded_result'] == pytest.approx(.6342171441)


def test_method_points_remain_independent_and_provider_failure_is_not_zero():
    suite=json.loads(SPEC_PATH.read_text())
    item=next(i for i in suite['tests'][0]['items'] if i.get('method_credit') and i['points']==3)
    snapshot={'stem':item['stem'],'question_type':'short_answer','answer_spec':loader._answer_spec(item)}
    with patch('app.services.answer_grading.grade_batch',return_value={0:{'credit':1},1:{'credit':1},2:{'credit':0}}):
        graded=grade_single(snapshot, {'text':'valid relationship and values, arithmetic slip'})
    assert graded[1]==2 and graded[2]['criterion_credit']==[1,1,0]
    with patch('app.services.answer_grading.grade_batch',return_value={0:{'credit':0},1:{'credit':0},2:{'credit':1}}):
        assert grade_single(snapshot,{'text':item['key_text']})[1]==1
    with patch('app.services.answer_grading.grade_batch',side_effect=ModelProviderError('offline')):
        with pytest.raises(ModelProviderError):grade_single(snapshot,{'text':item['key_text']})


def test_clean_benchmark_excludes_defective_imports_and_division_c():
    b=json.loads((SPEC_PATH.parent/'benchmark.json').read_text())
    assert b['student_calibrated'] is False and b['human_sme_approved'] is False
    assert [(r['main_questions'],r['printed_points_sum']) for r in b['sources']]==[(47,90),(50,132),(90,101)]
    assert profile.MEASURED['valid_for_difficulty_benchmark'] is False


def test_working_editions_publication_rollback_preserves_snapshots_and_submissions(client):
    from sqlalchemy import select
    from app.core.database import SessionLocal
    from app.models.entities import Event, Exam, ExamItem
    from scripts.build_dp_coach_mocks import activate_one, rollback_one
    from scripts.repair_dp_historical_metadata import protected
    suite=json.loads(SPEC_PATH.read_text())
    test=copy.deepcopy(suite['tests'][0])
    keys={a['sha256']:'exam-assets/dp-2027/'+a['sha256']+'.png' for i in test['items'] for a in i['assets']}
    with SessionLocal() as db:
        event=Event(id=58,slug='dynamic-planet-b-2027',name='Dynamic Planet',division='B',season=2027)
        db.add(event);db.flush()
        old=Exam(event_id=58,title='Retained paper',published=True,blueprint={'prior':True})
        db.add(old);db.flush();test['replaces_exam_id']=old.id
        before=protected(db,old.id)
        eid=loader.load_test(db,event,test,{**suite['meta'],'asset_storage_keys':keys})['exam_id']
        new=db.get(Exam,eid);activate_one(db,new,test);db.flush()
        assert new.published and not old.published
        snapshots=copy.deepcopy([row.snapshot for row in db.scalars(select(ExamItem).where(ExamItem.exam_id==eid).order_by(ExamItem.position))])
        assert 'rubric_criteria' in snapshots[0]['answer_spec']
        assert 'Permitted resources:' in snapshots[0]['presentation']['context']
        assert protected(db,old.id)==before
        rollback_one(db,event,test);db.flush()
        assert old.published and old.blueprint=={'prior':True,'strict_timer':True} and not new.published
        assert snapshots==[row.snapshot for row in db.scalars(select(ExamItem).where(ExamItem.exam_id==eid).order_by(ExamItem.position))]
        assert protected(db,old.id)==before
