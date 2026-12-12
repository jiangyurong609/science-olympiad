import json
from pathlib import Path
from app.services.heredity_coaching import LABELS,coverage,recommendation


def test_every_recommendation_targets_a_current_lesson_and_unassessed_extensions_stay_unassessed():
 plan=json.loads(Path('data/review/heredity-2027/course.json').read_text())
 assert {v[1]for v in LABELS.values()}=={l['slug']for l in plan['lessons']}
 rows=[{'topic':'heredity_pcr','state':'partial'},{'topic':'heredity_pcr','state':'pending'}]
 summary=coverage(rows)
 assert len(summary)==17
 assert next(r for r in summary if r['topic']=='PCR and experimental controls')['graded']==1
 assert all(r['graded']==0 for r in summary if r['topic'].startswith(('State/','Nationals:')))
 assert recommendation('heredity_trp')['url'].endswith('/heredity-core-2027-trp')
