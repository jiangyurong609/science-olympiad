"""Original 2027 severe-storm datasets, figures and independently keyed questions."""
from __future__ import annotations
import base64,hashlib,json,math,random
from pathlib import Path
from app.services.meteorology_coaching import LABELS
ROOT=Path(__file__).resolve().parents[2]
FOLDER=ROOT/'data/review/meteorology-2027'
MEDIA=ROOT/'app/static/media/meteorology-2027'
SOURCES={
 'observations':'https://www.wpc.ncep.noaa.gov/html/stationplot.shtml',
 'radar':'https://www.weather.gov/jan/dualpolupgrade-applications',
 'satellite':'https://www.weather.gov/mrx/sattype',
 'storms':'https://www.nssl.noaa.gov/education/svrwx101/thunderstorms/',
 'tornado':'https://www.nssl.noaa.gov/education/svrwx101/tornadoes/',
 'precip':'https://www.nssl.noaa.gov/education/svrwx101/hail/',
 'flood':'https://www.nssl.noaa.gov/education/svrwx101/floods/',
 'lightning':'https://www.nssl.noaa.gov/education/svrwx101/lightning/',
 'safety':'https://www.weather.gov/safety/',
 'winter':'https://www.weather.gov/safety/winter-snow',
 'tropical':'https://www.nhc.noaa.gov/aboutsshws.php',
 'profiles':'https://www.noaa.gov/jetstream/upperair/skew-t-plots',
 'wind':'https://www.noaa.gov/jetstream/global/jet-stream',
 'heat':'https://www.weather.gov/safety/heat',
 'ian':'https://www.nhc.noaa.gov/data/tcr/AL092022_Ian.pdf',
 'helene':'https://www.nhc.noaa.gov/data/tcr/AL092024_Helene.pdf',
 'severe':'https://www.weather.gov/bmx/outreach_svr',
}
INSTRUCTIONS='Regional-level 2027 Division B Severe Weather & Storms practice. 50 minutes, up to two participants, one three-ring binder and two Class II calculators. Keep a labelled U.S. map in your binder. This online paper allows navigation; it does not simulate a no-return physical station rotation. All synthetic observations are labelled. No historical facts need to be memorized: case data are supplied. Write the requested working and units; other numeric fields score the final answer. Difficulty/timing are editorial estimates, not student-calibrated.'


def datasets(variant):
    a=variant
    data = {
      'surface':{'stations':['A','B','C','D'],'temp_F':[78+a,81+a,55+a,59+a],'dew_F':[70+a,72+a,40+a,43+a],'slp_code':['982' if a==1 else '124','998','015','032'],'wind_from':['SW','S','NW','N'],'wind_kt':[15+5*a,25,20,10],'metar':f'KAAA 182053Z 220{15+5*a:02d}G35KT 3SM TSRA BKN025CB 27/22 A2992'},
      'radar':{'reflectivity_dBZ':[[18,20,12,8],[25,35,20,8],[30,58,60,12],[20,40,42,15]],'velocity_kt':[[5,5,5,5],[5,5,5,5],[5,-(35+5*a),40+5*a,5],[5,5,5,5]],'CC':[[.98,.98,.98,.65],[.98,.98,.98,.98],[.98,.72,.75,.98],[.98,.98,.98,.98]],'rotation_cells':[[2,1],[2,2]],'low_CC_control':[0,3],'radar_position':'south of the grid; north is up; positive velocity is away from radar'},
      'profiles':{'p_hPa':[1000,900,850,700,600,500,300],'T_C':[26+a,18+a,20+a,8+a,2+a,-15+a,-35+a],'Td_C':[20+a,12+a,10+a,7+a,1+a,-20+a,-45+a],'height_km':[0,1,3,6],'u_kt':[5,10,15,5+3*(6 if a==1 else 4 if a==2 else 7)],'v_kt':[0,8,15,4*(6 if a==1 else 4 if a==2 else 7)]},
      'precip':{'height_km':[0,.3,1,2,3,4],'profiles':{'A':[-4,-5,-6,-8,-12,-18],'B':[-4,-5,-6,3,2,-10],'C':[-2,2,4,3,1,-10],'D':[7,6,5,3,1,-8]} if a!=2 else {'A':[-2,2,4,3,1,-10],'B':[7,6,5,3,1,-8],'C':[-4,-5,-6,-8,-12,-18],'D':[-4,-5,-6,3,2,-10]},'types':{'A':'snow','B':'sleet','C':'freezing rain','D':'rain'} if a!=2 else {'A':'freezing rain','B':'rain','C':'snow','D':'sleet'}},
      'storm':{'times_UTC':['20:00','20:30','21:00','21:30'],'rain_mm':[6,12+2*a,30+2*a,8],'gust_mph':[35,48,62+2*a,42],'hail_in':[.4,.7,1.25 if a==1 else 1.5,.5]},
      'tropical':{'times':['T0','T+6 h','T+12 h','T+18 h'],'wind_mph':[85,100,120,140] if a!=2 else [80,110,135,125],'sea_level_m':[.4,.7,1.1,.8],'surge_m':[.2,.8,2.3 if a!=2 else 2.7,1.6],'note':'Synthetic 1-minute maximum sustained winds; sea_level_m is astronomical tide relative to the same datum, not storm tide.'},
      'winter':{'lake_length_km':80+10*a,'lake_width_km':20+2*a,'wind_from':'W' if a!=2 else 'N','times':['00:00','01:00','02:00','03:00'],'frequent_gust_mph':[39+a,42+a,40+a,38+a],'visibility_miles':[.15,.2,.15,.2],'duration_hours':3,'snowfall_cm':[3,5,7,6],'continuous_record':True,'note':'This is a continuous three-hour record, summarized hourly: the stated wind/visibility conditions and falling/blowing snow persist throughout 00–03 UTC; values are not isolated samples. The lake is unfrozen.'},
      'case':{'name':'Ian (2022)' if a!=2 else 'Helene (2024)','wind_kt':[140,130] if a!=2 else [120,60],'labels':['Peak, 28 Sep 1200 UTC','Cayo Costa landfall, 28 Sep 1905 UTC'] if a!=2 else ['Peak, 27 Sep 0000 UTC','Inland, 27 Sep about 0900 UTC'],'source':SOURCES['ian'] if a!=2 else SOURCES['helene'],'conversion_mph_per_kt':1.15078},
    }

    data['satellite']={'regions':['A','B','C'],'IR_C':[-65,-35,5] if variant!=2 else [-35,-65,-5], 'context':'Synthetic selected optically thick cloud regions at local midnight; same general atmospheric temperature-height structure. Visible solar-reflection channel has no usable reflected sunlight.'}
    if variant==2:
        data['profiles']['T_C']=[28,20,10,12,4,-13,-33]
        data['profiles']['Td_C']=[22,14,3,11,3,-18,-43]
    if variant>=9:
        data['satellite']['IR_C']=[-50,-20,10]
        data['surface'].update(slp_code=['765','042','086','113'],wind_kt=[25,15,30,10],metar='KZZZ 182053Z 25025G40KT 4SM TSRA BKN030CB 24/18 A2985')
        data['tropical'].update(wind_mph=[75,90,105,115],surge_m=[.3,.9,1.4,1.0])
        data['precip']['profiles']={'A':[-2,-4,-7,-11,-15,-20],'B':[-6,-7,-5,5,3,-12],'C':[-1,3,5,4,2,-8],'D':[8,7,6,4,2,-9]}
        data['advanced']={'p_hPa':[1000,900,850,800,700,600,500,400,300],'T_C':[24,18,14,12,6,-2,-12,-24,-39],'Td_C':[13,10,7,6,5,-4,-17,-32,-45],'parcel_C':[24,15.3,10.5,7,0,-4,-10,-18,-28],'supplied_LCL_hPa':850,'supplied_CAPE_J_kg':850,'IDF_30min_mm_h':[40,60,80],'return_years':[2,10,50]}
        data['case'].update(name='Training reconstruction (synthetic)',synthetic=True,wind_kt=[95,75],labels=['T0','T+6 hours'])
    return data


def render(kind,d,path):
 import matplotlib
 matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 import numpy as np
 plt.rcParams.update({'font.size':11,'axes.titlesize':12})
 fig=None
 if kind=='surface':
  fig,ax=plt.subplots(figsize=(11,4.4));ax.axis('off');ax.set_title('Synthetic surface observations: wind direction is FROM the named compass point')
  cells=list(zip(d['stations'],d['temp_F'],d['dew_F'],d['slp_code'],d['wind_from'],d['wind_kt']))
  ax.table(cellText=cells,colLabels=['Station','T (F)','Td (F)','SLP code','Wind from','Wind (kt)'],loc='upper center',cellLoc='center').scale(1,2)
  ax.text(.02,.15,d['metar'],family='monospace',fontsize=12,transform=ax.transAxes)
  ax.text(.02,.03,'METAR temperatures are Celsius; surface table temperatures are Fahrenheit.',transform=ax.transAxes)
 elif kind=='radar':
  fig,axs=plt.subplots(1,3,figsize=(12,4.8));fig.suptitle('Synthetic co-located radar products; radar lies south of grid; north is up')
  for ax,key,title,cmap in zip(axs,['reflectivity_dBZ','velocity_kt','CC'],['Reflectivity (dBZ)','Radial velocity (kt)','Correlation coefficient'],['viridis','RdBu_r','YlGnBu']):
   arr=np.array(d[key]);im=ax.imshow(arr,origin='lower',cmap=cmap,vmin=(-60 if key=='velocity_kt'else 0 if key=='reflectivity_dBZ'else .5),vmax=(60 if key!='CC'else 1))
   for y in range(4):
    for x in range(4):ax.text(x,y,str(arr[y,x]),ha='center',va='center',color='black',bbox={'facecolor':'white','alpha':.75,'pad':1})
   ax.set_xticks(range(4));ax.set_yticks(range(4));ax.set_xlabel('Column');ax.set_ylabel('Row');ax.set_title(title)
  fig.text(.13,.02,'R: row 2, columns 1–2. S: row 0, column 3. Negative = toward; positive = away.',fontsize=11)
 elif kind=='satellite':
  fig,axs=plt.subplots(1,2,figsize=(10,4))
  arr=np.array([d['IR_C']]*3);im=axs[0].imshow(arr,origin='lower',cmap='coolwarm',vmin=-80,vmax=20)
  axs[0].set_xticks(range(3),d['regions']);axs[0].set_yticks([]);axs[0].set_title('Longwave IR brightness temperature (C)')
  for n,t in enumerate(d['IR_C']):axs[0].text(n,1,str(t)+' C',ha='center',va='center',bbox={'facecolor':'white','alpha':.8,'pad':3})
  axs[1].set_facecolor('black');axs[1].set_xticks([]);axs[1].set_yticks([]);axs[1].text(.5,.5,'Visible solar-reflection channel\nLocal midnight: no sunlight',ha='center',va='center',color='white',transform=axs[1].transAxes);axs[1].set_title('Same cloudy regions, visible channel')
  fig.suptitle('Synthetic satellite training; selected cloud regions assumed optically thick')
 elif kind=='profiles':
  fig,axs=plt.subplots(1,2,figsize=(11,5.5));p=np.array(d['p_hPa']);y=(p/1000)**.286
  axs[0].plot(d['T_C'],y,'ro-',label='Temperature');axs[0].plot(d['Td_C'],y,'bo-',label='Dew point');axs[0].set_yticks(y,[str(v)for v in p]);axs[0].set_ylim(1.02,.65);axs[0].set_xlabel('Temperature (C)');axs[0].set_ylabel('Pressure (hPa)');axs[0].set_title('Stuve-coordinate training profile (reference adiabats omitted)');axs[0].grid();axs[0].legend()
  for t,td,yy in zip(d['T_C'],d['Td_C'],y):axs[0].annotate(f'{t}/{td}',(t,yy),xytext=(5,4),textcoords='offset points',fontsize=9)
  fig.text(.02,.01,'Pressure hPa: '+str(d['p_hPa'])+' | T C: '+str(d['T_C'])+' | Td C: '+str(d['Td_C']),fontsize=9)
  axs[1].plot(d['u_kt'],d['v_kt'],'ko-')
  for u,v,h in zip(d['u_kt'],d['v_kt'],d['height_km']):axs[1].annotate(f'{h} km ({u},{v})',(u,v),xytext=(5,5),textcoords='offset points')
  axs[1].set_xlabel('Eastward wind component u (kt)');axs[1].set_ylabel('Northward component v (kt)');axs[1].set_title('Hodograph: wind-vector tips, not storm track');axs[1].grid();axs[1].set_xlim(0,40);axs[1].set_ylim(-2,40)
 elif kind=='precip':
  fig,axs=plt.subplots(1,4,figsize=(12,5))
  for ax,(name,T)in zip(axs,d['profiles'].items()):ax.plot(T,d['height_km'],'o-');ax.axvline(0,color='gray',linestyle='--');ax.set_xlabel('Temperature (C)');ax.set_title('Profile '+name);ax.set_ylabel('Height (km)');ax.set_xlim(-20,10);ax.grid()
  fig.suptitle('Idealized profiles: snow begins aloft; deep warm layers melt it; deep subfreezing layers refreeze drops; shallow cold layers do not.')
 elif kind=='storm':
  fig,axs=plt.subplots(1,2,figsize=(11,4.5));axs[0].bar(d['times_UTC'],d['rain_mm']);axs[0].set_ylabel('Rain in preceding 30 minutes (mm)');axs[0].set_title('Synthetic storm: preceding 30-minute intervals (UTC)')
  for n,value in enumerate(d['rain_mm']):axs[0].text(n,value+.6,str(value),ha='center')
  axs[1].axis('off');axs[1].table(cellText=list(zip(d['times_UTC'],d['rain_mm'],d['gust_mph'],d['hail_in'])),colLabels=['Interval ends','Rain mm','Gust mph','Hail inches'],loc='center',cellLoc='center').scale(1,2)
 elif kind=='tropical':
  fig,axs=plt.subplots(1,2,figsize=(11,4.5));axs[0].plot(d['times'],d['wind_mph'],'o-');axs[0].set_ylabel('1-minute sustained wind (mph)');axs[0].set_title('Synthetic cyclone intensity')
  for x,y in zip(d['times'],d['wind_mph']):axs[0].annotate(str(y),(x,y),xytext=(0,8),textcoords='offset points')
  axs[1].axis('off');axs[1].table(cellText=list(zip(d['times'],d['sea_level_m'],d['surge_m'])),colLabels=['Time','Tide m','Surge m'],loc='center',cellLoc='center').scale(1,2);axs[1].set_title('Same vertical datum; tide + surge = storm tide')
 elif kind=='winter':
  fig,axs=plt.subplots(1,2,figsize=(11,4.5));ax=axs[0];ax.add_patch(plt.Rectangle((0,0),d['lake_length_km'],d['lake_width_km'],color='#b9dced'));ax.set_xlim(-12,d['lake_length_km']+15);ax.set_ylim(-10,d['lake_width_km']+15);ax.set_aspect('equal');ax.set_title(f"Unfrozen rectangular lake; wind FROM {d['wind_from']}");ax.set_xlabel(f"East-west length {d['lake_length_km']} km");ax.set_ylabel(f"North-south width {d['lake_width_km']} km");ax.text(0,d['lake_width_km']+6,'NORTH is up; east is right',fontsize=10)
  axs[1].axis('off');axs[1].table(cellText=list(zip(d['times'],d['frequent_gust_mph'],d['visibility_miles'])),colLabels=['Time','Frequent gust mph','Visibility mi'],loc='center',cellLoc='center').scale(1,2);axs[1].set_title('Continuous 00–03 record: hourly summaries')
  fig.text(.02,.01,'Wind/visibility bounds and falling/blowing snow persist through the whole 3-hour interval; these are not isolated instantaneous samples.',fontsize=9)
 elif kind=='advanced':
  fig,axs=plt.subplots(1,2,figsize=(12,6));p=np.array(d['p_hPa']);shift=35*np.log(1000/p);ax=axs[0]
  for T in range(-60,41,10):ax.plot(T+shift,p,color='#cccccc',linewidth=.7)
  ax.plot(np.array(d['T_C'])+shift,p,'ro-',label='Environmental T');ax.plot(np.array(d['Td_C'])+shift,p,'bo-',label='Environmental Td');ax.plot(np.array(d['parcel_C'])+shift,p,'k--o',label='Supplied parcel T')
  ax.set_yscale('log');ax.set_ylim(1000,300);ax.set_yticks(p,[str(z)for z in p]);ax.set_xlim(-20,85);ax.set_xlabel('Temperature (C) along slanted isotherms');ax.set_ylabel('Pressure (hPa), logarithmic');ax.set_title('Skew-T-coordinate training chart');ax.grid(axis='y');ax.legend(fontsize=9)
  j=d['p_hPa'].index(850);ax.annotate('Supplied parcel first saturation: 850 hPa',(d['parcel_C'][j]+shift[j],850),xytext=(-10,730),arrowprops={'arrowstyle':'->'},fontsize=9)
  axs[1].axis('off');axs[1].table(cellText=list(zip(d['return_years'],d['IDF_30min_mm_h'])),colLabels=['Nominal return period (yr)','30-minute intensity (mm/h)'],loc='center',cellLoc='center').scale(1,2);axs[1].set_title('Synthetic site-specific IDF table')
  axs[1].text(.05,.15,'CAPE supplied separately from buoyancy integration: 850 J/kg.\nDo not count raw diagram squares as J/kg.\nReference adiabats are omitted from this training chart.',transform=axs[1].transAxes,fontsize=10)
 elif kind=='case':
  fig,ax=plt.subplots(figsize=(10,3));ax.axis('off');ax.set_title(('Synthetic training values: ' if d.get('synthetic') else 'NHC post-storm estimates: ')+d['name']);ax.table(cellText=list(zip(d['labels'],d['wind_kt'])),colLabels=['Time / stage','Maximum 1-minute sustained wind (kt)'],loc='center',cellLoc='center').scale(1,2.2);ax.text(.01,.03,'Supplied data: no memorization required. 1 kt = 1.15078 mph.',transform=ax.transAxes)
 else:raise ValueError(kind)
 fig.tight_layout(rect=(0,.06,1,.92)if kind in['radar','precip']else(0,.08,1,1)if kind=='profiles'else(0,0,1,1));path.parent.mkdir(parents=True,exist_ok=True);fig.savefig(path,dpi=150,metadata={'Software':'Fieldstone original plot'});plt.close(fig)


def asset(kind,d,prefix):
 name=prefix+('-v4-'if kind in ['radar','profiles']else'-v3-')+kind+'-'+hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()[:12]+'.png';path=MEDIA/name
 if not path.exists():render(kind,d,path)
 raw=path.read_bytes();from PIL import Image
 im=Image.open(path)
 return {'kind':'figure','url':f'/static/media/meteorology-2027/{name}','file':str(path.relative_to(ROOT)),'sha256':hashlib.sha256(raw).hexdigest(),'alt':f'{kind} figure with labelled axes, units and values. '+('Named NHC post-storm estimates.' if kind=='case' and not d.get('synthetic') else 'Original synthetic training data; not operational observations.'),'attribution':'Fieldstone Study Lab; original educational plot'+('; NHC post-storm data'if kind=='case' and not d.get('synthetic') else'; synthetic data'),'license':'CC0 (original plot)'+('; US government data'if kind=='case' and not d.get('synthetic') else ''),'content_type':'image/png','width':im.width,'height':im.height}


def make_item(topic,stem,answer,*,choices=None,criteria=None,assets=None,data=None,numeric=False,tolerance=.05):
 qtype='single_choice'if choices else 'numeric'if numeric else 'short_answer'
 if choices:
  assert answer in choices and len(set(choices))==len(choices)
  choices=list(choices);random.Random(hashlib.sha256(stem.encode()).hexdigest()).shuffle(choices)
 source_key={'met_observations':'observations','met_radar_satellite':'radar','met_profiles':'profiles','met_environment':'wind','met_thunderstorms':'storms','met_winds_tornadoes':'tornado','met_precipitation':'precip','met_rain_impacts':'flood','met_tropical':'tropical','met_winter':'winter','met_heat_drought':'heat','met_lightning_safety':'safety','met_cases':'ian'}.get(topic,'storms')
 return {'kind':'weather_data'if assets else 'weather_reasoning','ask':topic,'topic':topic,'stem':stem,'answer':answer,'reference_answer':str(answer),'accepted':[]if choices or numeric else[str(answer)],'question_type':qtype,'choices':choices or[],'correct_index':choices.index(answer)if choices else None,'points':2.0,'tier':'medium','rubric':('Select the keyed option: '+str(answer))if choices else 'Final-answer numeric scoring in the requested units.'if numeric else 'Two independent one-point criteria; accept scientifically equivalent wording.','rubric_criteria':criteria or[],'grading_context':{'verified_data':data or{},'reference_source':SOURCES[source_key]},'tolerance':tolerance,'explanation':str(answer),'key_value':answer,'error_values':[],'spec':{'source':SOURCES[source_key]},'science_source':SOURCES[source_key],'scenario':None,'needs_figure':bool(assets),'assets':assets or[],'section':LABELS[topic][0],'estimated_seconds':30 if choices else 55 if numeric else 75,'tiebreaker':False}
