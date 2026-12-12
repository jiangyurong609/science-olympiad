"""Whole-paper audits must inspect the actual student view, with private keys hash-bound."""
import copy,json
from pathlib import Path
from scripts.audit_heredity_exam_experience import experience_input


def test_student_review_package_excludes_private_keys_and_unprinted_dataset_notes():
 test=json.loads(Path('data/review/heredity-2027/exams.json').read_text())['tests'][0]
 package=experience_input(test)
 assert len(package['items'])==80
 for item in package['items']:
  assert not {'answer','key_value','rubric','grading_context','explanation'}&item.keys()
 private_note=test['scenarios'][-1]['data']['pcr']['note']
 assert private_note not in json.dumps(package)
 changed=copy.deepcopy(test);changed['items'][0]['answer']='Changed private key'
 newer=experience_input(changed)
 assert newer['items']==package['items']
 assert newer['full_spec_sha256']!=package['full_spec_sha256']
