"""Subject isolation and non-inflated teacher evidence for Solar System."""
import json
from fractions import Fraction
from pathlib import Path
from app.services.solar_coaching import LABELS,coverage,recommendation
from app.services.solar_content import datasets
from app.services.academic_assessment_evidence import digest,item_has_source_reviewed_key,protocol_for,question_snapshot
from tests.test_academic_assessment_evidence import evidence_pair


def test_course_destinations_and_advanced_topics_do_not_gain_untested_mastery():
 plan=json.loads(Path('data/review/solar-2027/course.json').read_text())
 assert {v[1]for v in LABELS.values()}=={l['slug']for l in plan['lessons']}
 summary=coverage([{'topic':'solar_radiation','state':'partial'},{'topic':'solar_radiation','state':'pending'}])
 assert next(r for r in summary if r['topic']==LABELS['solar_radiation'][0])['graded']==1
 assert all(r['graded']==0 for r in summary if r['topic']!=LABELS['solar_radiation'][0])
 assert recommendation('solar_orbits_tides')['url'].endswith('/solar-core-2027-orbits-tides')


def test_another_subject_review_cannot_authorize_solar_detectives():
 q,item=evidence_pair();q.event_id=62;q.generation_provenance.update(event_slug='solar-system-b-2027',subtopic='solar_radiation')
 proof=q.validation_report['source_reviewed_practice'];proof['reviewed_event_id']=62
 item.snapshot=question_snapshot(q);proof['content_sha256']=digest(item.snapshot)
 for other in ['anatomy-and-physiology-b-2027','heredity-b-2027']:
  proof['protocol']=protocol_for(other)
  assert not item_has_source_reviewed_key(q,item,expected_event_id=62)
 proof['protocol']=protocol_for('solar-system-b-2027')
 assert item_has_source_reviewed_key(q,item,expected_event_id=62)
 q.generation_provenance['subtopic']='heredity_pcr';item.snapshot=question_snapshot(q);proof['content_sha256']=digest(item.snapshot)
 assert not item_has_source_reviewed_key(q,item,expected_event_id=62)
