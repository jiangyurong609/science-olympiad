"""Original B086-style written papers, grounded in the 2027 Division B syllabus.

Five 40-point sections plus a 50-point, 25-specimen identification challenge.
Only identities count toward the official 30-50% identification allocation.
"""

import base64
import hashlib
import json
from fractions import Fraction

from app.services import exam_profile, rm_exam_assembler as asm
from app.services.rm_coach_mocks import observed, STARRED
from app.services.specimen_table import ROOT, load_rows

SPEC_PATH = ROOT / "data/review/rm-paper-2027/tests.json"
MEDIA = ROOT / "app/static/media/rm-paper-2027"
SOURCES = {
    "rocks": "https://www.nps.gov/subjects/geology/how-rocks-are-classified.htm",
    "igneous": "https://www.nps.gov/subjects/geology/igneous.htm",
    "sedimentary": "https://www.nps.gov/subjects/geology/sedimentary.htm",
    "metamorphic": "https://www.nps.gov/subjects/geology/metamorphic.htm",
    "minerals": "https://msaweb.org/mineral-id-key/",
    "gems": "https://www.gia.edu/gem-encyclopedia",
}
# Each row is (student prompt, independently checkable scoring criteria).
# The two columns are different original cases, not copied past-test questions.
CASES = [
    [
        [
            (
                "A melt cools from 1180 to 860 degrees C in 8 minutes. Calculate its mean cooling rate, with units, and explain why this average alone cannot establish its final crystal size.",
                [
                    "40 degrees C per minute",
                    "Cooling rate is temperature change divided by elapsed time",
                    "Final crystal size also depends on the full cooling history or nucleation/composition",
                ],
            ),
            (
                "Two melts cool from 1200 to 900 degrees C: X takes 6 minutes and Y takes 30 minutes. Calculate both mean cooling rates and predict which generally develops larger crystals if all other conditions are equal.",
                [
                    "X: 50 degrees C per minute",
                    "Y: 10 degrees C per minute",
                    "Y generally develops larger crystals because it has more time for growth",
                ],
            ),
        ],
        [
            (
                "For the listed specimens, contrast a coarse crystalline intrusive texture with a glassy extrusive texture. Give the cooling mechanism for each.",
                [
                    "Coarse crystals reflect relatively slow cooling below the surface",
                    "Glassy texture reflects quenching that inhibits crystallization",
                ],
            ),
            (
                "A rock contains large crystals in a fine-grained groundmass. Name the texture and explain the two-stage cooling history.",
                [
                    "Porphyritic texture",
                    "Early slow cooling grows phenocrysts, followed by faster cooling of remaining melt",
                ],
            ),
        ],
        [
            (
                "In Bowen's discontinuous branch, arrange olivine, pyroxene, amphibole and biotite from earlier/hotter to later/cooler crystallization.",
                [
                    "Olivine immediately precedes pyroxene",
                    "Pyroxene immediately precedes amphibole",
                    "Amphibole immediately precedes biotite",
                ],
            ),
            (
                "Describe how plagioclase composition changes down Bowen's continuous branch, and distinguish that process from the discontinuous branch.",
                [
                    "Plagioclase becomes more sodium rich as temperature decreases",
                    "Discontinuous branch changes among distinct mineral structures/species",
                ],
            ),
        ],
        [
            (
                "Name the large intrusive formation with an exposed area exceeding 100 square kilometers, and distinguish it from a lava flow.",
                [
                    "Batholith",
                    "An intrusion crystallizes beneath the surface; a lava flow forms at the surface",
                ],
            ),
            (
                "A deposit consists of volcanic ash and angular fragments ejected during eruption. Name the permitted general deposit type and explain why it need not be a lava flow.",
                [
                    "Pyroclastic deposit",
                    "It accumulates fragmented ejecta rather than a coherent flowing melt",
                ],
            ),
        ],
        [
            (
                "At a divergent oceanic boundary, decompression melts rising mantle. State the usual broad composition of the melt and explain decompression melting without claiming that the mantle must get hotter.",
                [
                    "Usually mafic/basaltic melt",
                    "Falling pressure lowers the melting threshold and allows partial melting",
                ],
            ),
            (
                "At a subduction zone, fluids leave the descending slab. Explain how these fluids promote melting in the mantle wedge and why this does not mean the whole slab simply melts.",
                [
                    "Water/volatiles lower the mantle solidus",
                    "Melting mainly occurs in the mantle wedge rather than requiring wholesale slab melting",
                ],
            ),
        ],
        [
            (
                "Compare mafic and felsic compositions using relative silica content and one typical mineral contrast.",
                [
                    "Felsic has more silica than mafic",
                    "Any one valid contrast earns full credit: e.g. quartz or alkali feldspar in felsic versus pyroxene or olivine or calcium-rich plagioclase in mafic; not all examples required",
                ],
            ),
            (
                "Two rocks have similar bulk composition but one is fine-grained and one coarse-grained. Explain why texture alone does not determine whether a rock is felsic or mafic.",
                [
                    "Texture primarily records cooling/crystallization history",
                    "Composition is determined by chemistry/mineral proportions rather than crystal size alone",
                ],
            ),
        ],
        [
            (
                "Explain how fractional crystallization can make the remaining melt more silica rich. Identify what must happen to early crystals for effective separation.",
                [
                    "Early mafic minerals preferentially remove Mg/Fe and related components",
                    "Crystals must separate from or cease equilibrating with the remaining melt",
                ],
            ),
            (
                "A granite is weathered, its sand is deposited and cemented, and that rock later melts. Name the sedimentary-forming process pair and the process needed before a new igneous rock can exist.",
                [
                    "Deposition followed by lithification/compaction and cementation",
                    "The melt must cool and crystallize or solidify",
                ],
            ),
        ],
    ],
    [
        [
            (
                "A dry sediment contains 12 g clay, 18 g silt, 60 g sand and 10 g gravel. Calculate its sand percentage and its mud percentage; state which two size classes constitute mud.",
                ["Sand is 60%", "Mud is 30%", "Mud comprises clay and silt"],
            ),
            (
                "A 200 g sediment contains 20 g clay, 40 g silt, 100 g sand and 40 g gravel. Calculate its sand and gravel percentages and identify the dominant size class.",
                ["Sand is 50%", "Gravel is 20%", "Sand is the dominant size class"],
            ),
        ],
        [
            (
                "Compare conglomerate and breccia using framework-clast size and shape. Do not infer a unique transport distance from shape alone.",
                [
                    "Both have gravel-sized framework clasts greater than 2 mm",
                    "Conglomerate has rounded clasts; breccia has angular clasts",
                ],
            ),
            (
                "Compare quartz sandstone and arkose using framework-grain composition, and explain what feldspar preservation can suggest about weathering.",
                [
                    "Quartz sandstone is quartz dominated while arkose contains substantial feldspar",
                    "Feldspar preservation may indicate limited chemical weathering/rapid burial; not a unique climate",
                ],
            ),
        ],
        [
            (
                "A bed fines upward from gravel to sand to silt. Name the structure and explain one compatible change in flow conditions.",
                [
                    "Normal graded bedding",
                    "A waning/decelerating flow can deposit successively finer particles",
                ],
            ),
            (
                "Cross-beds dip consistently to the east in an upright sedimentary unit. Infer the approximate migration direction of the bedforms and identify the structure.",
                [
                    "Eastward migration/paleoflow for these foresets",
                    "Cross-bedding from migrating ripples or dunes",
                ],
            ),
        ],
        [
            (
                "Explain compaction and cementation separately, identifying how each reduces loose sediment's ability to move.",
                [
                    "Compaction packs grains and reduces pore space",
                    "Cementation precipitates minerals that bind grains",
                ],
            ),
            (
                "Compare the sorting of a deposit of uniform medium sand with a deposit containing clay through gravel. Explain why sorting and roundness describe different aspects of sediment.",
                [
                    "Uniform medium sand is well sorted; a mixture of clay through gravel is poorly sorted",
                    "Sorting describes grain-size spread while roundness describes grain shape",
                ],
            ),
        ],
        [
            (
                "An isolated basin loses water faster than it receives it. Explain how chemical sediment can form and name one listed evaporite mineral.",
                [
                    "Dissolved ions concentrate until minerals precipitate",
                    "Halite or gypsum is an appropriate example",
                ],
            ),
            (
                "Contrast fossiliferous limestone and chert in composition and give one possible origin of silica in chert.",
                [
                    "Limestone is mainly carbonate; chert is microcrystalline silica",
                    "Biogenic silica from siliceous organisms can accumulate and recrystallize",
                ],
            ),
        ],
        [
            (
                "A written test reports vigorous effervescence from a carbonate rock in dilute acid. Name the gas and explain why this observation does not identify one unique carbonate rock texture.",
                ["Carbon dioxide", "Several carbonate rock textures can contain reactive calcite"],
            ),
            (
                "A warm shallow sea agitated by waves or currents accumulates rounded coated carbonate grains. Name the likely listed rock and explain how this differs from broken-shell accumulation.",
                [
                    "Oolitic limestone",
                    "Ooids grow coatings around nuclei; coquina is dominated by broken shell fragments",
                ],
            ),
        ],
        [
            (
                "Order lignite, bituminous coal and anthracite from lower to higher rank, and state the broad carbon-content trend.",
                [
                    "Lignite then bituminous coal then anthracite",
                    "Fixed carbon generally increases with coal rank",
                ],
            ),
            (
                "Explain why bauxite is a rock/aggregate rather than a single mineral, and identify its principal industrial resource.",
                [
                    "It is a mixture dominated by aluminum hydroxides/oxides rather than one mineral species",
                    "It is the principal ore of aluminum",
                ],
            ),
        ],
    ],
    [
        [
            (
                "Comparable pelitic rocks contain successive first appearances of chlorite, biotite, garnet and staurolite. Order these four from lower to higher regional grade; explain why rock composition must be comparable.",
                [
                    "Chlorite then biotite",
                    "Garnet then staurolite",
                    "Different bulk compositions can produce different minerals at the same metamorphic conditions",
                ],
            ),
            (
                "A limestone at 0 m, 20 m and 80 m from an intrusion has mean recrystallized grain sizes 4 mm, 2 mm and 0.5 mm. State the grain-size trend, name the metamorphism, and identify its main energy source.",
                [
                    "Grain size decreases away from the intrusion",
                    "Contact metamorphism",
                    "Heat supplied by the intrusion",
                ],
            ),
        ],
        [
            (
                "Explain how directed stress and recrystallization can generate foliation; describe the typical orientation of platy minerals relative to greatest compression.",
                [
                    "Platy minerals grow or rotate into preferred orientations",
                    "Their flat faces generally lie perpendicular to greatest compression",
                ],
            ),
            (
                "Contrast a texture defined by aligned visible mica with a texture defined by compositional segregation into mineral-rich layers; do not use color alone.",
                [
                    "Schistosity is defined by aligned visible platy/elongate minerals",
                    "Gneissic banding is compositional segregation into mineral-rich bands",
                ],
            ),
        ],
        [
            (
                "Two nonfoliated metamorphic products are chiefly calcite and chiefly recrystallized quartz, respectively. State a common sedimentary protolith for each and explain that these changes occur without wholesale melting.",
                [
                    "The calcite-rich product commonly forms from limestone",
                    "The quartz-rich product commonly forms from quartz-rich sandstone",
                    "Metamorphic recrystallization occurs largely in the solid state without wholesale melting",
                ],
            ),
            (
                "Compare slate and phyllite in metamorphic grade and visible texture.",
                [
                    "Phyllite generally represents greater recrystallization/grade than slate",
                    "Slate has very fine cleavage surfaces; phyllite has fine mica producing a silky sheen",
                ],
            ),
        ],
        [
            (
                "A narrow aureole surrounds an intrusion; a separate mountain belt shows extensive foliated rocks. Name the likely dominant metamorphism in each.",
                [
                    "Contact metamorphism in the aureole",
                    "Regional metamorphism in the mountain belt",
                ],
            ),
            (
                "Why does ordinary metamorphism not require melting? If the rock melts, what material forms, and what subsequent process can form an igneous rock from it?",
                [
                    "Metamorphic minerals/textures develop largely by solid-state reactions and recrystallization",
                    "Melting produces magma",
                    "Cooling and crystallization/solidification of magma can form an igneous rock",
                ],
            ),
        ],
        [
            (
                "Name the relationship among kyanite and sillimanite and state why their differing structures matter for metamorphic interpretation.",
                [
                    "They are Al2SiO5 polymorphs",
                    "Different structures are stable under different pressure-temperature conditions",
                ],
            ),
            (
                "A rock contains large garnet crystals in an aligned mica-rich matrix. Describe the matrix texture and explain why mica abundance alone would not establish that texture.",
                [
                    "The aligned mica-rich matrix has schistose/foliated texture",
                    "Preferred mineral orientation, rather than mica abundance alone, establishes the foliation",
                ],
            ),
        ],
        [
            (
                "Explain why a single garnet grain cannot establish one exact pressure and temperature of formation.",
                [
                    "Stability depends on composition and the full mineral assemblage",
                    "A range of pressure-temperature conditions and histories can produce garnet",
                ],
            ),
            (
                "Explain why calcite-rich and quartz-rich metamorphic rocks can remain nonfoliated even when exposed to stress.",
                [
                    "Their dominant minerals are not platy and commonly form interlocking equant grains",
                    "Mineral shape/composition affects whether strong visible foliation develops",
                ],
            ),
        ],
        [
            (
                "Describe a rock-cycle route from an igneous rock to a metamorphic rock without melting, naming the two main changes in conditions.",
                [
                    "Burial/tectonism can increase pressure",
                    "Heating and solid-state recrystallization alter minerals and texture",
                ],
            ),
            (
                "Why might a strongly foliated, mica-dominated rock be less suitable than a massive quartz-rich metamorphic rock for a surface subjected to repeated loading that promotes failure parallel to the foliation?",
                [
                    "Aligned mica creates planes of weakness/anisotropic splitting",
                    "Interlocking quartzite generally lacks such pronounced mica cleavage planes",
                ],
            ),
        ],
    ],
    [
        [
            (
                "A mineral has mass 87.6 g and displaces 20.0 cubic centimeters of water. Calculate density and approximate specific gravity, then explain why specific gravity has no units.",
                [
                    "Density is 4.38 g per cubic centimeter",
                    "Specific gravity is about 4.38 using water density 1.00",
                    "Specific gravity is a ratio of densities so units cancel",
                ],
            ),
            (
                "A mineral's measured volumes are 10, 20 and 30 cubic centimeters and corresponding masses are 32, 64 and 96 g. Calculate density, the mass expected at 25 cubic centimeters, and the density after doubling sample size.",
                [
                    "Density is 3.2 g per cubic centimeter",
                    "Expected mass is 80 g",
                    "Density remains 3.2 g per cubic centimeter",
                ],
            ),
        ],
        [
            (
                "Distinguish cleavage from fracture and explain why crystal habit should not be mistaken for cleavage.",
                [
                    "Cleavage follows preferred structural planes; fracture does not",
                    "Habit is external growth form rather than a breakage property",
                ],
            ),
            (
                "A fresh mineral surface is brass yellow but the powder is greenish black. Distinguish color from streak and explain which observation is the streak.",
                [
                    "Color describes the surface; streak is powder color",
                    "Greenish black is the streak",
                ],
            ),
        ],
        [
            (
                "Compare the typical cleavage angles of pyroxene and amphibole.",
                [
                    "Pyroxenes commonly have two cleavages near 90 degrees",
                    "Amphiboles commonly have two near 56 and 124 degrees",
                ],
            ),
            (
                "An unknown scratches calcite but is scratched by fluorite. Bound its Mohs hardness and explain why the Mohs scale is not a linear physical ratio scale.",
                [
                    "Hardness is between about 3 and 4",
                    "Mohs numbers order scratch resistance; twice the number does not mean twice the resistance",
                ],
            ),
        ],
        [
            (
                "Compare specimen B and gold using hardness and tenacity rather than color alone.",
                ["Pyrite is much harder and brittle", "Gold is relatively soft and malleable"],
            ),
            (
                "Compare hematite and magnetite using streak and magnetic response.",
                [
                    "Hematite typically has red-brown streak and weak/no strong magnetic attraction",
                    "Magnetite has black streak and strong magnetism",
                ],
            ),
        ],
        [
            (
                "Identify the principal useful metal in specimen A and in specimen C; do not confuse a mineral name with its chemical element.",
                ["Galena is a lead ore", "Chalcopyrite is a copper ore"],
            ),
            (
                "Identify the useful metal in specimen A and in hematite.",
                ["Sphalerite is a zinc ore", "Hematite is an iron ore"],
            ),
        ],
        [
            (
                "Define ore and explain why a deposit can become an ore after a change in economics or technology.",
                [
                    "Ore contains a useful constituent recoverable economically",
                    "Prices, costs and recovery technology affect economic viability",
                ],
            ),
            (
                "Explain why sulfide-bearing mine waste can generate acidic drainage, including the roles of oxygen and water.",
                [
                    "Sulfide oxidation can generate acidity and sulfate",
                    "Oxygen enables oxidation and water participates/transports dissolved products",
                ],
            ),
        ],
        [
            (
                "Classify quartz and calcite by mineral group and name the defining anion unit for each.",
                [
                    "Quartz is a silicate built from silicon-oxygen tetrahedra",
                    "Calcite is a carbonate containing CO3 groups",
                ],
            ),
            (
                "Classify gypsum and halite by mineral group and name the defining anion for each.",
                [
                    "Gypsum is a sulfate containing SO4 groups",
                    "Halite is a halide containing chloride",
                ],
            ),
        ],
    ],
    [
        [
            (
                "Name the mineral host of emerald, aquamarine and morganite. Explain how all three can belong to the same species despite their colors, and distinguish the three conventional colors.",
                [
                    "All are beryl; trace impurities/substitutions change color without changing the host species",
                    "Emerald is green and aquamarine is blue/blue-green",
                    "Morganite is pink/peach",
                ],
            ),
            (
                "Name the mineral hosts of ruby, sapphire and peridot, and explain why ruby and sapphire can share one mineral species.",
                [
                    "Ruby and sapphire are corundum",
                    "Peridot is gem olivine",
                    "Trace-element/color differences do not require a different host crystal structure",
                ],
            ),
        ],
        [
            (
                "Name the mineral host of kunzite and hiddenite and distinguish their conventional colors.",
                ["Both are spodumene", "Kunzite is pink/lilac and hiddenite is green"],
            ),
            (
                "Contrast amber and pearl by origin and principal material.",
                [
                    "Amber is fossilized plant resin, organic and not a crystalline mineral species",
                    "Pearl is produced by mollusks and consists mainly of calcium carbonate with an organic component",
                ],
            ),
        ],
        [
            (
                "Distinguish transparency and translucency using whether a clear image is transmitted, not simply whether any light passes.",
                [
                    "Transparent material transmits a recognizable clear image",
                    "Translucent material transmits light but obscures a clear image",
                ],
            ),
            (
                "Define double refraction and name one listed mineral that can show it strongly in transparent pieces.",
                [
                    "Light splits into rays with different refractive behavior, potentially doubling an image",
                    "Calcite is an appropriate example",
                ],
            ),
        ],
        [
            (
                "Define fluorescence and explain why the illumination conditions must be specified when comparing two mineral specimens.",
                [
                    "Fluorescence is emission of visible light stimulated by incident radiation such as ultraviolet",
                    "Excitation wavelength and conditions affect whether/how strongly a specimen fluoresces",
                ],
            ),
            (
                "Define piezoelectricity and name a listed mineral commonly associated with it.",
                [
                    "Mechanical stress generates electrical polarization/charge",
                    "Quartz is an appropriate example",
                ],
            ),
        ],
        [
            (
                "Explain why hardness does not guarantee impact toughness, using cleavage or brittleness in the reasoning.",
                [
                    "Hardness measures resistance to scratching",
                    "A hard material may still fracture readily or cleave under impact",
                ],
            ),
            (
                "Explain why a polished gem's cut shape is not a diagnostic mineral property and name one physical test that is more diagnostic.",
                [
                    "Cut shape is manufactured and shared among different materials",
                    "Hardness, specific gravity, cleavage or optical behavior is a valid diagnostic observation",
                ],
            ),
        ],
        [
            (
                "Compare diamond and graphite by composition and structure, explaining their different hardness.",
                [
                    "Both consist of carbon but are polymorphs",
                    "Different bonding structures produce strong three-dimensional bonding in diamond and weak interlayer bonding in graphite",
                ],
            ),
            (
                "A brown quartz and a purple quartz differ in color. Explain why color alone does not require different mineral species and name the purple listed variety.",
                [
                    "Color can result from impurities/defects while structure and basic composition remain quartz",
                    "Purple quartz is amethyst",
                ],
            ),
        ],
        [
            (
                "Define a mineral, including natural origin, inorganic solid, composition and crystalline order, then explain why natural volcanic glass can be a rock without meeting the crystalline criterion.",
                [
                    "Naturally occurring and inorganic solid",
                    "Ordered crystalline structure and definite composition within limits",
                    "Volcanic glass lacks long-range crystalline order and is a mineraloid; rocks may consist of mineraloid material",
                ],
            ),
            (
                "Explain how a hydrothermal vein forms and why its minerals can be concentrated relative to the surrounding rock.",
                [
                    "Hot aqueous fluids transport dissolved constituents through fractures",
                    "Cooling or chemical changes precipitate minerals and concentrate them in the vein",
                ],
            ),
        ],
    ],
]
PLANS = [
    [
        [
            "granite-igneous",
            "basalt-igneous",
            "obsidian-igneous",
            "pumice-igneous",
            "gabbro-igneous",
        ],
        [
            "conglomerate-sedimentary",
            "breccia-sedimentary",
            "arkose",
            "quartz-sandstone",
            "coquina",
        ],
        [
            "phyllite-metamorphic",
            "mica-schist",
            "gneiss-metamorphic",
            "quartzite-metamorphic",
            "garnet-schist",
        ],
        ["galena", "pyrite", "chalcopyrite", "hematite", "magnetite"],
        ["beryl", "corundum", "amethyst", "topaz", "olivine"],
    ],
    [
        ["diorite-igneous", "andesite-igneous", "peridotite", "pegmatite", "tuff"],
        [
            "fossil-limestone",
            "oolitic-limestone",
            "chert-sedimentary",
            "rock-gypsum-sedimentary",
            "bauxite",
        ],
        [
            "quartzite-metamorphic",
            "gneiss-metamorphic",
            "mica-schist",
            "serpentinite",
            "talc-schist-soapstone",
        ],
        ["sphalerite", "copper", "gold", "malachite", "azurite"],
        ["spodumene", "kyanite", "staurolite", "zircon", "apophyllite"],
    ],
]
FINALS = [
    [
        "diorite-igneous",
        "andesite-igneous",
        "peridotite",
        "pegmatite",
        "fossil-limestone",
        "fluorite",
        "calcite",
        "gypsum",
        "halite",
        "muscovite-mica",
        "biotite",
        "orthoclase-feldspar",
        "albite",
        "labradorite",
        "hornblende",
        "augite",
        "talc",
        "sulfur",
        "barite",
        "celestite-celestine",
        "quartz",
        "kyanite",
        "staurolite",
        "spodumene",
        "zircon",
    ],
    [
        "granite-igneous",
        "basalt-igneous",
        "pumice-igneous",
        "coquina",
        "breccia-sedimentary",
        "bornite",
        "galena",
        "pyrite",
        "chalcopyrite",
        "celestite-celestine",
        "barite",
        "hematite",
        "magnetite",
        "calcite",
        "fluorite",
        "topaz",
        "olivine",
        "quartz",
        "beryl",
        "corundum",
        "halite",
        "gypsum",
        "orthoclase-feldspar",
        "albite",
        "labradorite",
    ],
]
TITLES = [
    "Igneous systems",
    "Sedimentary evidence",
    "Metamorphic histories",
    "Mineral properties and resources",
    "Gems and mineral structure",
    "Rapid identification",
]


def diagnostics(row):
    text = observed(row)
    if row["slug"] == "spodumene":
        return "elongated crystals of a lithium-bearing single-chain silicate; two cleavage directions near 90 degrees; hardness 6.5-7; specific gravity about 3.1-3.2"
    if row["slug"] == "orthoclase-feldspar":
        return "pink/tan mineral; Mohs hardness 6; two cleavage directions near 90 degrees; specific gravity 2.55-2.63; white streak"
    return text


def photo_grid(slugs, photo_map):
    """Code-native SVG; exact licensed photographs embedded, labels contain no identities."""
    cells = []
    for i, slug in enumerate(slugs):
        a = photo_map[slug]
        raw = (
            base64.b64decode(a["url"].split(",", 1)[1])
            if a["url"].startswith("data:")
            else (ROOT / "app" / a["url"].lstrip("/")).read_bytes()
        )
        mime = "image/png" if raw.startswith(b"\x89PNG") else "image/jpeg"
        x = (i % 5) * 240
        y = (i // 5) * 230
        cells.append(
            f'<rect x="{x}" y="{y}" width="240" height="230" fill="white" stroke="#cccccc"/><image x="{x + 10}" y="{y + 36}" width="220" height="184" preserveAspectRatio="xMidYMid meet" href="data:{mime};base64,{base64.b64encode(raw).decode()}"/><text x="{x + 12}" y="{y + 28}" font-size="26" font-family="sans-serif">{chr(65 + i)}</text>'
        )
    height = ((len(slugs) + 4) // 5) * 230
    raw = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{height}" viewBox="0 0 1200 {height}">'
        + "".join(cells)
        + "</svg>"
    ).encode()
    sha = hashlib.sha256(raw).hexdigest()
    MEDIA.mkdir(parents=True, exist_ok=True)
    (MEDIA / f"{sha}.svg").write_bytes(raw)
    return {
        "kind": "figure",
        "url": f"/static/media/rm-paper-2027/{sha}.svg",
        "alt": f"Specimens A through {chr(64 + len(slugs))}; use the accompanying diagnostic observations.",
        "content_type": "image/svg+xml",
        "sha256": sha,
        "width": 1200,
        "height": height,
        "attribution": "Photograph credits for each letter are listed below the figure. "
        + " | ".join(
            f"{chr(65 + i)}: {photo_map[s].get('attribution', photo_map[s].get('credit', ''))} ({photo_map[s].get('license', '')})"
            for i, s in enumerate(slugs)
        ),
    }


def generate_suite():
    rows = load_rows()
    # Reuse already checked open-license image metadata, including corrected oolitic limestone.
    photo_map = json.loads(asm.PHOTO_MAP_PATH.read_text())
    for p in ["rm-generated-stations", "rm-expanded-2027", "rm-coach-2027"]:
        photo_map.update(
            json.loads((ROOT / f"data/review/{p}/tests.json").read_text())["meta"].get(
                "photo_map", {}
            )
        )
    tests = []
    for variant, plan in enumerate(PLANS):
        number = 11 + variant
        test = {
            "test_id": f"rm-2027-b-mock-{number}",
            "title": f"Rocks and Minerals B 2027: Mock {number} — Comprehensive Written Paper",
            "duration_minutes": 50,
            "level": "state_national",
            "stations": [],
            "items": [],
            "instructions": "50 minutes, strict continuous timer. Original practice modeled on the B086 written-paper format; not an official Science Olympiad test. Up to two students; one any-size attached-page binder, one commercial field guide, one annotated 2027 list, one Class II calculator and magnifier. State/National practice includes starred specimens. Use written test observations; do not taste specimens or use real acid. Identify from the photograph AND supplied diagnostic evidence. Answer each labeled part; scientifically equivalent wording earns credit. Each paper totals 250 points, with 100 points (40%) for identification only. Questions 1–40 are five 40-point sections; question 41 is a 50-point rapid-identification grid. Suggested time: 8 minutes per section and 10 minutes for the final grid. Submit before the timer ends; leaving does not pause it.",
        }
        for si, slugs in enumerate(plan + [FINALS[variant]]):
            station = si + 1
            st = {
                "number": station,
                "title": TITLES[si],
                "tier": "hard",
                "theme": TITLES[si],
                "specimens": [
                    {
                        "label": chr(65 + i),
                        "letter": chr(65 + i),
                        "slug": s,
                        "name": rows[s]["list_name"],
                        "state_national_only": s in STARRED,
                    }
                    for i, s in enumerate(slugs)
                ],
            }
            test["stations"].append(st)
            asset = photo_grid(slugs, photo_map)
            context = "Diagnostic observations (letters refer only to this section):\n" + "\n".join(
                f"{chr(65 + i)} — {diagnostics(rows[s])}." for i, s in enumerate(slugs)
            )
            criteria = [f"{chr(65 + i)}: {rows[s]['list_name']}" for i, s in enumerate(slugs)]
            aliases = {
                chr(65 + i): sorted(set([rows[s]["list_name"]] + list(rows[s].get("aliases", []))))
                for i, s in enumerate(slugs)
            }
            if "orthoclase-feldspar" in slugs:
                aliases[chr(65 + slugs.index("orthoclase-feldspar"))] += [
                    "orthoclase",
                    "microcline",
                    "potassium feldspar",
                    "K-feldspar",
                ]
            item = {
                "station": station,
                "theme": TITLES[si],
                "tier": "hard",
                "category": "identify",
                "kind": "identify",
                "question_type": "short_answer",
                "choices": [],
                "correct_index": None,
                "stem": f"Identify each of specimens A–{chr(64 + len(slugs))} using its 2027 official-list name. Write one labeled answer per specimen (A: …; B: …).",
                "reference_answer": "; ".join(criteria),
                "accepted": ["; ".join(criteria)],
                "points": 2 * len(slugs),
                "rubric": "Award exactly 2 points per correct labeled identity, independently; 0 for a wrong/blank label. No penalty carried to other items. Accept official slash aliases, Rock Salt/Halite, Rock Gypsum/Gypsum, and Orthoclase/Microcline/potassium feldspar where applicable. Do not accept a broad rock class in place of a named variety. Key: "
                + "; ".join(criteria),
                "assets": [asset],
                "asset_slugs": slugs,
                "spec": {
                    "source": SOURCES["minerals" if si > 2 else "rocks"],
                    "specimens": slugs,
                    "diagnostics": context,
                    "identity_aliases": aliases,
                    "key_basis": "2027 official-list identities and independently documented specimen image records",
                },
                "presentation": {"section": f"Section {station}: {TITLES[si]}", "context": context},
                "estimated_seconds": 100 if si < 5 else 600,
            }
            test["items"].append(item)
            if si == 5:
                continue
            for qi, pair in enumerate(CASES[si]):
                prompt, criteria = pair[variant]
                pts = [6, 4, 4, 4, 4, 4, 4][qi]
                answer = "; ".join(criteria)
                points_per = pts / len(criteria)
                exact_points = str(Fraction(pts, len(criteria)))
                test["items"].append(
                    {
                        "station": station,
                        "theme": TITLES[si],
                        "tier": "hard",
                        "category": "explain" if qi else "application",
                        "kind": "data_interpretation",
                        "question_type": "short_answer",
                        "choices": [],
                        "correct_index": None,
                        "stem": prompt,
                        "reference_answer": answer,
                        "accepted": [answer],
                        "points": pts,
                        "rubric": f"{pts} points total. Score each criterion independently, {exact_points} points each (fractional points allowed). Accept equivalent scientific reasoning; accept numerically equivalent calculations with units. No credit for contradictory statements on that criterion. Criteria: "
                        + " | ".join(criteria),
                        "assets": [asset] if "specimen " in prompt.lower() else [],
                        "asset_slugs": slugs if "specimen " in prompt.lower() else [],
                        "spec": {
                            "source": SOURCES[
                                ["igneous", "sedimentary", "metamorphic", "minerals", "gems"][si]
                            ],
                            "criteria": criteria,
                            "points_per_criterion": points_per,
                            "key_basis": "source-cited authored rubric; numeric results independently rederived in validation",
                        },
                        "presentation": {"section": f"Section {station}: {TITLES[si]}", **({"context": context} if "specimen " in prompt.lower() else {})},
                        "estimated_seconds": 54,
                    }
                )
        for i, item in enumerate(test["items"], 1):
            item["position"] = i
            item["section"] = item["presentation"]["section"]
            item["label"] = str(i)
        test["items"][0]["presentation"]["context"] = test["instructions"] + "\n\n" + test["items"][0]["presentation"]["context"]
        test["profile"] = exam_profile.summarize(test["items"])
        test["profile"]["rock_point_share"] = 0.52
        test["tiebreaker_positions"] = [2, 10, 18, 26, 34]
        for item in test["items"]:
            item["presentation"]["tiebreaker"] = item["position"] in test["tiebreaker_positions"]
        tests.append(test)
    return {
        "meta": {
            "generator_version": "rm-b086-style-original-v1",
            "original": True,
            "table_sha256": asm.table_sha256(),
            "photo_map": photo_map,
            "key_source_path": "app/services/rm_paper_mocks.py; official 2027 B manual B41-B45; source-cited criteria",
        },
        "tests": tests,
    }


def validate_test(test):
    errors = []
    if (
        len(test["items"]) != 41
        or test["profile"]["total_points"] != 250
        or test["profile"]["identification_point_share"] != 0.4
    ):
        errors.append("Invalid shape/point balance")
    if test["duration_minutes"] != 50:
        errors.append("Invalid duration")
    if sum(i["estimated_seconds"] for i in test["items"]) > 3000:
        errors.append("Timing estimate exceeds 50 minutes")
    rows = load_rows()
    from app.services.scoring import is_figure_missing
    for item in test["items"]:
        if is_figure_missing(item["stem"], item["assets"]):
            errors.append("Missing shared specimen figure")
        if not item["reference_answer"] or not item["rubric"] or not item["spec"].get("source"):
            errors.append("Missing key/rubric/source")
        if any(s not in rows for s in item["asset_slugs"]):
            errors.append("Non-list specimen")
        for a in item["assets"]:
            if (
                hashlib.sha256((ROOT / "app" / a["url"].lstrip("/")).read_bytes()).hexdigest()
                != a["sha256"]
            ):
                errors.append("Figure bytes changed")
    # Recompute numerical case keys separately from the answer strings.
    n = int(test["test_id"].rsplit("-", 1)[1])
    if n == 11:
        checks = [
            (1180 - 860) / 8,
            60 / (12 + 18 + 60 + 10) * 100,
            (12 + 18) / 100 * 100,
            87.6 / 20,
        ]
    else:
        checks = [
            (1200 - 900) / 6,
            (1200 - 900) / 30,
            100 / 200 * 100,
            40 / 200 * 100,
            64 / 20,
            25 * (64 / 20),
        ]
    expected = [40, 60, 30, 4.38] if n == 11 else [50, 10, 50, 20, 3.2, 80]
    if any(abs(a - b) > 1e-8 for a, b in zip(checks, expected)):
        errors.append("Numeric oracle mismatch")
    return errors


if __name__ == "__main__":
    suite = generate_suite()
    for test in suite["tests"]:
        errors = validate_test(test)
        if errors:
            raise ValueError(errors)
    SPEC_PATH.parent.mkdir(parents=True, exist_ok=True)
    SPEC_PATH.write_text(json.dumps(suite, indent=1, ensure_ascii=False) + "\n")
    print([(t["test_id"], t["profile"]) for t in suite["tests"]])
