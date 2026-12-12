"""Small independent calculations using only student-visible questions, never keys."""
import re
from decimal import Decimal
PROTOCOL='student-stem-genetics-computations-v2'

def solve(item):
 stem=item['stem']
 if item['question_type']=='numeric' and 'proofreading'in stem.lower():
  text=stem.lower().replace(',','')
  rate=re.search(r'(\d+(?:\.\d+)?) errors? per (\d+) (?:newly copied )?bases',text)
  counts=re.findall(r'copies (\d+) bases',text)+re.findall(r'in (\d+) copied bases',text)
  if rate and len(counts)==1 and Decimal(rate[2])>0:
   copied=Decimal(counts[0]);errors=Decimal(rate[1]);denominator=Decimal(rate[2]);expected=copied*errors/denominator
   return {'position':item['position'],'correct_index':None,'numeric_answer':float(expected),'answer':f'{float(expected):g}','reasoning':f'Expected residual errors = {copied} copied bases × ({errors} errors / {denominator} bases) = {expected}. An expected count need not be an integer.','ambiguous':False,'method':PROTOCOL+':residual_replication_errors'}
 if item['question_type']!='single_choice' or 'complementary strand'not in stem or '5′ to 3′'not in stem:return None
 strands=re.findall(r'5′-([ACGT]+)-3′',stem)
 if len(strands)!=1:return None
 original=strands[0];complement=original.translate(str.maketrans('ACGT','TGCA'));result=complement[::-1]
 matches=[n for n,c in enumerate(item['choices'])if re.fullmatch(r'5′-\s*'+result+r'\s*-3′',c.strip())]
 if len(matches)!=1:return None
 index=matches[0]
 return {'position':item['position'],'correct_index':index,'numeric_answer':None,'answer':item['choices'][index],'reasoning':f'The original strand is 5′-{original}-3′. Base pairing gives 3′-{complement}-5′. Reversing that explicit character sequence gives 5′-{result}-3′.','ambiguous':False,'method':PROTOCOL}
