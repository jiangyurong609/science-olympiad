"""Curate a compact, explicit 2027 freshwater path from the audited live course."""
import copy,hashlib,json
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
FOLDER=ROOT/'data/review/dp-condensed-2026-11-29'
OUT=ROOT/'output/dp-condensed-2026-11-29'
REVISION='dp-condensed-2026-11-29'

# slug, source suffixes, title, concise mechanisms and limits, new written transfer task,
# four independently assessable requirements, worked example (prompt, steps).
SPECS=[
('budget',['hydrologic-cycle-fluxes','reservoirs-residence-time-budgets'],'Trace water and balance a reservoir',[
('Paths and the critical zone','Precipitation, condensation, evaporation and transpiration move water among atmosphere, organisms, soil, rock and surface reservoirs. The critical zone spans the interacting vegetation–soil–rock–water environment. Infiltration enters soil; recharge reaches saturated groundwater. Infiltration can feed evapotranspiration without becoming recharge.'),
('Choose the boundary','Over one stated interval, storage change equals all inflows minus all outflows. For a basin use ΔS = P − ET − Q only when omitted groundwater transfers are negligible or explicitly included. Match volume, depth, area and time units before subtracting.'),
('Storage and time','Reservoirs store water; fluxes transfer it. At steady storage with representative throughput, V/Q estimates a mean residence timescale. It is not the age of every molecule. A budget residual can include unmeasured exchange and measurement error; it does not uniquely measure recharge.')],
'A 4 km² basin receives 800 mm of precipitation and loses 500 mm to ET and 250 mm as outlet flow in a year. Assume no other boundary transfers. Calculate storage change in mm and m³; explain why this is not a direct recharge measurement.',
['State ΔS = P − ET − Q and obtain +50 mm.','Convert 4 km² to 4,000,000 m² and 50 mm to 0.050 m: +200,000 m³.','Interpret the positive sign as net storage gain over the year.','Storage may change in soil, groundwater or other reservoirs; recharge is a transfer, not the residual alone.'],
('A steady lake stores 24 million m³ and has total outflow 6 million m³/year. Separately, a basin has P = 900, ET = 520 and Q = 340 mm/year. What do the two calculations tell you?', ['Lake timescale V/Q = 24/6 = 4 years, assuming representative steady throughput.','Basin ΔS = 900 − 520 − 340 = +40 mm/year if other transfers are negligible.','These are different quantities: a residence timescale and a net storage change. Neither alone gives a unique recharge flux.'])),
('climate',['precipitation-climatic-controls','arid-semiarid-humid-landscapes'],'Explain where fresh water is available',[
('Air and relief','Air lifted over a mountain expands and cools, favoring condensation when saturation is reached. Descending leeward air warms and relative humidity can fall. A rain shadow is a tendency, not proof that every leeward site is dry.'),
('Season and geography','Precipitation intensity relative to infiltration capacity, antecedent saturation and seasonal ET control runoff. Snow stores precipitation until melting. Continentality changes seasonal temperature range; elevation affects temperature and snow. Lake-effect precipitation needs cold air, open warmer water and a suitable wind fetch.'),
('Read the landscape','Perennial streams flow year-round in ordinary conditions; intermittent streams flow seasonally; ephemeral streams respond briefly to precipitation. Arid closed basins can contain playas and evaporites as evaporation concentrates dissolved salts. Alluvial fans form where channelized flow spreads and loses transport capacity; annual rainfall alone does not establish a basin budget.')],
'Two basins receive 600 mm/year. A receives intense winter storms over saturated soil; B receives gentle summer rain during active plant growth. Explain why annual streamflow need not match, and give two measurements that would test your explanation.',
['Equal annual P does not require equal ET or storage change.','Intensity and antecedent wetness can change rapid runoff versus infiltration.','Warm-season vegetation can increase ET; do not assert an exact runoff without data.','Measure outlet discharge and ET/storage or soil-moisture/precipitation timing over the same interval.'],
('A closed-basin stream flows only for hours after storms and ends at a flat where salts accumulate. What is supported?', ['Brief storm response supports ephemeral flow, not a perennial stream.','A closed drainage boundary and evaporation can concentrate dissolved solutes and form evaporites on a playa.','Use water inputs, evaporation and groundwater exchange to test the balance; the landform does not supply a numerical rainfall total.'])),
('networks',['watersheds-divides-basins','stream-order-networks','drainage-patterns-density'],'Read a basin and its stream network',[
('Boundary and measurements','A surface watershed drains to a chosen outlet; divides follow topographic highs. Basin relief is maximum minus minimum elevation. Drainage density is total mapped channel length/basin area, so channel definition and map resolution matter. A surface divide need not match groundwater flow boundaries.'),
('Strahler order','Assign order 1 to headwaters. Equal orders merge to the next order; unequal orders retain the higher. Count topology, not the number of tributaries alone. Stream order is not measured discharge. A bifurcation ratio compares counts of adjacent stream orders.'),
('Pattern and structure','Dendritic networks often develop on relatively uniform substrates; trellis suggests structural or resistance contrasts; rectangular networks can follow joints; radial streams flow from a high center and centripetal streams toward a basin. Patterns support hypotheses to check against geology; they do not prove a unique rock type.')],
'Basin A has 84 km of mapped streams in 28 km². Basin B has 60 km in 30 km² at the same mapping resolution. Calculate and compare drainage density. Explain why these numbers alone do not determine peak discharge or rock type.',
['A: 84/28 = 3 km/km²; B: 60/30 = 2 km/km².','A has the higher mapped channel length per basin area.','Runoff timing also depends on rain, storage, cover, geometry and routing.','Density does not uniquely identify substrate; mapping and independent geology are needed.'],
('Two order-2 channels merge, then an order-1 tributary joins. What is the downstream Strahler order?', ['The equal order-2 merger creates order 3.','Adding order 1 leaves order 3 unchanged.','The outlet order describes network branching; it does not specify a discharge in m³/s.'])),
('gauging',['discharge-velocity-regimes','stream-gauging-rating-curves'],'Measure discharge and use a rating curve',[
('Area and velocity','Discharge is water volume per time: Q = Av for representative section-mean velocity. For unequal panels sum Ai vi; multiplying total area by an unweighted average velocity can be wrong. Convert units first.'),
('Stage is not flow','Stage is water-surface height relative to a local datum; discharge is m³/s. A rating curve relates them at a specific site and control. Scour, deposition, vegetation, backwater and hysteresis can shift that relation; check direct measurements before extrapolating.'),
('Select the observation','Current meters or ADCP measurements sample velocity and cross-section geometry. A gauge records stage through time. Observation wells measure groundwater head; tracers reveal connections and arrival distributions; remote sensing adds spatial coverage but needs validation and cannot replace every local measurement.')],
'A cross-section has panels of area 3, 4 and 2 m² with representative velocities 0.4, 0.7 and 0.5 m/s. Calculate discharge. After a flood scours the bed, explain why an unchanged stage may not imply the same discharge.',
['Compute panel flows: 1.2, 2.8 and 1.0 m³/s.','Sum to Q = 5.0 m³/s with volume/time units.','Scour changes geometry or hydraulic control, which can shift the rating.','Recheck paired stage–discharge measurements; do not assume the old curve remains valid.'],
('A 6 m² section has mean velocity 0.8 m/s. What does a nearby stage of 1.5 m add?', ['Q = 6 × 0.8 = 4.8 m³/s.','Stage 1.5 m is a height, not discharge or necessarily water depth.','It predicts discharge only through a valid site-specific rating relation; it cannot be added to Q.'])),
('channel-flow',['open-channel-flow'],'Set up an open-channel calculation',[
('Geometry','Hydraulic radius R = A/Pw, with wetted perimeter Pw excluding the free surface. For a rectangular channel of width b and depth y, A = by and Pw = b + 2y. R is not generally the water depth.'),
('Manning in SI','For suitable steady approximately uniform flow, Q = (1/n) A R^(2/3) S^(1/2). Use consistent SI units, appropriate roughness n and energy slope S; bed slope approximates energy slope only under suitable conditions. Rougher surfaces reduce flow for otherwise equal A, R and S.'),
('Continuity and limits','Over a steady reach with no net lateral inflow or storage change, upstream and downstream Q match while area and velocity can differ. A formula does not remove its assumptions: backwater, rapidly varied flow and uncertain roughness limit simple predictions.')],
'A rectangular channel is 5 m wide and 1 m deep. Find A, wetted perimeter and R. At steady Q = 10 m³/s, find mean velocity. State when equating bed and energy slope could be unreliable.',
['A = 5 m²; wetted perimeter = 5 + 2 = 7 m.','R = 5/7 ≈ 0.714 m, not 1 m.','v = Q/A = 10/5 = 2 m/s.','Backwater or rapidly varied flow violates the simple uniform-flow slope approximation.'],
('Two channels have identical A, R and energy slope. Their Manning n values are 0.030 and 0.045. Compare Q.', ['At fixed geometry and slope, Q is proportional to 1/n.','Q(0.030)/Q(0.045) = 0.045/0.030 = 1.5.','This comparison holds only for the stated same geometry and suitable Manning-flow conditions.'])),
('floods',['hydrographs-stormflow','floods-recurrence-intervals'],'Read hydrographs and interpret flood risk',[
('Timing and volume','A hydrograph plots discharge against time; a hyetograph plots precipitation against time. State the lag-time definition, often rainfall peak to discharge peak. Stormflow is flow above a stated baseflow separation. Volume is the area under discharge–time, with time converted to seconds.'),
('Chance, not a schedule','An annual exceedance probability p corresponds to return period T = 1/p under the stated model. A 100-year flood has 1% annual exceedance probability; another can occur next year. For independent years and constant p, chance of at least one exceedance in N years is 1 − (1 − p)^N.'),
('Rank and uncertainty','For a classroom ranked annual-peak record, Weibull T = (n+1)/m uses rank m with the largest first. It is an estimate, not a forecast or a guarantee. Changing land use, climate, record length and statistical uncertainty matter; a rainfall return period need not equal the resulting flood return period.')],
'A triangular stormflow pulse above constant baseflow lasts 3 h and peaks at 80 m³/s. Calculate its volume. A separate flood threshold has 5% annual exceedance probability; calculate the 10-year chance under independent, constant-probability years.',
['Convert duration to 10,800 s.','Volume = 0.5 × 10,800 × 80 = 432,000 m³.','Risk = 1 − 0.95^10 ≈ 0.401, about 40.1%.','State triangle/baseflow assumptions and independence/stationarity for the probability.'],
('In a 19-year annual-maximum record, a flood ranks second largest. What is the classroom recurrence estimate?', ['T = (19+1)/2 = 10 years; p ≈ 0.10.','The rank uses one annual peak per year, not every individual storm.','It does not mean another exceedance must wait ten years; small records also carry substantial uncertainty.'])),
('sediment',['sediment-properties','sediment-transport'],'Explain sediment transport from grain evidence',[
('Size, shape, sorting','Wentworth limits in mm: clay <1/256; silt 1/256–<1/16; sand 1/16–<2; granule 2–<4; pebble 4–<64; cobble 64–<256; boulder ≥256. Phi = −log2(d in mm). Roundness describes edge smoothing; sphericity describes overall shape; sorting describes spread in grain sizes.'),
('Transport modes','Bed load rolls, slides or hops near the bed; suspended load is supported in the water column; dissolved load is in solution. Competence is the largest size transportable; capacity is the quantity transportable under stated conditions. Muddy water does not alone establish high competence.'),
('Thresholds differ','Cohesive fine beds can resist entrainment, while dispersed clay settles slowly and remains suspended. Flow stress, grain size, cohesion and sediment availability all matter. A threshold diagram must distinguish erosion, transport and deposition; small does not always mean easiest to erode.')],
'A river transports fine suspended clay while gravel remains on its bed. Explain why this does not contradict the erosion resistance of a cohesive clay bank. Classify a separate 3 mm grain, then state what extra evidence is needed to infer transport conditions.',
['Bank erosion must overcome cohesion; suspension after dispersion is a different process.','Low settling velocity can keep fine clay suspended.','A 3 mm grain is a granule in the gravel fraction.','Need flow stress/velocity, supply, substrate and threshold context; turbidity alone is insufficient.'],
('A sample contains 12 g dissolved solutes, 36 g suspended grains and 12 g moving along the bed over one interval. What fraction of transported mass is suspended?', ['Total transported mass = 12 + 36 + 12 = 60 g.','Suspended fraction = 36/60 = 0.60, or 60%.','This partition measures mass in transport modes; it does not alone determine the largest grain the flow can move.'])),
('rivers',['channel-planform-bedforms','longitudinal-profile-base-level','erosional-features-processes','channel-floodplain-landforms'],'Connect channel form, landforms and adjustment',[
('Pattern and bedforms','Meandering channels have bends; braided rivers have multiple shifting threads around bars; anastomosing channels divide around relatively stable vegetated islands. Straight reaches exist. Sinuosity is channel length/valley length using the same endpoints. Ripples, dunes and antidunes reflect grain and hydraulic conditions; velocity alone is not a universal classifier.'),
('Landforms and mechanisms','Outer-bank erosion and inner-bank deposition produce cut banks and point bars. Cutoff can leave an oxbow; overbank deposition builds floodplains and natural levees. Deltas form as flow enters standing water; fans where flow spreads from a confined outlet. Incised former floodplains can form terraces.'),
('Profile and adjustment','Gradient is elevation drop/along-channel distance. Base-level fall can promote incision and upstream knickpoint migration where erodible material and stream power permit. Abrasion, hydraulic action, downcutting and stream capture alter valleys. A graded stream balances supply and transport dynamically; local erosion and deposition continue. Dams can induce downstream degradation when sediment-starved releases remain competent.')],
'A reach is 7.2 km long within a 4.8 km valley segment. After a cutoff its channel length becomes 5.4 km between the same endpoints. Calculate both sinuosities; explain one likely local erosion/deposition change and one reason a dam upstream need not cause incision everywhere.',
['Before: 7.2/4.8 = 1.50; after: 5.4/4.8 = 1.125.','Use the same endpoints; shortening can increase local gradient for the same drop.','Explain cut-bank erosion, point-bar deposition or cutoff abandonment with location and process.','Incision depends on release competence, substrate, sediment replenishment and time; the dam alone does not guarantee it.'],
('A river drops 24 m over 6 km, then 9 m over 1 km. Which reach has the larger gradient?', ['Convert lengths: 24/6000 = 0.004; 9/1000 = 0.009.','The second reach is steeper despite its smaller total elevation drop.','A steep reach is evidence to investigate; it does not alone prove a migrating waterfall or the cause of a knickpoint.'])),
('aquifers',['zones-water-table-aquifers','porosity-permeability'],'Distinguish groundwater storage from flow',[
('Zones and surfaces','The unsaturated zone contains air and water in pores; the saturated zone has water-filled pore space. The water table is the unconfined saturated-zone pressure surface. Capillary rise can maintain saturation above it at negative pressure; smaller connected pores favor a higher capillary rise.'),
('Aquifer types','Unconfined aquifers have a water table; confined aquifers are bounded by low-permeability layers and water in a suitable well rises to potentiometric head. Artesian does not automatically mean flowing: the head must exceed land elevation. Perched saturated water can occur above a local low-permeability lens.'),
('Properties','Porosity is void volume/total volume; permeability describes transmission through connected pores. Hydraulic conductivity also depends on fluid properties. Clay can have high porosity but low conductivity. Effective porosity represents connected transport space; specific yield is the fraction released by gravity drainage, not all pore water.')],
'A 500 cm³ sample contains 150 cm³ of pore space but releases only 60 cm³ by gravity drainage. Calculate porosity and specific yield. Explain why a high-porosity clay may supply a well poorly.',
['Porosity = 150/500 = 0.30 or 30%.','Specific yield = 60/500 = 0.12 or 12%.','Gravity drainage does not empty all pores; retained water makes the values differ.','Very small or poorly transmitting pathways can produce low conductivity despite abundant pore space.'],
('Ground is 120 m above datum, the top of a confined aquifer is at 90 m and tightly cased well water rises to 116 m. Is it flowing artesian?', ['The potentiometric level is above the aquifer top, consistent with confined artesian conditions.','It is below land elevation (116 < 120 m), so the well does not flow at the surface without pumping.','Pressure/head and ground elevation must be distinguished; confinement alone does not establish a flowing well.'])),
('head',['hydraulic-head-darcy','water-table-maps-monitoring'],'Use head maps and Darcy’s law carefully',[
('Head, not ground height','Hydraulic head combines elevation and pressure head relative to one datum. In a suitable well it is water-level elevation. Groundwater moves toward decreasing head under the applicable flow model; surface slope or equal pressure readings alone do not establish the head gradient.'),
('Flux, discharge, speed','For one-dimensional saturated porous flow, gradient magnitude i = Δh/L, Darcy flux q = Ki, discharge Q = KiA and average pore velocity v = q/ne using effective porosity. Signed q = −K dh/dl. Match distance and time units; q, Q and v are different quantities.'),
('Maps and limits','Two wells constrain a directional head difference, not a unique full two-dimensional gradient. Three noncollinear observations can fit a planar head surface if that assumption is reasonable. In a homogeneous isotropic aquifer flow is perpendicular to head contours toward lower head; anisotropy can change the direction. Karst conduits need other models.')],
'Along a known one-dimensional flow path, heads are 74 and 68 m at wells 300 m apart. K = 9 m/day, area = 200 m² and effective porosity = 0.30. Calculate i, q, Q and pore velocity. Explain what would remain unknown if only two wells on a general map were supplied.',
['i = 6/300 = 0.020, dimensionless, toward the lower head.','q = 9 × 0.020 = 0.18 m/day; Q = 0.18 × 200 = 36 m³/day.','v = 0.18/0.30 = 0.60 m/day for the stated porous-flow model.','Two general map wells give only a directional component; a unique full head-gradient vector needs more spatial information/assumptions.'],
('Two connected wells lie 100 m apart along flow. Ground elevation/depth to water are 80/6 m at A and 86/16 m at B. What are heads and gradient?', ['Head A = 80 − 6 = 74 m; B = 86 − 16 = 70 m above the same datum.','Head drops A to B even though B has the higher land surface.','i = (74 − 70)/100 = 0.04; this is a flow-path gradient under the stated alignment, not an unconstrained map-vector solution.'])),
('exchange',['recharge-discharge-surface-interaction'],'Predict groundwater–stream and pumping effects',[
('Gaining and losing','Compare stream stage with adjacent connected groundwater head. Higher groundwater head can feed a gaining stream; a higher stream can leak into the aquifer. Connectivity, bed resistance and spatial scale matter; local observations need not describe an entire river.'),
('Pumping redistributes water','A pumping well lowers nearby head, creating drawdown and a cone of depression. It can reduce groundwater discharge to streams or induce stream leakage. Effects may persist after pumping stops. Overlapping cones cause well interference; declining head is not automatically a measured groundwater-volume loss without storage properties.'),
('Coastal and mechanical effects','Coastal pumping can draw saltwater toward fresh groundwater; it is a freshwater-management topic, not ocean-wave practice. In compressible aquifer-system sediments, pressure decline can compact the system and cause subsidence. Recharge and pumping limits require monitoring, not an assumption of instant recovery.')],
'Before pumping, a connected aquifer beside a stream has head 51 m and stream stage 50 m. After sustained pumping the aquifer head is 48 m. Explain the possible exchange reversal, a monitoring test and why the result is conditional.',
['Initially the head difference favors groundwater discharge to the stream.','After drawdown, the difference favors stream leakage toward the aquifer.','Measure paired head/stage through time and stream gains/losses or tracers.','Streambed conductance, connection and other fluxes control the actual rate; head difference alone gives direction tendency, not quantity.'],
('A well’s non-pumping head was 42 m; during pumping it is 35 m. What is drawdown and what cannot be inferred?', ['Drawdown = 42 − 35 = 7 m relative to the chosen baseline.','This is head decline, not 7 m³ of lost water.','Convert to storage change only with relevant aquifer properties, affected volume/area and a suitable storage model.'])),
('karst',['karst-dissolution-landforms','karst-hydrology'],'Trace karst water and its vulnerability',[
('Dissolve and precipitate','CO₂ dissolved in water produces weak carbonic acid that can dissolve carbonate rock, enlarging fractures into conduits and caves. CO₂ loss can favor calcite precipitation, forming cave deposits. Dissolution and deposition occur under different chemical conditions.'),
('Read the pathway','Sinkholes, solution valleys, caves, disappearing streams and springs can mark connected karst drainage. Collapse and gradual solution can produce different sinkhole forms. Surface drainage boundaries may not constrain conduit catchments; a sinkhole alone does not reveal every connection.'),
('Use tracer evidence','A dye arrival demonstrates a connection under the test conditions. First arrival, peak arrival and total recovered mass are different observations. Distance/first-arrival time is an apparent fastest-path estimate, not necessarily the mean water speed or true conduit length. Rapid bypass flow can leave water supplies vulnerable to contamination.')],
'Tracer injected at a sinking stream first appears at a spring 1.8 km away after 6 h and reaches peak concentration after 12 h. Calculate apparent first-arrival speed and explain why it is not the mean groundwater velocity. Give one protection implication.',
['1,800 m/6 h = 300 m/h apparent first-arrival speed.','Peak arrival is later and the tracer has a distribution of travel times.','Straight-line separation may be shorter than the real conduit; first arrival does not represent all water.','Connected rapid flow can carry contamination quickly, supporting catchment/source protection and repeated monitoring.'],
('A mapped surface divide separates a spill from a karst spring. Is the spring necessarily protected?', ['No: subsurface conduits may cross the topographic divide.','Dye tracing, spring chemistry/flow and groundwater observations can test connectivity.','Do not invent a travel time from the surface map alone.'])),
('lakes',['lake-formation-shorelines','lake-budgets-stratification'],'Explain lake origin, budgets and mixing',[
('Origin and shores','Lake basins can arise from tectonic/rift movement, volcanism, glaciation, river cutoff or natural/artificial damming. Use formation evidence: an oxbow records cutoff; a kettle can form from melting buried ice. Waves erode shores and redistribute sediment; longshore transport depends on wave approach.'),
('Water and solutes','ΔV = precipitation on the lake + surface/groundwater inflow − evaporation − surface/groundwater outflow. Convert depth to volume using lake area. A closed surface basin may still exchange groundwater. Evaporation removes water while leaving most dissolved salts, concentrating them.'),
('Thermal structure','Fresh water is densest near 4°C at ordinary pressure. A summer epilimnion can overlie a steep-gradient metalimnion and colder hypolimnion. Winter inverse stratification may place colder water above ~4°C deep water. Dimictic lakes typically mix in spring and autumn; not every lake follows this regime. Temperature alone does not measure oxygen or nutrients.')],
'A 2 km² lake receives 0.4 m of rain, loses 0.6 m to evaporation, receives 1.2 million m³ inflow and loses 0.5 million m³ outflow. No other transfers occur. Calculate ΔV and level change for constant area. Explain why a summer temperature profile alone cannot establish deep-water oxygen depletion.',
['Rain volume 0.8 million m³; evaporation 1.2 million m³.','ΔV = 0.8 + 1.2 − 1.2 − 0.5 = +0.3 million m³.','Δh = 300,000/2,000,000 = +0.15 m for constant area.','Stratification can restrict mixing but oxygen also depends on initial conditions, respiration and supply; measure dissolved oxygen.'],
('Temperatures at depths 0, 4, 8 and 12 m are 22, 21, 10 and 8°C. Which sampled interval has the steepest gradient?', ['0–4 m: 1/4 = 0.25°C/m; 4–8 m: 11/4 = 2.75°C/m; 8–12 m: 2/4 = 0.50°C/m.','The 4–8 m interval has the steepest sampled temperature gradient.','Sparse observations bracket the strongest gradient; they do not locate an exact thermocline depth or measure oxygen.'])),
('wetlands',['wetlands-types-hydrology'],'Classify wetlands using water, plants and soil',[
('Three evidence sets','Wetland hydrology includes water source, water-level variability and hydroperiod—the timing and duration of inundation/saturation. Prolonged saturation often creates oxygen-poor soil conditions and supports water-tolerant vegetation. Hydric soil or peat alone is not a complete wetland-type diagnosis.'),
('Four useful types','Marshes are dominated by herbaceous emergent plants; swamps by woody shrubs/trees. Bogs are peatlands fed mainly by precipitation, commonly nutrient-poor; fens receive mineral-bearing groundwater or surface water. Peat occurs in both; fen pH is not one universal number.'),
('Function depends on setting','Wetlands can slow water, store floodwater, retain sediment and transform some pollutants. Storage capacity, antecedent saturation, routing and scale control flood effects. They do not automatically eliminate a flood or remove every pollutant. Drainage changes water tables, flow paths, peat oxidation and ecology.')],
'Site A has peat and sedges with mineral-bearing groundwater inflow. Site B has trees and seasonal river flooding. Identify each using evidence. A already saturated wetland is then drained: explain two possible consequences without promising a fixed downstream flood response.',
['A is consistent with a fen: peat plus mineral-bearing water source, rather than peat alone.','B is a swamp because woody vegetation dominates, with river flooding as its hydrologic context.','Drainage can lower the water table/shorten saturation and increase peat aeration or alter habitat.','Routing and available storage can change, but downstream flood magnitude depends on basin and initial conditions.'],
('A wetland of 12 ha is covered by an additional mean water depth of 0.25 m. What additional surface-water volume is stored?', ['12 ha = 120,000 m².','Additional volume = 120,000 × 0.25 = 30,000 m³ under the stated area/depth assumption.','This volume alone does not establish a particular downstream peak reduction; timing and hydraulic connection also matter.'])),
('record',['sedimentary-structures-flow','paleochannels-preserved-deposits'],'Reconstruct past flow without overclaiming',[
('Structures','Asymmetric current ripples and cross-bed foresets can indicate transport direction when orientation, way-up and bedform interpretation are secure. Symmetric wave ripples reflect oscillatory motion; they do not supply one net current direction. Graded beds often record waning transport, but require sedimentary context.'),
('Exposure and preservation','Desiccation cracks and raindrop impressions support exposure of wet sediment under an appropriate interpretation. Channel-shaped erosion surfaces, rounded gravel, cross-beds and floodplain mud together can support a fluvial history. Paleochannels and lacustrine deposits preserve former drainage/lakes; combine geometry, textures and fossils rather than rely on one clue.'),
('Time and magnitude','Confirmed annual varve couplets can be counted for elapsed years; not every lamination is annual. Terrace height/order and age require geomorphic and dating context. Flood-bed thickness depends on supply, duration, hydraulics and preservation; the thickest bed need not record the largest peak discharge.')],
'An outcrop has a channel-shaped erosional base, rounded gravel, inclined cross-beds and overlying cracked mud. Build a supported sequence of events. State two limits, including why bed thickness cannot uniquely rank peak floods.',
['Channel erosion followed by deposition of gravel and migrating bedforms supports a flowing-channel interpretation.','Later mud deposition and desiccation support lower-energy deposition followed by exposure, with context.','Individual structures are not unique to one environment; need orientation and additional evidence.','Thickness is affected by sediment supply, duration, local hydraulics and erosion/preservation, so it is not a unique peak-flow gauge.'],
('A core contains 72 confirmed annual light–dark couplets in 18 cm. What interval and mean accumulation rate are represented?', ['72 annual couplets represent 72 years if complete and correctly identified.','180 mm/72 years = 2.5 mm/year mean preserved accumulation.','Missing layers, erosion, compaction or nonannual couplets would change the interpretation; a mean rate is not the rate in every year.'])),
('impacts',['land-use-change','dams-levees-pumping','water-pollution-quality-treatment'],'Evaluate human impacts with mass and evidence',[
('Runoff and engineering','Impervious cover and efficient drainage can route storm water faster; antecedent storage and storm scale matter. Dams trap sediment and modify discharge, temperature and connectivity. Levees confine flow and can displace risk; channelization/diversion changes routing, habitat and sediment balance. Pumping can deplete storage or compact compressible aquifer systems.'),
('Source and pathway','Point pollution has an identifiable discharge; nonpoint inputs are diffuse, often runoff-related. Sediment affects turbidity and can carry sorbed contaminants; nutrient enrichment can stimulate production followed by oxygen consumption during decomposition. High temperature also reduces oxygen solubility. These are mechanisms to test, not a diagnosis from one number.'),
('Concentration versus load','Mass flux = concentration × discharge with unit conversion. Lower concentration does not guarantee lower transported mass. Mixing calculations require appropriate conservative/steady assumptions. Choose monitoring upstream/downstream and through time. Match controls to sources: riparian buffers, erosion reduction, nutrient management, wastewater and pathogen treatment address different pathways.')],
'Stream A has nitrate 3 mg/L at 4 m³/s; B has 2 mg/L at 8 m³/s. Compare nitrate mass flux in g/s. Recommend one measurement to test a suspected agricultural runoff source and one source-appropriate response.',
['1 mg/L × 1 m³/s = 1 g/s, so A carries 12 g/s.','B carries 16 g/s and therefore more nitrate despite lower concentration.','Measure discharge plus concentrations at comparable upstream/downstream sites and storm/baseflow times; association alone does not prove source.','Use a reasoned response such as nutrient management or runoff interception, checking local pathways and effectiveness.'],
('After a bloom, deep-water oxygen falls. Does a single low-oxygen reading prove fertilizer was the cause?', ['No: decomposition after increased production is a plausible mechanism, not a unique source diagnosis.','Compare nutrient inputs, oxygen/temperature profiles, timing, mixing and other oxygen demands.','Recommend an intervention only with evidence of the relevant source and pathway; treatment or sediment control alone may miss dissolved nutrients.'])),
('maps',['topographic-maps-freshwater','data-displays-practice'],'Read unfamiliar displays and plan a full paper',[
('Topographic evidence','Contours join equal elevations. Where a contour crosses an ordinary stream valley its V points upstream, toward higher elevation. Divides follow highs; hachures mark closed depressions. Use scale and along-channel distance for gradient; contour spacing alone is not measured stream discharge.'),
('Monitoring choices','Use stream gauges for stage/flow changes, wells for head and sampling, tracers for connectivity and arrival, and remote sensing for spatial extent. Compare locations, dates, datums, units and method uncertainty before combining observations. Images of inundation do not alone give groundwater head or a unique discharge.'),
('A 50-minute paper','Current Division B allows up to two teammates, two Class II calculators and a binder of any size. Scan point values/shared figures, divide tasks, budget time and reserve a final check. State equations, units and assumptions; written explanations need evidence plus mechanism. For physical station rotations, follow binder restrictions and the supervisor’s instructions; the online paper is navigable.')],
'On a map, a stream falls from 180 to 150 m over 2.5 km along its channel. Calculate gradient in m/km and m/m. A satellite image shows a wider flooded area than last month: state a supported observation and one conclusion that requires additional measurements.',
['Drop is 30 m: 30/2.5 = 12 m/km.','12/1000 = 0.012 m/m; use along-channel distance.','The mapped inundated surface area increased if images are comparable.','Discharge, water volume, water-table head or cause requires depth, timing, gauges or other relevant measurements.'],
('A student lost 20 points through unanswered items and 10 through incorrect units. How should the next practice change?', ['Treat unfinished work separately from demonstrated wrong reasoning; review where time was spent.','Practise a timed shared-figure cluster and require a unit conversion before each equation.','Then use unfamiliar data after a delay; repeating a revealed answer is not evidence of transfer.']))
]

def build():
 baseline=json.load(open(OUT/'before.json'))
 old={l['slug']:l for l in baseline['lessons'] if l['status']=='published'}
 lessons=[]
 for short,sources,title,cards,prompt,criteria,worked in SPECS:
  slug='fw-core-2027-'+short
  source_slugs=['fw-'+s for s in sources]
  citations=[]
  for s in source_slugs:
   for c in old[s]['version']['citations']:
    if c not in citations:citations.append(c)
   for b in old[s]['version']['content']:
    for url in b.get('scientific_sources',[]):
     c={'url':url,'title':'Scientific background: '+title}
     if c not in citations:citations.append(c)
  citations.append({'url':'https://www.soinc.org/dynamic-planet-b','title':'2027 Dynamic Planet Division B: Earth’s Fresh Waters'})
  blocks=[{'type':'opening','heading':title,'body':'Work through the essentials, a worked example and a new evidence task. Write your explanation on paper before comparing it with the criteria. Written tasks are self-checked, not saved or graded; knowledge checks are scored.'},
   {'type':'property_cards','heading':'The essentials','cards':[{'name':name,'detail':detail} for name,detail in cards]},
   {'type':'worked_example','heading':'Follow the reasoning','prompt':worked[0],'steps':worked[1]},
   {'type':'opening','heading':'Write first — 4 minutes','body':prompt},
   {'type':'steps','heading':'Compare your answer with the criteria','steps':[{'label':str(i+1),'detail':v} for i,v in enumerate(criteria)]}]
  # Keep the strongest image-based transfer checks, not the generic gallery
  # repeated throughout the former course. The retained data differ from exam data.
  for s in source_slugs:
   for b in old[s]['version']['content']:
    if b.get('generated_by')=='fw_visual_transfer_v1':
     b=copy.deepcopy(b);b['id']=slug+'-visual';b.pop('gate',None)
     for img in b['images']:
      img['sha256']=hashlib.sha256((ROOT/'app'/img['url'].lstrip('/')).read_bytes()).hexdigest()
     blocks.append(b)
  # Two distinct checks: a reasoning/transfer choice and a calculated/application
  # choice from the best source. Retain original keys; blind review checks them anew.
  all_checks=[copy.deepcopy(b) for s in source_slugs for b in old[s]['version']['content'] if b['type']=='checkpoint' and b.get('generated_by')!='fw_visual_transfer_v1']
  selected=[]
  for level in ['transfer','application']:
   b=next((b for b in reversed(all_checks) if b.get('cognitive_level')==level and b not in selected),None)
   if b:selected.append(b)
  for b in reversed(all_checks):
   if len(selected)>=2:break
   if b not in selected:selected.append(b)
  for i,b in enumerate(selected):
   b['id']=slug+'-check-'+str(i+1);b['heading']='Check your reasoning '+str(i+1);b.pop('gate',None);blocks.append(b)
  if short=='budget':
   for b in blocks:
    if b['type']=='checkpoint':
     b['question']=b['question'].replace('closed watershed','watershed with negligible groundwater exchange and no other boundary transfers')
  if short=='climate':
   blocks[3]['body']=blocks[3]['body'].replace('Two basins receive','Two equal-area basins receive')
   blocks[4]['steps'][3]['detail']='One acceptable pair is continuous outlet discharge over the year and basin ET over the same year. Storage-change observations and storm rainfall/soil-moisture timing can separately test the budget and rapid-runoff mechanisms. State which mechanism each observation tests.'
  if short=='networks':blocks[4]['steps'][2]['detail']='Drainage density alone cannot determine peak discharge. Storm intensity/duration, antecedent moisture, infiltration, storage, basin shape and channel routing also control the peak.'
  if short=='networks':
   b=next(b for b in blocks if b.get('id')==slug+'-visual')
   b['images'][0]['alt']='Branching blue stream network, with headwater sources at the top joining toward one outlet at the bottom. P and Q label tributary locations. Assign Strahler order through the visible junctions; this schematic has no axes or scale.'
  if short=='sediment':
   blocks[1]['cards'][0]['detail']=blocks[1]['cards'][0]['detail'].replace('cobble 64–<256; boulder ≥256','cobble 64–256; boulder >256')
   b=next(b for b in blocks if b.get('computed',{}).get('kind')=='sedt_settling_sizes')
   # Retain the rejected critique: its claim that 5 < 0.1 is false. Independently
   # compare each table entry rather than accepting a model's suggested rekey.
   deposition={0.002:0.1,0.01:0.5,0.1:3,1:10,10:60,100:200}
   assert [d for d,v in deposition.items() if 5<v]==b['computed']['answer']==[1,10,100]
   b['explanation']='Apply 5 < deposition threshold to every size: 5 < 0.1 is false; 5 < 0.5 is false; 5 < 3 is false; 5 < 10, 5 < 60 and 5 < 200 are true. Therefore only the listed 1, 10 and 100 mm grains deposit under this simplified rule (choice index 3).'
   b['misconception_by_choice']['0']='The 100 mm grain deposits, but so do 1 and 10 mm grains: each has a deposition threshold above 5 cm/s. Selecting only 100 mm omits two sizes.'
   b=next(b for b in blocks if b.get('computed',{}).get('kind')=='sedt_tonnes_per_day')
   assert 250*40*1000/1000000*86400==864000
   b['explanation']='1 mg/L = 1 g/m³. Thus 250 mg/L × 40 m³/s = 10,000 g/s = 10 kg/s. Multiply by 86,400 s/day: 864,000 kg/day = 864 tonnes/day. Equivalently, C × Q × 86.4 gives kg/day; C × Q × 0.0864 gives tonnes/day. Do not interchange these units.'
   b['question']=b['question'].replace('Use: kg per day = concentration (mg/L) x discharge (m^3/s) x 86.4.','Use 1 mg/L = 1 g/m³ and 86,400 seconds per day. Convert from grams per second to tonnes per day.')
  if short=='head':
   for b in blocks:
    if b['type']=='checkpoint' and '480' in b.get('question',''):
     b['question']=b['question'].replace('average groundwater speed','apparent first-arrival tracer speed').replace('groundwater velocity','apparent first-arrival tracer speed')
     b['explanation']='Straight-line separation/time to first detection = 480/12 = 40 m/day. This is an apparent first-arrival speed, not necessarily mean pore-water velocity: the true path may be longer, and dispersion, retardation and sampling can affect arrival.'
  if short=='karst':
   b=next(b for b in blocks if b.get('computed',{}).get('kind')=='kh_velocity_m_per_h')
   b['question']=b['question'].replace('velocity of the main body of dye','apparent peak-travel speed based on that straight-line separation')
   b['explanation']='The concentration peak occurs at 18 h: apparent peak-travel speed = 3,600/18 = 200 m/h. This is not necessarily mean water velocity or actual conduit speed: the path may be longer and the tracer has dispersed travel times.'
  if short=='lakes':
   for b in blocks:
    if b['type']=='checkpoint' and 'thermocline' in b.get('explanation','').lower():
     b['choices']=[v.replace('blocks mixing','strongly limits vertical mixing') for v in b['choices']]
     b['explanation']='A strong density gradient suppresses vertical mixing and slows oxygen resupply from the atmosphere. Respiration and decomposition can then deplete deep-water oxygen; inflows, initial oxygen, productivity and mixing also matter.'
  if short=='wetlands':
   b=next(b for b in blocks if b.get('id')==slug+'-visual')
   b['misconception_by_choice']={'0':'Open water is a habitat/setting, not this exercise’s hydroperiod class. Use the measured months above zero.',
    '1':'Site Y has zero months with positive mean standing water, not the 3–11 required for the seasonal class.',
    '3':'Site Y has no positive-mean standing-water months, not the 12 required for the permanent class.'}
   for b in blocks:
    if 'Bogs are covered by mosses' in str(b.get('misconception_by_choice',{})):
     b['misconception_by_choice']['2']='Trees are not required to identify a bog, though some bogs do have trees. The precipitation-fed, acidic peatland evidence identifies Site 1.'
  if short=='record':
   blocks[4]['steps'][2]['detail']='State one distinct limit besides flood magnitude: structures may have nonunique settings, orientation/way-up may be uncertain, or preservation/correlation may be incomplete.'
   b=next(b for b in blocks if b.get('id')==slug+'-visual')
   b['misconception_by_choice']['0']='Panel A shows migrating current bedforms and inclined laminae (ripple cross-lamination), rather than the polygonal surface cracks in C. This sketch does not establish a unique depositional setting.'
   b['misconception_by_choice']['3']='Panel B shows vertical grading, not the polygonal crack network produced by mud shrinkage at an exposed surface.'
   b=next(b for b in blocks if b.get('computed',{}).get('kind')=='pc_paleo_discharge') if any(b.get('computed',{}).get('kind')=='pc_paleo_discharge' for b in blocks) else next(b for b in blocks if 'buried sand-filled channel' in b.get('question',''))
   b['question']=b['question'].replace('what discharge did the river carry?','what estimated discharge follows from the supplied idealized cross-section and representative velocity?')
   b['question']=b['question'].replace('Evidence from the sand grains suggests the water moved at 1.5 m/s.','Assume independent evidence provides a representative mean velocity of 1.5 m/s.')
   b['explanation']='Assuming a full rectangular flow area and representative velocity: A = 30 × 2 = 60 m²; Q = 60 × 1.5 = 90 m³/s. Preserved channel dimensions need not represent the full active flow section or stage, so this is an assumption-dependent reconstruction, not a direct measurement.'
  if short=='maps':blocks[3]['body']=blocks[3]['body'].replace('shows a wider flooded area than last month','shows a larger mapped inundated surface area than last month using comparable imagery')
  if short=='maps':
   blocks[1]['cards'][0]['detail']=blocks[1]['cards'][0]['detail'].replace('Divides follow highs;','Drainage divides separate basins and commonly follow ridges or other high ground; identify them from surrounding drainage, not every high line;')
   blocks[1]['cards'][2]['detail']=blocks[1]['cards'][2]['detail'].replace('up to two teammates','a team of up to two participants')
   b=next(b for b in blocks if b.get('id')==slug+'-visual')
   b['question']=b['question'].replace('Give the number only, in m/km, rounded to 1 decimal place.','Select the gradient in METRES PER KILOMETRE, rounded to 1 decimal place. Keep the coordinate distance in kilometres; this question does not ask for metres per metre. The straight stream in this schematic makes the coordinate separation the reach length.')
   b['choices']=[c+' m/km' for c in b['choices']]
  if short=='floods':blocks.insert(5,hydrograph(slug))
  blocks.append({'type':'summary','heading':'Use this in your next exam','body':'Answer an unfamiliar question in this topic before treating it as secure. If you lose points, distinguish the concept, figure reading, setup, units, explanation and unfinished work; repair the specific step and try new data after a delay.'})
  lessons.append({'slug':slug,'title':title,'summary':blocks[1]['cards'][0]['detail'].split('. ')[0]+'.','estimated_minutes':20 if short not in ['networks','rivers','head','lakes'] else 25,'source_lessons':source_slugs,'blocks':blocks,'citations':citations,**({'blind_review_protocol':'one_checkpoint_per_call'} if short=='maps' else {})})
 units=[{'slug':'fw-core-evidence','title':'Water budgets, basins and measurement','lessons':[l['slug'] for l in lessons[:6]]},
        {'slug':'fw-core-landscape','title':'Sediment, channels and groundwater','lessons':[l['slug'] for l in lessons[6:12]]},
        {'slug':'fw-core-systems','title':'Lakes, wetlands and environmental evidence','lessons':[l['slug'] for l in lessons[12:]]}]
 plan={'revision':REVISION,'event_slug':'dynamic-planet-b-2027','season':2027,'rules_path':'docs/season_2027/manual_scope/dynamic-planet.md','units':units,'lessons':lessons,
       'after':{'lessons':len(lessons),'estimated_minutes':sum(l['estimated_minutes'] for l in lessons),'checks':sum(b['type']=='checkpoint' for l in lessons for b in l['blocks'])},
       'assurance':'Automated image-aware scientific critique and blind checkpoint solving; no human SME approval or empirical difficulty equivalence claimed. Written exercises are self-checks.'}
 assert len(old)==36 and len({s for l in lessons for s in l['source_lessons']})==35
 FOLDER.mkdir(parents=True,exist_ok=True);(FOLDER/'course.json').write_text(json.dumps(plan,indent=2,ensure_ascii=False)+'\n')
 print(plan['after'])

def hydrograph(slug):
 import matplotlib
 matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 path=ROOT/'app/static/media/dynamic-planet-2027-training/condensed-hydrograph.png'
 t=list(range(7));rain=[0,8,4,0,0,0,0];flow=[8,8,14,26,18,11,8]
 fig,(a,b)=plt.subplots(2,1,figsize=(8,6),sharex=True,layout='constrained')
 a.bar(t,rain,color='#5384a2',width=.6);a.set_ylabel('Rainfall (mm/h)');a.set_title('One storm: rainfall and stream response');a.set_ylim(0,10)
 b.plot(t,flow,'o-',color='#205b46');b.axhline(8,color='#777',ls='--',label='Assumed constant baseflow: 8 m³/s');b.fill_between(t,8,flow,alpha=.15,color='#205b46');b.set_ylabel('Discharge (m³/s)');b.set_xlabel('Time since start (hours)');b.legend(fontsize=9);b.set_xticks(t);b.set_ylim(0,30)
 for ax in [a,b]:ax.grid(axis='y',alpha=.2)
 fig.savefig(path,dpi=150);plt.close(fig)
 return {'type':'checkpoint','id':slug+'-hydrograph','heading':'Read the storm figure','question':'Use the two plots. Define lag as time from peak rainfall intensity to peak discharge. What are lag time and stormflow discharge above the assumed baseflow at the discharge peak?',
  'choices':['2 h and 18 m³/s','3 h and 26 m³/s','2 h and 26 m³/s','1 h and 8 m³/s'],'correct_index':0,
  'explanation':'Rainfall peaks at 1 h; discharge peaks at 3 h, so lag is 2 h. Peak discharge is 26 m³/s, including 8 m³/s baseflow: stormflow at the peak is 18 m³/s. The rising limb leads to the peak and the recession follows it.',
  'images':[{'url':'/static/media/dynamic-planet-2027-training/'+path.name,'alt':'Rainfall peaks at hour 1; discharge peaks at hour 3. Read the axes and dashed baseflow line.','label':'Storm data','attribution':'Science Olympiad Platform; original synthetic teaching data','license':'Original work, project-owned','sha256':hashlib.sha256(path.read_bytes()).hexdigest()}]}
if __name__=='__main__':build()
