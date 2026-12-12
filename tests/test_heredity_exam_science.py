"""Regression checks for errors found by independent review, not author-model assertions."""
import json,re
from pathlib import Path
import pytest
from app.services.heredity_content import datasets
from scripts.release_heredity_exams import validate_exam

SUITE=json.loads(Path('data/review/heredity-2027/exams.json').read_text())


def item(paper,position):return SUITE['tests'][paper-1]['items'][position-1]


def test_each_regional_paper_is_balanced_and_written_methods_have_separate_credit():
 for paper in SUITE['tests']:
  validate_exam(paper)
  assert sum(i['question_type']=='short_answer'for i in paper['items'])==12
  assert all(i['points']==1 for i in paper['items']if i['question_type']=='numeric')
  assert all(not i['rubric_criteria']for i in paper['items']if i['question_type']=='single_choice')
  assert not any(re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f]',i['stem'])for i in paper['items'])


def test_splicing_key_joins_the_actual_exons_without_an_extra_base():
 dna=datasets(2)['transcription']['coding_5to3']
 rna=''.join(base for base in dna if base.isupper()).replace('T','U')
 assert rna=='AUGGAAGGUUAA'
 assert rna in item(1,52)['answer']
 assert 'AUGGAAAGGUUAA'not in json.dumps(item(1,52))


def test_reverse_primer_is_the_reverse_complement_of_the_specified_binding_region():
 top='AACGTTGCACTGATCCGTAAGTCCGATG'
 selected=top[21:27]
 expected=selected.translate(str.maketrans('ACGT','TGCA'))[::-1]
 assert selected=='TCCGAT' and expected=='ATCGGA'
 assert expected in item(2,78)['answer'] and top[3:9]=='GTTGCA'
 assert 'GTTGCA' in item(2,78)['answer']


@pytest.mark.parametrize('paper,position,expected',[
 (1,3,1-(3/4)*(1/2)),(1,4,2/3),(1,5,(1/2)**9),(1,7,(1/2)*(1/2)),(1,9,(1/2)*(1/2)),
 (1,17,14*2),(1,32,2400000*2/1000000),(1,43,60/20),(1,55,(2*210+160)/(2*400)),
 (1,56,2*.4*.6),(1,60,.85*.3+.15*.7),(1,62,(1/10000)**.5),(1,75,3*2**4),
 (2,3,1-(3/4)**4),(2,4,1),(2,7,.5),(2,9,.5*.25),(2,17,14*2),(2,32,2000000*2/800000),
 (2,43,30/3),(2,56,.3-2*.3*.7),(2,60,.7*.5+.3*.2),(2,62,(1/2500)**.5),(2,75,3*2**5)])
def test_numeric_keys_match_independent_calculations(paper,position,expected):
 i=item(paper,position);assert abs(float(i['answer'])-expected)<=i['tolerance']
