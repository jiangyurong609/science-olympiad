"""Original low-voltage Circuit Lab teaching figures; exam variants use other values."""
import base64,hashlib,threading
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Circle
ROOT=Path(__file__).resolve().parents[2];FOLDER=ROOT/'data/review/circuit-lab-2027';LOCK=threading.Lock()
def values(v):return {'voltage':[12,9,15][v],'R1':[100,150,200][v],'R2':[200,300,400][v],'R3':[300,450,600][v]}
def draw(kind,v,path):
 d=values(v);fig,ax=plt.subplots(figsize=(8.5,4.8),dpi=150);ax.set(xlim=(-1,10),ylim=(-.8,5.7));ax.axis('off')
 def wire(xs,ys):ax.plot(xs,ys,color='#253b34',lw=2,zorder=1)
 def resistor(x,y,label):
  ax.add_patch(Rectangle((x,y-.22),1.3,.44,ec='#253b34',fc='white',lw=2,zorder=2));ax.text(x+.65,y+.42,label,ha='center',fontsize=11)
 if kind in ['series','parallel','mixed','meters']:
  wire([0,0,8,8,0],[1,4,4,1,1]);ax.add_patch(Circle((0,2.5),.45,ec='#253b34',fc='white',lw=2,zorder=2));ax.text(0,2.5,'DC',ha='center',va='center');ax.text(-.55,2.95,'+',ha='center');ax.text(-.55,2.05,'−',ha='center');ax.text(.6,2.5,str(d['voltage'])+' V',fontsize=11)
  if kind in ['series','meters']:
   resistor(2,4,'R1 = '+str(d['R1'])+' Ω');resistor(5,4,'R2 = '+str(d['R2'])+' Ω')
   if kind=='meters':
    wire([2,2,3.3,3.3],[4,5,5,4]);ax.add_patch(Circle((2.65,5),.28,ec='#253b34',fc='white',zorder=3));ax.text(2.65,5,'V',ha='center',va='center')
  else:
   wire([4,4],[1,4]);resistor(4-.65,2.5,'R2 = '+str(d['R2'])+' Ω')
   # Vertical branch resistor: rotate the standard IEC rectangle into the branch.
   ax.patches[-1].remove();ax.add_patch(Rectangle((3.78,1.85),.44,1.3,ec='#253b34',fc='white',lw=2,zorder=2))
   ax.text(5,2.5,'R2 = '+str(d['R2'])+' Ω',fontsize=11);ax.texts[-2].remove()
   wire([8,8],[1,4]);ax.add_patch(Rectangle((7.78,1.85),.44,1.3,ec='#253b34',fc='white',lw=2,zorder=2));ax.text(8.35,2.5,'R3 = '+str(d['R3'])+' Ω',fontsize=11)
   if kind=='mixed':resistor(1.5,4,'R1 = '+str(d['R1'])+' Ω')
   for x in [4,8]:
    for y in [1,4]:ax.plot(x,y,'o',color='#253b34',ms=5)
  ax.set_title('Ideal DC '+kind+' circuit · wires have negligible resistance',fontsize=13)
 elif kind=='kirchhoff':
  wire([0,0,8,8,0],[1,4,4,1,1]);wire([4,4],[1,4])
  for x,label,upper,lower in [(0,'12.0 V','+','−'),(8,'6.0 V','−','+')]:
   ax.add_patch(Circle((x,2.5),.45,ec='#253b34',fc='white',lw=2,zorder=2));ax.text(x,2.5,'DC',ha='center',va='center');ax.text(x+.65,2.95,upper,fontsize=13);ax.text(x+.65,2.05,lower,fontsize=13);ax.text(x-.65,2.5,label,ha='right',fontsize=11)
  resistor(1.5,4,'R2 = 200 Ω');resistor(5.3,4,'R3 = 300 Ω');ax.add_patch(Rectangle((3.78,1.85),.44,1.3,ec='#253b34',fc='white',lw=2,zorder=2));ax.text(3.45,2.5,'R1 = 100 Ω',ha='right',fontsize=11)
  ax.text(1.7,1.6,'x clockwise',ha='center',fontsize=11);ax.text(6.2,1.6,'y clockwise',ha='center',fontsize=11)
  for a,b in [((.8,4),(1.3,4)),((4.5,4),(5.1,4)),((4.5,3.2),(4.5,2.2))]:ax.annotate('',xy=b,xytext=a,arrowprops={'arrowstyle':'->','lw':2,'color':'#38785b'})
  ax.text(4.65,2.7,'x − y',fontsize=11)
  for x in [0,4,8]:
   for y in [1,4]:ax.plot(x,y,'o',color='#253b34',ms=5)
  ax.set_title('State/Nationals · ideal two-loop DC model',fontsize=13)
 elif kind=='logic':
  ax.text(.1,4,'A',fontsize=13);ax.text(.1,2,'B',fontsize=13)
  if v==2:
   wire([.5,5],[4,4]);wire([.5,2],[2,2]);ax.add_patch(Rectangle((2,1.4),1.5,1.2,fc='#e3eee6',ec='#253b34',lw=2));ax.text(2.75,2,'NOT',ha='center',va='center',fontsize=13);wire([3.5,4.2,4.2,5],[2,2,3.3,3.3]);ax.add_patch(Rectangle((5,3),2,1.6,fc='#e3eee6',ec='#253b34',lw=2));ax.text(6,3.8,'AND',ha='center',va='center',fontsize=13);wire([7,9.3],[3.8,3.8])
  else:
   wire([.5,3],[4,4]);wire([.5,1.6,1.6,3],[2,2,3.3,3.3]);ax.add_patch(Rectangle((3,3),2,1.6,fc='#e3eee6',ec='#253b34',lw=2));ax.text(4,3.8,'AND'if v==0 else'OR',ha='center',va='center',fontsize=13);wire([5,7],[3.8,3.8]);ax.add_patch(Rectangle((7,3),1.5,1.6,fc='#e3eee6',ec='#253b34',lw=2));ax.text(7.75,3.8,'NOT',ha='center',va='center',fontsize=13);wire([8.5,9.3],[3.8,3.8])
  ax.text(9.5,3.8,'Y',va='center',fontsize=13);ax.set_title('Two-input combinational circuit · labelled functional blocks')
 elif kind=='breadboard':
  for row in range(1,7):
   ax.text(0,row*.65,str(row),va='center')
   for col,label in enumerate('abcde fghij'.replace(' ','')):
    x=1+col*.7+(.6 if col>=5 else 0);ax.plot(x,row*.65,'o',mfc='white',mec='#253b34',ms=7)
    if row==6:ax.text(x,4.45,label,ha='center')
   wire([1,3.8],[row*.65,row*.65]);wire([5.1,7.9],[row*.65,row*.65])
  ax.text(4.45,2.3,'gap',rotation=90,ha='center');ax.text(4.5,-.35,'Each horizontal group of five is connected. No power rails shown.',ha='center',fontsize=11);ax.set_title('Specified solderless breadboard map · one possible internal layout')
 else:raise ValueError(kind)
 fig.tight_layout();fig.savefig(path,metadata={'Software':'Fieldstone original Circuit Lab model'});plt.close(fig)
def asset(kind,v=0,private=False):
 folder=FOLDER/'figure-candidates'if private else ROOT/'app/static/media/circuit-lab-2027';folder.mkdir(exist_ok=True,parents=True);p=folder/f'{kind}-v{v}.png'
 with LOCK:
  if not p.exists():draw(kind,v,p)
 from PIL import Image
 raw=p.read_bytes();im=Image.open(p)
 return {'file':str(p.relative_to(ROOT)),'url':'data:image/png;base64,'+base64.b64encode(raw).decode()if private else'/static/media/circuit-lab-2027/'+p.name,'sha256':hashlib.sha256(raw).hexdigest(),'width':im.width,'height':im.height,'kind':'diagram','content_type':'image/png','label':'Circuit diagram','alt':'Original labelled '+kind+' schematic; all values and connections shown.','note':'Ideal teaching model, not a physical build or measurement record.','purpose':'note','attribution':'Fieldstone · original diagram','attribution_url':'https://science-olympiad.com','license':'CC BY 4.0','license_url':'https://creativecommons.org/licenses/by/4.0/'}
