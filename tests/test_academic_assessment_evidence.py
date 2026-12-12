"""Automatic review cannot authorize different snapshots or omit an independent gate."""
import copy
from types import SimpleNamespace
import pytest
from app.services.academic_assessment_evidence import (
 IMPORT_KIND,PROTOCOL,digest,question_snapshot,item_has_source_reviewed_key,
)

def evidence_pair(kind='single_choice'):
 spec={'correct_index':1,'points':1}
 if kind=='numeric':spec={'answer':8,'tolerance':.01,'points':1}
 if kind=='short_answer':spec={'answer':'Evidence and causal explanation','accepted':[],'points':2,'rubric':'One point each.','rubric_criteria':['Identify evidence.','Explain the mechanism.']}
 q=SimpleNamespace(event_id=53,version=1,status='machine_validated',stem='Synthetic test fixture',choices=['a','b','c','d']if kind=='single_choice'else[],assets=[],question_type=kind,answer_spec=spec,explanation='Fixture explanation',citations=[{'url':'https://example.org/reference'}],concept_id=None,estimated_seconds=30,generation_provenance={'import_kind':IMPORT_KIND,'original':True,'event_slug':'anatomy-and-physiology-b-2027','spec_sha256':'fixture-spec'},validation_report={})
 snap=question_snapshot(q)
 q.validation_report={'source_reviewed_practice':{'protocol':PROTOCOL,'passed':True,'input_sha256':'fixture-review','reviewed_version':1,'reviewed_event_id':53,'content_sha256':digest(snap),'independent_solver':{'ambiguous':False,'answer':'independent response','reasoning':'Independent reasoning','correct_index':1,'numeric_answer':8},'independent_verifier':{'passed':True,'errors':[],'blind_agrees':True,'grounding_supported':True,'rubric_sound':True},'source_support':[{'url':'https://example.org/reference','sha256':'fixture-reference','title':'Fixture'}]}}
 return q,SimpleNamespace(question_version=1,snapshot=copy.deepcopy(snap))

@pytest.mark.parametrize('kind',['single_choice','numeric','short_answer'])
def test_complete_bound_evidence_can_authorize_only_machine_practice(kind):
 q,item=evidence_pair(kind);assert item_has_source_reviewed_key(q,item)
 assert q.status=='machine_validated'

@pytest.mark.parametrize('missing',['independent_solver','independent_verifier','source_support','input_sha256','content_sha256','protocol'])
def test_missing_gate_is_a_refusal(missing):
 q,item=evidence_pair();q.validation_report['source_reviewed_practice'].pop(missing)
 assert not item_has_source_reviewed_key(q,item)

@pytest.mark.parametrize('field',['blind_agrees','grounding_supported','rubric_sound','passed'])
def test_passed_flag_cannot_override_independent_disagreement(field):
 q,item=evidence_pair();q.validation_report['source_reviewed_practice']['independent_verifier'][field]=False
 assert not item_has_source_reviewed_key(q,item)

def test_changed_current_key_or_served_snapshot_or_version_refuses_exposure():
 q,item=evidence_pair();q.answer_spec={'correct_index':2,'points':1}
 assert not item_has_source_reviewed_key(q,item)
 q,item=evidence_pair();item.snapshot['stem']='A different served question'
 assert not item_has_source_reviewed_key(q,item)
 q,item=evidence_pair();item.question_version=2
 assert not item_has_source_reviewed_key(q,item)

def test_wrong_subject_and_nonfinite_numeric_solution_fail_closed():
 q,item=evidence_pair();q.generation_provenance['event_slug']='codebusters-b-2027'
 assert not item_has_source_reviewed_key(q,item)
 q,item=evidence_pair('numeric');q.validation_report['source_reviewed_practice']['independent_solver']['numeric_answer']=float('nan')
 assert not item_has_source_reviewed_key(q,item)

def test_choice_mismatch_and_written_criteria_mismatch_fail_closed():
 q,item=evidence_pair();q.validation_report['source_reviewed_practice']['independent_solver']['correct_index']=2
 assert not item_has_source_reviewed_key(q,item)
 q,item=evidence_pair('short_answer');q.answer_spec['rubric_criteria']=['Only one independent requirement']
 item.snapshot=question_snapshot(q);q.validation_report['source_reviewed_practice']['content_sha256']=digest(item.snapshot)
 assert not item_has_source_reviewed_key(q,item)


def test_moving_a_question_or_exam_between_events_refuses_exposure():
 q,item=evidence_pair()
 assert not item_has_source_reviewed_key(q,item,expected_event_id=99)
 q.event_id=99
 assert not item_has_source_reviewed_key(q,item)


def test_heredity_requires_its_own_protocol_and_a_recognized_teaching_topic():
 from app.services.academic_assessment_evidence import protocol_for
 q,item=evidence_pair();q.generation_provenance.update(event_slug='heredity-b-2027',subtopic='heredity_pcr')
 proof=q.validation_report['source_reviewed_practice']
 item.snapshot=question_snapshot(q);proof['content_sha256']=digest(item.snapshot)
 assert not item_has_source_reviewed_key(q,item)  # Anatomy review cannot authorize Heredity.
 proof['protocol']=protocol_for('heredity-b-2027')
 assert item_has_source_reviewed_key(q,item)
 q.generation_provenance['subtopic']='ap_resp_structure'
 item.snapshot=question_snapshot(q);proof['content_sha256']=digest(item.snapshot)
 assert not item_has_source_reviewed_key(q,item)
 q,item=evidence_pair();q.validation_report['source_reviewed_practice']['protocol']=protocol_for('heredity-b-2027')
 assert not item_has_source_reviewed_key(q,item)
