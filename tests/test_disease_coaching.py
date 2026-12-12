"""Subject isolation and non-inflated teacher evidence for Disease Detectives."""
import json
from fractions import Fraction
from pathlib import Path
from app.services.disease_coaching import LABELS,coverage,recommendation
from app.services.disease_content import datasets
from app.services.academic_assessment_evidence import digest,item_has_source_reviewed_key,protocol_for,question_snapshot
from tests.test_academic_assessment_evidence import evidence_pair


def test_course_destinations_and_advanced_topics_do_not_gain_untested_mastery():
 plan=json.loads(Path('data/review/disease-2027/course.json').read_text())
 assert {v[1]for v in LABELS.values()}=={l['slug']for l in plan['lessons']}
 summary=coverage([{'topic':'disease_cohort','state':'partial'},{'topic':'disease_cohort','state':'pending'}])
 assert next(r for r in summary if r['topic']==LABELS['disease_cohort'][0])['graded']==1
 assert all(r['graded']==0 for r in summary if r['topic'].startswith('State/Nationals:'))
 assert recommendation('disease_vaccines')['url'].endswith('/disease-core-2027-vaccines')


def test_another_subject_review_cannot_authorize_disease_detectives():
 q,item=evidence_pair();q.event_id=54;q.generation_provenance.update(event_slug='disease-detectives-b-2027',subtopic='disease_cohort')
 proof=q.validation_report['source_reviewed_practice'];proof['reviewed_event_id']=54
 item.snapshot=question_snapshot(q);proof['content_sha256']=digest(item.snapshot)
 for other in ['anatomy-and-physiology-b-2027','heredity-b-2027']:
  proof['protocol']=protocol_for(other)
  assert not item_has_source_reviewed_key(q,item,expected_event_id=54)
 proof['protocol']=protocol_for('disease-detectives-b-2027')
 assert item_has_source_reviewed_key(q,item,expected_event_id=54)
 q.generation_provenance['subtopic']='heredity_pcr';item.snapshot=question_snapshot(q);proof['content_sha256']=digest(item.snapshot)
 assert not item_has_source_reviewed_key(q,item,expected_event_id=54)


def test_training_and_exam_cohorts_change_both_counts_and_risk_ratio():
 ratios=[]
 for variant in [1,2,3]:
  rows=datasets(variant)['cohort']['rows']
  assert all(row[1]+row[2]==row[3]for row in rows)
  ratios.append(Fraction(rows[0][1],rows[0][3])/Fraction(rows[1][1],rows[1][3]))
 assert ratios==[6,3,4]
