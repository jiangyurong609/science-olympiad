"""Independently derive numerical paper keys from visible givens and chart records."""
import json
from fractions import Fraction
from pathlib import Path
from app.services.solar_content import datasets

def paper(variant=1):return json.loads(Path('data/review/solar-2027/exams.json').read_text())['tests'][variant-1]
def key(pos,value,variant=1):
 i=next(i for i in paper(variant)['items']if i.get('draft_position_before_condensing')==pos)
 assert i['question_type']=='numeric'
 assert abs(float(i['answer'])-float(value))<=float(i['tolerance'])

def test_first_paper_calculator_free_numeric_derivations():
 # Stellar area increases fourfold; the receiving sphere grows sixteenfold.
 key(31,Fraction(2**2,4**2))
 # Both distance and absorbed fraction change, not just one of them.
 key(32,Fraction(1,2**2)*Fraction(1,4)/Fraction(1,2))
 energy=datasets(2)['energy']
 temp_ratio=Fraction(3,2)
 assert temp_ratio**4==Fraction(energy['absorbed_flux_ratio'][1],energy['absorbed_flux_ratio'][0])
 key(33,temp_ratio)
 t=datasets(2)['tides'];m=t['planet_mass_units'];r=t['distance_units']
 # Only the C test mass changes; gradient comparisons use the unmodified primary.
 key(36,2*Fraction(m[2],r[2]**2)/Fraction(m[0],r[0]**2))
 key(37,Fraction(m[2],r[2]**3)/Fraction(m[1],r[1]**3))
 assert 27**2==9**3
 key(38,27)
 key(41,600*Fraction(450,300)*Fraction(1,2))
 key(42,3*Fraction(1,4)/Fraction(1,8)) # exp(-ln x)=1/x; A changes independently.
 depth=Fraction(str(datasets(2)['transit']['depth']))
 ratio=Fraction(1,5);assert ratio**2==depth
 key(46,ratio)
 key(47,Fraction(1,2)/500*300000)
 d=datasets(2)['imaging']
 key(48,Fraction(d['projected_separation_AU'][1],d['distance_pc'][1]))

def test_paper_points_and_private_answer_schema():
 for test in json.loads(Path('data/review/solar-2027/exams.json').read_text())['tests']:
  assert len(test['items'])==60 and sum(i['points']for i in test['items'])==test['profile']['total_points']
  assert test['strict_timer']and test['duration_minutes']==50
  assert sum(i['kind'].startswith('visual-')for i in test['items'])==13
  assert sum(i['points']==3 for i in test['items'])==(8 if test['test_id'].endswith('-1')else 10)
  assert sum(i['question_type']=='short_answer'and i['points']==1 for i in test['items'])==(10 if test['test_id'].endswith('-1')else 12)
  for i in test['items']:
   if i['question_type']=='single_choice':assert i['choices'][i['correct_index']]==i['answer']
   assert not {'answer_index','correct_answer','solution'}&i.keys()
   if i['question_type']=='short_answer':assert len(i['rubric_criteria'])==i['points']in[1,2,3]

def test_second_paper_numeric_derivations():
 key(31,Fraction(1,4**2),2)
 key(32,Fraction(1,2**2)*Fraction(1,4)/Fraction(1,2),2)
 e=datasets(3)['energy'];ratio=Fraction(5,4)
 assert ratio**4==Fraction(e['absorbed_flux_ratio'][2],e['absorbed_flux_ratio'][1])
 key(33,ratio,2)
 t=datasets(3)['tides'];m=t['planet_mass_units'];r=t['distance_units']
 key(36,Fraction(m[1],r[1]**2)/Fraction(m[0],r[0]**2),2)
 key(37,Fraction(m[0],r[0]**3)/Fraction(m[2],r[2]**3),2)
 assert 8**2==4**3
 key(38,4,2)
 key(41,Fraction(16,10)*Fraction(450,300),2)
 key(42,Fraction(1,3)*Fraction(1,3)/Fraction(1,9),2)
 assert Fraction(3,10)**2==Fraction(str(datasets(3)['transit']['depth']))
 key(46,Fraction(3,10),2)
 key(47,Fraction(1,500)*300000000,2)
 d=datasets(3)['imaging'];key(48,Fraction(d['projected_separation_AU'][1],d['distance_pc'][1]),2)

def test_new_transfer_models_do_not_depend_on_historical_comet_ratio():
 p=paper();new={i['curated_new_id']:i for i in p['items']if i.get('curated_new_id')}
 chord=20*70
 assert chord/2==700 and new['makemake-transfer']['answer']=='At least 700 km'
 x=Fraction(1,5)
 assert 3*x+(1-x)/2==1
 assert new['comet-transfer']['answer']=='1/5'
 assert 'invented normalized isotope ratios' in new['comet-transfer']['stem']
 assert 16!=2**2
