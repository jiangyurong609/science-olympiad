"""Independently check the synthetic marine datasets before they support lessons."""
from fractions import Fraction
from app.services.water_quality_content import datasets


def test_calibration_covers_official_range_and_unknowns_interpolate():
    for variant in (1,2,3):
        d=datasets(variant)['salinometer']
        x=d['salt_g_per_100mL'];y=d['exposed_stem_mm']
        assert min(x)==1 and max(x)==10
        # Derive the slope from the supplied endpoint measurements, not the
        # generator's formula, then independently interpolate the unknown.
        slope=Fraction(y[-1]-y[0],x[-1]-x[0])
        intercept=y[0]-slope*x[0]
        unknown=(Fraction(str(d['unknown_exposed_stem_mm']))-intercept)/slope
        assert unknown==[Fraction(9,2),5,Fraction(11,2)][variant-1]
        assert all(intercept+slope*a==b for a,b in zip(x,y))
        assert 'FINAL solution' in d['sampling']
        assert 'no physical device credit' in d['sampling']


def test_nutrient_cases_support_different_evidence_based_inferences():
    for variant in (1,2,3):
        d=datasets(variant)['enrichment'];control,n,p,both=d['relative_growth'];u=d['uncertainty_each']
        clearly_above=lambda value:value-u>control+u
        assert (clearly_above(n),clearly_above(p),clearly_above(both))==[
            (True,False,True),(False,True,True),(False,False,True)][variant-1]


def test_concentration_and_load_are_distinct_in_storm_examples():
    for variant in (1,2,3):
        rows=datasets(variant)['monitoring']['rows'];before,after=map(lambda x:Fraction(str(x)),rows[0][1:])
        q_before,q_after=rows[-1][1:]
        assert after/before==3
        assert after*q_after/(before*q_before)==9
        assert all(len(str(value))<10 for row in rows for value in row[1:])


def test_training_and_exam_records_differ_and_chemistry_is_not_overclaimed():
    records=[datasets(v)for v in (1,2,3)]
    for kind in records[0]:assert len({str(d[kind])for d in records})==3
    for d in records:
        e=d['estuary'];assert all(b>s for s,b in zip(e['surface_salinity_g_kg'],e['bottom_salinity_g_kg']))
        assert d['carbonate']['aragonite_saturation'][-1]<1
        assert 'not a guaranteed dissolution rate' in d['carbonate']['sampling']


def test_reef_counts_require_area_normalization_and_do_not_establish_causation():
    for variant in (1,2,3):
        d=datasets(variant)['reef_survey'];a,b=[Fraction(c,area)for c,area in zip(d['parrotfish_above_20cm'],d['area_m2'])]
        assert (a>b)==(variant==3)
        assert all(0<=x<=100 for x in d['fleshy_algae_cover_pct'])
        assert 'confounders' in d['sampling']
