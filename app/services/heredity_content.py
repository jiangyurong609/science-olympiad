"""Original genetics stimuli. Training and the two exam datasets are distinct."""
import hashlib
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
FOLDER=ROOT/'data/review/heredity-2027'
MEDIA=ROOT/'app/static/media/heredity-2027'


def datasets(variant):
    if variant not in {1,2,3}:raise ValueError('Unknown dataset')
    n=variant+2
    return {
      'crosses':{'parents':'AaBb × AaBb','gametes':['AB','Ab','aB','ab'],
        'worked_square':variant==1,
        'offspring_counts':[[91,33,28,8],[174,58,65,23],[265,94,86,35]][variant-1],
        'phenotype_order':['A_B_','A_bb','aaB_','aabb'],
        'testcross_dominant_offspring':[6,8,10][variant-1],
        'assumptions':'Diploid organism; complete dominance at each locus; independent assortment; no viability differences. Counts are synthetic observations, not exact expected ratios.'},
      'pedigree':{'affected_children':[['II-1','II-3'],['II-2','II-3'],['II-1','II-2']][variant-1],
        'child_sexes':[['female','male','male'],['male','female','male'],['male','female','female']][variant-1],
        'assumptions':'I-1 is an unaffected male; I-2 an unaffected female; three biological children are shown. Fully penetrant single-locus trait; no new variants or phenocopies. Examine dominant/recessive autosomal or X-linked models; do not assume carrier state from unfilled symbols.'},
      'division':{'diploid_chromosomes':2*n,'homolog_pairs':n,
        'schematic_revision':2,
        'observations':[['A','homologous pairs aligned at equator'],['B','homologs move apart; sister centromeres stay together'],['C','sister centromeres separate in a haploid cell']],
        'karyotype':'Synthetic count record: two copies of autosomes 1–22, except three copies of chromosome '+str([21,18,13][variant-1])+', plus XX. Not a clinical photograph.',
        'extra_autosome':[21,18,13][variant-1]},
      'replication':{'top_template_3to5':['TACGACTTGACG','TACCTAGGTCGA','TACGGACTACGT'][variant-1],
        'fork_motion':'right','top_template_left_end':'3′','top_template_right_end':'5′',
        'bottom_template_left_end':'5′','bottom_template_right_end':'3′',
        'polymerase_rule':'DNA polymerase extends a pre-existing 3′ OH, synthesizing 5′ to 3′. Leading and lagging refer to direction relative to this moving fork.'},
      'mutation':{'reference_coding_5to3':['ATGGAATTTCCGTAA','ATGGAAGGTTTCTAA','ATGGAACCTGGTTAA'][variant-1],
        'schematic_revision':2,
        'variants':{'S':'Change the first GAA codon to GAG','M':'Change the first GAA codon to GTA','N':'Change the first GAA codon to TAA','F':'Insert A immediately after the first six coding bases'},
        'provided_code':{'AUG':'Met/start','GAA':'Glu','GAG':'Glu','GUA':'Val','UUU':'Phe','UUC':'Phe','CCG':'Pro','CCU':'Pro','GGU':'Gly','UAA':'Stop'},
        'assumptions':'Compare the stated coding strand, read 5′ to 3′ from its initial ATG. Only the stated change occurs; do not infer clinical severity from a variant class alone.'},
      'transcription':{'coding_5to3':['ATGGAAgtacagTTTTAA','ATGGAAgtctagGGTTAA','ATGCCAgttcagGAATAA'][variant-1],
        'notation':'Uppercase segments are retained exons; lowercase segment is one intron removed from the primary transcript. These are short synthetic sequence models, not complete real genes.',
        'reporter_mRNA_AU':[[8,40,4],[12,60,6],[6,30,3]][variant-1],
        'conditions':['baseline','activator added','repressor added'],
        'control':'Matched reporter constructs and cell numbers; equal RNA stability stipulated for this experiment.'},
      'translation':{'mRNA_5to3':['AUG GAA UUU CCG UAA','AUG UUC CCG GAA UAA','AUG GGU CCA UUC UAA'][variant-1],
        'provided_code':{'AUG':'Met/start','GAA':'Glu','UUU':'Phe','UUC':'Phe','CCG':'Pro','CCA':'Pro','GGU':'Gly','UAA':'Stop'},
        'assumptions':('Initiate at the displayed AUG and read the displayed frame, using the standard code entries provided. Write every RNA strand with 5′/3′ ends. '+('Stop codons are recognized by release factors, not stop-bearing tRNAs.'if variant==1 else'End the peptide at the first in-frame stop codon; do not count Stop as an amino acid.'))},
      'population':{'N':1000,'AA_Aa_aa':[[490,420,90],[640,320,40],[360,480,160]][variant-1],
        'migrant_fraction':[.1,.2,.15][variant-1],'migrant_A_frequency':[.2,.4,.8][variant-1],
        'relative_fitness_AA_Aa_aa':[1,1,.5],
        'drift_replicates':[[.6,.4,.7,.3],[.8,.6,.7,.9],[.4,.5,.7,.8]][variant-1],
        'note':'Synthetic diploid two-allele population. Count alleles directly before testing Hardy–Weinberg genotype expectations. Migration is the stated replacement fraction of the final breeding population; fitness values describe survival, before reproduction.'},
      'pcr':{'initial_double_stranded_templates':[3,5,7][variant-1],'cycles':[5,6,7][variant-1],
        'temperatures_C':[95,58,72],'target_bp':[240,320,410][variant-1],
        'lanes':['size ladder','positive control','no-template control','sample A','sample B'],
        'bands_bp':[[100,200,300,400,500],[[240],[320],[410]][variant-1],[],[[240],[320],[410]][variant-1],[]],
        'note':'Synthetic endpoint PCR. The theoretical doubling calculation assumes perfect efficiency and sufficient reagents. A negative sample without its own extraction/amplification control is inconclusive for target absence.'},
    }


def render(kind,data,path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle,Rectangle
    plt.rcParams.update({'font.size':11,'figure.facecolor':'#fffdf8','axes.facecolor':'#fffdf8'})
    fig,ax=plt.subplots(figsize=(11,6));ax.axis('off')
    if kind=='crosses':
        gametes=data['gametes'];cells=[]
        for a in gametes:
            cells.append([''.join(sorted([a[0],b[0]],key=lambda c:(c.lower(),c.islower())))+''.join(sorted([a[1],b[1]],key=lambda c:(c.lower(),c.islower())))for b in gametes])
        if not data['worked_square']:cells=[['?'for _ in gametes]for _ in gametes]
        table=ax.table(cellText=cells,rowLabels=gametes,colLabels=gametes,loc='upper center',cellLoc='center',bbox=[.08,.36,.66,.5]);table.auto_set_font_size(False);table.set_fontsize(11)
        ax.text(.8,.65,'Parents\nAaBb × AaBb\n\nGametes: row / column\nEach combination: 1/16',transform=ax.transAxes,ha='center')
        ax.text(.05,.16,'Observed offspring: '+', '.join(f'{p}: {n}'for p,n in zip(data['phenotype_order'],data['offspring_counts'])),transform=ax.transAxes)
        ax.text(.05,.05,'Assumptions: complete dominance, independent assortment and no viability differences.',transform=ax.transAxes)
        ax.set_title('Synthetic inheritance records; observed counts can vary from expectations')
    elif kind=='pedigree':
        ax.set(xlim=(0,10),ylim=(0,6));ax.plot([3,7],[4.8,4.8],color='#3b5f52');ax.plot([5,5],[4.8,3.2],color='#3b5f52');ax.plot([2,8],[3.2,3.2],color='#3b5f52')
        people=[('I-1',3,4.8,'male',False),('I-2',7,4.8,'female',False)]+[(f'II-{i+1}',x,2.4,sex,f'II-{i+1}'in data['affected_children'])for i,(x,sex)in enumerate(zip([2,5,8],data['child_sexes']))]
        for label,x,y,sex,affected in people:
            if label.startswith('II'):ax.plot([x,x],[3.2,y+.25],color='#3b5f52')
            patch=Rectangle((x-.25,y-.25),.5,.5)if sex=='male'else Circle((x,y),.25)
            patch.set(facecolor='#264f43'if affected else'white',edgecolor='#264f43');ax.add_patch(patch);ax.text(x,y-.6,label,ha='center')
        ax.text(5,.65,'Square: male; circle: female; filled: affected; unfilled: unaffected.\nUnfilled symbols do not distinguish carriers. Read the stated penetrance assumptions.',ha='center');ax.set_title('Synthetic family; test inheritance models against all observed relatives')
    elif kind=='replication':
        ax.set(xlim=(0,12),ylim=(0,6));ax.plot([1,8,11],[4.5,3,3],color='#385f52',linewidth=2);ax.plot([1,8,11],[1.5,3,3],color='#385f52',linewidth=2)
        ax.text(.5,4.6,'3′');ax.text(11.2,3.25,'5′');ax.text(.5,1.3,'5′');ax.text(11.2,2.65,'3′')
        ax.annotate('Fork moves right',xy=(10,5),xytext=(6,5),arrowprops={'arrowstyle':'->'});ax.text(4,4.5,'Template A: 3′ '+data['top_template_3to5']+' 5′',ha='center');ax.text(4,1,'Template B: antiparallel complement',ha='center')
        ax.annotate('',xy=(7,3.5),xytext=(2,4.05),arrowprops={'arrowstyle':'->','color':'#a56b37','lw':3});ax.text(3.5,3.2,'Nascent strand C',ha='center')
        for x,y in[(2,1.9),(4,2.3),(6,2.7)]:ax.annotate('',xy=(x,y),xytext=(x+1.2,y+.22),arrowprops={'arrowstyle':'->','color':'#a56b37','lw':3})
        ax.text(4,.4,'Arrows show nascent synthesis direction. Schematic, not to scale.',ha='center');ax.set_title('A moving DNA replication fork')
    elif kind=='division':
        plt.close(fig);fig=plt.figure(figsize=(12,8));grid=fig.add_gridspec(2,3,height_ratios=[1,1.1]);n=data['homolog_pairs']
        def chromosome(panel,x,y,color,duplicated=True):
            if duplicated:
                panel.plot([x-.08,x+.08],[y-.13,y+.13],color=color,lw=2)
                panel.plot([x-.08,x+.08],[y+.13,y-.13],color=color,lw=2)
            else:panel.plot([x,x],[y-.13,y+.13],color=color,lw=2)
        for j,label in enumerate(['A','B','C']):
            panel=fig.add_subplot(grid[0,j]);panel.set(xlim=(-2,2),ylim=(-1.5,1.5));panel.axis('off');panel.add_patch(Circle((0,0),1.4,fill=False,edgecolor='#899b91'));panel.set_title('Cell '+label)
            for k in range(n):
                y=-.9+1.8*k/max(n-1,1)
                if j==0:
                    chromosome(panel,-.24,y,'#965751');chromosome(panel,.24,y,'#365f76')
                else:
                    color='#965751'if k%2==0 else'#365f76'
                    chromosome(panel,-.85,y,'#965751'if j==1 else color,j==1)
                    chromosome(panel,.85,y,'#365f76'if j==1 else color,j==1)
            panel.axvline(0,color='#a7aea7',ls=':',lw=1)
            if j>0:
                panel.annotate('',xy=(-1.25,0),xytext=(-.4,0),arrowprops={'arrowstyle':'->','color':'#777'})
                panel.annotate('',xy=(1.25,0),xytext=(.4,0),arrowprops={'arrowstyle':'->','color':'#777'})
        panel=fig.add_subplot(grid[1,:]);panel.axis('off');panel.set(xlim=(-.7,11.7),ylim=(-.5,2.2));panel.set_title('Separate human karyotype model: count chromosome copies; schematic, not a micrograph')
        for k in range(23):
            col=k%12;row=k//12;y=1.5-row*1.2;copies=3 if k+1==data['extra_autosome'] else 2
            for c in range(copies):chromosome(panel,col+(c-(copies-1)/2)*.18,y,'#465f53')
            panel.text(col,y-.35,str(k+1)if k<22 else'XX',ha='center',fontsize=9)
        fig.text(.5,.01,f'A and B start from a species with 2n = {data["diploid_chromosomes"]}; C is in its second meiotic division. Each X has two joined sister chromatids. Each line is one separated chromatid.',ha='center',fontsize=9);fig.subplots_adjust(hspace=.28,bottom=.08)
    elif kind=='population':
        ax.table(cellText=[['AA',data['AA_Aa_aa'][0]],['Aa',data['AA_Aa_aa'][1]],['aa',data['AA_Aa_aa'][2]]],colLabels=['Genotype','Observed individuals'],loc='upper left',bbox=[.04,.4,.4,.45],cellLoc='center')
        ax.text(.52,.8,f'Migration: {100*data["migrant_fraction"]:g}% of final population\ncomes from migrants with A frequency {data["migrant_A_frequency"]}.\n\nRelative survival: AA = 1, Aa = 1, aa = 0.5.\nApply only when the task specifies survival selection.',transform=ax.transAxes,va='top')
        ax.text(.05,.2,'A frequencies after one generation in independent small-population replicates:\n'+', '.join(map(str,data['drift_replicates']))+'. Treat these as observations, not proof of a unique mechanism.',transform=ax.transAxes);ax.set_title('Synthetic population records; distinguish observed allele counts from model expectations')
    elif kind=='pcr':
        ax.set(xlim=(-.7,4.7),ylim=(0,650));ax.axis('on');ax.spines[['top','right','bottom']].set_visible(False);ax.set_ylabel('Fragment size (bp); schematic migration scale')
        for lane,bands in enumerate(data['bands_bp']):
            for size in bands:ax.plot([lane-.2,lane+.2],[size,size],linewidth=5,color='#365d50')
        ax.set_xticks(range(5),data['lanes'],rotation=12);ax.set_yticks([100,200,300,400,500]);ax.set_title('Synthetic PCR gel: controls are part of the evidence')
        fig.text(.5,.02,f'Cycle temperatures: 95°C → 58°C → 72°C. Ideal amplification case: {data["initial_double_stranded_templates"]} starting double-stranded templates, {data["cycles"]} cycles.',ha='center',fontsize=10);fig.subplots_adjust(bottom=.2)
    else:
        if kind=='division':
            rows=data['observations']+[['Diploid starting cell',str(data['diploid_chromosomes'])+' chromosomes'],['Karyotype count',data['karyotype']]]
        elif kind=='mutation':rows=[['Coding strand 5′ → 3′',data['reference_coding_5to3']],*data['variants'].items(),['Provided RNA codons',', '.join(k+'='+v for k,v in data['provided_code'].items())]]
        elif kind=='transcription':rows=[['Coding DNA, 5′ → 3′',data['coding_5to3']],['Exon/intron convention',data['notation']],*[[k,str(v)+' mRNA assay units']for k,v in zip(data['conditions'],data['reporter_mRNA_AU'])],['Control',data['control']]]
        elif kind=='translation':rows=[['mRNA, 5′ → 3′',data['mRNA_5to3']],*data['provided_code'].items(),['Reading convention',data['assumptions']]]
        else:raise ValueError(kind)
        import textwrap
        rows=[[str(k),'\n'.join(textwrap.wrap(str(v),62))]for k,v in rows];tab=ax.table(cellText=rows,colLabels=['Record / label','Observation supplied'],cellLoc='left',loc='center',colWidths=[.24,.76]);tab.auto_set_font_size(False);tab.set_fontsize(10)
        for n,(_,value)in enumerate(rows,1):
            for col in[0,1]:tab[n,col].set_height(max(.075,.035*(value.count('\n')+1)+.035))
        ax.set_title('Synthetic '+kind+' evidence; use the stated strand direction and assumptions')
    fig.savefig(path,dpi=150,bbox_inches='tight')
    # Keep a private record of actual rendered text for whole-paper cueing audits.
    # Dataset notes that are not printed must never be treated as student-visible.
    import json
    from matplotlib.text import Text
    visible=[]
    for label in fig.findobj(match=Text):
        if not label.get_visible() or not label.get_text().strip():continue
        if label.axes is not None and not label.axes.axison and label in [*label.axes.get_xticklabels(),*label.axes.get_yticklabels()]:continue
        visible.append(label.get_text())
    folder=FOLDER/'figure-visible-text';folder.mkdir(exist_ok=True,parents=True)
    image_sha=hashlib.sha256(Path(path).read_bytes()).hexdigest()
    (folder/(image_sha+'.json')).write_text(json.dumps({'sha256':image_sha,'text':visible},indent=1)+'\n')
    plt.close(fig)


def asset(kind,variant):
    data=datasets(variant)[kind]
    import json
    sha=hashlib.sha256(json.dumps({'data':data,'renderer_revision':3},sort_keys=True).encode()).hexdigest()[:12]
    folder=MEDIA if variant==1 else FOLDER/'exam-figures'
    folder.mkdir(parents=True,exist_ok=True);path=folder/f'v{variant}-{kind}-{sha}.png'
    if not path.exists():render(kind,data,path)
    from PIL import Image
    width,height=Image.open(path).size
    descriptions={
        'crosses':'A gamete grid for AaBb × AaBb and four observed phenotype counts, under complete dominance, independent assortment and equal viability.',
        'pedigree':'A two-generation synthetic pedigree with unaffected parents, three children, sex symbols and an affected-status legend.',
        'division':'Three chromosome-division schematics labelled A–C and a separate human karyotype count model. X shapes have two joined sister chromatids; single lines are separated chromatids.',
        'replication':'A replication fork moving right, antiparallel parental templates with 5′ and 3′ ends, and arrows for nascent strand synthesis.',
        'mutation':'A directed coding-DNA reference, four specified variant changes, and supplied RNA-codon meanings.',
        'transcription':'A directed coding-DNA sequence with uppercase exons and a lowercase intron, plus controlled reporter-mRNA measurements.',
        'translation':'A directed mRNA sequence and supplied standard-code entries, including the stop signal.',
        'population':'A table of AA, Aa and aa counts, migration fraction and migrant allele frequency, genotype-specific relative survival, and four observed replicate allele frequencies.',
        'pcr':'A synthetic PCR gel with a size ladder, positive and no-template controls, two samples, cycle temperatures and an ideal-amplification setup.'}
    result={'file':str(path.relative_to(ROOT)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'width':width,'height':height,'kind':'figure','content_type':'image/png','alt':descriptions[kind],'attribution':'Fieldstone; original instructional diagram and synthetic records','license':'CC0 (original diagram)'}
    if variant==1:result['url']='/static/media/heredity-2027/'+path.name
    return result
