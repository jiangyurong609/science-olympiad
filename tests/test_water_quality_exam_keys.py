"""Check exact numeric precision and independent mass-balance derivations."""
import json
from fractions import Fraction
from pathlib import Path
from app.services.water_quality_content import datasets


def papers():return json.loads(Path('data/review/water-quality-2027/exams.json').read_text())['tests']


def test_written_weights_and_device_credit_stay_separate():
    for t in papers():
        assert t['duration_minutes']==50 and t['strict_timer']
        assert len(t['items'])==60
        assert [sum(i['points']for i in t['items']if i['section'].startswith(s))for s in['Part I ·','Part II ·','Part III']]==[30,30,30]
        assert t['profile']['physical_device_points_awarded_online']==0
        assert sum(i['points']==3 for i in t['items'])==15
    groups=[{i['spec']['rule_group']for i in t['items']if i['spec'].get('rule_group')}for t in papers()]
    assert len(groups[0])==len(groups[1])==15 and len(groups[0]|groups[1])==23


def test_numeric_keys_and_rounding_do_not_accept_the_next_incorrect_digit():
    for v,t in enumerate(papers(),1):
        by={i['position']:i for i in t['items']}
        table=datasets(v+1)['monitoring']['rows']
        nitrate=Fraction(str(table[0][2]));flow=Fraction(str(table[-1][2]))
        # mg/L × m³/s ×1000 L/m³ ÷1000 mg/g gives g/s.
        load=nitrate*flow*1000/1000
        assert Fraction(by[52]['answer'])==load
        assert by[52]['tolerance']==0.05
        initial=Fraction('8.4');final=Fraction('4.2'if v==1 else'3.6');dilution=3 if v==1 else 4
        assert Fraction(by[57]['answer'])==(initial-final)*dilution
        assert by[57]['tolerance']==0.05
        stock=(Fraction(4)*500/10)if v==1 else(Fraction(5)*750/Fraction('12.5'))
        assert Fraction(by[58]['answer'])==stock
        assert by[58]['tolerance']==(0.05 if v==1 else 0.5)
    by={i['position']:i for i in papers()[1]['items']}
    assert Fraction(by[51]['answer'])==Fraction(3,4)and by[51]['tolerance']==0.005


def test_photo_topics_cannot_disclose_the_intended_organism_before_submission():
    for t in papers():
        for i in t['items']:
            if not i['spec'].get('rule_group'):continue
            assert i['topic']=='water_reef_identification'
            assert i['coaching_topic'].startswith('water_id_')
            assert all(a['label']==a['alt']=='Reef organism photograph'for a in i['assets'])
