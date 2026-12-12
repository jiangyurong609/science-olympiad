"""Faithful, UNPUBLISHED import of the owner's B086 graded Rocks & Minerals paper.

This adapter uses the established past-test question builder, but deliberately leaves the
exam in its default pending disposition: the supplied export lacks a figure, clips text,
and has an incomplete/mismatched key. It cannot publish or promote this paper.

prepare/check are local. import/rollback default to dry-run; production mutations require
--apply and SOPLAT_PROD_WRITE=1. Rollback retains all rows and uploaded source figures.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data/review/rm-b086-2026-11-28"
SPEC = OUT / "paper.json"
SOURCE_SHA = "eb9b49817789baa9ed95e42ce0373bfe99d4b001b138a5ac2b86e6083f1a0d68"
IMPORT_ID = "rm-b086-" + SOURCE_SHA[:16]
TITLE = "Rocks and Minerals B — B086 source paper (draft; key review required)"
HEADER = re.compile(r"(?m)^(\d+)\. \((\d+\.\d+) pts\)")
STOP = re.compile(r"(?m)^(?:Your Answer:|Expected Answer:|Team #:|\s*Awarded points:)")
SECTIONS = {
    1: "Section 1: Magma, Mountains, & Mayhem [65]",
    18: "Section 2: Back in Home Country [60]",
    38: "Section 3: Grace (and Transformation) Under Pressure [72]",
    56: "Section 4: Colorful Correlation is Not Always Causation [79]",
    71: "Section 5: Don’t Be a Hard Rock When You Really Are a Gem [68]",
    86: "Section 6: It’s a Race Against Time [50]",
}

# Figure pairing is explicit, including repeated references on later pages. Filenames
# identify source page and native embedded-image index, NOT replacement library images.
FIGURES = {}


def pair(numbers, *names):
    for n in numbers:
        FIGURES.setdefault(n, []).extend(names)


pair(range(1, 3), "p183-image-2.png")
pair(range(3, 6), "p183-image-1.png")
pair([6], "p183-image-1.png", "p184-image-1.png")
pair(range(8, 11), "p185-image-1.png")
pair([11], "p183-image-1.png")
pair([13], "p186-image-1.png")
pair([14, 15], "p183-image-1.png", "p186-image-2.png")
pair([16], "p183-image-1.png", "p187-image-1.png")
pair([17], "p186-image-2.png", "p187-image-1.png")
pair(range(18, 24), "p188-image-1.png")
pair([24, 25], "p189-image-1.png")
pair(range(28, 31), "p190-image-1.png")
pair([31, 32], "p191-image-1.png")
pair([35], "p192-image-1.png")
pair([36], "p192-image-2.png")
pair([37], "p192-image-2.png", "p192-image-3.png")
pair(range(38, 44), "p193-image-1.png")
pair([44], "p194-image-1.png")
pair([45], "p195-image-1.png")
pair(range(46, 51), "p195-image-2.png")
pair([56, 58, 59, 60], "p197-image-1.png")
pair(range(61, 66), "p198-image-1.png")
pair(range(66, 71), "p199-image-1.png")
pair(range(71, 82), "p200-image-1.png")
pair(range(82, 86), "p202-image-1.png")
pair([86], "p203-image-1.png")

SOURCES = {
    "nps_never_summer": "https://www.nps.gov/articles/the-formation-of-the-never-summer-range.htm",
    "nps_magma": "https://www.nps.gov/subjects/geology/igneous.htm",
    "usgs_lava": "https://www.usgs.gov/publications/transition-basaltic-lava-pahoehoe-aa-kilauea-volcano-hawaii-field-observations-and-key",
    "bowen": "https://railsback.org/Fundamentals/BowensRxnSeriesSketch07P.pdf",
    "ripening": "https://www.sciencedirect.com/science/article/pii/S0921818126000901",
    "usgs_metamorphism": "https://www.usgs.gov/faqs/what-are-metamorphic-rocks",
    "usgs_copper": "https://pubs.usgs.gov/of/2003/ofr-03-395/DESCRIPT/M/malachite_hs254.html",
    "gia_emerald": "https://www.gia.edu/gems-gemology/summer-2007-durability-testing-of-filled-emeralds",
    "gia_amber": "https://www.gia.edu/amber",
    "gia_amber_classes": "https://www.gia.edu/doc/Fall-2009-Gems-Gemology-Green-Amber-Infrared-Nuclear-Magnetic-Spectroscopy.pdf",
    "gia_sapphire": "https://www.gia.edu/gia-news-research/unstable-color-sapphires",
}

# Proposed scientific repairs are private grading metadata, never edits to the questions.
# They remain machine-reviewed proposals, not an invented official or human-approved key.
CORRECTIONS = {
    2: ("The Never Summer igneous complex supplies the park's young volcanic rocks; most park bedrock is much older granite and gneiss. Do not require a claim that all three rock types are equally represented or that the whole geographic range is exclusively igneous.", "The printed answer conflicts with Q1 and overstates the geography.", ["nps_never_summer"]),
    4: ("C is gneiss, a metamorphic rock, unlike the volcanic A/B/D specimens. It is not a product of the Never Summer volcanic eruptions. Do not claim that gneiss is impossible anywhere in the geographic range or its basement.", "The categorical NOT find at all premise is stronger than the evidence supports.", ["nps_never_summer"]),
    5: ("Ignimbrite is a pyroclastic density-current deposit, commonly tuff (B). Intermediate/silicic magmas are relatively viscous and gas-rich eruptions may be explosive; pyroclastic currents can move rapidly, which is distinct from low-viscosity lava. Rollback is retreat of a subducting slab/trench, allowing extension, mantle upwelling and melt generation; eruptive explosivity also depends on composition and volatiles.", "Printed key incorrectly calls silicic lava low viscosity and conflates lava with pyroclastic flows; inner subtotals total 8 but wrapper awards 7.", ["nps_magma"]),
    8: ("Discontinuous, high to low T: olivine, pyroxene, amphibole, biotite. Continuous: calcium-rich anorthite toward sodium-rich albite. Residual low-T phases: K-feldspar, muscovite, quartz. Upward enrichment Mg/Fe; downward Na/K/Si (Al varies by phase).", "Oligoclase is not the sodic endmember. Printed rubric totals 5, but question is worth 4.", ["bowen"]),
    10: ("As melt cools, an earlier mineral reacts with melt to produce a different stable mineral, with a different silicate structure; olivine to pyroxene to amphibole to biotite. This is a discontinuous change in mineral phase, unlike continuous plagioclase solid solution.", "Clarify mineral structure rather than a supposed universal crystal-system jump.", ["bowen"]),
    12: ("Basaltic/mafic lava can form pahoehoe or aa. Smooth hot low-strain pahoehoe may become clinkery aa with increasing effective viscosity, cooling/crystallization and shear rate. Composition alone does not uniquely choose aa. Credit a justified conditional answer, not an unsupported one-word forced choice.", "Printed less-viscous/faster therefore aa reasoning is misleading.", ["usgs_lava"]),
    15: ("Larger crystals grow at the expense of dissolution of smaller high-curvature crystals, reducing interfacial free energy through transport in melt. Yes: phenocrysts in subsequently erupted rocks can ripen in a reservoir before eruption; rapid final quenching limits further growth, not prior ripening.", "Printed categorical No for extrusive rocks is false.", ["ripening"]),
    16: ("A is andesite: use the volcanic QAPF counterpart in the plagioclase-dominated andesite/basalt field if modal data permit. The supplied figure is labeled plutonic, so andesite is not a literal rock-name field on it. C gneiss is metamorphic and is not classified by igneous QAPF. A precise modal point cannot be obtained from this photo alone.", "Plutonic figure supplied for a volcanic specimen; no measured modal proportions.", []),
    22: ("Calcite precipitates as carbonate-bearing dripwater loses CO2: stalactites hang from the ceiling, stalagmites grow from the floor beneath drips. The overhead feature in the stem would be a stalactite. Accept the student's explicit correction of this typo.", "Original stem reverses the name of the overhead feature; do not penalize a correction.", []),
    25: ("A fluorapatite: phosphate-bearing igneous/hydrothermal or secondary environments require a P source. B pyromorphite: secondary Pb phosphate in oxidized Pb deposits, commonly derived from galena plus phosphate-bearing fluids. C bornite: commonly primary hydrothermal Cu-Fe sulfide, also secondary enrichment. D malachite: secondary Cu carbonate in oxidized Cu deposits. Do not require all four to be secondary in every occurrence.", "Mineral name alone does not establish paragenesis; calcite alone cannot supply phosphorus.", []),
    27: ("At seafloor hydrothermal vents, hot metal-bearing fluid mixes with cold seawater; finely precipitated dark metal-sulfide particles form the apparent black smoke. It is a vent plume, not combustion smoke and not freezing water.", "Question says hydrothermal veins where vents are intended.", []),
    28: ("At velocities above 100 cm/s, a range of grains may be transported; approximately 10 mm gravel is one possible example if in the transport region at the chosen velocity. The inequalities do not select a unique grain size. Accept any justified diagram-consistent example/range.", "Printed 10 mm gravel answer is nonunique.", []),
    29: ("Sand may be transported; whether it is eroded from the bed or only transported depends on exact grain diameter and velocity relative to both curves. About 1 mm sand is a possible example, not a unique inference from velocity greater than 20 cm/s.", "Printed answer is not uniquely determined by the question.", []),
    30: ("Low bed shear/energy generally favors accumulation of fine sediment over coarse gravel, but silt/clay may remain suspended at low flow speeds and cohesive clay is hard to erode. Read the diagram's transport/deposition/erosion regions for specified grain sizes; do not conflate fine-grain transport with deposition.", "Printed key conflates transported grains and deposited sediment.", []),
    34: ("ZTR is the percentage of zircon, tourmaline and rutile among transparent non-micaceous heavy minerals. Their chemical stability makes high ZTR consistent with mineralogical maturity, but provenance, recycling and sorting also matter; it is not a direct clock.", "High ZTR does not uniquely prove a much longer time.", []),
    39: ("Partial melt can crystallize as granitic/leucogranitic igneous material, forming light leucosome in migmatite; composition depends on protolith and melting conditions. Migmatite contains melt-derived and residual metamorphic components. Granulite alone is not the igneous product crystallized from the melt.", "Printed answer confuses a melt product with high-grade residual metamorphic rock.", ["usgs_metamorphism"]),
    40: ("Granulite facies indicates high-temperature metamorphism with assemblages dependent on bulk composition, pressure and fluid activity. The rock name alone does not require uniquely extreme pressure or a single numeric P-T pair.", "Facies, not universally highest pressure.", []),
    41: ("Ordinary metamorphism does not directly transmute nuclei. However, fluid transport, mineral redistribution and partial melting can change bulk U/Th/K concentrations or redistribute/reset isotopic systems; protolith chemistry, age and decay history also matter. The prompt does not specify the isotope or measurement, so no unique yes/no inference is supported.", "Supplied Barrovian/Buchan key belongs to an entirely different question. Radioisotope intended key remains unresolved.", []),
    43: ("A 2.023 Ga post-tectonic granite dates a crystallization event after the deformation it cuts, constraining relative timing. That age alone neither proves nor rejects an earlier microcontinent collision; independent structural/geochronological evidence is needed.", "Printed rejection of collision does not follow from a single post-tectonic age.", []),
    48: ("Garnet F and biotite J can be index minerals in suitable pelitic assemblages; muscovite G alone spans a broad range and is not a unique grade indicator. Index-mineral appearance constrains metamorphic conditions only with composition, reaction assemblage and stability context; no single mineral uniquely fixes all P-T conditions.", "Printed key overstates unique grade and includes muscovite without context.", []),
    51: ("Regional metamorphism affects broad areas through burial/orogenesis and associated heat/deformation. Contact metamorphism occurs in a localized heated aureole adjacent to an intrusion. Neither term imposes a universal ordering of temperature or pressure relative to the other.", "Remove categorical regional lower temperature claim.", ["usgs_metamorphism"]),
    52: ("Retrograde metamorphism is re-equilibration at lower temperature (often during decompression/exhumation), commonly promoted by hydration and fluid access. It can occur in many tectonic settings, not just the seafloor.", "Printed location restriction is incorrect.", []),
    54: ("Impact shock produces extreme transient pressures and strain rates, causing crystallographic lattice damage and planar deformation features/shock lamellae. Distinguish shock-induced PDFs from ordinary fractures, which alone do not establish impact.", "Printed small-fracture explanation is incomplete.", []),
    55: ("Convergent, divergent and transform boundaries, one point each.", "Printed transformation should be transform.", []),
    59: ("Mineral diversity depends on host rocks, structural fluid pathways, changing fluid chemistry/redox and multiple hydrothermal/supergene stages; depth alone does not ensure greater diversity. The missing pipe diagram prevents testing the specific proposed depth relationship.", "Printed explanation assumes an unsupported depth-diversity rule.", []),
    62: ("In the intended simplified assemblage, A/B/D/H/I are primary sulfides and C/E/F are secondary Cu minerals; G calcite and J dolomite may be host/primary or later secondary generations depending on paragenesis. Accept a justified alternative occurrence rather than treating a species as inherently primary or secondary.", "Calcite/dolomite can form in several generations.", []),
    63: ("C azurite, E malachite, G calcite and J dolomite are carbonates; A/B/D/H/I are sulfides. Azurite can alter to malachite by reaction with water and loss of CO2; Cu remains divalent. Calcite-rich rock can become dolomite through Mg-bearing fluid replacement. F dioptase is a silicate.", "Azurite-to-malachite is not a required change in Cu oxidation state.", ["usgs_copper"]),
    64: ("Bornite A and chalcopyrite I can develop iridescent surface tarnish through thin-film optical interference. Film chemistry and thickness vary with alteration or artificial treatment; do not require an unsupported universal thiosulfate film composition.", "Printed film-speciation claim is not supported by the supplied evidence.", []),
    65: ("C azurite, E malachite and F dioptase contain Cu2+. Different Cu-O coordination geometries, bond environments and ligand-field/electronic transitions produce different visible absorption and colors. Dioptase is a ring silicate; malachite and azurite are different basic carbonates. Cu stays divalent in both carbonates; their color change is not Cu oxidation.", "Printed oxidation explanation is chemically misleading.", ["usgs_copper"]),
    69: ("C aventurescence: reflection/scattering from platy inclusions (yellow material need not have green Cr-fuchsite). E chatoyancy: aligned fibrous structure. F precious opal play of color: diffraction from ordered silica-sphere arrays; common opal need not show play of color.", "Do not require fuchsite in the pictured yellow aventurine or crystallinity in opal.", []),
    74: ("Precious is a historical/trade category for diamond, ruby, sapphire and emerald, associated with beauty, rarity, durability and tradition. There is no scientific boundary or universal value ranking, and rarity at discovery alone is not a definition.", "Replace unsupported rarest-at-discovery definition.", []),
    76: ("Corundum is the intended answer. Because the original prompt omits precious and asks only for two gem varieties, also accept beryl or spodumene as the source explicitly allows; do not require exclusive corundum.", "Retain the original key's ambiguity allowance.", []),
    79: ("D is emerald. Many emeralds have surface-reaching fractures filled with oils or resins to improve apparent clarity. Ultrasonic/steam cleaning can disturb fillers and fractures; gentle warm soapy water is preferred. Not every emerald is cedar-oiled, and ultrasonic cleaning is not appropriate for every other gem either.", "Clarify cleaning practice and the range of filling materials.", ["gia_emerald"]),
    80: ("Green/verdelite tourmaline is the intended color substitute. Accept another scientifically defensible green gem with an explanation, since best is not uniquely defined.", "Subjective best permits reasoned alternatives.", []),
    81: ("Tsavorite (green grossular garnet) is the intended substitute for brilliance and practical wear; comparison depends on refractive index, dispersion, toughness, treatments and use. Do not claim tsavorite is harder than emerald or universally the best; accept justified alternatives.", "Distinguish scratch hardness, toughness and sparkle.", []),
    82: ("Source-intended A: pearl, keshi; B: amber; C: copal (less mature resin). Specific pearl production history and amber-versus-copal maturity cannot be established reliably from these photographs alone; confirmation requires additional testing/provenance.", "Six-point key includes a point for N/A; identity-specific evidence is incomplete.", ["gia_amber"]),
    83: ("Amber is matured fossil tree resin, not sap. Copal is a less mature resinous material, typically less polymerized/crosslinked; age alone is not a universal sharp boundary between copal and amber.", "Resin and sap are distinct.", ["gia_amber"]),
    84: ("Tree resin loses volatile components and undergoes polymerization/crosslinking during maturation, with properties dependent on chemistry and burial history. Chemical classes I-V are alternative compositions, NOT successive maturation stages: I labdanoid diterpenoid polymers (Ia/Ib/Ic subtypes), II cadinene-related sesquiterpenoid polymers, III polystyrene, IV nonpolymeric sesquiterpenoid-rich resin, V other diterpenoid/n-alkyl material. No universal I-to-V hardness progression exists.", "Original stem has a false premise; classes are not sequential stages.", ["gia_amber_classes"]),
    85: ("Mantle epithelial cells form a pearl sac and deposit calcium carbonate with an organic matrix around an irritant or implant; pearl form is not necessarily spherical. Accept aragonite/nacre with conchiolin for nacreous pearls. Akoya, South Sea, Tahitian and freshwater are valid named groups; keshi are typically non-bead-nucleated cultured pearls. Do not require the folk grains-of-sand story.", "Printed spherical condition contradicts the pictured irregular pearls.", []),
}

CORRECTIONS.update({
    9: ("In the broad Goldich weathering-stability trend, high-temperature early-crystallizing silicates tend to weather faster at Earth's surface; quartz is comparatively resistant. Surface chemistry, climate, mineral structure and exposure matter, so this is not an exact universal inverse law.", "Replace the misleading little chemical arrangement rationale.", ["bowen"]),
    17: ("If the bulk rock is dominated by olivine with more than 90% mafic minerals, classify it in the ultramafic olivine-orthopyroxene-clinopyroxene system; very olivine-rich material may be dunite. Merely containing olivine phenocrysts does not make a basalt ultramafic; groundmass and bulk modal proportions matter.", "State the whole-rock assumption and identify the actual classification system.", []),
    20: ("Rain/soil water absorbs CO2 to form carbonic acid; acid dissolves carbonate, enlarging fractures into cavities. Limestone/calcite is susceptible to carbonate dissolution. HCl is a laboratory diagnostic acid, not the principal natural reagent in this cave process.", "Distinguish natural carbonic-acid dissolution from an HCl field test.", []),
    23: ("Bacon is banded drapery/flowstone grown from water films on sloping walls or ceilings (2 points). Fried-egg features can expose differently colored concentric stalagmite calcite; local egg terminology may also refer to cave pearls grown in agitated pools (1 point for a justified relevant formation). Popcorn is knobby/coralloid calcite deposited from seepage/splash/films through degassing and/or evaporation (1 point); strong wind is not required.", "Local egg terminology is ambiguous; do not force the reviewer's unsupported assumption that only cave pearls were intended.", []),
    26: ("Hot water-rich fluids transport dissolved components through fractures. Cooling, decompression/boiling, mixing or wall-rock/chemical reactions can lower solubility or change saturation, precipitating minerals and filling veins. Do not require all fluids to neutralize or every mechanism in one occurrence.", "Allow several valid precipitation mechanisms.", []),
    35: ("1 cross-bedding; 2 fossil tracks/trace fossils; 3 varves; 4 mud cracks; 5 ripple marks; 6 graded bedding; 7 horizontal bedding; 8 imbricated clasts/conglomerate. One point each, accept equivalent terms.", "Recover the explicitly numbered eighth image answer from the malformed source key.", []),
    38: ("Melting of metamorphic rock produces magma; crystallization/cooling produces igneous rock. Melting depends on composition, fluids and P-T path, not a universal requirement for highest pressure.", "Distinguish melting from solid-state metamorphism.", ["usgs_metamorphism"]),
    44: ("Source intends dextral ductile shear. Reliable shear sense requires an oriented asymmetric kinematic indicator, which is not securely established here. Ductile deformation involves plastic flow/recrystallization rather than only brittle fracture and depends on temperature, minerals, fluids and strain rate; extreme pressure is not a universal requirement.", "Photo-based shear sense requires confirmation; qualify the P-T claim.", []),
    47: ("Intended matches A-H amphibolite/hornblende; B-F garnet schist/almandine; C-G slate/muscovite; D-J phyllite/biotite; E-I serpentinite/chrysotile. Accept additional geologically plausible associations, including mica in schist/slate/phyllite and other serpentine phases; one credited rock association per point, maximum 5.", "The original explicitly permits multiple correct answers; one-to-one mapping is not exclusive.", []),
    49: ("A mafic protolith such as basalt/gabbro; B pelitic shale/mudstone or earlier slate/phyllite (D as a plausible intermediate); C shale/mudstone; D slate (C) or equivalent pelitic precursor; E ultramafic rock such as peridotite. Accept appropriate alternate pathways rather than requiring a single universal sequence.", "Keep requested specimen intermediates without claiming unique histories.", []),
    50: ("Common examples: A-D regional metamorphism; E hydrothermal serpentinization. Accept scientifically justified alternative settings where appropriate; present rock identity alone does not uniquely prove the setting.", "Types are common occurrences, not immutable species properties.", []),
    53: ("Differential stress in relatively cool brittle fault zones crushes, fractures, rotates and grinds grains (cataclasis). Angular fragments/comminution are common evidence; flattened fragments are not required in every specimen.", "Emphasize brittle deformation rather than generic high pressure.", []),
    56: ("Different oxidation/redox zones and fluid pathways alter primary sulfides into varied secondary mineral assemblages, depending on pH, host composition, available metals and repeated fluid/alteration stages. Accept equivalent causal explanations, not only primary/secondary wording.", "Broaden the printed explanation to actual controls on mineral diversity.", []),
    60: ("Simplified history: marine carbonate sedimentation builds limestone/dolostone host rocks (2); deformation/faulting creates fluid pathways (2); hydrothermal fluids dissolve/replace host carbonate and deposit metal sulfides (2); later oxygenated groundwater alters primary ores to varied secondary minerals, with possible supergene redistribution (2). Stages may overlap; oxidation and supergene enrichment are not synonyms.", "Do not require a universal strict four-step chronology or an unsupported exact date.", []),
    67: ("A citrine: Fe-related yellow coloration; natural and heated amethyst routes differ. B smoky: irradiation-related Al-associated hole centers. C aventurine: reflective inclusions (green fuchsite or yellow Fe-bearing inclusions). D amethyst: irradiated Fe-related centers. E tiger/hawk eye: aligned fibrous silica with iron-bearing material. F precious opal: ordered sphere diffraction (not common-opal body color). G agate: bands/inclusions, often Fe oxides/hydroxides. H milky: fluid/gas inclusions scatter light. I jasper: fine inclusions, often iron oxides/clay. J massive rose quartz: microscopic fibrous borosilicate inclusions; rare crystalline pink quartz can differ.", "These are proposed general mechanisms; hold pending confirmation of source specimen identities and a dedicated color-key review.", []),
    70: ("I is intended as jasper, an impure microcrystalline silica-rich rock/aggregate, often containing iron oxides and other inclusions; jasper/chert can form bands in banded iron formation. Accept a justified silica-rich sedimentary occurrence and do not call jasper a single mineral species.", "Qualify source terminology and occurrence rather than asserting unique provenance.", []),
    72: ("Intended varieties A kunzite; B morganite; C orange-pink/padparadscha sapphire; D emerald; E hiddenite; F aquamarine; G peridot; H ruby; I blue sapphire; J yellow sapphire. One point each; mineral identity is keyed separately in Q71. Photo color alone does not establish treatment or exact trade-color boundaries.", "Clarify what variety is requested without silently editing the printed stem.", []),
    73: ("Traditional precious category: C/H/I/J sapphire or ruby (corundum), D emerald (beryl). Any four correct specimen letters earn the printed 4-point maximum. This is historical trade terminology, not a scientific valuation ranking.", "Make the source any-four allowance explicit.", []),
    75: ("Source intends C padparadscha orange-pink sapphire, J yellow sapphire and I typical blue sapphire. Chromium can contribute pink and Fe-related/hole centers yellow/orange; yellow sapphire mechanisms vary. Typical blue sapphire commonly involves Fe-Ti charge transfer. Exact chromophore/treatment claims require evidence beyond a photo.", "Do not enforce the malformed source substitution statement; keep held for a dedicated verified color key.", ["gia_sapphire"]),
    78: ("E hiddenite/spodumene commonly occurs in granitic pegmatites. D emerald can occur in pegmatite-related metasomatic/hydrothermal systems but is also found in other geological settings; accept a justified igneous-related occurrence rather than insisting both gems formed directly in the same pegmatite.", "Keep the source's conditional igneous premise without universalizing emerald occurrence.", []),
})

# These are hard holds, not just lower confidence. No automatic grading or publication.
HOLDS = {
    1: ["Landscape photo alone cannot establish the printed igneous+metamorphic pair; conflicts with Q4."],
    2: ["Geographic scope/printed key contradiction needs source-author clarification."],
    4: ["Absolute geographic absence premise unsupported."],
    11: ["Context sentence is clipped in supplied PDF."],
    16: ["Plutonic QAPF figure for volcanic specimen; missing modal measurements."],
    21: ["End of prompt clipped in supplied PDF."],
    32: ["Most common across the Sahara is not supported by a defined dataset; intended key is barchan."],
    37: ["Specific QFL modal points cannot be independently established from photographs alone."],
    41: ["Prompt clipped and supplied key answers an unrelated question; isotope identity/data absent."],
    42: ["End of prompt clipped in supplied PDF."],
    43: ["Prompt clipped; proposed scientific correction differs from unsupported printed inference."],
    57: ["Image 4.1 is absent from the supplied source."],
    58: ["References the missing pipe diagram."],
    59: ["References missing pipe diagram and assumes unsupported depth-diversity relation."],
    66: ["Several pictures show atypical or treated varieties; opal is not crystalline quartz. Needs confirmed photo identities."],
    67: ["Printed color-origin key has multiple errors; item depends on confirming the Q66 photographs."],
    68: ["Heat treatment and inclusion identity cannot be confirmed from these photographs alone."],
    75: ["Orange-pink sapphire chromophore mechanism needs a verified specimen-specific key, not a color-only inference."],
    82: ["Keshi provenance and amber/copal distinction are not established by photo alone."],
    83: ["Comparison clause in supplied prompt is incomplete."],
    84: ["Prompt clipped and incorrectly treats chemical classes as chronological stages."],
    86: ["25 labeled photographs A-Y but only 24 printed answers; specimen S has no established answer. Preserve the 50-point item intact."],
}
HOLDS.update({
    3: ["Intended A-D rock names need confirmation, especially the banded specimen D; source photos lack diagnostic properties."],
    14: ["Close-up mineral/host matches, particularly B, require confirmed source specimen identities."],
    44: ["Dextral sense is not securely established by the un-oriented supplied photograph."],
})


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def original_prompt(number, text):
    stem = STOP.split(text, maxsplit=1)[0].strip()
    continuations = {44: "\ngeothermal gradient", 68: "\niron/copper thiosulfates"}
    if number in continuations:
        stem = stem.split(continuations[number], 1)[0].strip()
    return stem


def prepare(pdf):
    from pypdf import PdfReader

    raw = pdf.read_bytes()
    if digest(raw) != SOURCE_SHA:
        raise ValueError("Source differs from the reviewed PDF; refuse stale page/key pairing")
    reader = PdfReader(pdf)
    pages = [(n, reader.pages[n - 1].extract_text()) for n in range(183, 205)]
    # Each graded question has exactly one Expected Answer/Awarded points block. Their
    # stream order is chronological even where the answer continues onto the next page.
    text = "\n".join(t for _, t in pages)
    # Headers are emitted first by this PDF's content stream even when their physical
    # position is after a previous page's continued answer. Remove only actual header/
    # prompt ranges before pairing keys, never an answer continuation below those headers.
    answer_pages = []
    for _, page_text in pages:
        matches = list(HEADER.finditer(page_text))
        answer_page = page_text
        for index, match in reversed(list(enumerate(matches))):
            end = matches[index + 1].start() if index + 1 < len(matches) else len(page_text)
            segment = page_text[match.end():end]
            stem = original_prompt(int(match[1]), segment)
            leading = len(segment) - len(segment.lstrip())
            answer_page = answer_page[:match.start()] + answer_page[match.end() + leading + len(stem):]
        answer_pages.append(answer_page)
    answer_text = "\n".join(answer_pages)
    supplied = re.findall(r"Expected Answer:(.*?)(?:\s*Awarded points:)", answer_text, re.S)
    if len(supplied) != 86:
        raise ValueError("Expected 86 separate graded answer blocks")
    # Remove page watermark/icon furniture only; preserve printed source-key errors.
    def clean(value):
        value = re.sub(r"DEMO W\s*ATERMARK", "", value)
        value = re.sub(r"[\ue000-\uf8ff]", "", value)
        return re.sub(r"\s+", " ", value).strip()

    context_patterns = {
        "mountains": r"(You’re a hiker,.*?get to know it a little better\.)",
        "cave": r"(After having your fill.*?venture throughout the cave!)",
        "river": r"(Venturing outside to a local river.*?Questions 31-33 are based off of Image 2\.1)",
        "limpopo": r"(Since you spent a restful.*?billions and billions of years\.)",
        "museum": r"(Now for some more general metamorphism questions!.*?Can you match all of the rocks\?)",
        "tsumeb": r"(You decide to extend your stay in Africa,.*?awaiting you\.)",
        "quartz": r"(After visiting the Tsumeb mine,.*?what causes their color!)",
        "gems": r"(To round off your experience,.*?recategorize their gems\.)",
    }
    contexts = {}
    for key, pattern in context_patterns.items():
        match = re.search(pattern, text, re.S)
        if not match:
            raise ValueError("Missing original shared context: " + key)
        contexts[key] = clean(match[1])

    figures = {}
    image_dir = OUT / "figures"
    image_dir.mkdir(parents=True, exist_ok=True)
    for n, _ in pages:
        for index, im in enumerate(reader.pages[n - 1].images, 1):
            name = f"p{n}-image-{index}.png"
            if im.image.format != "PNG":
                raise ValueError("Unexpected native format: preserve original instead of converting")
            (image_dir / name).write_bytes(im.data)
            figures[name] = {"file": "figures/" + name, "sha256": digest(im.data),
                             "content_type": "image/png", "width": im.image.width,
                             "height": im.image.height, "page": n, "native_index": index,
                             "native_embedded_bytes": True}
    items = []
    for n, page_text in pages:
        matches = list(HEADER.finditer(page_text))
        for index, match in enumerate(matches):
            number, pts = int(match[1]), float(match[2])
            end = matches[index + 1].start() if index + 1 < len(matches) else len(page_text)
            stem = original_prompt(number, page_text[match.end():end])
            if number == 1 and "Based on this image" not in stem:
                raise ValueError("Wrong event boundary")
            section = SECTIONS[max(start for start in SECTIONS if start <= number)]
            key = clean(supplied[number - 1])
            corrected = CORRECTIONS.get(number)
            notes = list(HOLDS.get(number, []))
            context_key = ("mountains" if number < 18 else "cave" if number < 28 else
                           "river" if number < 38 else "limpopo" if number < 46 else
                           "museum" if number < 51 else None if number < 56 else
                           "tsumeb" if number < 66 else "quartz" if number < 71 else
                           "gems" if number < 82 else None)
            items.append({
                "label": str(number), "position": number, "page": n, "section": section,
                "printed_number": re.match(r"\d+", stem)[0] if re.match(r"\d+", stem) else None,
                "stem": stem, "points": pts, "question_type": "short_answer", "choices": [],
                "context_key": context_key,
                "correct_index": None, "has_key_source": True,
                "source_key": key,
                "proposed_reference_answer": corrected[0] if corrected else key,
                "reference_answer": "" if notes else (corrected[0] if corrected else key),
                "accepted": [], "hold_reasons": notes,
                "key_review": "held" if notes else ("proposed_scientific_correction" if corrected else "source_key_transcribed"),
                "correction_reason": corrected[1] if corrected else "",
                "scientific_sources": [SOURCES[k] for k in corrected[2]] if corrected else [],
                "acceptance_notes": "Preserve the original maximum of " + str(pts) +
                    " points. Award partial credit for independently correct requested parts, "
                    "accept scientifically equivalent wording, and cap at this item maximum. "
                    "Printed bracket subtotals may be inconsistent. " + (corrected[1] if corrected else ""),
                "figure_files": FIGURES.get(number, []),
                "image_dependent": number in FIGURES or number == 57,
                "figure_match": "label_matched" if number in FIGURES else "none",
                "topic_tags": ["igneous" if number < 18 else "sedimentary" if number < 38 else
                               "metamorphic" if number < 56 else "mineralogy" if number < 71 else
                               "gemology" if number < 86 else "specimen-identification"],
            })
    spec = {"import_id": IMPORT_ID, "title": TITLE, "source_sha256": SOURCE_SHA,
            "source_filename": pdf.name, "source_pdf_pages": [183, 204], "division": "B",
            "season_of_original": None, "target_event_id": 61, "total_points": 375,
            "duration_minutes": 50, "duration_note": "Practice default; original duration not stated in this export.",
            "review_label": "Machine-assisted source/key review; not human-approved or tournament-verified.",
            "scope_note": "Past paper with advanced/extended-scope material; not certified 2027 B rules alignment.",
            "section_headings_preserved": list(SECTIONS.values()),
            "source_defects": ["Clipped question/context text", "Image 4.1 absent",
                               "Unrelated Q41 key", "Only 24 answers for final 25 photographs",
                               "Section heading totals 434, actual item total 375",
                               "Printed Q5 and Q8 rubric subtotals disagree with wrapper points"],
            "publication_blocked": True, "shared_contexts": contexts, "figures": figures, "items": items}
    validate(spec)
    write_json(SPEC, spec)
    return spec


def validate(spec):
    items = spec["items"]
    if [i["position"] for i in items] != list(range(1, 87)):
        raise ValueError("Original 86-item order was not preserved")
    if sum(i["points"] for i in items) != 375:
        raise ValueError("Original points do not sum to 375")
    if len(spec["figures"]) != 24:
        raise ValueError("Expected all 24 native embedded figures")
    used = set()
    for i in items:
        if re.search(r"Your Answer:|Expected Answer:|Awarded points:|geothermal gradient|iron/copper thiosulfates|Team #:|15\.50|DEMO W", i["stem"]):
            raise ValueError(f"Grading/student data leaked into question {i['label']}")
        if bool(i["hold_reasons"]) != (not bool(i["reference_answer"])):
            raise ValueError("Held answers must be withheld from operational grading")
        for name in i["figure_files"]:
            f = spec["figures"][name]
            if digest((OUT / f["file"]).read_bytes()) != f["sha256"]:
                raise ValueError("Native figure bytes changed")
            used.add(name)
    if used != set(spec["figures"]):
        raise ValueError("A source figure was dropped")
    return {"items": 86, "points": 375, "native_figures": 24,
            "held_items": [i["position"] for i in items if i["hold_reasons"]],
            "proposed_corrections": len(CORRECTIONS), "published": False}


def build_draft(db, event, spec, storage_keys):
    from app.models.entities import AuditLog, Exam, ExamItem, Source, SourceSnapshot
    from app.services.past_test_import import _snapshot, build_questions
    from sqlalchemy import select

    existing = [e for e in db.scalars(select(Exam).where(Exam.event_id == event.id))
                if (e.blueprint or {}).get("import_id") == IMPORT_ID]
    if existing:
        if len(existing) != 1:
            raise ValueError("Duplicate source imports already exist")
        return {"action": "already_imported", "exam_id": existing[0].id, "published": existing[0].published}
    source = Source(url=f"owner-provided://{SOURCE_SHA}/rocks-and-minerals-test",
                    title="B086 Rocks and Minerals B source paper (original year unconfirmed)",
                    publisher="Owner-provided Scilympiad graded export",
                    content_hash=SOURCE_SHA, metadata_json={"import_id": IMPORT_ID,
                        "original_pages": [183, 204], "contains_student_grading": True,
                        "rights_note": "Owner supplied for requested private educational import; no open-license claim."})
    key = Source(url=f"owner-provided://{SOURCE_SHA}/printed-key-with-review",
                 title="B086 printed Expected Answer blocks and proposed corrections",
                 publisher="Original graded export; corrections are machine-assisted proposals",
                 content_hash=digest(json.dumps(spec["items"], sort_keys=True).encode()))
    db.add_all([source, key])
    db.flush()
    for src, text in [(source, "\n\n".join(i["stem"] for i in spec["items"])),
                      (key, json.dumps([{k: i[k] for k in ["label", "source_key", "proposed_reference_answer", "hold_reasons"]} for i in spec["items"]], ensure_ascii=False))]:
        db.add(SourceSnapshot(source_id=src.id, final_url=src.url,
                              content_hash=src.content_hash, content_type="application/json",
                              extracted_text=text, metadata_json={"import_id": IMPORT_ID, "private_review": True}))
    rows = []
    for item in spec["items"]:
        row = dict(item)
        if item.get("context_key"):
            row["stem"] = spec["shared_contexts"][item["context_key"]] + "\n\n" + item["stem"]
        row["figures"] = []
        for name in item["figure_files"]:
            f = spec["figures"][name]
            row["figures"].append({"type": "image", "storage_key": storage_keys[f["sha256"]],
                                    "sha256": f["sha256"], "content_type": f["content_type"],
                                    "page": f["page"], "width": f["width"], "height": f["height"],
                                    "alt": f"Original source figure, PDF page {f['page']}, image {f['native_index']}",
                                    "attribution": "Original B086 Rocks and Minerals paper; owner-provided graded export"})
        rows.append(row)
    questions = build_questions(db, event, source, key, rows, include_image_dependent=True)
    if len(questions) != 86:
        raise ValueError("Builder dropped original items")
    # Do not use build_exam's imported_practice promotion: this paper lacks a complete key.
    # Default pending_disposition is intentional and cannot open for a student.
    exam = Exam(event_id=event.id, title=TITLE, duration_minutes=50, published=False,
                question_ids=[q.id for q in questions], blueprint={
                    "import_id": IMPORT_ID, "import_kind": "past_test", "feedback_mode": "after_submit",
                    "exam_source_id": source.id, "key_source_id": key.id,
                    "question_count": 86, "total_points": 375, "snapshot_schema": 1,
                    "source_sha256": SOURCE_SHA, "publication_blocked": True,
                    "held_items": validate(spec)["held_items"], "source_defects": spec["source_defects"],
                    "scope_note": spec["scope_note"], "duration_note": spec["duration_note"]})
    db.add(exam)
    db.flush()
    for position, (q, item) in enumerate(zip(questions, spec["items"])):
        q.generation_provenance = {**q.generation_provenance,
            "import_id": IMPORT_ID, "source_key": item["source_key"],
            "proposed_reference_answer": item["proposed_reference_answer"],
            "scientific_sources": item["scientific_sources"], "hold_reasons": item["hold_reasons"],
            "correction_reason": item["correction_reason"], "key_review": item["key_review"],
            "topic_tags": item["topic_tags"], "original_printed_number": item["printed_number"]}
        snapshot = _snapshot(q)
        snapshot["presentation"] = {"section": item["section"], "original_label": item["label"]}
        db.add(ExamItem(exam_id=exam.id, question_id=q.id, question_version=q.version,
                        position=position, snapshot=snapshot))
    db.add(AuditLog(action="rm_b086_past_paper_draft_import", entity_type="exam", entity_id=str(exam.id),
                    details={**validate(spec), "import_id": IMPORT_ID, "source_sha256": SOURCE_SHA,
                             "rollback": f"SOPLAT_PROD_WRITE=1 .venv/bin/python -m scripts.import_rm_b086 rollback --exam-id {exam.id} --apply"}))
    return {"action": "imported_unpublished_draft", "exam_id": exam.id, "source_id": source.id,
            "key_source_id": key.id, "disposition": exam.disposition or "pending_disposition", **validate(spec)}


def rollback(db, exam_id):
    from app.models.entities import AuditLog, Exam
    exam = db.get(Exam, exam_id)
    if not exam or (exam.blueprint or {}).get("import_id") != IMPORT_ID:
        raise ValueError("Not this source paper's exam")
    exam.published = False
    exam.blueprint = {**exam.blueprint, "retired": True, "retired_reason": "B086 draft import rolled back"}
    db.add(AuditLog(action="rm_b086_past_paper_draft_rollback", entity_type="exam", entity_id=str(exam.id),
                    details={"retained_unpublished_exam_id": exam.id, "import_id": IMPORT_ID}))
    return {"exam_id": exam.id, "published": False, "retired": True, "rows_retained": True}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=["prepare", "check", "import", "rollback"])
    ap.add_argument("--pdf", type=Path, default=Path.home() / "Downloads/Graded test_B086_Black.pdf")
    ap.add_argument("--exam-id", type=int)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args(argv)
    spec = prepare(args.pdf) if args.command == "prepare" else json.loads(SPEC.read_text())
    checked = validate(spec)
    if args.command in {"prepare", "check"}:
        print(json.dumps(checked, indent=2))
        return
    if not args.apply:
        print(json.dumps({"action": "dry_run_no_writes", "command": args.command, **checked}))
        return
    if os.environ.get("SOPLAT_PROD_WRITE") != "1":
        raise ValueError("--apply requires SOPLAT_PROD_WRITE=1")
    from sqlalchemy.orm import Session
    from app.models.entities import Event
    from scripts.release_rm_station_exam import connect

    storage_keys = {}
    if args.command == "import":
        from scripts.build_rm_expanded_mocks import store_inline_assets
        assets = []
        for f in spec["figures"].values():
            assets.append({**f, "url": "data:image/png;base64," + base64.b64encode((OUT / f["file"]).read_bytes()).decode()})
        storage_keys = store_inline_assets({"items": [{"assets": assets}]}, namespace="rm-past-b086")
    engine = connect()
    try:
        with Session(engine) as db:
            if args.command == "rollback":
                result = rollback(db, args.exam_id)
            else:
                event = db.get(Event, 61)
                if not event or event.division != "B" or event.slug != "rocks-and-minerals-b-2027":
                    raise ValueError("Wrong production event")
                result = build_draft(db, event, spec, storage_keys)
            db.commit()
            write_json(OUT / ("import-result.json" if args.command == "import" else "rollback-result.json"), result)
            print(json.dumps(result, indent=2))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
