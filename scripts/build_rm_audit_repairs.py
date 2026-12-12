"""Build immutable candidate editions from audited snapshots; never connects to a DB."""
import base64,copy,hashlib,io,json,math,re,sys,os,textwrap
from pathlib import Path
sys.path.insert(0,os.getcwd())
from PIL import Image,ImageDraw,ImageFont
from app.services.specimen_table import load_rows
ROOT=Path.cwd();OUT=ROOT/'data/review/rm-audit-fixes-2026-11-29';OUT.mkdir(parents=True,exist_ok=True)
BASE=json.loads((ROOT/'output/rm-mock-audit-2026-11-29/live-exams.json').read_text());ROWS=load_rows()
SOURCE={k:'https://www.nps.gov/subjects/geology/'+v+'.htm' for k,v in [('igneous','igneous'),('clastic','sedimentary'),('chem_sed','sedimentary'),('metamorphic','metamorphic')]}
SOURCE.update(minerals='https://msaweb.org/mineral-id-key/',gems='https://www.gia.edu/gem-encyclopedia',uses='https://www.usgs.gov/centers/national-minerals-information-center',rules='https://www.soinc.org/rules-2027')
FONT='/System/Library/Fonts/Supplemental/Arial.ttf'
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def fig(title,headers,rows):
 font=ImageFont.truetype(FONT,22);small=ImageFont.truetype(FONT,19);bold=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',25)
 width=1200;cols=len(headers);cw=(width-48)//cols;wrapped=[]
 for row in [headers,*rows]:wrapped.append([textwrap.wrap(str(v),max(10,int(cw/11))) or [''] for v in row])
 heights=[max(55,18+max(len(c) for c in row)*28) for row in wrapped];im=Image.new('RGB',(width,95+sum(heights)), 'white');d=ImageDraw.Draw(im);d.text((24,20),title,font=bold,fill='#183b30');y=78
 for ri,(row,h) in enumerate(zip(wrapped,heights)):
  for ci,lines in enumerate(row):
   x=24+ci*cw;d.rectangle((x,y,x+cw,y+h),fill='#205b49' if ri==0 else '#eef3f0' if ri%2 else 'white',outline='#c5d5cc')
   for li,line in enumerate(lines):d.text((x+10,y+10+li*28),line,font=font if ri==0 else small,fill='white' if ri==0 else '#182d25')
  y+=h
 rawio=io.BytesIO();im.save(rawio,format='PNG');raw=rawio.getvalue();sha=hashlib.sha256(raw).hexdigest()
 return {'kind':'figure','url':'data:image/png;base64,'+base64.b64encode(raw).decode(),'sha256':sha,'width':im.width,'height':im.height,'content_type':'image/png','alt':title+'. '+ '; '.join(', '.join(str(v) for v in row) for row in [headers,*rows]),'attribution':'Original illustrative practice data and diagram: Fieldstone','license':'CC0'}

def task(stem,criteria,obs,source,asset=None,tag='evidence interpretation'):
 return {'stem':stem,'criteria':criteria,'observations':obs,'source':source,'assets':[asset] if asset else [],'tag':tag}

def cases(theme,variant):
 """Different scientific decisions, not only renamed numbers, across paper variants."""
 v=variant;seed=17*v+3;n=v%6;tasks=[]
 if theme=='igneous':
  a=1050+20*v;mid=a-(90+10*v);end=mid-(240+15*v);t1=3+v%2;t2=t1+6;rate1=(a-mid)/t1;rate2=(mid-end)/6
  table=fig('Cooling record '+str(v+1),['Time (min)','Temperature (C)'],[[0,a],[t1,mid],[t2,end]])
  obs={'time_min':[0,t1,t2],'temperature_C':[a,mid,end],'rates_C_per_min':[rate1,rate2]}
  prompts=[f'Calculate the cooling-rate magnitude for each interval, showing the temperature and time differences with units. Which interval cooled faster?',f'A report claims that this melt cooled at one constant rate. Test the claim using the positive magnitudes of both interval cooling rates and explain what it overlooks.',f'Calculate the total temperature drop and total elapsed time. Explain why their ratio cannot reveal the two interval rates.',f'Under comparable growth conditions, identify the interval with more growth time per degree of cooling. Support your choice numerically and state one other factor affecting final grain size.',f'Calculate the later interval rate. If that interval lasted twice as long for the same temperature decrease, what would its rate be? Explain why the record alone does not determine mineral composition.',f'Compare the positive magnitudes of the two interval cooling rates. State why a steeper cooling segment can favor finer crystals under controlled conditions, and give one condition that must be controlled.']
  criteria=[ [f'First rate {rate1:g} C/min',f'Second rate {rate2:g} C/min','The later interval cooled faster',f'Show both difference quotients with units: ({mid:g}-{end:g}) C/6 min and ({a:g}-{mid:g}) C/{t1:g} min'],[f'First rate {rate1:g} C/min',f'Second rate {rate2:g} C/min','Different interval rates show that cooling changes over time; the later interval is faster here, contradicting a single constant cooling rate'],[f'Total drop {a-end:g} C',f'Total time {t2:g} min','A whole-record average conceals the interval differences'],['The first interval gives more time per degree',f'Its cooling-rate magnitude {rate1:g} C/min is lower than {rate2:g} C/min','Composition or nucleation conditions also affect grain size'],[f'Later rate {rate2:g} C/min',f'Doubled-duration rate {rate2/2:g} C/min','Cooling rate alone does not establish mineral composition'],[f'First {rate1:g} and later {rate2:g} C/min','Faster cooling generally allows less time for crystal growth','Composition or nucleation conditions must be comparable']][n]
  tasks.append(task(prompts[n],criteria,obs,SOURCE['igneous'],table,'cooling evidence'))
  variant_tasks=[('A fine-grained rock contains plagioclase and pyroxene but little quartz. A second has the same measured bulk composition and much larger interlocking crystals. Explain what the texture difference indicates, what it does not establish, and a compatible rock pair.',['Coarser texture is compatible with slower cooling or longer growth time','Texture alone does not establish a change from mafic to felsic','Basalt and gabbro are a compatible fine/coarse mafic pair']),('A lava contains large feldspar crystals in a fine groundmass. A student argues that every part cooled slowly. Name the texture, explain the two growth stages and identify why the argument fails.',['Porphyritic texture','Earlier growth of large crystals was followed by faster cooling of remaining melt','The fine groundmass contradicts slow cooling throughout']),('An exposed coarse-grained intrusive igneous body covers 165 square km. A nearby rock unit consists of deposited ash and angular volcanic fragments. Name each permitted formation and contrast how material reached its final position.',['The intrusive body is a batholith','The fragmental unit is a pyroclastic deposit','Intrusive magma crystallized below ground; ejecta were transported and deposited']),('Basalt erupts at a spreading oceanic ridge. Describe its typical composition, name a common mafic mineral and explain why falling pressure can permit mantle melting without requiring a temperature increase.',['The melt/rock is typically mafic','Pyroxene or calcium-rich plagioclase is appropriate','Decompression lowers the melting threshold as mantle rises']),('At a subduction zone, water-bearing fluids leave a descending slab. Explain their role in mantle melting, name one common intermediate volcanic rock and reject the claim that the entire slab must melt.',['Fluids lower the melting threshold in the mantle wedge','Andesite is an appropriate intermediate volcanic rock','Mantle-wedge melting does not require wholesale slab melting']),('An igneous rock has exceptionally coarse crystals, several centimeters across, but its composition has not been measured. State the texture, explain what the crystals show about growth opportunity and identify one conclusion that is not justified.',['Pegmatitic texture','Crystals had substantial growth opportunity under favorable conditions','Crystal size alone does not prove a unique emplacement depth or felsic/mafic class'])]
  q,c=variant_tasks[n];tasks.append(task(q,c,{},SOURCE['igneous'],tag='igneous processes'))
  tasks.append(task('Trace a route from solid igneous rock to a new sedimentary rock, then to a metamorphic rock, without melting at either transition. Give the two material changes and the process pair that turns deposited grains into solid rock.',['Weathering and erosion produce sediment from the igneous rock','Compaction and cementation lithify deposited sediment','Heat and/or pressure recrystallize solid rock into metamorphic rock without wholesale melting'],{},SOURCE['igneous'],tag='rock-cycle transfer'))
 elif theme=='clastic':
  u=[5+v,10+v,70-2*v,15];w=[25-v,30+v,35,10];assert sum(u)==sum(w)==100
  table=fig('Two sediment records '+str(v+1),['Sample','Clay mass %','Silt mass %','Sand mass %','Gravel mass %'],[['L',*u],['M',*w]])
  obs={'percentages':{'L':u,'M':w},'order':['clay','silt','sand','gravel']}
  qs=[('Which sample has more mud? Calculate both clay-plus-silt percentages and infer which is more compatible with quiet-water settling, assuming the same fluid and supply.',[f'L mud {sum(u[:2])}%',f'M mud {sum(w[:2])}%','M has more fine sediment and is more compatible with quiet settling']),('A report calls both samples equally sorted because both total 100%. Explain the error, compare their concentration in one size class and name a property these percentages do not measure.',['A 100% total describes normalization, not sorting',f'L has {u[2]}% sand whereas M has {w[2]}%; L is more concentrated in sand','Grain rounding is not measured']),('Assume each analyzed dry sample weighs 200 g. Calculate sand mass in each sample and state one reason grain-size percentages alone do not identify an exact geographic environment.',[f'L sand mass {2*u[2]} g',f'M sand mass {2*w[2]} g','Different environments can produce overlapping grain-size distributions']),('An analyst combines equal dry masses of L and M. Calculate the mixed sand percentage and mixed gravel percentage. Explain why mixing does not round the grains.',[f'Mixed sand {(u[2]+w[2])/2:g}%',f'Mixed gravel {(u[3]+w[3])/2:g}%','Mixing samples changes proportions but does not mechanically abrade grain corners']),('During a flood, current speed decreases away from the main channel. Use the two records to choose a more plausible floodplain sample, calculate its mud percentage and explain the settling mechanism.',['M is more compatible with the quieter floodplain setting',f'M contains {sum(w[:2])}% mud','Slower water allows fine suspended sediment to settle']),('Could the percentages alone prove that sample L traveled farther? Cite its sand proportion, identify one missing observation and give a reason transport distance is not uniquely determined.',[f'L contains {u[2]}% sand','Roundness or source/mineral durability information is missing','Sorting also depends on source, flow and depositional process, so distance is not unique'])]
  q,c=qs[n];tasks.append(task(q,c,obs,SOURCE['clastic'],table,'sediment evidence'))
  seq=[('An upright bed fines upward from gravel to silt. Name the sedimentary structure and explain both the compatible flow change and why this does not identify a unique river or ocean setting.',['Normal graded bedding','The depositing current waned or lost energy','Several depositional environments can produce waning-flow deposits']),('A muddy surface preserves polygonal cracks filled by overlying sand. Identify the structure, the wetting/drying event and which layer was deposited first.',['Mud cracks','Wet mud dried and contracted before sand filled the cracks','The cracked mud predates the infilling sand']),('A sandstone contains inclined foresets dipping east in an upright cross-set. Infer a compatible bedform migration direction, identify the supporting feature and give one limit on interpretation.',['Eastward migration is compatible','Foresets dip down the advancing lee face to the east','The cross-set alone does not determine transport distance or a unique environment']),('Two deposits have equal mean grain size. One has angular clasts and the other rounded clasts. Name a process that can increase rounding and explain two reasons distance cannot be read uniquely from that observation.',['Abrasion during transport can round corners','Initial source shape can differ','Mineral durability or transport mechanism also affects rounding']),('A deposit at a steep valley mouth mixes angular boulders, sand and silt. Describe sorting, name a compatible depositional landform and reject a claim of necessarily long quiet-water transport.',['Poorly sorted','Alluvial fan is compatible','Angular coarse debris and mixed sizes do not require long quiet-water transport']),('A bedding surface has near-symmetric ripples and fossil footprints. Give a compatible water-motion interpretation, classify the footprints and explain why this does not establish an exact location.',['Oscillatory water motion is compatible with near-symmetric ripples','Footprints are trace fossils recording organism activity','These features recur in more than one geographic depositional setting'])]
  q,c=seq[n];tasks.append(task(q,c,{},SOURCE['clastic'],tag='sedimentary history'))
  tasks.append(task('A deposit contains abundant fresh feldspar sand beside angular quartz grains. Explain what feldspar preservation can suggest, what it cannot uniquely prove and how cementation differs from simply packing those grains more tightly.',['Fresh feldspar can suggest limited chemical weathering or rapid burial under suitable conditions','It does not uniquely establish transport distance or one climate','Cementation precipitates mineral material between grains; compaction reduces pore space mechanically'],{},SOURCE['clastic'],tag='weathering and lithification'))
 elif theme=='chem_sed':
  m=40+4*v;loss=10+v;table=fig('Controlled carbonate comparison '+str(v+1),['Sample','Initial dry mass g','Final dry mass g'],[['P',m,m-loss],['Q',m,m-1]])
  obs={'initial_g':m,'P_final_g':m-loss,'Q_final_g':m-1,'conditions':'same exposed area, acid concentration and duration; rinse and dry identically'}
  tasks=[task('In a written laboratory record, P is calcite-rich and Q is quartz-rich. The samples had equal exposed area and the same acid identity, concentration and volume, exposure duration, rinsing and drying conditions. Calculate P mass loss and percentage loss, then explain one mineral property compatible with its larger loss.',[f'P mass loss {loss} g',f'P loss {100*loss/m:.2f}% (accept rounding within 0.1 percentage point)','Calcite reacts with/dissolves in acid more readily than quartz'],obs,SOURCE['chem_sed'],table,'carbonate reaction evidence')]
  extras=[('Warm mineral-rich spring water loses carbon dioxide and precipitates carbonate layers. Name a compatible listed rock, distinguish precipitation from clastic deposition and name the carbonate reaction gas in a separate dilute-acid test.',['Travertine','Dissolved material precipitates rather than deposited broken siliciclastic grains','Carbon dioxide']),('A rock consists of microscopic siliceous diatom tests. Another consists of microscopic calcitic skeletal remains. Assume the siliceous sample has no carbonate impurities. Name each listed rock and give the expected contrast in a written cold dilute-acid observation.',['Diatomite is the siliceous rock','Chalk is the calcitic rock','Chalk typically effervesces strongly in cold dilute acid','Relatively pure diatomite normally shows no substantial carbonate effervescence']),('A restricted basin loses water by evaporation while dissolved ions remain. Explain how saturation can be reached, name one listed evaporite and distinguish it from accumulated shell debris.',['Ion concentrations increase until minerals can precipitate','Halite or gypsum is a valid listed evaporite','Evaporite precipitation is chemical, whereas shell accumulation is biochemical']),('A rock contains many rounded coated carbonate grains rather than broken shells. Name the rock, identify one compatible depositional process and explain why rounded grains do not make the rock a siliciclastic sandstone.',['Oolitic Limestone','Carbonate coatings grow around grains in agitated shallow water','The grains are carbonate precipitates rather than necessarily quartz/feldspar clasts']),('Plant debris is buried in an oxygen-poor swamp. Explain why reduced decay matters, give the broad sedimentary origin and order lignite and bituminous coal by rank.',['Reduced decay allows organic matter to accumulate','Biochemical/organic sedimentary origin','Lignite is lower rank than bituminous coal']),('A dolomite-rich rock reacts weakly as an intact piece but more readily when powdered in a written cold-acid report. Name the listed rock and explain two reasons that the test conditions must be specified.',['Dolostone','Powdering increases exposed surface area','A second distinct control such as acid concentration, temperature, contact time, sample mass or acid volume changes the observed reaction intensity or mass loss'])]
  q,c=extras[n];tasks.append(task(q,c,{},SOURCE['chem_sed'],tag='sedimentary origin'))
  tasks.append(task('A calcite-rich sedimentary building stone and a quartz-rich one will be used in an acidic-rain setting. Choose the more chemically resistant mineral composition, give the reaction-based reason and state why this alone does not prove every engineering property of the stone.',['Quartz-rich composition is generally more resistant to acid','Calcite dissolves/reacts readily in acid','Porosity, fractures, strength and other material properties still matter'],{},SOURCE['chem_sed'],tag='rock use and limitations'))
 elif theme=='metamorphic':
  sizes=[0.8+0.1*v,0.4+0.05*v,0.1];table=fig('One protolith beside an intrusion '+str(v+1),['Distance from contact m','Mean grain size mm'],[[0,round(sizes[0],2)],[40,round(sizes[1],2)],[100,sizes[2]]])
  obs={'distance_m':[0,40,100],'mean_grain_mm':sizes,'same_original_rock':True}
  tasks=[task('The three sites were the same original rock before intrusion. Calculate the near-contact/far-contact grain-size factor, name the dominant metamorphism and identify the main heat source.',[f'Grain-size factor {sizes[0]/sizes[2]:g}','Contact metamorphism','Heat from the intrusion'],obs,SOURCE['metamorphic'],table,'contact evidence')]
  extras=[('A mica-rich rock has aligned visible plates, while a nearby calcite-rich rock has interlocking equant grains. Name the two texture types and explain why the mineral shapes matter.',['The mica-rich aligned texture is foliated/schistose','The equant calcite texture can be non-foliated','Platy minerals develop a visible preferred alignment more readily than equant grains']),('Across one compositionally similar shale-derived unit, chlorite appears first, then garnet and then staurolite. Infer the broad grade direction and explain three limitations of using this sequence as a thermometer.',['Grade generally increases toward the staurolite-bearing end','Bulk composition governs which minerals can form','The full assemblage and pressure-temperature path are needed','One mineral occurrence is not a unique temperature']),('A shale is recrystallized into slate and later quartz-rich sand is recrystallized into quartzite. Name a process common to both, state whether wholesale melting is required and distinguish their protoliths.',['Solid-state metamorphic recrystallization under changed heat/pressure conditions','Wholesale melting is not required','Slate derives from shale/mudrock; quartzite from quartz-rich sandstone']),('Aligned mica forms a weakness parallel to foliation. Explain its structural cause, state why testing load direction matters and reject the claim that visible foliation proves a unique metamorphic pressure.',['Aligned platy minerals create preferred weaker planes','Strength can differ with loading orientation','Texture alone does not uniquely determine pressure or pressure-temperature history']),('A basalt/gabbro protolith recrystallizes into a dark rock dominated by amphibole and plagioclase. Name the listed metamorphic product, identify the broad mineral change and state why its present grain texture is not evidence of cooling from a new melt.',['Amphibolite','New/recrystallized metamorphic amphibole and plagioclase form in solid rock','Metamorphic crystals can grow without a new melt']),('A metamorphic rock is uplifted, eroded into grains and then lithified. Identify the next rock family, name the two main lithification processes and distinguish that route from melting.',['The lithified product is sedimentary','Compaction and cementation','The route involves sediment production/deposition rather than magma formation'])]
  q,c=extras[n];tasks.append(task(q,c,{},SOURCE['metamorphic'],tag='metamorphic interpretation'))
  tasks.append(task('A garnet-bearing sample and a garnet-free sample occur at the same site but have different bulk compositions. Explain why absence of garnet alone does not prove a lower grade, identify one better comparison and name a needed line of contextual evidence.',['Mineral stability also depends on bulk composition','Compare rocks of similar composition or their complete assemblages','Use mapped setting, associated minerals or pressure-temperature history rather than one mineral alone'],{},SOURCE['metamorphic'],tag='index-mineral limits'))
 else:
  m=54+9*v;lo=10+v;hi=lo+20+v;vol=hi-lo;density=m/vol
  table=fig('Mineral measurement record '+str(v+1),['Dry mass g','Water before mL','Water after mL'],[[m,lo,hi]])
  obs={'mass_g':m,'water_before_mL':lo,'water_after_mL':hi,'volume_cm3':vol,'density_g_cm3':density,'assumptions':'nonporous specimen completely submerged; no dissolution or trapped bubbles'}
  qs=[('Using the stated nonporous, nondissolving specimen, calculate displaced volume and density with units. Explain why doubling the amount of this homogeneous material would not double its density.',[f'Volume {vol} cm^3',f'Density {density:.3f} g/cm^3 (accept absolute error at most 0.02 g/cm^3)','Mass and volume double together, leaving density unchanged']),('A trapped air bubble makes the measured displacement too large while the dry mass remains correct. Calculate the reported density and state both the bias direction and the physical reason.',[f'Reported density {density:.3f} g/cm^3 (accept absolute error at most 0.02 g/cm^3)','It underestimates the true density','Dividing by an inflated volume makes the quotient too small']),('Using the measurement record, calculate the density of the recorded specimen. A second mineral has equal volume but greater mass; compare their hefts and explain why the greater density does not prove greater Mohs hardness.',[f'Density {density:.3f} g/cm^3 (accept absolute error at most 0.02 g/cm^3)','The equal-volume mineral with larger mass has greater heft/density','Hardness measures scratch resistance, a different property']),('The specimen may have open pores and absorb water. Compute the apparent displacement density from dry mass divided by the observed water-level change; do not interpret this as true bulk density. Explain the affected assumption and propose a method to measure bulk volume.',[f'Apparent density {density:.3f} g/cm^3 (accept absolute error at most 0.02 g/cm^3)','Open porosity/absorption can invalidate simple displaced bulk volume','Use an appropriate bulk-volume method, pore sealing or independent geometrical volume for a regular specimen']),('Suppose a balance reports 10% too much mass but the volume reading is correct. Calculate the density from this record, give the corrected density and explain why this error changes density but not mineral identity by itself.',[f'Reported density {density:.3f} g/cm^3',f'Corrected density {density/1.1:.3f} g/cm^3 (accept absolute error at most 0.02 g/cm^3)','Instrument error alters the inferred property; identity requires independent diagnostic evidence']),('Treat the listed mass and displacement as exact. For twice the volume of the same homogeneous material at unchanged density, predict the mass, calculate density and name one independent property useful for distinguishing look-alike minerals.',[f'Mass at twice volume {2*m} g',f'Density {density:.3f} g/cm^3 (accept absolute error at most 0.02 g/cm^3)','Streak, hardness, cleavage, acid response or magnetism can provide independent diagnostic evidence'])]
  q,c=qs[n];tasks=[task(q,c,obs,SOURCE['minerals'],table,'measurement and uncertainty')]
  if theme in ['gems']:
   extras=[('Ruby and sapphire share one host mineral, but a red glass imitation need not be that mineral. Name the host, explain the role of trace impurities in color and state one distinction involving crystalline structure.',['Corundum is the host mineral','Trace elements/color centers can change color without changing the host species','Glass lacks the ordered crystalline structure of corundum']),('A hard transparent gem splits on impact along flat planes. Explain why hardness did not guarantee toughness, name the relevant breakage property and give one reason a cut shape does not establish its species.',['Hardness measures scratching, not resistance to impact/fracture','Cleavage creates preferred breakage planes','A cut shape is imposed by the cutter and is not a diagnostic natural structure']),('A purple quartz and a brown quartz have the same nominal composition. Name the purple variety, explain why their colors do not establish different mineral species and identify a useful structural relationship.',['Amethyst','Trace impurities or color centers can vary within quartz','They share the quartz crystal structure and are quartz varieties, not distinct polymorphs']),('One specimen transmits a clear image, another transmits light without a clear image, and a third blocks visible light. Name the three diaphaneities in order.',['Transparent','Translucent','Opaque']),('Amber and pearl are both used as gems. Contrast their origins, name the principal crystalline material of a pearl and explain why amber fails the crystalline-mineral criterion.',['Amber is fossil resin; pearl is biologically produced layered material','Aragonite/calcium carbonate is principal crystalline pearl material','Amber lacks an ordered crystalline framework']),('A zircon grain crystallized in an older igneous rock and was later deposited in sandstone. State what a closed uranium-lead system can date, why this need not equal sandstone deposition age and what later disturbance could invalidate the simple interpretation.',['It can date crystallization of the zircon/older igneous source','A detrital grain predates its incorporation into the sandstone','Later uranium or lead loss/gain can disturb the isotopic record'])]
  elif theme in ['salts','carbonates']:
   extras=[('An evaporating basin contains dissolved ions but no suspended grains. Explain the source of a precipitated halite crystal, state its mineral family and give one reason an evaporite need not contain shell debris.',['Dissolved sodium and chloride ions crystallize as concentration rises','Halide family','Chemical precipitation does not require biological skeletal accumulation']),('Calcite and dolomite can both effervesce under suitable written test conditions. Compare intact and powdered dolomite, identify a needed controlled test condition and state why fizzing alone is not a unique identification.',['Powdered dolomite reacts more readily than an intact piece','Acid concentration or temperature should be controlled','Several carbonate minerals react with acid']),('A crystal has CaCO3 composition but an orthorhombic structure rather than calcite structure. Name the listed mineral, name its relationship to calcite and explain why composition alone is insufficient.',['Aragonite','Polymorphism','Different structures can share the same chemical formula']),('Two deposits contain the same carbonate mineral. One is layered spring precipitate and the other broken shell debris. Name compatible listed rocks and distinguish the two processes.',['Travertine is compatible with spring precipitation','Coquina or fossil limestone is compatible with shell debris','One precipitates from solution; the other accumulates biological fragments']),('A sample is CaMg(CO3)2. Name the carbonate anion, give the Ca:Mg atom ratio and state why the formula distinguishes it chemically from CaCO3.',['Carbonate is CO3^2-','Ca:Mg is 1:1','It contains magnesium in addition to calcium, unlike nominal calcite/aragonite']),('Gypsum is heated to a partially dehydrated material and mixed again with water. Name one useful product, explain the water-related transformation and state why quartz would not serve the same reaction role.',['Plaster/casts are appropriate','Rehydration/recrystallization hardens the gypsum-derived product','Quartz does not undergo that same gypsum dehydration-rehydration process'])]
  elif theme in ['metallic','oxides_ores']:
   extras=[('An iron-bearing deposit is not profitable today but becomes profitable after processing improves. Define ore in this context, identify the changed economic factor and explain why iron content alone did not settle the original decision.',['Ore is economically recoverable useful material','Lower processing cost or higher recovery can change profitability','Concentration must be considered with costs, technology and prices']),('An ore contains 2 percent copper by dry mass. A mine processes 500 kg of it and recovers 80 percent of its copper. Calculate the contained and recovered copper masses, then explain why ore tonnage alone cannot establish profitability.',['Contained copper is 10 kg','Recovered copper is 8 kg','Profitability also depends on grade, recovery, processing costs and market price']),('A gray metallic-looking specimen leaves a red-brown streak; another strongly attracts a magnet. Name the most likely listed iron mineral for each and explain why color alone was insufficient.',['Hematite matches the red-brown streak','Magnetite matches strong magnetism','Similar exterior colors occur in different mineral species']),('Pyrite and gold can look similar in color. Contrast their typical hardness, contrast brittle versus malleable behavior and explain why more than color is needed.',['Pyrite is substantially harder than gold','Pyrite is brittle whereas gold is malleable','Shared yellow/metallic appearance is not a unique identification']),('Compare FeS2 and Fe2O3 by mineral family, the element paired with iron and why the common iron content does not make them the same mineral.',['FeS2 is a sulfide with sulfur','Fe2O3 is an oxide with oxygen','Different chemical composition and structure produce different mineral species']),('A supplier needs a raw material for electrical wiring and one for iron/steel manufacture. Choose suitable listed resources, name the useful elements and connect one property or extraction role to each use.',['Native copper supplies copper for conductive wiring','Hematite or magnetite can supply iron for iron/steel manufacture','Copper conductivity and economically recoverable iron content support those uses'])]
  else:
   extras=[('Two minerals share one nominal formula but differ in structure. Name the relationship, give one permitted example and explain why a density or cleavage contrast can be real.',['Polymorphism','Calcite/aragonite or diamond/graphite is appropriate','Different atomic arrangements can produce different physical properties']),('An unknown has two cleavage directions near 90 degrees; another has two near 56 and 124 degrees. Associate the geometries with common groups and distinguish cleavage from external habit.',['Near 90 degrees is typical of pyroxenes','Near 56/124 degrees is typical of amphiboles','Cleavage is internal breakage along planes; habit is external growth form']),('A mineral can be scratched by fluorite but scratches calcite. Bound its Mohs hardness, explain why the scale is not a linear ratio and name one other diagnostic observation.',['Hardness is between about 3 and 4','Mohs ranks scratch resistance and equal steps are not equal physical increments','Streak, cleavage, density or another diagnostic property adds evidence']),('A warm fluid moves through fractures and later leaves mineral crystals on their walls. Describe the formation process, how dissolved material was transported and deposited, and why the vein can differ compositionally from the host rock.',['Hydrothermal mineral deposition','Dissolved constituents are transported by fluid and precipitate under changed conditions','Fluid transport/concentration can segregate constituents into a vein']),('A sample surface is gray but its powder is black. Name the powder property, explain why it differs from surface color and distinguish it from luster.',['Streak','Surface appearance can vary from powder color due to texture, weathering or impurities','Luster describes reflection from a surface, not powder color']),('A transparent sample produces two images of a printed line, while another only has a shiny surface. Name the first property, name one listed mineral that can show it and distinguish it from surface reflection.',['Double refraction','Transparent calcite is an appropriate example','Luster is surface reflection, not splitting transmitted rays'])]
  offset={'mohs':0,'silicates_framework':1,'silicates_sheet_chain':2,'metallic':0,'oxides_ores':1,'salts':0,'carbonates':1,'gems':0}.get(theme,0)
  q,c=extras[(n+offset)%6];tasks.append(task(q,c,{},SOURCE['gems'] if theme=='gems' else SOURCE['minerals'],tag='mineral interpretation'))
  q,c=extras[(n+offset+3)%6];tasks.append(task(q,c,{},SOURCE['gems'] if theme=='gems' else SOURCE['minerals'],tag='independent mineral application'))
  if theme in ['silicates_framework','silicates_sheet_chain','salts','carbonates','gems','mohs','oxides_ores']:
   tasks[0]=special_mineral_evidence(theme,v)

 return tasks


def special_mineral_evidence(theme,v):
 source=SOURCE['minerals']
 if theme=='silicates_framework':
  h=['Formula record','Na atoms','Ca atoms','Al atoms','Si atoms','O atoms'];rows=[['F',1,0,1,3,8],['G',0,1,2,2,8]]
  q='The two formula records are plagioclase endmembers. Write each formula, identify which is more calcium rich and explain why membership in one mineral group does not require identical compositions.'
  c=['F is NaAlSi3O8; G is CaAl2Si2O8','G is the calcium-rich endmember','Group members share related structures and chemistry but can differ in composition']
  obs={'formulas':{'F':'NaAlSi3O8','G':'CaAl2Si2O8'}}
 elif theme=='silicates_sheet_chain':
  angle=88+v%3;h=['Specimen','Cleavage directions','Measured angles'];rows=[['E',2,str(angle)+' / '+str(180-angle)],['F',2,'56 / 124']]
  q='Associate E and F with the appropriate common pyroxene or amphibole group. Cite the angular evidence and distinguish these breakage-plane measurements from a crystal growth habit.'
  c=['E is consistent with pyroxene near-right-angle cleavage','F is consistent with amphibole cleavage near 56/124 degrees','Cleavage measures internal breakage planes; habit is the external growth form']
  obs={'E_angles':[angle,180-angle],'F_angles':[56,124],'directions':2}
 elif theme=='salts':
  volume=2+v%3;solubility=300+5*v;initial=volume*solubility;end=volume/2;precip=initial-end*solubility
  h=['Stage','Water volume L','Dissolved solute g'];rows=[['Before evaporation',volume,initial],['After equilibration',end,end*solubility]]
  q=f'A hypothetical salt has a supplied solubility of {solubility:g} g/L at the fixed test temperature. The solution was initially saturated, no solute left except by precipitation, and it re-equilibrated after evaporation. Calculate the precipitated mass, explain why it precipitated and distinguish this origin from shell-debris accumulation.'
  c=[f'Precipitated mass {precip:g} g','Reduced water volume cannot retain all initial dissolved solute at the stated solubility','This is chemical precipitation, whereas shell debris has a biochemical/bioclastic origin']
  obs={'initial_volume_L':volume,'final_volume_L':end,'solubility_g_per_L':solubility,'initial_solute_g':initial,'precipitated_g':precip};source=SOURCE['chem_sed']
 elif theme=='carbonates':
  first=24+4*v;second=first*2;time=4
  h=['Condition','Same mineral mass g','Duration min','Gas volume mL'];rows=[['Intact',2,time,first],['Powdered',2,time,second]]
  q='Both written tests used the same carbonate mineral and equal mineral mass, acid and temperature. Calculate each mean gas-production rate, explain the effect consistent with powdering and state why different rates do not prove different mineral species.'
  c=[f'Intact {first/time:g} mL/min and powdered {second/time:g} mL/min','Powdering increases exposed surface area','Test/specimen conditions can change reaction rate even within one species']
  obs={'gas_mL':[first,second],'duration_min':time,'same_mineral':True,'equal_mass_acid_temperature':True};source=SOURCE['chem_sed']
 elif theme=='gems':
  strong=80+10*v;weak=8+v;h=['Observation','Visible signal units'];rows=[['UV off before',0],['Lamp A on',strong],['Lamp B on',weak],['UV off after',0]]
  q='The two lamps have different UV wavelengths. Identify the illustrated emission property, compare the two excitation conditions using the observations and explain why the weaker result under one lamp does not establish that the specimen lacks this property.'
  c=['Fluorescence: visible emission occurs during UV illumination and stops afterward',f'Lamp A gives the larger signal ({strong} versus {weak})','Fluorescent response can depend on excitation wavelength; a weak response to one lamp is not proof of absence']
  obs={'before_off':0,'lamp_A':strong,'lamp_B':weak,'after_off':0,'changed_variable':'UV wavelength'};source=SOURCE['gems']
 elif theme=='mohs':
  h=['Test','Observation'];rows=[['Unknown against calcite (3)','Unknown scratches calcite'],['Unknown against fluorite (4)','Fluorite scratches unknown'],['Surface appearance','Two different exterior colors']]
  q='Bound the unknown hardness from the two scratch results. Explain why the color difference does not by itself establish two species and why Mohs 4 is not twice the physical hardness of Mohs 2.'
  c=['Hardness is between about 3 and 4','Color can vary within one mineral species because of impurities or other causes','Mohs is an ordinal scratch-resistance scale, not a linear ratio scale']
  obs={'scratches':3,'scratched_by':4,'surface_colors':2}
 else:
  mass=200+20*v;grade=30+v;recovery=80;metal=mass*grade/100;recovered=metal*recovery/100
  h=['Dry sample mass g','Useful-metal mass percent','Recovery percent'];rows=[[mass,grade,recovery]]
  q='Assume the stated metal fraction and recovery are exact. Calculate contained metal and recovered metal, then explain why these amounts alone do not establish whether the deposit is an ore.'
  c=[f'Contained useful metal {metal:g} g',f'Recovered useful metal {recovered:g} g','Ore designation also requires economic recoverability under costs, prices and technology']
  obs={'sample_mass_g':mass,'metal_percent':grade,'recovery_percent':recovery,'contained_metal_g':metal,'recovered_metal_g':recovered};source=SOURCE['uses']
 return task(q,c,obs,source,fig(theme.replace('_',' ').title()+' record '+str(v+1),h,rows),'mineral evidence transfer')

def patch_item(record,q,theme,points=None):
 if q.get('observations',{}).get('density_g_cm3') is not None and 'open pores' not in q['stem']:
  q=dict(q);q['stem']=q['stem']+' For the basic displacement calculation assume complete submersion, no trapped bubbles, no dissolution, and no open porosity unless this question explicitly asks about a porous specimen.'
 if theme=='carbonates' and q.get('assets'):
  q=dict(q);q['stem']+=' In the written intact/powdered comparison, acid identity, concentration, volume, temperature, apparatus and reaction duration are controlled.'
 item=copy.deepcopy(record);s=item['snapshot'];spec=s['answer_spec'];points=float(points if points is not None else spec['points']);criteria=q['criteria'];reference='; '.join(criteria);allocation=(f'{points/len(criteria):g} points' if points/len(criteria)==int(points/len(criteria)) else f'one of {len(criteria)} equal shares of the {points:g}-point total')
 s.update(stem=q['stem'],question_type='short_answer',choices=[],assets=q['assets'],explanation=reference,estimated_seconds=45,presentation={'section':(s.get('presentation') or {}).get('section') or item['provenance'].get('section','Evidence task'),'context':'Use the supplied illustrative observations. State units, evidence and assumptions where requested.'})
 s['answer_spec']={'answer':reference,'accepted':[reference],'points':points,'rubric_criteria':criteria,'criterion_count':len(criteria),'rubric':f'{points:g} points total; {allocation} for each independent criterion; award a criterion only when its required content is supplied. Cap at {points:g} points for this item. Accept scientifically equivalent wording and the stated rounding. Missing criteria earn no credit.','grading_context':{'verified_observations':q['observations'],'criteria':criteria}}
 s['citations']=[{'url':q['source']}]
 item['provenance'].update(image_dependent=bool(q['assets']),figure_resolved=bool(q['assets']),figure_match='supplied_record' if q['assets'] else 'none',import_kind='generated_original_station',original=True,generator_version='rm-audit-repair-v1',answer_computed_from='scripts/build_rm_audit_repairs.py; independently checked observations and source-cited scoring criteria',category='application',kind='data_interpretation',item_spec={'data':q['observations'],'criteria':criteria,'source':q['source']},topic_tags=[theme,q['tag']],section=s['presentation']['section'])
 item['changed']=True;return item

def new_record(section,theme):return {'position':0,'question_id':None,'snapshot':{'stem':'','choices':[],'assets':[],'question_type':'short_answer','answer_spec':{'points':3},'presentation':{'section':section},'concept_id':None,'citations':[],'estimated_seconds':45},'provenance':{'section':section,'theme':theme}}

# Diagnostics are authored observations supplied with the exact record, not inferred measurements.
NOTES={
'rhyolite-igneous':'fine-grained volcanic rock; supplied bulk composition is felsic with abundant silica; fine quartz and potassium feldspar are confirmed in the supplied microscopic report',
'tuff-breccia':'volcanic pyroclastic rock; ash matrix surrounds abundant angular ejected blocks, mostly 70-100 mm; coarse pyroclasts exceed 25% of rock volume',
'shale-sedimentary':'very fine clay/silt-sized sediment; fissile layers split readily; no metamorphic recrystallization is recorded',
'chalk':'porous soft sedimentary rock dominated by microscopic calcitic skeletal remains; vigorous effervescence is reported in cold dilute acid',
'travertine':'layered calcium-carbonate precipitate recorded at a mineral spring; some open pores; vigorous effervescence in a written cold dilute-acid test',
'dolostone':'sedimentary rock dominated by CaMg(CO3)2; intact surface reacts weakly in cold dilute acid, with more visible reaction after powdering',
'banded-iron-formation':'sedimentary rock with alternating iron-oxide-rich and silica/chert-rich bands; the iron-rich layers contain abundant hematite',
'slate-metamorphic':'fine-grained low-grade metamorphic rock from mudrock; closely spaced slaty cleavage; individual mica grains are not visible without magnification',
'marble-metamorphic':'interlocking recrystallized calcite grains; non-foliated specimen; vigorous effervescence in a written dilute-acid test; limestone protolith',
'amphibolite':'metamorphic rock dominated by hornblende and plagioclase; supplied protolith is basalt/gabbro; recrystallized interlocking texture',
'fluorapatite':'fluorine-dominant apatite member; supplied formula Ca5(PO4)3F; hardness 5; hexagonal crystals',
'alabaster-massive-gypsum':'massive fine-grained white gypsum, CaSO4.2H2O; Mohs hardness about 2; not the fibrous or clear crystalline variety',
'amazonite':'green microcline potassium feldspar; KAlSi3O8; hardness about 6; two cleavage directions near right angles',
'prehnite':'pale green hydrous calcium-aluminum silicate; supplied formula Ca2Al(AlSi3O10)(OH)2; botryoidal aggregates; hardness 6-6.5',
'wollastonite':'calcium silicate with supplied formula CaSiO3; white bladed/prismatic aggregate; hardness 4.5-5.5',
'dioptase':'green copper silicate with supplied formula Cu6Si6O18.6H2O; hardness about 5; rhombohedral crystals in a secondary copper deposit',
'rock-crystal':'colorless transparent quartz; SiO2; hardness 7; conchoidal fracture; give the specific listed quartz variety',
'milky-quartz':'white cloudy quartz; SiO2; hardness 7; cloudiness is attributed to microscopic inclusions; give the specific listed variety',
'smoky-quartz':'brown to gray translucent quartz; SiO2; hardness 7; natural irradiation-related color centers are recorded; give the specific listed variety',
'aventurine':'quartz-rich material with sparkling platy inclusions; SiO2 host; hardness about 7; give the specific listed variety',
'agate-chalcedony':'microcrystalline quartz with curved bands; SiO2; give the listed variety or slash alias, rather than only the parent mineral',
'jasper':'opaque microcrystalline quartz; iron-bearing inclusions impart the recorded red/brown color; give the specific listed variety',
"tiger-s-eye":'quartz-rich golden-brown material with fibrous texture and a moving silky reflective band (chatoyancy); give the specific listed variety',
}
def photo(slug):
 r=ROWS[slug];path=ROOT/f'app/static/media/rocks-and-minerals/{slug}.jpg';manifest=json.loads((ROOT/'app/static/media/manifest.json').read_text())['rocks-and-minerals'];m=next(x for x in manifest if x['slug']==slug)
 # Library extension is taken from the retained record when a specimen is PNG.
 if not path.exists():path=ROOT/m.get('file',m.get('path',''))
 if not path.is_file():
  candidates=list((ROOT/'app/static/media/rocks-and-minerals').glob(slug+'.*'));assert candidates,slug;path=candidates[0]
 raw=path.read_bytes();im=Image.open(io.BytesIO(raw))
 return {'kind':'figure','url':'/'+str(path.relative_to(ROOT/'app')),'sha256':hashlib.sha256(raw).hexdigest(),'content_type':'image/png' if path.suffix=='.png' else 'image/jpeg','width':im.width,'height':im.height,'alt':'Unlabeled specimen photograph','attribution':m.get('attribution',m.get('credit','Open-license specimen photograph')),'license':m.get('license','')}

def identification(slug,label,section,points=2):
 r=ROWS[slug];a=photo(slug);a['alt']='Specimen '+label
 observation=NOTES.get(slug)
 if not observation:
  from app.services.rm_coach_mocks import observed
  observation=observed(r)
 name=r['list_name'];accepted=[name]
 if slug=='agate-chalcedony':accepted+=['Agate']
 if slug=='fluorapatite':accepted=['Fluorapatite','Fluorine apatite']
 if slug=='alabaster-massive-gypsum':accepted=['Alabaster','Alabaster gypsum']
 if slug=='rock-crystal':accepted=['Rock Crystal','Rock crystal quartz']
 s={'stem':f'Specimen {label}: identify the listed rock, mineral or specified variety using the photograph and supplied observations.','question_type':'short_answer','choices':[],'assets':[a],'answer_spec':{'answer':name,'accepted':accepted,'points':points,'rubric':f'{points:g} points for the requested listed identity or a scientifically equivalent specific name. A generic group/parent name alone is insufficient when a variety or specific member is requested.','grading_context':{'diagnostic_observations':observation,'requested_identity':name}},'explanation':name+'. Diagnostic observations: '+observation,'citations':[{'url':SOURCE['rules']},{'url':SOURCE['minerals']}],'concept_id':None,'estimated_seconds':25,'presentation':{'section':section,'context':f'Specimen {label} observations: {observation}'}}
 return {'position':0,'question_id':None,'snapshot':s,'changed':True,'provenance':{'import_kind':'generated_original_station','original':True,'generator_version':'rm-audit-repair-v1','answer_computed_from':'2027 B44-B45 exact listed identity; retained licensed specimen record and supplied diagnostic observations','category':'identify','kind':'identify','section':section,'item_spec':{'specimen':slug,'diagnostics':observation},'topic_tags':['specimen identification',r['kind'],slug]}}

STATIONS=[('Igneous evidence','igneous',['rhyolite-igneous','tuff-breccia','granite-igneous','basalt-igneous','peridotite']),('Chemical and fine sediment','chem_sed',['shale-sedimentary','chalk','travertine','dolostone','banded-iron-formation']),('Metamorphic evidence','metamorphic',['slate-metamorphic','marble-metamorphic','amphibolite','gneiss-metamorphic','quartzite-metamorphic']),('Clastic histories','clastic',['conglomerate-sedimentary','breccia-sedimentary','arkose','greywacke','coquina']),('Quartz varieties and silicate evidence','silicates_framework',['rock-crystal','milky-quartz','smoky-quartz','aventurine','agate-chalcedony']),('Silicate chemistry','silicates_sheet_chain',['amazonite','prehnite','wollastonite','dioptase','kyanite']),('Industrial mineral records','salts',['fluorapatite','alabaster-massive-gypsum','calcite','halite','barite']),('Color, structure and ores','oxides_ores',['jasper','tiger-s-eye','magnetite','hematite','graphite'])]

def habit_asset(group):
 import cairosvg
 from html import escape
 body='<rect width="1200" height="390" fill="white"/><g font-family="Arial" font-size="20" fill="#18352a" stroke="#234b3d" stroke-width="2">'
 names=[['dodecahedral','octahedral','hexagonal'],['doubly terminated','prismatic','micaceous'],['geodic','hopper','pisolitic']][group]
 descriptions={'dodecahedral':'12 rhombic natural faces','octahedral':'8 triangular natural faces','hexagonal':'6-sided cross-section','doubly terminated':'Natural points at both ends','prismatic':'Long crystal; nearly constant cross-section','micaceous':'Thin, flat, parallel growth plates','geodic':'Hollow cavity with crystals lining inside','hopper':'Stepped, hollow crystal faces','pisolitic':'Separate concentric coated spheres, 5 mm'}
 for col,name in enumerate(names):
  ox=col*400;body+=f'<g transform="translate({ox},0)"><text x="18" y="32" stroke="none">Record {chr(65+col)}</text>'
  if name in ['dodecahedral','octahedral','hexagonal']:
   phi=(1+math.sqrt(5))/2
   if name=='dodecahedral':
    vertices=[(x,y,z) for x in [-1,1] for y in [-1,1] for z in [-1,1]]
    vertices += [(2,0,0),(-2,0,0),(0,2,0),(0,-2,0),(0,0,2),(0,0,-2)]
   elif name=='octahedral':vertices=[(1.6,0,0),(-1.6,0,0),(0,1.6,0),(0,-1.6,0),(0,0,1.6),(0,0,-1.6)]
   else:vertices=[(math.cos(k*math.pi/3),math.sin(k*math.pi/3),z) for z in [-1.3,1.3] for k in range(6)]
   if name=='hexagonal':edges=[(j*6+k,j*6+(k+1)%6) for j in range(2) for k in range(6)]+[(k,k+6) for k in range(6)]
   else:
    pairs=[(sum((vertices[i][k]-vertices[j][k])**2 for k in range(3)),i,j) for i in range(len(vertices)) for j in range(i)]
    minimum=min(x[0] for x in pairs);edges=[(i,j) for d,i,j in pairs if abs(d-minimum)<1e-6]
   def project(v):
    x,y,z=v;xr=.82*x+.57*y;yr=-.31*x+.44*y+.84*z;return (195+72*xr,175-65*yr)
   for i,j in edges:
    a,b=project(vertices[i]),project(vertices[j]);body+=f'<path d="M{a[0]:.1f} {a[1]:.1f}L{b[0]:.1f} {b[1]:.1f}" fill="none"/>'
  elif name=='doubly terminated':body+='<path d="M90 170L140 105H245L300 170L245 235H140Z M140 105V235 M245 105V235 M90 170H300" fill="#dce9e3"/>'
  elif name=='prismatic':body+='<path d="M60 210L90 145L310 110L340 175Z M90 145L100 220L340 175 M60 210L100 220" fill="#dce9e3"/>'
  elif name=='micaceous':
   for j in range(7):body+=f'<path d="M85 {140+j*12}L245 {105+j*12}L315 {140+j*12}L155 {175+j*12}Z" fill="#dce9e3"/>'
  elif name=='geodic':
   body+='<ellipse cx="195" cy="175" rx="125" ry="100" fill="#e4e0d6"/><ellipse cx="195" cy="175" rx="98" ry="73" fill="white"/>'
   for k in range(12):
    a=2*math.pi*k/12;x=195+98*math.cos(a);y=175+73*math.sin(a);body+=f'<path d="M{x-7:.1f} {y-7:.1f}L{195+73*math.cos(a):.1f} {175+49*math.sin(a):.1f}L{x+7:.1f} {y+7:.1f}Z" fill="#b9d2c6"/>'
  elif name=='hopper':
   for j in range(5):body+=f'<rect x="{90+j*17}" y="{80+j*17}" width="{210-j*34}" height="{210-j*34}" fill="none"/>'
   body+='<path d="M90 80L158 148 M300 80L232 148 M90 290L158 222 M300 290L232 222"/>'
  else:
   for x,y,r in [(95,130,30),(170,110,32),(250,125,31),(125,215,36),(225,215,34),(300,220,28)]:
    for f in [1,.65,.32]:body+=f'<circle cx="{x}" cy="{y}" r="{r*f}" fill="none"/>'
  words=textwrap.wrap(descriptions[name],36)
  for j,word in enumerate(words):body+=f'<text x="18" y="{330+j*26}" stroke="none">{escape(word)}</text>'
  body+='</g>'
 body+='</g>'
 raw=cairosvg.svg2png(bytestring=('<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="390">'+body+'</svg>').encode());sha=hashlib.sha256(raw).hexdigest()
 return {'kind':'figure','url':'data:image/png;base64,'+base64.b64encode(raw).decode(),'sha256':sha,'width':1200,'height':390,'content_type':'image/png','alt':'Idealized natural growth records: '+ '; '.join(chr(65+i)+': '+descriptions[n] for i,n in enumerate(names)),'attribution':'Original idealized growth diagrams: Fieldstone; observations describe natural growth, not broken surfaces','license':'CC0'},names


def remaining_habits_asset():
 import cairosvg
 svg='<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="360" viewBox="0 0 1200 360"><rect width="1200" height="360" fill="white"/><g font-family="Arial" font-size="19" fill="#163e30" stroke="#245443" stroke-width="2">'
 captions=['Broad, flat single crystal; thickness much smaller than width','Compact aggregate; no visible external crystal faces','Surface coated with tiny projecting crystals','Two joined individuals related by a crystallographic mirror operation']
 for n in range(4):
  svg+=f'<g transform="translate({n*300},0)"><text x="18" y="28" stroke="none">Record {chr(65+n)}</text>'
  if n==0:svg+='<path d="M35 120L205 90L265 145L95 180Z M35 120V145L95 205L265 170V145 M95 180V205" fill="#cddfd5"/>'
  elif n==1:svg+='<path d="M35 160Q25 110 80 90L180 80Q240 80 265 130L255 190Q235 225 170 230L65 215Z" fill="#d3d7cd"/>'
  elif n==2:
   svg+='<path d="M30 210L265 205L250 250H45Z" fill="#d8d1bd"/>'
   for j in range(11):
    x=35+j*20;y=145+(j%3)*12;svg+=f'<path d="M{x} 210V{y}L{x+7} {y-17}L{x+15} {y}V210Z" fill="#c6dccc"/>'
  else:svg+='<path d="M55 215L115 105L150 125V170L85 235Z M245 215L185 105L150 125V170L215 235Z" fill="#cbded3"/><path d="M150 70V255" stroke-dasharray="6 5"/><path d="M110 135L190 135 M115 130L110 135L115 140 M185 130L190 135L185 140" fill="none"/>'
  for k,line in enumerate(textwrap.wrap(captions[n],28)):svg+=f'<text x="18" y="{286+22*k}" stroke="none">{line}</text>'
  svg+='</g>'
 svg+='</g></svg>';raw=cairosvg.svg2png(bytestring=svg.encode());sha=hashlib.sha256(raw).hexdigest()
 return {'kind':'figure','url':'data:image/png;base64,'+base64.b64encode(raw).decode(),'sha256':sha,'width':1200,'height':360,'content_type':'image/png','alt':'Growth records A-D. '+ '; '.join(captions),'attribution':'Original schematic growth records: Fieldstone','license':'CC0'}

def coverage_paper(existing):
 items=[];stations=copy.deepcopy(STATIONS)
 # Preserve every old leaf target as well as filling the audited gaps.
 parents={'apatite','gypsum','amphibole-group','pyroxene-group','feldspar-group','plagioclase-feldspars','potassium-feldspars','garnet','mica-group','quartz','sandstone-sedimentary','limestone-sedimentary'}
 extra={'peridot-olivine','emerald-beryl','aquamarine-beryl','morganite-beryl','kunzite-spodumene','hiddenite-spodumene','ruby-corundum','sapphire-corundum','pearl','amber'}
 required=set(ROWS)-parents-extra
 seen=set()
 for e in existing:
  for i in e['items']:
   if i['provenance'].get('category')=='identify':
    sp=i['provenance'].get('item_spec',{});seen.update([sp['specimen']] if sp.get('specimen') else sp.get('specimens',[]))
 selected={s for _,_,slugs in stations for s in slugs}
 missing=required-seen-selected
 for slug in sorted(missing):
  wanted='rock' if ROWS[slug]['kind']=='rock' else 'mineral';done=False
  for n,(title,theme,slugs) in enumerate(stations):
   if (n<4)!=(wanted=='rock'):continue
   for j,old in enumerate(slugs):
    if old in seen and old not in required-seen:
     slugs[j]=slug;selected.discard(old);selected.add(slug);done=True;break
   if done:break
  assert done,slug
 for number,(title,theme,slugs) in enumerate(stations,1):
  section=f'Station {number}: {title}'
  items.extend(identification(slug,f'{number}{chr(65+j)}',section) for j,slug in enumerate(slugs))
  bank=cases(theme,6+(number%6))
  used={i['snapshot']['stem'] for i in items}|{q['stem'] for q in bank}
  extras=[task('Temporary habit slot',['placeholder'],{},SOURCE['minerals'])] if number in [5,6,7] else []
  for offset in range(1,7):
   for q in cases(theme,(number+offset)%6)[1:3]:
    if q['stem'] not in used:extras.append(q);used.add(q['stem'])
    if len(extras)==2:break
   if len(extras)==2:break
  assert len(extras)==2,(number,theme)
  if number in [5,6,7]:
   a,names=habit_asset(number-5)
   extras[0]=task('Name the permitted habit illustrated by each intact natural growth record A, B and C. Use the face/aggregate observations; do not substitute cleavage or fracture terms.',[f'{chr(65+j)}: {name}' for j,name in enumerate(names)],{'growth_records':{chr(65+j):name for j,name in enumerate(names)}},SOURCE['minerals'],a,'permitted mineral habits')
  for q in bank+extras:items.append(patch_item(new_record(section,theme),q,theme,3))
 capstones=[
 ('A magma first produces coarse crystals; its remaining melt erupts and cools rapidly. Name the two-stage texture, describe each stage, explain what must happen to the early crystals for fractional crystallization to modify the remaining melt composition, and reject the claim that crystal size alone proves a particular mineral species.',['Porphyritic texture','Earlier growth is followed by faster cooling of remaining melt','Fractional crystallization requires effective removal/separation of early crystals from the remaining melt','Crystal size alone does not uniquely identify a mineral species'],SOURCE['igneous']),
 ('An upright bed has coarse grains below fine grains. Above it lies cracked mud filled by a later sand layer. Name the first structure, infer a compatible flow change, explain the mud cracks and give the relative order of cracked mud and infilling sand.',['Normal graded bedding','A waning/weakening depositing flow is compatible','Mud dried and contracted during exposure','Mud cracked before later sand filled the cracks'],SOURCE['clastic']),
 ('Two samples were originally similar shale. One is next to a hot intrusion; the other lies in a broad compressed mountain belt. Name the likely metamorphism for each, explain why their textures may differ and state why one index mineral alone does not specify a unique pressure and temperature.',['Contact metamorphism near the intrusion','Regional metamorphism in the broad compressed belt','Heat and directed stress plus mineral shape can produce different textures','Bulk composition, assemblage and pressure-temperature history also matter'],SOURCE['metamorphic']),
 ('Compare calcite and aragonite, then diamond and graphite. State what each pair shares, name the structural relationship, identify why physical properties can differ and explain why color alone cannot establish which member is present.',['Members of each pair share chemical composition','Both pairs illustrate polymorphism','Different crystal structures/bonding can produce different properties','Color is not uniquely diagnostic of structure or species'],SOURCE['minerals']),
 ('A zircon crystal, assumed to have remained a closed system, records an age older than the sandstone containing it. Identify the earlier event the age can record, explain transport into the sandstone, explain why sandstone deposition need not share that age and identify a later change that would violate the closed-system assumption and could disturb the age interpretation.',['The age can record crystallization in an older igneous source','Erosion and transport can move zircon into sediment','Deposition can occur after source crystallization','Later uranium/lead loss or gain can disturb the closed-system interpretation'],'https://pubs.usgs.gov/fs/2012/3067/fs2012-3067.pdf'),
 ('A buyer needs mineral feedstock for plaster casts and conductive wiring. Name one appropriate listed material for each, connect the first to its water-related processing and connect the second to the useful physical property.',['Gypsum is appropriate for plaster','Native copper is appropriate for conductive wiring','Gypsum dehydration and subsequent rehydration/recrystallization support plaster hardening','Copper electrical conductivity supports wiring'],SOURCE['uses'])]
 capstones[3]=('Use growth records A-D. Name the permitted habit for each intact crystal or aggregate; do not substitute cleavage or fracture terms.',['A: tabular','B: massive','C: druzy','D: twinning'],SOURCE['minerals'])
 for j,(q,c,source) in enumerate(capstones):items.append(patch_item(new_record('Integrated evidence tasks','rocks' if j<3 else 'minerals'),task(q,c,{},source,tag='integrated transfer'),'rocks' if j<3 else 'minerals',4))
 growth=items[-3];growth['snapshot']['assets']=[remaining_habits_asset()];growth['snapshot']['answer_spec']['grading_context']['growth_records']={'A':'tabular','B':'massive','C':'druzy','D':'twinning'};growth['provenance']['item_spec']['data']['growth_records']={'A':'tabular','B':'massive','C':'druzy','D':'twinning'};growth['provenance']['image_dependent']=True;growth['provenance']['figure_resolved']=True;growth['provenance']['figure_match']='supplied_record'
 for j,i in enumerate(items):i['position']=j+1
 return {'id':None,'old_exam_id':None,'title':'Rocks and Minerals B 2027: Mock 13 - Coverage and Transfer Practice','duration_minutes':50,'blueprint':{'strict_timer':True,'competition_level':'state_national','import_kind':'generated_original_station'},'items':items,'profile':profile(items),'instructions':'50 minutes, strict continuous timer; 86 questions, 224 points. State/National specimen scope, including marked entries with supplied diagnostic observations. Not yet student-calibrated or subject-expert approved. One binder, one field guide, one annotated 2027 list, Class II calculator and magnifier as allowed. Give the specific listed identity when requested. Explain evidence and assumptions; incomplete criteria earn partial credit. No real acid or taste tests.'}

def cleanup_comparisons(item,label_specimens):
 s=item['snapshot'];spec=s['answer_spec'];rub=spec.get('rubric','')
 if 'Naming a property without the contrast earns half.' in rub:
  valid=rub.split('correct contrast: ',1)[1].split('. Naming a property',1)[0]
  if 'Serpentinite is not' in valid:
   valid='foliation: Garnet Schist displays visible foliation; Serpentinite displays no visible foliation in the supplied specimen report'
   schist=next(label for label,slug in label_specimens.items() if slug=='garnet-schist');serpent=next(label for label,slug in label_specimens.items() if slug=='serpentinite')
   s['stem']+=f' The supplied report records visible foliation in {schist} and no visible foliation in {serpent}; this describes these specimens rather than every occurrence of these rock types.'
  if 'Greywacke is made of rock fragments' in valid:valid='grain composition and matrix: Greywacke is matrix-rich and commonly contains abundant rock fragments; Arkose is a feldspar-rich sandstone, commonly with angular feldspar and quartz grains'
  criteria=['Identify a valid distinguishing property','State the correct contrast for the two named specimens: '+valid]
  data=item['provenance'].get('item_spec',{})
  key=data.get('primary_key');labels=re.findall(r'Specimens ([0-9]+[A-Z]) and ([0-9]+[A-Z])',s['stem'])
  if data.get('excluded_key') and labels:
   excluded=data['excluded_key'].replace('_',' ');first,second=labels[0];s['stem']=f'Earlier identification questions supplied {excluded} results for {first} and {second}. Use a DIFFERENT property to distinguish those specimens, and explain the contrast using the additional written test record below.'
  if key in ['specific_gravity','hardness'] and labels and all(label in label_specimens for label in labels[0]):
   field='sg' if key=='specific_gravity' else 'mohs';property_name='specific gravity' if field=='sg' else 'Mohs hardness'
   values=[ROWS[label_specimens[label]].get(field) for label in labels[0]]
   if all(values):s['stem']+=' Supplied written tests: '+ '; '.join(f'Specimen {label}: {property_name} '+ '-'.join(map(str,value)) for label,value in zip(labels[0],values))+'.'

  if key in ['acid','cleavage','streak'] and labels and all(label in label_specimens for label in labels[0]):
   field=key;title={'acid':'reaction to cold dilute HCl in a supplied written test (no actual acid testing)','cleavage':'cleavage in the supplied breakage report','streak':'powder streak in the supplied written test'}[key]
   s['stem']+=' Additional written observations: '+ '; '.join(f'Specimen {label}: {title}: '+str(ROWS[label_specimens[label]].get(field,'not recorded')) for label in labels[0])+'.'
  if labels and all(label in label_specimens for label in labels[0]):
   mapping={label:ROWS[label_specimens[label]]['name'] for label in labels[0]}
   for label,name in sorted(mapping.items(),key=lambda pair:-len(pair[1])):
    target=name if name in valid else name.split('(')[0].strip()
    if target in valid:valid=valid.replace(target,f'{label} ({name})')
   criteria=['Identify a valid distinguishing property','State the correct labeled contrast: '+valid]
  s['explanation']=valid
  spec.update(answer=valid,accepted=[valid],rubric='Award half for a valid distinguishing property and half for a correct specimen contrast; accept scientifically equivalent complete contrasts.',rubric_criteria=criteria,criterion_count=2,grading_context={'valid_specimen_contrasts':valid,'criteria':criteria})
  item['changed']=True
 if s['stem'].startswith('What term describes a mineral that grows as long, thin, flexible fibers'):
  q=task('An intact mineral aggregate grew as many thin, sheet-like, readily separable parallel plates, characteristic of mica growth. Give the permitted habit name; do not describe a newly broken fracture surface.',['Micaceous'],{},SOURCE['minerals'],tag='permitted habit')
  return patch_item(item,q,'mineral habits')
 return item

def profile(items):
 total=sum(float(i['snapshot']['answer_spec']['points']) for i in items);idpt=sum(float(i['snapshot']['answer_spec']['points']) for i in items if i['provenance'].get('category')=='identify')
 return {'questions':len(items),'points':total,'identification_points':idpt,'identification_point_share':idpt/total if total else 0,'strict_timer':True,'difficulty_calibration':'not yet student-calibrated'}

def build():
 plans=[]
 for old in BASE:
  if old['id'] not in [457,460,461,462,463,464,465,466,467,481,482]:continue
  e=copy.deepcopy(old);e.pop('attempts',None);e['old_exam_id']=old['id'];label_specimens={re.search(r'Specimen ([0-9]+[A-Z]):',i['snapshot']['stem']).group(1):i['provenance']['item_spec']['specimen'] for i in old['items'] if i['provenance'].get('category')=='identify' and i['provenance'].get('item_spec',{}).get('specimen') and re.search(r'Specimen ([0-9]+[A-Z]):',i['snapshot']['stem'])};e['items']=[cleanup_comparisons(copy.deepcopy(i),label_specimens) for i in old['items']]
  if old['id'] in [460,461]:
   remove='Station 4:' if old['id']==460 else 'Station 6:';stationnum=4 if old['id']==460 else 6
   e['items']=[i for i in e['items'] if not i['provenance'].get('section','').startswith(remove)]
   title,theme,slugs=STATIONS[3 if old['id']==460 else 1];section=f'Station {stationnum}: {title}'
   new=[identification(slug,f'{stationnum}{chr(65+j)}',section) for j,slug in enumerate(slugs)]
   bank=cases(theme,old['id']%6)
   bank+=cases('metamorphic' if theme=='clastic' else 'clastic',(old['id']+1)%6)[:2]
   new += [patch_item(new_record(section,theme),q,theme,3) for q in bank]
   start=next((idx for idx,i in enumerate(e['items']) if i['provenance'].get('station',100)>stationnum),len(e['items']))
   e['items'][start:start]=new
  if old['id'] in [462,463,464,465,466,467]:
   variant=[462,463,464,465,466,467].index(old['id']);groups={}
   for idx,item in enumerate(e['items']):groups.setdefault(item['provenance'].get('section'),[]).append(idx)
   for section,indices in groups.items():
    non=[idx for idx in indices if e['items'][idx]['provenance'].get('category')!='identify'];theme=e['items'][indices[0]]['provenance'].get('topic_tags',['minerals'])[0]
    bank=cases(theme,variant)
    for idx,q in zip(non[-3:],bank):e['items'][idx]=patch_item(e['items'][idx],q,theme)
  if old['id'] in [481,482]:
   # Keep 150 identification points, but reduce the single final-grid stake from75to50.
   for item in e['items']:
    if item['provenance'].get('category')=='identify':item['snapshot']['answer_spec']['points']=50 if item['position']==86 else 4;item['changed']=True
   for pos,theme,variant in [(6,'igneous',0 if old['id']==481 else 1),(23,'clastic',2 if old['id']==481 else 3),(40,'metamorphic',4 if old['id']==481 else 5),(57,'metallic',2 if old['id']==481 else 4)]:
    e['items'][pos-1]=patch_item(e['items'][pos-1],cases(theme,variant)[0],theme)
   for pos,theme,variant in [(17,'igneous',3 if old['id']==481 else 4),(34,'chem_sed',1 if old['id']==481 else 2),(51,'metamorphic',0 if old['id']==481 else 1),(85,'gems',4 if old['id']==481 else 5)]:e['items'][pos-1]=patch_item(e['items'][pos-1],cases(theme,variant)[1],theme)
   for item in e['items']:
    if item['provenance'].get('category')=='identify':
     p=item['snapshot']['answer_spec']['points']
     answer=item['snapshot']['answer_spec'].get('answer','')
     if answer=='Rock Gypsum':
      item['snapshot']['answer_spec']['accepted']=['Rock Gypsum'];item['snapshot']['explanation']='Rock Gypsum is the required rock entry; gypsum alone identifies its mineral composition.'
     if answer in ['Talc Schist (Soapstone)','Soapstone','Talc Schist/Soapstone']:
      item['snapshot']['answer_spec']['accepted']=['Soapstone','Talc Schist (Soapstone)'];item['snapshot']['explanation']='Talc Schist (Soapstone) is the combined official-list rock entry. The pictured massive talc-rich specimen is soapstone.'
      presentation=item['snapshot'].get('presentation',{});presentation['context']=presentation.get('context','').replace('massive; no marked foliation','massive to weakly foliated talc-rich texture').replace('massive, no marked foliation','massive to weakly foliated talc-rich texture');item['snapshot']['presentation']=presentation
     if answer=='Serpentinite':item['snapshot']['stem']+=' The supplied mineral report records predominantly serpentine-group minerals, with no significant talc.'
     item['snapshot']['explanation']=item['snapshot'].get('explanation','').replace('3 points','2 points' if item['position']==86 else '4 points')
     if item['position']==86:
      aliases=item['snapshot']['answer_spec'].get('specimen_grid',{}).get('aliases',{})
      for label in aliases:aliases[label]=[a for a in aliases[label] if a.lower() not in ['rock salt','rock gypsum','potassium feldspar','k-feldspar']]
      item['snapshot']['explanation']='Two points per correct labeled identity, for 50 points total. Grade each label independently using the supplied exact identity aliases; do not carry credit between labels.'
     item['snapshot']['answer_spec']['rubric']=('Award two points per correctly labeled identity; no credit carried across labels.' if item['position']==86 else 'Four points for the official-list entry named in the reference. Accept true synonyms of that entry, not a parent class or separately named gem variety; use the requested taxonomic specificity.')
  names={457:'Station Practice 1',460:'Station Practice 2',461:'Station Practice 3',462:'Mock 4 - Data and Specimens',463:'Mock 5 - Minerals and Rock Histories',464:'Mock 6 - Processes and Resources',465:'Mock 7 - Regional Scope',466:'Mock 8 - Regional Scope',467:'Mock 9 - State Specimen Scope',481:'Mock 11 - Evidence Challenge',482:'Mock 12 - Evidence Challenge'}
  e['title']='Rocks and Minerals B 2027: '+names[old['id']]+' (Revised Practice)'
  for idx,item in enumerate(e['items']):item['position']=idx+1
  e['profile']=profile(e['items']);e['instructions']='50 minutes, strict continuous timer. Original revised practice; not yet student-calibrated or subject-expert approved. One binder, one field guide, the 2027 list, Class II calculator and magnifier as permitted by the rules. Use the supplied observations, answer each requested part and include units. Identification is scored only for identity tasks; explanations earn criterion-based partial credit. No real acid or taste tests.'
  plans.append(e)
 plans.append(coverage_paper(plans))
 return plans

if __name__=='__main__':
 plans=build();path=OUT/'candidates.json';path.write_text(json.dumps({'format':'snapshot-revision-v1','plans':plans},indent=2));print(json.dumps([{'old_exam_id':e['old_exam_id'],'title':e['title'],'profile':e['profile'],'changed':sum(i.get('changed',False) for i in e['items'])} for e in plans],indent=2))
