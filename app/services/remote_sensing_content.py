"""Original labelled teaching/test models. These are not satellite observations."""
import base64,hashlib,json,threading
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];FOLDER=ROOT/'data/review/remote-sensing-2027';LOCK=threading.Lock()

def datasets(variant=1):
 assert variant in {1,2,3};v=variant-1
 # Each row in the class grids is north-to-south, square cells; 0=water,
 # 1=forest,2=cropland,3=built. The grids are illustrative classified products.
 before=[[1,1,1,1,0,2],[1,1,1,0,0,2],[1,1,2,0,2,2],[1,2,2,0,2,3],[2,2,0,0,3,3],[2,2,0,3,3,3]]
 after=[row[:]for row in before]
 for row,col in [[0,2],[1,2],[2,1],[0,3]][:2+v]:after[row][col]=3
 result={
 'waves':{'variant':variant,'wavelengths_m':[[1.,2.],[.8,1.6],[1.2,2.4]][v],'c_m_per_s':300000000,'note':'Original illustrative sinusoids in vacuum. Horizontal axis is distance, not time. Equal plotted amplitude; wavelength arrows connect corresponding successive peaks. Frequency follows c/λ, not the height of the curve.'},
 'event-evidence':{'variant':variant,'headers':['Area','Earlier Red/NIR/SWIR (%)','Later Red/NIR/SWIR (%)','Heat + smoke during event','Cloud/shadow flag'],'rows':([['A','5/45/18','12/18/32','Yes','Clear'],['B','10/28/20','2/2/1','No','Shadow flagged']]if v==0 else[['A','7/50/20','10/22/35','Yes','Clear'],['B','11/30/23','2/2/1','No','Shadow flagged']]if v==1 else[['A','8/48/20','13/25/33','No','Clear'],['B','14/32/20','2/2/1','No','Shadow flagged']]),'note':'Synthetic comparison with matched geometry, season and band definitions. Area A heat/smoke is independently stipulated event-time evidence, not a unique inference from a dark pixel. Source dates and metadata must be independently verified for real scenes.'},
 'earth-change':{'variant':variant,'years':[2018+v,2023+v],'feature_positions_m':[400-100*v,600+50*v],'terminus_positions_m':[1200+100*v,1000+50*v],'note':'Synthetic glacier plan-view coordinate schematic. Positive coordinate is down-valley; stable georegistration and comparable seasonal boundary assumed. Feature movement and terminus movement are distinct. No ice-volume or mass-balance rate is supplied.'},
 'windows':{'variant':variant,'windows_um':[[.4,.7],[.75,.9],[1.55,1.75],[2.1,2.3],[3,5],[8,14]],'low_transmission_examples_um':[1.4,1.9],'note':'Original qualitative schematic of approximate commonly used atmospheric windows. It is not a measured transmission curve or a guarantee of clear/cloud-free viewing. Actual transmission depends on atmospheric constituents, path length and conditions. Band names and boundaries vary by convention.'},
 'map':{'variant':variant,'cell_m':100+50*v,'year_before':2016+v,'year_after':2021+v,'before':before,'after':after,'classes':{'0':'Water','1':'Forest','2':'Cropland','3':'Built'},'note':'Synthetic registered classified maps. Cell references use the column letter then row number: C1 means column C, row 1. No claim of actual NLCD observations. Supplied four-class legend is not the complete NLCD legend.'},
 'terrain':{'variant':variant,'horizontal_m':[0,200,400,600,800],'elevation_m':[100+10*v,120+10*v,160+10*v,200+10*v,220+10*v],'reference':'Elevation above stipulated mean sea-level datum','contour_interval_m':20,'note':'Synthetic topographic profile; equal horizontal spacing, not a radar slant-range profile.'},
 'contours':{'variant':variant,'extent_m':[0,1000,0,1000],'baseline_m':100+20*v,'peak_m':235+20*v,'center_m':[500,500],'sigma_m':200,'contour_interval_m':20,'note':'Synthetic smooth hill, metres above stipulated mean-sea-level datum. Only20 m labelled contours are supplied; estimate a summit interval rather than an exact height. No depression hachures. North is up.'},
 'spectra':{'variant':variant,'bands':['Red','NIR','SWIR'],'units':'Surface reflectance (%)','targets':{'P':[5+v,45+v,18+v],'Q':[3+v,2+v,1+v],'R':[22+v,28+v,30+v]},'rgb_channels':['SWIR','NIR','Red'],'note':'Synthetic band-average values for unfamiliar targets. Not unique class identities; compare with supplied training examples/context.'},
 'radar':{'variant':variant,'times_microseconds':[4660+201*v,4662+202*v],'c_m_per_s':300000000,'reference_altitude_m':700000+30000*v,'returns':{'dry_bare':[0.15+0.01*v,0.20+0.01*v],'calm_water':[0.02,0.025],'urban':[0.70,0.75]},'note':'Synthetic round-trip travel times; R=cΔt/2. Assume vertical ranging with no atmospheric/instrument correction for this exercise only. Backscatter is separately stipulated linear intensity with equal geometry, not decibels.'},
 'resolution':{'variant':variant,'feature_width_m':45+15*v,'sensor_table':[['Landsat 8 OLI','30 m reflective; 15 m pan','16 days (one satellite)','Passive'],['Sentinel-2A MSI','10/20/60 m by band','10 days (one satellite)','Passive'],['Terra MODIS','250/500/1000 m by band','Broad daily coverage','Passive'],['Sentinel-1A SAR','Use supplied product metadata','Use supplied acquisition schedule','Active']],'note':'Illustrative comparison only. Repeat-orbit nominal schedules are not a cloud-free usable-observation guarantee. Modern constellations and processing differ; no universal SAR pixel resolution asserted.'},
 'thermal':{'variant':variant,'time':'14:00 local','surface_temperature_C':[[24+v,25+v,26+v,25+v],[25+v,34+3*v,37+3*v,28+v],[24+v,35+3*v,39+3*v,29+v],[23+v,26+v,28+v,25+v]],'land_cover':[['Forest','Forest','Grass','Grass'],['Forest','Built','Built','Grass'],['Forest','Built','Built','Grass'],['Forest','Grass','Grass','Grass']],'note':'Synthetic land-surface temperature, not air temperature, heat exposure, actual ECOSTRESS data or uniquely proven causal effect. Each cell has common hypothetical footprint.'},
 'classification':{'variant':variant,'rows':[['Known forest','low red','high NIR','rough/patchy'],['Known open water','low red','very low NIR','smooth continuous'],(['Unlabelled X','low red','high NIR','rough/patchy']if v==0 else['Unlabelled X','low red','very low NIR','smooth continuous']if v==1 else['Unlabelled X','medium red','medium NIR','patchy']),(['Unlabelled Y','low red','very low NIR','smooth continuous']if v==0 else['Unlabelled Y','low red','high NIR','rough/patchy'])],'note':'Synthetic supplied training examples; supervised comparison supports a tentative class, not certainty. Independent validation samples must be held out.'},
 'quality':{'variant':variant,'rows':([['Date A','Clear','30 m','July','4,000'],['Date B','Cloud/shadow on 25%','30 m','July','4,200'],['Date C','Clear','30 m','January','3,700']]if v==0 else[['Date A','Clear','30 m','May','5,100'],['Date B','Cloud/shadow on 35%','30 m','May','4,860'],['Date C','Clear','30 m','November','4,700']]if v==1 else[['Date A','Clear','30 m','August','6,200'],['Date B','Cloud/shadow on 20%','30 m','August','6,510'],['Date C','Clear','30 m','February','5,900']]),'headers':['Scene','Quality','Spatial resolution','Season','Apparent forest cells'],'note':'Synthetic products; apparent cell totals have not been corrected for invalid masks, seasonal differences or misclassification. Area denominators and valid footprint must be stated.'}}

 land_before=[[1,1,1,1,0],[1,2,2,0,0],[1,2,2,2,3],[0,2,2,3,3],[0,0,3,3,3]]
 land_after=[row[:]for row in land_before]
 for row,col in [(0,2),(1,1),(2,2),(1,2)][:2+v]:land_after[row][col]=3
 result['land-map']={**result['map'],'before':land_before,'after':land_after,'note':'Separate synthetic 5-by-5 registered land-cover maps. Columns A–E west-to-east; rows 1–5 north-to-south. Each coloured square is one complete cell, not a sample point. Not the mapping-skills stimulus or actual NLCD.'}
 if variant>1:result['resolution']['sensor_table'][2][1]='250/500/1000 m by band; thermal 1000 m'
 if variant>1:result['resolution']['sensor_table'].append(['Terra ASTER','90 m thermal infrared','16-day repeat; scheduled acquisitions','Passive'])
 result['displays']={'variant':variant,'rgb_percent':[[[8+v,40+v,10+v],[35+v,8+v,6+v],[38+v,32+v,25+v]],[[9+v,12+v,35+v],[20+v,22+v,20+v],[4+v,4+v,4+v]]],'note':'Original synthetic visible-band measurements, not an actual satellite scene. Natural-colour panel uses red, green and blue reflectance for display RGB. Grayscale panel uses the same red-band reflectance with a common 0–50% stretch. No thermal measurements are supplied.'}
 return result

def render(kind,data,path):
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
 with plt.rc_context({'font.size':11,'font.family':'DejaVu Sans'}):
  if kind in {'map','land-map'}:
   from matplotlib.colors import ListedColormap
   from matplotlib.patches import Patch
   fig,axes=plt.subplots(1,2,figsize=(11,5));colors=['#277da8','#285b39','#dcc779','#9a5860']
   for ax,grid,year in zip(axes,[data['before'],data['after']],[data['year_before'],data['year_after']]):
    size=len(grid);ax.imshow(grid,cmap=ListedColormap(colors),vmin=0,vmax=3);ax.set_xticks(range(size),list('ABCDEFGHIJKLMNOPQRSTUVWXYZ')[:size]);ax.set_yticks(range(size),range(1,size+1));ax.set_xticks(np.arange(-.5,size,1),minor=True);ax.set_yticks(np.arange(-.5,size,1),minor=True);ax.grid(which='minor',color='white',alpha=.7);ax.set_title(f'{year} · N ↑ · each square {data["cell_m"]} m × {data["cell_m"]} m');ax.tick_params(which='minor',bottom=False,left=False)
    for row,values in enumerate(grid):
     for col,value in enumerate(values):ax.text(col,row,['W','F','C','B'][value],ha='center',va='center',color='black'if value==2 else'white',fontsize=10)
   fig.legend(handles=[Patch(facecolor=colors[int(k)],label=v)for k,v in data['classes'].items()],loc='lower center',ncol=4);fig.suptitle('Synthetic registered land-cover maps');fig.tight_layout(rect=(0,.07,1,.93))
  elif kind=='displays':
   rgb=np.asarray(data['rgb_percent']);fig,axes=plt.subplots(1,2,figsize=(11,4.8))
   axes[0].imshow(rgb/50);axes[0].set_title('Synthetic natural colour · RGB = red / green / blue')
   axes[1].imshow(rgb[:,:,0],cmap='gray',vmin=0,vmax=50);axes[1].set_title('Synthetic grayscale · red band · 0–50% stretch')
   for ax in axes:ax.set(xticks=[0,1,2],xticklabels=list('ABC'),yticks=[0,1],yticklabels=['1','2'])
   for r in range(2):
    for c in range(3):
     axes[0].text(c,r,' / '.join(str(x)for x in rgb[r,c])+'%',ha='center',va='center',color='white',fontsize=10)
     axes[1].text(c,r,str(rgb[r,c,0])+'%',ha='center',va='center',color='black'if rgb[r,c,0]>25 else'white')
   fig.tight_layout()
  elif kind=='waves':
   fig,axes=plt.subplots(2,1,figsize=(10,5),sharex=True);x=np.linspace(0,6,1801)
   for ax,wavelength in zip(axes,data['wavelengths_m']):
    ax.plot(x,np.cos(2*np.pi*x/wavelength),color='#2d6e8d');ax.annotate('',xy=(2*wavelength,1.3),xytext=(wavelength,1.3),arrowprops={'arrowstyle':'<->','color':'#333333'});ax.text(1.5*wavelength,1.4,f'λ = {wavelength:g} m',ha='center');ax.set(ylim=(-1.2,1.8),yticks=[],ylabel='Equal amplitude');ax.grid(axis='x',alpha=.2)
   axes[-1].set(xlabel='Distance along propagation direction (m)',xlim=(0,6));fig.suptitle('Original wave schematic · vacuum c = 3.00 ×10⁸ m/s');fig.tight_layout(rect=(0,0,1,.95))
  elif kind=='earth-change':
   fig,ax=plt.subplots(figsize=(11,4.5))
   for row,(year,feature,front)in enumerate(zip(data['years'],data['feature_positions_m'],data['terminus_positions_m'])):
    y=1-row;ax.plot([0,front],[y,y],color='#a7d8e6',linewidth=27,solid_capstyle='butt');ax.plot(feature,y,'ko',markersize=8);ax.plot([front,front],[y-.16,y+.16],color='#24475c',linewidth=3);ax.annotate(f'Tracked feature {feature} m',(feature,y),xytext=(0,25),textcoords='offset points',ha='center');ax.annotate(f'Terminus {front} m',(front,y),xytext=(0,-35),textcoords='offset points',ha='center')
   ax.set(yticks=[0,1],yticklabels=[str(data['years'][1]),str(data['years'][0])],ylim=(-.6,1.7),xlim=(0,1800),xlabel='Registered ground coordinate (m) · positive direction is down-valley →',title='Synthetic glacier schematic · tracked feature and ice front');ax.grid(axis='x',alpha=.2);fig.tight_layout()
  elif kind=='windows':
   fig,ax=plt.subplots(figsize=(11,3.8));ax.set_xscale('log')
   for lo,hi in data['windows_um']:ax.axvspan(lo,hi,color='#3e7d6c',alpha=.7)
   for value in data['low_transmission_examples_um']:ax.axvline(value,color='#88454f',linestyle='--');ax.text(value,.12,f'{value} µm\nH₂O absorption',rotation=90,ha='right',va='bottom',fontsize=9)
   ax.set(xlim=(.35,16),ylim=(0,1),yticks=[],xlabel='Wavelength (µm) · logarithmic spacing',title='Original schematic · approximate atmospheric windows (shaded)');ax.set_xticks([.4,.7,1,2,3,5,8,14],[str(v)for v in [.4,.7,1,2,3,5,8,14]]);ax.text(.5,.8,'Visible',ha='center');ax.text(.83,.8,'NIR',ha='center');ax.text(1.65,.8,'SWIR',ha='center');ax.text(2.2,.55,'SWIR',ha='center');ax.text(3.9,.8,'IR',ha='center');ax.text(10.5,.8,'Thermal IR',ha='center');fig.text(.5,.02,'Qualitative only: atmosphere, clouds and instrument bandpasses must be checked for a particular observation.',ha='center',fontsize=9);fig.tight_layout(rect=(0,.08,1,1))
  elif kind=='terrain':
   fig,ax=plt.subplots(figsize=(9,4.6));ax.plot(data['horizontal_m'],data['elevation_m'],'o-',color='#235b40');ax.set(xlabel='Horizontal ground distance (m)',ylabel='Elevation above stated datum (m)',title='Synthetic terrain profile');ax.grid(alpha=.25)
   for x,y in zip(data['horizontal_m'],data['elevation_m']):ax.annotate(f'{y} m',(x,y),xytext=(0,9),textcoords='offset points',ha='center')
   ax.margins(y=.12);fig.tight_layout()
  elif kind=='contours':
   fig,ax=plt.subplots(figsize=(7,5.7));x=np.linspace(0,1000,151);xx,yy=np.meshgrid(x,x);z=data['baseline_m']+(data['peak_m']-data['baseline_m'])*np.exp(-((xx-500)**2+(yy-500)**2)/(2*data['sigma_m']**2));levels=np.arange(data['baseline_m']+20,data['peak_m'],20);cs=ax.contour(xx,yy,z,levels=levels,colors='#795b37');ax.clabel(cs,fmt='%d m');ax.set(xlabel='Easting from origin (m)',ylabel='Northing from origin (m)',title='Synthetic hill · contour interval 20 m · N ↑');ax.set_aspect('equal');ax.grid(alpha=.15);fig.tight_layout()
  elif kind=='spectra':
   fig,ax=plt.subplots(figsize=(9,4.6))
   for k,values in data['targets'].items():ax.plot(data['bands'],values,'o-',label=k)
   ax.set(ylabel=data['units'],title='Synthetic three-band observations');ax.set_ylim(0,55);ax.legend(title='Target');ax.grid(alpha=.2);fig.tight_layout()
  elif kind=='thermal':
   fig,ax=plt.subplots(figsize=(7,5));im=ax.imshow(data['surface_temperature_C'],cmap='inferno',vmin=20,vmax=45)
   for r,row in enumerate(data['surface_temperature_C']):
    for c,value in enumerate(row):ax.text(c,r,f'{value}°C\n{data["land_cover"][r][c]}',ha='center',va='center',color='white',fontsize=10)
   ax.set(title='Synthetic surface temperature · '+data['time'],xticks=range(4),yticks=range(4));fig.colorbar(im,ax=ax,label='Land-surface temperature (°C)');fig.tight_layout()
  else:
   if kind=='radar':headers=['Observation','Stipulated value'];rows=[['Return 1 round-trip delay',str(data['times_microseconds'][0])+' µs'],['Return 2 round-trip delay',str(data['times_microseconds'][1])+' µs'],['Reference altitude',str(data['reference_altitude_m'])+' m'],['Wave speed c',str(data['c_m_per_s'])+' m/s'],*[['Separate equal-geometry '+name.replace('_',' ')+' linear backscatter','['+', '.join(f'{x:.3f}'for x in values)+']']for name,values in data['returns'].items()]]
   elif kind=='resolution':headers=['Instrument','Native spatial scale','Nominal time context','Energy'];rows=data['sensor_table']
   elif kind=='classification':headers=['Record','Red response','NIR response','Texture'];rows=data['rows']
   elif kind in {'quality','event-evidence'}:headers=data['headers'];rows=data['rows']
   else:raise ValueError(kind)
   fig,ax=plt.subplots(figsize=(12,4.8));ax.axis('off');table=ax.table(cellText=rows,colLabels=headers,loc='center',cellLoc='center',colWidths=[1/len(headers)]*len(headers));table.auto_set_font_size(False);table.set_fontsize(10);table.scale(1,2.3);ax.set_title('Synthetic '+kind+' exercise data',pad=20);fig.tight_layout()
  fig.savefig(path,dpi=160,facecolor='white');texts=[]
  # Keep table cell coordinates; identical repeated numeric values are not
  # deduplicated, so visible-text review retains actual row association.
  for ai,ax in enumerate(fig.axes):
   texts += [t.get_text()for t in [ax.title,ax.xaxis.label,ax.yaxis.label,*ax.texts]if t.get_text()]
   texts += [f'Axis {ai} x tick {x}: {t.get_text()}'for x,t in zip(ax.get_xticks(),ax.get_xticklabels())if t.get_text()]
   texts += [f'Axis {ai} y tick {y}: {t.get_text()}'for y,t in zip(ax.get_yticks(),ax.get_yticklabels())if t.get_text()]
   if kind in {'map','land-map'}:
    texts += [f'Map axis {ai}, cell {chr(65+int(t.get_position()[0]))}{int(t.get_position()[1])+1}: {t.get_text()}'for t in ax.texts]
   if ax.get_legend():texts += [t.get_text()for t in ax.get_legend().get_texts()]
   for table in ax.tables:
    texts += [f'Table axis{ai} row{rc[0]} col{rc[1]}: {cell.get_text().get_text()}'for rc,cell in sorted(table.get_celld().items())]
  texts += [t.get_text()for t in fig.texts if t.get_text()]
  texts += [t.get_text()for legend in fig.legends for t in legend.get_texts()]
  plt.close(fig);return texts

def asset(kind,variant=1,private=False):
 data=datasets(variant)[kind];recipe={'kind':kind,'variant':variant,'data':data,'renderer_revision':3 if kind=='quality'else 2 if kind in {'map','radar'}else 1};h=hashlib.sha256(json.dumps(recipe,sort_keys=True).encode()).hexdigest()[:12]
 path=(FOLDER/'private-figures'if private else ROOT/'app/static/media/remote-sensing-2027')/f'{kind}-v{variant}-{h}.png'
 with LOCK:
  texts=render(kind,data,path);raw=path.read_bytes();sha=hashlib.sha256(raw).hexdigest();out=FOLDER/'figure-visible-text';out.mkdir(exist_ok=True,parents=True);(out/(sha+'.json')).write_text(json.dumps({'sha256':sha,'visible_text':texts,'capture_method':'Matplotlib visible text artists after savefig, including table row/column bindings'},indent=2)+'\n')
 with Image.open(path)as im:w,h=im.size
 return {'file':str(path.relative_to(ROOT)),'url':'data:image/png;base64,'+base64.b64encode(raw).decode()if private else'/static/media/remote-sensing-2027/'+path.name,'sha256':sha,'width':w,'height':h,'kind':'figure','note':data['note'],'content_type':'image/png','alt':'Synthetic '+kind+' exercise data','attribution':'Fieldstone · original synthetic educational figure','license':'CC0-1.0','purpose':'question'if private else'note'}
