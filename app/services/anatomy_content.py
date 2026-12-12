"""Original instructional diagrams and reproducible synthetic A&P observations; no patient data."""
import hashlib,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];FOLDER=ROOT/'data/review/anatomy-2027';MEDIA=ROOT/'app/static/media/anatomy-2027'
BOOK='https://openstax.org/books/anatomy-and-physiology-2e/pages/'
SOURCES={'airway':BOOK+'22-1-organs-and-structures-of-the-respiratory-system','spiro':BOOK+'22-3-the-process-of-breathing','gas':BOOK+'22-5-transport-of-gases','digestive':BOOK+'23-1-overview-of-the-digestive-system','linings':BOOK+'23-5-the-small-and-large-intestines','enzymes':BOOK+'23-7-chemical-digestion-and-absorption-a-closer-look','immune':BOOK+'21-1-anatomy-of-the-lymphatic-and-immune-systems','memory':BOOK+'21-4-the-adaptive-immune-response-b-lymphocytes-and-antibodies','disorders':BOOK+'21-6-diseases-associated-with-depressed-or-overactive-immune-responses'}

def micrograph(key, *, learning=False):
 rows=json.loads((FOLDER/'micrographs/manifest.json').read_text())
 row=next(r for r in rows if r['key']==key)
 if learning != (key=='gastric'):raise ValueError('Learning and exam images must remain separate')
 raw=(ROOT/row['file']).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=row['sha256']:raise ValueError('Original image changed')
 result={k:row[k] for k in ['file','sha256','width','height','content_type','attribution','license']}
 result.update(kind='figure',alt='Unlabelled alimentary-tissue micrograph. Identify only structures visible in this section.')
 if learning:
  result.update(url='/static/media/anatomy-2027/'+Path(row['file']).name,source_url=row['source_url'],license_url=row['license_url'],alt='Normal gastric mucosa, H&E: surface invaginations lead into gastric glands. Original unmodified micrograph.')
 return result

def datasets(v):
 data={'airway':{'schematic':True,'named_regions':['trachea','main bronchi','bronchioles','alveoli'],'alveolar_O2_mmHg':100 if v==1 else 102 if v==2 else 98,'incoming_blood_O2_mmHg':40 if v!=3 else 38,'alveolar_CO2_mmHg':40,'incoming_blood_CO2_mmHg':46},
 'spiro':{'time_s':[0,1,2,3,4,5,6],'reference_L':[0,3.2,3.8,4.,4.,4.,4.]if v==1 else[0,3.6,4.2,4.5,4.5,4.5,4.5]if v==2 else[0,3.,3.6,3.75,3.75,3.75,3.75],'comparison_L':[0,1.8,2.7,3.4,3.8,4.,4.]if v!=3 else[0,1.5,2.4,3.1,3.5,3.75,3.75],'tidal_mL':500 if v==1 else 600 if v==2 else 450,'rate_min':12 if v!=3 else 16,'dead_space_mL':150,'RV_L':1.2 if v==1 else 1.5,'warning':'Synthetic teaching records; comparison alone does not establish a clinical diagnosis. Residual volume is supplied from a separate measurement, not simple spirometry.'},
 'gas':{'P50_mmHg':26.6,'shifted_P50_mmHg':32 if v!=3 else 34,'hill_n':2.7,'PO2_mmHg':[20,40,60,80,100],'Hb_g_dL':[15,10]if v!=3 else[14,9],'capacity_mL_per_g':1.34,'example_saturation':.98,'assumption':'Illustrative Hill curves, not fitted clinical reference ranges. For the content comparison use bound oxygen = 1.34 × Hb × saturation; ignore dissolved oxygen only for this stated simplified calculation.'},
 'digestive':{'route':['Mouth','Pharynx','Esophagus','Stomach','Small intestine','Large intestine','Rectum / anus'],'accessories':['Liver → bile','Gallbladder → stores/releases bile','Pancreas → enzymes and bicarbonate'],'schematic':True},
 'linings':{'regions':['Esophagus','Stomach','Small intestine','Large intestine'],'epithelium':['Stratified squamous, nonkeratinized','Simple columnar; gastric pits/glands','Simple columnar; villi and crypts','Simple columnar; crypts, no villi'],'wall_layers':['Mucosa','Submucosa','Muscularis externa','Serosa/adventitia'],'schematic':'Structural summary, not a photomicrograph or scale drawing.'},
 'enzymes':{'pH':[2,4,6,8],'protein_assay_A':[90,40,5,0]if v==1 else[85,35,3,0],'protein_assay_B':[0,2,25,90]if v!=3 else[0,1,20,85],'fat_assay_with_bile':[5,8,35,80],'fat_assay_without_bile':[1,2,10,25],'units':'Relative assay units under identical substrate/enzyme conditions; constructed illustration, not patient or laboratory measurements. Bile changes access/surface area, not the catalytic enzyme identity.'},
 'immune':{'organs':['Bone marrow','Thymus','Lymph nodes','Spleen','Skin / mucosa'],'processes':['Blood cell production; B-cell maturation','T-cell maturation','Sample tissue-drained lymph','Sample blood-borne antigens','Barrier and local immune defense'],'schematic':True},
 'memory':{'days':[0,3,7,14,21,28,35,42,45,49,56,63],'antibody_AU':[0,0,8,85,50,25,16,12,170,500,380,230]if v==1 else[0,0,6,70,42,20,12,10,150,440,320,190]if v==2 else[0,0,10,100,60,32,20,16,210,600,420,260],'antigen_exposure_days':[0,42],'antigen_identity':'The same antigen is used at both exposures.','units':'Relative antibody assay units; same assay throughout; synthetic teaching data. Antibody concentration alone does not count memory cells or prove protection.'},
 'disorders':{'cases':['A','B','C','D'],'effector':['IgE / mast cells','IgG binds cell receptor','Immune complexes / complement','Antigen-specific T cells'],'context':['Rapid mast-cell mediator release','Receptor function altered','Complex deposition and inflammation','Delayed tissue inflammatory response'],'note':'Simplified mechanism descriptions for comparison; timing or one symptom alone is not a definitive diagnosis.'}}
 if v!=1:
  data['airway'].update(alveolar_O2_mmHg=102 if v==2 else 98,incoming_blood_O2_mmHg=41 if v==2 else 38)
  data['airway']['display_labels']=['A','B','C','D']if v==2 else['D','C','B','A']
  data['gas'].update(P50_mmHg=27 if v==2 else 26,shifted_P50_mmHg=31 if v==2 else 34,Hb_g_dL=[14,9]if v==2 else[16,11],example_saturation=.96 if v==2 else .97,PO2_mmHg=[25,45,65,85,105]if v==2 else[30,50,70,90,110])
  data['enzymes'].update(fat_assay_with_bile=[4,7,40,85]if v==2 else[3,9,45,90],fat_assay_without_bile=[1,3,12,28]if v==2 else[1,4,15,30])
  if v==2:data['spiro']['comparison_L']=[0,2.,3.,3.8,4.2,4.5,4.5]
  order=[2,0,3,1]if v==2 else[3,1,0,2]
  for key in ['regions','epithelium']:data['linings'][key]=[data['linings'][key][n]for n in order]
  data['linings']['display_labels']=['A','B','C','D']
  for key in ['effector','context']:data['disorders'][key]=[data['disorders'][key][n]for n in order]
  data['disorders']['type_key']=[['I','II','III','IV'][n]for n in order]
  organ_order=[3,1,4,0,2]if v==2 else[4,0,2,3,1]
  for key in ['organs','processes']:data['immune'][key]=[data['immune'][key][n]for n in organ_order]
  data['immune']['display_labels']=['A','B','C','D','E']
  data['digestive']['display_labels']=['A','B','C','D','E','F','G']if v==2 else['G','F','E','D','C','B','A']
 return data

def render(kind,d,path):
 import matplotlib
 matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 import numpy as np
 from matplotlib.patches import FancyArrowPatch,Circle,Ellipse
 plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'figure.facecolor':'#fffdf8','axes.facecolor':'#fffdf8'})
 if kind=='airway':
  fig,axs=plt.subplots(1,2,figsize=(11,5));ax=axs[0];ax.set(xlim=(-3,3),ylim=(-1,6));ax.axis('off')
  for x in[-1.4,1.4]:ax.add_patch(Ellipse((x,2),2.5,4,facecolor='#e8dcd1',edgecolor='#927d71'))
  ax.plot([0,0],[5.5,3.2],color='#45695a',linewidth=10)
  for y in np.arange(3.4,5.4,.25):ax.plot([-.13,.13],[y,y],color='#a7b7a1',linewidth=2)
  for sign in[-1,1]:
   ax.plot([0,sign*.9,sign*1.35],[3.2,2.7,1.8],color='#45695a',linewidth=7)
   for off in[-.5,0,.5]:
    x=sign*1.35+off;ax.plot([sign*1.35,x],[1.8,.9],color='#688b79',linewidth=3)
    for dx,dy in[(0,0),(-.12,-.13),(.12,-.13),(0,-.26)]:ax.add_patch(Circle((x+dx,.8+dy),.11,facecolor='#b3d1d0',edgecolor='#628784'))
  labels=d.get('display_labels',['Trachea','Main bronchi','Bronchioles','Alveoli'])
  for text,xy,loc in [(labels[0],(0,4.8),(1,5.3)),(labels[1],(.7,2.8),(1.2,3.9)),(labels[2],(-1.2,1.3),(-2.9,3.8)),(labels[3],(1.4,.6),(.6,-.5))]:ax.annotate(text,xy,xytext=loc,arrowprops={'arrowstyle':'-','color':'#476b60'},fontsize=10)
  ax.set_title('Respiratory tree; lobes not represented; not to scale')
  ax=axs[1];ax.axis('off');ax.set_title('Illustrative alveolar / incoming-blood gas data')
  ax.table(cellText=[['Oxygen',d['alveolar_O2_mmHg'],d['incoming_blood_O2_mmHg']],['Carbon dioxide',d['alveolar_CO2_mmHg'],d['incoming_blood_CO2_mmHg']]],colLabels=['Gas','Alveolar air mmHg','Incoming blood mmHg'],loc='center',cellLoc='center').scale(1,2.3)
 elif kind=='spiro':
  fig,axs=plt.subplots(1,2,figsize=(11,4.7));ax=axs[0]
  for key,label in [('reference_L','Record A'),('comparison_L','Record B')]:ax.plot(d['time_s'],d[key],'o-',label=label)
  ax.set(xlabel='Seconds from start of forced expiration',ylabel='Cumulative expired volume (L)',title='Synthetic forced-expiration records');ax.legend();ax.grid(alpha=.25)
  axs[1].axis('off');axs[1].table(cellText=list(zip(d['time_s'],d['reference_L'],d['comparison_L'])),colLabels=['Time s','Record A L','Record B L'],cellLoc='center',loc='center').scale(1,1.65);fig.text(.5,.01,f'Supplied separately: tidal volume {d["tidal_mL"]} mL; respiratory rate {d["rate_min"]}/min; dead space {d["dead_space_mL"]} mL; RV {d["RV_L"]} L.\nRV is not directly measured by simple spirometry. Curves are illustrative, not a stand-alone diagnosis.',ha='center',fontsize=9)
 elif kind=='gas':
  fig,axs=plt.subplots(1,2,figsize=(11,4.7));x=np.linspace(0,110,220)
  for p,label in[(d['P50_mmHg'],'Curve A'),(d['shifted_P50_mmHg'],'Curve B')]:axs[0].plot(x,100*x**d['hill_n']/(p**d['hill_n']+x**d['hill_n']),label=label)
  axs[0].set(xlabel='Oxygen partial pressure (mmHg)',ylabel='Hemoglobin oxygen saturation (%)',ylim=(0,100),title='Illustrative saturation curves');axs[0].grid(alpha=.25);axs[0].legend()
  axs[1].axis('off');rows=[[po,*[round(100*po**d['hill_n']/(p**d['hill_n']+po**d['hill_n']),1)for p in[d['P50_mmHg'],d['shifted_P50_mmHg']]]]for po in d['PO2_mmHg']];axs[1].table(cellText=rows,colLabels=['PO₂ mmHg','A %','B %'],cellLoc='center',loc='center').scale(1,1.8)
  fig.text(.5,.01,f'Content comparison: Hb {d["Hb_g_dL"][0]} versus {d["Hb_g_dL"][1]} g/dL at equal saturation {100*d["example_saturation"]:g}%.\nUse supplied bound-O₂ model: {d["capacity_mL_per_g"]} mL/g × Hb × saturation fraction; dissolved oxygen omitted by assumption.',ha='center',fontsize=9)
 elif kind=='digestive':
  fig,ax=plt.subplots(figsize=(10,6));ax.axis('off');ax.set(xlim=(0,10),ylim=(-.4,7.8))
  for n,name in enumerate(d.get('display_labels',d['route'])):
   y=7-n;ax.add_patch(plt.Rectangle((1.1,y-.32),3.8,.64,facecolor='#e9eee4',edgecolor='#80947b'))
   label=name+'\n(duodenal entry)'if n==4 and not d.get('display_labels')else name
   ax.text(3,y,label,ha='center',va='center',fontsize=10)
   if n<6:ax.annotate('',(3,y-.67),(3,y-.33),arrowprops={'arrowstyle':'->','color':'#496a52'})
  for n,name in enumerate(d['accessories']):
   y=6-n;ax.text(5.7,y,name,ha='left',va='center',fontsize=9,bbox={'boxstyle':'round,pad=.4','facecolor':'#e5eeee','edgecolor':'#81999a'});ax.annotate('',(4.9,3),(5.55,y),arrowprops={'arrowstyle':'->','color':'#698b88','connectionstyle':'angle3'})
  ax.set_title('Digestive route and accessory contributions\nArrows enter the duodenum; functional flow, not anatomical scale',fontsize=12)
 elif kind=='linings':
  fig,axs=plt.subplots(1,2,figsize=(12,5));axs[0].axis('off');axs[0].table(cellText=list(zip(d.get('display_labels',d['regions']),d['epithelium'])),colLabels=['Region','Epithelial pattern'],loc='center',cellLoc='left',colWidths=[.28,.72]).scale(1,2.4)
  ax=axs[1];ax.axis('off')
  for n,name in enumerate(d['wall_layers']):ax.add_patch(plt.Rectangle((.1,.8-n*.18),.8,.15,facecolor=['#e5c99d','#c9d9c2','#d9b6aa','#c7d8d5'][n],edgecolor='#71816d'));ax.text(.5,.875-n*.18,'Serosa OR adventitia\n(location-dependent)'if n==3 else name,ha='center',va='center',fontsize=10)
  ax.text(.5,.99,'Lumen above; outer surface below',ha='center',fontsize=10);ax.set_title('Wall layers: schematic section');fig.text(.5,.015,'Serosa covers a peritoneal surface; adventitia anchors a segment to surrounding tissue. These are alternative outer coverings.\nStructural teaching summary; not a tissue photomicrograph or scale drawing.',ha='center',fontsize=9)
 elif kind=='enzymes':
  fig,axs=plt.subplots(1,2,figsize=(11,4.7));
  for key,label in [('protein_assay_A','Protein assay A'),('protein_assay_B','Protein assay B'),('fat_assay_with_bile','Fat assay, with bile'),('fat_assay_without_bile','Fat assay, without bile')]:axs[0].plot(d['pH'],d[key],'o-',label=label)
  axs[0].set(xlabel='Assay pH',ylabel='Relative activity (arbitrary units)',title='Constructed controlled-assay comparisons');axs[0].legend(fontsize=9);axs[0].grid(alpha=.25);axs[1].axis('off');axs[1].table(cellText=list(zip(d['pH'],d['protein_assay_A'],d['protein_assay_B'],d['fat_assay_with_bile'],d['fat_assay_without_bile'])),colLabels=['pH','Protein A','Protein B','Fat + bile','Fat − bile'],cellLoc='center',loc='center').scale(1,2);fig.text(.5,.01,'Synthetic assays, not clinical measurements. Matched substrate/enzyme conditions; activity units are not grams of product.',ha='center',fontsize=9)
 elif kind=='immune':
  fig,ax=plt.subplots(figsize=(10,4.7));ax.axis('off');ax.table(cellText=list(zip(d.get('display_labels',d['organs']),d['processes'])),colLabels=['Organ / barrier','Function in immune organization'],loc='center',cellLoc='left',colWidths=[.3,.7]).scale(1,2.5);ax.set_title('Immune organization: functions do not make every organ interchangeable')
 elif kind=='memory':
  fig,axs=plt.subplots(1,2,figsize=(11,4.7));axs[0].plot(d['days'],d['antibody_AU'],'o-',color='#396e59')
  for t in d['antigen_exposure_days']:axs[0].axvline(t,linestyle='--',color='#9d7d40');axs[0].annotate('Antigen exposure',(t,0),xytext=(t+1,300),arrowprops={'arrowstyle':'->','color':'#9d7d40'},fontsize=9)
  axs[0].set(xlabel='Day',ylabel='Relative antibody assay units',title='Synthetic responses: same antigen at both exposures');axs[0].grid(alpha=.25);axs[1].axis('off');axs[1].table(cellText=list(zip(d['days'],d['antibody_AU'])),colLabels=['Day','Antibody AU'],loc='center',cellLoc='center').scale(1,1.35);fig.text(.5,.01,d['units'],ha='center',fontsize=8)
 else:
  fig,ax=plt.subplots(figsize=(11,4.7));ax.axis('off');ax.table(cellText=list(zip(d['cases'],d['effector'],d['context'])),colLabels=['Case','Effector evidence','Observed mechanism'],cellLoc='left',colWidths=[.1,.32,.58],loc='center').scale(1,2.4);ax.set_title('Simplified immune-effector evidence; not a clinical diagnosis');fig.text(.5,.01,d['note'],ha='center',fontsize=9)
 fig.tight_layout(rect=(0,.10,1,1)if kind in['spiro','gas','enzymes','memory','disorders']else(0,.04,1,1));path.parent.mkdir(parents=True,exist_ok=True);fig.savefig(path,dpi=150,metadata={'Software':'Fieldstone original educational diagram'});plt.close(fig)
def asset(kind,variant=1):
 if variant not in[1,2,3]:raise ValueError('Unknown teaching/exam dataset variant')
 d=datasets(variant)[kind];sha=hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()[:12];renderer=2 if kind in['digestive','linings']else 1
 # Learning illustrations are public. New exam datasets are uploaded only as
 # immutable authenticated GCS assets, never left in the public static tree.
 folder=MEDIA if variant==1 else FOLDER/'exam-figures'
 path=folder/f'v{renderer}-{variant}-{kind}-{sha}.png'
 if not path.exists():render(kind,d,path)
 from PIL import Image
 with Image.open(path)as im:w,h=im.size
 descriptions={'airway':'Branching respiratory schematic with four region labels and an alveolar/incoming-blood table of oxygen and carbon-dioxide partial pressures in mmHg.','spiro':'Synthetic cumulative forced-expiration records A and B, plotted against seconds with exact volumes in liters in the adjacent table; separately supplied tidal volume, breathing rate, dead space and residual volume.','gas':'Two illustrative hemoglobin oxygen-saturation curves versus oxygen partial pressure, with a table of percentages and a separately stated oxygen-content comparison model.','digestive':'Simplified digestive route with downward flow arrows and three accessory contributions entering the duodenum; functional flow, not anatomical scale.','linings':'Original structural schematic comparing four regional epithelial patterns and the alimentary wall layers; the outer covering is serosa OR adventitia depending on location. Not a tissue micrograph or scale drawing.','enzymes':'Constructed controlled-assay activity curves and an exact table by pH for two protein assays and fat assays with or without bile; relative activity in arbitrary units.','immune':'Original organ/function comparison table for immune organization and barrier defense; a structural summary without numeric observations.','memory':'Synthetic antibody-response time course with an exact day/relative-assay-unit table and antigen exposures on days 0 and 42.','disorders':'Four labelled simplified cases comparing immune effector evidence and mechanism; timing alone is insufficient for diagnosis.'}
 return {'kind':'figure','file':str(path.relative_to(ROOT)),**({'url':'/static/media/anatomy-2027/'+path.name}if variant==1 else{}),'width':w,'height':h,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'alt':descriptions[kind]+' Original educational evidence, not patient data.','attribution':'Fieldstone; original educational diagram and synthetic data','license':'CC0 (original diagram)','source_url':SOURCES[kind]}
if __name__=='__main__':
 for v in[1,2,3]:
  for k in datasets(v):print(asset(k,v)['file'])
