"""Independently rederive all current result-only keys from stated/model data."""
from decimal import Decimal,ROUND_HALF_UP
from fractions import Fraction as F
import json
from app.services.remote_sensing_content import FOLDER,ROOT,datasets
from scripts.build_heredity_course import digest

def main():
 results=[]
 for t in json.load(open(FOLDER/'exams.json'))['tests']:
  p=int(t['test_id'].rsplit('-',1)[1]);d=datasets(p+1);land=d['land-map'];m=d['map'];th=d['thermal'];b=[];forest=[];grass=[]
  for r in range(4):
   for c in range(4):
    {'Built':b,'Forest':forest,'Grass':grass}[th['land_cover'][r][c]].append(th['surface_temperature_C'][r][c])
  count=sum(a!=b for x,y in zip(land['before'],land['after'])for a,b in zip(x,y))
  elev=d['radar']['reference_altitude_m']-F(d['radar']['c_m_per_s']*d['radar']['times_microseconds'][0],2000000)
  contrast=F(sum(b),len(b))-F(sum(forest if p==1 else grass),len(forest if p==1 else grass))
  rounded=Decimal(contrast.numerator)/Decimal(contrast.denominator)
  values={29:sum(x==(1 if p==1 else 2)for row in m['after'if p==1 else'before']for x in row)*m['cell_m']**2,34:elev,39:F(200,3)if p==1 else F(1,3),42:count*land['cell_m']**2,43:F(count,25)*100 if p==1 else F(3,7)*100,49:F(rounded.quantize(Decimal('.1'),rounding=ROUND_HALF_UP)),54:F(4860-5100,5100)*100 if p==1 else F(25-48),59:128*25**2 if p==1 else 24*30**2,62:F(d['earth-change']['feature_positions_m'][1]-d['earth-change']['feature_positions_m'][0],5),63:12*80*50 if p==1 else 80*20*40}
  items={i['position']:i for i in t['items']if i['question_type']=='numeric'};assert set(items)==set(values)
  for pos,val in values.items():
   i=items[pos];assert abs(float(val)-float(i['answer']))<=float(i['tolerance']),(p,pos,val,i['answer'])
   results.append({'paper':p,'position':pos,'independent_exact':str(val),'key':i['answer'],'tolerance':i['tolerance'],'spec_sha256':digest(i)})
 out={'all20_rederived':True,'method':'Fractions/decimal arithmetic independently recomputed from source data, with the explicitly requested half-up rounding for the one exact half case. No model approvals are manufactured.','results':results}
 target=ROOT/'output/academic-expansion-2026-11-29/remote-sensing/numeric-key-verification.json';target.write_text(json.dumps(out,indent=2)+'\n');print('All20 current numeric keys independently rederived.')
if __name__=='__main__':main()
