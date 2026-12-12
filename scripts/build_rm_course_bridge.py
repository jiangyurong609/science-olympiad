"""Original application lessons and a coherent, non-destructive 2027 R&M course map.

Build only. Existing lessons, versions, and student progress are never rewritten here.
The written tasks are self-checks, not scored submissions or proof of mastery.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / 'data/review/rm-course-bridge-2026-11-29'
REVISION = 'rm-course-bridge-20261129'
RULES = 'https://www.soinc.org/rocks-and-minerals-b'
MINERALS = 'https://www.nps.gov/subjects/geology/minerals.htm'
IGNEOUS = 'https://www.nps.gov/subjects/geology/igneous.htm'
SEDIMENTARY = 'https://www.nps.gov/subjects/geology/sedimentary.htm'
METAMORPHIC = 'https://www.nps.gov/subjects/geology/metamorphic.htm'

# Every previously mapped lesson appears exactly once. Theory and specimen work share units.
UNITS = [
 ('evidence', 'Observe, measure and identify', 'Start here. Learn the tests, compare evidence, then finish the two application lessons.', [
  'rocks-minerals-and-evidence','observation-before-identification','color-streak-and-luster',
  'hardness-and-mohs-scale','the-mohs-scale-in-order','field-hardness-tools',
  'breakage-density-and-special-properties','diaphaneity-and-tenacity',
  'other-diagnostic-properties','mineral-habits','bridge-evidence','bridge-habits']),
 ('nonsilicates', 'Non-silicate minerals: compare the families', 'Learn each family, then identify its specimens using the photo lessons.', [
  'native-elements-and-oxides','photo-lab-native-elements','photo-lab-oxides',
  'sulfides-sulfates-and-phosphates','photo-lab-sulfides','photo-lab-halides-sulfates',
  'carbonates-and-borates','photo-lab-carbonates','photo-lab-phosphates-borates']),
 ('silicates', 'Silicates, quartz and gem materials', 'Pair structure and chemistry with look-alike comparisons. Use the official list to track names and varieties.', [
  'framework-and-chain-silicates','photo-lab-feldspars','photo-lab-pyroxene-amphibole',
  'sheet-and-ring-silicates','photo-lab-micas-clays','isolated-silicates-and-garnets',
  'photo-lab-garnets-index-silicates','quartz-varieties','photo-lab-quartz-crystals',
  'photo-lab-quartz-microcrystalline','gem-varieties','photo-lab-gems-beryl-spodumene',
  'organic-gems-and-mineraloids','photo-lab-gems-corundum-olivine-organic','photo-lab-other-silicates']),
 ('chemistry', 'Explain mineral chemistry and formation', 'Move from naming a mineral to explaining its structure, origin and properties.', [
  'chemistry-color-and-polymorphs','how-minerals-form','bridge-chemistry']),
 ('igneous', 'Igneous rocks: texture, composition and history', 'Study the process, compare intrusive and extrusive specimens, then interpret a new cooling history.', [
  'cooling-history-and-texture','composition-and-bowen-series','igneous-settings-and-plate-boundaries',
  'igneous-rocks-by-name','photo-lab-intrusive-igneous','photo-lab-extrusive-igneous','bridge-igneous']),
 ('sedimentary', 'Sedimentary rocks: grains, structures and setting', 'Separate observations from environmental interpretations; use more than one clue.', [
  'sedimentary-evidence','clastic-rocks-by-grain-size','photo-lab-clastic-sedimentary',
  'depositional-environments-and-energy','primary-sedimentary-structures',
  'chemical-and-biochemical-rocks','photo-lab-carbonate-rocks','photo-lab-evaporite-silica-iron',
  'coal-ranks','photo-lab-coal-bauxite','bridge-sedimentary']),
 ('metamorphic', 'Metamorphic rocks: protolith, fabric and setting', 'Connect the specimens to processes. Treat grade interpretations as conditional on composition.', [
  'metamorphic-evidence','metamorphic-rocks-by-name','metamorphic-grade-and-index-minerals',
  'photo-lab-foliated-metamorphic','photo-lab-non-foliated-metamorphic','bridge-metamorphic']),
 ('cycle', 'Connect the rock cycle to useful materials', 'Explain the process at every arrow and connect useful properties to applications.', [
  'processes-that-change-rock','reason-through-rock-cycle-paths','uses-of-minerals-and-rocks','bridge-cycle']),
 ('competition', 'Put it together under time', 'Use this after the science units. Complete a full mock, review missed evidence, then choose the relevant Topic Drill.', [
  'video-818-rocks-and-minerals-event-readiness-rules-test-formats-and-competition-strategy',
  'use-an-identification-flowchart','identify-an-unknown-specimen','station-strategy-and-documentation','bridge-timed']),
]


def cards(heading, entries):
 return {'type':'property_cards','heading':heading,'cards':[{'name':n,'cue':c,'detail':d} for n,c,d in entries]}


def check(slug, number, question, choices, key, explanation):
 # Rotate answer positions deterministically; the authored key and explanation remain paired.
 shift = int(hashlib.sha256((slug+str(number)).encode()).hexdigest()[:2],16) % len(choices)
 choices = choices[shift:] + choices[:shift]
 return {'type':'checkpoint','id':slug+'-transfer-'+str(number),'heading':'New evidence '+str(number),
         'question':question,'choices':choices,'correct_index':(key-shift)%len(choices),
         'explanation':explanation,'cognitive_level':'transfer'}


def lesson(slug, title, goal, prereqs, toolkit, worked, task, rubric, checks, readings):
 return {'slug':slug,'title':title,'summary':goal,'estimated_minutes':20,
  'blocks':[
   {'type':'opening','heading':title,'kicker':'Application lesson','body':goal+' Before starting: '+prereqs+
    ' Work the written exercise on paper before opening the model answer. Written work is a self-check; only the multiple-choice checks are scored. Completion is not a tournament-readiness certificate.'},
   toolkit,
   {'type':'worked_example','heading':'Follow the reasoning','prompt':worked[0],'steps':worked[1]},
   {'type':'opening','heading':'Write first — 4 minutes','kicker':'Paper-and-pencil self-check','body':task+
    ' Set a four-minute timer. Write your answer before selecting Next. The next section contains the model and rubric.'},
   {'type':'worked_example','heading':'Compare your answer with the rubric','prompt':
    'Award yourself one point for each criterion below. Equivalent scientific wording counts. Missing evidence or a missing causal link does not. This self-score is not saved as an exam grade.',
    'steps':rubric},
   *[check(slug,i+1,*c) for i,c in enumerate(checks)],
   {'type':'reading','heading':'Read with a purpose','body':'Use these sections to check the mechanism, not just the vocabulary.',
    'resources':[{'title':t,'url':u,'note':n} for t,u,n in readings]},
   {'type':'summary','heading':'Before your next mock','points':[
    'Explain your conclusion using a specific observation and the scientific reason it matters.',
    'If you missed a criterion, rewrite that sentence without looking at the model. Then use a different specimen or numerical record.',
    'Complete the related Topic Drill after this unit. A full mock tests transfer and pacing; a lesson self-check does not establish either.']}],
  'citations':[{'title':t,'url':u,'locator':n} for t,u,n in readings],
  'review_status':'machine_review_required','revision':REVISION}


def build():
 lessons=[]
 lessons.append(lesson('bridge-evidence','Identify an unknown and defend the tests',
  'Combine hardness, breakage and a density calculation; state what the measurements do and do not establish.',
  'Finish the properties lessons in this unit.',
  cards('Make each test earn its place',[
   ('Observation before name','Keep the specimen letter','Record the supplied measurement or visible feature first. A rounded crystal face is not automatically a cleavage surface.'),
   ('Hardness is a bracket','A scratch must be a groove','Remove loose powder before deciding. Mohs numbers are ordered reference points, not equal intervals or hardness multipliers.'),
   ('Density and specific gravity','Keep units separate','Density = mass / displaced volume. Specific gravity divides density by water density and has no units. Porous or mixed samples and trapped bubbles can distort the estimate.'),
   ('Safe evidence','Use supplied observations','The 2027 event does not permit student taste or HCl tests. A provided acid result can still be interpreted. Do not treat a historical paper as permission to test.')]),
  ('Candidate P has mass 68.0 g and displaces 25.0 mL of water. It scratches a reference of hardness 2 but is scratched by one of hardness 4. Supplied observations: three cleavage directions, not at right angles; vigorous acid reaction. Compare calcite, halite and quartz.',[
   '68.0 / 25.0 = 2.72 g/cm³; using water density 1.00 g/cm³ gives SG 2.72.',
   'The scratch bracket is approximately 2–4, allowing tool and specimen variability. It is not a claim of an exactly measured hardness.',
   'The non-right-angle cleavage and supplied acid reaction support calcite; halite has cubic cleavage and quartz lacks cleavage and is harder.',
   'Name calcite, then cite the discriminating evidence. Density supports the conclusion but does not identify it by itself.']),
  'Unknown R has mass 93.6 g and displaces 36.0 mL. It scratches a hardness-6 reference, is scratched by hardness-8, and has conchoidal fracture with no cleavage. Candidates: quartz (H 7), orthoclase (H 6, two cleavage directions), calcite (H 3). Calculate density and SG using water density 1.00 g/cm³. Identify R, reject one alternative using a supplied feature, and explain why density alone would be insufficient.',
  ['Calculation: 93.6/36.0 = 2.60 g/cm³; SG = 2.60, dimensionless.',
   'Conclusion: quartz is best supported by the hardness bracket and conchoidal fracture with no cleavage.',
   'Elimination: calcite is too soft; or orthoclase should show cleavage and does not fit a genuine scratch of the hardness-6 reference as well.',
   'Limit: multiple minerals have overlapping densities, and measurement error, pores or mixtures can shift a result.'],
  [('Sample T weighs 54.0 g and displaces 20.0 mL. Which report distinguishes density from specific gravity (water = 1.00 g/cm³)?',
    ['Density 2.70 g/cm³; SG 2.70','Density 2.70; SG 2.70 g/cm³','Density 0.370 g/cm³; SG 0.370','Density 34.0 g/cm³; SG 34.0'],0,
    'Divide mass by volume: 54.0/20.0 = 2.70 g/cm³. Divide by water density for unitless SG.'),
   ('Two white minerals have nearly equal density. One has three cleavage directions at 90°; the other has three directions not at 90°. Which conclusion is justified?',
    ['They may be different minerals; compare cleavage geometry and another diagnostic observation.','They must be the same mineral because density matches.','The one with 90° cleavage must have hardness 9.','Color identifies both as calcite.'],0,
    'Cleavage geometry discriminates where color and density overlap. A further supplied diagnostic observation can support an identification.')],
  [('NPS: Minerals',MINERALS,'Physical Properties: distinguish hardness, cleavage, streak and specific gravity.'),
   ('Science Olympiad: Rocks and Minerals',RULES,'Consult the current Division B manual for permitted equipment and tests; event resources do not extend the rules.')]))

 lessons.append(lesson('bridge-habits','Read crystal habit without guessing the mineral',
  'Describe shape precisely, separate habit from cleavage, and choose evidence that distinguishes look-alikes.',
  'Study the 21 listed forms in Mineral Habits and review diaphaneity and tenacity.',
  cards('Shape is useful evidence, not a unique name',[
   ('Single-crystal form','Shape of an individual crystal','Cubic, octahedral and dodecahedral describe external forms. Cleavage describes repeated breakage along internal weak directions; a cube-shaped pyrite crystal does not imply cubic cleavage.'),
   ('Aggregate habit','How crystals grow together','Acicular = needle-like; radiating = crystals diverging from centers; botryoidal = grape-like rounded surfaces. Several descriptions can apply at different scales.'),
   ('Surface and growth history','Look closely','Striations are parallel grooves; twinning is an oriented intergrowth of crystals. Massive means no distinct crystal outline is visible, not that the material lacks crystalline atomic structure.'),
   ('Use the whole list','All 21 specified forms','Acicular, bladed, botryoidal, cubic, dendritic, dodecahedral, doubly terminated, druzy, geodic, hexagonal, hopper, massive, micaceous, octahedral, pisolitic, prismatic, radiating, rosette, stalactitic, twinning and tabular. For each, draw or find an example and distinguish a competing description.')]),
  ('A specimen has many slender needles pointing away from two separate centers. Another has rounded grape-like bumps. Neither has diagnostic tests supplied. What can you name?',[
   'Describe the first as radiating aggregates of acicular crystals: one term describes arrangement, the other describes individual needles.',
   'Describe the second surface as botryoidal. Do not substitute oolitic, which describes small rounded grains rather than a continuous grape-like growth surface.',
   'These shapes narrow descriptions, but do not uniquely establish mineral identity. Request or use hardness, streak, chemistry or other supplied evidence.',
   'In the course figure: A is a radiating arrangement of acicular crystals; B is botryoidal; C shows thin plates, consistent with a micaceous aggregate or tabular individual crystals; D shows cubic external form with striations. Striations are a surface observation, not a separate entry in the 21-form habit list.']),
  'A metallic yellow specimen forms cubes bearing parallel grooves on some faces. It leaves a dark greenish-black streak and has supplied hardness 6–6.5. Candidates: pyrite, galena and gold. Describe two shape/surface features, identify the specimen using two diagnostic observations, contrast it with at least one other candidate, and explain why its cube shape does not prove cubic cleavage.',
  ['Form/surface: cubic crystals with striations (parallel grooves).',
   'Identification: pyrite, supported by supplied hardness 6–6.5 and dark greenish-black streak; yellow color alone is weaker evidence.',
   'Contrast, at least one: galena is much softer with gray streak; or gold is softer and has yellow streak.',
   'Distinction: an external growth face is not evidence of repeated internal breakage. Pyrite has poor/indistinct cleavage, despite commonly cubic crystals.'],
  [('A record says “tiny needle-shaped crystals fan outward from a common point.” Which description preserves both observations?',
    ['Radiating aggregate of acicular crystals','Botryoidal surface with cubic cleavage','Massive material with no crystalline structure','Dodecahedral crystals with oolitic grains'],0,
    'Acicular describes needle shape; radiating describes outward arrangement. The two terms can coexist.'),
   ('An opaque specimen appears massive. Which statement is justified?',
    ['Distinct crystal outlines are not visible; ordered internal structure may still exist.','It cannot be a mineral because crystals are invisible.','It has no cleavage because its habit is massive.','It must be coal because it is opaque.'],0,
    'Macroscopic habit and atomic structure are different scales. Massive does not mean amorphous, and opacity does not identify composition.')],
  [('Utah Geological Survey: How do geologists identify minerals?',
    'https://geology.utah.gov/map-pub/survey-notes/glad-you-asked/how-do-geologists-identify-minerals/',
    'Read Crystal Form & Mineral Habit and Cleavage. Use the current event rules for safety. The page’s old sulfur-odor example is unreliable: pure sulfur is odorless; hydrogen sulfide has the rotten-egg odor.'),
   ('NPS: Minerals',MINERALS,'Physical Properties: distinguish cleavage from other observations.')]))

 lessons.append(lesson('bridge-chemistry','Explain structure, formation and useful properties',
  'Distinguish polymorphs from varieties and connect a useful property to its mechanism and setting.',
  'Finish the family, gem, chemistry and mineral-formation lessons.',
  cards('Build a causal explanation',[
   ('Composition is not the whole identity','Polymorphs','Diamond and graphite contain carbon but have different structures. Calcite and aragonite both have formula CaCO3 but different crystal structures. A shared formula does not force shared physical properties.'),
   ('Varieties are a different distinction','Essential chemistry can stay the same','Ruby and sapphire are corundum varieties. Color can reflect trace elements or defects; matching color does not establish a mineral, and different colors do not necessarily establish different species.'),
   ('Formation is conditional','Describe a possible environment','Minerals may crystallize from melt, precipitate from solution or grow during metamorphism. A hydrothermal vein, an evaporating basin and a weathering zone have different mechanisms. Avoid claiming one origin for every occurrence.'),
   ('Useful property → application','Explain the link','An abrasive needs suitable hardness and durability; a lubricant needs easy sliding/shearing. “It is used in industry” earns no mechanism credit. Pearl is a biogenic gem material containing mineral matter; amber is fossil resin, not a mineral species.')]),
  ('Why can graphite be used as a solid lubricant while diamond is an abrasive, despite both containing carbon?',[
   'Identify the pair as polymorphs: same elemental composition, different atomic structures.',
   'Graphite has strongly bonded sheets separated by much weaker interlayer interactions, allowing shear between layers.',
   'Diamond’s strong three-dimensional bonding gives very high scratch hardness, useful for abrasion. Hardness is not the same as resistance to breaking.']),
  'A student writes: “Calcite and aragonite are differently colored versions of one mineral because both are CaCO3. Any calcite must have formed in a cave.” Correct both claims. Give one possible calcite-formation process, and explain why a formula alone does not select that environment.',
  ['Classification: calcite and aragonite are polymorphs with different crystal structures, not merely color varieties.',
   'Mechanism: one possible example is precipitation of calcite from water as chemical conditions change; cave deposition is one setting.',
   'Non-uniqueness: calcite can also occur in other sedimentary, hydrothermal or metamorphic settings, so not every calcite specimen formed in a cave.',
   'Evidence needed: texture, associated minerals, host rock and geologic context are needed to support an environment; formula identifies composition, not that history.'],
  [('An unknown yellow mineral is proposed to be sulfur because “sulfur smells of rotten eggs.” Which response is scientifically sound?',
    ['Pure sulfur is odorless; use supplied diagnostic properties, and do not perform an improvised smell test.','The smell proves native sulfur regardless of other evidence.','Any yellow mineral has formula S.','Hydrogen sulfide and native sulfur have the same formula.'],0,
    'The rotten-egg odor belongs to hydrogen sulfide, not pure native sulfur. Color alone is insufficient and unsafe testing is unnecessary.'),
   ('A lab reports specimen U = CaCO3 and specimen V = CaCO3, with different colors. What additional finding would establish polymorphism rather than two colors of one species?',
    ['The same composition occurs in two distinct crystal structures.','The two specimens have the same measured density.','One was collected in a cave and one in a vein.','Trace impurities explain the colors, but their crystal structures are identical.'],0,
    'Different structures at the same composition establish polymorphism. Color, density or location alone does not; identical structures with trace-color differences instead fit varieties.')],
  [('GIA: Diamond Description','https://www.gia.edu/diamond-description','Read the comparison of diamond and graphite: composition, structure and resulting properties.'),
   ('NPS: Sedimentary Rocks',SEDIMENTARY,'Chemical rocks: distinguish precipitation from accumulation of clastic grains.')]))

 lessons.append(lesson('bridge-igneous','Reconstruct an igneous history from evidence',
  'Use texture and composition separately, explain fractional crystallization, and calculate a simple mass balance.',
  'Finish the igneous science and photo lessons.',
  cards('Separate the questions',[
   ('Texture asks about growth history','Read crystal sizes and groundmass','Coarse interlocking crystals commonly support slower cooling and longer crystallization time; fine or glassy groundmass supports rapid final cooling. Large crystals within a fine groundmass support an earlier growth stage followed by faster cooling, not two different compositions by definition.'),
   ('Composition asks what is present','Use mineral or chemical data','Granite and rhyolite are compositionally similar felsic intrusive–extrusive equivalents; gabbro and basalt are mafic equivalents. Intrusive members typically have coarser textures. Color, vesicles or grain size alone cannot establish silica class.'),
   ('Fractionation requires separation','Crystallization alone is insufficient','If early crystals remain able to react with melt, the history differs from removing them. Fractional crystallization separates early solids from liquid and changes residual liquid composition.'),
   ('Scope and context','Tie setting to a mechanism','For the specified formations, distinguish a batholith, a lava flow and a pyroclastic deposit. A tectonic setting is supported by regional context, not uniquely proved by a hand specimen.')]),
  ('A simplified 120 kg magma contains 60 kg SiO2. Remove 30 kg crystals containing 12 kg SiO2; nothing else enters or leaves. What is the residual silica mass fraction?',[
   'Initial silica fraction = 60/120 = 50%.',
   'Residual total mass = 120−30 = 90 kg. Residual silica mass = 60−12 = 48 kg.',
   'Residual fraction = 48/90 ×100 = 53.3% (rounded to one decimal). Removing a silica-poorer solid enriched the remaining liquid in silica.',
   'This is an explicitly simplified mass-balance model. It does not by itself name a natural rock or establish a tectonic setting.']),
  'A synthetic sample is known from field context to be volcanic. It has large plagioclase crystals in a fine crystalline groundmass; independent analysis classifies it as intermediate. Explain a likely two-stage growth/cooling history and name the appropriate porphyritic volcanic rock. In a separate simplified chamber, 160 kg melt contains 80 kg SiO2; 40 kg crystals containing 16 kg SiO2 are removed. Calculate the remaining SiO2 percentage and explain the direction of change.',
  ['Texture/history: earlier crystals grew during a slower stage; finer groundmass formed during faster final cooling. The textural name is porphyritic.',
   'Rock: porphyritic andesite, using the supplied intermediate composition and volcanic groundmass; grain size alone did not establish composition.',
   'Mass balance: (80−16)/(160−40) ×100 = 53.3% SiO2 in the remaining melt.',
   'Mechanism: the separated solids contained 40% SiO2, below the initial 50%, so their removal enriched residual melt in silica.'],
  [('A 200 kg melt contains 110 kg SiO2. Removing 50 kg crystals removes 20 kg SiO2. What is the remaining silica mass percentage?',
    ['60%','45%','55%','73.3%'],0,'Remaining silica 90 kg / remaining melt 150 kg = 0.60 = 60%.'),
   ('A dark fine-grained rock has no chemical or mineral analysis. Which conclusion avoids going beyond the evidence?',
    ['Rapid final cooling is supported; composition still needs mineral or chemical evidence.','It must be ultramafic because it is dark.','It must have crystallized inside a batholith because crystals are small.','Its grain size fixes its exact silica percentage.'],0,
    'Texture supports a growth/cooling interpretation. Color and fine grain size do not uniquely determine composition or location.')],
  [('NPS: Igneous Rocks',IGNEOUS,'Classification and textures: compare composition with crystal size.'),
   ('Steven Earle: Crystallization of Magma (BCcampus)',
    'https://opentextbc.ca/geology/chapter/3-3-crystallization-of-magma/','Read Bowen’s series and Figure 3.14 with its fractional-crystallization explanation: what changes when early crystals separate?')]))

 lessons.append(lesson('bridge-sedimentary','Interpret a deposit without overclaiming',
  'Combine grain size, sorting, structures and fossils; distinguish a supported setting from an attractive guess.',
  'Finish the sedimentary science and photo lessons.',
  cards('Observation → process → possible setting',[
   ('Grain size and sorting','Keep the observations separate','Size describes individual particles; sorting describes their spread in size. Roundness describes edge shape. None is a unique distance meter or a complete environment label.'),
   ('Structures','Read the process','Cross-bedding records migrating ripples or dunes. Graded bedding records systematic grain-size change within a bed; normal grading commonly fits a waning transport event. Mudcracks support exposure and drying.'),
   ('Several environments share clues','Ask what would distinguish them','Well-sorted sand can occur in a beach or dune. Freshwater fossils, marine fossils, root traces, basin position and associated beds can help discriminate. One clue rarely fixes a unique location.'),
   ('Classify the material separately','Origin and name need evidence','Clastic fragments, chemical precipitates and accumulated biological material imply different formation processes. Calcite-rich material can have several textures and origins; acid reaction alone does not name its limestone variety.')]),
  ('A sandstone has well-sorted rounded sand and cross-bedding. A student claims it proves a desert and exactly 100 km of transport. Evaluate.',[
   'The sand was sorted and reworked; migrating bedforms can generate cross-bedding.',
   'Wind and water can both make cross-bedded sand. A beach, river bar or dune interpretation needs context and further structures.',
   'Neither sorting nor roundness fixes an exact transport distance. Initial grain shape, composition, recycling and transport conditions also matter.',
   'A useful next observation might be associated marine fossils, ripple geometry or a larger stratigraphic setting.']),
  'An upright synthetic section has a basal erosional surface, rounded gravel, cross-bedded sand, then mud with root traces and mudcracks. Propose a river-channel-to-floodplain history, link three observations to processes, and state one limitation. Do not assume all beds formed in one flood.',
  ['Gravel above erosion: the erosional base and rounded gravel are consistent with scour and deposition by relatively energetic flow; a river channel is plausible with the overlying evidence.',
   'Cross-bedded sand: migrating bedforms deposited inclined layers during transport. The overall gravel-to-sand-to-mud succession becomes finer upward, not necessarily within each bed.',
   'Rooted, cracked mud: fine sediment accumulated, supported vegetation and was exposed/dried; a floodplain is a plausible setting.',
   'Limit: this history is compatible with the combined observations, not uniquely proved. Bed boundaries may represent separate events or channel migration; elapsed time is not given.'],
  [('A sample has grains of nearly uniform size but angular edges. Which description is consistent?',
    ['Well sorted and poorly rounded','Poorly sorted and well rounded','Well sorted, therefore deposited exactly 80 km from source','Poorly sorted, because angular grains cannot be sorted'],0,
    'Sorting is the range of sizes; roundness is grain-edge shape. They are independent descriptive properties.'),
   ('A student identifies a beach solely from well-sorted sand. Which addition most directly helps distinguish a marine setting from a desert dune?',
    ['In-place marine fossils and associated marine beds','An unlabeled photograph of another sorted sand','A second measurement showing the same sorting','The statement that all rounded grains form on beaches'],0,
    'Contextual biological and stratigraphic evidence helps distinguish environments that share similar grain sorting.')],
  [('NPS: Sedimentary Rocks',SEDIMENTARY,'Clastic, biologic and chemical sections: tie classification to formation.'),
   ('NPS: Cross-stratified Sand','https://www.nps.gov/places/cross-stratified-sand.htm','Compare water and wind as possible agents that generate cross-bedding; use additional context to distinguish them.')]))

 lessons.append(lesson('bridge-metamorphic','Infer metamorphic setting and respect its limits',
  'Use protolith, fabric, assemblage and map context together; avoid a universal index-mineral ladder.',
  'Finish the metamorphic science and photo lessons.',
  cards('Four pieces of the interpretation',[
   ('Protolith','Composition constrains the products','Quartz-rich sandstone commonly becomes quartzite; limestone commonly becomes marble. The same conditions do not produce the same minerals from every starting composition.'),
   ('Fabric','A record of growth and deformation','Aligned platy minerals can form foliation under directed stress. Lack of foliation does not automatically prove contact metamorphism; mineral shape and composition also matter.'),
   ('Index minerals','Evidence with conditions','The listed minerals are chlorite, muscovite, biotite, garnet, staurolite, kyanite and sillimanite. Their occurrence depends on bulk composition and pressure-temperature history. Not every specimen passes through all seven.'),
   ('Setting','Use field relationships','An aureole around an intrusion supports contact heating. Extensive regional fabrics and assemblage patterns support regional metamorphism. One mineral alone does not give an exact temperature or uniquely identify the setting.')]),
  ('Limestone lies beside a mapped intrusion. Toward the contact its calcite crystals grow coarser and the rock becomes interlocking marble, without strong foliation. Explain the inference.',[
   'The mapped intrusion provides a plausible local heat source; position relative to that body supports contact metamorphism.',
   'Recrystallization of carbonate produces the interlocking texture; melting is not required for metamorphism.',
   'Calcite-rich composition helps explain the lack of aligned platy minerals. Non-foliation alone would not prove this setting.',
   'Call the protolith limestone and product marble; do not claim an exact temperature from these observations.']),
  'Two rocks experienced the same broadly described regional pressure-temperature conditions. Rock A began as shale and now contains aligned mica and garnet; Rock B began as quartz-rich sandstone and is now quartzite without obvious garnet. Explain why B does not prove a lower grade, identify both protoliths, and name additional evidence needed for a grade comparison.',
  ['Protoliths: A = shale; B = quartz-rich sandstone.',
   'Mechanism: different bulk compositions allow different minerals to form under similar pressure-temperature conditions.',
   'Limit: absence of garnet in quartz-rich B does not alone imply a lower metamorphic grade or failure to metamorphose.',
   'Comparison: use composition-appropriate assemblages, textures and mapped regional relationships; a single missing index mineral does not fix a temperature.'],
  [('A non-foliated quartzite is found far from a mapped intrusion. Which conclusion is justified?',
    ['Non-foliation alone cannot distinguish contact from regional metamorphism.','It must be contact metamorphic because foliation is absent.','It was never metamorphosed because it contains quartz.','It must be lower grade than every garnet schist.'],0,
    'Quartz-rich composition can yield non-foliated rock in different settings. Field and assemblage evidence are needed.'),
   ('Sillimanite is identified in an appropriate aluminous assemblage. Which response avoids overprecision?',
    ['Use it with assemblage, composition and setting to constrain conditions; it does not alone give one exact temperature.','Every rock must have contained all six other listed index minerals first.','Its presence proves contact metamorphism in all rocks.','Its absence proves the rock remained at surface temperature.'],0,
    'Index minerals are conditional evidence of metamorphic conditions, not a universal seven-step sequence or exact thermometer.')],
  [('NPS: Metamorphic Rocks',METAMORPHIC,'Contact, regional, foliated and non-foliated sections: identify the additional context each interpretation needs.'),
   ('Science Olympiad: Rocks and Minerals',RULES,'Current Division B manual: use only the specified index-mineral list and assess the required metamorphic features.')]))

 lessons.append(lesson('bridge-cycle','Explain each rock-cycle arrow and each useful property',
  'Write a complete process chain and choose a useful material for a stated physical reason.',
  'Finish rock-cycle and uses lessons; review igneous, sedimentary and metamorphic processes.',
  cards('A name is not a process',[
   ('Weathering and erosion','Change versus movement','Weathering breaks down or alters material; erosion removes and transports loosened material. Deposition places transported material, and lithification converts sediment to rock.'),
   ('Metamorphism','Solid-state change','Heat, pressure, fluids and deformation can recrystallize a rock without wholesale melting. Melting produces magma; subsequent cooling/crystallization is a different pathway.'),
   ('No compulsory loop','Several possible paths','Uplift/exposure → weathering → erosion/transport → deposition → lithification is one surface route. Any suitable rock can metamorphose in the solid state, or melt → magma → cool/crystallize → igneous rock. No rock must follow every arrow in one compulsory loop.'),
   ('Material selection','Use evidence and constraints','Link hardness to abrasion, cleavage to ease of splitting, or chemical reactivity to a stated application. A valuable use does not mean every specimen is an economically extractable ore.')]),
  ('Construct one route from granite to sandstone to quartzite. Explain why “granite melts into sandstone” is wrong.',[
   'Exposure → weathering of granite → erosion and transport of grains → deposition of sand.',
   'Compaction and cementation lithify the sand into sandstone; melting is unnecessary.',
   'Metamorphism recrystallizes suitable quartz-rich sandstone into quartzite in the solid state.',
   'Melting granite would create magma, which must cool/crystallize to form an igneous rock; that is not direct sandstone formation.']),
  'Trace one plausible route from limestone to marble and then to sediment that can form another sedimentary rock. Identify the process and physical state at each step. Separately, a workshop needs an abrasive harder than quartz (H 7): choose calcite (H 3), corundum (H 9), or talc (H 1), and justify using the supplied constraint.',
  ['Limestone (solid) → marble (solid): solid-state metamorphic recrystallization of carbonate; no melting is required.',
   'Marble (solid) → particulate carbonate sediment (solid grains): exposure and mechanical weathering, followed by erosion/transport. Dissolved ions would require a different precipitation pathway.',
   'Solid sediment grains → deposited carbonate sediment → solid limestone: deposition and lithification, including compaction and/or cementation as appropriate. Include the solid states and all process links in this self-check.',
   'Abrasive: corundum; its supplied hardness exceeds quartz. This satisfies the stated hardness constraint, not every possible engineering requirement.'],
  [('Which sequence can turn a basalt into a clastic sedimentary rock without melting?',
    ['Weathering → erosion/transport → deposition → lithification','Crystallization → compaction → cementation, without producing sediment','Metamorphism → recrystallization → cooling, without sediment production','Weathering → transport → metamorphism → deposition, without lithification'],0,
    'Clastic rock forms from fragments produced and transported from an older rock, then deposited and lithified.'),
   ('A material has hardness 9, but fractures under impact. Which statement correctly distinguishes properties?',
    ['High scratch hardness does not guarantee high resistance to breaking.','Hardness 9 guarantees it cannot break.','Fracture proves hardness must be below 2.','Mohs 9 means exactly nine times harder than Mohs 1.'],0,
    'Hardness measures scratching resistance; tenacity and fracture describe different mechanical behavior. The Mohs scale is not linear.')],
  [('NPS: Sedimentary Rocks',SEDIMENTARY,'Key Terms: distinguish compaction, cementation and lithification.'),
   ('NPS: Metamorphic Rocks',METAMORPHIC,'Introduction: contrast metamorphism with the igneous pathway.')]))

 lessons.append(lesson('bridge-timed','Plan a timed paper and diagnose your result',
  'Budget time by marks and task type, write evidence-based answers, and distinguish knowledge gaps from unfinished work.',
  'Complete the science units or use a recent exam to choose the unit you need first.',
  cards('A useful exam routine',[
   ('Check the actual instructions','Format varies within the rules','The 2027 event has an approximate time of 50 minutes. Rotation is used where possible, with announced station times. When rotating, the rules prohibit returning to stations but allow changing earlier responses while at other stations. The web app uses a strict 50-minute whole-paper timer; that is not a promised tournament rotation schedule.'),
   ('Read verbs and marks','Answer the asked task','Identify needs a name; describe needs observations; explain needs a causal link; compare needs both sides. Marks and compound prompts help you check whether your answer is complete.'),
   ('Plan checkpoints','Avoid equal time for unequal tasks','For a 50-minute written paper, one possible plan is 35 minutes on the first pass, 10 on skipped or incomplete work, and 5 to check labels, units and unanswered items. Adapt when rotation rules remove the option to return.'),
   ('Diagnose the result','Attempted quality and completion differ','Score all items and also inspect answered-item accuracy, blanks, lost marks and time. A low overall score can combine unfinished work with conceptual errors; a high familiar-drill score is not evidence of unfamiliar transfer.')]),
  ('A 100-point practice paper yields 42 points. The student left 30 points blank. What does the result say?',[
   'Overall points = 42/100 = 42%. Attempted available points = 100−30 = 70.',
   'Earned/attempted available points = 42/70 = 60%. Label this point-based measure; it is not necessarily the fraction of questions correct.',
   'The 30 blank points indicate unfinished or intentionally skipped work, but do not prove pacing was the only cause.',
   'Review both the blanks and the 28 attempted points lost. Relearn a missed mechanism, then use an unfamiliar timed set to check transfer.']),
  'An 86-question paper allows 50 minutes, but question point values differ. A student earns 78/150 points and leaves questions totaling 45 points blank. Calculate overall and attempted-point percentages, explain why “34.9 seconds for every question” is a poor fixed rule, and give two specific next actions.',
  ['Criterion 1: overall = 78/150 = 52%; attempted-point performance = 78/(150−45) = 74.3%, rounded to one decimal. Include both calculations for this point.',
   'Criterion 2: 3000 seconds/86 ≈ 34.9 seconds is only a crude average: an identification blank and a multi-part explanation require different effort and may carry different marks.',
   'Criterion 3, action for completion: rehearse a timed first pass with explicit checkpoints or follow the given station rotation; track blank marks.',
   'Criterion 4, action for understanding: choose a missed topic, explain one corrected mechanism, then solve unfamiliar evidence without the answer model. Do not call 74.3% tournament readiness.'],
  [('A 120-point test gives 66 earned points, with 30 available points left blank. What is the attempted-point performance?',
    ['73.3%','55%','80%','45%'],0,'66/(120−30) ×100 = 73.3%. Overall performance is separately 66/120 = 55%.'),
   ('At an invitational, directions say rotate every three minutes with no return. Which plan fits those directions?',
    ['Budget within each station, record the required observations and answers, and move when called.','Use the web app’s 35-minute first pass before rotating.','Return to earlier specimens whenever a question is difficult.','Assume the older test’s directions override this invitational.'],0,
    'Follow the current test’s directions within the event rules. A whole-paper practice strategy cannot override an explicit station rotation.')],
  [('Science Olympiad: Rocks and Minerals',RULES,'Read the current Division B rules first. Historical practice resources illustrate formats, not additional current rules.')]))
 add_visuals(lessons)
 payload={'revision':REVISION,'units':[{'slug':s,'title':t,'summary':d,'lessons':ls} for s,t,d,ls in UNITS],
  'lessons':lessons,'assurance':'AI-authored application lessons; no human SME approval or empirical difficulty calibration asserted.',
  'preservation':'Existing lesson IDs, immutable versions and progress remain intact. New application lessons have new IDs.'}
 baseline=ROOT/'output/rm-course-revamp-2026-11-29/before.json'
 if baseline.exists():
  import copy
  prior=next(l for l in json.loads(baseline.read_text())['lessons'] if l['slug']=='station-strategy-and-documentation')
  historical=copy.deepcopy(prior['version']['content'])
  historical[0]['heading']='A historical station format — not universal rules'
  historical[0]['body']=('This lesson analyzes the cited historical station papers. The example’s station count and timing are not universal. '
   'The 2027 Division B rules use rotation where possible, with announced station times. During rotation participants may not '
   'return to stations, but may change earlier responses while at other stations. Follow those rules and your test’s directions. '
   'The web app uses a whole-paper timer; it does not establish a tournament rotation schedule.')
  for block in historical:
   if block['type']=='checkpoint':
    field='question' if 'question' in block else 'prompt'
    block[field]='In the historical station format described in this lesson: '+block[field]
   if block.get('heading')=='What a Rocks and Minerals Station Demands':
    block['heading']='What the historical rotation required'
    block['body']='This cited paper used rotating stations. The 2027 rules use rotation where possible; the supervisor announces station lengths. A whole-paper test need not reproduce this historical schedule.'
    block['cards']=[
     {'name':'Example: station timing','cue':'An announced schedule','detail':'The cited national example used 3 minutes at each of 16 stations. Those numbers describe that paper, not a universal 2027 format.'},
     {'name':'During a rotation','cue':'Move when called','detail':'In a rotating test, follow the announced movement schedule. Do not linger at a physical station after time is called.'},
     {'name':'During a rotation: no return','cue':'Keep usable evidence notes','detail':'The 2027 rules prohibit returning to stations during rotation, but allow editing earlier responses while at other stations.'},
     {'name':'Follow assigned point values','cue':'Accuracy and completeness','detail':'Current scoring can assign points by question or section. Supported answers and complete responses earn those points; the number of questions alone does not measure available marks.'}]
   if block.get('heading')=='What Counts as Compact Evidence?':
    for card in block['cards']:
     if card['name']=='Testing evidence':
      card['detail']='The historical station supplied copper and glass scratch references, plus a streak plate. A streak plate primarily tests powder color; use its hardness only when the station directs a suitable scratch comparison. That station forbade scratching specimens against each other.'
     if card['name']=='Observation evidence':
      card['detail']='The historical paper asked about fracture, luster and growth forms, and also included some extra topics. Use the 2027 scope for what to study; an old Division C paper does not extend Division B requirements.'
     if card['name']=='Reaction clue':
      card['detail']='Use written or supplied descriptions of acid reactions, such as strong reaction or a weak reaction enhanced by powdering. Under the 2027 rules HCl is not used or provided; do not bring or perform an acid test.'
   if block.get('heading')=='Recovery When the First Hypothesis Fails':
    block['steps'][2]='Use the supplied copper/glass scratch references and the streak plate for its stated purpose, exactly as directed. In this historical example, do not scratch minerals against each other or test the point of specimen D.'
   if block['type']=='steps':block['heading']='Historical rotation: '+block['heading']
   if block['type']=='summary':
    block['points'][0]='When the test uses a physical rotation, move at the announced time. The historical example’s station count and duration are not universal.'
    block['points'][-1]='Under 2027 rotation rules, do not return to stations; you may edit earlier responses while at other stations.'
  payload['historical_revision']={'slug':prior['slug'],'expected_version':prior['current_version'],
   'title':'Historical station strategy: follow your current test directions',
   'summary':'A historical example with its own station count and times. Under 2027 rotation rules, do not return to stations; earlier responses may be edited at other stations.',
   'blocks':historical,'citations':prior['version']['citations']+[{'title':'Science Olympiad: current Rocks and Minerals rules','url':RULES,'locator':'2027 Division B manual, sections 3b and 3g'}],'estimated_minutes':prior['estimated_minutes']}
 FOLDER.mkdir(parents=True,exist_ok=True)
 (FOLDER/'course.json').write_text(json.dumps(payload,indent=2,ensure_ascii=False)+'\n')
 return payload


def add_visuals(lessons):
 """Draw original training diagrams. No exam figure or numerical record is copied."""
 import matplotlib
 matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 from matplotlib.patches import Circle, Polygon, Rectangle
 import numpy as np
 folder=ROOT/'app/static/media/rocks-and-minerals-course-2027'
 folder.mkdir(parents=True,exist_ok=True)
 fig,axes=plt.subplots(1,4,figsize=(12,3.5))
 for ax,label in zip(axes,'ABCD'):
  ax.set(xlim=(0,1),ylim=(0,1),aspect='equal');ax.axis('off');ax.set_title(label,fontweight='bold')
 for angle in np.linspace(.2,2.8,13):
  axes[0].plot([.5,.5+.43*np.cos(angle)],[.15,.15+.7*np.sin(angle)],color='#215847',lw=2)
 for x,y,r in [(.28,.4,.2),(.52,.35,.21),(.7,.48,.2),(.47,.64,.22)]:
  axes[1].add_patch(Circle((x,y),r,fc='#b4c9bf',ec='#215847',lw=2))
 for dy in [0,.06,.12]:
  axes[2].add_patch(Polygon([[.1,.3+dy],[.72,.15+dy],[.9,.42+dy],[.28,.57+dy]],fc='#d5dfdc',ec='#215847'))
 axes[3].add_patch(Polygon([[.2,.2],[.65,.2],[.65,.65],[.2,.65]],fc='#c4b577',ec='#695e2b',lw=2))
 axes[3].add_patch(Polygon([[.2,.65],[.4,.82],[.85,.82],[.65,.65]],fc='#e6dcaa',ec='#695e2b',lw=2))
 axes[3].add_patch(Polygon([[.65,.2],[.85,.37],[.85,.82],[.65,.65]],fc='#a39149',ec='#695e2b',lw=2))
 for y in np.linspace(.28,.58,6):axes[3].plot([.24,.61],[y,y],color='#695e2b',lw=1)
 fig.text(.5,.02,'Original habit and surface-feature schematics — no scale or mineral identity implied',ha='center',fontsize=10)
 fig.tight_layout(rect=(0,.07,1,1));fig.savefig(folder/'growth-forms.png',dpi=150);plt.close(fig)
 fig,ax=plt.subplots(figsize=(8,5));ax.set(xlim=(0,8),ylim=(-.6,3.5));ax.axis('off')
 for y,color,description in [(0,'#d2b48c','Rounded gravel above an erosional base'),(1,'#edd8a8','Cross-bedded sand'),(2,'#b3bba3','Mud with root traces and mudcracks')]:
  ax.add_patch(Rectangle((.6,y+.1),2,1,fc=color,ec='#384b43',lw=2));ax.text(2.9,y+.55,description,va='center',fontsize=11)
 for x in np.linspace(.8,2.2,5):ax.plot([x,x+.3],[1.15,2.05],color='#9f7e40')
 for x,y in [(.9,.4),(1.4,.5),(2,.45)]:ax.add_patch(Circle((x,y),.15,fc='#9b846c',ec='#384b43'))
 ax.annotate('UP',xy=(.2,3),xytext=(.2,.4),arrowprops={'arrowstyle':'->'},ha='center')
 ax.text(4,-.4,'Synthetic upright section; not to scale.\nBed durations are unknown.',ha='center',fontsize=10)
 fig.tight_layout();fig.savefig(folder/'depositional-record.png',dpi=150);plt.close(fig)
 def asset(filename,alt):
  path=folder/filename
  return {'url':'/static/media/rocks-and-minerals-course-2027/'+filename,'alt':alt,
          'label':'Original course exercise','attribution':'Fieldstone; original schematic','license':'Project-owned',
          'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
 habit=next(l for l in lessons if l['slug']=='bridge-habits')
 image=asset('growth-forms.png','Four schematic forms labeled A–D. Describe the visible arrangement and shape; these are not mineral identifications.')
 habit['blocks'].insert(2,{'type':'image_gallery','heading':'Describe the forms before naming a mineral',
  'body':'A–D are growth-form schematics. Try describing each before the next section. They do not show cleavage tests.', 'images':[image]})
 habit['blocks'].insert(-2,check('bridge-habits',3,'In the course figure A–D, which description best fits B?',
  ['Botryoidal: a rounded grape-like aggregate surface','Cubic: a single cube-shaped crystal','Acicular: isolated long needles','Striated: parallel grooves on a flat crystal face'],0,
  'B shows rounded overlapping lobes, a botryoidal surface. The schematic establishes a habit description, not a unique mineral.'))
 habit['blocks'][-3]['images']=[image]
 sediment=next(l for l in lessons if l['slug']=='bridge-sedimentary')
 sediment['blocks'].insert(3,{'type':'image_gallery','heading':'Read the upright section',
  'body':'Use this original record for the written exercise that follows. Read from the base upward; the bed durations are not given.',
  'images':[asset('depositional-record.png','Upright synthetic section: erosional base and rounded gravel, cross-bedded sand, then mud with roots and mudcracks. Not to scale.')]})


if __name__=='__main__':
 p=build()
 print(json.dumps({'units':len(p['units']),'new_lessons':len(p['lessons']),'mapped_lessons':sum(len(u['lessons']) for u in p['units'])}))
