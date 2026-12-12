"""A fully keyed CORRECTED PRACTICE edition; never passed off as recovered source text.

Original statements, keys and hold reasons remain in private provenance. Explicitly
supplied illustrative observations make ambiguous original photographs answerable.
"""

from copy import deepcopy
import hashlib
import json
import re
from app.services.specimen_table import ROOT, load_rows
from app.services.rm_coach_mocks import observed
from app.services.past_test_import import _answer_spec as answer_spec_from_item

# The importer helper is named below in the current repository; use its actual symbol.
SOURCE = ROOT / "data/review/rm-b086-2026-11-28/paper.json"
SPEC_PATH = ROOT / "data/review/rm-repair-2026-11-29/b086-corrected.json"
MEDIA = ROOT / "app/static/media/rm-b086-corrected"
NOTE = (
    "Corrected B086 practice: all 86 questions and 375 points are scored. "
    "Repairs and supplementary observations are identified with the questions; these practice givens are not recovered source measurements or an official key. "
    "Original figures are used where applicable, with an illustrative replacement for the missing depth log. "
    "Label multipart answers A: …; B: …. Historical B086 includes advanced topics beyond the 2027 Division B syllabus. "
    "The timer runs continuously for 50 minutes."
)

REF = {
    "nps": "https://www.nps.gov/articles/the-formation-of-the-never-summer-range.htm",
    "igneous": "https://www.nps.gov/subjects/geology/igneous.htm",
    "sedimentary": "https://www.nps.gov/subjects/geology/sedimentary.htm",
    "metamorphic": "https://www.nps.gov/subjects/geology/metamorphic.htm",
    "mineral": "https://msaweb.org/mineral-id-key/",
    "quartz": "https://www.gia.edu/rose-quartz",
    "sapphire": "https://www.gia.edu/gia-news-research/unstable-color-sapphires",
    "amber": "https://www.gia.edu/amber",
    "pearl": "https://www.gia.edu/gems-gemology/summer-2023-lab-notes-fine-linear-structures-non-bead-cultured-pearls",
    "karst": "https://www.nps.gov/subjects/caves/karst-landscapes.htm",
}
REPAIRS = {}


def repair(pos, stem, answer, criteria, context="", source="mineral", **extra):
    REPAIRS[pos] = {
        "stem": stem,
        "reference_answer": answer,
        "criteria": criteria,
        "context": context,
        "source": REF[source],
        **extra,
    }


repair(
    1,
    "Use the supplied field notes as well as the landscape photograph. Name the two broad rock classes represented by young volcanic rocks and older gneiss basement.",
    "Igneous and metamorphic",
    ["1 point for igneous", "1 point for metamorphic"],
    "Supplementary practice field notes: young volcanic rocks occur in the igneous complex; older gneiss basement is also represented. A landscape photograph alone cannot establish these rock classes.",
    source="nps",
)
repair(
    2,
    "Contrast the age and origin of the Never Summer Igneous Complex with the predominant bedrock of Rocky Mountain National Park.",
    "The complex includes roughly 27-29 million-year-old volcanic/intrusive igneous rocks; most park bedrock is much older granite and gneiss.",
    [
        "1 point for young volcanic/igneous complex",
        "1 point for predominantly older granite and gneiss elsewhere in the park",
    ],
    source="nps",
)
repair(
    3,
    "Identify specimens A-D. Use the supplied practice observations to resolve photograph ambiguity. Write labeled answers A: …; B: …; C: …; D: ….",
    "A: Andesite; B: Tuff; C: Gneiss; D: Rhyolite",
    ["1 point for each identity"],
    "Supplementary practice observations: A has intermediate bulk composition, plagioclase phenocrysts and a fine groundmass; B is consolidated volcanic ash deposited by a pyroclastic density current (ash-flow tuff); C has coarse compositional banding and a metamorphic recrystallized fabric; D is a felsic volcanic rock with flow banding.",
    source="igneous",
    identities={"A": ["Andesite"], "B": ["Tuff"], "C": ["Gneiss"], "D": ["Rhyolite"]},
)
repair(
    4,
    "Which of specimens A-D represents metamorphic basement rather than a direct product of the young volcanic eruptions? Identify it and explain the origin contrast.",
    "C, gneiss; it forms by metamorphic recrystallization/deformation of pre-existing rock rather than by cooling of erupted magma.",
    [
        "1 point for C/gneiss",
        "1 point for solid-state metamorphic origin",
        "1 point for contrast with eruption/cooling; do not require geographic absence",
    ],
    source="nps",
)
repair(
    11,
    "Name three common surface forms of lava flows. Do not assume that every lava composition produces all three equally often.",
    "Aa, pahoehoe, blocky lava",
    ["1 point for aa", "1 point for pahoehoe", "1 point for blocky lava"],
    source="igneous",
)
repair(
    14,
    "For crystal panels A-D, name the mineral and select a compatible host from andesite, rhyolite, basalt, or more than one of these. Use the provided mineral observations; hosts are not unique to one rock type.",
    "A: quartz, rhyolite; B: biotite, andesite or rhyolite; C: plagioclase, andesite or basalt or rhyolite; D: olivine, basalt",
    [
        "For each panel: 1 point for mineral and 1 for a compatible listed host; multiple scientifically appropriate hosts accepted"
    ],
    "Supplementary practice observations: A is SiO2, hardness 7, no cleavage; B forms dark elastic sheets; C is a feldspar with fine striations and near-right-angle cleavage; D is a green Fe-Mg silicate with isolated tetrahedra and no prominent cleavage. The source does not establish unique host matches from photographs alone.",
    source="igneous",
    labeled_parts={
        "A": {
            "answer": "Quartz; rhyolite or a quartz-bearing andesite",
            "rubric": "Half credit for quartz, half for rhyolite or a justified quartz-bearing andesite as compatible host.",
        },
        "B": {
            "answer": "Biotite; andesite or rhyolite",
            "rubric": "Half for biotite; half for andesite or rhyolite as a compatible host.",
        },
        "C": {
            "answer": "Plagioclase; basalt, andesite or rhyolite",
            "rubric": "Half for plagioclase feldspar; half for any of the listed compatible igneous hosts.",
        },
        "D": {
            "answer": "Olivine; basalt or a justified olivine-bearing andesite",
            "rubric": "Half for olivine; half for basalt or a justified olivine-bearing andesite as compatible host.",
        },
    },
)
repair(
    16,
    "The supplied triangle is labeled for plutonic rocks. The supplied observations identify A as an intermediate volcanic rock and C as a metamorphic rock. Explain why neither can be assigned its own literal rock-name field on this plutonic classification using these photographs alone.",
    "A requires the volcanic counterpart rather than a literal plutonic rock-name field; C is metamorphic and is not classified by igneous QAPF.",
    [
        "1 point for recognizing volcanic/plutonic distinction for A",
        "1 point for recognizing the igneous classification does not classify C",
    ],
    source="igneous",
)
repair(
    21,
    "Name one characteristic surface landform that can develop above a karst cave system and explain its connection to subsurface dissolution.",
    "A sinkhole or enclosed depression can form as dissolution enlarges subsurface openings and overlying material subsides or collapses.",
    [
        "1 point for sinkhole or appropriate closed depression",
        "1 point for connection to dissolution and subsidence/collapse",
    ],
    source="karst",
)
repair(
    32,
    "Name a crescent-shaped dune formed under a dominant wind direction and limited sand supply whose horns point downwind.",
    "Barchan dune",
    ["1 point for barchan"],
    source="sedimentary",
)
repair(
    37,
    "Use the supplied thin-section records and the QFL figure. For practice rocks A-C, name the appropriate sandstone type and select the matching labeled modal point A-F on the triangle. Answer as A: rock type, point; B: …; C: ….",
    "A: lithic greywacke, F; B: feldspathic greywacke, D; C: arkose, E",
    [
        "A: 2 points, B: 2 points, C: 2 points. Within each row, 1 point for sandstone type and 1 point for matching diagram point; total 6 points"
    ],
    "Supplementary practice thin-section records (framework Q/F/L percentages exclude matrix): A: Q5/F9/L86 with 25% fine matrix; B: Q20/F40/L40 with 20% fine matrix; C: Q10/F80/L10 with 3% matrix. Matrix-rich A/B are wackes; matrix-poor C is feldspar-rich arenite.",
    source="sedimentary",
    labeled_parts={
        "A": {
            "answer": "Lithic greywacke; F",
            "rubric": "Half for greywacke/lithic wacke, half for point F.",
        },
        "B": {
            "answer": "Feldspathic greywacke; D",
            "rubric": "Half for greywacke/feldspathic wacke, half for point D.",
        },
        "C": {
            "answer": "Arkose; E",
            "rubric": "Half for arkose/arkosic arenite, half for point E.",
        },
    },
)
repair(
    41,
    "Two rock samples have different bulk uranium concentrations. Does ordinary regional metamorphism directly change uranium nuclei into different elements? Explain. Then give two geological processes or source differences that can change bulk uranium abundance without that nuclear conversion.",
    "Ordinary metamorphism does not itself cause nuclear transmutation; bulk concentrations can differ through protolith chemistry, fluid transport, mineral redistribution or partial melting.",
    [
        "1 point for no direct metamorphic nuclear transmutation",
        "1 point distinguishing nuclear change from chemical redistribution",
        "1 point each for two valid factors: protolith composition, fluid transport, mineral redistribution, partial melting or related open-system processes",
    ],
    source="metamorphic",
)
repair(
    42,
    "In a possible continental-collision interpretation of the Limpopo Belt, state three possible responses: one affecting crustal thickness, one involving crustal melt, and one involving lateral deformation.",
    "Crustal thickening; partial melting/melt segregation under suitable thermal conditions; lateral extrusion or lateral shear/deformation.",
    [
        "1 point for crustal thickening",
        "1 point for possible partial melting/melt segregation",
        "1 point for lateral extrusion or appropriate lateral deformation",
    ],
    source="metamorphic",
)
repair(
    43,
    "A granite is described as a post-tectonic intrusion crystallized at 2.023 Ga. What relative timing does that establish? Does that age alone prove or reject a preceding microcontinent collision?",
    "The intrusion crystallized after the deformation it postdates; its age alone does not prove or reject the collision hypothesis.",
    [
        "1 point for postdating the specified deformation",
        "1 point for recognizing that independent evidence is needed to assess collision",
    ],
    source="metamorphic",
)
repair(
    44,
    "The photograph and supplied observations show bent, continuous mineral bands with recrystallized grains and no open brittle fracture. Identify the dominant deformation style and explain two relevant controls. Do not infer right- versus left-lateral sense from an unoriented photograph.",
    "Ductile deformation; plastic flow/recrystallization is favored by appropriate temperature and sufficiently slow strain rate, with mineralogy/fluids also relevant.",
    [
        "1 point for ductile deformation",
        "1 point for plastic flow/recrystallization rather than only brittle breaking",
        "1 point for a relevant control such as temperature, strain rate, mineralogy or fluids",
    ],
    source="metamorphic",
)
repair(
    57,
    "In the illustrative replacement depth log, the first dark-dolomite-breccia interval extends from 1100 to 1200 m. Calculate the midpoint depth in kilometers. Give a number in km.",
    "1.15",
    ["1 point for 1.15 km, tolerance 0.01 km"],
    "Illustrative replacement for missing source Image 4.1. The 1100-1200 m keyed interval is used to construct this practice log; this is not a recovered original diagram or an independently verified Tsumeb survey.",
    source="sedimentary",
    numeric=1.15,
    tolerance=0.01,
)
repair(
    58,
    "In the supplied corrected-practice model, acidic groundwater dissolves carbonate host rock, an opening collapses, and later mineral-bearing hydrothermal fluid enters the fracture/breccia network. Explain the two main stages of cavity and mineral-deposit formation.",
    "Dissolution and collapse create the cavity/breccia; later hydrothermal fluids circulate and precipitate minerals.",
    [
        "1 point for dissolution followed by collapse/brecciation",
        "1 point for later fluid circulation and mineral precipitation",
    ],
    source="karst",
)
repair(
    59,
    "The original missing pipe diagram cannot establish a universal depth-diversity relationship. Instead, explain three geological factors that can produce a diverse mineral assemblage in a steep mineralized pipe.",
    "Different host-rock chemistry; structural pathways for changing fluids; multiple mineralization or oxidation stages and changing redox/temperature conditions.",
    [
        "1 point each for three distinct supported factors: host-rock chemistry, fracture/fluid pathways, changing fluid chemistry/redox, multiple mineralization stages or temperature history; depth alone is insufficient"
    ],
    source="mineral",
)
QUARTZ = {
    "A": ["Citrine"],
    "B": ["Smoky quartz"],
    "C": ["Aventurine"],
    "D": ["Amethyst"],
    "E": ["Tiger's eye", "Tiger eye", "Hawk's eye", "Hawk eye"],
    "F": ["Opal"],
    "G": ["Agate", "Chalcedony"],
    "H": ["Milky quartz"],
    "I": ["Jasper"],
    "J": ["Rose quartz"],
}
QCON = "Supplementary practice records: A is transparent yellow Fe-bearing crystalline silica; B is smoky brown crystalline silica with irradiation-related Al defects; C is translucent quartz with reflective plate-like inclusions; D was originally purple Fe-bearing quartz before heating to orange/yellow; E contains parallel fibrous silica and displays a moving band of light; F is hydrated amorphous silica with ordered spheres and play-of-color; G is banded microcrystalline silica; H is white quartz with abundant microscopic fluid/gas inclusions; I is opaque inclusion-rich microcrystalline silica; J is massive pale pink quartz with microscopic fibrous inclusions. For D, identify the recorded parent variety, not its post-treatment color variety; for E, either the tiger-eye/hawk-eye family name is accepted."
repair(
    66,
    "Identify the silica varieties/mineraloid A-J using the supplied records. For D give its recorded parent variety. Write one labeled name per panel. F is an amorphous mineraloid rather than a crystalline quartz variety.",
    "; ".join(f"{k}: {v[0]}" for k, v in QUARTZ.items()),
    [
        "1 point per correct labeled identification; F must be recognized as opal, which is amorphous rather than crystalline quartz"
    ],
    QCON,
    source="quartz",
    identities=QUARTZ,
)
COLORS = {
    "A": "Fe-related yellow coloration in quartz",
    "B": "Irradiation-related Al-associated color centers",
    "C": "Reflective mineral inclusions, with Fe-bearing inclusions in the supplied yellow example",
    "D": "Fe-related color centers in the originally purple amethyst; heating changes its color centers",
    "E": "Aligned fibrous structure produces chatoyancy; iron-bearing material affects yellow-brown coloration",
    "F": "Diffraction/interference of light by ordered silica spheres creates play-of-color",
    "G": "Fine inclusions, often iron oxides/hydroxides, and compositional bands",
    "H": "Microscopic fluid/gas inclusions scatter light",
    "I": "Fine opaque inclusions, commonly iron oxides or clay",
    "J": "Microscopic fibrous inclusions in massive rose quartz scatter/selectively absorb light",
}
repair(
    67,
    "For each labeled silica specimen A-J, explain the usual physical or chemical origin of its color or optical effect, using the supplied specimen records. Give one labeled explanation per panel.",
    "; ".join(f"{k}: {v}" for k, v in COLORS.items()),
    [
        "1 point per correctly explained labeled mechanism; accept equivalent scientifically accurate descriptions"
    ],
    QCON,
    source="quartz",
    labeled_parts={
        k: {
            "answer": v,
            "rubric": "1 point for the stated mechanism or equivalent accurate wording; no credit for a contradictory mechanism.",
        }
        for k, v in COLORS.items()
    },
)
repair(
    68,
    "Using the supplied practice records, explain three departures from the common appearance of these silica materials: C is yellow instead of common green aventurine; D was purple and became orange/yellow after heating; E is blue rather than yellow-brown. Give a color-related feature and a mechanism for each, labeled C, D and E.",
    "C: yellow Fe-bearing reflective inclusions rather than common green fuchsite; D: heat-treated amethyst changes Fe-related color centers toward citrine-like color; E: blue hawk-eye fibrous material has less oxidized iron-bearing material than brown tiger-eye.",
    [
        "2 points per panel: 1 for stated appearance difference, 1 for plausible mechanism tied to the supplied record"
    ],
    QCON
    + " Additional practice record for E: fibrous material retains blue Fe-bearing components with little conversion to yellow-brown iron oxides.",
    source="quartz",
    labeled_parts={
        "C": {
            "answer": "Yellow instead of green due to Fe-bearing inclusions instead of green fuchsite",
            "rubric": "Half for appearance contrast, half for inclusion explanation.",
        },
        "D": {
            "answer": "Purple parent becomes orange/yellow after heating alters Fe-related color centers",
            "rubric": "Half for appearance/treatment contrast, half for Fe-related center change.",
        },
        "E": {
            "answer": "Blue hawk-eye compared with brown tiger-eye; less oxidation of Fe-bearing fibrous material",
            "rubric": "Half for blue versus brown contrast, half for iron oxidation-related explanation.",
        },
    },
)
repair(
    75,
    "Use the laboratory records for corundum panels C, J and I. C: name the stable orange-pink sapphire variety and its two recorded color contributors (3 points). J: name the yellow variety, give the stated iron charge and substitution site (3 points). I: identify the typical blue comparison panel (1 point). Label the answers C, J and I.",
    "C: padparadscha sapphire; chromium-related pink and iron-related yellow/orange. J: yellow sapphire; Fe3+ at Al3+ sites. I: blue sapphire.",
    [
        "C: 1 for padparadscha and 1 each for Cr-related pink and Fe-related yellow/orange",
        "J: 1 for yellow sapphire, 1 for Fe3+, 1 for substitution at Al sites",
        "I: 1 for blue sapphire",
    ],
    "Supplementary practice laboratory records (not inferred from color alone): C remains within an accepted orange-pink sapphire color range after color-stability testing; Cr-related pink absorption and Fe-related yellow/orange components are documented. J is yellow corundum with Fe3+ substituting at Al3+ sites. I is blue corundum with Fe-Ti intervalence charge transfer. Other sapphires can have different color mechanisms; these records define this exercise.",
    source="sapphire",
)
repair(
    82,
    "Identify organic materials A-C from the photographs and supplied provenance records. For each, give its name and one origin/provenance detail; use the more specific name where established.",
    "A: keshi pearl, non-bead-nucleated nacreous by-product of pearl culture; B: amber, mature fossil tree resin; C: copal, less mature resinous material.",
    ["For each material: 1 point for appropriate name, 1 for stated provenance/origin detail"],
    "Supplementary practice provenance: A consists of nacreous, non-bead-nucleated pearl-culture by-products formed unintentionally during cultivation; B is confirmed mature fossil tree resin; C is resin confirmed less polymerized/crosslinked than B. A photograph alone cannot establish the keshi production history or the amber/copal maturity distinction.",
    source="pearl",
    labeled_parts={
        "A": {
            "answer": "Keshi pearl; non-bead-nucleated nacreous pearl-culture by-product",
            "rubric": "Half for keshi pearl (pearl alone half of that identity criterion), half for non-bead-nucleated culture by-product/nacreous origin.",
        },
        "B": {
            "answer": "Amber; mature fossil tree resin",
            "rubric": "Half for amber, half for fossil tree resin origin (not sap).",
        },
        "C": {
            "answer": "Copal; less mature resin with less polymerization/crosslinking",
            "rubric": "Half for copal, half for less mature resin/polymerization explanation.",
        },
    },
)
repair(
    83,
    "Explain how amber forms from tree resin. Then compare the maturation of copal and amber without assuming a universal sharp numerical age boundary.",
    "Resin matures through volatile loss and polymerization/crosslinking; copal is generally less mature/less polymerized than amber, with chemistry and history affecting the distinction.",
    [
        "1 point for tree resin rather than sap",
        "1 point for maturation/polymerization/volatile-loss mechanism",
        "1 point for less mature copal comparison without a universal age cutoff",
    ],
    source="amber",
)
repair(
    84,
    "Explain amber formation and correct the claim that resin must pass successively through chemical classes I-V. Address: original material (1 point), polymerization/crosslinking (2), volatile loss (1), what the chemical classes represent (2), and whether a universal class-by-class hardness sequence follows (2).",
    "Tree resin matures by polymerization/crosslinking and volatile loss. Classes I-V describe alternative chemical compositions, not successive chronological stages; no universal I-to-V hardness sequence follows.",
    [
        "1 point for tree resin",
        "2 for polymerization/crosslinking",
        "1 for volatile loss",
        "2 for alternative chemical compositions rather than chronological stages",
        "2 for no universal class-by-class hardness progression",
    ],
    source="amber",
)
FINAL_SLUGS = [
    "rhodochrosite",
    "stibnite",
    "tremolite",
    "kaolinite",
    "zincite",
    "beryl",
    "agate-chalcedony",
    "celestite-celestine",
    "graphite",
    "siderite",
    "rutile",
    "dioptase",
    "fluorapatite",
    "rhodonite",
    "orthoclase-feldspar",
    "goethite-limonite",
    "stilbite",
    "dolomite",
    "chalcopyrite",
    "actinolite",
    "satin-spar-fibrous-gypsum",
    "ulexite",
    "prehnite",
    "lepidolite",
    "grossular",
]


def depth_asset():
    raw = b"""<svg xmlns="http://www.w3.org/2000/svg" width="960" height="500" viewBox="0 0 960 500"><rect width="960" height="500" fill="#fff"/><text x="35" y="45" font-size="23" font-family="sans-serif">Illustrative replacement depth log (not the original Image 4.1)</text><text x="35" y="80" font-size="18" font-family="sans-serif">Depth below reference surface (m); synthetic practice interval</text><path d="M150 120V430" stroke="#222" stroke-width="3"/><g font-family="sans-serif" font-size="20"><text x="60" y="140">1000</text><text x="60" y="240">1100</text><text x="60" y="340">1200</text><text x="60" y="440">1300</text><rect x="170" y="130" width="260" height="100" fill="#ddd" stroke="#444"/><rect x="170" y="230" width="260" height="100" fill="#514a41" stroke="#222"/><rect x="170" y="330" width="260" height="100" fill="#ddd" stroke="#444"/><text x="460" y="190">Carbonate host rock</text><text x="460" y="285">First dark-dolomite-breccia interval</text><text x="460" y="380">Carbonate host rock</text></g></svg>"""
    sha = hashlib.sha256(raw).hexdigest()
    MEDIA.mkdir(parents=True, exist_ok=True)
    (MEDIA / f"{sha}.svg").write_bytes(raw)
    return {
        "kind": "figure",
        "url": f"/static/media/rm-b086-corrected/{sha}.svg",
        "sha256": sha,
        "content_type": "image/svg+xml",
        "width": 960,
        "height": 500,
        "alt": "Illustrative depth log. First dark dolomite breccia interval: 1100 to 1200 meters.",
        "attribution": "Original illustrative replacement diagram for corrected practice; not recovered source Image 4.1.",
    }


_BASE_REPAIRS = deepcopy(REPAIRS)


def additional_repairs(original):
    by_position = {i["position"]: i for i in original["items"]}

    def amend(pos, stem=None, *parts, criteria=None, context="", answer=None, **extra):
        if parts:
            if isinstance(parts[0], list):
                criteria = parts[0]
                if len(parts) > 1:
                    context = parts[1]
            else:
                answer = parts[0]
                if len(parts) > 1:
                    criteria = parts[1]
                if len(parts) > 2:
                    context = parts[2]
        src = by_position[pos]
        repair(
            pos,
            stem or src["stem"],
            answer or src["proposed_reference_answer"],
            criteria or [f"{src['points']:g} points using the stated independent criteria"],
            context,
            **extra,
        )

    amend(
        5,
        "The Never Summer complex includes ignimbrite deposits. (a) Define ignimbrite and identify its matching specimen from A-D (2 points). (b) Explain one typical behavior of gas-rich intermediate/silicic magma and distinguish viscous lava from a rapid pyroclastic current (2 points). (c) Explain how slab rollback can promote sustained melt generation, including one control on explosivity (3 points).",
        [
            "a: 1 for pyroclastic density-current deposit, 1 for B/tuff",
            "b: 1 for relatively viscous/gas-rich magma and possible explosive eruption, 1 for distinction between lava and fast fragmented pyroclastic currents",
            "c: 1 for retreat of slab/trench, 1 for extension/upwelling/melt generation, 1 for a composition/volatile control on explosivity",
        ],
        source="igneous",
    )
    amend(
        6,
        "Match the outcrop labels A-C in Image 1.1 to rock names, then give the corresponding specimen letters from the four-specimen grid. Andesite and basaltic andesite are accepted names for the source specimen A in this exercise.",
        [
            "1 each for outcrop A tuff, B basaltic andesite/andesite, C rhyolite",
            "1 for the complete outcrop-to-specimen mapping B, A, D",
        ],
        source="nps",
    )
    REPAIRS[3]["identities"]["A"].append("Basaltic andesite")
    amend(
        8,
        "Complete the Bowen diagram as four labeled answer groups: A: discontinuous minerals from high to low temperature; B: high- and low-temperature continuous-series endmembers; C: three residual low-temperature minerals; D: upward versus downward compositional enrichment. Each group is worth 1 point.",
        [
            "A: 0.25 per correctly ordered mineral: olivine, pyroxene, amphibole, biotite",
            "B: 0.5 each for Ca-rich anorthite and Na-rich albite endpoints",
            "C: one third of a point each for potassium feldspar, muscovite and quartz",
            "D: 0.5 each for Mg/Fe upward and Na/K/Si downward",
        ],
        source="igneous",
        labeled_parts={
            "A": {
                "answer": "Olivine, pyroxene, amphibole, biotite",
                "rubric": "One quarter credit per mineral in the correct position in this high-to-low-temperature order.",
            },
            "B": {
                "answer": "Calcium-rich anorthite to sodium-rich albite",
                "rubric": "Half credit for each correct continuous-series endpoint and direction.",
            },
            "C": {
                "answer": "Potassium feldspar, muscovite, quartz",
                "rubric": "One third credit per correct residual mineral; order is not required.",
            },
            "D": {
                "answer": "Mg/Fe upward; Na/K/Si downward",
                "rubric": "Half credit for each correct enrichment direction; do not require Al.",
            },
        },
    )
    amend(
        15,
        "Phenocrysts may grow by Ostwald ripening. Explain dissolution, growth and energy change (3 points). Can crystals preserved in an extrusive rock have undergone ripening in a magma reservoir before eruption? Explain briefly (1 point).",
        [
            "1 for smaller/high-curvature crystals dissolving",
            "1 for growth of larger crystals by material transport",
            "1 for lowering interfacial free energy",
            "1 for yes, ripening may precede eruption; quenching limits later growth",
        ],
        source="igneous",
    )
    amend(
        17,
        "Assume an intrusive rock contains more than 90% mafic minerals and more than 90% of the whole rock is olivine, the mineral shown in phenocryst D. Name the appropriate broad classification system and the resulting olivine-rich rock name.",
        [
            "1 for an ultramafic olivine-pyroxene classification rather than ordinary QAPF",
            "1 for dunite",
        ],
        source="igneous",
    )
    amend(
        18,
        "Use the supplied carbonate observations to identify practice rock types X and Y associated with this cave setting.",
        ["1 point for limestone X", "1 point for dolostone Y"],
        "Illustrative practice observations: X consists predominantly of calcite and reacts strongly with dilute acid; Y is a sedimentary carbonate rock consisting predominantly of dolomite and reacts more strongly when powdered. These observations are supplied practice data, not inferred from the cave photograph.",
        source="karst",
    )
    amend(
        22,
        "Water drips from a stalactite overhead. Explain how stalactites and the stalagmites beneath them form.",
        [
            "1 for calcite/carbonate precipitation as water loses CO2",
            "1 for ceiling growth of stalactites and floor growth of stalagmites",
        ],
        source="karst",
    )
    amend(
        25,
        "For minerals A-D, describe a typical formation environment and, where applicable, the sources involved in secondary formation. Do not assume that every occurrence of every mineral must be secondary.",
        [
            "1 point for each geologically appropriate labeled occurrence, with phosphate source required for phosphate minerals and oxidation context for malachite/pyromorphite; primary bornite occurrences accepted"
        ],
    )
    amend(
        27,
        "At seafloor hydrothermal vents, what causes the black-smoker appearance?",
        [
            "1 point for precipitation of fine dark metal sulfide particles",
            "1 point for mixing hot metal-bearing fluid with cold seawater; not combustion",
        ],
        source="igneous",
    )
    amend(
        30,
        criteria=[
            "1 point for low-energy conditions generally favoring accumulation of finer sediment over gravel",
            "1 point for correctly using transport/deposition/erosion regions of the supplied chart and distinguishing suspended transport from deposition",
        ],
        source="sedimentary",
    )
    amend(
        31,
        "Identify dune forms A-F. For each, name the form and describe a compatible wind regime or horn/crest relationship; do not give absolute compass directions from an unoriented illustration. Write labeled answers A-F.",
        [
            "For each panel: 0.5 point for form and 0.5 for compatible wind regime/shape relationship"
        ],
        source="sedimentary",
        labeled_parts={
            "A": {
                "answer": "Barchan; horns point downwind under a dominant wind direction",
                "rubric": "Half for barchan/crescentic form, half for downwind horns/dominant wind.",
            },
            "B": {
                "answer": "Longitudinal/linear dune; ridge broadly parallel to resultant transport with bidirectional winds",
                "rubric": "Half for longitudinal/linear form, half for compatible along-ridge/resultant or bidirectional regime.",
            },
            "C": {
                "answer": "Transverse dune; crests transverse to dominant wind",
                "rubric": "Half for transverse form, half for crests roughly perpendicular to dominant transport.",
            },
            "D": {
                "answer": "Parabolic dune; anchored arms extend upwind",
                "rubric": "Half for parabolic, half for upwind/anchored arms.",
            },
            "E": {
                "answer": "Barchanoid ridges; linked crescent dunes transverse to dominant wind",
                "rubric": "Half for barchanoid/barchanoid ridge, half for linked crescents or transverse dominant-wind relation.",
            },
            "F": {
                "answer": "Star dune; multiple arms and multidirectional winds",
                "rubric": "Half for star dune, half for multidirectional wind regime.",
            },
        },
    )
    REPAIRS[37]["stem"] += (
        " Practice-rock letters A-C identify rows in the data table; diagram-point letters A-F identify positions on the QFL triangle and are a separate label set."
    )
    REPAIRS[37]["data_table"] = {
        "headers": ["Practice rock", "Q (%)", "F (%)", "L (%)", "Fine matrix (%)"],
        "rows": [
            ["A", "5", "9", "86", "25"],
            ["B", "20", "40", "40", "20"],
            ["C", "10", "80", "10", "3"],
        ],
    }
    amend(
        39,
        "Partial melting accompanies high-grade metamorphism in the Limpopo setting. State a plausible igneous material crystallized from the melt, identify the melt-derived component in migmatite, and explain one compositional limitation on the inference.",
        [
            "1 for granite/leucogranite or appropriate granitic igneous material",
            "1 for melt-derived light leucosome or correctly qualified migmatite",
            "1 for dependence on protolith and melting conditions; granulite alone is not crystallized melt",
        ],
        source="metamorphic",
    )
    REPAIRS[44]["stem"] = REPAIRS[44]["stem"].replace(
        "two relevant controls", "one relevant control"
    )
    amend(
        45,
        "Identify the banded rock and the vein material using the photograph and supplied observations, then explain a possible formation process for each. Do not assume that metamorphism necessarily produces the vein material.",
        [
            "1 for gneiss",
            "1 for native gold",
            "1 for metamorphic recrystallization/deformation producing compositional banding",
            "1 for hydrothermal transport and precipitation of gold; fluids may have varied origins",
        ],
        "Illustrative practice observations: the host is a coarse, compositionally banded metamorphic rock. The yellow vein material has been assayed as native Au, is malleable, has hardness about 2.5-3 and very high density. The original photograph alone does not establish the vein identity.",
        source="metamorphic",
    )
    amend(
        48,
        "Among specimens F-J, identify any two minerals that can help constrain metamorphic grade in suitable assemblages, giving specimen letters and mineral names. Explain two conditions needed for a reliable interpretation.",
        "F/garnet, G/muscovite and J/biotite can be used in suitable contexts; interpretation requires appropriate bulk composition and mineral-assemblage/stability context, not a unique grade from one grain.",
        [
            "1 each for any two of F/garnet, G/muscovite and J/biotite",
            "1 for appropriate bulk composition",
            "1 for assemblage/stability context and recognizing that one mineral does not uniquely fix grade",
        ],
        source="metamorphic",
    )
    amend(
        60,
        "Use the simplified four-stage practice history: marine sedimentation, tectonic deformation, hydrothermal mineralization, and later oxidation. Explain the contribution of each stage to host-rock or mineral formation. Label stages A-D, 2 points each.",
        [
            "2 points per correctly explained stage; allow scientifically appropriate overlaps rather than an absolute four-step chronology"
        ],
        labeled_parts={
            "A": {
                "answer": "Marine carbonate sedimentation creates limestone/dolostone host rock",
                "rubric": "Half for marine carbonate deposition, half for host-rock formation.",
            },
            "B": {
                "answer": "Deformation/faults create or reactivate fluid pathways",
                "rubric": "Half for tectonic deformation/fracturing, half for fluid pathways.",
            },
            "C": {
                "answer": "Hydrothermal fluids alter/replace host carbonate and deposit metal sulfides",
                "rubric": "Half for hydrothermal alteration/transport, half for sulfide precipitation/replacement.",
            },
            "D": {
                "answer": "Oxygenated groundwater alters primary ores and can form secondary minerals",
                "rubric": "Half for oxidation/weathering by oxygenated water, half for secondary mineral formation; oxidation is not synonymous with enrichment.",
            },
        },
    )
    names = [
        "Bornite",
        "Galena",
        "Azurite",
        "Sphalerite",
        "Malachite",
        "Dioptase",
        "Calcite",
        "Pyrite",
        "Chalcopyrite",
        "Dolomite",
    ]
    slugs = [
        "bornite",
        "galena",
        "azurite",
        "sphalerite",
        "malachite",
        "dioptase",
        "calcite",
        "pyrite",
        "chalcopyrite",
        "dolomite",
    ]
    data = load_rows()
    notes = "Supplementary illustrative diagnostic records:\n" + "\n".join(
        chr(65 + i)
        + " — "
        + observed(data[slug])
        + "; supplied composition "
        + data[slug].get("formula", "")
        for i, slug in enumerate(slugs)
    )
    amend(
        61,
        "Identify minerals A-J from the photograph and supplied diagnostic records. Write one labeled identity per panel.",
        "; ".join(chr(65 + i) + ": " + name for i, name in enumerate(names)),
        ["1 point for each correct labeled identity"],
        notes,
        identities={
            chr(65 + i): [name] + data[slug].get("accept", [])
            for i, (name, slug) in enumerate(zip(names, slugs))
        },
    )
    stages = {k: ("primary" if k in "ABDGHI" else "secondary") for k in "ABCDEFGHIJ"}
    amend(
        62,
        "Classify each mineral A-J as primary/host-stage or secondary relative to the supplied paragenetic record. Write one labeled classification per panel; the classification concerns this occurrence, not all occurrences of a species.",
        "; ".join(k + ": " + v for k, v in stages.items()),
        ["0.5 point for each of ten classifications"],
        "Illustrative paragenetic record: G belongs to original carbonate host rock. A, B, D, H and I precipitated during the primary hydrothermal ore stage. C, E and F formed during later oxidation/alteration. J was deposited by later weathering-associated groundwater.",
        labeled_parts={
            k: {
                "answer": v,
                "accepted": [v, "primary/host-stage"]
                if v == "primary"
                else [v, "secondary mineral"],
                "rubric": "Full credit for the classification appropriate to the supplied stage; no credit for the opposite classification.",
            }
            for k, v in stages.items()
        },
    )
    amend(
        64,
        criteria=[
            "1 point for thin-film optical interference on A",
            "1 point for thin-film optical interference on I",
            "1 point for variable alteration/tarnish film thickness",
            "1 point for variable film/substrate chemistry or treatment; no universal thiosulfate requirement",
        ],
    )
    amend(
        65,
        criteria=[
            "1 point for common Cu2+",
            "2 points for coordination/bond/electronic-environment effects on absorption",
            "1 point for dioptase as ring silicate",
            "1 point for azurite/malachite as different basic carbonates",
            "1 point for recognizing Cu need not change oxidation state",
        ],
    )
    for pos in [66, 67, 68]:
        REPAIRS[pos]["context"] = (
            REPAIRS[pos]["context"]
            .replace(
                "C is translucent quartz with reflective plate-like inclusions",
                "C is translucent quartz with yellow Fe-bearing reflective plate-like inclusions",
            )
            .replace(
                "E contains parallel fibrous silica and displays a moving band of light",
                "E contains parallel fibrous silica with iron-bearing material and displays a moving band of light",
            )
        )
    amend(
        69,
        "For panels C, E and F, name the optical effect and explain the responsible structure. Each labeled part is worth one third of the 4-point total; half of that part is for the effect and half for its cause.",
        [
            "Each of three labeled parts earns one third of 4 points; the effect and structural cause divide that part equally"
        ],
        REPAIRS[66]["context"],
        labeled_parts={
            "C": {
                "answer": "Aventurescence from reflective/scattering platy inclusions",
                "rubric": "Half for aventurescence, half for platy inclusions reflecting/scattering light.",
            },
            "E": {
                "answer": "Chatoyancy from aligned fibrous structure",
                "rubric": "Half for chatoyancy/cat-eye band, half for aligned fibers.",
            },
            "F": {
                "answer": "Play of color from diffraction/interference by ordered silica spheres",
                "rubric": "Half for play of color, half for ordered-sphere diffraction/interference.",
            },
        },
    )
    amend(
        70,
        criteria=[
            "1 point for I/jasper",
            "1 point for impure microcrystalline silica with inclusions rather than a single pure mineral",
            "1 point for a valid sedimentary occurrence such as chert/jasper in banded iron formation; other justified silica-rich sedimentary occurrences accepted",
        ],
    )

    REPAIRS[2]["context"] = (
        "Supplied NPS geological context: the Never Summer Igneous Complex includes roughly 27-29 Ma volcanic/intrusive rocks; most park bedrock is much older granite and gneiss. Numerical ages are context, not separately required scoring elements."
    )
    REPAIRS[5]["labeled_parts"] = {
        "A": {
            "answer": "Ignimbrite is a pyroclastic density-current deposit, commonly tuff, specimen B",
            "points": 2,
            "rubric": "Half for pyroclastic density-current deposit; half for B/tuff.",
        },
        "B": {
            "answer": "Relatively viscous gas-rich silicic/intermediate magma can erupt explosively; rapid pyroclastic currents carry fragmented material rather than being low-viscosity lava",
            "points": 2,
            "rubric": "Half for viscous/gas-rich and possible explosive behavior; half for distinguishing lava from fast pyroclastic currents.",
        },
        "C": {
            "answer": "Slab/trench retreat promotes extension and mantle upwelling/melting; composition and volatiles influence explosivity",
            "points": 3,
            "rubric": "One third each for retreat, extension/upwelling/melting, and a composition/volatile control on explosivity.",
        },
    }
    REPAIRS[6]["context"] = (
        "Illustrative source-compatible outcrop records: outcrop A is consolidated pyroclastic ash, outcrop B is intermediate to basaltic-intermediate volcanic rock, outcrop C is a felsic volcanic flow. The four-specimen grid uses B for ash-rich rock, A for intermediate volcanic rock and D for felsic flow-banded rock."
    )
    REPAIRS[6]["labeled_parts"] = {
        "A": {"answer": "Tuff", "rubric": "Full for tuff/ash-flow tuff."},
        "B": {
            "answer": "Basaltic andesite",
            "accepted": ["Andesite"],
            "rubric": "Full for basaltic andesite or andesite in this source exercise.",
        },
        "C": {"answer": "Rhyolite", "rubric": "Full for rhyolite."},
        "D": {
            "answer": "B, A, D respectively",
            "rubric": "One third credit for each correct matching specimen letter, in outcrop A/B/C order.",
        },
    }
    amend(
        12,
        "If the lava were more mafic, which surface forms could it develop, and what conditions favor smooth pahoehoe versus clinkery aa?",
        [
            "1 point for recognizing that mafic lava can form either pahoehoe or aa",
            "1 point for smooth/hotter/lower effective viscosity or low-strain pahoehoe conditions",
            "1 point for increased cooling/crystallization/effective viscosity or strain favoring aa",
        ],
        source="igneous",
    )
    REPAIRS[15]["labeled_parts"] = {
        "A": {
            "answer": "Smaller high-curvature crystals dissolve, material moves through melt and larger crystals grow, reducing interfacial energy",
            "points": 3,
            "rubric": "One third each for dissolution of smaller crystals, material transfer/growth of larger ones, and reduction of interfacial energy.",
        },
        "B": {
            "answer": "Yes, crystals in an extrusive rock may have ripened in a reservoir before eruption; quenching limits later growth",
            "points": 1,
            "rubric": "Full for pre-eruption reservoir ripening with a correct explanation; do not require post-eruption ripening.",
        },
    }
    REPAIRS[15]["stem"] = (
        "A: Explain Ostwald ripening of phenocrysts by dissolution, growth and energy change (3 points). B: Can crystals preserved in an extrusive rock have undergone this process in a magma reservoir before eruption? Explain (1 point)."
    )
    REPAIRS[16]["labeled_parts"] = {
        "A": {
            "answer": "Use a volcanic counterpart rather than a literal plutonic rock-name field; the photo alone gives no exact mode",
            "rubric": "Full for the volcanic/plutonic distinction for A.",
        },
        "C": {
            "answer": "The metamorphic rock is not classified by igneous QAPF",
            "rubric": "Full for recognizing that C falls outside igneous QAPF.",
        },
    }
    REPAIRS[17]["labeled_parts"] = {
        "A": {
            "answer": "Ultramafic olivine-orthopyroxene-clinopyroxene classification",
            "rubric": "Full for the ultramafic mineral-modal system rather than ordinary QAPF.",
        },
        "B": {"answer": "Dunite", "rubric": "Full for dunite given over 90% whole-rock olivine."},
    }
    REPAIRS[17]["stem"] = (
        "For a rock with more than 90% whole-rock olivine and more than 90% mafic minerals, answer A: the appropriate broad modal classification system; B: the olivine-rich rock name. Each part is worth 1 point."
    )
    amend(
        24,
        "Identify minerals A-D using the original image and supplied illustrative diagnostic compositions. Write one labeled identity per panel; do not assume all occurrences are secondary.",
        "A: Fluorapatite; B: Pyromorphite; C: Bornite; D: Malachite",
        ["1 point for each correct labeled mineral"],
        "Illustrative diagnostic compositions: A is Ca5(PO4)3F; B is Pb5(PO4)3Cl; C is Cu5FeS4; D is Cu2CO3(OH)2. These supplied practice records resolve photograph ambiguity.",
        identities={
            "A": ["Fluorapatite", "Apatite"],
            "B": ["Pyromorphite"],
            "C": ["Bornite"],
            "D": ["Malachite"],
        },
    )
    amend(
        29,
        "For sand described only as moving water faster than 20 cm/s, does the supplied chart establish a unique erosion, transport or deposition state? Give the additional information needed.",
        "No; precise grain diameter and actual flow velocity relative to the chart boundaries are needed.",
        [
            "0.5 point for no unique state",
            "0.5 point for needing specified diameter and actual velocity/chart position",
        ],
        source="sedimentary",
    )
    REPAIRS[41]["reference_answer"] = (
        "Ordinary regional metamorphism does not directly transmute uranium nuclei. Measured bulk uranium concentrations may differ because of protolith composition or open-system addition/removal of fluids or melt. Redistribution among minerals or sampled domains may alter a particular sample without changing the total uranium of a closed whole-rock system."
    )
    REPAIRS[41]["criteria"] = [
        "1 point for no direct metamorphic nuclear transmutation",
        "1 point distinguishing nuclear change from chemical transport/redistribution",
        "1 point each for any two valid source, transport, open-system fluid/melt gain/loss, alteration, weathering, deposition or sampling explanations; closed-system redistribution alone cannot change total whole-rock uranium",
    ]
    REPAIRS[45]["reference_answer"] = (
        "The host is gneiss, produced by metamorphic recrystallization/deformation and compositional banding. The vein is native gold, plausibly transported and precipitated by hydrothermal fluids of metamorphic, magmatic or mixed origin; ordinary metamorphism does not necessarily produce gold."
    )
    amend(
        52,
        criteria=[
            "1 point for re-equilibration under lower-temperature retrograde conditions",
            "1 point for an appropriate setting/process such as cooling during uplift/exhumation, decompression or fluid-assisted hydration; external fluid is not required",
        ],
        source="metamorphic",
    )
    amend(
        56,
        criteria=[
            "1 point for contrasting oxidation/redox zones and fluid pathways",
            "1 point for how host chemistry, available metals, pH or repeated alteration can produce different assemblages",
        ],
    )
    amend(
        63,
        "Use broad chemical class as the meaning of family. A: list the carbonate panels (1 point). B: list the sulfide panels (2 points). C: explain a possible azurite-to-malachite alteration relationship (1 point). D: explain how calcite can be replaced by dolomite (1 point). Other panels need not be grouped.",
        "A: C, E, G, J; B: A, B, D, H, I; C: changing carbonate-fluid chemistry can favor malachite replacing azurite; D: Mg-bearing fluids promote dolomitization/replacement of calcite.",
        [
            "A: 1 point for carbonate set C/E/G/J, partial per correct inclusion without contradictions",
            "B: 2 points for sulfide set A/B/D/H/I, partial per correct inclusion without contradictions",
            "C: 1 for a scientifically valid Cu-carbonate alteration relationship",
            "D: 1 for Mg-bearing fluid replacement/dolomitization",
        ],
        labeled_parts={
            "A": {
                "answer": "C, E, G, J",
                "points": 1,
                "rubric": "One quarter credit per correct carbonate letter; deduct proportionally for extra wrong letters.",
            },
            "B": {
                "answer": "A, B, D, H, I",
                "points": 2,
                "rubric": "One fifth credit per correct sulfide letter; deduct proportionally for extra wrong letters.",
            },
            "C": {
                "answer": "Changing fluid chemistry/carbonate conditions can replace azurite with malachite",
                "points": 1,
                "rubric": "Full for a valid Cu-carbonate alteration explanation without claiming Cu must oxidize.",
            },
            "D": {
                "answer": "Mg-bearing fluids replace calcite to form dolomite",
                "points": 1,
                "rubric": "Full for Mg addition/replacement/dolomitization.",
            },
        },
    )
    hosts = [
        "Spodumene",
        "Beryl",
        "Corundum",
        "Beryl",
        "Spodumene",
        "Beryl",
        "Olivine",
        "Corundum",
        "Corundum",
        "Corundum",
    ]
    varieties = [
        "Kunzite",
        "Morganite",
        "Padparadscha sapphire",
        "Emerald",
        "Hiddenite",
        "Aquamarine",
        "Peridot",
        "Ruby",
        "Blue sapphire",
        "Yellow sapphire",
    ]
    gem_notes = "Supplementary illustrative laboratory records: A/E are LiAlSi2O6 (A pink-lilac, E chromium-green); B/D/F are Be3Al2Si6O18 (B pink, D chromium-green, F blue); C/H/I/J are Al2O3 (C stable orange-pink after color-stability testing, H red, I blue, J yellow); G is gem-quality (Mg,Fe)2SiO4 with olive-green color. Supplied records, not photo color alone, establish host composition and variety for this exercise."
    amend(
        71,
        "Identify the host mineral of each gemstone A-J, using the supplied laboratory records. Give the host mineral or listed mineral-group identity (olivine is an accepted group), not only the gem variety name, in labeled answers A-J.",
        "; ".join(chr(65 + i) + ": " + v for i, v in enumerate(hosts)),
        ["1 point per correctly named host mineral"],
        gem_notes,
        identities={chr(65 + i): [v] for i, v in enumerate(hosts)},
    )
    amend(
        72,
        "For each gemstone A-J, give the named gemstone variety specified by the supplied composition and color records. Write one labeled variety name per panel.",
        "; ".join(chr(65 + i) + ": " + v for i, v in enumerate(varieties)),
        ["1 point per correct variety; accept sapphire for I when its blue color is implicit"],
        gem_notes,
        identities={
            chr(65 + i): [v] + (["Sapphire"] if i == 8 else []) for i, v in enumerate(varieties)
        },
    )
    amend(
        74,
        "Explain why the historical precious-gem category is not a universal scientific value ranking. Give at least two relevant attributes associated with the trade category.",
        [
            "1 point for a historical/trade category rather than a universal scientific class or ranking",
            "1 point for at least two relevant attributes such as rarity, beauty, durability or tradition",
        ],
    )
    amend(
        80,
        "Suggest a green gem that could substitute visually for emerald in terms of color, and justify the comparison. A justified alternative is acceptable.",
        [
            "1 point for green/verdelite tourmaline or another defensible green gem",
            "1 point for explaining the match to visible green color; no unique best material is required",
        ],
    )
    amend(
        81,
        "Suggest a green gem substitute for emerald with a defensible brilliance and wear comparison. Explain one optical reason and one durability consideration; distinguish scratch resistance from toughness or treatment stability.",
        [
            "1 point for a defensible gem such as tsavorite with an optical/brilliance justification",
            "1 point for a scientifically defensible durability comparison distinguishing hardness from toughness or treatment stability; justified alternatives accepted",
        ],
    )

    amend(
        19,
        answer="Dolomitization occurs when Mg-bearing fluids move through limestone and replace/recrystallize calcite as dolomite, incorporating Mg into the Ca-Mg carbonate structure and commonly releasing some Ca.",
        criteria=[
            "1 point for Mg-bearing fluids",
            "1 point for calcite-to-dolomite replacement/recrystallization",
            "1 point for the Ca-Mg carbonate compositional change",
        ],
        source="sedimentary",
    )
    REPAIRS[39]["criteria"][-1] = (
        "1 point for any one valid limitation such as protolith bulk composition, source mineralogy or degree of melting; do not require multiple limitations"
    )
    REPAIRS[64]["reference_answer"] = (
        "Both bornite A and chalcopyrite I can show iridescence through thin-film interference. Their different sulfide substrates and alteration-film compositions and thicknesses can produce different color patterns; no universal thiosulfate-film composition is required."
    )
    REPAIRS[64]["criteria"] = [
        "1 point for thin-film interference on A",
        "1 point for thin-film interference on I",
        "1 point for different sulfide substrates",
        "1 point for different film compositions or thicknesses affecting color",
    ]
    REPAIRS[70]["stem"] = (
        "Which silica specimen contains a high proportion of other minerals or inclusions? Describe its material type and give a valid sedimentary occurrence where similar silica-rich material may be found."
    )

    amend(
        73,
        "Name any four panels in the traditional precious-gem trade category. Give their specimen letters and gem names. All five qualifying panels are also accepted for the 4-point maximum; this is not a scientific value ranking.",
        "Any four of C/padparadscha sapphire, D/emerald, H/ruby, I/blue sapphire, J/yellow sapphire; all five also earn the maximum.",
        [
            "1 point per correctly identified qualifying panel, maximum 4; C, D, H, I and J are valid; no requirement to name an unasked fifth panel"
        ],
    )
    amend(
        79,
        "Suppose gemstone D is confirmed to have surface-reaching fractures filled with oil or resin. Give four labeled answers: A: the gem variety; B: the clarity treatment; C: why ultrasonic or steam cleaning is risky; D: a suitable gentle cleaning method.",
        "A: Emerald; B: oil/resin fracture filling; C: ultrasonic/steam cleaning can disturb fillers or worsen fractures; D: gentle warm soapy water.",
        ["1 point per labeled part"],
        "This is a supplied treatment scenario; the photograph alone does not establish treatment, and not every emerald is oil-filled.",
        labeled_parts={
            "A": {"answer": "Emerald", "rubric": "Full for emerald."},
            "B": {
                "answer": "Oil or resin fracture filling",
                "rubric": "Full for oil/resin filling of fractures to improve apparent clarity.",
            },
            "C": {
                "answer": "Ultrasonic or steam cleaning can disturb fillers or worsen fractures",
                "rubric": "Full for a correct filler/fracture risk; do not claim gentle cleaning is impossible.",
            },
            "D": {
                "answer": "Gentle warm soapy water",
                "rubric": "Full for gentle warm soapy water with appropriate care.",
            },
        },
    )

    REPAIRS[45]["stem"] = (
        "The field record identifies the banded host as gneiss. Name its broad rock class and identify the vein material from the supplied assay/physical observations. Explain one formation process for each."
    )
    REPAIRS[45]["reference_answer"] = (
        "The host belongs to the metamorphic rock class; the assayed vein material is native gold. Gneissic banding develops through metamorphic recrystallization/deformation and compositional segregation. Gold can be transported and precipitated by hydrothermal fluids of varied origins."
    )
    REPAIRS[45]["criteria"] = [
        "1 point for metamorphic rock class",
        "1 point for native gold from the Au assay/physical observations",
        "1 point for metamorphic recrystallization/deformation/compositional banding",
        "1 point for hydrothermal transport/precipitation of gold; no necessary purely metamorphic fluid origin",
    ]

    amend(
        20,
        "Explain how rain/soil water can enlarge fractures into carbonate caves. Name the natural acid-forming process, the dissolution process and the relevant rock/mineral susceptibility.",
        "Water takes up carbon dioxide to form carbonic acid; the weakly acidic water dissolves carbonate and enlarges openings; calcite-rich limestone is susceptible.",
        [
            "1 point for CO2 uptake/carbonic-acid formation",
            "1 point for acid dissolution/enlargement of fractures",
            "1 point for susceptible carbonate/calcite-rich rock; natural HCl is not required",
        ],
        source="karst",
    )
    amend(
        78,
        "Give one plausible igneous-related geological setting for gemstones D and E. Do not assume that all occurrences of either gem formed in one rock type. Label answers D and E.",
        "D: pegmatite-related metasomatic/hydrothermal setting for emerald; E: granitic pegmatite for hiddenite/spodumene.",
        [
            "1 point for a justified pegmatite/intrusion-related metasomatic or hydrothermal occurrence of D",
            "1 point for granitic pegmatite for E; justified alternatives accepted",
        ],
        labeled_parts={
            "D": {
                "answer": "Pegmatite/intrusion-related metasomatic or hydrothermal setting for emerald",
                "rubric": "Full for a scientifically justified igneous-related occurrence; do not require every emerald to occur directly in pegmatite.",
            },
            "E": {
                "answer": "Granitic pegmatite",
                "rubric": "Full for granitic pegmatite or a justified equivalent igneous-related occurrence.",
            },
        },
    )
    amend(
        85,
        "For organic specimen A, explain pearl formation (3 points). Then B: name one marine cultured pearl group (1 point); C: name one freshwater-origin or non-bead-nucleated cultured pearl category (1 point). Label your answers A-C.",
        "A: a pearl sac of mantle epithelial cells deposits nacreous calcium carbonate with organic matrix around an irritant or implant; B: Akoya; C: freshwater cultured pearl.",
        [
            "A: 1 point each for pearl sac/mantle epithelial cells, calcium-carbonate nacre, and organic matrix deposition around an irritant/implant",
            "B: 1 point for Akoya, South Sea or Tahitian marine cultured pearls; C: 1 point for freshwater cultured or keshi pearls; do not require a grain-of-sand nucleus",
        ],
        source="pearl",
        labeled_parts={
            "A": {
                "answer": "Mantle epithelial cells form a pearl sac and deposit calcium-carbonate nacre with an organic matrix around an irritant or implant",
                "points": 3,
                "rubric": "One third each for pearl sac/mantle epithelium, calcium-carbonate nacre, and organic matrix deposition around an irritant/implant.",
            },
            "B": {
                "answer": "Akoya",
                "accepted": ["South Sea", "Tahitian", "Akoya pearl", "South Sea pearl", "Tahitian pearl"],
                "points": 1,
                "rubric": "Full for a valid marine cultured pearl group such as Akoya, South Sea or Tahitian.",
            },
            "C": {
                "answer": "Freshwater cultured pearl",
                "accepted": ["Freshwater", "Keshi", "Keshi pearl", "Freshwater pearl"],
                "points": 1,
                "rubric": "Full for freshwater cultured pearls or non-bead-nucleated keshi pearls.",
            },
        },
    )


def generate():
    original = json.loads(SOURCE.read_text())
    REPAIRS.clear()
    REPAIRS.update(deepcopy(_BASE_REPAIRS))
    additional_repairs(original)
    rows = load_rows()
    items = []
    final_aliases = {
        chr(65 + i): list(dict.fromkeys([rows[s]["list_name"]] + rows[s].get("accept", [])))
        for i, s in enumerate(FINAL_SLUGS)
    }
    final_aliases["O"] += ["Orthoclase", "Microcline", "Potassium feldspar", "K-feldspar"]
    final_aliases["G"] += ["Agate", "Chalcedony"]
    final_aliases["P"] = ["Goethite"]
    final_aliases["U"] += ["Satin spar", "Fibrous gypsum"]
    final_aliases["Y"] += ["Grossular garnet"]
    final_diagnostics = []
    for idx, slug in enumerate(FINAL_SLUGS):
        row = rows[slug]
        record = observed(row)
        if row.get("formula"):
            record += "; supplied composition " + row["formula"]
        if row.get("diag"):
            record += "; " + "; ".join(row["diag"][:2])
        if slug == "orthoclase-feldspar":
            record = (
                "pink/tan mineral; hardness 6; two cleavage directions near 90 degrees; KAlSi3O8"
            )
        final_diagnostics.append(chr(65 + idx) + " — " + record)
    repair(
        86,
        "Identify specimens A-Y from the original grid using the supplementary corrected-practice diagnostic records. Write one labeled answer per specimen (A: …; B: …). The records govern any ambiguous photograph; source S had no printed answer.",
        "; ".join(f"{k}: {v[0]}" for k, v in final_aliases.items()),
        ["2 points for each independently correct labeled identity"],
        "Supplementary corrected-practice diagnostic records. These are illustrative supplied observations, not recovered measurements from the original export. In particular, S is defined here by CuFeS2 composition and associated diagnostic properties; its original intended identity remains unconfirmed.\n"
        + "\n".join(final_diagnostics),
        identities=final_aliases,
    )
    for source in original["items"]:
        item = deepcopy(source)
        pos = item["position"]
        fix = REPAIRS.get(pos)
        context = original["shared_contexts"].get(item.get("context_key"), "")
        # Remove clipped narrative and use a short neutral section introduction instead.
        context = "B086 corrected practice — " + item["section"].split(" [", 1)[0]
        if fix:
            if fix.get("labeled_parts"):
                fix = deepcopy(fix)
                fix["reference_answer"] = "; ".join(
                    label + ": " + part["answer"] for label, part in fix["labeled_parts"].items()
                )
            item.update(
                stem=fix["stem"],
                reference_answer=fix["reference_answer"],
                accepted=[fix["reference_answer"]],
                hold_reasons=[],
                correction_reason="Corrected practice adaptation: "
                + "; ".join(source["hold_reasons"]),
            )
            context += "\nCorrected practice prompt. " + fix["context"]
            item["scientific_sources"] = sorted(set(item["scientific_sources"] + [fix["source"]]))
        else:
            item["stem"] = re.sub(r"^\d+\.\s*", "", item["stem"])
        item["stem"] = re.sub(r"^\d+\.\s*", "", item["stem"])
        qtype, choices, spec = answer_spec_from_item(item)
        if not fix:
            spec["rubric"] = (
                f"{item['points']:g} points total. Award credit for the following reference criteria and their stated allocations: "
                + item["reference_answer"]
                + ". Award proportional partial credit for independent correct elements; equivalent scientific wording is accepted. "
                + spec.get("rubric", "")
            )
        if not spec.get("rubric"):
            spec["rubric"] = (
                f"{item['points']:g} points total. Award proportional credit for independent correct parts stated in the reference; equivalent scientific wording accepted. "
                + item["reference_answer"]
            )
        if fix:
            spec["rubric"] = (
                f"{item['points']:g} points total. "
                + " | ".join(fix["criteria"])
                + ". Scientifically equivalent wording accepted."
            )
            if fix.get("identities"):
                spec["specimen_grid"] = {"aliases": fix["identities"]}
            if fix.get("labeled_parts"):
                spec["labeled_parts"] = deepcopy(fix["labeled_parts"])
                for part in spec["labeled_parts"].values():
                    rubric = part["rubric"].lower()
                    for word, count in [
                        ("one third", 3),
                        ("one quarter", 4),
                        ("one fifth", 5),
                        ("half", 2),
                    ]:
                        if word in rubric:
                            part["criterion_count"] = count
                            break
            if "numeric" in fix:
                qtype = "numeric"
                choices = []
                spec = {
                    "answer": fix["numeric"],
                    "points": item["points"],
                    "tolerance": fix["tolerance"],
                }
        spec["grading_context"] = {
            "supplementary_records": fix.get("context", "") if fix else "",
            "source_reference": item["reference_answer"],
            "corrected_edition": True,
        }
        assets = []
        for name in item["figure_files"]:
            f = original["figures"][name]
            assets.append(
                {
                    "kind": "figure",
                    "url": "/static/papers/rocks-and-minerals-b086/figures/" + name,
                    "sha256": f["sha256"],
                    "content_type": f["content_type"],
                    "width": f["width"],
                    "height": f["height"],
                    "alt": f"B086 original figure, page {f['page']}, panel {f['native_index']}",
                    "attribution": "Original B086 source figure; corrected-practice observations supplied separately.",
                }
            )
        if pos == 57:
            assets = [depth_asset()]
        if pos in [11, 38, 39, 40, 41, 42, 43]:
            assets = []
            item["image_dependent"] = False
            item["figure_files"] = []
        if pos == 57:
            item["figure_files"] = [assets[0]["url"]]
            item["figure_match"] = "explicit_corrected_practice_log"
        item.update(
            question_type=qtype,
            choices=choices,
            answer_spec=spec,
            assets=assets,
            presentation={
                "section": item["section"].split(" [", 1)[0],
                "context": context,
                "corrected_practice": bool(fix),
                **({"table": fix["data_table"]} if fix and fix.get("data_table") else {}),
            },
            original_stem=source["stem"],
            original_hold_reasons=source["hold_reasons"],
            adaptation_kind="explicit corrected practice prompt/supplied data"
            if fix
            else "source question retained with reviewed key",
        )
        items.append(item)
    totals = {}
    for item in items:
        key = item["section"].split(" [", 1)[0]
        totals[key] = totals.get(key, 0) + item["points"]
    for item in items:
        key = item["section"].split(" [", 1)[0]
        item["original_section"] = item["section"]
        item["section"] = key + f" [{totals[key]:g} points]"
        item["presentation"]["section"] = item["section"]
    return {
        "test_id": "rm-b086-corrected-20261129-v1",
        "title": "Rocks and Minerals B — Mock Exam 10 (B086 Corrected Practice)",
        "source_sha256": original["source_sha256"],
        "parent_exam_id": 475,
        "duration_minutes": 50,
        "edition_note": NOTE,
        "items": items,
        "corrected_positions": sorted(REPAIRS),
        "total_points": sum(i["points"] for i in items),
        "source_scope_note": original["scope_note"],
    }


def validate(spec):
    from app.services.scoring import is_gradeable

    errors = []
    if len(spec["items"]) != 86 or spec["total_points"] != 375:
        errors.append("Wrong shape/total")
    for i in spec["items"]:
        if i["hold_reasons"] or not is_gradeable(i["question_type"], i["answer_spec"]):
            errors.append(f"Unscored item {i['position']}")
        if i["image_dependent"] and not i["assets"]:
            errors.append(f"Missing image {i['position']}")
        if i["original_hold_reasons"] and not i["presentation"]["corrected_practice"]:
            errors.append("Adaptation not disclosed")
    return errors


if __name__ == "__main__":
    spec = generate()
    errors = validate(spec)
    if errors:
        raise ValueError(errors)
    SPEC_PATH.write_text(json.dumps(spec, indent=1, ensure_ascii=False) + "\n")
    print(
        {
            "questions": len(spec["items"]),
            "scored_points": spec["total_points"],
            "corrected_positions": spec["corrected_positions"],
        }
    )
