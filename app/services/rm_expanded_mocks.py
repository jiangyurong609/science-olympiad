"""Additional 2027 Division B station papers, with original data interpretation tasks.

Past papers guide the format, never supply copied question text. These are State/National
practice: starred specimens are deliberately allowed. Diagram assets are self-contained PNGs,
so adding a paper cannot expose students to a missing static file during a deployment.
"""

from __future__ import annotations

import base64
import copy
import hashlib
import io
import json
import re
from collections import Counter
from types import SimpleNamespace

from PIL import Image, ImageDraw, ImageFont

from app.services import exam_profile, rm_exam_assembler as asm
from app.services.rm_station_generator import StationGenerator
from app.services.specimen_table import ROOT, load_rows

SPEC_PATH = ROOT / "data/review/rm-expanded-2027/tests.json"
PLANS = [
    {
        "test_id": "rm-2027-b-mock-4",
        "title": "Rocks and Minerals B 2027: Comprehensive Mock 4 (State/National)",
        "seed": 2027112704,
        "stations": [
            ("clastic", "hard"),
            ("igneous", "medium"),
            ("chem_sed", "medium"),
            ("metamorphic", "hard"),
            ("metallic", "hard"),
            ("carbonates", "medium"),
            ("silicates_framework", "medium"),
            ("gems", "medium"),
        ],
    },
    {
        "test_id": "rm-2027-b-mock-5",
        "title": "Rocks and Minerals B 2027: Comprehensive Mock 5 (State/National)",
        "seed": 2027112705,
        "stations": [
            ("metamorphic", "hard"),
            ("chem_sed", "medium"),
            ("igneous", "hard"),
            ("clastic", "hard"),
            ("salts", "medium"),
            ("silicates_sheet_chain", "hard"),
            ("oxides_ores", "hard"),
            ("mohs", "medium"),
        ],
    },
    {
        "test_id": "rm-2027-b-mock-6",
        "title": "Rocks and Minerals B 2027: Comprehensive Mock 6 (State/National)",
        "seed": 2027112706,
        "stations": [
            ("chem_sed", "medium"),
            ("clastic", "hard"),
            ("metamorphic", "hard"),
            ("igneous", "medium"),
            ("silicates_sheet_chain", "hard"),
            ("gems", "medium"),
            ("carbonates", "hard"),
            ("metallic", "hard"),
        ],
    },
]
SOURCES = {
    "rules": "https://www.soinc.org/rules-2027",
    "mineral_properties": "https://msaweb.org/mineral-id-key/",
    "rock_classification": "https://www.nps.gov/subjects/geology/how-rocks-are-classified.htm",
    "igneous": "https://www.nps.gov/subjects/geology/igneous.htm",
    "metamorphism": "https://www.nps.gov/subjects/geology/metamorphic.htm",
}


class ExpandedGenerator(StationGenerator):
    def __init__(self, rows=None):
        super().__init__(rows)
        # Habit scope is explicitly limited; avoid oversimplified grade, ripple-direction
        # and coal heating-value statements inherited from the older fact bank.
        self.facts = [
            f
            for f in self.facts
            if f["id"]
            not in {"asbestos", "grade-def", "ripples", "coal-rank-top", "coal-rank-bottom"}
        ]

    def _usable(self, slug):
        # The official list names Quartz Sandstone, Arkose and Greywacke; a parent
        # category labelled only 'Sandstone' is not a separate identification target.
        return super()._usable(slug) and slug != "sandstone-sedimentary"


def data_figure(title: str, columns: list[str], rows: list[list[str]]) -> dict:
    """Draw the actual numerical stimulus, without any worked answers or specimen names."""
    width, height = 1000, 150 + 62 * len(rows)
    image = Image.new("RGB", (width, height), "#ffffff")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=21)
    small = ImageFont.load_default(size=18)
    draw.text((26, 18), title, fill="#163e52", font=font)
    cell = (width - 52) / len(columns)
    draw.rectangle((26, 67, width - 26, 112), fill="#163e52")
    for i, label in enumerate(columns):
        draw.text((36 + i * cell, 80), label, fill="white", font=small)
    for j, row in enumerate(rows):
        y = 114 + 62 * j
        draw.rectangle((26, y, width - 26, y + 60), fill="#edf3f5" if j % 2 == 0 else "white")
        for i, value in enumerate(row):
            draw.text((36 + i * cell, y + 16), str(value), fill="#172a33", font=small)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    raw = buffer.getvalue()
    return {
        "kind": "figure",
        "url": "data:image/png;base64," + base64.b64encode(raw).decode(),
        "alt": title
        + "; "
        + "; ".join(", ".join(f"{k}: {v}" for k, v in zip(columns, row)) for row in rows),
        "attribution": "Original scenario and diagram: Science Olympiad Study Lab",
        "license": "CC0",
        "content_type": "image/png",
        "width": width,
        "height": height,
        "sha256": hashlib.sha256(raw).hexdigest(),
    }


def extra_item(
    station,
    topic,
    stem,
    answer,
    accepted=None,
    *,
    points=2,
    asset=None,
    numeric=None,
    source="rock_classification",
    rubric=None,
    data=None,
):
    return {
        "kind": "data_interpretation",
        "category": "application",
        "theme": station["theme"],
        "tier": station["tier"],
        "station": station["number"],
        "section": f"Station {station['number']}: {station['title']}",
        "label": "",
        "asset_slugs": [],
        "assets": [copy.deepcopy(asset)] if asset else [],
        "question_type": "numeric" if numeric is not None else "short_answer",
        "stem": stem,
        "choices": [],
        "correct_index": None,
        "points": float(points),
        "reference_answer": f"{numeric:.2f}" if numeric is not None else str(answer),
        "accepted": accepted or [str(answer)],
        "rubric": rubric
        or f"{answer}. Award {points} points for the stated conclusion; accept equivalent wording.",
        "key_value": numeric,
        "tolerance": 0.01 if numeric is not None else 0,
        "spec": {
            "kind": "data_interpretation",
            "topic": topic,
            "source": SOURCES[source],
            "scenario_data": data or {},
        },
        "scope": topic,
    }


def supplements(test, variant):
    rock = {s["theme"]: s for s in test["stations"][:4]}
    mineral = test["stations"][4:]
    result = []
    # Original grain-size distributions: largest clasts are not necessarily dominant.
    distributions = [
        ([5, 10, 80, 5], [40, 35, 20, 5]),
        ([2, 8, 85, 5], [55, 25, 15, 5]),
        ([5, 5, 75, 15], [30, 40, 25, 5]),
    ]
    a, b = distributions[variant]
    fig = data_figure(
        "Sediment sieve analysis (% by dry mass)",
        ["Sample", "Clay", "Silt", "Sand", "Gravel"],
        [["U", *map(str, a)], ["V", *map(str, b)]],
    )
    st = rock["clastic"]
    result += [
        extra_item(
            st,
            "3.i.v.3 grain size and sorting",
            "Using the sieve-analysis figure, which sample has the larger sand fraction? Answer U or V.",
            "U",
            ["U", "sample U"],
            points=1,
            asset=fig,
            data={"U": a, "V": b},
        ),
        extra_item(
            st,
            "3.i.v.3 grain size and sorting",
            "Using the same figure, calculate the combined clay-and-silt percentage in sample V. Give a number in percent.",
            b[0] + b[1],
            asset=fig,
            numeric=b[0] + b[1],
            data={"V": b},
        ),
    ]
    # Each paper tests a different depositional or metamorphic inference.
    rock_questions = [
        [
            (
                "clastic",
                "3.i.v.6 sedimentary structures",
                "An upright bed grades from coarse grains at its base to fine grains at its top. What change in the depositing current best explains this pattern?",
                "The current lost energy or slowed during deposition.",
                ["decreasing energy", "waning flow", "slowing current"],
            ),
            (
                "igneous",
                "3.i.iv.1 texture and cooling",
                "A lava contains large early crystals surrounded by a fine-grained groundmass. State the two-stage cooling history indicated by these textures.",
                "Slow initial cooling allowed large crystals to grow, followed by faster cooling of the remaining melt.",
                ["slow then fast cooling", "slow cooling followed by rapid cooling"],
            ),
            (
                "metamorphic",
                "3.i.vi.5 contact metamorphism",
                "A narrow zone of recrystallized country rock surrounds a hot intrusion, without pervasive regional foliation. Name the dominant type of metamorphism.",
                "Contact metamorphism",
                ["contact metamorphism", "thermal metamorphism"],
            ),
            (
                "chem_sed",
                "3.i.v.5 depositional environments",
                "A shallow restricted basin repeatedly loses water to evaporation and precipitates dissolved salts. Name the general deposit type produced.",
                "Evaporite deposit",
                ["evaporite", "evaporites", "evaporite deposit"],
            ),
        ],
        [
            (
                "clastic",
                "3.i.v.3 rounding and transport",
                "Two deposits have equal average grain size but one has much more rounded clasts. Give one transport process that can produce greater rounding without requiring a different source mineral.",
                "Abrasion during transport wears down corners and edges.",
                ["abrasion", "abrasion during transport"],
            ),
            (
                "igneous",
                "3.i.iv.3 igneous formations",
                "An extensive body of exposed, coarse-grained intrusive rock represents crystallized magma at depth. Which listed large intrusive formation is appropriate?",
                "Batholith",
                ["batholith", "a batholith"],
            ),
            (
                "metamorphic",
                "3.i.vi.4 protoliths",
                "A pure quartz-rich sand deposit is buried, lithified and then recrystallized without melting until its grains interlock. What listed metamorphic rock is the expected product?",
                "Quartzite",
                ["quartzite"],
            ),
            (
                "chem_sed",
                "3.i.v.6 sedimentary structures",
                "Polygonal cracks preserved on an ancient muddy bedding surface indicate which wetting/drying history?",
                "Wet mud dried and contracted during exposure.",
                ["drying", "desiccation", "wet sediment dried"],
            ),
        ],
        [
            (
                "clastic",
                "3.i.v.5 depositional environments",
                "A poorly sorted mixture of angular gravel and sand lies at a steep valley mouth on land. Identify the most likely depositional landform.",
                "Alluvial fan",
                ["alluvial fan", "an alluvial fan"],
            ),
            (
                "igneous",
                "3.i.iv.5 plate settings",
                "Melt erupted at a spreading oceanic ridge produces dark, fine-grained, mafic oceanic crust. Name the listed volcanic rock expected there.",
                "Basalt",
                ["basalt"],
            ),
            (
                "metamorphic",
                "3.i.vi.6 index minerals",
                "Why is the presence of one index mineral alone insufficient to establish a unique maximum pressure and temperature for a metamorphic rock?",
                "Its stability also depends on bulk composition and the pressure-temperature path; the assemblage and context are needed.",
                [
                    "composition and metamorphic history affect mineral stability",
                    "bulk composition and pressure temperature path",
                ],
            ),
            (
                "chem_sed",
                "3.i.v.2 composition",
                "An unconsolidated accumulation consists mostly of broken calcium-carbonate shells in shallow water. Which of clastic siliciclastic, evaporite, or biochemical best describes its origin?",
                "Biochemical",
                ["biochemical", "bioclastic", "organic/bioclastic"],
            ),
        ],
    ]
    for theme, topic, stem, ans, accepted in rock_questions[variant]:
        result.append(
            extra_item(
                rock[theme],
                topic,
                stem,
                ans,
                accepted,
                source="metamorphism"
                if theme == "metamorphic"
                else "igneous"
                if theme == "igneous"
                else "rock_classification",
            )
        )
    # Numeric keys derive from the measurements printed in the diagram, not mineral averages.
    masses = [54.0, 81.0, 108.0]
    starts = [20.0, 35.0, 40.0]
    ends = [40.0, 65.0, 80.0]
    mass, before, after = masses[variant], starts[variant], ends[variant]
    fig = data_figure(
        "Unknown mineral: laboratory measurements",
        ["Measurement", "Value", "Units"],
        [
            ["Mass", str(mass), "g"],
            ["Water before", str(before), "mL"],
            ["Water after", str(after), "mL"],
        ],
    )
    result.extend(
        [
            extra_item(
                mineral[0],
                "3.h.iii density",
                "Using the mineral-measurement figure, calculate the displaced volume in cubic centimeters. Give a number.",
                after - before,
                numeric=after - before,
                asset=fig,
                source="mineral_properties",
                data={"before": before, "after": after},
            ),
            extra_item(
                mineral[0],
                "3.h.iii density",
                "Using the mineral-measurement figure, calculate density in g/cm^3. Give a number to two decimal places.",
                mass / (after - before),
                numeric=mass / (after - before),
                asset=fig,
                source="mineral_properties",
                data={"mass": mass, "before": before, "after": after},
            ),
        ]
    )
    mineral_questions = [
        [
            (
                "3.h.v mineral habit",
                "A mineral grows as many slender needlelike crystals. What listed habit term describes this?",
                "Acicular",
                ["acicular", "needlelike", "needle-like"],
            ),
            (
                "3.h.iii tenacity",
                "A metallic specimen can be hammered into a thin sheet without breaking. What tenacity term describes it?",
                "Malleable",
                ["malleable", "malleability"],
            ),
            (
                "3.h.iii diaphaneity",
                "Light passes through a mineral, but objects cannot be seen distinctly through it. Name its diaphaneity.",
                "Translucent",
                ["translucent"],
            ),
            (
                "3.h.vii polymorphs",
                "Two crystalline substances have the same chemical formula but different crystal structures. What is this relationship called?",
                "Polymorphism",
                ["polymorphs", "polymorphism"],
            ),
        ],
        [
            (
                "3.h.v mineral habit",
                "Many small rounded, grape-like masses cover the surface of a specimen. What listed habit term describes the aggregate?",
                "Botryoidal",
                ["botryoidal"],
            ),
            (
                "3.h.iii cleavage and fracture",
                "A specimen repeatedly breaks along smooth parallel planes. Which structural feature makes those planes easier to separate?",
                "Relatively weak bonding along particular crystal planes.",
                ["weak bonds along crystal planes", "planes of weaker bonding"],
            ),
            (
                "3.h.iv fluorescence",
                "A specimen emits visible light during ultraviolet illumination and stops when the UV lamp is removed. Name the property.",
                "Fluorescence",
                ["fluorescence", "fluorescent"],
            ),
            (
                "3.h.xii Bowen reaction series",
                "For an ideal cooling magma following the discontinuous branch, which occurs first: high-temperature olivine crystallization or lower-temperature biotite crystallization?",
                "Olivine crystallization",
                ["olivine", "olivine crystallization"],
            ),
        ],
        [
            (
                "3.h.v mineral habit",
                "A specimen surface is covered with a dense layer of tiny projecting crystals. What listed habit term describes that coating?",
                "Druzy",
                ["druzy", "drusy"],
            ),
            (
                "3.h.iv double refraction",
                "One printed line viewed through a clear crystal appears doubled. What listed optical property is demonstrated?",
                "Double refraction",
                ["double refraction", "birefringence"],
            ),
            (
                "3.h.vi chemistry and color",
                "Two specimens of one mineral species differ in color because small amounts of a different element replace atoms in the crystal. Name the cause of the color variation.",
                "Trace-element substitution or trace impurities.",
                ["trace elements", "trace element substitution", "impurities"],
            ),
            (
                "3.h.xiii economic uses",
                "A mineral deposit can supply a metal at a profit under current technology and prices. What economic-geology term describes the useful material?",
                "Ore",
                ["ore", "an ore"],
            ),
        ],
    ]
    for index, (topic, stem, ans, accepted) in enumerate(mineral_questions[variant]):
        result.append(
            extra_item(
                mineral[(index + 1) % 4], topic, stem, ans, accepted, source="mineral_properties"
            )
        )
    return result


def generate_suite():
    gen = ExpandedGenerator(load_rows())
    original = json.loads(asm.SPEC_PATH.read_text())
    prior = Counter(
        sp["slug"] for t in original["tests"] for st in t["stations"] for sp in st["specimens"]
    )
    tests = []
    for variant, plan in enumerate(PLANS):
        test = asm.assemble_test(gen, plan, prior)
        for station in test["stations"]:
            prior.update(sp["slug"] for sp in station["specimens"])
        tests.append(test)
    slugs = sorted({sp["slug"] for t in tests for st in t["stations"] for sp in st["specimens"]})
    photo_map = asm.prepare_photos(slugs, copy=False)
    for record in photo_map.values():
        record["url"] = "/static/media/rocks-and-minerals-b-practice/" + record["file"]
        assert (ROOT / "app" / record["url"].lstrip("/")).is_file()
    if "oolitic-limestone" in photo_map:
        # The older library image depicts loose ooids. This independently documented
        # hand specimen is actual lithified limestone (GeoDIL 297, CC0, Mike Davis).
        specimen = SPEC_PATH.parent / "assets/3f150037ce91df59b063.jpg"
        raw = specimen.read_bytes()
        with Image.open(io.BytesIO(raw)) as image:
            width, height = image.size
        photo_map["oolitic-limestone"].update(
            {
                "file": specimen.name,
                "url": "data:image/jpeg;base64," + base64.b64encode(raw).decode(),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "width": width,
                "height": height,
                "attribution": "Mike Davis / Geoscience Digital Image Library",
                "license": "CC0 1.0",
                "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
                "source_url": "https://commons.wikimedia.org/wiki/File:Oolitic_limestone_(GeoDIL_number_-_297).jpg",
                "title": "Oolitic limestone, GeoDIL 297, Bedford, Indiana",
                "library_file": str(specimen.relative_to(ROOT)),
            }
        )
    for variant, test in enumerate(tests):
        stations = {s["number"]: s for s in test["stations"]}
        # Avoid apparent universal grade sequences, specimen-variable acid intensity,
        # and a recall question whose answer repeats another photograph's identity.
        test["items"] = [
            i
            for i in test["items"]
            if not (
                (i["kind"] == "rank" and i["spec"]["axis"] in {"metamorphic_grade", "coal_rank"})
                or (
                    i["kind"] in {"classify_one", "classify_set"}
                    and i["spec"]["axis"] == "acid_reaction"
                )
                or (
                    i["kind"] == "recall_photo"
                    and i["spec"]["field"] in {"metamorphic_to", "formula"}
                )
                or (i["kind"] == "application" and "asbest" in i["spec"]["basis"])
            )
        ]
        for item in test["items"]:
            item["assets"] = asm.build_assets(item, stations[item["station"]], photo_map)
            if item["category"] == "identify":
                item["points"] = 2.0
                row = gen.rows[item["spec"]["specimen"]]
                if row.get("family") == "organic" or "mineraloid" in row.get("family", ""):
                    item["stem"] = item["stem"].replace(
                        "Identify the rock/mineral shown", "Identify the specimen shown"
                    )
                # Official footnote 1 explicitly requires information for these specimens.
                required = {
                    "bornite": "has the formula Cu5FeS4",
                    "magnesite": "has the formula MgCO3",
                }
                slug = item["spec"]["specimen"]
                if slug in required and required[slug] not in item["stem"]:
                    item["stem"] += f" Supplied diagnostic information: it {required[slug]}."
                rock_clues = {
                    "quartz-sandstone": "has sand-sized framework grains composed of over 90% quartz",
                    "arkose": "contains sand-sized grains including abundant feldspar as well as quartz",
                    "breccia-sedimentary": "has dominant angular framework clasts measuring 5-20 mm across",
                    "conglomerate-sedimentary": "has dominant rounded framework clasts measuring 5-20 mm across",
                    "greywacke": "contains sand-sized quartz and lithic fragments in an abundant fine-grained matrix; the supplied petrographic classification is an immature lithic sandstone",
                    "basalt-igneous": "has a fine-grained mafic groundmass dominated by plagioclase and pyroxene",
                    "andesite-igneous": "has a fine-grained intermediate-composition groundmass containing plagioclase and amphibole or pyroxene",
                    "granite-igneous": "has visible quartz, potassium feldspar and plagioclase, with minor dark minerals",
                    "obsidian-igneous": "is volcanic glass; supplied bulk-composition analysis for this specimen is felsic",
                    "pumice-igneous": "is highly vesicular volcanic glass; supplied bulk-composition analysis for this specimen is felsic",
                    "scoria": "is a vesicular volcanic rock; supplied bulk-composition analysis for this specimen is mafic",
                    "pegmatite": "has interlocking crystals larger than a centimeter; this particular specimen has a felsic bulk composition",
                    "syenite": "is a coarse-grained intrusive rock dominated by alkali feldspar with little quartz; its supplied bulk-composition class is intermediate",
                    "peridotite": "is an ultramafic intrusive rock dominated by olivine and pyroxene",
                    "diorite-igneous": "has coarse crystals dominated by plagioclase with amphibole or pyroxene and little quartz",
                    "gabbro-igneous": "has coarse mafic crystals dominated by calcium-rich plagioclase and pyroxene",
                    "rock-gypsum-sedimentary": "is a massive sulfate evaporite with hardness about 2",
                    "rock-salt-halite": "is an evaporite composed of NaCl; taste testing is prohibited",
                    "bauxite": "is a sedimentary aggregate of aluminum hydroxides and oxides",
                    "mica-schist": "contains abundant aligned mica flakes and displays schistose foliation",
                    "phyllite-metamorphic": "has fine grains, a silky foliation sheen and no coarse mica flakes visible without magnification",
                    "quartzite-metamorphic": "consists of interlocking recrystallized quartz grains and scratches glass",
                    "talc-schist-soapstone": "is talc-rich, very soft and has a soapy feel; use the combined official list entry for identification",
                    "serpentinite": "formed by hydration of an ultramafic protolith and consists mainly of serpentine minerals",
                    "anthracite": "is hard, shiny, high-rank coal; classification follows the official 2027 specimen list",
                    "bituminous-coal": "is an organic sedimentary fossil fuel between lignite and anthracite in rank",
                    "lignite": "is brown low-rank coal that retains more moisture than higher-rank coal",
                    "coquina": "is composed of coarse broken shell fragments cemented together",
                    "fossil-limestone": "contains visible fossils in a calcium-carbonate matrix",
                    "oolitic-limestone": "consists mainly of cemented rounded coated carbonate grains called ooids",
                }
                clue = rock_clues.get(slug)
                if row["kind"] == "mineral" and row.get("formula") and slug not in required:
                    clue = "has chemical composition " + row["formula"]
                if clue:
                    item["stem"] += " Supplied specimen observation: it " + clue + "."
                item["stem"] = re.sub(r"\(Test result: it [^.]*grade[^.]*\.\)", "", item["stem"])
                if slug == "orthoclase-feldspar":
                    item["reference_answer"] = "Orthoclase/Microcline (potassium feldspar)"
                # National FAQ: slash-paired names are interchangeable for identification.
                accepted = set(item["accepted"])
                for part in row["list_name"].split("/"):
                    accepted.add(part.lower().strip())
                if slug in {"mica-schist", "garnet-schist"}:
                    accepted.discard("schist")
                if slug == "muscovite-mica":
                    accepted.discard("white mica")
                if slug == "serpentinite":
                    accepted.discard("serpentine")
                item["accepted"] = sorted(accepted)
                item["rubric"] = (
                    "Accept any of the official identification names: "
                    + ", ".join(item["accepted"])
                    + "."
                )
            if item["kind"] == "rank":
                # A bare greater-than sign conflicts with the requested ascending order.
                item["accepted"] = [
                    a for a in item["accepted"] if ">" not in a and " and " not in a
                ]
            if item["kind"] == "explain":
                contrasts = (
                    item["rubric"]
                    .split("correct contrast: ", 1)[1]
                    .split(". Naming", 1)[0]
                    .split(" | ")
                )
                contrasts = [
                    c.replace(
                        "Quartz Sandstone is made of quartz",
                        "Quartz Sandstone has a quartz-dominated framework",
                    ).replace(
                        "Greywacke is made of rock fragments in clay matrix",
                        "Greywacke contains abundant lithic fragments in a fine-grained matrix",
                    )
                    for c in contrasts
                ]
                if "grain_size" in item["spec"]["valid_keys"] and {
                    item["spec"]["a"],
                    item["spec"]["b"],
                } & {"breccia-sedimentary", "conglomerate-sedimentary"}:
                    keep = [
                        (k, c)
                        for k, c in zip(item["spec"]["valid_keys"], contrasts)
                        if k != "grain_composition"
                    ]
                    item["spec"]["valid_keys"] = [k for k, _ in keep]
                    item["spec"]["primary_key"] = item["spec"]["valid_keys"][0]
                    contrasts = [c for _, c in keep]
                if len(contrasts) > 1 and {"grain_composition", "grain_size"} & set(
                    item["spec"]["valid_keys"]
                ):
                    keep = [
                        (k, c)
                        for k, c in zip(item["spec"]["valid_keys"], contrasts)
                        if k != "roundness"
                    ]
                    item["spec"]["valid_keys"] = [k for k, _ in keep]
                    item["spec"]["primary_key"] = item["spec"]["valid_keys"][0]
                    contrasts = [c for _, c in keep]
                item["reference_answer"] = contrasts[0]
                item["accepted"] = contrasts
                item["rubric"] = (
                    "Two points: name a valid differentiating property AND state the correct contrast. "
                    "One point: correct property without the contrast. Accept equivalent wording. "
                    "Valid contrasts: " + " | ".join(contrasts)
                )
                property_names = [c.split(":", 1)[0] for c in contrasts]
                item["stem"] += (
                    " Use " + " or ".join(property_names) + " and state the contrast explicitly."
                )
            if item["kind"] == "recall_photo" and item["spec"]["field"] == "streak":
                item["accepted"] = [
                    a
                    for a in item["accepted"]
                    if a not in {"colorless", "colourless", "none (white)"}
                ]
            if (
                item["kind"] in {"classify_set", "classify_one"}
                and item["spec"]["axis"] == "clast_size"
            ):
                item["stem"] = (
                    item["stem"]
                    .replace(
                        "are made of sand-sized grains", "have dominant sand-sized framework grains"
                    )
                    .replace(
                        "are made of gravel-sized clasts",
                        "have dominant gravel-sized framework clasts",
                    )
                )
            if item["kind"] == "recall_photo" and item["spec"]["field"] == "clast_size":
                item["stem"] = (
                    item["stem"].split(":", 1)[0]
                    + ": Which broad grain-size group (mud, sand, or gravel) describes the dominant framework clasts?"
                )
            for key in ("stem", "rubric"):
                item[key] = (
                    item[key]
                    .replace("are oxide minerals", "belong to the oxide/hydroxide family")
                    .replace("is an oxide mineral", "is in the oxide/hydroxide family")
                )
            if item["kind"] == "application" and item["spec"]["basis"].startswith("primary_use="):
                item["stem"] += (
                    " Assume a deposit with the purity and physical quality needed for the named use."
                )
                item["rubric"] = re.sub(
                    r"; no other specimen in this station does",
                    "; this is the intended best match at this station",
                    item["rubric"],
                )
        for station in test["stations"]:
            station["hints"] = {k: v for k, v in station["hints"].items() if "grade" not in str(v)}
        test["items"].extend(supplements(test, variant))
        # The added cases can invalidate an otherwise independent recall item. Recheck
        # the finished paper, replacing any repeated answer or answer printed elsewhere.
        slugs_in_test = [sp["slug"] for st in test["stations"] for sp in st["specimens"]]
        for index, item in enumerate(list(test["items"])):
            if item["kind"] != "recall_concept":
                continue
            others = [x for x in test["items"] if x is not item]
            used_facts = {x["spec"].get("fact_id") for x in others}
            fact = next(f for f in gen.facts if f["id"] == item["spec"]["fact_id"])
            if not asm.concept_conflict(fact, others):
                continue
            for candidate in gen.facts:
                if (
                    candidate["id"] in used_facts
                    or asm.concept_conflict(candidate, others)
                    or gen._leaks(candidate["question"], slugs_in_test)
                    or gen._leaks(candidate["answer"], slugs_in_test)
                ):
                    continue
                st = SimpleNamespace(
                    **{k: stations[item["station"]][k] for k in ("number", "theme", "tier")}
                )
                st.slugs = [sp["slug"] for sp in stations[item["station"]]["specimens"]]
                replacement = gen._base(
                    st,
                    "recall_concept",
                    "recall",
                    candidate["question"],
                    [],
                    "short_answer",
                    reference_answer=candidate["answer"],
                    accepted=candidate["accepted"],
                    rubric=f"Accept equivalent wording. Basis: {candidate['source']}",
                    spec={"kind": "recall_concept", "fact_id": candidate["id"]},
                )
                replacement.update(
                    {k: item[k] for k in ("station", "section", "label", "position")}
                )
                replacement["assets"] = []
                test["items"][index] = replacement
                break
            else:
                raise ValueError("No independent in-scope recall replacement")
        test["items"].sort(key=lambda x: x["station"])
        for n, item in enumerate(test["items"], 1):
            item["position"] = n
            if item["kind"] == "data_interpretation":
                item["label"] = f"{item['station']}.D{n}"
            if item["kind"] == "recall_concept":
                item["rubric"] = (
                    f"One point for {item['reference_answer']}. Accept established synonyms and equivalent scientific wording."
                )
        test["profile"] = exam_profile.summarize(test["items"])
        rock_points = sum(i["points"] for i in test["items"] if i["station"] <= 4)
        test["profile"]["rock_point_share"] = round(
            rock_points / test["profile"]["total_points"], 4
        )
        test["level"] = "state_national"
        test["instructions"] = (
            "50 minutes; up to two students. Eight stations, approximately six minutes each, "
            "with two minutes for final checking. All figures and supplied diagnostic results are "
            "part of the questions. This State/National practice includes starred specimens. "
            "Do not perform acid or taste tests. Use the 2027 Division B permitted references. "
            "Identification is scored by points, not by item count. Equivalent scientific wording "
            "is acceptable for explanations. AI practice; not human expert certified."
        )
        test["tiebreaker_positions"] = [
            i["position"] for i in test["items"] if i["kind"] == "data_interpretation"
        ][:3]
        test["profile_violations"] = validate_test(test)
        if test["profile_violations"]:
            raise ValueError(f"{test['test_id']}: {test['profile_violations']}")
    return {
        "meta": {
            "generator_version": "rm-expanded-2027-v1",
            "key_source_path": "data/review/rm-expanded-2027/tests.json",
            "table_sha256": asm.table_sha256(),
            "original": True,
            "photo_map": photo_map,
            "sources": SOURCES,
            "format_references": [
                "Rickards 2026 B",
                "UT Invitational 2025 B",
                "UT Regional 2023 B/C",
                "Kraemer 2018 B",
            ],
            "review_status": "automated checks; no human expert certification",
            "note": "Original State/National Division B practice, not a copy of an official paper.",
        },
        "tests": tests,
    }


def validate_test(test):
    errors = []
    profile = exam_profile.summarize(test["items"])
    if not 0.30 <= profile["identification_point_share"] <= 0.50:
        errors.append("identification must be 30-50% of points")
    rock = sum(i["points"] for i in test["items"] if i["station"] <= 4) / profile["total_points"]
    if not 0.40 <= rock <= 0.60:
        errors.append("rock/mineral point balance outside 40-60%")
    if len(test["stations"]) != 8 or test["duration_minutes"] != 50:
        errors.append("wrong station count or duration")
    if not 90 <= len(test["items"]) <= 125:
        errors.append("unexpected paper length")
    if len({i["stem"] for i in test["items"]}) != len(test["items"]):
        errors.append("duplicate question stem")
    for item in test["items"]:
        if not item["reference_answer"] or not item["rubric"]:
            errors.append(f"missing key/rubric at {item['position']}")
        if item["kind"] == "identify" and not item["assets"]:
            errors.append(f"missing specimen figure at {item['position']}")
    return errors
