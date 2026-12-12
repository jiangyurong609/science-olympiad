from copy import deepcopy
from sqlalchemy import select
from app.core.database import SessionLocal
from app.models.entities import Event,Question
from app.services.anatomy_coaching import assessment_topic,LABELS,topic
from app.services.teaching_insights import recorded_topics
from app.services.academic_assessment_evidence import item_has_source_reviewed_key
from tests.test_academic_assessment_evidence import evidence_pair

def test_disease_and_memory_questions_point_to_the_right_course_lesson():
 assert assessment_topic('ap-2027-regional-evidence-1',4,'ap_resp_structure')=='ap_resp_disorders'
 assert assessment_topic('ap-2027-regional-evidence-2',75,'ap_immune_disorders')=='ap_immune_adaptive'
 assert assessment_topic('ap-2027-regional-evidence-2',41,'ap_digest_disorders')=='ap_digest_structure'
 assert assessment_topic('ap-2027-regional-evidence-1',1,'ap_resp_structure')=='ap_resp_structure'


def test_coaching_annotation_does_not_change_scoring_or_reuse_a_newer_version(client):
 q,item=evidence_pair();before=deepcopy(item.snapshot)
 q.generation_provenance.update(coaching_subtopic='ap_resp_disorders',teaching_topic_annotation={'question_version':1})
 assert item_has_source_reviewed_key(q,item) and item.snapshot==before
 with SessionLocal()as db:
  e=Event(slug='anatomy-and-physiology-b-2027',name='Anatomy',division='B',season=2027);db.add(e);db.flush()
  row=Question(event_id=e.id,status='machine_validated',question_type='single_choice',stem='Synthetic question',choices=['a','b'],answer_spec={'correct_index':1,'points':1},version=1,generation_provenance={'subtopic':'ap_resp_structure','coaching_subtopic':'ap_resp_disorders','teaching_topic_annotation':{'question_version':1}});db.add(row);db.flush()
  assert recorded_topics(db,e.id)[row.id,1]==topic('ap_resp_disorders')
  row.generation_provenance={**row.generation_provenance,'teaching_topic_annotation':{'question_version':2}};db.flush()
  assert recorded_topics(db,e.id)[row.id,1]==topic('ap_resp_structure')
