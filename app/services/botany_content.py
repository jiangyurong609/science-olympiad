"""Original botany practice models and retained, credited microscopy assets."""
import base64,hashlib,json,shutil,threading
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse,Circle,Rectangle
_RENDER_LOCK=threading.Lock()
ROOT=Path(__file__).resolve().parents[2];FOLDER=ROOT/'data/review/botany-2027'


def records(v=0):
    return {
      'cells-tissues':{'scale_bar_pixels':[200,240,300][v],'scale_bar_micrometres':[100,120,150][v],'cell_pixels':[60,70,90][v],'numeric_answer':[30,35,45][v],'numeric_task':'Find the cell length in micrometres from its pixel length and the pixel/physical length of the scale bar. This is a synthetic measurement record, not a scale inferred from an attached micrograph.'},
      'leaves-stomata':{'start_g':[100,112.4,150][v],'end_g':[98.6,110.6,147.6][v],'control_evaporation_g':[0.2,0.3,0.6][v],'minutes':30,'numeric_answer':[0.04,0.05,0.06][v],'numeric_task':'Calculate mean plant water-loss rate in g/min after subtracting the matched nonplant evaporation control; water uptake/storage differences are stipulated negligible.'},
      'transport-storage':{'tracer_distance_cm':[18,24,35][v],'minutes':[15,16,20][v],'numeric_answer':[1.2,1.5,1.75][v],'numeric_task':'Calculate average observed tracer-front speed in cm/min. This does not measure the speed of every individual molecule or prove a transport mechanism.'},
      'photosynthesis-respiration':{'net_CO2_uptake':[6,8,10][v],'respiration_CO2_release':[2,3,4][v],'numeric_answer':[8,11,14][v],'units':'micromol CO2 m^-2 s^-1','assumption':'Respiration rate is unchanged between the measured dark and light conditions; gross photosynthesis equals net CO2 uptake plus respiration CO2 release.','numeric_task':'Calculate gross photosynthetic CO2 fixation using the stipulated rate balance.'},
      'seeds-propagation':{'tested':[80,90,96][v],'germinated':[48,63,72][v],'numeric_answer':[60,70,75][v],'numeric_task':'Calculate germination percentage. Each seed counts once; observation period and germination criterion are identical.'},
      'genetics-breeding':{'cross':'Aa × aa','total_offspring':[120,160,240][v],'dominance':'A completely dominant to a; diploid parents, random fertilization, equal viability, no segregation distortion','numeric_answer':[60,80,120][v],'numeric_task':'Find the expected number of offspring showing the dominant phenotype. Expected number is not a guarantee for an observed sample.'},
      'global-cycles':{'GPP':[420,480,560][v],'autotrophic_respiration':[160,180,210][v],'numeric_answer':[260,300,350][v],'units':'g C m^-2 yr^-1','numeric_task':'Calculate net primary production from gross primary production minus plant autotrophic respiration. Do not subtract heterotrophic respiration again.'},
      'competition-communities':{'single_species_mass_per_plant_g':[60,72,80][v],'mixed_species_mass_per_focal_plant_g':[48,54,56][v],'total_density_per_pot':10,'numeric_answer':[20,25,30][v],'numeric_task':'Calculate percentage reduction in focal-plant mean dry mass relative to its single-species control. Both treatments have equal total plant density and environmental conditions. This contrast alone cannot separate resource competition from other interactions.'},
      'hormones-tropisms':{'auxin_relative':[0,1,10,100],'root_relative_elongation':[1,1.4,0.8,0.25] if v!=2 else[1,1.3,0.7,0.2],'shoot_relative_elongation':[1,1.1,1.5,1.7]if v!=2 else[1,1.15,1.6,1.8],'model':'Synthetic normalized tissue responses under the same stated assay; values are not universal species thresholds.'},
      'flowers-fertilization':{'diagram_labels':({'A':'stigma','B':'anther','C':'style','D':'ovary','E':'ovule','F':'sepal'} if v!=2 else{'C':'stigma','A':'anther','F':'style','B':'ovary','D':'ovule','E':'sepal'})},
      'roots-uptake':{'layers_outside_to_inside':['epidermis','cortex','endodermis','pericycle','vascular tissues'],'model':'Radial section simplified for pathway reasoning, not a claim of one universal root geometry.'},
      'groups-life-cycles':{'cycle':['sporophyte 2n','meiosis','spores n','mitosis','gametophyte n','mitosis','gametes n','fertilization','zygote 2n','mitosis','sporophyte 2n']},
      'health-diagnosis':{'observations':['Older leaves yellow first','Matched complete-nutrient controls stay green','No organism detected by the supplied screening test'],'boundary':'These observations can support nutrient stress; a negative limited screen does not exclude every pathogen. Plant, soil and tissue context are still needed.'},
      'plant-products':{'examples':['potato stem tuber','carrot storage root','cotton seed hair','wood secondary xylem','wheat grain includes fruit wall and seed tissues'],'boundary':'Classify organ/tissue identity and justified use; do not assume every plant stores the same compound in the same organ.'},
      'history-evolution':{'evidence':'Fossils demonstrate traits were present by the age of a retained deposit. They do not establish exact origins; phylogenies are branching relationships, not ladders.'},
      'stems-growth':{'traits':'Typical primary eudicot stem vascular bundles form a ring; typical monocot stem bundles are scattered. Arrangement is anatomical evidence, not a universally sufficient taxonomic test.'},
    }


def _chart(kind,v,path):
    d=records(v);fig,ax=plt.subplots(figsize=(8,4.8),dpi=150);ax.set_facecolor('white')
    if kind=='flower':
        ax.set(xlim=(-3,3),ylim=(-1,7));ax.axis('off')
        for x,y,w,h,angle in [(-1.1,3,1.6,4.5,-25),(1.1,3,1.6,4.5,25)]:ax.add_patch(Ellipse((x,y),w,h,angle=angle,fc='#f3d2e0',ec='#9b657b'))
        ax.plot([0,0],[1.4,5.7],color='#326b45',lw=10);ax.add_patch(Ellipse((0,1.4),1.2,1.5,fc='#b9d8b8',ec='#326b45',lw=2));ax.add_patch(Ellipse((0,5.7),1,.22,fc='#326b45'))
        ax.add_patch(Ellipse((0,1.4),.35,.5,fc='#f4d484',ec='#8a742d'))
        for x in [-1.5,1.5]:ax.plot([x,x],[1.3,4.5],color='#598558',lw=3);ax.add_patch(Ellipse((x,4.5),.45,1,angle=20 if x>0 else-20,fc='#ecc454',ec='#8a742d'))
        for x in [-.7,.7]:ax.add_patch(Ellipse((x,.8),.45,1.7,angle=55 if x<0 else-55,fc='#6b9d62',ec='#326b45'))
        # End on the anther body, clear of the filament that enters its centre.
        positions={'stigma':(0,5.7),'anther':(1.62,4.78),'style':(0,3.6),'ovary':(.5,1.4),'ovule':(0,1.4),'sepal':(-.8,.8)}
        destinations={'stigma':(2.3,6.3),'anther':(2.3,4.7),'style':(2.3,3.6),'ovary':(2.3,2.2),'ovule':(2.3,.8),'sepal':(-2.7,.5)}
        for label,name in d['flowers-fertilization']['diagram_labels'].items():ax.annotate(name if v==0 else label,xy=positions[name],xytext=destinations[name],arrowprops={'arrowstyle':'->'},fontsize=11)
        ax.set_title('Generalized flower · schematic, not to scale')
    elif kind=='root':
        ax.axis('off');ax.set(xlim=(-3,3),ylim=(-2,2));colors=['#d8e6d1','#d4c7a1','#bc835c','#d5aa76','#9db6c9']
        for rad,c in zip([1.8,1.5,.9,.78,.65],colors):ax.add_patch(Circle((-.6,0),rad,fc=c,ec='#555'))
        for name,y,rad in [('epidermis',1.8,1.8),('cortex',1.1,1.3),('endodermis',.2,.9),('pericycle',-.7,.78),('vascular tissues',-1.5,.5)]:ax.annotate(name,xy=(-.6+rad*.7,rad*.6),xytext=(1.5,y),arrowprops={'arrowstyle':'->'},fontsize=10)
        ax.set_title('Simplified radial root layers · not to scale')
    elif kind=='hormones':
        r=d['hormones-tropisms'];xs=list(range(4));width=.36
        ax.bar([x-width/2 for x in xs],r['root_relative_elongation'],width,label='Root tissue',color='#38785b')
        ax.bar([x+width/2 for x in xs],r['shoot_relative_elongation'],width,label='Shoot tissue',color='#c18a37')
        ax.set(xticks=xs,xticklabels=r['auxin_relative'],xlabel='Relative auxin dose (arbitrary units; categorical groups)',ylabel='Elongation relative to untreated tissue',title='Synthetic tissue-response assay',ylim=(0,2.15))
        ax.legend();ax.set_axisbelow(True);ax.grid(axis='y',alpha=.2)
    elif kind=='cycle':
        ax.axis('off');ax.set(xlim=(0,10),ylim=(0,5));boxes=[('Sporophyte (2n)',(0,3)),('Spores (n)',(3.8,3)),('Gametophyte (n)',(7,3)),('Gametes (n)',(7,0)),('Zygote (2n)',(0,0))]
        for label,(x,y)in boxes:ax.add_patch(Rectangle((x,y),2.8,1,fc='#d9e8dc',ec='#326b45'));ax.text(x+1.4,y+.5,label,ha='center',va='center',fontsize=9)
        arrows=[((2.8,3.5),(3.8,3.5),'meiosis'),((6.6,3.5),(7,3.5),'mitosis'),((8.4,3),(8.4,1),'mitosis'),((7,.5),(2.8,.5),'fertilization'),((1.4,1),(1.4,3),'mitosis')]
        for a,b,label in arrows:ax.annotate('',xy=b,xytext=a,arrowprops={'arrowstyle':'->'});ax.text((a[0]+b[0])/2,(a[1]+b[1])/2+.15,label,ha='center',fontsize=8)
        ax.set_title('Generalized land-plant life cycle · stages and ploidy')
    else:raise ValueError(kind)
    fig.tight_layout();fig.savefig(path,metadata={'Software':'Fieldstone original botany model'});plt.close(fig)


def asset(kind,v=0,private=False):
    folder=FOLDER/'figure-candidates' if private else ROOT/'app/static/media/botany-2027';folder.mkdir(exist_ok=True,parents=True);p=folder/f'{kind}-v{v}.png'
    with _RENDER_LOCK:
        if not p.exists():_chart(kind,v,p)
    return descriptor(p,kind,private,{'attribution':'Fieldstone · original synthetic diagram','attribution_url':'https://science-olympiad.com','license':'CC BY 4.0','license_url':'https://creativecommons.org/licenses/by/4.0/'},note='Original synthetic model; read labels and stated assumptions. Not a physical specimen measurement.')


def descriptor(path,key,private,rights,note):
    from PIL import Image
    raw=path.read_bytes();w,h=Image.open(path).size
    return {'file':str(path.relative_to(ROOT)),'url':'data:image/png;base64,'+base64.b64encode(raw).decode() if private else'/static/media/botany-2027/'+path.name,'sha256':hashlib.sha256(raw).hexdigest(),'width':w,'height':h,'kind':'photo' if 'image-candidates'in str(path)else'diagram','content_type':'image/png','label':'Botany specimen' if 'image-candidates'in str(path)else'Botany diagram','alt':'Botany specimen micrograph' if 'image-candidates'in str(path)else'Botany diagram','note':note,'purpose':'note',**rights}


def photo(key,private=False):
    r=next(r for r in json.load(open(FOLDER/'image-candidates.json'))if r['key']==key);p=ROOT/r['file'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
    if not private:
        dest=ROOT/'app/static/media/botany-2027'/p.name;dest.parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(p,dest);p=dest
    result=descriptor(p,key,private,{'attribution':r['artist']+' · '+r['license'],'attribution_url':r['source_url'],'license':r['license'],'license_url':r['license_url']},note=('Stained plant section; colors reflect preparation. No measurement scale is supplied.'if private else r['identity_private']+'. Stained section; colors reflect preparation. No measurement scale supplied.'))

    result.update(kind='photo', label='Plant micrograph' if private else r['identity_private'], alt='Stained plant section' if private else r['identity_private'])
    return result
