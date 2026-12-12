from fractions import Fraction
import pytest
from app.services.remote_sensing_content import datasets
from scripts.build_remote_sensing_exam_sections import CLUSTERS


def test_official_weight_and_field_order_are_enforced_before_authoring():
    totals={'concepts':0,'data':0};counts={'concepts':0,'data':0}
    for section,_,_,_,types,points,_ in CLUSTERS:
        assert len(types)==len(points)==5
        assert set(types)<={'single_choice','numeric','short_answer'}
        assert all(isinstance(p,int)and p>0 for p in points)
        assert all(p==1 for t,p in zip(types,points)if t=='numeric')
        assert all(p in {1,2}for t,p in zip(types,points)if t=='single_choice')
        totals[section]+=sum(points);counts[section]+=len(types)
    assert totals=={'concepts':30,'data':70}
    assert counts=={'concepts':25,'data':40}


@pytest.mark.parametrize('variant,expected_cells,elevations,contrast',[
    (1,2,[1000,700],Fraction(127,12)),
    (2,3,[850,400],Fraction(151,12)),
    (3,4,[700,100],Fraction(175,12)),
])
def test_maps_ranges_and_temperatures_derive_independently(variant,expected_cells,elevations,contrast):
    d=datasets(variant);before=d['map']['before'];after=d['map']['after']
    transitions=[(before[r][c],after[r][c])for r in range(6)for c in range(6)if before[r][c]!=after[r][c]]
    assert transitions==[(1,3)]*expected_cells
    cell_area=Fraction(d['map']['cell_m'])**2
    assert expected_cells*cell_area/Fraction(10000)=={1:2,2:Fraction(27,4),3:16}[variant]
    radar=d['radar'];ranges=[Fraction(radar['c_m_per_s'])*Fraction(t,1000000)/2 for t in radar['times_microseconds']]
    assert [radar['reference_altitude_m']-r for r in ranges]==elevations
    assert all(-500<e<9000 for e in elevations)
    t=d['thermal'];built=[];other=[]
    for row in range(4):
        for col in range(4):
            (built if t['land_cover'][row][col]=='Built'else other).append(t['surface_temperature_C'][row][col])
    assert len(built)==4 and len(other)==12
    assert Fraction(sum(built),4)-Fraction(sum(other),12)==contrast


def test_glacier_material_motion_and_boundary_migration_have_opposite_signs():
    for variant in [1,2,3]:
        d=datasets(variant)['earth-change'];years=d['years'][1]-d['years'][0]
        assert years==5
        motion=Fraction(d['feature_positions_m'][1]-d['feature_positions_m'][0],years)
        front=Fraction(d['terminus_positions_m'][1]-d['terminus_positions_m'][0],years)
        assert (motion,front)=={1:(40,-40),2:(70,-50),3:(100,-60)}[variant]


def test_absorption_markers_are_outside_every_schematic_window():
    for variant in [1,2,3]:
        d=datasets(variant)['windows']
        assert all(not any(lo<=w<=hi for lo,hi in d['windows_um'])for w in d['low_transmission_examples_um'])


@pytest.mark.parametrize('variant,count,area,percent',[(2,3,67500,12),(3,4,160000,16)])
def test_land_change_uses_an_independent_footprint_and_correct_denominator(variant,count,area,percent):
    d=datasets(variant);mapping=d['map'];land=d['land-map']
    assert len(mapping['before'])==6 and len(land['before'])==5
    transitions=[(a,b)for old,new in zip(land['before'],land['after'])for a,b in zip(old,new)if a!=b]
    assert len(transitions)==count
    assert transitions.count((1,3))==1
    assert transitions.count((2,3))==count-1
    assert count*land['cell_m']**2==area
    assert Fraction(count,25)*100==percent
    # D1 remains Forest but loses its sole side adjacency when C1 changes.
    assert land['before'][0][3]==land['after'][0][3]==1
    assert land['before'][0][2]==1 and land['after'][0][2]==3
    assert all(land['after'][r][c]!=1 for r,c in [(0,2),(0,4),(1,3)])
