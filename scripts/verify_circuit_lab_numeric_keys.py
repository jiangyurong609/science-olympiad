"""Independent arithmetic from the declared student-visible Circuit Lab inputs."""
import json
from decimal import Decimal as D
from app.services.circuit_lab_content import FOLDER
from scripts.review_rm_course_bridge import digest

def derive(v,kind):
 if v==1:
  if kind=='charge-fields':return D('9e9')*D('2e-9')*D('5e-9')/D('.10')**2*10**6
  if kind=='current-voltage':return D('.018')/3*1000
  if kind=='resistors':return D(10)*1000*D('1.05')/1000
  if kind=='series-schematics':return D(150)+300
  if kind=='parallel-networks':return D(9)/(150+D(300)*450/(300+450))*1000
  if kind=='power-energy':return D('3.6')*D('1.5')/(D(5)*1*D('.75'))
  if kind=='diodes-leds':return(D(6)-2)/D('.010')
  if kind=='combinational':return D(int('1101',2)+int('0110',2))
  if kind=='meters-breadboards':return D(4)*4/(12-4)
 else:
  if kind=='charge-fields':return D(18)*2/3**2
  if kind=='current-voltage':return D('2.4')/12/40*1000
  if kind=='resistors':return D('.12')*3/2
  if kind=='series-schematics':return D(15)/(200+400)*1000
  if kind=='parallel-networks':
   before=D(15)/(200+D(400)*600/(400+600));after=D(15)/(200+400);return(before-after)/before*100
  if kind=='power-energy':return D(12)/(D(9)*2*D('.75'))*100
  if kind=='diodes-leds':return 2*(D(9)-3)/300*1000
  if kind=='combinational':return D(sum((a+b+c)>=2 for a in [0,1] for b in [0,1] for c in [0,1]))
  if kind=='meters-breadboards':
   lower=D(100)*100/(100+100);return D(12)*lower/(100+lower)
 raise ValueError((v,kind))

def main():
 suite=json.load(open(FOLDER/'exams.json'));rows=[]
 for t in suite['tests']:
  v=int(t['test_id'].rsplit('-',1)[1])
  for i in t['items']:
   if i['question_type']!='numeric':continue
   result=derive(v,i['kind']);assert abs(result-D(str(i['answer'])))<=D(str(i['tolerance'])),(t['test_id'],i['position'],result)
   rows.append({'test_id':t['test_id'],'position':i['position'],'topic':i['kind'],'visible_stem':i['stem'],'independently_derived':str(result),'authored_answer':i['answer'],'passed':True})
 assert len(rows)==18
 (FOLDER/'numeric-key-verification.json').write_text(json.dumps({'suite_sha256':digest(suite),'all_passed':True,'checks':rows},indent=2)+'\n');print(json.dumps({'numeric_keys_verified':len(rows)}))
if __name__=='__main__':main()
