"""Physical derivations independent of author/reviewer outputs and renderer formulas."""
import json
from fractions import Fraction
from pathlib import Path
import pytest
from app.services.solar_content import datasets
F=Path('data/review/solar-2027')
def draft(name):return json.loads((F/'lesson-drafts'/f'{name}.json').read_text())['draft']

@pytest.mark.parametrize('variant,force,gradient,detectable',[
 (1,[1,2,3],[1,1,1],['B']),
 (2,[2,Fraction(1,2),4],[1,Fraction(1,8),1],['B','C']),
 (3,[3,24,Fraction(3,4)],[1,8,Fraction(1,8)],['A','C'])])
def test_gravity_gradient_and_instrument_selection(variant,force,gradient,detectable):
 data=datasets(variant);t=data['tides']
 # Same test masses and sizes are required to compare force and differential gravity.
 assert t['moon_mass_units']==[1,1,1]and t['moon_radius_units']==[1,1,1]
 assert [Fraction(m,r*r)for m,r in zip(t['planet_mass_units'],t['distance_units'])]==force
 assert [Fraction(m,r*r*r)for m,r in zip(t['planet_mass_units'],t['distance_units'])]==gradient
 d=data['imaging'];allowed=[]
 for label,sep,pc,contrast in zip(d['candidates'],d['projected_separation_AU'],d['distance_pc'],d['planet_star_contrast']):
  # One AU at one pc subtends one arcsecond; both limits apply independently.
  if Fraction(sep,pc)>Fraction(15,100)and contrast>=1e-8:allowed.append(label)
 assert allowed==detectable

@pytest.mark.parametrize('variant,period,radius_ratio,rv_period,rv_semiamp',[(1,4,Fraction(1,10),4,10),(2,6,Fraction(1,5),8,20),(3,8,Fraction(3,10),12,30)])
def test_light_curve_and_stellar_motion_are_distinct_observables(variant,period,radius_ratio,rv_period,rv_semiamp):
 d=datasets(variant)
 assert Fraction(str(d['transit']['depth']))==radius_ratio**2
 assert d['transit']['period_days']==period
 assert d['rv']['period_days']==rv_period and d['rv']['semi_amplitude_m_s']==rv_semiamp
 # A velocity amplitude is not a radius, and transit and RV periods need not
 # match across independent synthetic exercises. Never merge them as one measured system.
 assert 'Synthetic'in d['rv']['note']and 'Synthetic'in d['transit']['note']

def test_course_stored_keys_agree_with_independent_scaling():
 # g scales as M/R², not as M/R; escape speed follows sqrt(M/R).
 assert Fraction(3,3**2)==Fraction(1,3)
 c=draft('atmospheres')['checks'][0]
 assert c['choices'][c['correct_index']]=='It is one-third as large'
 # A temperature factor is the fourth root of absorbed-flux factor.
 assert 4**4==256
 c=draft('radiation')['checks'][1]
 assert c['choices'][c['correct_index']]=='4 times'
 c=draft('venus')['checks'][0]
 assert c['choices'][c['correct_index']]=='(1/2)^(1/4), the fourth root of one-half'
 # Kepler at fixed dominant primary: T² ratio = a³ ratio.
 assert 8**2==4**3
 c=draft('orbits-tides')['checks'][1]
 assert c['choices'][c['correct_index']]=='8'
 # Imaging contrast below the floor must not pass, regardless of separation.
 assert 'Only B is detectable'in draft('exoplanets')['transfer']['prompt']

@pytest.mark.parametrize('variant',[1,2,3])
def test_equilibrium_figures_and_exam_training_separation(variant):
 d=datasets(variant)['energy']
 assert all(t**4==f for f,t in zip(d['absorbed_flux_ratio'],d['temperature_ratio']))
 assert d['show_temperature']==(variant==1)
 assert datasets(variant)['spectra']['observed_templates']==[['Template W','Template M'],['Template W'],['Template M']][variant-1]
 assert len({json.dumps(datasets(v),sort_keys=True)for v in[1,2,3]})==3
