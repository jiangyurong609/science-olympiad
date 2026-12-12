"""86-item revisions: five individual IDs + twelve other items per section, then 25-ID grid.

Adds 25 substantive non-ID tasks to each prior paper. This is a 50-minute competition
limit, not a claim of student-piloted timing. Source papers inform format only.
"""

from copy import deepcopy
from fractions import Fraction
import json
from app.services import rm_paper_mocks as base, exam_profile
from app.services.specimen_table import ROOT, load_rows

SPEC_PATH = ROOT / "data/review/rm-repair-2026-11-29/mocks.json"
EXTRAS = [
    [
        [
            (
                "An eruption deposits fragmented ash rather than a coherent sheet of molten rock. Name the permitted deposit type and distinguish its emplacement from a lava flow.",
                [
                    "Pyroclastic deposit",
                    "Fragmented ejecta settle or move in a pyroclastic current; lava is flowing coherent melt",
                ],
            ),
            (
                "A coherent sheet of lava solidifies at the surface. Name the permitted formation and distinguish it from a large underground intrusion.",
                [
                    "Lava flow",
                    "It solidifies at the surface; an intrusion crystallizes below the surface",
                ],
            ),
        ],
        [
            (
                "A crystalline rock contains abundant calcium-rich plagioclase and pyroxene, little quartz, and relatively low silica. Assign its broad composition class and give two compositional reasons.",
                [
                    "Mafic",
                    "Abundant dark Fe-Mg silicates such as pyroxene",
                    "Relatively low silica and little quartz",
                ],
            ),
            (
                "An igneous rock has abundant quartz and potassium feldspar and comparatively little iron or magnesium. Assign its broad composition class and give two supporting observations.",
                [
                    "Felsic",
                    "Abundant quartz and potassium feldspar",
                    "Comparatively silica-rich and Fe-Mg poor composition",
                ],
            ),
        ],
        [
            (
                "Why can gas build up in a silica-rich viscous magma? Link gas escape to one possible eruption behavior.",
                [
                    "High viscosity can impede gas escape",
                    "Gas pressure can build and contribute to explosive fragmentation or an equivalently explained explosive eruption behavior",
                ],
            ),
            (
                "Two magmas have equal composition and gas content but different temperatures. Which normally flows more readily, and why?",
                [
                    "The hotter magma",
                    "Higher temperature generally lowers viscosity for otherwise comparable magma",
                ],
            ),
        ],
        [
            (
                "Interlocking igneous crystals are each several centimeters across. Name the texture and identify why this observation alone cannot establish the depth of emplacement.",
                [
                    "Pegmatitic texture",
                    "Crystal size reflects growth conditions including cooling and volatile content; it does not uniquely fix depth",
                ],
            ),
            (
                "A melt solidifies so quickly that no ordered crystal framework develops. Name the resulting texture and distinguish it from simply having very small crystals.",
                [
                    "Glassy texture",
                    "Glass lacks long-range crystalline order; fine-grained crystalline rock still contains ordered crystals",
                ],
            ),
        ],
        [
            (
                "A roadcut exposes coarse igneous rock whose feldspar grains alter to clay. Name the broad weathering process and explain how it can weaken the rock.",
                [
                    "Chemical weathering/hydrolysis",
                    "Alteration changes minerals to weaker clay and can reduce grain cohesion",
                ],
            ),
            (
                "An igneous building stone is repeatedly wetted and frozen along joints. Name the weathering process and explain why joints matter.",
                [
                    "Physical/mechanical weathering by freeze-thaw or ice wedging",
                    "Water enters joints and freezing can widen them without requiring a change in mineral composition",
                ],
            ),
        ],
    ],
    [
        [
            (
                "A fine sediment bed preserves polygonal cracks infilled from above. Name the primary structure and infer the wetting-drying history.",
                [
                    "Mud cracks/desiccation cracks",
                    "Wet sediment was exposed and dried/shrank before later infilling",
                ],
            ),
            (
                "A bedding surface preserves footprints later filled by another sediment. Classify the marks as body remains or a primary sedimentary trace, and state what they record.",
                [
                    "Trace fossil (biogenic sedimentary structure), not a body fossil",
                    "They record organism activity at a former sediment surface",
                ],
            ),
        ],
        [
            (
                "Ripples have a gentle upstream slope and a steep downstream face. Infer whether the shaping flow was mainly one-directional or oscillatory and explain the asymmetry.",
                [
                    "Mainly one-directional current",
                    "Sediment moves up a gentle stoss slope and avalanches down the steeper lee slope",
                ],
            ),
            (
                "Ripples have nearly symmetric opposing slopes in a shallow-water bed. Give a compatible water-motion interpretation and one limitation of the inference.",
                [
                    "Oscillatory wave motion is compatible",
                    "A single structure is not sufficient to identify one unique depositional environment",
                ],
            ),
        ],
        [
            (
                "A sand contains well-rounded quartz grains of nearly uniform size. Identify the observed sorting and shape, and give one limitation when inferring transport distance.",
                [
                    "Well sorted",
                    "Well rounded",
                    "Initial grain shape, durability or transport process prevents a unique distance estimate",
                ],
            ),
            (
                "A deposit mixes angular boulders, pebbles, sand and silt near a steep mountain front. Describe its sorting and explain why it need not represent a long episode of gentle river transport.",
                [
                    "Poorly sorted",
                    "Angular coarse grains and broad size spread are compatible with short transport and mass-flow/alluvial-fan deposition",
                ],
            ),
        ],
        [
            (
                "A quiet lake receives clay and silt while a nearby fast stream transports gravel. Explain the contrast using settling and flow energy.",
                [
                    "Fine particles can remain suspended longer and settle in quiet water",
                    "Transport of gravel generally requires more energetic flow",
                ],
            ),
            (
                "A river flood deposits gravel near its main channel and mud farther across the floodplain. Explain the pattern as water spreads and slows.",
                [
                    "Higher-energy channel flow can carry coarser grains",
                    "Reduced velocity over the floodplain permits finer suspended sediment to settle",
                ],
            ),
        ],
        [
            (
                "Plant debris accumulates in a waterlogged, oxygen-poor swamp and is buried. Name the broad sedimentary origin and explain why reduced decay matters.",
                [
                    "Organic/biochemical sedimentary origin",
                    "Limited decay permits organic matter to accumulate and later form coal",
                ],
            ),
            (
                "Water moving through buried sand deposits new mineral material around grain contacts. Name the lithification process and identify the source state of the cement material.",
                ["Cementation", "The cement precipitates from substances dissolved in pore water"],
            ),
        ],
    ],
    [
        [
            (
                "Why can a calcite-rich metamorphic rock lack strong foliation even when a nearby mica-rich rock is foliated? Relate the contrast to mineral shape.",
                [
                    "Calcite commonly forms equant interlocking grains",
                    "Platy mica develops a preferred orientation and more conspicuous foliation",
                ],
            ),
            (
                "A metamorphic rock retains quartz composition while its grains recrystallize into an interlocking mosaic. Explain why recrystallization need not change the bulk chemical formula.",
                [
                    "Grain size and arrangement can change in the solid state",
                    "Recrystallization can rearrange the same chemical components without major compositional change",
                ],
            ),
        ],
        [
            (
                "Comparable pelitic rocks contain chlorite in one zone and staurolite in another. Which generally indicates higher grade, and state one assumption needed.",
                [
                    "Staurolite-bearing zone generally indicates higher grade",
                    "The rocks have comparable appropriate bulk composition and assemblages are interpreted in context",
                ],
            ),
            (
                "A sequence of comparable pelitic rocks first develops biotite, then garnet, then staurolite. State the direction of increasing grade and explain why the sequence is not a universal thermometer.",
                [
                    "Toward the staurolite-bearing end",
                    "Mineral stability also depends on pressure, composition and assemblage",
                ],
            ),
        ],
        [
            (
                "A metamorphosed shale splits along closely spaced slaty cleavage. Explain whether the planes must be original sedimentary bedding and why.",
                [
                    "They need not be original bedding",
                    "Metamorphic cleavage forms by preferred mineral orientation/recrystallization and can cross bedding",
                ],
            ),
            (
                "A quartz-rich sandstone is buried and heated without melting. Describe the mineralogical change expected in its quartz grains and the process category.",
                [
                    "Quartz grains recrystallize/interlock",
                    "Solid-state metamorphism, not igneous crystallization from melt",
                ],
            ),
        ],
        [
            (
                "Why can two index minerals coexist in one regional metamorphic rock without implying two different rock ages?",
                [
                    "An assemblage can be stable over overlapping pressure-temperature conditions",
                    "Index minerals constrain metamorphic conditions rather than directly supplying separate numerical ages",
                ],
            ),
            (
                "Heat from a small intrusion changes host-rock minerals while leaving distant host rock largely unaffected. Explain why the effect is spatially localized.",
                [
                    "Heat is transferred from the intrusion into adjacent host rock",
                    "Temperature effects diminish with distance; contact metamorphism is concentrated near the contact",
                ],
            ),
        ],
        [
            (
                "A metamorphic rock is uplifted, weathered and eroded. Identify the next material produced and two processes that can turn it into a sedimentary rock.",
                ["Sediment", "Compaction", "Cementation"],
            ),
            (
                "A carbonate building stone loses material during exposure to acidic rain. State a relevant mineral reaction/property and explain the implication for its use.",
                [
                    "Carbonate minerals can dissolve/react in acid",
                    "Dissolution can weather the stone and reduce durability in acidic exposure",
                ],
            ),
        ],
    ],
    [
        [
            (
                "A mineral grows in branching tree-like aggregates. Name the permitted habit and distinguish it from the preferred planes along which it breaks.",
                [
                    "Dendritic habit",
                    "Habit is growth form; cleavage describes structural breakage planes",
                ],
            ),
            (
                "A mineral grows in rounded grape-like aggregates. Name the permitted habit and distinguish it from surface luster.",
                [
                    "Botryoidal habit",
                    "Habit describes growth form; luster describes reflected-light appearance",
                ],
            ),
        ],
        [
            (
                "A sample breaks along three sets of planes that all meet at right angles. Describe the cleavage geometry and the shape of a typical fragment.",
                [
                    "Three cleavage directions at about 90 degrees",
                    "Cubic/blocky cleavage fragments",
                ],
            ),
            (
                "A sample breaks into rhombohedral fragments with three cleavage directions not at right angles. Explain why cubic external crystal shape alone would not establish this breakage geometry.",
                [
                    "Cleavage is determined by preferred internal breakage planes",
                    "External habit and cleavage are distinct; actual broken surfaces/angles must be observed",
                ],
            ),
        ],
        [
            (
                "In a written laboratory report, a carbonate sample releases bubbles on contact with acid. Name the gas and the reactive chemical group.",
                ["Carbon dioxide", "Carbonate group"],
            ),
            (
                "A mineral is attracted strongly to a magnet but another has only a metallic appearance. Explain why luster alone cannot establish magnetism.",
                [
                    "Luster describes reflected light",
                    "Magnetic response depends on material magnetic properties and must be tested or supplied",
                ],
            ),
        ],
        [
            (
                "A black mineral leaves a red-brown powder on unglazed porcelain. Name the measured property and explain why it may be more consistent than surface color.",
                [
                    "Streak",
                    "Powder color can be characteristic despite variations in surface color/luster",
                ],
            ),
            (
                "A solid can be hammered into thin sheets rather than crumbling. Name the tenacity property and distinguish it from hardness.",
                [
                    "Malleability",
                    "Hardness is scratch resistance; malleability concerns deformation under impact",
                ],
            ),
        ],
        [
            (
                "Two specimens have the same volume but masses of 30 g and 90 g. Compare their densities and state whether the heavier sample must be three times harder.",
                [
                    "The 90 g specimen is three times as dense",
                    "Density does not determine Mohs hardness; threefold hardness does not follow",
                ],
            ),
            (
                "A mineral has density 4.5 g per cubic centimeter; water has density 1.0 in the same units. Give its specific gravity and explain what a value above 1 means.",
                [
                    "Specific gravity 4.5 with no units",
                    "It is denser than water; mass per equal volume is greater",
                ],
            ),
        ],
    ],
    [
        [
            (
                "A gem glows visibly under ultraviolet illumination and stops glowing when illumination ends. Name the permitted property and state the energy source.",
                ["Fluorescence", "Incident ultraviolet radiation excites the emission"],
            ),
            (
                "One mineral transmits a sharp printed image, another only diffuse light, and a third no visible light. Name the three diaphaneity descriptions in order.",
                ["Transparent", "Translucent", "Opaque"],
            ),
        ],
        [
            (
                "Two crystals have the same chemical formula but different structures and properties. Name the relationship and explain why composition alone cannot distinguish them.",
                [
                    "Polymorphism/polymorphs",
                    "Different crystal structures can exist for the same composition",
                ],
            ),
            (
                "Gem varieties differ in trace constituents while retaining the same host structure. Explain why variety names need not represent different mineral species.",
                [
                    "Small trace substitutions can change color without changing the host species",
                    "The same basic structure/composition can encompass multiple named color varieties",
                ],
            ),
        ],
        [
            (
                "A crystal is bounded by six square faces and breaks irregularly instead of along those faces. Name the habit and explain why it does not prove six cleavage directions.",
                [
                    "Cubic habit",
                    "Growth faces are not cleavage directions; actual breakage must establish cleavage",
                ],
            ),
            (
                "A specimen has two or more symmetrically intergrown crystals. Name the permitted growth feature and distinguish it from a single broken crystal.",
                [
                    "Twinning",
                    "It is an ordered intergrowth/orientation relationship rather than accidental fracture",
                ],
            ),
        ],
        [
            (
                "A gemstone resists scratches but splits readily along a structural plane. Name the two relevant properties and explain why there is no contradiction.",
                [
                    "High hardness describes scratch resistance",
                    "Cleavage describes easy breakage along particular structural planes",
                ],
            ),
            (
                "A pale gemstone changes apparent color under different light sources. Explain why standardized illumination and additional properties are needed for identification.",
                [
                    "Illumination can alter perceived color",
                    "Color alone is not unique; hardness, density or optical/structural properties provide independent evidence",
                ],
            ),
        ],
        [
            (
                "A natural solid has variable organic composition and lacks crystalline order. Explain why attractive appearance alone does not make it a mineral, and give one permitted organic gem example.",
                [
                    "It does not meet the inorganic crystalline mineral definition",
                    "Amber or pearl is an accepted organic gem example",
                ],
            ),
            (
                "A resource is hard, chemically resistant and suitable for abrasive use. Explain which property makes it useful for scratching other materials and why cleavage still matters.",
                [
                    "Hardness enables abrasion/scratching of softer materials",
                    "Cleavage/brittleness affects breakage and durability during use",
                ],
            ),
        ],
    ],
]


def generate_suite():
    suite = base.generate_suite()
    rows = load_rows()
    for variant, test in enumerate(suite["tests"]):
        old = deepcopy(test["items"])
        items = []
        for section in range(1, 6):
            group = [i for i in old if i["station"] == section]
            grid = group[0]
            for label, slug in zip([chr(65 + i) for i in range(5)], grid["asset_slugs"]):
                item = deepcopy(grid)
                aliases = list(
                    dict.fromkeys(
                        item["spec"]["identity_aliases"][label] + rows[slug].get("accept", [])
                    )
                )
                if slug in {"mica-schist", "garnet-schist"}:
                    aliases = [a for a in aliases if a.lower() not in {"schist", "garnet", "mica"}]
                if slug == "sphalerite":
                    aliases += ["Zinc blende", "Zincblende", "Blende"]
                if slug in {"gold", "copper", "silver"}:
                    aliases += ["Native " + slug]
                if slug == "serpentinite":
                    aliases = [a for a in aliases if a.lower() != "serpentine"]
                item.update(
                    stem=f"Identify specimen {label} from this section's grid. Give its 2027 official-list name.",
                    reference_answer=aliases[0],
                    accepted=aliases,
                    points=3,
                    asset_slugs=[slug],
                    estimated_seconds=20,
                )
                item["rubric"] = (
                    "3 points for the correct identity or its stated scientific aliases: "
                    + ", ".join(aliases)
                    + ". These are examples, not an exhaustive synonym list; scientifically equivalent names receive full credit. Do not substitute an unrelated mineral or a broad rock class for this listed identity."
                )
                if slug == "topaz":
                    item["presentation"]["context"] = item["presentation"]["context"].replace(
                        "D — Mohs hardness 8",
                        "D — perfect basal cleavage and prismatic growth habit; Mohs hardness 8",
                    )
                item["spec"].pop("identity_aliases")
                item["spec"]["specimens"] = [slug]
                # Keep the supplied diagnostics. Remove obsolete 41-question instructions on Q1.
                item["presentation"]["context"] = grid["presentation"]["context"].split(
                    "Diagnostic observations", 1
                )[-1]
                item["presentation"]["context"] = (
                    "Diagnostic observations" + item["presentation"]["context"]
                )
                if slug == "topaz":
                    item["presentation"]["context"] += (
                        "\nAdditional diagnostic for D: perfect basal cleavage and prismatic habit."
                    )
                items.append(item)
            for item in group[1:]:
                item["estimated_seconds"] = 60 if item["category"] == "application" else 32
                items.append(item)
            for pair in EXTRAS[section - 1]:
                stem, criteria = pair[variant]
                item = deepcopy(group[1])
                item.update(
                    stem=stem,
                    reference_answer="; ".join(criteria),
                    accepted=["; ".join(criteria)],
                    points=3,
                    assets=[],
                    asset_slugs=[],
                    estimated_seconds=22,
                    category="explain",
                )
                item["rubric"] = (
                    f"3 points total: {Fraction(3, len(criteria))} points per independent criterion. Equivalent scientific wording accepted. Criteria: "
                    + " | ".join(criteria)
                )
                item["spec"] = {
                    **item["spec"],
                    "criteria": criteria,
                    "points_per_criterion": 3 / len(criteria),
                    "key_basis": "source-cited additional transfer task",
                }
                item["presentation"] = {"section": f"Section {section}: {base.TITLES[section - 1]}"}
                items.append(item)
        final = deepcopy(old[-1])
        if variant == 0:
            final["presentation"]["context"] += (
                "\nAdditional diagnostic for L: supplied composition KAlSi3O8; no specific potassium-feldspar polymorph is required."
            )
        final["points"] = 75
        final["rubric"] = (
            final["rubric"].replace("2 points", "3 points").replace("exactly 2", "exactly 3")
        )
        items.append(final)
        for item in items:
            if item.get("spec", {}).get("criteria"):
                item["spec"]["criteria"] = [
                    c.replace(
                        "Feldspar preservation may indicate limited chemical weathering/rapid burial; not a unique climate",
                        "Either limited chemical weathering or rapid burial earns full credit; a climate caveat is not required",
                    ).replace(
                        "Ooids grow coatings around nuclei; coquina is dominated by broken shell fragments",
                        "Ooids grow coatings around nuclei; the contrasting accumulation consists mainly of broken shells, with no rock name required",
                    )
                    for c in item["spec"]["criteria"]
                ]
            if item.get("spec", {}).get("criteria"):
                item["spec"]["criteria"] = [
                    c.replace(
                        "Biogenic silica from siliceous organisms can accumulate and recrystallize",
                        "A valid silica source such as biogenic accumulation or silica mobilization/precipitation; either appropriate explanation earns credit",
                    )
                    for c in item["spec"]["criteria"]
                ]
                if item["stem"].startswith(
                    "Comparable pelitic rocks contain successive first appearances"
                ):
                    item["spec"]["criteria"] = [
                        "Chlorite immediately precedes biotite",
                        "Biotite immediately precedes garnet",
                        "Garnet immediately precedes staurolite",
                        "Different bulk compositions can produce different assemblages at the same conditions",
                    ]
            item["stem"] = item["stem"].replace(
                "Assign its broad composition class and give two supporting observations.",
                "Assign its broad composition class and give one mineralogical reason and one chemical reason.",
            )
            if item.get("spec", {}).get("criteria"):
                item["spec"]["criteria"] = [
                    c.replace(
                        "Sphalerite is a zinc ore",
                        "Zinc is the useful metal obtained from sphalerite",
                    ).replace(
                        "Hematite is an iron ore", "Iron is the useful metal obtained from hematite"
                    )
                    for c in item["spec"]["criteria"]
                ]
            if item["stem"].startswith(
                "Describe a rock-cycle route from an igneous rock to a metamorphic rock"
            ):
                item["spec"]["criteria"] = [
                    "Pressure increases during burial or tectonism",
                    "Temperature increases through heating",
                    "Solid-state recrystallization/deformation changes minerals or texture without wholesale melting",
                ]
            if item["spec"].get("criteria"):
                item["spec"]["criteria"] = [
                    c.replace(
                        "Cleavage follows preferred structural planes; fracture does not",
                        "Cleavage follows preferred crystallographic planes; fracture is non-cleavage breakage such as irregular or conchoidal surfaces",
                    )
                    for c in item["spec"]["criteria"]
                ]
            criteria = item.get("spec", {}).get("criteria")
            if criteria and item["category"] != "identify":
                count = len(criteria)
                points = item["points"]
                amount = points / count
                allocation = (
                    f"{amount:g} point{'s' if amount != 1 else ''} each"
                    if (amount * 2).is_integer()
                    else f"one { {2: 'half', 3: 'third', 4: 'quarter'}.get(count, str(count) + '-way share') } of the {points:g}-point total each ({points:g}/{count} points)"
                )
                item["spec"]["points_per_criterion"] = points / count
                item["reference_answer"] = "; ".join(criteria)
                item["accepted"] = [item["reference_answer"]]
                item["rubric"] = (
                    f"{points:g} points total. Exactly {count} independent criteria, {allocation}; "
                    f"all {count} criteria sum to {points:g} points. Accept equivalent scientifically accurate wording. "
                    "Treat named examples as examples, not an exhaustive list. Criteria: "
                    + " | ".join(criteria)
                )
        test["items"] = items
        test["title"] = test["title"].replace(
            "Comprehensive Written Paper", "86-Question Written Paper"
        )
        test["instructions"] = (
            "50-minute strict timed practice for 2027 Division B, State/National level. 86 numbered items: five sections with five individual specimen identifications and twelve other tasks, followed by question 86, a single numbered item containing a 25-specimen rapid-identification grid. 375 points total, including 150 identification points (40%); rock topics account for 195 points (52%). Allowed: one attached-page binder, one commercial field guide, one annotated 2027 list, one Class II calculator and magnifier; up to two students. No specimens, taste tests or real acid. Use supplied written observations together with the images. Give concise explanations and show requested calculations. All items count toward the score. This is original corrected practice, not an official test. The 50-minute competition limit has not been calibrated with student pilot data."
        )
        for pos, item in enumerate(items, 1):
            item["position"] = pos
            item["label"] = str(pos)
            item["section"] = item["presentation"]["section"]
            item["presentation"]["tiebreaker"] = pos in [6, 23, 40, 57, 74]
        items[0]["presentation"]["context"] = (
            test["instructions"] + "\n\n" + items[0]["presentation"]["context"]
        )
        test["profile"] = exam_profile.summarize(items)
        test["profile"]["rock_point_share"] = 0.52
        test["tiebreaker_positions"] = [6, 23, 40, 57, 74]
        test["timing_review"] = {
            "target_seconds": 3000,
            "student_piloted": False,
            "author_estimate_seconds": sum(i["estimated_seconds"] for i in items),
            "comparison": "B086: 86 numbered items including a final 25-specimen grid; these revisions use the same response grouping and add 25 new non-ID tasks to each prior paper.",
        }
    suite["meta"]["generator_version"] = "rm-b086-workload-repair-v2"
    suite["meta"]["key_source_path"] = (
        "app/services/rm_paper_expansion.py and app/services/rm_paper_mocks.py; source-cited criteria"
    )
    return suite


def validate_test(test):
    from app.services.scoring import is_figure_missing

    errors = []
    if len(test["items"]) != 86:
        errors.append("Expected 86 items")
    if (
        test["profile"]["total_points"] != 375
        or test["profile"]["identification_point_share"] != 0.4
    ):
        errors.append("Point allocation")
    if len([i for i in test["items"] if i["category"] == "identify"]) != 26:
        errors.append("25 individual IDs plus final grid required")
    if len([i for i in test["items"] if i["category"] != "identify"]) != 60:
        errors.append("60 non-ID tasks required")
    for i in test["items"]:
        if not i["reference_answer"] or not i["rubric"] or not i["spec"].get("source"):
            errors.append("Missing key, rubric or source")
        if is_figure_missing(i["stem"], i["assets"]):
            errors.append(f"Missing figure {i['position']}")
    return errors


if __name__ == "__main__":
    suite = generate_suite()
    for t in suite["tests"]:
        if validate_test(t):
            raise ValueError(validate_test(t))
    SPEC_PATH.write_text(json.dumps(suite, indent=1, ensure_ascii=False) + "\n")
    print(
        [
            (t["test_id"], len(t["items"]), t["profile"]["total_points"], t["timing_review"])
            for t in suite["tests"]
        ]
    )
