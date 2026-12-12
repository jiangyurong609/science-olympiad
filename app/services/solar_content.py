"""Deterministic, explicitly synthetic Solar System teaching and assessment figures."""
from pathlib import Path
import base64,hashlib,json,threading
ROOT=Path(__file__).resolve().parents[2]
FOLDER=ROOT/'data/review/solar-2027'
_LOCK=threading.Lock()

def datasets(variant=1):
 assert variant in [1,2,3]
 n=variant
 return {
  'energy':{'worlds':['A','B','C'],'show_temperature':n==1,'absorbed_flux_ratio':[n**4,(n+1)**4,(n+2)**4],'temperature_ratio':[n,n+1,n+2],'assumptions':'Synthetic ratios relative to one reference world. Equal emissivity and global redistribution; radiative equilibrium, no greenhouse. These are not measured planet temperatures.'},
  'spectra':{'wavelength_um':[1.2,2.5],'templates':{'Template W':[1.50,2.00],'Template M':[1.67,2.30]},'observed_templates':[['Template W','Template M'],['Template W'],['Template M']][n-1],'note':'Synthetic normalized reflectance spectra and supplied reference templates, not measured spectra of a named world. Interpret multiple bands, not one dip.'},
  'transit':{'period_days':[4,6,8][n-1],'first_center_days':[2,1,3][n-1],'depth':[0.01,0.04,0.09][n-1],'duration_days':0.4,'time_range_days':[0,20],'note':'Synthetic noiseless single-planet box-approximation light curve; ingress/egress duration neglected; uniform stellar disk, negligible planet light, full non-grazing transit. No stellar spots or instrumental baseline changes.'},
  'rv':{'period_days':[4,8,12][n-1],'semi_amplitude_m_s':[10,20,30][n-1],'note':'Synthetic circular-orbit stellar radial velocity about the systemic velocity; orbital inclination is not supplied. Positive means receding. The curve measures stellar motion, not planet radius or atmospheric composition.'},
  'lensing':{'anomaly_day':[-1.0,1.0,1.7][n-1],'note':'Synthetic microlensing event with a short departure from a supplied single-lens curve. A companion-lens model is a hypothesis to test; the plot alone does not give a unique planet mass or establish habitability.'},
  'tides':{'labels':['A','B','C'],'planet_mass_units':[[1,8,27],[8,8,64],[27,216,27]][n-1],'distance_units':[[1,2,3],[2,4,4],[3,3,6]][n-1],'moon_radius_units':[1,1,1],'moon_mass_units':[1,1,1],'note':'Synthetic configurations. All moons have equal mass and equal small radius. Each column uses one shared reference unit across A, B and C, not solar units. Distances are center-to-center and much greater than moon radius. Compare force GMm/r² and the tidal gradient proportional to M/r³. No heating power is supplied.'},
  'imaging':{'candidates':['A','B','C'],'projected_separation_AU':[[1,4,8],[2,6,12],[3,9,18]][n-1],'distance_pc':[10,20,30],'planet_star_contrast':[[1e-6,1e-8,1e-9],[1e-9,1e-8,1e-6],[1e-6,1e-9,1e-8]][n-1],'inner_working_angle_arcsec':0.15,'contrast_floor':1e-8,'note':'Synthetic instrument-selection exercise; projected angular separation in arcseconds = projected AU / distance in pc. Detectability requires separation strictly greater than the inner working angle and contrast at least the stated floor. Treat other noise and resolution limits as negligible.'},
 }

def render(kind,data,path):
 import matplotlib
 matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 import numpy as np
 plt.rcParams.update({'font.size':12,'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False,'figure.facecolor':'white'})
 fig,ax=plt.subplots(figsize=(9,5),layout='constrained');texts=[]
 def label(title,x,y):ax.set_title(title,pad=16);ax.set_xlabel(x);ax.set_ylabel(y)
 if kind=='energy':
  headers=['Synthetic world','Absorbed flux / reference']+(['Temperature / reference']if data['show_temperature']else[])
  rows=[[w,str(f)]+([str(t)]if data['show_temperature']else[])for w,f,t in zip(data['worlds'],data['absorbed_flux_ratio'],data['temperature_ratio'])]
  table=ax.table(cellText=rows,colLabels=headers,loc='center',cellLoc='center');table.auto_set_font_size(False);table.set_fontsize(12);table.scale(1,2.5);ax.axis('off');ax.set_title('Radiative equilibrium: supplied normalized records',pad=20);texts=[headers,*rows]
 elif kind=='spectra':
  x=np.linspace(*data['wavelength_um'],800)
  def signal(names):return np.maximum(0.05,0.95-sum(0.32*np.exp(-((x-p)/0.035)**2)for name in names for p in data['templates'][name]))
  ax.plot(x,signal(data['observed_templates']),color='#183f36',lw=2.4,label='Observed synthetic spectrum')
  for name,peaks in data['templates'].items():
   for p in peaks:ax.axvline(p,color='#707b91'if name=='Template W'else'#b46d31',linestyle='--',alpha=.7)
  ax.text(.02,.03,'W reference bands: 1.50, 2.00 μm\nM reference bands: 1.67, 2.30 μm',transform=ax.transAxes,bbox={'facecolor':'white','alpha':.9,'edgecolor':'#aaa'})
  ax.set_ylim(0,1.06);ax.set_xlim(*data['wavelength_um']);label('Supplied spectral templates and synthetic observation','Wavelength (μm)','Normalized reflectance');ax.legend(loc='upper right');texts=['W reference bands:1.50,2.00μm','M reference bands:1.67,2.30μm','Synthetic observed spectrum']
 elif kind=='transit':
  x=np.linspace(*data['time_range_days'],4001);p=data['period_days'];phase=(x-data['first_center_days']+p/2)%p-p/2;y=np.where(np.abs(phase)<=data['duration_days']/2,1-data['depth'],1.)
  ax.plot(x,y,color='#205344',lw=1.8);ax.set_ylim(1-data['depth']*1.3,1+data['depth']*.2);ax.set_yticks([1-data['depth'],1]);ax.set_yticklabels([f"{1-data['depth']:.3f}",'1.000']);ax.set_xticks(np.arange(0,21,2));label('Synthetic repeated transits','Time (days)','Relative stellar flux');texts=[f"Lowest flux={1-data['depth']:.3f}",'Baseline=1.000','Uniform stellar disk; full non-grazing transit.']
 elif kind=='rv':
  p=data['period_days'];a=data['semi_amplitude_m_s'];x=np.linspace(0,p*2,601);ax.plot(x,a*np.sin(2*np.pi*x/p),color='#245445',lw=2);ax.axhline(0,color='#aaa',lw=1);ax.set_yticks([-a,0,a]);ax.set_xticks(np.arange(0,p*2+.1,p/2));label('Synthetic stellar radial velocity','Time (days)','Radial velocity relative to systemic (m/s)');ax.text(.02,.93,'Positive = receding',transform=ax.transAxes);texts=['Positive=receding',f'Maximum={a}m/s',f'Minimum={-a}m/s']
 elif kind=='lensing':
  x=np.linspace(-5,5,1601);u=np.sqrt(.5**2+(x/2)**2);baseline=(u*u+2)/(u*np.sqrt(u*u+4));observed=baseline+.35*np.exp(-((x-data['anomaly_day'])/.10)**2)
  ax.plot(x,baseline,ls='--',color='#a87c40',lw=2,label='Supplied single-lens model');ax.plot(x,observed,color='#205344',lw=2,label='Synthetic observed event');label('Synthetic lensing light curve','Time relative to main peak (days)','Magnification (unlensed baseline = 1)');ax.legend();texts=['Single-lens model','Synthetic observed event','Unlensed baseline=1']
 elif kind=='tides':
  headers=['Configuration','Primary mass\n(shared mass unit)','Distance\n(shared length unit)']
  rows=[[l,str(m),str(r)]for l,m,r in zip(data['labels'],data['planet_mass_units'],data['distance_units'])];table=ax.table(cellText=rows,colLabels=headers,loc='center',cellLoc='center');table.auto_set_font_size(False);table.set_fontsize(12);table.scale(1,2.8);ax.axis('off');ax.set_title('Synthetic gravity and tidal-gradient comparison',pad=20)
  note='All moons: equal mass and equal small radius.\nOne shared reference unit per column across all rows; not solar units.\nCenter-to-center distance is much greater than moon radius.'
  ax.text(.5,.12,note,transform=ax.transAxes,ha='center',fontsize=11);texts=[headers,*rows,note]
 elif kind=='imaging':
  rows=[[l,str(a),str(d),f'{c:.0e}']for l,a,d,c in zip(data['candidates'],data['projected_separation_AU'],data['distance_pc'],data['planet_star_contrast'])];table=ax.table(cellText=rows,colLabels=['Candidate','Projected separation (AU)','Distance (pc)','Planet/star flux ratio'],loc='center',cellLoc='center');table.auto_set_font_size(False);table.set_fontsize(11);table.scale(1,2.5);ax.axis('off');ax.set_title('Synthetic direct-imaging candidates and instrument limits',pad=20)
  ax.text(.5,.12,f"Inner working angle: {data['inner_working_angle_arcsec']} arcsec (strictly greater required)\nContrast floor: {data['contrast_floor']:.0e} (ratio at least this value)",transform=ax.transAxes,ha='center');texts=[*rows,'IWA=0.15arcsec; separation must be greater','Contrast floor=1e-8; ratio must be at least this value']
 else:raise ValueError(kind)
 fig.savefig(path,dpi=160)
 # Capture the actual rendered text artists, not interpretive summaries such
 # as "maximum=30" that were never printed in the plot. Axis labels/ticks are
 # legitimate stimulus data and must not be mistaken for supplied solutions.
 artists=list(fig.texts)
 for axes in fig.axes:
  artists.extend([axes.title,*axes.texts])
  legend=axes.get_legend()
  if legend and legend.get_visible():artists.extend(legend.get_texts())
  for table in axes.tables:
   if table.get_visible():artists.extend(cell.get_text()for cell in table.get_celld().values()if cell.get_visible())
  if axes.axison:
   for axis in [axes.xaxis,axes.yaxis]:
    if axis.get_visible():artists.extend([axis.label,axis.get_offset_text(),*axis.get_majorticklabels(),*axis.get_minorticklabels()])
 texts=list(dict.fromkeys(a.get_text()for a in artists if a.get_visible()and a.get_text().strip()))
 plt.close(fig)
 return texts

def asset(kind,variant=1,private=False):
 from PIL import Image
 data=datasets(variant)[kind];recipe={'kind':kind,'variant':variant,'data':data,'renderer_revision':3 if kind=='tides'else 1};digest=hashlib.sha256(json.dumps(recipe,sort_keys=True).encode()).hexdigest()[:12]
 directory=FOLDER/'private-figures'if private else ROOT/'app/static/media/solar-2027';directory.mkdir(parents=True,exist_ok=True);p=directory/f'{kind}-v{variant}-{digest}.png';visible=FOLDER/'figure-visible-text';visible.mkdir(parents=True,exist_ok=True)
 with _LOCK:
  if not p.exists():texts=render(kind,data,p)
  else:texts=None
  raw=p.read_bytes();sha=hashlib.sha256(raw).hexdigest();cache=visible/(sha+'.json')
  capture='Matplotlib text artists after savefig; labels, ticks, legends, tables and visible annotations; no private dataset notes'
  if texts is None and (not cache.exists()or json.load(open(cache)).get('capture_method')!=capture):
   import tempfile
   if cache.exists():
    history=visible/'history';history.mkdir(exist_ok=True);prior=cache.read_bytes();(history/(sha+'-'+hashlib.sha256(prior).hexdigest()+'.json')).write_bytes(prior)
   with tempfile.TemporaryDirectory()as temporary:
    check=Path(temporary)/'figure.png';texts=render(kind,data,check)
    assert hashlib.sha256(check.read_bytes()).hexdigest()==sha,'Text recapture must not change the reviewed image bytes'
  if texts is not None:cache.write_text(json.dumps({'sha256':sha,'capture_method':capture,'visible_text':texts},indent=2)+'\n')
  assert cache.exists(),'Retain visible-text evidence with every exact figure'
 im=Image.open(p);url='data:image/png;base64,'+base64.b64encode(raw).decode()if private else'/static/media/solar-2027/'+p.name
 return {'file':str(p.relative_to(ROOT)),'url':url,'sha256':sha,'width':im.width,'height':im.height,'kind':'figure','content_type':'image/png','alt':{'energy':'Synthetic table comparing absorbed flux and equilibrium temperature ratios','spectra':'Synthetic reflectance spectrum with two supplied reference-band templates','transit':'Synthetic stellar light curve with repeated full transits','rv':'Synthetic stellar radial velocity over time','lensing':'Synthetic magnification with a short departure from a supplied single-lens model','tides':'Synthetic table of primary masses, center-to-center distances, and equal moon masses and radii','imaging':'Synthetic projected separations, distances, contrasts and direct-imaging instrument limits'}[kind],'attribution':'Fieldstone · original synthetic educational figure','license':'CC0-1.0','purpose':'note'if not private else'question'}
