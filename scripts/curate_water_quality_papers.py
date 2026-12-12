"""Repair saved paper critiques with bounded tasks; no approval or publication."""
import random
from scripts.build_water_quality_course import SOURCES


def written(i,stem,answer,criteria):
    assert len(criteria)==3
    i.update(stem=stem,answer=answer,explanation=answer,rubric_criteria=criteria,accepted=[answer],rubric='One point per requested component; accept scientifically equivalent reasoning. '+' '.join(criteria))
    i['grading_context']['criteria']=criteria


def choice(i,stem,answer,distractors,explanation):
    assert len(distractors)==3
    options=[answer,*distractors];random.Random('water-curation-'+str(i['position'])).shuffle(options)
    i.update(stem=stem,answer=answer,choices=options,correct_index=options.index(answer),explanation=explanation)


def support(i,slugs):
    i['science_sources']=list(dict.fromkeys([*i['science_sources'],*(u for s in slugs for u in SOURCES[s])]))
    i['grading_context']['reference_sources']=i['science_sources']


def curate(items,v):
    by={i['position']:i for i in items}
    # Two original draft strings copied PDF control glyphs. The intended
    # symbols are established independently by the actual plot and food chain.
    if v==1:
        choice(by[9],'An estuarine food web receives new biologically usable nitrogen from atmospheric N₂. Which process supplies this input, rather than recycling or taking up nitrogen already present as nitrate or ammonium?',
            'Nitrogen-fixing microbes convert N₂ into reduced nitrogen that can enter biological molecules.',
            ['Algal uptake of dissolved nitrate creates new nitrogen from atmospheric N₂.','Nitrification converts nitrate directly into atmospheric N₂.','Denitrification increases the available nitrate pool by converting N₂ into nitrate.'],
            'Fixation introduces atmospheric N₂ into biologically usable reduced forms. Assimilation takes up existing available nitrogen; nitrification oxidizes ammonium toward nitrate, while denitrification can return nitrate nitrogen to N₂.')
        by[9]['science_sources'].append('https://openstax.org/books/biology-2e/pages/46-3-biogeochemical-cycles')
        by[26]['science_sources'].append('https://www.fisheries.noaa.gov/species/fluted-giant-clam')
        by[6]['stem']=by[6]['stem'].replace('\x1770.3','±0.3')
        by[8]['stem']=by[8]['stem'].replace('\x1e','→')
    by[52]['tolerance']=0.05
    if v==1:
        choice(by[1],'Surface and bottom samples have different salinities in the synthetic chart. Which inference is justified from these sampled depths alone?',
            'There is vertical salinity stratification, but the unsampled interval could contain a sharp boundary.',
            ['Salinity must be constant at every depth.','The measurements uniquely establish a continuous gradient through all depths.','The same circulation structure must persist in every season.'],
            'Paired depths establish salinity differences at the sampled time; intermediate depths and temporal observations are needed to distinguish complete circulation details.')
        choice(by[2],by[2]['stem'],
            'A river-water pulse can lower nearby surface salinity while denser bottom seawater remains.',
            ['Lower surface salinity requires the entire bottom layer to have left the estuary.','The observations establish that salinity is identical at every depth.','The surface freshening proves that tides and wind no longer affect circulation.'],
            'A fresh-water input can modify a surface sample without displacing bottom seawater everywhere. These sampled values do not measure lateral spreading or a complete circulation field.')
        by[4]['choices']=[x.replace('repeated locations and two depths','multiple locations and two depths')for x in by[4]['choices']]
        by[4]['answer']=by[4]['answer'].replace('repeated locations and two depths','multiple locations and two depths')
        by[56]['stem']+=' Report to the nearest 1 mg/L.';by[56]['tolerance']=0.5
        by[57]['tolerance']=0.05;by[58]['tolerance']=0.05
    else:
        by[58].update(stem='Prepare a synthetic calibration solution:750mL final volume at5.0%NaCl mass/volume from12.5%mass/volume stock and water. Assume additive volumes and useC₁V₁=C₂V₂. Give the stock volume to the nearest1mL. This is final-solution mass/volume, not seawaterg/kg.',answer='300',explanation='V₁=5.0×750/12.5=300mL of stock; make up to750mL final volume under the stipulated additive-volume model.',tolerance=0.5)
    if v==1:
        written(by[5],'A synthetic estuary has volume 1.8×10^7m³. Effective flushing is 1.5×10^6m³/day normally and 6.0×10^5m³/day in drought. Use τ=V/Q. Give (1) normal residence time, (2) drought residence time, and (3) one possible ecological effect of longer residence time.',
            '12 days normally;30 days in drought. Longer residence can allow nutrient/algal accumulation or greater oxygen depletion if production, demand and mixing conditions permit.',
            ['Gives12 days, or a correct setup(1.8×10^7m³)/(1.5×10^6m³/day) despite a later arithmetic error.','Gives30 days, or a correct setup(1.8×10^7m³)/(6.0×10^5m³/day) despite a later arithmetic error.','Names a plausible conditional ecological consequence, such as increased algal growth or oxygen depletion; no unique outcome is required.'])
        written(by[10],'A synthetic incubation starts with6mg nitrate-N and ends with2mg nitrate-N;3mg N is recovered as N₂. Give (1) nitrate-N removed, (2) percent of removed N recovered as N₂, and (3) one plausible fate of the remaining removed N.',
            '4mg nitrate-N removed;75%recovered asN₂. The other1mg N could have entered biomass, ammonium or another unmeasured nitrogen pool; identify a plausible mass-balance destination rather than claiming a uniquely proven pathway.',
            ['Gives4mg Nremoved.','Gives75%of removed Nrecovered asN₂.','Identifies a plausible remaining pool such as biomass or ammonium; a scientifically justified unmeasured nitrogen species is acceptable.'])
        by[10]['assets']=[];by[10]['figures']=[];by[10]['grading_context']['figure_data']={}
        written(by[15],'A watershed receives100mm of rain. Before paving,40mm infiltrates and30mm becomes immediate runoff; after paving,10mm infiltrates and60mm runs off. Other losses are unchanged. Give (1) the change in immediate runoff, (2) one likely groundwater-recharge consequence, and (3) one watershed control that would restore infiltration.',
            'Runoff increases30mm. Lower infiltration can reduce recharge where infiltrating water reaches the aquifer. Permeable surfaces, infiltration basins or appropriately designed rain gardens can increase infiltration.',
            ['Gives an increase of30mm immediate runoff.','Links reduced infiltration to potentially reduced groundwater recharge.','Names a feasible infiltration-restoring watershed control, allowing site/soil/groundwater constraints.'])
        support(by[15],['estuary-pathways']);by[15]['topic']=by[15]['teaching_topic']='water_estuary_pathways'
        written(by[19],'PlanA removes nitrogen and phosphorus at a wastewater plant. PlanB reduces fertilized-lawn runoff and restores a tidal marsh. Give (1) a target load reduced byA, (2) a different source pathway addressed byB, and (3) one local constraint relevant to choosing between them.',
            'A reduces point-source nutrient discharge. B targets diffuse runoff and may retain nutrients or sediment. Cost, land availability, hydraulic conditions or locally measured source contributions constrain the choice.',
            ['Names point-source nitrogen or phosphorus discharge asA’s target.','Identifies diffuse lawn/stormwater runoff asB’s source pathway.','Identifies one relevant local constraint, e.g.cost, land, site hydrology or source contribution.'])
        written(by[20],'A synthetic estuary population starts with120fish. In one month20are born,6immigrate,8die and3emigrate. Give (1) ending abundance, (2) percent change from the starting abundance, and (3) one plausible density-dependent process that could limit further growth.',
            'Ending abundance is120+20+6−8−3=135fish. The increase is15/120×100=12.5%. Competition for limited food or space, or an appropriate density-dependent disease process, could constrain further growth.',
            ['Gives135fish, or a correct births+immigration−deaths−emigration setup despite a later arithmetic error.','Gives12.5%increase, or a valid percentage-change method with clear follow-through from the stated abundance.','Identifies a plausible density-dependent limiting process such as competition for limited food/space or a justified disease mechanism.'])
        support(by[20],['food-webs-nutrients'])
        written(by[36],'Name the reef state for each observation: (1) a normally pigmented colony turns white after symbiont/pigment loss while its polyps remain alive, (2) exposed skeleton after complete tissue loss, and (3) substantial fleshy algal growth over a colony. Give three state labels, not possible external causes.',
            'Bleaching in the living colony; coral mortality/tissue loss in the second; algal overgrowth in the third. Bleaching alone does not establish death.',
            ['Identifies bleaching in the living first colony.','Identifies mortality/tissue loss in the second.','Identifies fleshy algal overgrowth in the third.'])
        written(by[37],'Use the synthetic reef-survey table. Give (1) SiteA parrotfish density per100m², (2) SiteB parrotfish density per100m², and (3) which site has higher density after area normalization.',
            'SiteA:30/600×100=5fish/100m². SiteB:18/300×100=6fish/100m². SiteB has higher normalized density despite fewer counted fish.',
            ['Gives5parrotfish/100m²atA, accepting correct setup despite a later arithmetic error.','Gives6parrotfish/100m²atB, accepting correct setup despite a later arithmetic error.','Correctly compares the normalized densities, identifyingB as higher; follow-through on clearly stated calculated densities may be credited.'])
        written(by[38],'An Indo-Pacific reserve protects triton snails after a crown-of-thorns outbreak. Give (1) the relevant triton–starfish feeding relationship, (2) a predicted coral response if starfish grazing declines, and (3) one comparison that tests whether protection helped.',
            'Giant tritons can prey on crown-of-thorns starfish. Reduced starfish coral consumption may allow greater coral survival or recovery. Compare repeated standardized surveys in protected and comparable unprotected areas, accounting for baseline differences.',
            ['States triton predation on crown-of-thorns starfish.','Predicts a plausible improvement in coral survival/recovery if starfish grazing declines.','Proposes a controlled comparison such as matched protected/unprotected sites surveyed before and after.'])
        written(by[39],'Give (1) a giant clam’s nutrient source besides its photosymbionts, (2) a mobile dispersal stage in many sexually reproducing demosponges, and (3) the feeding structure a flamingo-tongue snail uses to graze gorgonian tissue.',
            'Suspended food particles captured by filter/suspension feeding; a free-swimming larva; a radula.',
            ['Names suspension/filter feeding on suspended food particles for giantclams.','Identifies a mobile/free-swimming larval stage in representative demosponges.','Names the snail’s radula.'])
        written(by[40],'Give (1) the corrected-list ocean region for Nassau grouper, (2) one important adult food resource for bumphead parrotfish, and (3) the name or description of the transparent, ribbon-like larval form of moray eels.',
            'Atlantic/western Atlantic; benthic algae or coral resources; leptocephalus larva, a transparent ribbon-like larval stage.',
            ['Identifies the Atlantic or western Atlantic for Nassau grouper.','Names benthic algae or coral resources as a bumphead parrotfish food.','Identifies leptocephalus or a scientifically equivalent transparent ribbon-like eel-larva description.'])
        support(by[39],['reef-colonies-clams']);support(by[40],['reef-fishes','regional-reef-fishes','reef-grazers'])
        written(by[45],'Deep DO is low in the synthetic profile. To test a nutrient/decomposition explanation, give (1) one measure of organic production or demand, (2) one physical variable to control, and (3) one useful repeat-sampling time or design.',
            'Measure chlorophyll/organic material or BOD/respiration; control depth, tide, temperature or mixing; repeat at matched times across days or sample a full diel cycle.',
            ['Names a relevant biological production or oxygen-demand measure.','Names a relevant physical sampling variable to control or measure.','Proposes a useful repeat-time/sampling design.'])
        written(by[50],'Use the synthetic diel plot. Give (1) the time of maximum displayed DO, (2) the direction photosynthesis shifts dissolved CO₂, and (3) one reason to sample before dawn as well as in daylight.',
            'Maximum DO at16:00. Photosynthesis removes dissolvedCO₂. Pre-dawn sampling can detect the lower oxygen following nighttime net respiration that a daylight sample misses.',
            ['Reads maximumDO at16:00from the plot.','States that photosynthesis removes/lowers dissolvedCO₂.','Explains that pre-dawn sampling can reveal nighttime oxygen depletion/minimum conditions missed in daylight.'])
        written(by[55],'For a repeat storm survey, give (1) one sampling factor to match before/after, (2) a duplicate or repeated-measurement design that assesses precision, and (3) what elevated fecal-coliform results can indicate, including one limit of that inference.',
            'Match tide, depth, location or timing. Independently collect a duplicate under the same conditions or repeat measurements on the same sample to assess variability at the stated stage. Elevated fecal coliform can indicate fecal contamination and associated health risk, but do not identify or prove the presence of a particular pathogen.',
            ['Names a relevant matched sampling factor.','Describes a relevant duplicate or repeated-measurement design for assessing precision.','Explains fecal-contamination indicator significance and that a specific pathogen is not established.'])
        by[55]['science_sources'].append('https://archive.epa.gov/water/archive/web/html/vms511.html')
        written(by[59],'A result is reported as nitrate2.4mgN/L and phosphate0.090mgP/L. Give (1) what mgN/L counts, (2) what mgP/L counts, and (3) one producer response excess available nutrients may promote.',
            'Mass of nitrogen per liter in the measured nitrate; mass of phosphorus per liter in the measured phosphate; increased primary production or algal growth where these nutrients limit growth.',
            ['Identifies nitrogen mass per liter, not full nitrate-ion mass.','Identifies phosphorus mass per liter, not full phosphate-ion mass.','Names nutrient-stimulated producer/algal growth with a suitable availability/limitation qualification.'])
        written(by[60],'A storm station has42NTU turbidity and86mg/L TSS. Give (1) the physical property measured by turbidity, (2) what TSS measures, and (3) why one universal NTU-to-mg/L conversion is unreliable.',
            'Turbidity measures optical scattering/cloudiness; TSS measures filtered suspended-particle mass per volume. Particle size, shape, composition and color change scattering per unit mass, so an empirical calibration is water/particle dependent.',
            ['Identifies optical scattering/cloudiness for turbidity.','Identifies suspended-particle mass per volume forTSS.','Explains that particle properties alter the scattering-to-mass relation.'])
        choice(by[12],'A matched bottle experiment adds the same available nutrient dose to two estuary samples. Only one sample develops a toxin-producing bloom. Which additional difference could explain the result?',
            'The samples differed in producer species or growth conditions.',
            ['Nutrient addition changes all producer species into toxin producers.','The toxin response depends only on the chemical symbol of the added nutrient.','Identical nutrient doses force identical community composition.'],
            'Harmful bloom development depends on the organisms present and environmental conditions, not nutrient dose alone.')
        choice(by[13],'A synthetic pilot reports PFAS removal: filterA90%at10units cost, filterB60%at3units, and filterC10%at1unit. A single-pass target requires at least80%removal. Which tested option meets the target at the lowest tested cost?',
            'A only.',['B only.','C only.','B andC independently.'],
            'OnlyA reaches the stipulated80%target. These are synthetic pilot results, not universal removal rates for a treatment class.')
        choice(by[14],'Which physical process most directly helps concentrate floating debris in subtropical ocean garbage patches?',
            'Convergence of wind-driven surface circulation in subtropical gyres.',
            ['Permanent sinking of all plastic below the abyssal seafloor.','One solid floating island growing outward equally in all directions.','Identical tidal exchange carrying debris from every estuary to its nearest beach.'],
            'Converging surface circulation can accumulate floating debris; concentrations are dispersed and variable, not continuous solid islands.')
        choice(by[16],'A surface-water plant uses coagulation/flocculation, sedimentation, filtration and disinfection. Which sequence matches their usual roles?',
            'Aggregate particles → settle flocs → remove remaining particles → inactivate susceptible microbes.',
            ['Inactivate microbes → dissolve flocs → add suspended solids → remove nitrate by settling.','Remove salts → oxidize allPFAS → create flocs → sterilize with sand alone.','Settle dissolved ions → add microbes → dissolve filters → aggregate pathogens only.'],
            'The stages target different particle and microbial processes; they do not universally remove all dissolved trace chemicals.')
        choice(by[18],'An aerated biological wastewater reactor lowers BOD. Which mechanism directly accounts for this change?',
            'Microorganisms consume biodegradable organic matter under supplied oxygen.',
            ['Suspended organic matter is converted directly into inert sea salt by air bubbles.','Aeration itself guarantees permanent removal of every dissolved nitrogen compound.','Higher water clarity forces all measured oxygen demand to zero.'],
            'Biological oxidation reduces biodegradable oxygen-demanding material; nutrient and trace-contaminant removal require separate consideration.')
        choice(by[44],'At fixed temperature, salinity and pressure, the stated DO saturation concentration is8.0mg/L and the measured concentration is6.0mg/L. What is percent saturation?',
            '75%.',['133%.','2%.','48%.'],
            'Percent saturation=measured/saturation×100=6/8×100=75%.')
        choice(by[47],'Use [H⁺]ratio=10^(pH_initial−pH_final). If pH falls from8.1to7.8, by approximately what factor does [H⁺]increase?',
            '2.0.',['0.5.','0.3.','10.0.'],
            '10^0.3≈2.0. A0.3unit decrease is not a0.3foldchange in hydrogen-ion concentration.')
        choice(by[49],'For this exercise, Ω=([Ca²⁺]activity×[CO₃²⁻]activity)/Ksp. Calcium activity andKsp stay fixed while carbonate activity halves. InitialΩ=1.6. What is the newΩ?',
            '0.8.',['3.2.','1.6.','0.625.'],
            'The numerator halves at fixed calcium activity andKsp, givingΩ=0.8. This calculation states the fixed conditions; pH alone is not used to determineΩ.')
        choice(by[53],'In an unseeded synthetic BOD₅test, an undiluted sample starts at8.0mgO₂/L and ends at4.0mgO₂/L after the stipulated5day incubation. The blank has negligible depletion and the test is valid. What BOD₅is indicated?',
            '4.0mgO₂/L.',['8.0mgO₂/L.','12.0mgO₂/L.','0.5mgO₂/L.'],
            'For a valid undiluted unseeded test with negligible blank depletion, BOD₅is the initial minus finalDO:4.0mgO₂/L.')
    else:
        choice(by[16],by[16]['stem'],
            'The sample has low measured biodegradable oxygen demand, while nitrate and phosphate may still need further control.',
            ['LowBOD establishes that every nitrogen and phosphorus compound has been removed.','LowBOD independently establishes pathogen-free potable water.','Clear water establishes complete removal of dissolved trace contaminants.'],
            'LowBOD characterizes oxygen demand under the assay conditions. It does not identify which treatment caused that result or establish nutrient removal or potable quality.')
        choice(by[6],by[6]['stem'],
            'Only the combined addition gives a clear growth response beyond the stated uncertainty.',
            ['Nitrogen alone is established as limiting despite its overlap with control.','Phosphorus alone is established as limiting because its mean exceeds control.','No nutrient response occurs because both single additions overlap control.'],
            'Control0.7–1.3,+N0.9–1.5and+P0.8–1.4overlap. Combined3.1–3.7does not overlap control, supporting a combined response without resolving independent nutrient effects.')
        choice(by[1],'The synthetic chart gives surface and bottom salinities at one tidal stage. Which statement follows directly from the sampled values?',
            'Bottom water is saltier than surface water at each sampled station.',
            ['The entire water column is vertically uniform at every station.','A sharp boundary was measured continuously between surface and bottom.','The same vertical structure persisted unchanged throughout the year.'],
            'The paired values establish vertical salinity differences at the sampled times and depths. Intermediate depths and repeated measurements are needed to distinguish circulation details and persistence.')
        choice(by[2],'Rain infiltrates a watershed and later reaches a river through groundwater. A downstream drinking-water plant must remove suspended particles before disinfection. Which paired description is correct?',
            'The delayed water path is groundwater discharge; coagulation/flocculation and settling can remove particles before disinfection.',
            ['The delayed path is evaporation; disinfection alone physically settles all particles.','The delayed path is transpiration; adding nutrients removes suspended solids.','The delayed path is precipitation; biological wastewater oxidation is identical to drinking-water disinfection.'],
            'Infiltrated water can recharge groundwater and later discharge to a stream. Conventional particle-removal stages precede disinfection in the stated treatment train.')
        support(by[2],['water-treatment','estuary-pathways'])
        by[3]['stem']='A simplified synthetic flushing model stipulates τ=V/Q. Volume is3.6×10^7m³; effectiveQis1.8×10^6m³/day normally and6.0×10^5m³/day in drought. Which normal/drought residence-time pair follows from this given model?'
        by[19]['stem']='A wastewater sample has elevated BOD, nitrate/phosphate and fecal-indicator bacteria. Give one treatment or management response for each: (1) biodegradable oxygen demand, (2) nutrient discharge, and (3) microbial contamination risk. Name its target.'
        by[19]['rubric_criteria'][2]='Identifies an appropriate disinfection or microbial-risk management response and links it to reduced microbial contamination risk; no unrequested pathogen-specific disclaimer is required.'
        by[19]['rubric_criteria'][0]='Identifies secondary biological treatment, activated sludge, aerated microbial treatment or another justified process that reduces biodegradable matter/BOD; bare oxygenation without a biological or removal mechanism is insufficient.'
        written(by[5],'A simplified synthetic estuary model uses τ=V/Q. Volume is 2.4×10^7m³ and drought flushing is 8.0×10^5m³/day. Give (1) drought residence time, (2) one possible nutrient-related consequence, and (3) one useful repeated sampling comparison.',
            'Residence time is30 days. Longer retention may allow algal accumulation or nutrient processing, conditional on other conditions. Repeated matched depth/tide samples or a before/during/after-drought design can track the proposed change.',
            ['Calculates30 days using the stipulated model.','Identifies a plausible conditional nutrient-related effect of longer retention.','Proposes a suitable repeated temporal or spatial sampling comparison.'])
        written(by[20],'In a synthetic planning exercise, treatment optionA removes60%of8kgN/day at100cost units/day. Watershed optionB removes30%of20kgN/day at150cost units/day. Give (1) A’s daily N reduction, (2) B’s daily N reduction, and (3) which removes more N per cost unit.',
            'A removes4.8kgN/day;B removes6.0kgN/day. A is more cost-effective:0.048kgN/unit versus0.040kgN/unit forB. These are stipulated planning numbers, not universal treatment efficiencies.',
            ['Calculates4.8kgN/day removed byA.','Calculates6.0kgN/day removed byB.','IdentifiesA as higher N removal per cost unit, with a valid comparison.'])
        choice(by[44],'Two sealed synthetic bottles start at6.0mgO₂/L and stay at the same temperature for2hours. The clear bottle ends at8.0mg/L; the dark bottle at5.0mg/L. Assume equal respiration, no gas exchange, and gross production=net clear-bottle gain+respiration loss. What is the gross production rate?',
            '1.5mgO₂/L/hour.',['0.5mgO₂/L/hour.','1.0mgO₂/L/hour.','3.0mgO₂/L/hour.'],
            'Net clear gain=2mg/L and dark-bottle respiration loss=1mg/L. Gross production is3mg/L in2hours, or1.5mg/L/hour, under the stated assumptions.')
        choice(by[47],'Synthetic samplesX andY have pH7.6and8.6. Using pH=−log₁₀a(H⁺), which hydrogen-ion activity ratio a(H⁺)X/a(H⁺)Y follows?',
            '10.',['0.1.','1.0.','1.13.'],
            'A one-unit lowerpH corresponds to tenfold higher hydrogen-ion activity. This does not independently determine aragonite saturation.')
        choice(by[48],'Equal volumes of samplesA andB both start atpH8.1. Equal small acid additions lowerA to7.9andB to7.0, with otherwise matched conditions. Which sample resisted this acid addition more strongly?',
            'A, because the same acid addition produced a smaller pH change.',
            ['B, because a larger pH change indicates stronger buffering.','Both, because their initialpH alone fixes their buffering response.','Neither, because buffering cannot affectpH.'],
            'The paired response supports greater resistance to the stipulated acid addition inA. InitialpH alone would not establish equal buffering.')
        choice(by[49],'For a synthetic carbonate model, Ω=ion activity product/Ksp. Ksp stays fixed and the activity product increases25%from a state withΩ=1.2. What is the newΩ?',
            '1.5.',['0.9.','1.2.','4.8.'],
            'At fixedKsp,Ωincreases by the same factor:1.2×1.25=1.5. The model supplies the fixed conditions explicitly.')
        by[51].update(stem='A hypothetical nitrate colorimeter has blank signal0.00 and signal4.00for a1.00mgN/L standard. Assume linear response between them. An unknown gives signal3.00. Report nitrate-N to0.01mgN/L.',answer='0.75',explanation='Linear blank-corrected interpolation gives3.00/4.00×1.00=0.75mgN/L.',tolerance=0.005,assets=[],figures=[],accepted=[])
        by[51]['grading_context']['figure_data']={};support(by[51],['monitoring-methods'])
        choice(by[53],'A proposed road would fill a tidal marsh used by juvenile fish. Which identifies an important estuary function and a defensible way to evaluate this proposal?',
            'The marsh can provide nursery habitat; compare standardized juvenile abundance and habitat use with matched unfilled marshes before and after construction.',
            ['All juvenile fish require fresh water, so tidal marsh habitat cannot matter.','A high fish count on one visit proves that filling the marsh will improve recruitment.','Estuaries prevent every coastal flood, so no local observations are needed.'],
            'Estuarine habitats can shelter and feed juvenile fish. Matched repeated comparisons test the local nursery function; they do not imply that every species or estuary responds identically.')
        by[53]['assets']=[];by[53]['figures']=[];by[53]['grading_context']['figure_data']={};support(by[53],['estuary-pathways'])
        written(by[50],'Two synthetic shell incubations have equal water volumes, temperature, salinity and light. TankA hasΩ1.4and gains2.4mg dry shell mass in2hours; tankB hasΩ2.8and gains1.6mg in2hours. Different clam species are used. Give (1) A’s mass-gain rate, (2) B’s rate, and (3) one biological control needed before assigning the rate difference only toΩ.',
            'A gains1.2mg/hour andB gains0.8mg/hour. Use the same species with comparable initial size and health, or an appropriately replicated balanced species design, before attributing the difference solely to saturation state. These are synthetic dry-shell mass gains, not a universal calcification law.',
            ['CalculatesA’s dry-shell mass gain as1.2mg/hour.','CalculatesB’s dry-shell mass gain as0.8mg/hour.','Identifies a relevant biological control such as matched species, size or health, or a balanced replicated species design.'])
        by[50]['assets']=[];by[50]['figures']=[];by[50]['grading_context']['figure_data']={};support(by[50],['reef-colonies-clams'])
        written(by[39],'Give (1) a dispersive early stage of a spiny lobster, (2) what a giant-clam larva must do to become a benthic juvenile, and (3) one consequence of larval dispersal for a reef reserve’s management.',
            'Spiny lobsters have a planktonic phyllosoma larval phase. Clam larvae settle and metamorphose to benthic juveniles. Larval exchange can connect reserves with outside source or receiving reefs, so local recruitment is influenced by connectivity as well as local adults.',
            ['Identifies a planktonic larval phase, accepting phyllosoma or an accurate common description.','Identifies settlement and transition/metamorphosis to a benthic juvenile.','Explains a relevant connectivity or recruitment consequence of larval dispersal across reserve boundaries.'])
        support(by[39],['reef-invertebrates','reef-colonies-clams'])
        by[39]['science_sources'].append('https://www.fisheries.noaa.gov/s3//2024-07/StatusReview-GiantClams-508.pdf')
        for p in[2,44,47,48,49]:
            by[p]['assets']=[];by[p]['figures']=[];by[p]['grading_context']['figure_data']={}
        written(by[40],'For the three named fishes, give (1) one typical juvenile nursery habitat of Nassau grouper, (2) one important adult prey category for barramundi cod/humpback grouper, and (3) one external feature of humphead wrasse that could be recorded in non-contact photographs.',
            'Nassau juveniles use suitable shallow seagrass, mangrove or nearshore nursery habitats. Humpback grouper eat fishes or crustaceans. Humphead wrasse have thick fleshy lips; large adults may also have a pronounced forehead hump. These features need context and do not alone prove a unique identity.',
            ['Names a supported shallow Nassau juvenile nursery habitat.','Names fishes or crustaceans as humpback grouper prey.','Names a supported external humphead-wrasse feature, such as thick fleshy lips or a pronounced forehead hump in a large adult.'])
        support(by[39],['reef-colonies-clams']);support(by[40],['regional-reef-fishes','reef-grazers'])
        by[8]['science_sources'].append('https://openstax.org/books/biology-2e/pages/46-3-biogeochemical-cycles')
        by[11]['stem']=by[11]['stem'].replace('nitrogen load','nitrogen loading rate')
        for field in ['answer','explanation']:
            by[11][field]=by[11][field].replace('nitrogen load','nitrogen loading rate').replace('Load equals','Loading rate equals').replace('distributed erosion and nutrient controls','distributed stormwater and nutrient controls')
        by[11]['choices']=[s.replace('nitrogen load','nitrogen loading rate').replace('distributed erosion and nutrient controls','distributed stormwater and nutrient controls')for s in by[11]['choices']]
        by[33]['science_sources'].append('https://fishesofaustralia.net.au/home/species/4661')
        by[35]['science_sources'].append('https://home.nps.gov/viis/learn/kidsyouth/flamingo_tongue_snail.htm')
        by[37]['rubric_criteria']=[c+' A correct calculation setup with appropriate normalization earns this component point despite a later arithmetic error.' if n<2 else c for n,c in enumerate(by[37]['rubric_criteria'])]
        by[45]['rubric_criteria'][1]='Gives one scientifically defensible conditional interpretation of the observed DO decline with depth, such as restricted oxygen transport or oxygen consumption; does not need to name both processes or recite a disclaimer, but must not claim a uniquely proven cause or universal fatal threshold. Other explanations must correctly address the supplied conditions; colder deep water alone would increase rather than decrease oxygen solubility.'
    # Layout cleanup only: known editorial literals, never regex-alter numbers.
    replacements={'volume2.4':'volume 2.4','flushing is1.2':'flushing is 1.2','and4.0':'and 4.0','20days':'20 days','60days':'60 days','6mg':'6 mg','2mg':'2 mg','3mg':'3 mg','4mg':'4 mg','1mg':'1 mg','75%recovered':'75% recovered','asN₂':'as N₂','100mm':'100 mm','40mm':'40 mm','30mm':'30 mm','10mm':'10 mm','60mm':'60 mm','PlanA':'Plan A','PlanB':'Plan B','SiteA':'Site A','SiteB':'Site B','per100m²':'per 100 m²','5fish':'5 fish','6fish':'6 fish','at16:00':'at 16:00','dissolvedCO₂':'dissolved CO₂','nitrate2.4':'nitrate 2.4','phosphate0.090':'phosphate 0.090','42NTU':'42 NTU','86mg/L':'86 mg/L'}
    from scripts.water_quality_copy_format import readable
    for i in items:
        if i['kind'].startswith('ecology-estuary'):support(i,['estuary-pathways'])
        if i['kind'].startswith('ecology-treatment'):support(i,['water-treatment'])
        if i['kind'].startswith('monitoring-methods'):support(i,['monitoring-methods'])
        if(v==1 and i['position']==55)or(v==2 and i['position']==54):i['science_sources'].append('https://pubs.usgs.gov/wri/wri004261/htdocs/quality_assurance.htm')
        if v==2 and i['position']==48:i['science_sources'].append('https://oceanacidification.noaa.gov/What-is-ocean-acidification/')
        if v==2 and i['position']==28:i['stem']='Identify the dense bright-green growth in the upper middle of the photograph, immediately above the reddish branching foreground. Use the provided identification vocabulary.'
        # Retain original authoring plans in the raw draft history. Final
        # coaching/coverage metadata must describe the edited item, not the
        # earlier task that occupied this position.
        edits={1:{15:['Watershed infiltration, runoff and recharge'],19:['Point-source versus diffuse nutrient management'],20:['Population change, demography and density-dependent limitation'],53:['BOD₅ calculation and instantaneous DO distinction'],55:['Matched sampling, precision and fecal-contamination indicator interpretation']},
               2:{2:['Groundwater pathways and drinking-water particle removal'],19:['BOD, nutrient and microbial treatment targets'],20:['Nutrient-load reduction and cost-effectiveness'],44:['Light/dark oxygen balance and production rate'],47:['pH and hydrogen-ion activity ratio'],48:['Buffering response to equal acid additions'],49:['Aragonite saturation and ion activity product'],50:['Shell mass-gain rates and biological confounding'],51:['Blank-corrected linear colorimeter calibration'],58:['Final-volume mass/volume NaCl stock dilution']}}
        if i['position']in edits[v]:i['coverage']=edits[v][i['position']]
        if v==2 and i['position']==53:i['coverage']=['Estuarine nursery habitat and local impact evaluation']
        destinations={1:{19:'water_pollution_management',20:'water_food_webs_nutrients',53:'water_monitoring_methods'},2:{19:'water_water_treatment',20:'water_pollution_management',51:'water_monitoring_methods',53:'water_estuary_pathways'}}
        if i['position']in destinations[v]:i['topic']=i['teaching_topic']=destinations[v][i['position']]
        i.pop('author_teaching_topic',None)
        i['coverage']=i.get('coverage',i['spec']['coverage'])
        i['spec']['coverage']=i['coverage']
        i['spec']['cluster_focus']='Final curated task: '+', '.join(i['coverage'])+'. The served stem, assets and rubric define this item; the earlier authoring plan is retained separately.'
        for key in ['stem','answer','explanation','rubric']:
            for a,b in replacements.items():i[key]=i[key].replace(a,b)
            i[key]=readable(i[key])
        for key in ['choices','rubric_criteria','accepted']:
            i[key]=[readable(replace_all(x,replacements))for x in i.get(key,[])]
        if i['question_type']=='short_answer':i['rubric_criteria']=[x if x.lower().startswith('1 point:')else'1 point: '+x for x in i['rubric_criteria']]
        if i['question_type']=='single_choice':assert i['choices'][i['correct_index']]==i['answer']
        if i['question_type']=='short_answer':i['rubric']='One point per requested component; accept scientifically equivalent reasoning. '+' '.join(i['rubric_criteria'])
        i['key_value']=i['answer'];i['grading_context']['criteria']=i['rubric_criteria']
        i['science_sources']=list(dict.fromkeys(i['science_sources']));i['grading_context']['reference_sources']=i['science_sources']
    return items


def replace_all(text,replacements):
    for a,b in replacements.items():text=text.replace(a,b)
    return text
