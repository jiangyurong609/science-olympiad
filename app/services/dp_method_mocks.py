"""Immutable working-credit editions of the six reviewed freshwater papers.

Recompute every changed key independently from the committed scenario parameters.
Never regenerate figures or edit an existing paper's snapshots or student work.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import re
from pathlib import Path

from app.services import dp_exam_profile as profile

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'data/review/dp-coach-2027/tests.json'
SPEC_PATH = ROOT / 'data/review/dp-method-2027/tests.json'
OLD_EXAMS = {'mock-4': 471, 'mock-5': 472, 'mock-6': 473,
             'revised-1': 468, 'revised-2': 469, 'revised-3': 470}
INSTRUCTIONS = (
    "50-minute Earth's Fresh Waters practice for up to two students. "
    "One binder of any size and two Class II calculators are permitted. "
    "Show working and units on calculation questions that request them: each stated step earns one point. "
    "Other numeric fields score the final answer. Written explanations receive rubric-based partial credit. "
    "You can move between questions until the server deadline. "
    "Timing and difficulty are editorial estimates pending timed student-pair trials."
)


def workings(template, p):
    """Independent equations, substitution and SI/output units for each calculation."""
    if template == 'residence':
        x = p['volume_km3'] / p['outflow_km3_yr']
        method, work, unit = 'Residence time = lake volume / steady outflow', f"{p['volume_km3']} / {p['outflow_km3_yr']}", 'years'
    elif template == 'porosity':
        x = 100 * p['v_void_cm3'] / p['v_total_cm3']
        method, work, unit = 'Porosity = 100 * pore volume / total volume', f"100 * {p['v_void_cm3']} / {p['v_total_cm3']}", '%'
    elif template == 'drainage_density':
        x = p['stream_length_km'] / p['area_km2']
        method, work, unit = 'Drainage density = total channel length / basin area', f"{p['stream_length_km']} / {p['area_km2']}", 'km/km^2'
    elif template == 'infiltration':
        x = max(0, p['rain_mm'] - p['capacity_mm_h'] * p['hours'])
        method, work, unit = 'Runoff depth = rainfall depth minus infiltration capacity multiplied by storm duration, bounded below by zero under the stated constant-intensity assumption', f"{p['rain_mm']} - {p['capacity_mm_h']} * {p['hours']}", 'mm'
    elif template == 'darcy_flow':
        x = p['K_m_day'] * p['dH_m'] / p['L_m'] * p['A_m2']
        method, work, unit = 'Darcy discharge Q = K * (head loss / flow-path length) * cross-sectional area', f"{p['K_m_day']} * ({p['dH_m']} / {p['L_m']}) * {p['A_m2']}", 'm^3/day'
    elif template == 'seepage':
        x = p['K_m_day'] * p['i'] / p['n']
        method, work, unit = 'Average linear seepage velocity = hydraulic conductivity * hydraulic gradient / effective porosity', f"{p['K_m_day']} * {p['i']} / {p['n']}", 'm/day'
    elif template == 'head_gradient':
        x = (p['h_up_m'] - p['h_down_m']) / p['distance_m'] * 1000
        method, work, unit = 'Hydraulic gradient = head loss / distance; multiply m/m by 1000 for m/km', f"({p['h_up_m']} - {p['h_down_m']}) / {p['distance_m']} * 1000", 'm/km'
    elif template == 'depletion':
        x = p['area_km2'] * p['drop_m'] * p['specific_yield']
        method, work, unit = 'Water removed = affected area * water-table decline * specific yield; km^2*m gives million m^3', f"{p['area_km2']} * {p['drop_m']} * {p['specific_yield']}", 'million m^3'
    elif template == 'float_gauging':
        x = p['coef'] * p['distance_m'] / p['time_s'] * p['width_m'] * p['depth_m']
        method, work, unit = 'Discharge = corrected mean velocity * area; mean velocity = float distance/time times correction factor; area = width * depth', f"{p['coef']} * ({p['distance_m']} / {p['time_s']}) * ({p['width_m']} * {p['depth_m']})", 'm^3/s'
    elif template == 'manning':
        radius = p['width_m'] * p['depth_m'] / (p['width_m'] + 2*p['depth_m'])
        x = radius**(2/3) * math.sqrt(p['slope']) / p['n']
        method = 'Manning velocity = R^(2/3) * sqrt(S) / n, with R = width * depth / (width + 2*depth)'
        work = f"R = {p['width_m']} * {p['depth_m']} / ({p['width_m']} + 2 * {p['depth_m']}) = {radius:.8g} m; v = {radius:.8g}^(2/3) * sqrt({p['slope']}) / {p['n']}"
        unit = 'm/s'
    elif template == 'rational':
        # Exact unit conversion, not a prematurely rounded 0.278 coefficient.
        x = p['C'] * p['i_mm_h'] * p['A_km2'] / 3.6
        method, work, unit = 'Rational-method peak discharge = C * rainfall intensity * area / 3.6 for mm/h and km^2 to m^3/s', f"{p['C']} * {p['i_mm_h']} * {p['A_km2']} / 3.6", 'm^3/s'
    elif template == 'risk_years':
        x = 100 * (1 - (1 - 1/p['T_years'])**p['n_years'])
        method, work, unit = 'Chance of at least one exceedance = 1 minus chance of no exceedance in all independent years: 1-(1-1/T)^N', f"100 * (1 - (1 - 1/{p['T_years']})^{p['n_years']})", '%'
    elif template == 'lake_budget':
        x = (p['inflow_Mm3']-p['outflow_Mm3']) / p['area_km2'] * 1000 + p['precip_mm']-p['evap_mm']
        method, work, unit = 'Signed lake-level change = (stream inflow - outlet outflow)/lake area + precipitation - evaporation, with volume/area converted to depth', f"({p['inflow_Mm3']} - {p['outflow_Mm3']}) / {p['area_km2']} * 1000 + {p['precip_mm']} - {p['evap_mm']}", 'mm'
    else:
        raise ValueError('No independent method for ' + template)
    return {'unrounded_result': x, 'method': method, 'substitution': work, 'unit': unit}


def convert(item):
    spec = item['spec']
    work = workings(spec['template'], spec['params'])
    x = work['unrounded_result']
    old_x = abs(x) if item['ask'] == 'lake_budget' else x
    if not math.isclose(old_x, float(item['key_value']), abs_tol=1e-7):
        raise ValueError(f"Independent oracle mismatch at {item['position']}: {old_x} vs {item['key_value']}")
    d = item['decimals']
    result = f"{x:.{d}f} {work['unit']}"
    stem = item['stem'].split(' Give the number only')[0]
    if item['ask'] == 'lake_budget':
        p = spec['params']
        stem = (f"In one year a lake of {p['area_km2']} km^2 receives {p['inflow_Mm3']} million m^3 from streams "
                f"and loses {p['outflow_Mm3']} million m^3 through its outlet. Direct precipitation is {p['precip_mm']} mm "
                f"and evaporation is {p['evap_mm']} mm. Assume no seepage and a constant lake area. "
                "Calculate the annual lake-level change and state whether it rose or fell. "
                "(1 million m^3 over 1 km^2 is 1000 mm.)")
        stem = stem.replace('(give the size of the change, whether the lake rose or fell)', '(state whether the level rose or fell)')
        result += ' (' + ('rose' if x > 0 else 'fell' if x < 0 else 'unchanged') + ')'
    # Formula lookup/selection is part of a binder event; leave physical assumptions and definitions.
    stem = stem.replace(" Use Darcy's law, Q = K x (dH / L) x A.", '')
    stem = re.sub(r'The rational method estimates peak runoff as Q = C x i x A / 3.6, where Q is in m\^3/s, i is rainfall intensity in mm/h and A is the drainage area in km\^2\. For', 'Use the rational method to estimate peak runoff. For', stem)
    stem = stem.replace('The average linear (seepage) velocity is v = K x i / n. ', '').replace('What is v?', 'What is the average linear seepage velocity, v?')
    points = int(item['points'])
    assert points in {2, 3}
    criteria = [f"State a valid relationship symbolically or explain it in words: {work['method']}. {'A numerical expression alone is reserved for the substitution point and does not meet this relationship-explanation criterion.' if points == 3 else 'An equivalent correct numerical setup also earns this point.'} Do not infer a relationship from a bare final answer."]
    if points == 3:
        criteria.append(f"Substitute the supplied quantities with consistent units: {work['substitution']}. Equivalent SI conversion earns this point even if subsequent arithmetic is wrong. Do not infer substitution from a bare result or a formula without values.")
    tolerance = 0.5 * 10**(-d) + 1e-8
    criteria.append(f"Give the correct final result with units: {result}; unrounded value {x:.12g}, tolerance ±{tolerance:.12g} in {work['unit']}. Accept equivalent units, scientifically appropriate extra precision{'; for this lake-level task, accept either a signed change or an explicit rise/fall' if item['ask'] == 'lake_budget' else ''}. This point is independent of method; a bare correct result WITH units earns this point only.")
    scoring = '1 point for the relationship in symbols or words; ' if points == 3 else '1 point for a valid setup; '
    scoring += ('1 for correct substitution/conversion; ' if points == 3 else '') + '1 for the result with units.'
    stem += f" Show your working and units. {scoring} Report the result in {work['unit']}, to {d} decimal {'place' if d == 1 else 'places'} (extra precision or equivalent units accepted)."
    reference = f"{work['method']}. {work['substitution']} = {result}."
    item.update(question_type='short_answer', stem=stem, answer=reference, accepted=[reference],
                rubric=scoring + ' Award each point independently; an arithmetic slip does not erase valid preceding work. Correct equivalent methods and units earn credit.',
                rubric_criteria=criteria, method_credit=True, tolerance=tolerance, key_value=x, key_text=result,
                explanation=reference, estimated_seconds=70,
                grading_context={'verified_calculation': {**work, 'params': spec['params'], 'rounding_decimals': d,
                                                        'answer_tolerance': tolerance},
                                 'independent_step_scoring': True})
    return item


def generate_suite():
    suite = copy.deepcopy(json.loads(SOURCE.read_text()))
    suite['meta'].update(generator_version='dp-method-2027-v1', method_credit=True,
                         key_source_path=str(SPEC_PATH.relative_to(ROOT)),
                         benchmark_path='data/review/dp-method-2027/benchmark.json',
                         prior_spec_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                         human_sme_approved=False, student_calibrated=False)
    for t in suite['tests']:
        suffix=t['test_id'].removeprefix('dp-2027-freshwater-')
        t['replaces_exam_id'] = OLD_EXAMS[suffix]
        t['test_id'] += '-working-v1'
        t['instructions'] = INSTRUCTIONS
        t['strict_timer'] = True
        t['description'] = 'Freshwater practice with shared figures and step-by-step calculation credit. 50 minutes; binder and two Class II calculators permitted.'
        for item in t['items']:
            if item['kind'] == 'calc' and item['question_type'] == 'numeric':
                convert(item)
            if item['ask'] == 'coach-hydrologic_cycle-0':
                item['stem'] = 'A catchment water budget leaves a positive residual after measured outputs are subtracted from inputs. Explain how storage could cause this residual, and give one measurement-related alternative.'
                item['answer'] = 'Storage may have increased. Alternatively, an output may have been omitted or underestimated, or an input overestimated, leaving an apparent positive residual.'
                item['accepted'] = [item['answer']]
                item['explanation'] = item['answer']
                item['rubric_criteria'] = ['State that storage may have increased (positive change in stored water).', 'Give one appropriately directed alternative: an unmeasured/underestimated output or an overestimated input. A generic unmeasured flux with no direction is insufficient.']
                item['rubric'] = '2 points: 1 for increased storage; 1 for one appropriately directed measurement/omission alternative. Accept equivalent reasoning.'
            if item['ask'] == 'coach-lakes-2':
                item['stem'] = 'A crescent-shaped lake lies on a floodplain near a meandering river but is no longer connected to the active channel. Explain a likely formation process and cite observations supporting your interpretation.'
                item['answer'] = 'A meander cutoff can form an oxbow lake: the river takes a shorter route across a meander neck and sediment can seal the former bend, isolating it. The crescent shape and floodplain position near the meandering channel support this interpretation.'
                item['accepted'] = [item['answer']]
                item['explanation'] = item['answer']
                item['rubric_criteria'] = ['Explain meander cutoff and isolation of the old bend: the river takes a shorter route across the neck, leaving/sealing off the bend. Merely naming oxbow without a process is insufficient.', 'Cite the curved/crescent shape and floodplain position near the meandering river (or equivalent linked observations) as evidence.']
                item['rubric'] = '2 points: 1 for cutoff/isolation process; 1 for linked observational evidence. Award independently.'
            if item['ask'] == 'ice_residence':
                item['ask'] = 'aquifer_residence'
                item['stem'] = 'Explain why groundwater in a large aquifer can have a longer residence time than water in a river. Relate storage and outflow, then give a physical reason for slow groundwater turnover.'
                item['answer'] = "An aquifer may store a large volume relative to its discharge, giving a long storage-to-outflow timescale. Slow movement through small or poorly connected pore spaces, or long flow paths, can limit groundwater turnover relative to a river. This is a bulk timescale, not the age of every molecule."
                item['accepted'] = [item['answer']]
                item['explanation'] = item['answer']
                item['rubric_criteria'] = ['Relate longer residence time to a larger stored volume relative to outflow, or equivalent V/Q reasoning.', 'Give a physical reason for slow turnover: low permeability, small/poorly connected pores, slow groundwater velocity, or a long flow path. Any one valid reason suffices.']
                assert item['points'] == 2
                item['rubric'] = '2 points: 1 for storage relative to outflow, 1 for a valid physical reason for slower turnover. Do not require groundwater always to be old.'
            if item['kind'] == 'calc' and item['ask'] == 'manning':
                item['section'] = 'Open-channel flow (3.f.iii)'
            if item['kind'] == 'aquifer' and item['question_type'] == 'single_choice':
                item['rubric'] = 'Select the scientifically correct keyed choice: ' + str(item['answer'])
            if item['ask'] in {'coach-hydrologic_cycle-0', 'coach-lakes-2', 'aquifer_residence'}:
                item['key_value'] = item['answer']
                item['key_text'] = item['answer']
                if item['ask'] == 'aquifer_residence':
                    item['concept_id'] = 'groundwater_residence_time'
                    item['spec']['concept_id'] = 'groundwater_residence_time'
            if item['kind'] == 'drawdown' and item['ask'] == 'outside_cone':
                item['stem'] = item['stem'].replace('lie outside the cone of depression (no drawdown)', 'show no drawdown during pumping')
            if item['kind'] == 'sedstruct' and item['question_type'] == 'single_choice':
                item['rubric'] = f"Award {item['points']:g} points for {item['answer']}; zero for the other choices."
            if item['kind'] == 'crossrose':
                item['stem'] = item['stem'].replace('Foresets dip in the direction the current flowed. ', '')
            if item['kind'] == 'aquifer' and item['ask'] == 'explain_flow':
                wells = item['grading_context']['data']['wells']
                well = next(w for w in wells if w['level'] > w['ground'])
                item['rubric_criteria'] = [f"Identify {well['name']} as the flowing well.",
                    f"Compare this well's water-level elevation {well['level']} m with ground elevation {well['ground']} m and state that water level is higher. Accept equivalent units.",
                    'Explain that confined-aquifer potentiometric head/pressure can raise water above the ground surface, allowing flow without pumping.']
                item['rubric'] = '3 points: 1 for the well name, 1 for the numerical head-versus-ground comparison, 1 for the confined-head/pressure explanation. Award each independently.'
            if item['ask'] == 'most_sinuous' and item['kind'] == 'sinuosity':
                item['choices'] += [f'Reach {c}' for c in 'ABCDE' if f'Reach {c}' not in item['choices']]
            if item['ask'] == 'coach-groundwater-4':
                item['stem'] = 'Assume the river is hydraulically connected to the aquifer. ' + item['stem']
            if item['ask'] == 'explain_inverse' and item['kind'] == 'lakestrat':
                for key in ['stem', 'answer', 'rubric', 'explanation']:
                    item[key] = item[key].replace('bottom temperatures', 'temperatures at 20 m (the deepest measurement)').replace('at the bottom', 'at 20 m').replace('bottom (', '20 m (')
                d = item['grading_context']['data']
                item['rubric_criteria'] = [
                    'Identify January and explain that water colder than 4 C overlies warmer, denser water near 4 C; equivalent explanation of inverse stratification accepted.',
                    f"Quote both January measurements: surface {d['temp_january_c'][0]} C and 20 m {d['temp_january_c'][-1]} C; equivalent units accepted.",
                    f"Quote both July measurements: surface {d['temp_july_c'][0]} C and 20 m {d['temp_july_c'][-1]} C; equivalent units accepted."]
                item['rubric'] = '3 points: 1 for each independent criterion: month with explanation; January temperature pair; July temperature pair.'
                item['accepted'] = [item['answer']]
                item['grading_context']['method_key'] = item['answer']
            # Concentration times discharge is a mass transport rate, not an areal flux.
            for key in ['stem', 'answer', 'rubric', 'explanation']:
                if isinstance(item.get(key), str):
                    item[key] = item[key].replace('mass fluxes', 'mass loads').replace('mass flux', 'mass load').replace('flux = concentration', 'load = concentration').replace('greater flux', 'greater load')
            if item['kind'] == 'calc' and item['ask'] == 'head_gradient':
                item['error_values'] = [[v, 'zero-gradient distractor' if float(str(v).split()[0]) == 0 else 'distance/head inversion; invalid output units' if label == 'inverted' else label] for v, label in item['error_values']]
            item['accepted'] = [a.replace('mass fluxes', 'mass loads').replace('mass flux', 'mass load').replace('greater flux', 'greater load') for a in item['accepted']]
            if item['kind'] == 'load_pair' and item['ask'] == 'higher_load' and item['question_type'] == 'single_choice':
                item['ask'] = 'mass_load_unit'
            item['section'] = ('Open-channel flow (3.f.iii)' if item['kind'] == 'calc' and item['ask'] == 'manning' else profile.TOPIC_LABEL[item['topic']])
        # Avoid a three-answer-position run within a shared-figure MC cluster.
        # This is a presentation choice, not evidence of difficulty calibration.
        for a, b, c in zip(t['items'], t['items'][1:], t['items'][2:]):
            if all(i['question_type'] == 'single_choice' for i in [a,b,c]) and a['scenario'] and a['scenario'] == b['scenario'] == c['scenario'] and a['correct_index'] == b['correct_index'] == c['correct_index']:
                b['choices'] = b['choices'][1:] + b['choices'][:1]
                b['correct_index'] = b['choices'].index(b['answer'])
        t['items'][0]['presentation_context'] = ("Permitted resources: one binder of any size and two Class II calculators. "
            "For calculation questions that request working, show the relationship, substitutions and units; each question states how points are awarded. "
            "Other numeric fields score the final answer. Written explanations can earn partial credit.")
        t['profile'] = profile.summarize(t['items'])
        errors=profile.check_profile(t['profile'])
        if errors: raise ValueError(errors)
        seconds=sum(i['estimated_seconds'] for i in t['items'])
        t['timing_target']={'estimated_work_seconds': seconds, 'review_buffer_seconds': 3000-seconds,
                            'student_calibrated': False, 'basis':'Editorial per-task estimates; original-paper counts describe form, not measured difficulty'}
    return suite


def main():
    SPEC_PATH.parent.mkdir(parents=True, exist_ok=True)
    SPEC_PATH.write_text(json.dumps(generate_suite(), indent=1)+'\n')
    print(json.dumps([{'test_id':t['test_id'], 'method_questions':t['profile']['method_credit_items'],
                       'profile':t['profile'], 'timing':t['timing_target']} for t in json.loads(SPEC_PATH.read_text())['tests']], indent=2))

if __name__ == '__main__': main()
