"""Original epidemiology stimuli. Variant 1 teaches; variants 2/3 assess transfer."""
import base64,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
FOLDER=ROOT/'data/review/disease-2027'
MEDIA=ROOT/'app/static/media/disease-2027'

def datasets(variant):
 if variant not in (1,2,3):raise ValueError('Unknown dataset')
 j=variant-1
 return {
  'surveillance':{'weeks':[1,2,3,4,5,6],'reports':[[4,5,3,4,12,18],[6,4,5,5,14,20],[3,4,2,3,10,16]][j], 'reporting_clinics':[4,4,4,4,8,8], 'note':'Synthetic weekly reports. Clinic participation doubles at week 5. No population denominator or individual case linkage is supplied.'},
  'curve':{'hours_after_meal':list(range(8)),'new_onsets':[[0,1,3,8,11,6,2,0],[0,2,5,12,9,4,1,0],[0,1,4,7,13,8,3,0]][j], 'note':'Synthetic illness onset counts; equal one-hour bins. The common meal ended at hour 0. Count each case once.'},
  'line_list':{'columns':['ID','Group','Onset day','Fever','Cough','Lab'], 'rows':[[f'P{i+1}',group,str(day+variant-1),fever,cough,lab]for i,(group,day,fever,cough,lab)in enumerate([('A',2,'yes','yes','positive'),('A',3,'yes','yes','pending'),('B',3,'no','yes','negative'),('A',4,'yes','no','positive'),('B',5,'yes','yes','positive'),('C',3,'yes','yes','positive'),('B',9,'yes','yes','positive'),('A',4,'yes','yes','negative')])], 'note':'Synthetic records, one person per row. Group, onset and laboratory status are independent fields; the question supplies its case definition.'},
  'cohort':{'columns':['Exposure','Ill','Not ill','Total'], 'rows':[['Ate salad',*([[24,16,40],[30,20,50],[18,42,60]][j])],['Did not eat salad',*([[6,54,60],[20,80,100],[6,74,80]][j])]], 'note':'Synthetic complete attendee cohort. Everyone is initially at risk; exposure precedes onset; complete follow-up; mutually exclusive exposure groups. Other foods are not shown.'},
  'case_control':{'columns':['','Cases','Controls'], 'rows':[['Exposure present',*([[36,18],[42,21],[30,15]][j])],['Exposure absent',*([[12,36],[14,49],[20,45]][j])]], 'note':'Synthetic unmatched case-control sample. Investigators selected participants by illness status. These sample totals are not population denominators.'},
  'molecular':{'labels':['A','B','C','D'],'snp_distances':[[0,1,2,18+2*j],[1,0,1,19+2*j],[2,1,0,18+2*j],[18+2*j,19+2*j,18+2*j,0]], 'pfge_bands':[[100,180,260,340],[100,180,260,340],[100,180,260,340],[100,210,280,370]], 'note':'Synthetic PFGE-like band positions and pairwise SNP differences from the same four isolates. Positions are arbitrary migration units. Distances measure genetic difference; smaller values indicate greater genetic similarity; no universal outbreak cutoff, exposure linkage or transmission direction is given.'},
  'frequency':{'population':[1000,1200,1500][j],'existing_cases':[40,60,75][j],'new_cases':[24,30,45][j],'person_years':[900,1080,1350][j],'disease_deaths':[6,9,12][j],'all_deaths':[20,24,30][j],'note':'Synthetic closed population, one-year window, no migration. Existing cases are present at the start. New cases arise only among those disease-free initially. Person-years are disease-free follow-up; death totals use the full population at the start for a stipulated crude annual approximation. Case fatality needs the separately specified case cohort.'},
  'cluster':{'left_cases':[8,12,5][j],'right_cases':[4,4,10][j],'left_population':[400,800,500][j],'right_population':[200,200,1000][j],'note':'Synthetic case locations in two equal-area neighborhoods during one period. Populations were at risk at the start; every new case is shown once. Sites P and Q are possible exposure locations, not established sources.'},
  'map':{'sites':['North','East','South','West'],'cases':[[12,8,6,4],[15,9,8,6],[16,10,9,5]][j],'population':[[600,200,1200,400],[750,300,1600,600],[800,250,1800,500]][j],'note':'Synthetic districts: one dot per new case during the same period; each square is 1 km by 1 km. Populations were at risk at the start; common case definition and complete ascertainment. Dot locations are illustrative.'},
 }

def render(kind,data,path):
 import matplotlib
 matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 from matplotlib.patches import Rectangle
 plt.rcParams.update({'font.size':11,'figure.facecolor':'#fffdf8','axes.facecolor':'#fffdf8'})
 fig,ax=plt.subplots(figsize=(11,6));fig.subplots_adjust(left=.1,right=.95,bottom=.25,top=.86)
 if kind=='surveillance':
  ax.plot(data['weeks'],data['reports'],'o-',color='#205844',label='Reports received');ax.set(xlabel='Week',ylabel='Reports',xticks=data['weeks']);ax.axvline(4.5,color='#b37b2b',ls='--');ax.text(4.6,max(data['reports'])*.82,'4 → 8 reporting clinics',fontsize=10);ax.legend()
 elif kind=='curve':
  ax.bar(data['hours_after_meal'],data['new_onsets'],width=1,align='edge',color='#205844',edgecolor='white');ax.set(xlabel='Onset hour after meal (bin start)',ylabel='New cases',xticks=list(range(9)))
 elif kind in ('line_list','cohort','case_control'):
  ax.axis('off');table=ax.table(cellText=data['rows'],colLabels=data['columns'],loc='center',cellLoc='center');table.auto_set_font_size(False);table.set_fontsize(11);table.scale(1,1.75)
 elif kind=='frequency':
  ax.axis('off');rows=[['Population at start',data['population']],['Existing cases at start',data['existing_cases']],['New cases in year',data['new_cases']],['Disease-free person-years',data['person_years']],['Disease deaths in year',data['disease_deaths']],['All deaths in year',data['all_deaths']]];table=ax.table(cellText=rows,colLabels=['Record','Count / time'],loc='center',cellLoc='center');table.auto_set_font_size(False);table.set_fontsize(11);table.scale(1,1.8)
 elif kind=='cluster':
  import random
  rng=random.Random(data['left_cases']*100+data['right_cases'])
  ax.set(xlim=(-.1,4.7),ylim=(-.3,2.2),aspect='equal');ax.axis('off')
  for x,label,n,pop in [(0,'West',data['left_cases'],data['left_population']),(2,'East',data['right_cases'],data['right_population'])]:
   ax.add_patch(Rectangle((x,0),2,2,facecolor='#eef2ec',edgecolor='#205844'))
   ax.text(x+.1,1.85,f'{label}: population {pop}; {n} cases',fontsize=10)
   xs=[x+.72+.16*(i%4)+rng.uniform(-.02,.02)for i in range(n)];ys=[.72+.16*(i//4)+rng.uniform(-.02,.02)for i in range(n)];ax.scatter(xs,ys,s=23,color='#205844')
   ax.scatter([x+1],[1],marker='s',s=65,facecolors='none',edgecolors='#b37b2b');ax.text(x+1.45,1.35,'Site '+('P'if x==0 else'Q'),fontsize=10)
  ax.scatter([4.15],[.6],s=23,color='#205844');ax.text(4.3,.6,'1 case',fontsize=9,va='center')
  ax.annotate('N',xy=(4.3,1.8),xytext=(4.3,1.3),arrowprops={'arrowstyle':'->'},ha='center')
  ax.plot([0,1],[-.13,-.13],color='#205844',linewidth=2);ax.text(.5,-.26,'1 km',ha='center',fontsize=9)
 elif kind=='map':
  ax.set(xlim=(-.05,2.6),ylim=(-.25,2.15),aspect='equal');ax.axis('off')
  locations=[(0,1),(1,1),(1,0),(0,0)]
  for name,cases,pop,(x,y)in zip(data['sites'],data['cases'],data['population'],locations):
   ax.add_patch(Rectangle((x,y),1,1,facecolor='#eef2ec',edgecolor='#205844',linewidth=1.5))
   ax.text(x+.05,y+.93,f'{name} district',va='top',weight='bold',fontsize=10)
   ax.text(x+.05,y+.76,f'Population: {pop}',va='top',fontsize=9)
   points=[(x+.13+.18*(j%5),y+.13+.13*(j//5))for j in range(cases)]
   ax.scatter([p[0]for p in points],[p[1]for p in points],s=18,color='#205844')
  ax.scatter([2.15],[.65],s=18,color='#205844');ax.text(2.23,.65,'1 case',va='center',fontsize=9)
  ax.annotate('N',xy=(2.2,1.8),xytext=(2.2,1.3),arrowprops={'arrowstyle':'->','color':'#205844'},ha='center',fontsize=12)
  ax.plot([0,1],[-.12,-.12],color='#205844',linewidth=2);ax.text(.5,-.22,'1 km',ha='center',fontsize=9)
  ax.text(2.1,.2,'Fictional city;\nillustrative case\nlocations only.',fontsize=9,va='center')
 elif kind=='molecular':
  ax.axis('off');left=fig.add_axes([.08,.31,.38,.46]);left.set(xlim=(0,5),ylim=(60,410),xticks=[1,2,3,4],xticklabels=data['labels'],ylabel='Migration position (arbitrary units)');left.invert_yaxis()
  for lane,bands in enumerate(data['pfge_bands'],1):
   for band in bands:left.add_patch(Rectangle((lane-.25,band-3),.5,6,color='#205844'))
  left.set_title('Synthetic PFGE-like patterns');right=fig.add_axes([.58,.31,.35,.46]);right.axis('off');table=right.table(cellText=data['snp_distances'],rowLabels=data['labels'],colLabels=data['labels'],loc='center',cellLoc='center');table.auto_set_font_size(False);table.set_fontsize(12);table.scale(1,1.9);right.set_title('Pairwise SNP differences')
 else:raise ValueError(kind)
 fig.suptitle({'curve':'Illness onset after a shared meal','cohort':'Complete attendee cohort','case_control':'Case-control sample','line_list':'Individual case-finding records','surveillance':'Reports and changing participation','frequency':'Population frequency records','map':'District records','molecular':'Compare molecular evidence','cluster':'Spatial clusters and population denominators'}[kind],fontsize=15)
 import textwrap
 fig.text(.06,.06,'\n'.join(textwrap.wrap(data['note'],125)),ha='left',va='bottom',fontsize=10)
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);fig.savefig(path,dpi=145);visible=[a.get_text()for a in fig.findobj(matplotlib.text.Text)if a.get_text()];plt.close(fig)
 cache=FOLDER/'figure-visible-text';cache.mkdir(parents=True,exist_ok=True);sha=hashlib.sha256(path.read_bytes()).hexdigest();(cache/(sha+'.json')).write_text(json.dumps({'sha256':sha,'visible_text':visible},indent=2)+'\n')
 return path

def description(kind,data):
 if kind=='surveillance':return 'Weekly reports: '+', '.join(f'week {w}: {r} reports from {c} clinics'for w,r,c in zip(data['weeks'],data['reports'],data['reporting_clinics']))+'.'
 if kind=='curve':return 'Histogram of new onsets by one-hour interval. Interval starts and counts: '+', '.join(f'hour {h}: {n}'for h,n in zip(data['hours_after_meal'],data['new_onsets']))+'.'
 if 'columns'in data:return 'Synthetic table. Columns: '+', '.join(data['columns'])+'. Rows: '+'; '.join(', '.join(map(str,row))for row in data['rows'])+'.'
 if kind=='molecular':return 'Synthetic PFGE-like band positions: '+'; '.join(f'{label}: '+', '.join(map(str,bands))for label,bands in zip(data['labels'],data['pfge_bands']))+'. Pairwise SNP matrix, in A, B, C, D order: '+'; '.join(', '.join(map(str,row))for row in data['snp_distances'])+'.'
 if kind=='cluster':return f'Synthetic West neighborhood: {data["left_cases"]} cases near site P among {data["left_population"]} people. East: {data["right_cases"]} cases near site Q among {data["right_population"]} people. Each dot is one case; sites are not established sources.'
 if kind=='map':return 'District records: '+'; '.join(f'{name}: {cases} cases in a population of {pop}'for name,cases,pop in zip(data['sites'],data['cases'],data['population']))+'.'
 return 'Synthetic population records: '+'; '.join(k.replace('_',' ')+': '+str(v)for k,v in data.items()if k!='note')+'.'

import threading
_RENDER_LOCK=threading.Lock()
def asset(kind,variant=1,private=False):
 from PIL import Image
 data=datasets(variant)[kind]
 recipe=hashlib.sha256(json.dumps({'data':data,'renderer_revision':3},sort_keys=True).encode()).hexdigest()[:12]
 path=(FOLDER/'private-figures'if private else MEDIA)/f'{kind}-v{variant}-{recipe}.png'
 with _RENDER_LOCK:
  if not path.exists():render(kind,data,path)
  raw=path.read_bytes()
  with Image.open(path)as im:width,height=im.size
 result={'kind':'figure','content_type':'image/png','file':str(path.relative_to(ROOT)),'url':'data:image/png;base64,'+base64.b64encode(raw).decode()if private else'/static/media/disease-2027/'+path.name,'sha256':hashlib.sha256(raw).hexdigest(),'width':width,'height':height,'alt':description(kind,data),'label':{'surveillance':'Weekly reporting records','curve':'Illness onset curve','line_list':'Individual line listing','cohort':'Complete attendee cohort','case_control':'Case-control sample','molecular':'PFGE-like patterns and SNP distances','frequency':'Population frequency records','map':'District case map','cluster':'Case locations near sites P and Q'}[kind],'attribution':'Fieldstone; original synthetic epidemiology records','license':'CC0 (original diagram)'}

 if not private:
  result['note']={'surveillance':'Use the weekly records to separate changing reporting participation from a population trend.','curve':'Read the horizontal onset intervals and vertical new-case counts before proposing a source pattern.','line_list':'Read one person per row and apply each case-definition condition to the matching field.','cohort':'Compare illness among all exposed attendees with illness among all unexposed attendees.','case_control':'Read exposure counts within the sampled case and control groups.','molecular':'Compare the named lanes and pairwise distances, then consider the additional investigation evidence needed.','frequency':'Choose the count, population and time denominator that match the requested measure.','map':'Use the district map for spatial counts and population comparisons; dot locations are illustrative.','cluster':'Compare the case clusters, then use each neighborhood’s population before comparing risk. Proximity suggests hypotheses for investigation.'}[kind]
 return result
