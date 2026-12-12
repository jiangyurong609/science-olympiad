"""Original marine/estuary practice data; never measurements of a real site.

Variant 1 is teaching; variants 2 and 3 are separate exam stimuli. Physical
salinometer attendance and performance cannot be earned through these records.
"""
from pathlib import Path
import base64
import hashlib
import json
import threading

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / 'data/review/water-quality-2027'
_LOCK = threading.Lock()


def datasets(variant=1):
    assert variant in (1, 2, 3)
    n=variant
    return {
        'estuary': {'stations':['Riverward','Middle','Seaward'],
            'surface_salinity_g_kg':[2+n,10+n,23+n],
            'bottom_salinity_g_kg':[14+n,24+n,31+n],
            'sampling':'Same tidal stage; equal station depths of 8 m. Synthetic snapshot, not a universal estuary profile.'},
        'oxygen': {'depth_m':[0,2,4,6,8],
            'temperature_C':[25+n,25+n,24+n,19+n,18+n],
            'salinity_g_kg':[12+n,12+n,14+n,27+n,28+n],
            'oxygen_mg_L':[8,7,5,2+n/2,1+n/2],
            'sampling':'One daytime synthetic profile. Oxygen reflects production, consumption and transport as well as solubility.'},
        'diel': {'time_hour':[0,4,8,12,16,20,24],
            'oxygen_mg_L':[5,3+n/2,4,7,9+n/2,7,5],
            'pH':[7.9,7.8,7.9,8.15,8.3,8.1,7.9],
            'sampling':'Fixed station, depth and temperature; synthetic measurements, no unique source attribution from correlation.'},
        'monitoring': {'columns':['Before storm','After storm'],
            'rows':[
                ['Nitrate as N (mg N/L)',round(0.4*n,2),round(1.2*n,2)],
                ['Phosphate as P (mg P/L)',round(0.03*n,2),round(0.09*n,2)],
                ['Turbidity (NTU)',3*n,30*n],
                ['Suspended solids (mg/L)',8*n,80*n],
                ['BOD₅ (mg O₂/L)',2,7+n],
                ['Fecal coliform (CFU/100 mL)',10*n,200*n],
                ['Discharge (m³/s)',2,6]],
            'sampling':'Same estuarine outfall, matched tide and depth; synthetic paired samples. No specific pathogen or pollution source is established.'},
        'carbonate': {'stations':['A','B','C'],
            'pH':[8.1,7.8,7.6], 'aragonite_saturation':[3.0,1.1,0.8],
            'temperature_C':[24+n]*3,'salinity_g_kg':[32+n]*3,
            'sampling':'Synthetic carbonate-system outputs; pH alone does not specify saturation. Ω<1 is thermodynamic undersaturation, not a guaranteed dissolution rate.'},
        'enrichment': {'treatments':['Control','+N','+P','+N and P'],
            'relative_growth':[[1.0,3.0,1.1,3.1],[1.0,1.1,3.2,3.3],[1.0,1.2,1.1,3.4]][n-1],
            'uncertainty_each':0.3,
            'sampling':'Matched light, temperature and inoculum; three-day synthetic enrichment. Supplied uncertainty is an absolute ± bound for this exercise, not a statistical confidence interval.'},
        'salinometer': {'salt_g_per_100mL':[1,3,5,7,9,10],
            'exposed_stem_mm':[6+3*n*s for s in [1,3,5,7,9,10]],
            'temperature_C':20,'unknown_exposed_stem_mm':6+3*n*(4+n/2),
            'sampling':'Synthetic student-built hydrometer, freely floating in NaCl solutions at 20 °C; reading is exposed stem length. Calibration and unknown use the same temperature. Percent is grams of NaCl per 100 mL FINAL solution. This exercise earns no physical device credit.'},
        'reef_survey': {'sites':['A','B'],
            'area_m2':[[400,200],[600,300],[300,600]][n-1],
            'parrotfish_above_20cm':[[20,15],[30,18],[18,20]][n-1],
            'grouper_above_30cm':[[8,6],[12,9],[9,12]][n-1],
            'fleshy_algae_cover_pct':[[20,35],[15,30],[25,40]][n-1],
            'recently_killed_coral_cover_pct':[[5,20],[10,25],[15,30]][n-1],
            'sampling':'Synthetic independent student-study transects, not an official Reef Check submission. Counts have already been restricted to fish above the stated length thresholds. Normalize counts by sampled area; cover is already a percentage. Visibility, timing and observer differences remain possible confounders.'},
    }


def render(kind,data,path):
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import pyplot as plt
    with plt.rc_context({'font.size':11,'font.family':'DejaVu Sans'}):
        fig,ax=plt.subplots(figsize=(9,5),layout='constrained')
        fig.suptitle('Synthetic marine/estuary practice data',fontsize=14)
        if kind=='estuary':
            for label,key in [('Surface','surface_salinity_g_kg'),('Bottom, 8 m','bottom_salinity_g_kg')]:
                ax.plot(data['stations'],data[key],marker='o',label=label)
            ax.set(ylabel='Salinity (g/kg)',ylim=(0,36));ax.legend()
        elif kind=='oxygen':
            ax.plot(data['oxygen_mg_L'],data['depth_m'],marker='o',color='#205a47')
            ax.invert_yaxis();ax.set(xlabel='Dissolved oxygen (mg/L)',ylabel='Depth (m)',xlim=(0,10))
            for x,y,t,s in zip(data['oxygen_mg_L'],data['depth_m'],data['temperature_C'],data['salinity_g_kg']):
                ax.annotate(f'{t} °C; {s} g/kg',(x,y),xytext=(8,0),textcoords='offset points')
        elif kind=='diel':
            oxygen_line,=ax.plot(data['time_hour'],data['oxygen_mg_L'],marker='o',color='#205a47',label='DO (mg/L)')
            ax.set(xlabel='Local time (hour)',ylabel='Dissolved oxygen (mg/L)',xticks=data['time_hour'])
            right=ax.twinx();ph_line,=right.plot(data['time_hour'],data['pH'],marker='s',color='#8b4d14',label='pH');right.set_ylabel('pH')
            ax.legend(handles=[oxygen_line,ph_line],loc='upper left')
        elif kind=='monitoring':
            ax.axis('off');table=ax.table(cellText=data['rows'],colLabels=['Parameter',*data['columns']],loc='center',cellLoc='center',colWidths=[.60,.2,.2]);table.auto_set_font_size(False);table.set_fontsize(11);table.scale(1,2)
        elif kind=='carbonate':
            ax.axis('off');rows=[[s,p,o,t,c]for s,p,o,t,c in zip(data['stations'],data['pH'],data['aragonite_saturation'],data['temperature_C'],data['salinity_g_kg'])]
            table=ax.table(cellText=rows,colLabels=['Station','pH','Ω aragonite','Temp (°C)','Salinity (g/kg)'],loc='center',cellLoc='center');table.auto_set_font_size(False);table.set_fontsize(11);table.scale(1,2)
        elif kind=='enrichment':
            ax.bar(data['treatments'],data['relative_growth'],yerr=data['uncertainty_each'],capsize=5,color='#205a47');ax.set(ylabel='Relative growth (control-normalized)',ylim=(0,4))
        elif kind=='salinometer':
            ax.plot(data['salt_g_per_100mL'],data['exposed_stem_mm'],'o-',label='Calibration, 20 °C')
            ax.axhline(data['unknown_exposed_stem_mm'],color='#8b4d14',linestyle='--',label=f'Unknown: {data["unknown_exposed_stem_mm"]:g} mm')
            ax.set(xlabel='NaCl concentration (g/100 mL final solution)',ylabel='Exposed stem length (mm)',xticks=range(1,11));ax.legend()
        elif kind=='reef_survey':
            ax.axis('off')
            rows=[['Surveyed area (m²)',*data['area_m2']],['Parrotfish >20 cm (count)',*data['parrotfish_above_20cm']],['Grouper >30 cm (count)',*data['grouper_above_30cm']],['Fleshy algae cover (%)',*data['fleshy_algae_cover_pct']],['Recently killed coral cover (%)',*data['recently_killed_coral_cover_pct']]]
            table=ax.table(cellText=rows,colLabels=['Measure',*data['sites']],loc='center',cellLoc='center',colWidths=[.65,.175,.175]);table.auto_set_font_size(False);table.set_fontsize(11);table.scale(1,2)
        else:raise ValueError(kind)
        if kind not in {'monitoring','carbonate'}:ax.grid(alpha=.2)
        path.parent.mkdir(exist_ok=True,parents=True);fig.savefig(path,dpi=150,metadata={'Software':'Fieldstone original synthetic data'})
        texts=[]
        for axes in fig.axes:
            artists=[axes.title,*axes.texts]
            if axes.axison:
                for axis in [axes.xaxis,axes.yaxis]:artists.extend([axis.label,*axis.get_majorticklabels()])
            for table in axes.tables:
                cells=table.get_celld();artists.extend(c.get_text()for c in cells.values())
                # Preserve row/column association and repeated numbers. A flat
                # deduplicated list cannot show which discharge belongs to
                # which sampling column in the actual rendered table.
                for row in sorted({r for r,c in cells}):
                    texts.append('Table row '+str(row)+': '+' | '.join(cells[row,c].get_text().get_text()for c in sorted(c for r,c in cells if r==row)))
            legend=axes.get_legend()
            if legend:artists.extend(legend.get_texts())
            texts.extend(a.get_text()for a in artists if a.get_visible()and a.get_text().strip())
        plt.close(fig)
        return list(dict.fromkeys(['Synthetic marine/estuary practice data',*texts]))


def asset(kind,variant=1,private=False):
    from PIL import Image
    data=datasets(variant)[kind];recipe={'kind':kind,'variant':variant,'data':data,'renderer_revision':2 if kind=='diel'else 1}
    digest=hashlib.sha256(json.dumps(recipe,sort_keys=True).encode()).hexdigest()[:12]
    directory=FOLDER/'private-figures'if private else ROOT/'app/static/media/water-quality-2027'
    path=directory/f'{kind}-v{variant}-{digest}.png'
    with _LOCK:
        texts=render(kind,data,path);raw=path.read_bytes();sha=hashlib.sha256(raw).hexdigest()
        out=FOLDER/'figure-visible-text';out.mkdir(exist_ok=True,parents=True)
        (out/(sha+'.json')).write_text(json.dumps({'sha256':sha,'visible_text':texts,'capture_method':'Matplotlib visible text artists after savefig, excluding private model notes'},indent=2)+'\n')
    with Image.open(path)as im:width,height=im.size
    return {'file':str(path.relative_to(ROOT)),'url':('data:image/png;base64,'+base64.b64encode(raw).decode())if private else'/static/media/water-quality-2027/'+path.name,'sha256':sha,'width':width,'height':height,'kind':'figure','content_type':'image/png','alt':f'Synthetic {kind} data, variant {variant}','attribution':'Fieldstone · original synthetic educational figure','license':'CC0-1.0','purpose':'question'if private else'note'}
