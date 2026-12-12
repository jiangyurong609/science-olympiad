"""Independently derive quantitative keys from supplied populations and figure records."""
import json
from fractions import Fraction
from pathlib import Path
import pytest
from app.services.disease_content import datasets

PAPERS=json.loads(Path('data/review/disease-2027/exams.json').read_text())['tests']

def item(paper,old):
 return next(i for i in PAPERS[paper-1]['items']if i['draft_position_before_condensing']==old)

def assert_key(spec,value):
 assert abs(float(spec['answer'])-float(value))<=spec['tolerance']

@pytest.mark.parametrize('paper',[1,2])
def test_equal_domains_and_figure_derived_keys(paper):
 test=PAPERS[paper-1];data=datasets(paper+1)
 assert len(test['items'])==66 and test['strict_timer']and test['duration_minutes']==50
 assert [sum(i['points']for i in test['items']if i['kind']==k)for k in ['background','investigation','patterns']]==[26]*3
 assert sum(i['question_type']=='short_answer'for i in test['items'])==12
 cohort=data['cohort']['rows'];a,_,n=cohort[0][1:];c,_,m=cohort[1][1:]
 cohort_item=next(i for i in test['items']if i['question_type']=='numeric'and 'cohort'in i['grading_context']['figure_data'])
 assert_key(cohort_item,100*Fraction(a,n)if paper==1 else Fraction(a,n)/Fraction(c,m))
 rows=data['case_control']['rows'];a,b=rows[0][1:];c,d=rows[1][1:]
 assert_key(next(i for i in test['items']if i['question_type']=='numeric'and 'case_control'in i['grading_context']['figure_data']),Fraction(a*d,b*c))
 matrix=data['molecular']['snp_distances']
 assert_key(next(i for i in test['items']if i['question_type']=='numeric'and 'molecular'in i['grading_context']['figure_data']),Fraction(matrix[0][3],matrix[0][2]))
 low,high=(3,5)if paper==1 else(4,6)
 cases=[r for r in data['line_list']['rows']if r[1]in 'ABC'and low<=int(r[2])<=high and r[3:5]==['yes','yes']and r[5]=='positive']
 assert_key(next(i for i in test['items']if i['question_type']=='numeric'and 'line_list'in i['grading_context']['figure_data']),len(cases))
 for i in test['items']:
  if i['question_type']=='short_answer':assert len(i['rubric_criteria'])==2


def test_exact_time_interval_intersections():
 a=max(3-3,5-3);b=min(3-1,5-1);assert a==b==2
 assert_key(next(i for i in PAPERS[0]['items']if i['question_type']=='numeric'and 'intersection'in i['stem']),a)
 a=max(13-8,10-8);b=min(10-4,13-4);assert (a,b)==(5,6)
 assert_key(next(i for i in PAPERS[1]['items']if i['question_type']=='numeric'and 'earliest hour'in i['stem']),a)


def test_incidence_uses_initially_disease_free_population_and_person_time():
 data=datasets(2)['frequency']
 questions=[i for i in PAPERS[0]['items']if i['question_type']=='numeric'and 'frequency'in i['grading_context']['figure_data']]
 incidence=next(i for i in questions if 'incidence proportion'in i['stem'])
 rate=next(i for i in questions if 'incidence rate'in i['stem'])
 assert_key(incidence,Fraction(100*data['new_cases'],data['population']-data['existing_cases']))
 assert_key(rate,Fraction(1000*data['new_cases'],data['person_years']))
