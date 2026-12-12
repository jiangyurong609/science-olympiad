"""A complementary, regional-to-state 2027 B series: 64 questions, not reseeded 103-item papers.

The four specimens at a station are chosen editorially. Numerical figures are original
synthetic scenarios, with exposed data and reproducible keys. Timing is a pilot target.
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import random

from app.services import exam_profile, rm_exam_assembler as asm
from app.services.rm_expanded_mocks import ExpandedGenerator, extra_item, SOURCES
from app.services.rm_station_generator import Station, THEMES
from app.services.specimen_table import ROOT, load_rows

SPEC_PATH = ROOT / "data/review/rm-coach-2027/tests.json"
# Transcribed from the actual B44-B45 list, including its footnotes; do not infer
# regional eligibility from whether a specimen happens to appear in an old paper.
STARRED = set(
    "magnesite rhodochrosite siderite pyrolusite rutile zincite turquoise pyromorphite vanadinite bornite stibnite actinolite tremolite apophyllite chrysocolla dioptase lepidolite prehnite rhodonite spodumene jasper smoky-quartz tiger-s-eye stilbite willemite wollastonite zircon syenite tuff tuff-breccia diatomite greywacke amphibolite talc-schist-soapstone serpentinite".split()
)
PLANS = [
    (
        "7",
        "Regional Evidence A",
        "regional",
        [
            (
                "igneous",
                ["granite-igneous", "basalt-igneous", "obsidian-igneous", "pumice-igneous"],
            ),
            (
                "clastic",
                ["conglomerate-sedimentary", "breccia-sedimentary", "arkose", "quartz-sandstone"],
            ),
            ("chem_sed", ["rock-gypsum-sedimentary", "rock-salt-halite", "coquina", "bauxite"]),
            (
                "metamorphic",
                [
                    "phyllite-metamorphic",
                    "mica-schist",
                    "gneiss-metamorphic",
                    "quartzite-metamorphic",
                ],
            ),
            ("mohs", ["fluorite", "calcite", "gypsum", "halite"]),
            ("metallic", ["galena", "pyrite", "chalcopyrite", "hematite"]),
            ("silicates_framework", ["muscovite-mica", "biotite", "quartz", "orthoclase-feldspar"]),
            ("gems", ["amethyst", "topaz", "beryl", "corundum"]),
        ],
    ),
    (
        "8",
        "Regional Evidence B",
        "regional",
        [
            ("igneous", ["gabbro-igneous", "diorite-igneous", "andesite-igneous", "peridotite"]),
            (
                "clastic",
                ["quartz-sandstone", "arkose", "breccia-sedimentary", "conglomerate-sedimentary"],
            ),
            ("chem_sed", ["lignite", "bituminous-coal", "anthracite", "fossil-limestone"]),
            (
                "metamorphic",
                [
                    "quartzite-metamorphic",
                    "gneiss-metamorphic",
                    "mica-schist",
                    "phyllite-metamorphic",
                ],
            ),
            ("metallic", ["copper", "gold", "silver", "sulfur"]),
            ("carbonates", ["azurite", "malachite", "calcite", "dolomite"]),
            ("silicates_sheet_chain", ["albite", "labradorite", "hornblende", "augite"]),
            ("silicates_framework", ["kyanite", "olivine", "talc", "staurolite"]),
        ],
    ),
    (
        "9",
        "State Evidence Challenge",
        "state_national",
        [
            ("igneous", ["syenite", "tuff", "peridotite", "pegmatite"]),
            ("clastic", ["greywacke", "diatomite", "chert-sedimentary", "oolitic-limestone"]),
            (
                "metamorphic",
                ["serpentinite", "talc-schist-soapstone", "garnet-schist", "phyllite-metamorphic"],
            ),
            ("chem_sed", ["anthracite", "lignite", "rock-gypsum-sedimentary", "rock-salt-halite"]),
            ("oxides_ores", ["magnetite", "hematite", "rutile", "goethite-limonite"]),
            ("metallic", ["bornite", "chalcopyrite", "sphalerite", "galena"]),
            ("silicates_sheet_chain", ["tremolite", "actinolite", "augite", "hornblende"]),
            ("salts", ["zircon", "apophyllite", "barite", "celestite-celestine"]),
        ],
    ),
]

# Photograph-compatible observations. They deliberately describe physical evidence rather
# than giving formulas for every mineral. Exceptional footnote specimens still get data.
ROCK_OBSERVATIONS = {
    "granite-igneous": "coarse interlocking crystals; quartz and both feldspars are present; felsic composition",
    "basalt-igneous": "fine-grained mafic composition with plagioclase and pyroxene",
    "obsidian-igneous": "volcanic glass with conchoidal fracture; this sample has felsic bulk composition",
    "pumice-igneous": "highly vesicular volcanic glass; this sample has felsic bulk composition",
    "gabbro-igneous": "coarse-grained mafic composition with plagioclase and pyroxene",
    "diorite-igneous": "coarse-grained intermediate composition; plagioclase and dark amphibole are abundant",
    "andesite-igneous": "fine-grained intermediate composition; plagioclase phenocrysts are present",
    "peridotite": "ultramafic composition dominated by olivine and pyroxene",
    "pegmatite": "interlocking crystals exceed 1 cm; this specimen has felsic composition",
    "syenite": "coarse interlocking crystals, abundant alkali feldspar and little quartz; supplied intermediate bulk-composition class",
    "tuff": "consolidated volcanic ash; the fragments were deposited by an eruption",
    "conglomerate-sedimentary": "dominant rounded framework clasts are 5-20 mm across",
    "breccia-sedimentary": "dominant angular framework clasts are 5-20 mm across",
    "quartz-sandstone": "sand-sized framework grains are over 90% quartz",
    "arkose": "sand-sized framework grains contain quartz and at least 25% feldspar, with little fine matrix",
    "greywacke": "poorly sorted sand-sized quartz and lithic grains in abundant fine matrix; supplied immature lithic-sandstone classification",
    "diatomite": "microscopy reveals abundant siliceous remains of diatoms",
    "chert-sedimentary": "microcrystalline silica, hardness near 7, conchoidal fracture",
    "oolitic-limestone": "cemented rounded coated carbonate grains; written acid test reports effervescence",
    "rock-gypsum-sedimentary": "massive evaporite, hardness 2, sulfate composition",
    "rock-salt-halite": "evaporite with cubic cleavage and hardness about 2.5; no taste testing",
    "coquina": "coarse broken shell fragments cemented together",
    "bauxite": "sedimentary aggregate of aluminum hydroxides and oxides",
    "lignite": "brown, low-rank coal, with relatively high moisture content",
    "bituminous-coal": "black, intermediate-rank coal between lignite and anthracite",
    "anthracite": "hard shiny high-rank coal",
    "fossil-limestone": "visible fossils in a calcium-carbonate matrix",
    "phyllite-metamorphic": "fine grains, silky foliation sheen, no coarse visible mica flakes",
    "mica-schist": "abundant aligned visible mica flakes; schistose foliation",
    "gneiss-metamorphic": "coarse alternating light and dark compositional bands",
    "quartzite-metamorphic": "interlocking recrystallized quartz; scratches glass",
    "serpentinite": "hydrated ultramafic protolith; mainly hydrated magnesium silicate minerals",
    "talc-schist-soapstone": "very soft talc-rich rock; the pictured pieces are massive with no marked foliation; use the combined official list entry",
    "garnet-schist": "visible red porphyroblasts in a mica-rich foliated matrix",
}
MINERAL_NOTES = {
    "muscovite-mica": "light-colored flexible elastic sheets",
    "biotite": "dark flexible elastic sheets",
    "orthoclase-feldspar": "pink/tan potassium feldspar with two cleavage directions near 90 degrees",
    "albite": "white sodium-rich plagioclase with fine striations",
    "labradorite": "plagioclase with strong blue-green labradorescence",
    "hornblende": "dark calcium amphibole with substantial aluminum in tetrahedral and octahedral sites; cleavage angles about 56 and 124 degrees",
    "tremolite": "white calcium amphibole with negligible aluminum and Mg/(Mg+Fe2+) = 0.98; cleavage near 56 and 124 degrees",
    "actinolite": "green calcium amphibole with negligible aluminum and Mg/(Mg+Fe2+) = 0.70; cleavage near 56 and 124 degrees",
    "augite": "dark calcium-magnesium-iron-aluminum pyroxene, hardness 5.5-6, with two cleavage directions near 90 degrees",
    "kyanite": "blue bladed crystal; hardness differs along versus across the blade",
    "staurolite": "brown crystals commonly forming cross-shaped twins",
    "olivine": "olive-green granular material, no prominent cleavage, hardness 6.5-7 and specific gravity about 3.3",
    "talc": "very soft, soapy feel, hardness about 1",
    "amethyst": "purple quartz variety, vitreous luster, no cleavage",
    "beryl": "hexagonal prismatic crystals, hardness 7.5-8",
    "corundum": "hardness 9, no cleavage",
    "bornite": "supplied formula Cu5FeS4; a fresh surface is bronze-brown and tarnishes iridescently",
    "zircon": "brown prismatic crystals, hardness about 7.5, SG 4.6-4.7",
    "apophyllite": "blocky square-section crystals, one perfect basal cleavage, hardness 4.5-5",
}


def observed(row):
    slug = row["slug"]
    if row["kind"] == "rock":
        return ROCK_OBSERVATIONS[slug]
    parts = [MINERAL_NOTES[slug]] if slug in MINERAL_NOTES else []
    if row.get("mohs") and "mohs" not in row["uncertain"] and slug not in MINERAL_NOTES:
        parts.append("Mohs hardness " + "-".join(map(str, dict.fromkeys(row["mohs"]))))
    if row.get("sg") and "sg" not in row["uncertain"]:
        parts.append("specific gravity " + "-".join(map(str, dict.fromkeys(row["sg"]))))
    if row.get("streak") and "streak" not in row["uncertain"]:
        parts.append("streak " + row["streak"])
    return "; ".join(parts)


def graph_asset(kind, variant):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(7.6, 4.5), layout="constrained")
    if kind == "cooling":
        times = [0, 5, 10, 15]
        temperature = [[1100, 1000, 800, 700], [1200, 1050, 1000, 900], [1150, 1100, 950, 750]][
            variant
        ]
        ax.plot(times, temperature, "o-", color="#17627a")
        ax.set(
            xlabel="Time (minutes)",
            ylabel="Temperature (degrees C)",
            title="Original cooling record for one melt",
        )
        ax.set_xticks(times)
        data = {"times": times, "temperature": temperature}
    elif kind == "sediment":
        bins = ["Clay", "Silt", "Sand", "Gravel"]
        a = [[5, 10, 80, 5], [10, 20, 60, 10], [5, 5, 40, 50]][variant]
        b = [[30, 35, 25, 10], [5, 5, 20, 70], [10, 15, 70, 5]][variant]
        x = list(range(4))
        ax.bar([n - 0.18 for n in x], a, 0.36, label="Sample U")
        ax.bar([n + 0.18 for n in x], b, 0.36, label="Sample V")
        ax.set_xticks(x, bins)
        ax.set(ylabel="Dry mass (%)", ylim=(0, 100), title="Original sediment-size distributions")
        ax.legend()
        data = {"U": a, "V": b}
    elif kind == "contact":
        from matplotlib.patches import Ellipse

        ax.set(xlim=(0, 10), ylim=(-6, 1), title="Schematic intrusion and host rock (not to scale)")
        ax.axhline(0, color="#453a29", lw=2)
        ax.text(0.3, 0.2, "Surface")
        ax.add_patch(Ellipse((5, -3), 5.3, 4.7, facecolor="#f2d9b0", edgecolor="#9d5e35"))
        ax.add_patch(Ellipse((5, -3), 4.4, 3.8, facecolor="#c66a58", edgecolor="#642b20"))
        ax.text(5, -3, "P", fontsize=20, ha="center")
        ax.annotate(
            "Q", xy=(7.45, -3), xytext=(9, -2), arrowprops={"arrowstyle": "->"}, fontsize=18
        )
        ax.text(0.3, -5.7, "Surrounding host rock")
        ax.axis("off")
        data = {"P": "cooling intrusion", "Q": "narrow heated zone", "scale": "schematic"}
    else:
        volumes = [10, 20, 30]
        density = [2.7, 3.6, 4.2][variant]
        mass = [round(v * density, 1) for v in volumes]
        ax.plot(volumes, mass, "s-", color="#8a4d22")
        ax.set(
            xlabel="Volume (cubic centimeters)",
            ylabel="Mass (grams)",
            title="Original measurements of one unknown mineral",
        )
        ax.set_xticks(volumes)
        data = {"volume": volumes, "mass": mass}
    ax.grid(axis="y", alpha=0.22)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, metadata={"Software": "Science Olympiad Study Lab"})
    plt.close(fig)
    raw = buf.getvalue()
    return {
        "kind": "figure",
        "url": "data:image/png;base64," + base64.b64encode(raw).decode(),
        "alt": kind + " graph. Data: " + json.dumps(data),
        "attribution": "Original synthetic scenario: Science Olympiad Study Lab",
        "license": "CC0",
        "content_type": "image/png",
        "width": 1140,
        "height": 675,
        "sha256": hashlib.sha256(raw).hexdigest(),
    }, data


CASES = {
    "igneous": [
        (
            "Which cooling history produces large early crystals in a fine groundmass? State the two stages.",
            "Slow early cooling, followed by faster cooling of the remaining melt.",
        ),
        (
            "An extensive coarse-crystalline intrusion has an exposed area of 140 square kilometers. Name the listed large intrusive formation.",
            "Batholith",
        ),
        (
            "Why does a glassy volcanic texture require a different explanation from a coarse crystalline intrusive texture?",
            "Rapid quenching can prevent crystal growth; slower cooling permits larger crystals.",
        ),
    ],
    "clastic": [
        (
            "A bed has coarse grains at its bottom and fine grains at its top. Explain a likely change in the depositing flow.",
            "The depositing flow waned or lost energy; progressively finer particles settled.",
        ),
        (
            "A poorly sorted angular gravel-and-sand deposit lies at a steep valley mouth on land. Name a likely depositional landform.",
            "Alluvial fan",
        ),
        (
            "Why does roundness alone fail to uniquely determine transport distance?",
            "Source shape, mineral durability and transport process also affect rounding; distance is not uniquely recoverable.",
        ),
    ],
    "chem_sed": [
        (
            "Explain how an evaporite differs in origin from a deposit made predominantly of shell debris.",
            "An evaporite precipitates from concentrated dissolved ions; shell debris derives from organisms.",
        ),
        (
            "Name two processes that turn loose sediment into sedimentary rock.",
            "Compaction and cementation",
        ),
        (
            "Why can an organic sedimentary rock fail the definition of a mineral?",
            "A rock may consist of organic matter and lack one definite crystalline composition.",
        ),
    ],
    "metamorphic": [
        (
            "Explain why a single index mineral does not uniquely determine a maximum pressure and temperature.",
            "Bulk composition, mineral assemblage and pressure-temperature history also govern mineral stability.",
        ),
        (
            "A narrow recrystallized zone surrounds a hot intrusion. Name the dominant type of metamorphism and the main energy source.",
            "Contact metamorphism, driven mainly by heat from the intrusion.",
        ),
        (
            "Why should a regional low-to-high grade interpretation compare rocks of similar bulk composition?",
            "Different bulk compositions can produce different mineral assemblages at the same metamorphic conditions.",
        ),
    ],
    "mohs": [
        (
            "Distinguish hardness from tenacity in two short statements.",
            "Hardness is resistance to scratching; tenacity describes response to breaking, bending or deformation.",
        ),
        (
            "Explain why color alone is a weak identifier for many minerals.",
            "Impurities and structural defects can change color; different minerals may share the same color.",
        ),
        (
            "Name the optical property in which one line appears doubled through a transparent crystal.",
            "Double refraction",
        ),
    ],
    "metallic": [
        (
            "Explain why a reddish powder can identify an iron mineral more reliably than its external color.",
            "Streak can remain red-brown despite changes in external luster or color.",
        ),
        (
            "Describe how oxidation of sulfide minerals in wet oxygenated conditions can acidify drainage.",
            "Sulfide oxidation can generate sulfate and acidity; water transports the acidic products.",
        ),
        (
            "Why does an ore designation depend on prices and extraction technology?",
            "The useful constituent must be economically recoverable. Commodity prices and costs affect viability; improved extraction or recovery technology can lower costs or increase the recoverable fraction, making previously uneconomic material an ore.",
        ),
    ],
    "carbonates": [
        (
            "Two minerals have composition CaCO3 but different crystal structures. Name their relationship.",
            "Polymorphs",
        ),
        (
            "Why must an acid-reaction comparison specify test conditions and specimen condition?",
            "Acid concentration, temperature, powdering and surface condition can change reaction intensity.",
        ),
        (
            "A carbonate mineral reacts with acid. Name the gas released and one observation indicating the reaction.",
            "Carbon dioxide; bubbles or effervescence.",
        ),
    ],
    "silicates_framework": [
        (
            "Explain why physical properties can distinguish two minerals that share a chemical formula.",
            "Different crystal structures can produce different cleavage, hardness and other physical properties.",
        ),
        (
            "A crystal generates an electrical charge under mechanical stress. Name the permitted property.",
            "Piezoelectricity",
        ),
        (
            "Explain why good scratch resistance does not guarantee resistance to impact breakage.",
            "Hardness and tenacity are different properties; a hard mineral may be brittle or have easy cleavage.",
        ),
    ],
    "silicates_sheet_chain": [
        (
            "Explain how two cleavage directions near 90 degrees differ from cleavage at about 56 and 124 degrees.",
            "The angles reflect different orientations of weak bonding planes and distinguish common pyroxenes from amphiboles.",
        ),
        (
            "Why can an unknown mineral have a hardness range rather than one universal measured value?",
            "Composition, crystallographic direction and measurement variability can affect measured hardness.",
        ),
        (
            "What general mineral-family classification applies to a mineral built from silicon and oxygen with other ions?",
            "Silicate",
        ),
    ],
    "gems": [
        (
            "Explain how trace-element substitution can alter color without changing the host mineral species.",
            "Small amounts of substituted elements can change light absorption while preserving the host structure.",
        ),
        (
            "Why should cut shape and jewelry setting not be used as diagnostic mineral properties?",
            "They are manufactured features shared by many different materials.",
        ),
        (
            "Distinguish a transparent mineral from a translucent one.",
            "Transparent material transmits a recognizable image; translucent material transmits light without a clear image.",
        ),
    ],
    "oxides_ores": [
        (
            "Why is a hydroxide not described precisely by the word oxide alone?",
            "Hydroxides contain hydroxyl groups; an oxide-hydroxide classification may group both, but they are chemically distinct.",
        ),
        (
            "Explain why magnetism and streak together can be more useful than dark color alone.",
            "Many minerals are dark; combined magnetic response and powder color give more discriminating evidence.",
        ),
        (
            "Give one industrial reason an iron-bearing mineral may be valuable.",
            "It can be an economically recoverable source of iron for steel or other manufacture.",
        ),
    ],
    "salts": [
        (
            "Why can a mineral with a high specific gravity feel unexpectedly heavy for its size?",
            "It has greater mass per unit volume than a lower-density specimen.",
        ),
        (
            "A small trace of uranium is incorporated into a mineral that initially excludes most lead. Why can this help date its crystallization?",
            "Radioactive parent isotopes decay to daughter isotopes after formation, providing a clock if the system remains closed.",
        ),
        (
            "What is the difference between mineral habit and cleavage?",
            "Habit is the external growth form; cleavage is preferred breakage along structural planes.",
        ),
    ],
}


def coach_case(st, theme, index):
    question, answer = CASES[theme][index % 3]
    item = extra_item(
        st,
        "2027 B 3.h/3.i: " + theme,
        question,
        answer,
        source="mineral_properties" if st["number"] > 4 else "rock_classification",
    )
    item["spec"]["key_basis"] = "source-cited coach case"
    return item


def graph_questions(st, kind, variant):
    asset, data = graph_asset(kind, variant)
    if kind == "cooling":
        i = variant % 3
        rate = (data["temperature"][i] - data["temperature"][i + 1]) / 5
        a = extra_item(
            st,
            "3.i.iv.4 cooling rates",
            f"Use the cooling graph. Calculate the mean cooling rate from minute {data['times'][i]} to minute {data['times'][i + 1]} in degrees C per minute. Give a positive number.",
            rate,
            numeric=rate,
            asset=asset,
            source="igneous",
            data=data,
        )
        b = extra_item(
            st,
            "3.i.iv.4 texture and cooling",
            "For melts of equal composition, explain why slower cooling generally permits larger crystals. Do not infer composition from the graph.",
            "Slower cooling provides more time for crystal growth before the melt solidifies.",
            asset=asset,
            source="igneous",
            data=data,
        )
    elif kind == "sediment":
        value = data["V"][0] + data["V"][1]
        a = extra_item(
            st,
            "3.i.v.3 sediment sizes",
            "Use the sediment graph. Calculate the total clay-plus-silt percentage in sample V.",
            value,
            numeric=value,
            asset=asset,
            data=data,
        )
        target = "U" if data["U"][2] > data["V"][2] else "V"
        b = extra_item(
            st,
            "3.i.v.3 sorting and size",
            "Which sample has the greater sand fraction? Give its label and support your answer with both plotted sand percentages.",
            f"Sample {target}; U has {data['U'][2]}% sand and V has {data['V'][2]}% sand.",
            asset=asset,
            data=data,
        )
    else:
        density = data["mass"][1] / data["volume"][1]
        a = extra_item(
            st,
            "3.h.iii density",
            "Use the mass-volume graph. Calculate the density in grams per cubic centimeter.",
            density,
            numeric=density,
            asset=asset,
            source="mineral_properties",
            data=data,
        )
        b = extra_item(
            st,
            "3.h.iii density and specific gravity",
            "Explain what physical quantity the slope of this mass-volume graph represents and state whether doubling specimen volume changes that quantity for the same homogeneous material.",
            "The slope is density. Doubling volume doubles mass and leaves density unchanged.",
            asset=asset,
            source="mineral_properties",
            data=data,
        )
    a["spec"]["graph_kind"] = kind
    b["spec"]["graph_kind"] = kind
    return [a, b]


def data_rubric(item, points):
    stem = item["stem"].lower()
    answer = item["reference_answer"]
    prefix = f"{points} points total. "
    if item["question_type"] == "numeric":
        return (
            prefix
            + "Full credit for a numeric answer within the stated tolerance; answer-only numeric scoring. "
            + answer
        )
    if "compaction" in answer.lower() and "cementation" in answer.lower():
        return (
            prefix
            + f"Award {points / 2:g} for compaction and {points / 2:g} for cementation. Equivalent wording accepted."
        )
    if "both plotted sand percentages" in stem:
        return (
            prefix
            + f"Award 1 for the correct sample and {points - 1} for both correct sand percentages. "
            + answer
        )
    if "slope" in stem:
        return (
            prefix
            + f"Award {points / 2:g} for identifying density and {points / 2:g} for explaining its independence from specimen size. "
            + answer
        )
    if "directed stress" in stem:
        return (
            prefix
            + f"Award {points / 2:g} for growth/rotation into preferred orientation and {points / 2:g} for flat faces generally perpendicular to greatest compressive stress. Equivalent wording accepted."
        )
    if "main energy source" in stem:
        return (
            prefix
            + f"Award {points / 2:g} for contact metamorphism and {points / 2:g} for heat from the intrusion."
        )
    if answer.strip().rstrip(".").lower() == "alluvial fan" or stem.startswith(
        ("name ", "what general mineral-family", "two minerals", "a crystal generates")
    ):
        return (
            prefix
            + "Full credit for the correct named concept; scientifically equivalent wording accepted. "
            + answer
        )
    return (
        prefix
        + "Full credit for the scientifically complete explanation below; equivalent wording accepted. Partial credit for a correct but incomplete explanation, in proportion to the relevant reasoning supplied. "
        + answer
    )


def generate_suite():
    rows = load_rows()
    gen = ExpandedGenerator(rows)
    tests = []
    all_slugs = sorted({s for _, _, _, stations in PLANS for _, ss in stations for s in ss})
    pm = asm.prepare_photos(all_slugs, copy=False)
    for record in pm.values():
        record["url"] = "/static/media/rocks-and-minerals-b-practice/" + record["file"]
    pm["oolitic-limestone"] = json.loads(
        asm.ROOT.joinpath("data/review/rm-expanded-2027/tests.json").read_text()
    )["meta"]["photo_map"]["oolitic-limestone"]
    for variant, (number, title, level, plan) in enumerate(PLANS):
        test = {
            "test_id": f"rm-2027-b-mock-{number}",
            "title": f"Rocks and Minerals B 2027: Mock {number} - {title}",
            "seed": 2027112800 + variant,
            "duration_minutes": 50,
            "level": level,
            "stations": [],
            "items": [],
            "instructions": "50-minute, open-binder written practice for up to two students. Eight themed sections; suggested six minutes each plus two minutes to check. This is not a locked physical-station rotation. Regional papers exclude starred specimens. One Class II calculator, one magnifier, any-size three-ring binder, one commercial field guide and one annotated official list; no specimens, real acid or taste tests. Give one or two precise sentences where explanation is requested. Timing is an estimate pending student pilot data.",
        }
        for index, (theme, slugs) in enumerate(plan, 1):
            st = Station(
                index,
                theme,
                "medium" if level == "regional" else "hard",
                THEMES[theme]["title"],
                list(slugs),
            )
            titles = {
                ("7", 7): "Quartz, feldspar and micas",
                ("8", 5): "Native elements and density evidence",
                ("8", 7): "Plagioclase and mafic silicates",
                ("8", 8): "Contrasting silicates and physical properties",
                ("9", 7): "Amphiboles and pyroxene",
                ("9", 8): "Silicates and heavy sulfate minerals",
            }
            st.title = titles.get((number, index), st.title)
            sd = {
                "number": index,
                "theme": theme,
                "title": st.title,
                "tier": st.tier,
                "specimens": [
                    {
                        "label": st.label(s),
                        "letter": st.letter(s),
                        "slug": s,
                        "name": rows[s]["list_name"],
                        "state_national_only": s in STARRED,
                    }
                    for s in slugs
                ],
                "lookalike_pairs": [],
                "hints": {},
            }
            test["stations"].append(sd)
            ids = gen.build_identify(st)
            for item in ids:
                row = rows[item["spec"]["specimen"]]
                item["points"] = 2.0
                item["estimated_seconds"] = 25
                item["stem"] += " Additional specimen observations: " + observed(row) + "."
                if row["slug"] == "bornite":
                    item["spec"]["mandatory_diagnostic"] = True
                if row["slug"] in {
                    "muscovite-mica",
                    "mica-schist",
                    "garnet-schist",
                    "serpentinite",
                }:
                    item["accepted"] = [
                        a
                        for a in item["accepted"]
                        if a not in {"white mica", "schist", "serpentine"}
                    ]
                if row["slug"] == "orthoclase-feldspar":
                    item["reference_answer"] = "Orthoclase/Microcline (potassium feldspar)"
                    item["accepted"] = sorted(
                        set(item["accepted"])
                        | {
                            "orthoclase",
                            "microcline",
                            "orthoclase/microcline",
                            "potassium feldspar",
                            "k-feldspar",
                        }
                    )
                item["rubric"] = (
                    "2 points for the correct listed identity; accept scientifically equivalent names: "
                    + ", ".join(item["accepted"])
                    + "."
                )
                item["assets"] = asm.build_assets(item, sd, pm)
            rng = random.Random(f"{number}:{index}")
            follow = []
            options = [
                (
                    gen.build_classify_one(st, rng, all_slugs, {"acid_reaction"})
                    if level == "regional"
                    else gen.build_classify_set(st, rng, all_slugs, {"acid_reaction", "magnetism"})
                ),
                gen.build_rank(st, rng, all_slugs),
                gen.build_explain(st, rng, all_slugs),
                gen.build_application(st, rng, all_slugs),
            ]
            for slot, item in enumerate(options):
                if (
                    item
                    and item["kind"] == "rank"
                    and item["spec"]["axis"]
                    in {"metamorphic_grade", "coal_rank", "igneous_crystal_size"}
                ):
                    item = None
                if (
                    item
                    and item["kind"].startswith("classify_")
                    and item["spec"]["axis"] == "cleavage_count"
                    and (
                        {"bornite", "chalcopyrite"}.intersection(item["spec"]["listed"])
                        or (number == "9" and index == 5)
                    )
                ):
                    item = None
                if not item:
                    item = coach_case(sd, theme, slot + variant)
                if item["kind"] == "explain":
                    details = (
                        item["rubric"]
                        .split("correct contrast: ", 1)[1]
                        .split(". Naming", 1)[0]
                        .split(" | ")
                    )
                    safe = [
                        (k, c)
                        for k, c in zip(item["spec"]["valid_keys"], details)
                        if not (
                            k == "cleavage"
                            and {"bornite", "chalcopyrite"}.intersection(
                                {item["spec"]["a"], item["spec"]["b"]}
                            )
                        )
                        and k
                        not in {
                            "roundness",
                            "grain_composition",
                            "metamorphic_grade",
                            "grade",
                            "acid_reaction",
                            "cleavage_dirs",
                            "cleavage_directions",
                            "streak",
                        }
                    ]
                    if not safe:
                        item = coach_case(sd, theme, slot + variant)
                    else:
                        item["spec"]["valid_keys"] = [k for k, _ in safe]
                        item["spec"]["primary_key"] = safe[0][0]
                        details = [c for _, c in safe]
                        item["reference_answer"] = details[0]
                        item["accepted"] = details
                        item["stem"] += (
                            " Use " + " or ".join(c.split(":", 1)[0] for c in details) + "."
                        )
                        item["rubric"] = (
                            "One point for naming a correct property, two for the correct contrast; accept equivalent scientific wording. "
                            + " | ".join(details)
                        )
                if item["kind"] == "application" and (
                    "asbest" in item["spec"]["basis"] or "talcum" in item["stem"].lower()
                ):
                    item = coach_case(sd, theme, slot + variant)
                if any(other["stem"] == item["stem"] for other in follow):
                    replacements = [coach_case(sd, theme, k) for k in range(3)]
                    item = next(
                        candidate
                        for candidate in replacements
                        if all(candidate["stem"] != other["stem"] for other in follow)
                    )
                if item["kind"] == "application" and item["spec"]["basis"].startswith(
                    "primary_use="
                ):
                    item["stem"] += (
                        " Assume material of suitable purity and quality for the stated use."
                    )
                    item["rubric"] = item["rubric"].replace(
                        "no other specimen in this station does", "this is the intended best match"
                    )
                if item["kind"] == "rank":
                    item["accepted"] = [
                        a for a in item["accepted"] if ">" not in a and " and " not in a
                    ]
                if (
                    item["kind"] in {"classify_set", "classify_one"}
                    and item["spec"]["axis"] == "clast_size"
                ):
                    item["stem"] = (
                        item["stem"]
                        .replace(
                            "are made of sand-sized grains",
                            "have dominant sand-sized framework grains",
                        )
                        .replace(
                            "are made of gravel-sized clasts",
                            "have dominant gravel-sized framework clasts",
                        )
                    )
                item["assets"] = (
                    asm.build_assets(item, sd, pm)
                    if item["asset_slugs"]
                    else item.get("assets", [])
                )
                follow.append(item)
            if index in {1, 2, 5}:
                kind = {1: "cooling", 2: "sediment", 5: "density"}[index]
                follow[2:] = graph_questions(sd, kind, variant)
            if variant == 2 and index == 3:
                follow[2] = extra_item(
                    sd,
                    "3.i.vi.4 directed pressure and foliation",
                    "A foliated rock contains aligned platy minerals. Explain how directed stress can produce this texture and how the mineral alignment generally relates to the greatest compressive stress.",
                    "During recrystallization, platy minerals can grow or rotate into a preferred orientation. Their flat faces generally align perpendicular to the greatest compressive stress.",
                    source="metamorphism",
                )
                asset, data = graph_asset("contact", variant)
                follow[3] = extra_item(
                    sd,
                    "3.i.vi.5 contact metamorphism",
                    "In the schematic cross-section, P is a cooling intrusion and Q is a narrow heated zone in the host rock. Name the dominant metamorphism at Q and identify its main energy source.",
                    "Contact metamorphism; heat from the intrusion.",
                    asset=asset,
                    source="metamorphism",
                    data=data,
                )
            # Exactly ten non-identification points at every section, balanced by subject.
            for item, points in zip(follow, [2, 3, 3, 2]):
                item["points"] = float(points)
                item["estimated_seconds"] = 60
                if item["kind"] == "data_interpretation":
                    item["rubric"] = data_rubric(item, points)
                elif item["kind"] == "explain":
                    item["rubric"] = (
                        f"{points} points total: one for a correct property and {points - 1} for the accurate contrast. Equivalent wording accepted. "
                        + item["reference_answer"]
                    )
            test["items"] += ids + follow
        for pos, item in enumerate(test["items"], 1):
            item.update(
                {
                    "position": pos,
                    "section": f"Station {item['station']}: {test['stations'][item['station'] - 1]['title']}",
                }
            )
            item.setdefault("label", f"{item['station']}.{pos}")
            item["presentation"] = {
                "section": item["section"],
                "tiebreaker": item.get("question_type") == "numeric",
            }
        test["items"][0]["presentation"]["section"] = (
            test["instructions"] + " " + test["items"][0]["section"]
        )
        test["profile"] = exam_profile.summarize(test["items"])
        test["profile"]["rock_point_share"] = 0.5
        test["tiebreaker_positions"] = [
            i["position"] for i in test["items"] if i["question_type"] == "numeric"
        ]
        test["timing_target"] = {
            "estimated_work_seconds": sum(i["estimated_seconds"] for i in test["items"]),
            "review_buffer_seconds": 280,
            "student_calibrated": False,
        }
        test["profile_violations"] = validate_test(test)
        if test["profile_violations"]:
            raise ValueError((number, test["profile_violations"]))
        tests.append(test)
    return {
        "meta": {
            "generator_version": "rm-coach-evidence-v1",
            "original": True,
            "table_sha256": asm.table_sha256(),
            "key_source_path": "data/review/rm-coach-2027/tests.json",
            "photo_map": pm,
            "sources": SOURCES,
            "review_status": "AI authored; no human coach certification; no student timing calibration",
        },
        "tests": tests,
    }


def validate_test(test):
    errors = []
    items = test["items"]
    p = exam_profile.summarize(items)
    if len(items) != 64 or len(test["stations"]) != 8:
        errors.append("Expected 64 questions in 8 sections")
    if not 0.30 <= p["identification_point_share"] <= 0.50:
        errors.append("Identification outside official point band")
    rock = sum(i["points"] for i in items if i["station"] <= 4)
    if rock * 2 != p["total_points"]:
        errors.append("Rock/mineral point imbalance")
    if test["level"] == "regional":
        for i in items:
            if i["kind"] == "identify" and i["spec"]["specimen"] in STARRED:
                errors.append("Starred specimen on regional paper")
    if len({i["stem"] for i in items}) != 64:
        errors.append("Duplicate stems")
    for i in items:
        if not i["reference_answer"] or not i["rubric"]:
            errors.append("Missing key or rubric")
        if i["kind"] == "identify" and not i["assets"]:
            errors.append("Missing ID figure")
    if sum(i["estimated_seconds"] for i in items) > 3000:
        errors.append("Work estimate exceeds duration")
    return errors
