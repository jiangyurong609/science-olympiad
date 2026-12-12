"""Curate 72 overlapping lessons into 16 core lessons; retain originals as references.

Builds a reviewable specification only. No database writes. References are deliberate
lookups, not additional required chapters. No grade/rank fields from the old specimen
property generator are used to author teaching or keys.
"""
import copy,hashlib,json,re
from pathlib import Path
from scripts.build_rm_course_bridge import cards,check,lesson,RULES,MINERALS,IGNEOUS,SEDIMENTARY,METAMORPHIC

ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/'data/review/rm-condensed-course-2026-11-29'
REVISION='rm-condensed-20261129'

HABITS=[
 ('Acicular','Slender needle-like crystals.'),('Bladed','Elongated crystals flattened like blades.'),
 ('Botryoidal','Rounded, grape-like lobes forming an aggregate surface.'),('Cubic','External crystals with six square faces.'),
 ('Dendritic','Branching, tree-like growth.'),('Dodecahedral','A twelve-faced external form; garnet commonly shows a rhombic dodecahedron.'),
 ('Doubly terminated','A crystal with developed terminations at both ends.'),('Druzy','A coating of numerous small crystals.'),
 ('Geodic','Crystals lining a hollow cavity.'),('Hexagonal','Six-sided external outline; appearance alone does not establish a crystal system.'),
 ('Hopper','A stepped or hollow-faced crystal whose edges outgrow its face centers.'),('Massive','No distinct external crystal outlines visible; it may still be crystalline internally.'),
 ('Micaceous','An aggregate of thin, mica-like sheets.'),('Octahedral','An eight-faced external form, commonly two square pyramids joined base to base.'),
 ('Pisolitic','An aggregate of rounded, pea-sized grains.'),('Prismatic','An elongated crystal with roughly parallel long faces.'),
 ('Radiating','Crystals extending outward from one or more centers.'),('Rosette','Plate- or blade-like crystals arranged like petals.'),
 ('Stalactitic','Elongated, pendant or drip-like growth.'),('Twinning','An oriented intergrowth of two or more crystals, not just any accidental contact.'),
 ('Tabular','A broad, flat individual crystal, with two dimensions much greater than its thickness.')]

def definitions(heading,items):return cards(heading,[(n,'',d) for n,d in items])

FOUNDATIONS={
 'evidence':[
  definitions('The observations that matter',[
   ('Mineral or rock?','A mineral is a naturally occurring inorganic solid with definite composition and ordered crystalline structure. A rock is a naturally occurring solid mass of mineral, mineraloid or organic matter; one mineral can dominate a rock.'),
   ('Color, luster and streak','Color can vary with impurities; luster describes reflected light. Streak is powder color, not a scratch groove. A specimen harder than the streak plate may scratch the plate rather than leave its own powder.'),
   ('Cleavage and fracture','Cleavage repeats along crystallographic weak directions; parallel faces count as one direction, not two. Compare the angles between directions. Fracture is breakage outside those planes, such as conchoidal or uneven surfaces. External growth faces are not automatically cleavage.'),
   ('Diaphaneity and tenacity','Transparent transmits a clear image; translucent transmits light without a clear image; opaque blocks it. Brittle material breaks, malleable material flattens, sectile material cuts into shavings, flexible material bends, and elastic material returns to shape after bending.')]),
  definitions('Hardness and supplied special properties',[
   ('The Mohs references','Talc 1, gypsum 2, calcite 3, fluorite 4, apatite 5, orthoclase 6, quartz 7, topaz 8, corundum 9, diamond 10. This is an ordinal scale, not equal steps or hardness ratios. Typical fingernail ≈2.5 and glass ≈5.5 are approximate references, not precision instruments.'),
   ('Acid, fluorescence and magnetism','Interpret a supplied acid reaction; HCl is not used or provided in this event. Fluorescence is light emitted under suitable excitation, often UV; it is not the same as ordinary color. Magnetic response may help discriminate, but is not unique to one mineral.'),
   ('Smell and taste','The rules include these properties but prohibit taste tests. Use supplied information; never lick a specimen. Pure sulfur is odorless; rotten-egg odor belongs to hydrogen sulfide, not native sulfur.'),
   ('Optical, electrical and radioactive evidence','Double refraction can produce doubled images in suitable transparent calcite. Piezoelectric materials such as quartz develop charge under mechanical stress. Radioactivity reflects unstable nuclei; use supplied observations, not improvised testing.')])],
 'habits':[definitions('The 21 forms on the list',HABITS)],
 'chemistry':[
  definitions('Read formulas, families and groups',[
   ('Formula → composition','CaCO3 means calcium, carbon and oxygen in a 1:1:3 ratio. A formula describes composition; atomic arrangement also controls properties. Solid-solution groups can allow substitution within structural limits.'),
   ('Non-silicate families','Native elements include copper and sulfur; sulfides include pyrite FeS2 and galena PbS; oxides include hematite Fe2O3 and magnetite Fe3O4. Carbonates contain CO3; sulfates SO4; phosphates PO4; halides are halogen salts. Ulexite is a hydrated borate.'),
   ('Silicate groups','Silicate structures are built from silicon-oxygen tetrahedra. Olivine and garnet have isolated tetrahedra; pyroxenes have single chains, amphiboles double chains, micas sheets, and feldspars/quartz frameworks. Beryl and tourmaline have ring structures; similar structural groups can contain different species.'),
   ('Polymorphs versus varieties','Calcite/aragonite, orthoclase/microcline, diamond/graphite and the Al2SiO5 minerals kyanite/andalusite/sillimanite illustrate different structures at the same composition. Ruby/sapphire are varieties of corundum; a color change need not mean a new species.')]),
  definitions('Formation mechanisms and environments',[
   ('Melt crystallization','Minerals grow as magma cools. Composition, temperature and reaction/separation history affect which minerals form; Bowen’s series is developed in the igneous lesson.'),
   ('Hydrothermal and precipitation','Hot fluids may transport dissolved components and deposit minerals in veins as conditions change. Precipitation from other waters also occurs; a mineral name alone does not identify fluid temperature or a unique setting.'),
   ('Evaporation and weathering','Evaporation can concentrate dissolved ions enough to precipitate evaporites such as gypsum and halite. Chemical weathering can alter earlier minerals and form clays or residual oxide/hydroxide concentrations.'),
   ('Metamorphic growth','Heat, pressure and reactive fluids can produce new minerals in solid rock. Mafic assemblages, evaporite associations and metamorphic assemblages provide environmental clues, interpreted with the host rock and field context.')])],
 'igneous':[
  definitions('Seven textures and four compositions',[
   ('Texture','Phaneritic: visible interlocking crystals. Aphanitic: crystals too fine to resolve unaided. Glassy: little or no crystalline texture. Vesicular: preserved gas cavities. Porphyritic: larger crystals in a finer groundmass. Pyroclastic: fragmental volcanic material. Pegmatitic: exceptionally coarse crystals, commonly in volatile-rich late magmatic settings.'),
   ('Composition','Felsic rocks commonly contain quartz and alkali feldspar; intermediate assemblages commonly include plagioclase with amphibole or pyroxene; mafic rocks commonly contain pyroxene, calcium-rich plagioclase and sometimes olivine; ultramafic examples are dominated by Mg-Fe silicates such as olivine and pyroxene.'),
   ('Bowen’s reaction series','In a suitable cooling magma the discontinuous branch runs olivine → pyroxene → amphibole → biotite; plagioclase changes from calcium-rich toward sodium-rich. Alkali feldspar, muscovite and quartz may form later where composition permits. Not every magma produces every mineral.'),
   ('Setting and formation','A batholith is a large intrusive body; lava flows solidify erupted lava; pyroclastic deposits accumulate volcanic fragments. Basalt is characteristic of mid-ocean ridges; andesite/diorite commonly occur at subduction-related arcs; granite can develop in convergent continental settings. A specimen alone does not uniquely prove a plate boundary.')])],
 'sedimentary':[
  definitions('Describe sediment before inferring its setting',[
   ('Three origins','Clastic rocks contain fragments; chemical rocks form by precipitation; biochemical/organic rocks involve accumulated biological material. Name the essential material as well as the origin: quartz sand, carbonate shells, evaporite salts or plant-derived carbon.'),
   ('Grain-size ladder','Approximate Wentworth boundaries in mm: clay below 1/256; silt 1/256–1/16; sand 1/16–2; granules 2–4; pebbles 4–64; cobbles 64–256; boulders above 256. Higher flow energy can transport coarser particles, but cohesion, density and flow conditions also matter.'),
   ('Sorting and rounding','Sorting is the spread of grain sizes; rounding describes grain-edge shape. Transport and reworking can modify both. Neither is a unique environment or exact travel-distance meter.')]),
  definitions('Structures and settings: combine clues',[
   ('Structures','Plane bedding records layered deposition. Cross-bedding records migrating bedforms. Symmetric ripples often fit oscillatory flow; asymmetric ripples commonly fit directed flow. Mudcracks can record drying/exposure. Normal graded bedding is coarser below and finer above, commonly fitting waning transport. Tracks and trails record organism activity; none of these alone fixes a unique age or location.'),
   ('Alluvial fan, river and delta','Alluvial fans commonly accumulate coarse, variably sorted sediment where flow leaves steep terrain. Channels transport and rework gravel/sand; floodplains accumulate finer overbank sediment. Deltas form where a river enters standing water and can contain several linked environments.'),
   ('Lake, swamp and wind','Lakes commonly accumulate finer sediment in quieter areas; margins can be coarser. Swamps can preserve plant-rich peat that may become coal after burial. Wind commonly sorts sand into dunes or transports fine dust; contextual evidence distinguishes a dune from other sorted sand.'),
   ('Beach, shelf and deep marine','Waves can rework beach sand/gravel. Shallow marine shelves include clastic and carbonate environments depending on sediment supply and conditions. Deep marine areas may accumulate fine sediment and event deposits such as graded beds; deep water is not always low-energy deposition.')])],
 'metamorphic':[
  definitions('Protoliths, fabrics and mineral assemblages',[
   ('Common transformations','Shale can become slate, phyllite or schist; suitable sandstone can become quartzite; limestone can become marble; peridotite can become serpentinite; basalt or gabbro can become amphibolite. These are typical relationships, not a rule that every specimen has one uniquely identifiable parent.'),
   ('Fabrics','Slaty cleavage, schistosity and gneissic banding are metamorphic fabrics. Sedimentary bedding is a different structure. Interlocking grains can occur in both foliated and non-foliated metamorphic rocks.'),
   ('Minerals and setting','Garnet, corundum, kyanite, staurolite, epidote, andalusite, sillimanite and chlorite can grow in composition-appropriate metamorphic rocks. Contact heating near an intrusion and regional deformation/heating produce different field patterns. Use assemblages and context, not one mineral as an exact thermometer.'),
   ('Low, medium and high grade','Grade describes metamorphic intensity. Chlorite commonly indicates lower grade in suitable aluminous rocks; sillimanite commonly indicates higher-temperature conditions. Garnet or staurolite can help interpret intermediate-to-higher-grade assemblages, depending on composition and pressure. Muscovite can persist over a broad range. These are conditional patterns, not seven universal steps.')])],
 'cycle':[
  definitions('Connect a useful property to an application',[
   ('Ores and industry','Galena is an important lead ore; hematite and magnetite are iron ores; copper and copper-bearing ores supply electrical/construction uses. Whether a deposit is economic also depends on concentration, extraction and context, not just the presence of one mineral.'),
   ('Manufacturing, medicine and electronics','Gypsum is used in plaster products including casts; silica-rich materials contribute to glass; graphite conducts electricity and is used in electrodes. Quartz’s piezoelectric behavior is useful in frequency-control devices. These links require a specific useful property or composition.'),
   ('Construction, agriculture and fuels','Granite and other suitable durable rocks are used as building stone; limestone supplies lime/cement manufacture and can neutralize acidic soils. Phosphate minerals supply phosphorus for fertilizers. Coal is a fossil fuel; burial and rank affect its properties.'),
   ('Jewelry and geochronology','Gem use depends on appearance and suitable durability, with named varieties covered in the gem lesson. Zircon can incorporate uranium and preserve isotopic information; useful age interpretation requires an appropriate closed-system history and geological context.')])],
 'timed':[
  definitions('Bring the permitted tools; follow the actual format',[
   ('Team and resources','The event is for a team of up to two and approximately 50 minutes. The 2027 rules permit writing utensils, one Class II calculator, one magnifying glass, one three-ring binder, one commercially produced field guide, and one annotated National List. Do not bring rock/mineral specimens.'),
   ('During station rotation','Station times are announced. Do not return to earlier stations; earlier responses may be edited while at another station. During a rotation, binder materials stay attached except the National List. HCl and taste tests are not performed.'),
   ('Scoring and partnership','Identification receives 30–50% of available points, and rock/mineral topics should be balanced. Marks may differ by item or section. Divide observation and recording tasks, check specimen labels together, and use the actual directions rather than assuming every paper matches one historical schedule.')])],
}

ID_SPECS=[
 ('metallic','Metallic minerals: use streak, hardness and heft',
  ['photo-lab-native-elements','photo-lab-sulfides','photo-lab-oxides'],
  ['pyrite','chalcopyrite','galena','hematite','magnetite','copper'],
  [('Native elements','Copper, silver and gold are malleable metals; graphite is soft and marks paper; diamond is very hard; sulfur is a brittle nonmetal. Malleability and brittleness describe tenacity: response to deformation or breaking. Native-element classification does not imply metallic luster.'),
   ('Sulfides','Pyrite is commonly harder than chalcopyrite; galena is soft and dense with cubic cleavage; sphalerite has variable color and characteristic cleavage/luster. Heft is an informal density/specific-gravity estimate: galena feels relatively heavy for its size. Use several properties rather than brass-yellow color alone.'),
   ('Oxides','Hematite commonly has red-brown streak, while magnetite commonly shows strong magnetism and black streak. Goethite/limonite materials commonly give yellow-brown streak. Apparent metallic luster alone does not separate these.')],
  ('Two yellow candidates are pyrite (H 6–6.5, brittle) and gold (H 2.5–3, malleable). A correctly performed scratch test reports that a Mohs-5 reference does not scratch the unknown. The unknown also shatters under stress. Explain the identification.',
   ['The unknown is at least as hard as the Mohs-5 reference; among these candidates that supports pyrite over softer gold.', 'Brittle behavior also supports pyrite; gold’s malleability is different.', 'Color is compatible with both and is not the deciding evidence.']),
  [('Supplied evidence: a metallic gray unknown is strongly magnetic and leaves black streak. Candidates are magnetite, hematite and galena. Which is best supported?', ['Magnetite','Hematite','Galena','All three are equally supported'],0,'Strong magnetism with black streak best supports magnetite among these candidates.'),
   ('A yellow specimen has hardness 3.5–4 and is brittle. A student calls it gold solely from color. Which correction is strongest?', ['Gold is softer and malleable; consider chalcopyrite and use additional diagnostic evidence.','Yellow color proves gold even if hardness disagrees.','Any brittle yellow mineral must be pyrite.','Hardness cannot help distinguish metallic minerals.'],0,'The supplied hardness and brittleness contradict typical gold. Chalcopyrite is a plausible candidate, but further evidence is still needed.')]),
 ('salts','Carbonates and salts: discriminate the clear look-alikes',
  ['photo-lab-carbonates','photo-lab-halides-sulfates','photo-lab-phosphates-borates'],
  ['calcite','dolomite','halite','selenite-crystalline-gypsum','fluorite','apatite'],
  [('Carbonates','Calcite CaCO3 commonly reacts vigorously in supplied cold dilute-acid observations; dolomite CaMg(CO3)2 commonly reacts weakly as a piece and more readily when powdered. Both commonly show rhombohedral cleavage. Aragonite and calcite are polymorphs of CaCO3: the same composition in different crystal structures, not color varieties.'),
   ('Halides and sulfates','Halite NaCl commonly shows cubic cleavage; fluorite CaF2 is harder and has octahedral cleavage. Gypsum CaSO4·2H2O is soft; selenite, satin spar and alabaster are gypsum forms. Barite and celestite are sulfates with relatively high heft.'),
   ('Phosphates and borates','Apatite is the Mohs-5 reference and a phosphate source; turquoise, pyromorphite and vanadinite are other listed phosphates. Ulexite is a hydrated borate that can transmit an image through aligned fibers. Supplied chemistry or optical evidence can be decisive.')],
  ('Candidates are calcite, halite and quartz. The sample has three cleavage directions; cleavage planes from different directions intersect at non-right angles, producing rhombohedral cleavage. A written acid record reports a strong reaction. What identifies the sample?',
   ['Calcite is best supported by the combined cleavage geometry and supplied reaction.', 'Halite’s typical cubic cleavage differs; quartz lacks cleavage.', 'Interpret the written reaction. Do not perform an acid or taste test.']),
  [('A written record reports a weak reaction on an intact carbonate piece, stronger after powdering. Candidates are calcite and dolomite. Which is best supported?', ['Dolomite, with further evidence if needed','Calcite is proved by any acid response','Neither can be carbonate','A taste test is required'],0,'That supplied pattern commonly supports dolomite. It is not permission to perform the test.'),
    ('A clear mineral is scratched by a fingernail and has supplied formula CaSO4·2H2O. Which classification fits?', ['Gypsum, a sulfate','Calcite, a carbonate','Halite, a halide','Fluorite, a halide'],0,'The hydrated calcium sulfate formula and low hardness support gypsum. Transparency alone would not identify it.')]),
 ('quartz','Quartz and feldspars: compare structure and breakage',
  ['photo-lab-quartz-crystals','photo-lab-quartz-microcrystalline','photo-lab-feldspars'],
  ['rock-crystal','amethyst','agate-chalcedony','orthoclase-feldspar','albite','labradorite'],
  [('Quartz varieties','Quartz SiO2 has hardness 7 and no cleavage. Rock crystal, milky, rose, smoky, amethyst and citrine are named varieties. Agate/chalcedony and jasper are microcrystalline materials; color and texture support variety descriptions with context.'),
   ('Feldspar group','Feldspars commonly have hardness about 6 and two cleavage directions near 90°. Plagioclase is a Na–Ca series; albite is the Na end member and labradorite an intermediate member. Orthoclase is a potassium feldspar. Plagioclase may show cleavage-face striations; absence in a photo does not rule it out.'),
   ('Limits of appearance','Labradorescence is useful when visible, but a polished surface or illumination can hide it. Opal is hydrated silica lacking quartz’s long-range crystalline structure; it is a mineraloid, not a crystalline quartz variety. Do not infer an unobservable property from a label-free photograph.')],
  ('A pink mineral could be rose quartz or potassium feldspar. The supplied record shows two cleavage directions near 90° and hardness about 6. Explain the choice.',
   ['Among the stated alternatives, the cleavage and hardness support potassium feldspar over rose quartz.', 'Rose quartz shares the color but would normally have hardness 7 and no cleavage.', 'These tests establish feldspar more generally; distinguishing potassium feldspar from plagioclase would require further evidence if both were candidates.']),
  [('Two colorless samples have supplied hardness 7/no cleavage and hardness 6/two cleavage directions near 90°. Which pairing fits?', ['Quartz, then feldspar','Feldspar, then quartz','Both must be calcite','Both must be the same quartz variety'],0,'Hardness together with breakage separates the typical quartz and feldspar records.'),
   ('A specimen is identified independently as hydrated amorphous silica. Which statement is best?', ['It fits opal, a mineraloid; do not classify it as crystalline quartz.','It must be quartz because it contains silicon.','It is a feldspar because it contains oxygen.','It cannot occur naturally because it is amorphous.'],0,'Opal is a natural hydrated silica mineraloid. Silica chemistry alone does not establish quartz structure.')]),
 ('silicates','Other silicates: connect structure to diagnostic properties',
  ['photo-lab-pyroxene-amphibole','photo-lab-micas-clays','photo-lab-garnets-index-silicates','photo-lab-other-silicates'],
  ['augite','hornblende','muscovite-mica','biotite','garnet','kyanite'],
  [('Chains and sheets','Single-chain pyroxenes such as augite commonly cleave near 90°; double-chain amphiboles such as hornblende near 56°/124°. Chain arrangement and bonding affect these geometries. Weak bonding between mica sheets permits dominant basal cleavage; thin mica sheets can be elastic. Talc is very soft; kaolinite is a clay.'),
   ('Isolated tetrahedra and rings','Olivine, garnet and topaz have isolated silicate units. Garnet typically lacks cleavage, while topaz has strong basal cleavage: structural category alone does not fix every property. Kyanite and staurolite have useful forms/properties in suitable samples. Beryl and tourmaline are ring silicates but have different formulas and diagnostics.'),
   ('Use the full list selectively','Epidote, zircon, wollastonite, rhodonite, sodalite, prehnite, stilbite, apophyllite, willemite, dioptase and chrysocolla require their own diagnostic records. The specimen references contain the listed examples; learn unfamiliar ones in small groups, then use an unlabeled drill.')],
  ('Two dark minerals have supplied cleavage angles 90° and 56°/124°. Candidates are augite and hornblende. Explain the pairing without relying on color.',
   ['The near-right-angle specimen supports augite, a pyroxene.', 'The 56°/124° specimen supports hornblende, an amphibole.', 'Both may be dark; the supplied cleavage geometry is more discriminating.']),
  [('A sheet-like specimen splits along one dominant plane and the thin sheets spring back after bending. Which property combination is described?', ['Basal cleavage and elastic tenacity','Conchoidal fracture and malleability','Cubic cleavage and brittle behavior','No cleavage and sectility'],0,'The breakage direction is cleavage; springing back describes elasticity, a separate mechanical property.'),
   ('A dark specimen has no cleavage and a dodecahedral external form. Why is a garnet identification still a hypothesis rather than universal proof?', ['Habit and absence of cleavage help, but chemistry and other diagnostics may be needed.','Every dodecahedron has cubic cleavage.','A dark color fixes the garnet species.','All silicates have the same formula.'],0,'Garnets commonly show these features, but a full identification uses a compatible diagnostic combination and the appropriate List entry.')]),
 ('gems','Gem varieties, pearl and amber',
  ['photo-lab-gems-beryl-spodumene','photo-lab-gems-corundum-olivine-organic'],
  ['emerald-beryl','aquamarine-beryl','kunzite-spodumene','ruby-corundum','sapphire-corundum','amber'],
  [('The specified varieties','Beryl: emerald, aquamarine, morganite. Spodumene: kunzite, hiddenite. Olivine: peridot. Corundum: ruby and sapphire. Learn the mineral first, then the variety required by the List or task.'),
   ('Composition and color','Corundum is Al2O3; ruby’s red color is commonly associated with chromium. Emerald is a green beryl variety commonly colored by chromium and/or vanadium. Trace elements and defects can change color without changing the essential species; color alone does not establish all variety names.'),
   ('Organic gem materials','Pearl is a biogenic composite containing calcium carbonate mineral matter and organic components; a pearl is not one mineral species. Amber is fossil resin, not a crystalline mineral. Gem use does not override the mineral definition.')],
  ('A report identifies a red stone as corundum with chromium-related color. Explain the name and why a green glass imitation could not be identified as emerald from color alone.',
   ['The supplied corundum identity and red chromium-related color support ruby.', 'Emerald must be a suitable beryl variety, not simply any green material.', 'Mineral identity requires compatible composition/structure and diagnostic evidence.']),
  [('Which pair consists of varieties of the same mineral?', ['Kunzite and hiddenite','Emerald and ruby','Peridot and sapphire','Pearl and amber'],0,'Kunzite and hiddenite are varieties of spodumene. The other pairs are different species or organic materials.'),
   ('A student says a pearl must be one mineral because it is a gem. Which correction is best?', ['Gem is a use category; pearl is a biogenic composite containing mineral and organic material.','Every jewelry material is one mineral species.','Pearl and amber are identical silica crystals.','Anything containing minerals is itself one mineral species.'],0,'A useful material can contain minerals without being a single mineral species, and gem use is not a mineral-definition test.')]),
 ('igneous-id','Identify igneous rocks using two axes',
  ['photo-lab-intrusive-igneous','photo-lab-extrusive-igneous'],
  ['granite-igneous','rhyolite-igneous','diorite-igneous','andesite-igneous','gabbro-igneous','basalt-igneous'],
  [('Composition pairs','Granite/rhyolite are felsic equivalents; diorite/andesite intermediate; gabbro/basalt mafic. Typical intrusive members are coarser, extrusive members finer. Peridotite is ultramafic; syenite is commonly alkali-feldspar-rich and relatively quartz-poor.'),
   ('Texture exceptions and names','Obsidian is volcanic glass; pumice and scoria are highly vesicular volcanic materials with different typical compositions/appearance. Tuff is consolidated volcanic ash; tuff-breccia includes coarser fragments. Pegmatite names an exceptionally coarse texture and does not fix one chemical composition.'),
   ('What a photograph cannot prove','Fine-grained composition may need supplied mineral/chemical data. Vesicles record gas bubbles, not a unique silica percentage. A diagram of a batholith, lava flow or pyroclastic deposit supplies setting evidence beyond a specimen photo.')],
  ('Among the listed rock names, compare a coarse-grained phaneritic sample with visible interlocking pyroxene and plagioclase and supplied mafic composition, with a fine-grained extrusive mafic rock.',
   ['The coarse mafic sample supports gabbro; the fine-grained mafic lava supports basalt.', 'The composition is similar while typical cooling texture differs.', 'The supplied mineral/composition record is needed; dark color alone is insufficient.']),
  [('A known extrusive intermediate rock has fine groundmass. Which name fits best?', ['Andesite','Diorite','Granite','Peridotite'],0,'Intermediate composition plus the supplied extrusive setting supports andesite.'),
   ('An exceptionally coarse feldspar-quartz rock is described as pegmatitic. What does the term establish?', ['A texture; additional evidence establishes composition and history.','Exactly 70% silica in every specimen','A pyroclastic deposit in every setting','A sedimentary origin because crystals are large'],0,'Pegmatitic describes exceptionally coarse crystal size, not a universal exact composition.')]),
 ('sedimentary-id','Identify sedimentary rocks by material and texture',
  ['photo-lab-clastic-sedimentary','photo-lab-carbonate-rocks','photo-lab-evaporite-silica-iron','photo-lab-coal-bauxite'],
  ['conglomerate-sedimentary','arkose','sandstone-sedimentary','coquina','chert-sedimentary','bituminous-coal'],
  [('Clastic names','Conglomerate has rounded gravel clasts; breccia angular gravel clasts; sandstone sand-sized grains; shale fine sediment with fissility. Quartz sandstone is quartz-rich, arkose feldspar-rich, and greywacke commonly has appreciable fine matrix. Use the stated proportions/context rather than an unseen composition.'),
   ('Carbonate textures','Limestone is calcite-rich: fossiliferous limestone has visible fossils, coquina abundant shell fragments, chalk very fine biogenic carbonate, oolitic limestone coated rounded grains, and travertine commonly precipitated carbonate. Dolostone is dolomite-rich. A supplied reaction alone does not name every variety.'),
   ('Other chemical and biological materials','Rock salt and rock gypsum are evaporites. Chert is microcrystalline silica; diatomite is silica-rich from diatom remains. Banded iron formation contains iron-rich layers; bauxite is a weathering-derived aluminum-rich material. Lignite → bituminous coal → anthracite is increasing coal rank; anthracite is commonly classed metamorphic.')],
  ('Two rocks have gravel-sized clasts: one rounded, one angular. Explain the names and one limit on the inferred history.',
   ['Rounded gravel supports conglomerate; angular gravel supports breccia.', 'Roundness can reflect abrasion, initial shape and recycling.', 'Do not convert that contrast into an exact transport distance or unique depositional environment.']),
  [('Supplied evidence identifies a fine white rock as silica-rich diatom remains with no carbonate reaction. Which name fits?', ['Diatomite','Chalk','Coquina','Rock gypsum'],0,'Diatomite is silica-rich biogenic material; chalk and coquina are carbonate materials, while gypsum is a sulfate.'),
   ('A rock is dominated by loosely cemented visible shell fragments. Which texture-specific limestone name fits best?', ['Coquina','Chalk','Oolitic limestone','Travertine'],0,'Coquina is characterized by abundant shell fragments. The other names imply different characteristic textures or processes.')]),
 ('metamorphic-id','Identify metamorphic rocks without a grade ladder',
  ['photo-lab-foliated-metamorphic','photo-lab-non-foliated-metamorphic'],
  ['slate-metamorphic','phyllite-metamorphic','garnet-schist','gneiss-metamorphic','marble-metamorphic','quartzite-metamorphic'],
  [('Foliated comparisons','Typical slate is fine and dull with slaty cleavage; phyllite has a silky mica sheen and often wavier foliation; schist has conspicuous aligned minerals; gneiss has compositional banding. Garnet schist can also be a mica schist. These names do not define a universal numbered grade.'),
   ('Non-foliated and composition-led names','Marble is recrystallized carbonate, commonly from limestone; quartzite is quartz-rich and commonly from sandstone. Amphibolite commonly contains amphibole and plagioclase. Serpentinite is serpentine-rich and commonly derived from ultramafic rock. Talc-rich schist/soapstone is soft with variable fabric.'),
   ('Use the discriminating clue','Supplied carbonate reaction helps distinguish marble from quartzite; mineral assemblages and context help distinguish amphibolite from dark igneous rocks. Interlocking grains can occur with or without foliation, and sedimentary bedding is not slaty cleavage.')],
  ('Two pale interlocking metamorphic rocks are identified as carbonate-rich and quartz-rich by supplied analysis. Explain their names and why pale color is insufficient.',
   ['The carbonate-rich rock supports marble; the quartz-rich rock supports quartzite.', 'Both may look pale and granular, so color is not decisive.', 'Composition and a suitable supplied reaction/hardness record discriminate; do not perform acid tests.']),
  [('A fine metamorphic rock has supplied silky mica sheen and wavy foliation. Among slate, phyllite and gneiss, which is best supported?', ['Phyllite','Slate','Gneiss','Color alone makes all equally certain'],0,'The supplied sheen and wavy fine foliation best support typical phyllite, without assigning a universal numerical grade.'),
   ('A garnet-bearing mica schist is reported. Which interpretation is sound?', ['Garnet schist and mica schist can describe overlapping features of the same rock.','The report is impossible because these categories never overlap.','Garnet proves an exact temperature without composition/context.','All garnet-bearing rocks have the same protolith.'],0,'Garnet describes a constituent; mica-rich schistosity describes the matrix/fabric. Assemblage and context are needed for grade and protolith interpretations.')]),
]

WRITTEN={
 'metallic':('Two gray-black specimens have supplied records: A gives red-brown streak and weak magnetic response; B gives black streak and strong magnetism. Candidates are hematite, magnetite and galena. Identify A and B, explain why surface color is weak evidence, and name a shared resource use.',
 ['A: hematite, supported by the red-brown streak.', 'B: magnetite, supported by black streak and strong magnetic response.', 'Different minerals can share gray-black color, and impurities, alteration or lighting can change apparent color. Streak and magnetic response discriminate better here.', 'Both supply iron for iron/steel production; identifying them alone does not establish an economic deposit.']),
 'salts':('Two clear candidates are supplied: A is scratched by a fingernail and has formula CaSO4·2H2O; B has hardness 4 and four cleavage directions. Candidates are gypsum, halite and fluorite. Identify both, distinguish the observations from color, and explain how to use an acid clue legally.',
 ['A: gypsum; supplied hydrated calcium sulfate composition and low hardness support it.', 'B: fluorite; hardness 4 and octahedral cleavage (four directions) support it.', 'Color or apparent clarity is not sufficiently diagnostic: several candidates can be clear. Supplied formula, hardness and cleavage are more useful here.', 'Interpret only a written/supplied acid result; HCl is not used or provided and taste tests are prohibited.']),
 'quartz':('Two purple specimens have independent analyses: A is crystalline SiO2, hardness 7, with no cleavage; B is CaF2, hardness 4, with four cleavage directions. Name each mineral, state the usual purple-quartz variety name, and explain why color alone would fail.',
 ['A is quartz; the usual purple variety is amethyst.', 'B is fluorite, consistent with CaF2, hardness 4 and four cleavage directions.', 'Both may be purple, so color is shared rather than discriminating evidence.', 'The independently supplied composition, hardness and cleavage records support the identifications.']),
 'silicates':('Candidates are muscovite, biotite and garnet. A has supplied ideal formula KAl2(AlSi3O10)(OH)2, with Fe/Mg not major constituents, pale transparent elastic sheets and one dominant cleavage. B has no cleavage and dodecahedral crystals. Identify A and the best-supported group for B, distinguish cleavage from elasticity, and explain why B’s color would not determine its species.',
 ['A: muscovite, using the distinguishing ideal chemistry with basal cleavage and elastic sheets; pale color is supporting evidence, not the sole test.', 'B: garnet group, supported by the external form and lack of cleavage among these candidates.', 'Cleavage and elasticity are separate properties: one describes breakage planes, the other recovery after bending.', 'Garnet species require further compositional evidence; external form or color alone does not fix which garnet species.']),
 'gems':('Material A is fossil resin. Material B is a biogenic layered composite of calcium carbonate and organic matter. Identify each, explain why jewelry use does not make either one mineral species, and distinguish B from a sample of pure aragonite.',
 ['A is amber; fossil resin is not a crystalline mineral species.', 'B is pearl; it is a biogenic composite containing mineral and organic components.', 'Gem is a use category, not a mineral-definition criterion.', 'Pure aragonite is a CaCO3 mineral with a defined crystal structure; a whole pearl is a composite, even when it contains aragonite.']),
 'igneous-id':('Candidates are granite, rhyolite and obsidian. Both samples have independently supplied felsic composition. A has visible interlocking quartz and feldspar; B is known to be volcanic and glassy. Identify A and B, relate their textures to cooling, and explain why composition alone does not separate them.',
 ['A is granite among the candidates: coarse interlocking quartz/feldspar fit it.', 'B is obsidian among the candidates: the supplied volcanic glassy texture fits it.', 'A supports slower cooling and longer crystallization; B supports quenching with little crystal growth.', 'Both are supplied as felsic, so composition alone does not distinguish their textures or names.']),
 'sedimentary-id':('Both rocks are calcite-rich and share a supplied strong carbonate reaction. A consists mainly of visible shell fragments; B contains rounded coated grains. Identify the most suitable limestone varieties among coquina, chalk and oolitic limestone, explain the textures, and state why the reaction alone cannot distinguish them.',
 ['A: coquina, using abundant visible shell fragments.', 'B: oolitic limestone, using rounded coated grains.', 'The shell-fragment versus coated-grain texture is the discriminating observation among these candidates.', 'Both are carbonate-rich, so the shared reaction confirms compatible material but does not select the variety; interpret the written result only.']),
 'metamorphic-id':('Candidates are granite, mica schist and gneiss. A contains quartz and feldspar segregated into distinct light-dark compositional bands; B is an unbanded coarse interlocking quartz-feldspar igneous rock. Identify A and explain why its bands alone do not fix a unique metamorphic grade or protolith. Identify B and explain why coarse grain size alone, without the supplied composition and igneous context, would not establish a unique rock identity or a prior metamorphic history.',
 ['A: gneiss, using compositional banding among the supplied candidates.', 'B: granite, using the supplied igneous identity and unbanded coarse quartz-feldspar texture.', 'A’s bands support its classification, but grade needs an appropriate assemblage/context and several protoliths can produce gneiss.', 'B’s coarse grains alone do not give a unique rock name or prove prior metamorphism; the supplied composition and igneous context support granite.'])}
SUMMARIES={
 'metallic':'Separate metallic look-alikes using streak, hardness, magnetic response and tenacity.',
 'salts':'Separate clear carbonates, halides, sulfates and phosphates using compatible diagnostic evidence.',
 'quartz':'Distinguish quartz varieties from feldspars and opal using structure, hardness and breakage.',
 'silicates':'Use cleavage, structure and composition to distinguish the silicate families.',
 'gems':'Name the mineral and its specified variety; distinguish mineral gems from pearl and amber.',
 'igneous-id':'Name an igneous rock from its composition and texture, with supplied evidence where needed.',
 'sedimentary-id':'Name sedimentary rocks from their essential material, grains and characteristic textures.',
 'metamorphic-id':'Use mineral content and metamorphic fabric to identify rocks without inventing a grade ladder.'}

ORDER=['evidence','habits','chemistry','metallic','salts','quartz','silicates','gems','cycle','igneous','igneous-id','sedimentary','sedimentary-id','metamorphic','metamorphic-id','timed']
UNITS=[('identify','Read mineral evidence',ORDER[:3]),('minerals','Identify mineral families',ORDER[3:8]),
       ('rocks','Explain and identify rocks',ORDER[8:15]),('paper','Work a complete paper',ORDER[15:])]

def build():
 baseline=json.load(open(ROOT/'output/rm-condensed-course-2026-11-29/before.json'))
 old={l['slug']:l for l in baseline['lessons']};images={}
 for l in old.values():
  for b in l['version']['content']:
   for a in b.get('images',[]):
    if a.get('slug'):images.setdefault(a['slug'],copy.deepcopy(a))
 output={}
 for name,blocks in FOUNDATIONS.items():
  source=old['bridge-'+name];slug='core-2027-'+name
  content=copy.deepcopy(source['version']['content'])
  content[0].update(kicker='Core lesson',body=source['summary']+' Study the notes, follow the worked example, then write your own response before opening its model. Written work is a self-check; the knowledge checks are scored.')
  # Teach essentials once, then keep the strongest existing reasoning and transfer tasks.
  content[1:1]=blocks
  if name=='sedimentary':
   for b in content:
    if b.get('heading')=='Compare your answer with the rubric':
     b['steps'][2]='Upward history: the lower gravel and cross-bedded sand are compatible with channel deposition; overlying fine rooted, cracked mud supports a transition to floodplain/overbank accumulation with vegetation and exposure/drying.'
    if b.get('type')=='image_gallery':
     b['images']=[sedimentary_figure()]
  if name=='habits':
   for b in content:
    if b.get('type')=='property_cards' and b.get('heading')=='Shape is useful evidence, not a unique name':b['cards']=[c for c in b['cards'] if c['name']!='Use the whole list']
  content[-1]={'type':'summary','heading':'Use it on a new specimen','points':[source['summary'],'If a check was missed, explain the correction without the model. Use a related Topic Drill before your next full mock.']}
  for b in content:
   if b['type']=='checkpoint':b['id']=slug+'-'+b['id'].split('-transfer-')[-1]
  output[name]={'slug':slug,'title':source['title'],'summary':source['summary'],'blocks':content,
   'citations':copy.deepcopy(source['version']['citations']),'estimated_minutes':25 if len(blocks)>1 else 20,
   'source_lessons':[source['slug']], 'scope':name}
 for name,title,refs,photo_slugs,notes,worked,checks in ID_SPECS:
  slug='core-2027-'+name
  spec=lesson(slug,title,SUMMARIES[name],
   'Use the first three core lessons for the evidence and chemistry method.',definitions('The comparisons to remember',notes),
   worked,
   WRITTEN[name][0],WRITTEN[name][1],
   checks, [('NPS: Minerals',MINERALS,'Physical Properties: distinguish the observation from an inferred identity.') if name not in {'igneous-id','sedimentary-id','metamorphic-id'} else
    ('NPS: '+name.split('-')[0].title()+' Rocks',{'igneous-id':IGNEOUS,'sedimentary-id':SEDIMENTARY,'metamorphic-id':METAMORPHIC}[name],'Classification: connect material and texture to process.')])
  spec['blocks'][0].update(kicker='Core lesson',body=SUMMARIES[name]+' Study the labeled examples, then solve the new evidence task. Written work is self-checked; knowledge checks are scored.')
  if name in {'metallic','salts','silicates'}:
   rubric=next(b for b in spec['blocks'] if b.get('heading')=='Compare your answer with the rubric')
   rubric['steps']=[f'Criterion {i+1} (1 point): {text}' for i,text in enumerate(rubric['steps'])]
  for n in [0,3]:
   chosen=photo_slugs[n:n+3];assert all(s in images for s in chosen),chosen
   spec['blocks'].insert(2+n//3,{'type':'image_gallery','heading':'Compare the teaching specimens '+str(n//3+1),
    'body':'These are labeled examples, not blind identification questions. Lighting, surface finish and specimen variability affect appearance.',
    'images':[images[s] for s in chosen]})
  spec['blocks'][-2]={'type':'reading','heading':'Look up only the specimens you need',
   'body':'Open a family reference for additional listed specimens or for a property you could not explain. It is outside core completion.',
   'resources':[{'title':old[r]['title'].replace('Photo Lab:','Specimen reference:'),'url':'/courses/2027/rocks-and-minerals-b-2027/lesson/'+r,'note':'Optional labeled specimens, diagnostic properties and comparisons.'} for r in refs]}
  spec['blocks'][-1]={'type':'summary','heading':'Check the distinction','points':[
   'Give the specimen name, the diagnostic observation and a reason the closest alternative is less suitable.',
   'Use the full List and an unlabeled Topic Drill to learn remaining specimens; six teaching photos do not replace the full specimen list.']}
  spec['citations']=list({c['url']:c for r in refs for c in old[r]['version']['citations'] if c.get('url')}.values())+spec['citations']
  spec.update(source_lessons=refs,scope=name,estimated_minutes=18)
  output[name]=spec
 lessons=[output[n] for n in ORDER]
 for l in lessons:
  l.pop('review_status',None);l['revision']=REVISION
  # Stable IDs for every section, independent of archived lesson positions.
  for i,b in enumerate(l['blocks']):b.setdefault('id',l['slug']+'-section-'+str(i+1))
  for b in l['blocks']:
   for a in b.get('images',[]):
    a['sha256']=hashlib.sha256((ROOT/'app'/a['url'].lstrip('/')).read_bytes()).hexdigest()
    a['note']=''  # Old generator heuristics are not carried into the curated teaching captions.
    if a.get('slug')=='orthoclase-feldspar':
     a['label']='Potassium feldspar (polymorph not resolved by this photo)'
     a['alt']='Potassium feldspar teaching specimen; orthoclase versus microcline needs further evidence.'
  text=' '.join(str(b) for b in l['blocks']);l['word_count']=len(re.findall(r'\b\w+\b',text))
 # Every old specimen photograph remains available in the reference library.
 photo_refs=[l for l in baseline['lessons'] if l['slug'].startswith('photo-lab-')]
 photo_inventory=sorted({a['slug'] for l in photo_refs for b in l['version']['content'] for a in b.get('images',[]) if a.get('slug')})
 payload={'revision':REVISION,'event_slug':'rocks-and-minerals-b-2027','season':2027,
  'units':[{'slug':'condensed-'+s,'title':t,'lessons':[output[n]['slug'] for n in ns]} for s,t,ns in UNITS],
  'lessons':lessons,'archive_lesson_ids':[l['id'] for l in baseline['lessons'] if l['status']=='published'],
  'reference_photo_inventory':photo_inventory,'assurance':'AI-curated, machine checked; no human SME certification or empirical difficulty calibration asserted.',
  'before':{'lessons':72,'estimated_minutes':sum(l['estimated_minutes'] for l in baseline['lessons'] if l['status']=='published')},
  'after':{'lessons':len(lessons),'estimated_minutes':sum(l['estimated_minutes'] for l in lessons),'checks':sum(b['type']=='checkpoint' for l in lessons for b in l['blocks'])},
  'scope_map':{n:output[n]['slug'] for n in ORDER}}
 FOLDER.mkdir(parents=True,exist_ok=True);(FOLDER/'course.json').write_text(json.dumps(payload,indent=2,ensure_ascii=False)+'\n')
 return payload


def sedimentary_figure():
 """Original upright log; show the supplied erosional contact rather than implying it."""
 import matplotlib
 matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 import numpy as np
 from matplotlib.patches import Rectangle,Circle,Polygon
 fig,ax=plt.subplots(figsize=(8,5));ax.set(xlim=(0,8),ylim=(-.6,3.5));ax.axis('off')
 x=np.linspace(.6,2.6,70);contact=.25+.05*np.sin((x-.6)*13)
 ax.add_patch(Rectangle((.6,-.25),2,.55,fc='#b5a6b4',ec='#384b43'))
 coords=list(zip(x,contact))+[(2.6,1.1),(.6,1.1)]
 ax.add_patch(Polygon(coords,fc='#d2b48c',ec='#384b43',lw=2))
 ax.plot(x,contact,color='#652e24',lw=3)
 for y,color,text in [(1.1,'#edd8a8','Cross-bedded sand'),(2.1,'#b3bba3','Mud with root traces and mudcracks')]:
  ax.add_patch(Rectangle((.6,y),2,1,fc=color,ec='#384b43',lw=2));ax.text(2.9,y+.5,text,va='center',fontsize=10)
 for k in np.linspace(.8,2.2,5):ax.plot([k,k+.3],[1.16,2.04],color='#9f7e40')
 for k,y in [(.9,.6),(1.5,.65),(2.1,.6)]:ax.add_patch(Circle((k,y),.13,fc='#9b846c',ec='#384b43'))
 ax.text(2.9,.65,'Rounded gravel',va='center',fontsize=10)
 ax.annotate('Erosional contact',xy=(1.7,.25),xytext=(3.2,.15),arrowprops={'arrowstyle':'->'},fontsize=10)
 ax.text(2.9,-.22,'Older underlying bed',fontsize=10)
 ax.annotate('UP',xy=(.2,3),xytext=(.2,.3),arrowprops={'arrowstyle':'->'},ha='center')
 ax.text(4,-.55,'Synthetic upright section; not to scale. Bed durations unknown.',ha='center',fontsize=9)
 fig.tight_layout()
 path=ROOT/'app/static/media/rocks-and-minerals-course-2027/condensed-depositional-record.png'
 fig.savefig(path,dpi=150);plt.close(fig)
 return {'url':'/static/media/rocks-and-minerals-course-2027/'+path.name,'label':'Original training section',
  'alt':'Upright synthetic section: older bed cut by a wavy erosional contact, rounded gravel, cross-bedded sand, then rooted cracked mud.',
  'attribution':'Fieldstone; original schematic','license':'Project-owned','sha256':hashlib.sha256(path.read_bytes()).hexdigest()}

if __name__=='__main__':
 p=build();print(json.dumps({'before':p['before'],'after':p['after'],'reference_specimens':len(p['reference_photo_inventory'])}))
