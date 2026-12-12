"""Small scientifically derived repairs to retained drafts; no review approval."""
import copy,json,time
from app.services.water_quality_content import FOLDER
from scripts.build_heredity_course import digest


def edit(slug,fn):
    path=FOLDER/'lesson-drafts'/(slug+'.json');old=json.load(open(path));d=copy.deepcopy(old['draft']);fn(d)
    from scripts.water_quality_copy_format import readable
    def format_tree(v):
        if isinstance(v,str):return readable(v)
        if isinstance(v,list):return[format_tree(x)for x in v]
        if isinstance(v,dict):return{k:format_tree(x)if k not in{'url','image_kinds'}else x for k,x in v.items()}
        return v
    for key in ['summary','cards','worked_example','transfer','checks']:d[key]=format_tree(d[key])
    if d==old['draft']:return
    history=FOLDER/'lesson-drafts/repairs';history.mkdir(exist_ok=True)
    (history/(slug+'-before-literal-'+str(time.time_ns())+'.json')).write_text(json.dumps(old,indent=2)+'\n')
    path.write_text(json.dumps({'input_sha256':digest({'parent':old['input_sha256'],'literal_repair':d}),'editorial_repair_of':old['input_sha256'],'draft':d},indent=2)+'\n')


def replace(d,old,new):
    def walk(v):
        if isinstance(v,str):return v.replace(old,new)
        if isinstance(v,list):return[walk(x)for x in v]
        if isinstance(v,dict):return{k:walk(x)for k,x in v.items()}
        return v
    changed=walk(d);d.clear();d.update(changed)


def salinity(d):
    d['limitations']=[x for x in d['limitations']if 'choices and keyed index require correction'not in x]
    replace(d,'Oxygen saturation is the maximum equilibrium concentration under specified temperature, salinity, and atmospheric pressure.','The oxygen saturation concentration is an equilibrium reference at specified temperature, salinity and atmospheric pressure. Actual water can be supersaturated, with percent saturation above 100%, for example during strong photosynthesis.')
    replace(d,'BOD is oxygen consumed during a defined timed test by biological and chemical processes; it is not the instantaneous DO concentration.','BOD is oxygen consumed by biological oxidation during a defined test; it is not the instantaneous DO concentration or the separate chemical-oxygen-demand test.')
    replace(d,'BOD is oxygen consumed by biological oxidation during a defined test; it is not the instantaneous DO concentration or the separate chemical-oxygen-demand test.','BOD measures oxygen consumption during a defined incubation, principally from microbial degradation of organic matter; depending on the test and material, oxidation of reduced inorganic substances can contribute. It is distinct from instantaneous DO and from chemical oxygen demand (COD).')
    replace(d,'A sharp depth interval where temperature, salinity, and therefore density change rapidly is a pycnocline; it can restrict vertical mixing.','A depth interval where density changes rapidly is a pycnocline; it can restrict vertical mixing. Temperature and/or salinity changes can produce it. A temperature gradient is a thermocline; a salinity gradient is a halocline.')
    replace(d,'A temperature gradient is a thermocline; a salinity gradient is a halocline.','A layer with a rapid temperature change over depth is a thermocline; a layer with a rapid salinity change over depth is a halocline.')
    replace(d,'Surface and bottom measurements can establish that layering exists, but they do not establish a continuous profile or prove a particular circulation class.','Surface and bottom measurements can support a density-stratification hypothesis; a depth profile is needed to locate a continuous pycnocline or characterize intervening layers. Endpoints alone do not establish a complete circulation class.')
    d['checks'][2]={'question':'Two synthetic samples each contain 6.0 mg/L DO. Their stipulated saturation concentrations, calculated for their respective conditions, are X:8.0 mg/L and Y:7.5 mg/L. Which comparison is correct?',
        'choices':['X is 75% saturated and Y is 80% saturated.','X is 80% saturated and Y is 75% saturated.','Both are 100% saturated because the DO concentrations match.','Both are 6% saturated because saturation concentration is irrelevant.'],
        'correct_index':0,'explanation':'Use measured DO/saturation concentration×100 separately: X=6/8×100=75%; Y=6/7.5×100=80%. Given the reference concentrations, no unsupported temperature-versus-salinity ranking is needed.','image_kinds':[]}


def methods(d):
    d['transfer']['criteria'][1]='In the written plan, specify intended methods and units for salinity, temperature, turbidity or Secchi depth, DO, nitrate, phosphate, solids, fecal coliform and BOD, with relevant sampling and incubation conditions. Use supplied or hypothetical data; do not actually collect or experimentally measure samples.'
    d['transfer']['criteria'][5]='States that fecal-coliform counts are indicators consistent with possible fecal contamination, including possible environmental sources; they do not identify a particular pathogen.'
    replace(d,'A one-unit decrease represents approximately tenfold greater hydrogen-ion concentration for the same comparison convention.','A one-unit pH decrease represents tenfold greater hydrogen-ion activity; when activity coefficients are comparable, this is often approximated as a tenfold concentration increase.')
    replace(d,'A hydrometer or salinometer estimates density-related buoyancy: saltier water makes it float higher.','A hydrometer estimates density through buoyancy: denser water makes it float higher. Conductivity-based salinometers use a different calibrated relationship; the term salinometer does not always mean a floating hydrometer.')
    replace(d,'Nitrate testing asks whether oxidized inorganic nitrogen is elevated;','Nitrate testing asks whether nitrate is elevated; some methods report nitrate plus nitrite, so check the method and reporting label;')
    replace(d,'potential potential oxygen stress, depending on the organisms and exposure, depending on the organisms and exposure','potential oxygen stress, depending on the organisms and exposure')
    replace(d,'support oxygen consumption affecting organisms','support greater oxygen demand and possible reduced oxygen availability; effects on organisms depend on species, life stage and exposure')
    replace(d,'Fecal coliform monitoring asks whether fecal material from warm-blooded animals is present.','Fecal coliform monitoring uses indicator bacteria as evidence of possible fecal contamination.')
    replace(d,'A high count supports fecal contamination, but fecal indicators are not proof of a particular pathogen or disease.','A high count is consistent with possible fecal contamination, but environmental sources can also contribute; it does not establish a source, specific pathogen or disease.')
    d['worked_example']['prompt']='Synthetic samples were collected at estuary Station A and reference Station B before and six hours after a storm, at matched depths and tidal stages. Determine which questions the tests address and state a supported conclusion.'
    if 'Reference B before:'not in d['worked_example']['steps'][0]:d['worked_example']['steps'][0]+=' Reference B before: salinity19.9ppt, turbidity9NTU, nitrate0.75mgN/L, phosphate0.018mgP/L, dawnDO7.0mgO₂/L.'
    d['worked_example']['steps'][3]='A’s dawn DO declined to3.8mgO₂/L. Its post-storm BOD of6.0mgO₂/L shows oxygen consumption during the assay, but no pre-storm BOD was supplied, so a BOD increase is not established. Oxygen demand could contribute. Temperature, mixing, photosynthesis and transport remain incompletely measured confounders; no particular temperature effect, decomposer or source is established.'
    d['worked_example']['steps'][4]='The fecal-coliform result is consistent with possible fecal contamination, while environmental sources can also contribute. It neither proves a particular pathogen nor identifies human sewage.'
    d['worked_example']['steps'][-1]='The paired physical and nutrient changes support a storm-associated runoff hypothesis. The post-storm fecal-coliform result independently indicates possible fecal contamination atA. Because pre-storm and reference fecal-coliform counts are missing, its timing and source cannot be linked to the storm; obtain those comparisons in repeated surveys.'
    d['worked_example']['steps'][2]='Turbidity, nitrate and phosphate rose much more at A than at reference B, supporting a spatially uneven storm-associated pattern. Report mgN/L and mgP/L on their stated elemental bases; do not relabel them as nitrate-ion or phosphate-ion mass.'


def evidence(d):
    if 'For carbonate-related reef monitoring'in d['cards'][-1]['body']:return
    d['cards'][-1]['body']+=' For carbonate-related reef monitoring, aragonite saturation state (Ω) is a dimensionless activity-product ratio relative to solubility equilibrium. Ω below 1 indicates thermodynamic undersaturation; it does not guarantee a particular biological dissolution rate. Estimate it using sufficient independent carbonate-system measurements, such as alkalinity and pH or dissolved inorganic carbon, with temperature, salinity and appropriate equilibrium calculations. pH alone is insufficient. For example, a supplied Ω of 0.8 supports undersaturation, while a pH of 7.8 alone does not establish Ω.'


def reef(d):
    replace(d,'gametes form a zygote and free-swimming planula larva','gametes fuse to form a zygote, which develops into a free-swimming planula larva')
    replace(d,'twice the grazer density','1.5 times the grazer density')
    replace(d,'nitrogen or phosphorus with explicit units','nitrates and phosphates with explicit reporting units')


def nutrients(d):
    replace(d,'Decomposition and excretion return organic nitrogen to ammonium.','Decomposition (mineralization) converts organic nitrogen to ammonium, while animal excretion can release ammonium and other dissolved nitrogen compounds.')
    replace(d,'generally support less biomass at the highest trophic levels','generally provide less energy or production to the highest trophic levels; aquatic biomass pyramids can sometimes be inverted because producers turn over rapidly')
    d['checks'][2]['question']='In a synthetic sequence, a storm first raises dissolved nitrate and phosphate; producer biomass then increases, followed by abundant dead material, rising BOD and falling bottom DO. Which mechanism is consistent with this sequence?'
    d['checks'][2]['choices'][0]='Nutrient enrichment could stimulate producers, followed by oxygen consumption during decomposition of their dead material.'


def pollution(d):
    replace(d,'A bloom is evidence of a harmful condition','An algal bloom indicates elevated algal biomass, not necessarily harm; confirm adverse effects with appropriate organism, toxin, oxygen or ecological evidence')
    if not any('first-year recommendation'in x for x in d['transfer']['criteria']):d['transfer']['criteria'].insert(0,'States and defends one first-year recommendation using the selected goal, expected benefit and feasibility; any evidence-supported choice is acceptable.')
    if not any('year one and year two'in x for x in d['transfer']['criteria']):d['transfer']['criteria'].append('Specifies a baseline before intervention and matched repeated follow-up in both year one and year two, with consistent seasons/protocols and a suitable comparison.')


def treatment(d):
    d['worked_example']['prompt']=d['worked_example']['prompt'].replace('all from representative samples in mg/L:','from representative samples; BOD is in mgO₂/L, nitrate-N in mgN/L, phosphate-P in mgP/L and turbidity in NTU:')
    replace(d,'Primary wastewater treatment is mainly physical: screening and sedimentation remove large and settleable material.','Preliminary wastewater treatment uses screening and grit removal. Primary treatment mainly uses sedimentation, flotation or related separation to remove settleable and floating solids.')
    replace(d,'dissolved pathogens, nitrate','pathogens as well as dissolved nitrate')
    if not d['cards'][0]['body'].startswith('Coastal communities'):d['cards'][0]['body']='Coastal communities must provide safe drinking water and treat wastewater before it reaches estuaries or coastal waters. Treatment choices affect microbial risk, oxygen demand and nutrient delivery to marine receiving ecosystems. '+d['cards'][0]['body']
    for card in d['cards']:
        if card['title']=='Read treatment data cautiously':card['body']=card['body'].replace('Lower nitrate or phosphate after an added nutrient-removal stage supports nutrient removal, but a single before-and-after value does not identify the exact mechanism without process information.','Lower nitrate or phosphate indicates lower measured concentration. Inferring mass removal requires comparable sampling, flow data or a mass balance; dilution and other flow changes can also change concentrations. Process information is needed to identify the removal mechanism.')
        if 'screening'in card['body'].lower()and 'Primary treatment'in card['body']:
            card['body']=card['body'].replace('Primary treatment is mainly physical: screening removes large debris, and settling or flotation removes much suspended material.','Preliminary treatment uses screening and grit removal. Primary treatment mainly uses sedimentation, flotation or related separation to remove settleable and floating solids.')
    d['worked_example']['steps'][2]='The final stage lowers measured nitrate-N from18to4.0mgN/L and phosphate-P from6.5to1.2mgP/L. This establishes lower measured concentrations. Actual nutrient mass removal requires flow and mass-balance evidence; dilution is an alternative if flows differ. Process data are needed to identify a specific mechanism.'
    if not any('mechanism for each proposed'in x for x in d['transfer']['criteria']):d['transfer']['criteria'].append('Explains the mechanism for each proposed addition: particle aggregation and separation for Stream A; microbial degradation of biodegradable material and a justified separate N/P-removal pathway for Stream B. Naming a treatment alone does not explain its mechanism.')
    if not any('validated disinfection'in x for x in d['transfer']['criteria']):d['transfer']['criteria'].append('For a proposed potable pathway, includes validated disinfection for microbial-risk control, with source-specific process design and verification. Microbiological testing is evidence, not itself a treatment step.')
    if not any('meet applicable drinking-water standards'in x for x in d['transfer']['criteria']):d['transfer']['criteria'].append('Requires measured microbiological and chemical results to meet applicable drinking-water standards or the specified potable-use requirements; collecting a test result alone does not establish suitability.')


def grazers(d):
    replace(d,'disease, direct collection, poor recruitment, habitat loss, or other herbivore losses can produce low abundance','disease, direct collection, poor recruitment, predation, habitat loss or other mortality can produce low Diadema abundance')
    d['cards'][0]['body']=d['cards'][0]['body'].replace('The corrected event group includes Rhodophyta, Chlorophyta, and Phaeophyta','The event category includes fleshy, non-calcified representatives of red, green and brown algal groups, not every member of those groups')
    if 'Calcified or non-fleshy members do not qualify'not in d['cards'][0]['body']:d['cards'][0]['body']+=' Calcified or non-fleshy members do not qualify merely because they belong to Rhodophyta, Chlorophyta or the brown-algal group.'
    if 'natural seasonal flora such as Sargassum'in d['cards'][0]['body']:pass
    else:d['cards'][0]['body']+=' Distinguish organism recognition from a specified survey protocol: Sargassum is a brown macroalga, but the cited Reef Check fleshy-seaweed indicator category excludes natural seasonal flora such as Sargassum. Do not automatically count it in that category or infer nutrient pollution from its presence.'
    if not d['worked_example']['prompt'].startswith('Both reefs'):d['worked_example']['prompt']='Both reefs are in the same Indo-Pacific ecoregion, within bumphead parrotfish range. '+d['worked_example']['prompt']
    replace(d,'20 percentage points more fleshy algae','14 percentage points more fleshy algae')


def colonies(d):
    replace(d,'Identify the four body plans correctly:','Identify the five taught groups correctly:')
    replace(d,'and mobile gastropod with foot and radula.','mobile gastropod with foot and radula; and Gorgonia sea fans as flexible, fan-shaped colonies of cnidarian polyps, rather than sponges or clam shells.')
    d['worked_example']['steps'][1]='ReefB has(18−7)/18×100=61.1%lower linear coral cover than ReefA. This is a cross-site difference, not a measured change over time. Equal belt areas allow direct count comparisons; otherwise use count/surveyed area.'
    d['worked_example']['steps'][3]='ReefB has more counted sponges and sea fans, but fewer stony-corals, clams and flamingo-tongue snails. The lower snail count cannot be explained by fewer counted sea-fan colonies, because sea fans are more abundant atB. Host species, colony sizes, suitability, collection and other unmeasured factors need investigation.'


def fishes(d):
    for card in d['cards']:
        if 'sweetlips'in card['title'].lower():
            if 'forage mainly at night on benthic invertebrates'not in card['body']:card['body']+=' Many sweetlips forage mainly at night on benthic invertebrates such as crustaceans and mollusks; diets vary among species and life stages.'


def main():
    edit('salinity-oxygen',salinity);edit('monitoring-methods',methods);edit('monitoring-evidence',evidence);edit('reef-health',reef)
    edit('food-webs-nutrients',nutrients);edit('pollution-management',pollution);edit('water-treatment',treatment);edit('reef-grazers',grazers);edit('reef-colonies-clams',colonies)
    edit('reef-fishes',fishes)

if __name__=='__main__':main()
