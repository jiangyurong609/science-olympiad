"""Original public learning schematics for advanced genetics, never copied textbook figures."""
import hashlib,json
from app.services.heredity_content import ROOT,MEDIA

ALT={
 'ribosome':'Three simplified translation steps show mRNA 5′ to 3′, E/P/A sites, initiator tRNA in P, incoming charged tRNA in A, peptide transfer to the A-site tRNA, and translocation with empty-tRNA exit.',
 'monohybrid':'A two-by-two Aa × Aa gamete grid and comparison of possible test-cross outcomes for AA × aa versus Aa × aa. Finite all-dominant offspring do not prove AA.',
 'nonmendelian':'A symmetric three-strain complementation matrix. M means a mutant diploid phenotype; N means a normal diploid phenotype. Self-cross controls are mutant.',
 'linkage':'Two-locus homolog phase models distinguish coupling AB/ab from repulsion Ab/aB. A crossover between nonsister chromatids produces two parental and two recombinant chromatids in a simplified single-exchange example.',
 'uv-repair':'Nucleotide excision repair removes a lesion-containing segment from one damaged strand, retains the other strand as template, fills the gap and seals the remaining nick.',
 'lac':'A separate lacI regulatory gene supplies diffusible repressor; the operon has a CAP site, promoter, operator and lacZYA. Allolactose reduces repressor binding; cAMP-CAP enhances initiation under low glucose.',
 'trp':'E. coli trp control: tryptophan-bound TrpR reduces initiation; leader translation regulates competing 2:3 antiterminator and 3:4 terminator structures. An initial 1:2 pause helps synchronize transcription and translation.',
 'sanger':'A synthetic four-lane chain-termination ladder, with smaller fragments farther down. Read the labelled lane of each band from the shortest fragment upward to obtain the newly synthesized strand.',
}

def render(kind,path):
 import matplotlib
 matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 from matplotlib.patches import Rectangle,Arc
 plt.rcParams.update({'font.size':11,'figure.facecolor':'#fffdf8','axes.facecolor':'#fffdf8'})
 fig,ax=plt.subplots(figsize=(11,6));ax.axis('off');ax.set(xlim=(0,12),ylim=(0,7))
 def box(x,y,w,label,color='#e0e9df'):
  ax.add_patch(Rectangle((x,y),w,.55,facecolor=color,edgecolor='#597063'));ax.text(x+w/2,y+.275,label,ha='center',va='center',fontsize=10)
 def arrow(start,end,label=None):
  ax.annotate('',end,start,arrowprops={'arrowstyle':'->','color':'#3f6556','lw':1.7})
  if label:ax.text((start[0]+end[0])/2,(start[1]+end[1])/2+.2,label,ha='center',fontsize=9)
 if kind=='ribosome':
  fig.set_size_inches(11,9)
  ax.set_title('A simplified first elongation cycle after initiation')
  for row,(title,codons,chain_site,chain)in enumerate([
      ('1. Initiator Met-tRNA in P; next charged tRNA enters A',['','AUG','GAA'],5,'Met'),
      ('2. Peptide transfers from P-site tRNA to A-site tRNA',['','AUG','GAA'],8,'Met–Glu'),
      ('3. Translocation; peptidyl-tRNA now in P; empty tRNA exits E',['AUG','GAA','UUU'],5,'Met–Glu')]):
   y=7.6-row*3;ax.text(.2,y+1.1,title,fontsize=10)
   for x,site,codon in zip([2,5,8],['E','P','A'],codons):
    ax.add_patch(Rectangle((x-.8,y-.35),1.6,.9,fill=False,edgecolor='#7c9281'))
    ax.text(x,y+.28,site,ha='center',fontsize=11);ax.text(x,y-.95,codon or'—',ha='center',fontsize=11)
   ax.plot([.7,9.5],[y-.6,y-.6],color='#416b7d',lw=2);ax.text(.15,y-.7,'5′',fontsize=11);ax.text(9.7,y-.7,'3′',fontsize=11)
   for x in ([5,8]if row<2 else[2,5]):ax.plot([x,x],[y-.55,y+.1],color='#9a6c45',lw=4)
   ax.text(chain_site,y+.65,chain,ha='center',fontsize=10,color='#744e36')
   if row==0:ax.text(8,y+.65,'Glu',ha='center',fontsize=10,color='#744e36')
   if row==1:arrow((5.3,y+.75),(7.7,y+.75))
   if row==2:
    arrow((1.7,y+.1),(.4,y+.1));ax.text(10.5,y+.4,'Ribosome moves\ntoward mRNA 3′',ha='center',fontsize=9);arrow((9.8,y),(11.3,y))
  ax.text(6,-.55,'Sites are fixed to the ribosome in this schematic; mRNA shifts left relative to them at translocation.\nThe first Met–Glu peptide is attached to tRNA; ordinary elongation repeats this cycle. Not to molecular scale.',ha='center',fontsize=9)
  ax.set_ylim(-.9,9.3)
 elif kind=='monohybrid':
  ax.set_title('Segregation and a monohybrid cross; complete dominance assumed')
  table=ax.table(cellText=[['AA','Aa'],['Aa','aa']],rowLabels=['A','a'],colLabels=['A','a'],loc='center',bbox=[.12,.42,.65,.42],cellLoc='center');table.auto_set_font_size(False);table.set_fontsize(15)
  ax.text(6,1.8,'Each parent contributes one gamete: A or a, each with probability 1/2.\nUnknown dominant phenotype A_ × aa: AA gives only Aa; Aa gives Aa or aa equally.',ha='center',fontsize=11)
  ax.text(6,.65,'Six dominant offspring are possible under both hypotheses.\nP(all six dominant | Aa)=1/64; P(all six dominant | AA)=1 under this model. Neither is a posterior probability.',ha='center',fontsize=10)
 elif kind=='nonmendelian':
  ax.set_title('Complementation: compare the diploid phenotype, including controls')
  table=ax.table(cellText=[['M','M','N'],['M','M','N'],['N','N','M']],rowLabels=['Strain 1','Strain 2','Strain 3'],colLabels=['Strain 1','Strain 2','Strain 3'],loc='center',bbox=[.1,.3,.8,.5],cellLoc='center');table.auto_set_font_size(False);table.set_fontsize(13)
  ax.text(6,1.1,'M = mutant phenotype; N = normal phenotype. Diagonal = self-cross control.\nAssume recessive viable mutations, a reliable diploid assay and no interallelic complementation.',ha='center',fontsize=10)
 elif kind=='linkage':
  ax.set_title('Homolog phase and one crossover between nonsister chromatids')
  for x,title,labels in[(.7,'Coupling',['A — B','A — B','a — b','a — b']),(4.2,'Repulsion',['A — b','A — b','a — B','a — B'])]:
   ax.text(x+1,6.15,title,ha='center')
   for n,label in enumerate(labels):ax.text(x,5.5-.65*n,label,color='#975e4e'if n<2 else'#416982',fontsize=15)
   ax.text(x+1,2.8,'Upper pair: sisters\nLower pair: sisters\nThe pairs are homologs',ha='center',fontsize=9)
  arrow((7,4.4),(8,4.4))
  ax.text(9.8,6.15,'Single exchange in coupling',ha='center')
  for n,(label,role)in enumerate([('A — B','parental'),('A — b','recombinant'),('a — B','recombinant'),('a — b','parental')]):ax.text(8.3,5.5-.65*n,label+'  '+role,fontsize=12)
  ax.plot([2.1,2.7],[4.85,4.2],color='#777',ls=':');ax.plot([2.1,2.7],[4.2,4.85],color='#777',ls=':');ax.text(6,.95,'One exchange involves two nonsister chromatids, not all four.\nThis drawing illustrates phase and products, not a measured recombination frequency or genetic distance.',ha='center',fontsize=10)
 elif kind=='uv-repair':
  ax.set_title('NER: excise from one strand, copy the intact strand, then seal')
  stages=['Recognize lesion; locally unwind','Cut the damaged strand on both sides; remove segment','Fill the gap from the intact template; ligase seals nick']
  for n,title in enumerate(stages):
   y=5.4-1.7*n;ax.text(.25,y+.8,str(n+1)+'. '+title,fontsize=11)
   ax.plot([1,11],[y-.35,y-.35],color='#355b72',lw=3);ax.text(11.1,y-.35,'intact\ntemplate',va='center',fontsize=9)
   if n==0:
    ax.plot([1,11],[y,y],color='#835c47',lw=3);box(5.2,y-.2,1.1,'lesion','#edd5b7')
   elif n==1:
    ax.plot([1,4.7],[y,y],color='#835c47',lw=3);ax.plot([7,11],[y,y],color='#835c47',lw=3)
    ax.plot([4.7,4.7],[y-.2,y+.2],color='#a24e3b');ax.plot([7,7],[y-.2,y+.2],color='#a24e3b');ax.text(5.8,y+.25,'fragment removed',ha='center',fontsize=9)
   else:
    ax.plot([1,4.7],[y,y],color='#835c47',lw=3);ax.plot([4.7,7],[y,y],color='#54845b',lw=3);ax.plot([7,11],[y,y],color='#835c47',lw=3);ax.text(5.8,y+.25,'new DNA',ha='center',fontsize=9)
  ax.text(6,.2,'Schematic only: neither the two strands nor incision distances are drawn to molecular scale.\nNER is distinct from direct photoreactivation, base-excision repair and polymerase proofreading.',ha='center',fontsize=9)
 elif kind=='lac':
  ax.set_title('E. coli lac regulation: a diffusible protein and local DNA sites')
  ax.plot([.4,3],[4,4],color='#455e50',zorder=0);box(.7,3.75,1.2,'lacI');ax.text(1.3,3.15,'separate regulatory gene',ha='center',fontsize=9)
  ax.plot([3.7,11.6],[4,4],color='#455e50',lw=2,zorder=0)
  for x,w,name in[(3.8,.9,'CAP site'),(4.9,.9,'P'),(6,.6,'O'),(7,1.2,'lacZ'),(8.4,1.2,'lacY'),(9.8,1.2,'lacA')]:box(x,3.75,w,name)
  ax.text(5.3,3.15,'P: promoter',ha='center',fontsize=9);ax.text(6.3,2.75,'O: operator',ha='center',fontsize=9)
  box(1,5.3,2.4,'LacI repressor','#ecdcc7');arrow((1.3,4.4),(1.8,5.3));arrow((3.4,5.55),(6.3,4.3),'binds O; lowers initiation')
  ax.text(2.2,6.4,'Allolactose binds LacI and reduces operator affinity',ha='left',fontsize=10)
  ax.text(8,6.1,'Low glucose → increased cAMP–CAP activity',ha='center',fontsize=10);arrow((8,5.8),(4.25,4.4),'enhances polymerase recruitment')
  arrow((7,2),(10.7,2),'one linked transcription unit →')
  ax.text(6,.6,'lacI protein can act in trans on another DNA molecule. An operator sequence acts in cis on linked genes.\nLayout is schematic: sites can overlap; distances and gene orientations are simplified.',ha='center',fontsize=10)
 elif kind=='trp':
  ax.set_title('E. coli trp: initiation repression and leader attenuation are separate controls')
  ax.text(6,6.45,'Trp + TrpR → active repressor → operator binding → reduced initiation',ha='center',fontsize=11)
  for y,caption,pair in[(4.5,'Scarce charged tRNA-Trp: ribosome stalls at leader Trp codons',(2,3)),(2.1,'Abundant charged tRNA-Trp: leader translation completes; ribosome is released',(3,4))]:
   ax.text(.25,y+1.45,caption,fontsize=10)
   for n in range(4):box(1+2*n,y,1.25,'Region '+str(n+1))
   box(9.8,y,1.2,'trpE')
   a,b=pair;center=(1+2*(a-1)+.625+1+2*(b-1)+.625)/2;ax.add_patch(Arc((center,y),2*(b-a),.9,theta1=180,theta2=360,color='#5d806b',lw=2))
   if pair==(2,3):
    box(.9,y+.55,1.6,'ribosome','#e7d7bf');ax.text(5.6,y-.65,'2:3 antiterminator prevents 3:4',ha='center',fontsize=9);arrow((8.4,y+.25),(9.7,y+.25),'read-through')
   else:
    ax.add_patch(Arc((2.625,y),2,.9,theta1=180,theta2=360,color='#5d806b',lw=2))
    ax.text(2.625,y-.65,'1:2 prevents 2:3',ha='center',fontsize=9)
    ax.text(6.6,y-.65,'3:4 intrinsic terminator → early stop',ha='center',fontsize=9)
  ax.text(6,.55,'Initial 1:2 pause structure helps synchronize the first ribosome and polymerase; leader translation disrupts it.\nThe leader encodes two adjacent Trp codons in region 1. Structures are conceptual pairing diagrams, not RNA sequence drawings.',ha='center',fontsize=10)
 elif kind=='sanger':
  ax.axis('on');ax.spines[['top','right']].set_visible(False);ax.set(xlim=(-.6,3.6),ylim=(0,9),ylabel='Fragment length after the common primer (nt)',title='Synthetic chain-termination ladder; smaller fragments migrate farther')
  sequence='GACTTGA'
  for n,base in enumerate(sequence,1):
   x='ACGT'.index(base);ax.plot([x-.22,x+.22],[n,n],color='#375f50',lw=6)
  ax.set_xticks(range(4),['+ddA','+ddC','+ddG','+ddT']);ax.set_yticks(range(1,8));ax.annotate('Read shortest → longest',xy=(3.4,7.4),xytext=(3.4,.8),rotation=90,ha='center',arrowprops={'arrowstyle':'->'})
  fig.text(.5,.01,'All reactions start at the same single primer. Lane identifies the terminal ddNTP; this is a synthetic ladder, not a gel photograph.',ha='center',fontsize=9);fig.subplots_adjust(bottom=.15)
 else:raise ValueError(kind)
 fig.savefig(path,dpi=150,bbox_inches='tight');plt.close(fig)

def asset(kind):
 from PIL import Image
 revision=3 if kind=='trp' else 2 if kind in {'lac','ribosome'} else 1;name=f'extension-{kind}-{revision}.png';MEDIA.mkdir(exist_ok=True,parents=True);path=MEDIA/name
 if not path.exists():render(kind,path)
 width,height=Image.open(path).size
 return{'file':str(path.relative_to(ROOT)),'url':'/static/media/heredity-2027/'+name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'width':width,'height':height,'kind':'figure','content_type':'image/png','alt':ALT[kind],'attribution':'Fieldstone; original educational schematic','license':'CC0 (original diagram)'}
