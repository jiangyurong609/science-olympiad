"""Independent calculations check actual authored keys, not model-reported totals."""
import json
from app.services.anatomy_content import ROOT,FOLDER,MEDIA,asset,datasets

def suite():return json.load(open(FOLDER/'exams.json'))

def test_numeric_answers_match_independent_measurements_and_operations():
 a,b=suite()['tests'];d=datasets(2);e=datasets(3)
 curve=lambda p,p50:round(100*p**2.7/(p50**2.7+p**2.7),1)
 oracles=[{
  5:d['airway']['incoming_blood_CO2_mmHg']-d['airway']['alveolar_CO2_mmHg'],
  11:d['spiro']['reference_L'][1],
  13:d['spiro']['comparison_L'][1]/d['spiro']['comparison_L'][-1],16:1.1+d['spiro']['RV_L'],
 },{
  5:e['airway']['alveolar_O2_mmHg']-e['airway']['incoming_blood_O2_mmHg'],
  11:e['spiro']['comparison_L'][2],12:e['spiro']['reference_L'][3],
  13:e['spiro']['comparison_L'][1]/e['spiro']['comparison_L'][-1],
  14:e['spiro']['reference_L'][1]-e['spiro']['comparison_L'][1],
  15:next(t for t,v in zip(e['spiro']['time_s'],e['spiro']['comparison_L'])if v==e['spiro']['comparison_L'][-1]),
  16:e['spiro']['tidal_mL']*e['spiro']['rate_min']/1000,22:159-94,
  24:curve(70,e['gas']['P50_mmHg'])-curve(70,e['gas']['shifted_P50_mmHg']),71:14,
 }]
 for t,want in zip([a,b],oracles):
  numeric={i['position']:i for i in t['items']if i['question_type']=='numeric'}
  assert set(numeric)==set(want),'Every numeric field needs an independent oracle'
  for pos,value in want.items():assert abs(float(numeric[pos]['answer'])-value)<=float(numeric[pos]['tolerance'])+1e-12,(t['test_id'],pos)

def test_written_computation_references_and_method_requests():
 a,b=suite()['tests'];item=lambda t,n:t['items'][n-1]
 expected=[(a,27,1.34*11*.91,4),(a,28,1.34*8*.94,4),(a,28,1.34*13*.76,4),
  (b,27,1.34*11*.97,4),(b,28,1.34*(16-11),1),(b,80,(600-16)/(49-42),2)]
 for t,pos,value,decimals in expected:
  text=item(t,pos)['answer']+' '+item(t,pos)['explanation']
  assert f'{value:.{decimals}f}'in text,(t['test_id'],pos,value)
 for t in[a,b]:
  for i in t['items']:
   if any('setup'in c.lower()or'substitution'in c.lower()for c in i['rubric_criteria']):
    assert 'show'in i['stem'].lower(),(t['test_id'],i['position'],'Method credit must be requested')
    assert len(i['answer'].split())>2,(t['test_id'],i['position'],'Reference must include the requested reasoning')

def test_exam_data_and_media_are_separate_from_public_teaching_assets():
 for kind in datasets(1):
  training=asset(kind,1);first=asset(kind,2);second=asset(kind,3)
  assert training['sha256']!=first['sha256']!=second['sha256']
  assert 'url'in training and 'url'not in first and 'url'not in second
  assert not (ROOT/first['file']).is_relative_to(MEDIA)
  assert not (ROOT/second['file']).is_relative_to(MEDIA)
  assert '/static/'not in first['file']and '/static/'not in second['file']
 for p in MEDIA.glob('*.png'):assert p.name.split('-')[1]=='1'
 for t in suite()['tests']:
  assert len(t['items'])==90 and sum(i['points']for i in t['items'])==120
  assert t['duration_minutes']==50 and t['strict_timer']
  assert t['timing_target']['student_calibrated']is False


def test_every_new_paper_item_has_a_usable_key_and_resolved_figure_reference():
 from app.services.scoring import is_servable
 from app.services.academic_exam_loader import answer_spec
 for test in suite()['tests']:
  for item in test['items']:
   assert is_servable(item['question_type'],answer_spec(item),item['stem'],item['assets']), (test['test_id'],item['position'])
