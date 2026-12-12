"""Original revised mock papers with evidence clusters and a distinct second specimen set.

Previous immutable specs are inputs, never rewritten. Figure data are authored illustrative
measurements, not claimed natural-sample measurements. No human timing pilot is implied.
"""

from copy import deepcopy
from fractions import Fraction
from html import escape
import base64
import hashlib
import json
from pathlib import Path

from app.services import exam_profile
from app.services.rm_paper_expansion import SPEC_PATH as PRIOR
from app.services.rm_paper_mocks import SOURCES, diagnostics
from app.services.rm_coach_mocks import STARRED
from app.services.specimen_table import ROOT, load_rows

OUT = ROOT / "data/review/rm-optimized-2026-11-29"
SPEC_PATH = OUT / "mocks.json"
MEDIA = ROOT / "app/static/media/rm-optimized-2027"
GEODATE = "https://pubs.usgs.gov/fs/2012/3067/fs2012-3067.pdf"
GYPSUM = "https://home.nps.gov/whsa/learn/gypsum.htm"
RADIO = "https://www.nrc.gov/education-regulatory-research/the-student-corner/science-101/what-is-a-geiger-counter"
FORM12 = [
    ["scoria", "syenite", "tuff", "andesite-igneous", "diorite-igneous"],
    ["oolitic-limestone", "chert-sedimentary", "rock-gypsum-sedimentary", "bauxite", "diatomite"],
    [
        "serpentinite",
        "talc-schist-soapstone",
        "gneiss-metamorphic",
        "quartzite-metamorphic",
        "mica-schist",
    ],
    ["sphalerite", "copper", "gold", "malachite", "azurite"],
    ["apophyllite", "almandine-garnet", "apatite", "tourmaline", "epidote"],
    [
        "lignite",
        "bituminous-coal",
        "anthracite",
        "pegmatite",
        "peridotite",
        "dolomite",
        "rhodochrosite",
        "magnesite",
        "siderite",
        "aragonite",
        "silver",
        "graphite",
        "goethite-limonite",
        "pyrolusite",
        "rutile",
        "zincite",
        "turquoise",
        "pyromorphite",
        "vanadinite",
        "ulexite",
        "actinolite",
        "tremolite",
        "stilbite",
        "willemite",
        "sodalite",
    ],
]
# These written observations resolve properties not observable in a photograph.
NOTES = {
    "scoria": "vesicular volcanic rock; supplied composition is mafic; dense glassy walls surround abundant gas cavities",
    "syenite": "coarse interlocking crystals; alkali feldspar dominates; quartz is absent or less than 5% of the rock",
    "tuff": "consolidated volcanic ash; most original fragments are less than 2 mm across",
    "diatomite": "very light porous rock made chiefly of microscopic siliceous diatom tests; no effervescence in the written dilute-acid report",
    "lignite": "low-rank brownish coal; visible woody material; supplied dry mineral-matter-free fixed carbon is about 40%",
    "bituminous-coal": "black, layered coal of intermediate rank; supplied dry mineral-matter-free fixed carbon is about 65%",
    "anthracite": "hard, shiny high-rank coal; supplied dry mineral-matter-free fixed carbon is about 92%",
    "apatite": "supplied formula Ca5(PO4)3F; hexagonal prismatic crystals; hardness 5; identifies the listed fluorine-dominant apatite member",
    "almandine-garnet": "red-brown dodecahedral crystals; supplied formula Fe3Al2(SiO4)3; no cleavage",
    "tourmaline": "prismatic borosilicate crystals with longitudinal striations; triangular cross sections; hardness about 7-7.5",
    "epidote": "pistachio-green calcium-aluminum-iron silicate; hardness 6-7 and one prominent cleavage",
    "dolomite": "supplied formula CaMg(CO3)2; rhombohedral cleavage; powder reacts more readily than an intact piece in a written dilute-acid test",
    "rhodochrosite": "supplied formula MnCO3; pink carbonate; rhombohedral cleavage",
    "magnesite": "supplied formula MgCO3; white carbonate; supplied hardness 3.5-4.5",
    "siderite": "supplied formula FeCO3; tan-brown carbonate; rhombohedral cleavage",
    "aragonite": "supplied CaCO3 with orthorhombic structure; slender crystals and no calcite-like rhombohedral cleavage",
    "silver": "supplied native-element composition Ag; metallic silver-gray and malleable",
    "graphite": "supplied composition C; very soft, greasy, leaves a dark mark; weakly bonded sheets",
    "goethite-limonite": "yellow-brown streak; iron oxyhydroxide/limonitic material; both official slash names are accepted",
    "pyrolusite": "supplied formula MnO2; dark manganese oxide with black streak",
    "rutile": "supplied formula TiO2; reddish-brown tetragonal/prismatic crystals",
    "zincite": "supplied formula ZnO; orange-red zinc oxide",
    "turquoise": "supplied hydrated copper-aluminum phosphate composition; opaque blue-green, hardness about 5-6",
    "pyromorphite": "supplied formula Pb5(PO4)3Cl; barrel-shaped hexagonal crystals, high heft",
    "vanadinite": "supplied formula Pb5(VO4)3Cl; red-orange hexagonal crystals, high heft",
    "ulexite": "supplied hydrated sodium-calcium borate composition; parallel white fibers transmit an image along their length",
    "actinolite": "supplied Ca2(Mg,Fe)5Si8O22(OH)2, with substantial Fe; green bladed amphibole; cleavage near 56 and 124 degrees",
    "tremolite": "supplied near-iron-free Ca2Mg5Si8O22(OH)2; pale amphibole; cleavage near 56 and 124 degrees",
    "stilbite": "supplied hydrated calcium-sodium aluminosilicate; sheaf-like/radiating zeolite crystals",
    "willemite": "supplied formula Zn2SiO4; zinc silicate, hardness about 5.5; this sample fluoresces green under the specified short-wave UV report",
    "sodalite": "supplied formula Na8(Al6Si6O24)Cl2; blue sodium aluminosilicate containing chloride, hardness 5.5-6",
}


def asset(body, title, width=1000, height=540, kind="data_figure"):
    raw = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img"><title>{escape(title)}</title>'
        '<rect width="100%" height="100%" fill="white"/><g font-family="Arial, sans-serif" font-size="20" fill="#172f2a">'
        + body
        + "</g></svg>"
    ).encode()
    sha = hashlib.sha256(raw).hexdigest()
    MEDIA.mkdir(parents=True, exist_ok=True)
    (MEDIA / (sha + ".svg")).write_bytes(raw)
    return {
        "kind": "figure",
        "figure_role": kind,
        "url": "/static/media/rm-optimized-2027/" + sha + ".svg",
        "alt": title,
        "content_type": "image/svg+xml",
        "sha256": sha,
        "width": width,
        "height": height,
        "attribution": "Original practice figure; illustrative data authored for this exam.",
    }


def text(x, y, s, size=20, extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" {extra}>{escape(str(s))}</text>'


def lineplot(title, series, xmax, ymax, xticks, yticks, xlabel, ylabel):
    def xy(x, y):
        return 115 + float(x) / xmax * 720, 430 - float(y) / ymax * 320

    b = text(40, 35, title, 25) + text(450, 510, xlabel, 22) + text(10, 75, ylabel, 20)
    for y in yticks:
        _, py = xy(0, y)
        b += f'<path d="M115 {py}H835" stroke="#d9e2df"/>' + text(58, py + 7, f"{y:g}", 18)
    for x in xticks:
        px, _ = xy(x, 0)
        b += f'<path d="M{px} 430v7" stroke="#444"/>' + text(px - 8, 466, f"{x:g}", 18)
    b += '<path d="M115 100V430H845" fill="none" stroke="#183f32" stroke-width="3"/>'
    labeled_points = set()
    for idx, (label, points) in enumerate(series.items()):
        color = ["#14648a", "#a44115", "#5d3a95"][idx]
        coords = [xy(*p) for p in points]
        b += (
            f'<polyline points="'
            + " ".join(f"{x},{y}" for x, y in coords)
            + f'" fill="none" stroke="{color}" stroke-width="4"/>'
        )
        for x, y in coords:
            b += f'<circle cx="{x}" cy="{y}" r="5" fill="{color}"/>'
        b += f'<path d="M{540 + idx * 150} 80h30" stroke="{color}" stroke-width="4"/>' + text(
            580 + idx * 150, 87, label, 20, extra=f'fill="{color}"'
        )
        for (x, y), (value_x, value_y) in zip(coords, points):
            if (value_x, value_y) not in labeled_points:
                b += text(x + 9, y - 12, f"{value_y:g}", 18, extra=f'fill="{color}"')
                labeled_points.add((value_x, value_y))
    return asset(b, title)


def bars(title, labels, groups, ymax, ylabel):
    colors = ["#257d83", "#bd692c", "#78509b"]
    n = len(labels)
    b = text(35, 35, title, 25) + text(15, 75, ylabel, 19)
    for y in [0, ymax / 4, ymax / 2, 3 * ymax / 4, ymax]:
        py = 420 - y / ymax * 300
        b += f'<path d="M115 {py}H920" stroke="#dce5e1"/>' + text(55, py + 5, f"{y:g}", 18)
    for gi, (name, values) in enumerate(groups.items()):
        for i, value in enumerate(values):
            width = min(75, 600 / n / (len(groups) + 1))
            x = 150 + i * 760 / n + gi * (width + 4)
            h = value / ymax * 300
            b += (
                f'<rect x="{x}" y="{420 - h}" width="{width}" height="{h}" fill="{colors[gi]}"/>'
                + text(x, 410 - h, f"{value:g}", 17)
            )
        b += (
            f'<rect x="{200 + gi * 240}" y="480" width="22" height="18" fill="{colors[gi]}"/>'
            + text(230 + gi * 240, 497, name, 18)
        )
    for i, label in enumerate(labels):
        b += text(150 + i * 760 / n, 452, label, 18)
    return asset(b, title)


def photo_grid(slugs, photo_map):
    b = ""
    for i, slug in enumerate(slugs):
        a = photo_map[slug]
        u = a["url"]
        raw = (
            base64.b64decode(u.split(",", 1)[1])
            if u.startswith("data:")
            else (ROOT / "app" / u.lstrip("/")).read_bytes()
        )
        mime = "image/png" if raw.startswith(b"\x89PNG") else "image/jpeg"
        x = i % 5 * 240
        y = i // 5 * 230
        b += (
            f'<rect x="{x}" y="{y}" width="240" height="230" fill="white" stroke="#ccc"/><image x="{x + 10}" y="{y + 36}" width="220" height="184" preserveAspectRatio="xMidYMid meet" href="data:{mime};base64,{base64.b64encode(raw).decode()}"/>'
            + text(x + 12, y + 28, chr(65 + i), 26)
        )
    a = asset(
        b,
        f"Specimens A-{chr(64 + len(slugs))}; use the accompanying diagnostic observations.",
        1200,
        ((len(slugs) + 4) // 5) * 230,
        "specimen_grid",
    )
    a["attribution"] = "Photograph credits by label: " + " | ".join(
        f"{chr(65 + i)}: {photo_map[slug].get('attribution', photo_map[slug].get('credit', ''))} ({photo_map[slug].get('license', '')})"
        for i, slug in enumerate(slugs)
    )
    return a


def diagram(title, which):
    b = text(30, 35, title, 25)
    if which in ["cross_east", "cross_west"]:
        b += text(40, 80, "Upright section; horizontal reference; west at left, east at right.", 20)
        b += '<rect x="100" y="150" width="760" height="240" fill="#fbefcd" stroke="#72582a" stroke-width="3"/>'
        for x in range(120, 680, 90) if which == "cross_east" else range(280, 840, 90):
            end = x + 150 if which == "cross_east" else x - 150
            b += f'<path d="M{x} 170L{end} 370" stroke="#8b6731" stroke-width="4"/>'
        b += text(80, 445, "W", 27) + text(850, 445, "E", 27)
    elif which == "graded":
        b += text(40, 90, "One upright bed; symbols show particle size, not mineral species.", 20)
        b += '<rect x="210" y="130" width="550" height="300" fill="#fff5db" stroke="#70572d" stroke-width="3"/>'
        for y, r in [(170, 2), (230, 5), (300, 10), (390, 20)]:
            for x in range(245, 730, 60):
                b += f'<circle cx="{x}" cy="{y}" r="{r}" fill="#94744e"/>'
        b += text(790, 170, "top", 22) + text(790, 405, "base", 22)
    elif which == "zones":
        b += text(
            30, 90, "Comparable pelitic rocks; first appearances mapped along the traverse.", 20
        )
        for j, name in enumerate(["chlorite", "biotite", "garnet", "staurolite"]):
            x = 90 + j * 210
            b += (
                f'<rect x="{x}" y="170" width="205" height="190" fill="{["#dceebf", "#f0dfae", "#e8bc9e", "#dfa7a0"][j]}" stroke="#777"/>'
                + text(x + 15, 265, name, 22)
            )
        b += text(100, 415, "West", 22) + text(830, 415, "East", 22)
    elif which == "cycle":
        names = ["Magma", "Igneous rock", "Loose sediment", "Sedimentary rock"]
        for j, name in enumerate(names):
            x = 35 + j * 245
            b += (
                f'<rect x="{x}" y="170" width="210" height="100" fill="#e6eee7" stroke="#20563e"/>'
                + text(x + 12, 225, name, 19)
            )
            if j < 3:
                b += (
                    f'<path d="M{x + 213} 220h27l-8 -7m8 7l-8 7" fill="none" stroke="#20563e" stroke-width="3"/>'
                    + text(x + 215, 155, chr(65 + j), 24)
                )
        b += text(
            35, 370, "Use process names for the labeled arrows; do not identify new specimens.", 20
        )
    elif which == "ripples":
        b += text(
            35, 90, "Upright bed surface; profile across repeated, nearly symmetric ripples.", 20
        )
        points = [(70, 320)]
        for x in range(70, 910, 120):
            points.extend([(x + 60, 210), (x + 120, 320)])
        b += (
            '<polyline points="'
            + " ".join(f"{x},{y}" for x, y in points)
            + '" fill="none" stroke="#8b6731" stroke-width="6"/>'
            + text(100, 410, "No geographic setting is supplied.", 21)
        )
    elif which in ["habits11", "habits12"]:
        labels = ["A", "B", "C", "D"]
        for j, label in enumerate(labels):
            b += text(110 + j * 235, 110, label, 26)
        if which == "habits11":
            for k in range(6):
                b += f'<path d="M{70 + k * 13} 350l6 -175l6 175z" fill="#8fc3bd" stroke="#27635d"/>'
            for k in range(3):
                b += f'<path d="M{310 + k * 20} 350l10 -160l10 160z" fill="#8fc3bd" stroke="#27635d"/>'
            for x, y in [(560, 290), (590, 260), (620, 290), (575, 325), (610, 325)]:
                b += f'<circle cx="{x}" cy="{y}" r="30" fill="#8fc3bd" stroke="#27635d"/>'
            b += '<path d="M820 360V170m0 45l-55 -45m55 80l60 -50m-60 80l-70 -55m70 80l70 -45" stroke="#27635d" stroke-width="8" fill="none"/>'
            b += (
                text(40, 430, "A: many slender needles", 17)
                + text(295, 460, "B: flattened broad blades", 17)
                + text(535, 430, "C: rounded aggregates", 17)
                + text(775, 460, "D: branching growth", 17)
            )
        else:
            import math

            for j in range(10):
                angle = j * math.pi / 5
                xx = 120 + 85 * math.cos(angle)
                yy = 270 + 85 * math.sin(angle)
                b += f'<path d="M120 270L{xx} {yy}" stroke="#27635d" stroke-width="5"/>'
            for k in range(7):
                b += f'<ellipse cx="355" cy="270" rx="70" ry="17" transform="rotate({k * 180 / 7} 355 270)" fill="none" stroke="#27635d" stroke-width="3"/>'
            b += (
                '<path d="M550 160h110l-30 175l-20 -120l-20 140z" fill="#8fc3bd" stroke="#27635d"/>'
            )
            for x, y in [(785, 250), (825, 205), (860, 285)]:
                b += f'<rect x="{x}" y="{y}" width="60" height="60" fill="#8fc3bd" stroke="#27635d"/>'
            b += (
                text(40, 430, "A: rays from one center", 17)
                + text(285, 460, "B: plate-like petals", 17)
                + text(530, 430, "C: hanging growth", 17)
                + text(770, 460, "D: block-shaped faces", 17)
            )
    return asset(b, title)


def replace_item(test, pos, stem, criteria, source, *, fig=None, data=None, seconds=30, tags=None):
    i = test["items"][pos - 1]
    i.update(
        stem=stem,
        reference_answer="; ".join(criteria),
        accepted=["; ".join(criteria)],
        assets=[fig] if fig else [],
        asset_slugs=[],
        category="application" if fig or data else "explain",
        kind="data_interpretation" if fig or data else "concept_explanation",
        estimated_seconds=seconds,
        tier="medium" if seconds <= 25 else "hard",
    )
    i["spec"] = {
        "source": source,
        "criteria": criteria,
        "points_per_criterion": i["points"] / len(criteria),
        "coverage_tags": tags or [],
        "data": {
            "scenario": "Original illustrative practice records",
            "verified_observations": data or {},
            "criteria": criteria,
        },
    }
    amount = f"{i['points'] / len(criteria):g}"
    i["rubric"] = (
        f"{i['points']:g} points total; {amount} points for each of {len(criteria)} independent criteria. Accept scientifically equivalent wording, conventional units and valid equivalent examples. Criteria: "
        + " | ".join(criteria)
    )
    i["presentation"] = {"section": i["section"], "tiebreaker": pos in test["tiebreaker_positions"]}
    if fig:
        i["presentation"]["context"] = (
            "Original practice figure with illustrative observations. Use the labels and units shown; give concise answers."
        )


def replace_specimens(test, photo_map):
    rows = load_rows()
    for si, slugs in enumerate(FORM12, 1):
        station = test["stations"][si - 1]
        station["specimens"] = [
            {
                "label": chr(65 + k),
                "letter": chr(65 + k),
                "slug": s,
                "name": "Fluorapatite" if s == "apatite" else rows[s]["list_name"],
                "state_national_only": s in STARRED,
            }
            for k, s in enumerate(slugs)
        ]
        fig = photo_grid(slugs, photo_map)
        obs = (
            "Diagnostic observations for this section (use together with the photographs):\n"
            + "\n".join(
                f"{chr(65 + k)} — {(NOTES[s] if s in NOTES else diagnostics(rows[s]))}."
                for k, s in enumerate(slugs)
            )
        )
        group = [i for i in test["items"] if i["station"] == si]
        id_items = [i for i in group if i["category"] == "identify"]
        for i in group:
            if i["assets"]:
                i["assets"] = [fig]
                i["presentation"]["context"] = obs
        if si == 6:
            i = id_items[0]
            aliases = {}
            for k, slug in enumerate(slugs):
                names = [rows[slug]["list_name"]] + list(rows[slug].get("accept", []))
                if slug == "apatite":
                    names = ["Fluorapatite", "Fluorine apatite"]
                if slug == "goethite-limonite":
                    names = ["Goethite", "Limonite", "Goethite/Limonite"]
                if slug in ["copper", "gold", "silver"]:
                    names += ["Native " + slug]
                aliases[chr(65 + k)] = list(dict.fromkeys(names))
            i.update(
                asset_slugs=slugs,
                reference_answer="; ".join(f"{k}: {v[0]}" for k, v in aliases.items()),
                estimated_seconds=450,
            )
            i["accepted"] = [i["reference_answer"]]
            i["rubric"] = (
                "Award 3 points independently per correct labeled official identity; accept the listed slash aliases and scientifically equivalent names. No credit carried between labels."
            )
            i["spec"] = {
                "source": SOURCES["minerals"],
                "specimens": slugs,
                "identity_aliases": aliases,
                "diagnostics": obs,
                "key_basis": "2027 official-list names; supplied diagnostic observations and licensed images",
            }
        else:
            for k, (i, slug) in enumerate(zip(id_items, slugs)):
                aliases = list(
                    dict.fromkeys([rows[slug]["list_name"]] + rows[slug].get("accept", []))
                )
                if slug == "apatite":
                    aliases = ["Fluorapatite", "Fluorine apatite"]
                if slug == "almandine-garnet":
                    aliases = [a for a in aliases if a.lower() != "garnet"]
                if slug == "serpentinite":
                    aliases = [a for a in aliases if a.lower() != "serpentine"]
                if slug == "mica-schist":
                    aliases = [a for a in aliases if a.lower() not in ["mica", "schist"]]
                if slug in ["copper", "gold", "silver"]:
                    aliases += ["Native " + slug]
                i.update(
                    reference_answer=aliases[0],
                    accepted=aliases,
                    asset_slugs=[slug],
                    estimated_seconds=15,
                )
                i["rubric"] = (
                    "3 points for the listed identity or scientifically equivalent name; reject a broad rock class. Accepted examples: "
                    + ", ".join(aliases)
                )
                i["spec"] = {
                    "source": SOURCES["rocks"]
                    if rows[slug]["kind"] == "rock"
                    else SOURCES["minerals"],
                    "specimens": [slug],
                    "diagnostics": obs,
                    "key_basis": "2027 official list and supplied diagnostics",
                }


def optimize11(t):
    ore_figure = deepcopy(t["items"][60]["assets"][0])
    replace_item(
        t,
        61,
        "Give the principal useful metal element for specimen A and for specimen C. Element names or symbols are sufficient.",
        ["A: lead (Pb)", "C: copper (Cu)"],
        SOURCES["minerals"],
        fig=ore_figure,
        data={"A": "galena", "C": "chalcopyrite"},
        seconds=20,
        tags=["ores", "mineral_uses"],
    )
    cool = {"L": [[0, 1200], [4, 1040], [10, 980]]}
    f = lineplot(
        "Cooling experiment L",
        cool,
        10,
        1300,
        [0, 2, 4, 6, 8, 10],
        [0, 200, 400, 600, 800, 1000, 1200],
        "Elapsed time (min)",
        "Temperature (degrees C)",
    )
    replace_item(
        t,
        6,
        "Use curve L. Calculate the positive mean cooling rates over 0-4 min and 4-10 min, with units. Why would one whole-experiment average conceal a change in cooling conditions?",
        [
            "40 degrees C/min over 0-4 min",
            "10 degrees C/min over 4-10 min",
            "The interval cooling rates differ; one mean hides faster early cooling and slower later cooling",
        ],
        SOURCES["igneous"],
        fig=f,
        data={"curve": cool, "rates_C_per_min": [40, 10]},
        seconds=55,
        tags=["cooling_rate", "graph_interpretation"],
    )
    replace_item(
        t,
        7,
        "Curve L is a laboratory analogue. Under otherwise comparable crystallization conditions, which interval gives more time per degree of cooling for crystals to grow? Explain why the curve alone does not determine one final grain size.",
        [
            "The 4-10 min interval cools more slowly and gives more time per degree",
            "Any one valid additional influence earns full credit: nucleation, composition or another justified feature of crystallization history can affect final grain size",
        ],
        SOURCES["igneous"],
        fig=f,
        data={"curve": cool},
        seconds=30,
        tags=["cooling_texture", "limitations"],
    )
    grain = {"A": [5, 15, 60, 20], "B": [35, 45, 18, 2]}
    f = bars(
        "Dry sediment fractions; each sample totals 100 g",
        ["Clay", "Silt", "Sand", "Gravel"],
        grain,
        80,
        "Mass (g)",
    )
    replace_item(
        t,
        23,
        "Use the sediment graph. Give the sand percentage in A and mud percentage in B. Mud means clay plus silt. Which sample is more compatible with quiet-water settling, all else equal?",
        [
            "A is 60% sand",
            "B is 80% mud",
            "B has much more fine sediment and is more compatible with quiet-water settling",
        ],
        SOURCES["sedimentary"],
        fig=f,
        data={"masses_g": grain, "total_g": 100},
        seconds=50,
        tags=["grain_size", "percentage", "depositional_energy"],
    )
    f = diagram("Particle-size pattern within one bed", "graded")
    replace_item(
        t,
        25,
        "Name the structure shown by the upward particle-size trend. Give one compatible change in flow conditions during deposition.",
        [
            "Normal graded bedding; particles fine upward",
            "A waning or decelerating flow deposited successively finer sediment",
        ],
        SOURCES["sedimentary"],
        fig=f,
        data={"upright_bed": "coarse at base, progressively finer upward"},
        seconds=25,
        tags=["sedimentary_structures"],
    )
    f = diagram("Cross-set R", "cross_east")
    replace_item(
        t,
        31,
        "Use upright cross-set R. Infer the approximate bedform migration direction, identify the feature supporting it, and state whether this alone fixes transport distance.",
        [
            "Eastward migration or eastward paleoflow",
            "The foresets dip toward the east",
            "This feature alone does not determine transport distance",
        ],
        SOURCES["sedimentary"],
        fig=f,
        data={"foreset_dip": "east", "upright": True},
        seconds=30,
        tags=["cross_bedding", "paleoflow"],
    )
    f = diagram("Regional traverse through comparable pelitic rocks", "zones")
    replace_item(
        t,
        40,
        "Using the mapped first appearances, state the direction of increasing grade, name the highest-grade index mineral shown, and explain why the rocks must have comparable bulk composition.",
        [
            "Increasing grade is toward the east",
            "Staurolite is the highest-grade index mineral shown",
            "Different bulk compositions can form different assemblages at the same conditions",
        ],
        SOURCES["metamorphic"],
        fig=f,
        data={
            "west_to_east": ["chlorite", "biotite", "garnet", "staurolite"],
            "comparable_pelitic": True,
        },
        seconds=45,
        tags=["index_minerals", "regional_metamorphism"],
    )
    f = bars(
        "Written weathering experiment: equal-size stone samples",
        ["A", "B", "C"],
        {"Mass loss": [0.4, 8.5, 0.2]},
        10,
        "Mass loss after acidic exposure (%)",
    )
    replace_item(
        t,
        48,
        "Samples A and C are quartz-rich; B is calcite-rich. Use the graph to select the sample with the lowest measured material loss and explain the mineral reaction that helps account for B losing more material.",
        [
            "C has the lowest loss, 0.2%",
            "Calcite reacts with or dissolves in acid; quartz is more resistant in this comparison",
        ],
        SOURCES["metamorphic"],
        fig=f,
        data={
            "loss_percent": [0.4, 8.5, 0.2],
            "composition": ["quartz-rich", "calcite-rich", "quartz-rich"],
        },
        seconds=30,
        tags=["rock_uses", "weathering"],
    )
    f = diagram("Rock-cycle process chain", "cycle")
    replace_item(
        t,
        50,
        "Give the processes at arrows A, B and C. For C, name the two main lithification processes acting after sediment is deposited.",
        [
            "A: cooling and crystallization or solidification",
            "B: weathering and erosion",
            "C: compaction and cementation",
        ],
        SOURCES["rocks"],
        fig=f,
        data={"chain": ["magma", "igneous rock", "loose sediment", "sedimentary rock"]},
        seconds=30,
        tags=["rock_cycle"],
    )
    mass = {"X": [[0, 0], [10, 42], [20, 84]], "Y": [[0, 0], [10, 27], [20, 54]]}
    f = lineplot(
        "Mass-volume measurements at one temperature",
        mass,
        25,
        100,
        [0, 5, 10, 15, 20, 25],
        [0, 20, 40, 60, 80, 100],
        "Volume (cubic cm)",
        "Mass (g)",
    )
    replace_item(
        t,
        57,
        "Using line X, calculate its density, its specific gravity relative to water of density 1.00 g/cubic cm, and its expected mass at 15 cubic cm. Include appropriate units.",
        [
            "Density X is 4.2 g/cubic cm",
            "Specific gravity X is 4.2, dimensionless",
            "Mass at 15 cubic cm is 63 g",
        ],
        SOURCES["minerals"],
        fig=f,
        data={"series": mass, "water_density": 1.0, "expected": [4.2, 4.2, 63]},
        seconds=50,
        tags=["density", "specific_gravity", "graph_interpretation"],
    )
    replace_item(
        t,
        68,
        "Use the mass-volume plot. Which material, X or Y, has greater heft at the same volume? Cite one pair of measured masses and state whether this also proves greater scratch hardness.",
        [
            "X has greater heft: for example 84 g versus 54 g at 20 cubic cm",
            "Density or heft does not establish scratch hardness",
        ],
        SOURCES["minerals"],
        fig=f,
        data={"series": mass},
        seconds=25,
        tags=["heft", "property_independence"],
    )
    replace_item(
        t,
        63,
        "For each formula, give the mineral family and the element combined with iron: A: FeS2; B: Fe2O3. Use two short labeled answers.",
        [
            "A is a sulfide",
            "A combines iron with sulfur",
            "B is an oxide",
            "B combines iron with oxygen",
        ],
        SOURCES["minerals"],
        seconds=25,
        tags=["chemical_formula", "sulfides", "oxides"],
    )
    replace_item(
        t,
        66,
        "A carbonate has one calcium atom, one carbon atom and three oxygen atoms per formula unit. Write its formula and name the anion group that establishes its carbonate family.",
        ["CaCO3", "Carbonate group CO3 (conventionally CO3 with 2- charge)"],
        SOURCES["minerals"],
        seconds=20,
        tags=["formula_writing", "carbonates"],
    )
    habits = diagram("Idealized growth forms; these are not fracture surfaces", "habits11")
    replace_item(
        t,
        64,
        "Name growth habits A and D in the diagram. Give the permitted habit name for each.",
        ["A: acicular or needlelike", "D: dendritic"],
        SOURCES["minerals"],
        fig=habits,
        data={"A": "acicular", "B": "bladed", "C": "botryoidal", "D": "dendritic"},
        seconds=20,
        tags=["mineral_habits"],
    )
    replace_item(
        t,
        83,
        "Name growth habits B and C in the diagram. Do not give cleavage terms.",
        ["B: bladed", "C: botryoidal"],
        SOURCES["minerals"],
        fig=habits,
        data={"A": "acicular", "B": "bladed", "C": "botryoidal", "D": "dendritic"},
        seconds=20,
        tags=["mineral_habits"],
    )
    uv = {"Signal": [[0, 0], [1, 0], [1, 80], [4, 80], [4, 0], [6, 0]]}
    f = lineplot(
        "UV experiment: lamp on from 1 s until 4 s",
        uv,
        6,
        100,
        [0, 1, 2, 3, 4, 5, 6],
        [0, 20, 40, 60, 80, 100],
        "Time (seconds)",
        "Visible emission (relative units)",
    )
    replace_item(
        t,
        77,
        "Name the mineral property illustrated by visible emission during UV illumination. Cite the timing relationship that shows the emission in this experiment depends on the lamp.",
        [
            "Fluorescence",
            "Emission rises while UV is on and falls to baseline when UV is switched off",
        ],
        SOURCES["minerals"],
        fig=f,
        data={"UV_on_seconds": [1, 4], "emission": uv},
        seconds=25,
        tags=["fluorescence", "experimental_evidence"],
    )
    counts = {"Recorded counts": [20, 120, 23]}
    f = bars(
        "Equal 1-minute counts; same instrument and geometry",
        ["Background", "Sample X", "Sample Y"],
        counts,
        160,
        "Counts per minute",
    )
    replace_item(
        t,
        81,
        "Which sample shows the clearest radioactive excess above background? Give the excess in counts per minute. Why is the 3-count difference between Y and background insufficient by itself to establish a radioactive excess?",
        [
            "X shows the clearest excess",
            "X excess is 100 counts per minute",
            "Small differences may be counting fluctuations; repeats or uncertainty are needed for Y",
        ],
        RADIO,
        fig=f,
        data={"background": 20, "X": 120, "Y": 23, "equal_intervals_seconds": 60},
        seconds=35,
        tags=["radioactivity", "background_control", "uncertainty"],
    )
    replace_item(
        t,
        84,
        "A zircon grain crystallizes in a cooling igneous rock. Its uranium-lead system then remains closed. State which event its mineral age can date and why later loss or gain of uranium/lead could make that interpretation unreliable. No age calculation is required.",
        [
            "The age can date zircon crystallization, rather than later surface exposure",
            "Uranium or lead gain/loss disturbs the closed-system isotope record",
        ],
        GEODATE,
        seconds=25,
        tags=["geochronology", "mineral_uses"],
    )
    replace_item(
        t,
        85,
        "Amber is fossilized plant resin with no ordered crystalline framework. Explain why it is not a crystalline mineral, then state the principal crystalline material found in a pearl.",
        [
            "Amber is organic fossil resin and lacks ordered crystalline structure",
            "Pearl contains crystalline calcium carbonate, commonly aragonite, with organic matrix",
        ],
        SOURCES["gems"],
        seconds=25,
        tags=["organic_gems", "mineral_definition"],
    )


def optimize12(t):
    replace_item(
        t,
        30,
        "A bedding surface preserves footprints later filled by another sediment. Classify them as body fossils or trace fossils, and state what they record.",
        [
            "Trace fossils, rather than body fossils",
            "They record organism activity at a former sediment surface",
        ],
        SOURCES["sedimentary"],
        seconds=20,
        tags=["fossil_tracks", "sedimentary_structures"],
    )
    cool = {"X": [[0, 1200], [5, 900]], "Y": [[0, 1200], [20, 900]]}
    f = lineplot(
        "Two comparable cooling experiments",
        cool,
        20,
        1300,
        [0, 5, 10, 15, 20],
        [0, 200, 400, 600, 800, 1000, 1200],
        "Elapsed time (min)",
        "Temperature (degrees C)",
    )
    replace_item(
        t,
        6,
        "Read the two cooling curves. Calculate their positive mean cooling rates with units. If other growth conditions are equal, which generally gives larger crystals, and why?",
        [
            "X cools at 60 degrees C/min",
            "Y cools at 15 degrees C/min",
            "Y cools more slowly, giving crystals more time to grow",
        ],
        SOURCES["igneous"],
        fig=f,
        data={"curves": cool, "rates": [60, 15]},
        seconds=50,
        tags=["cooling_rate", "crystallization"],
    )
    grain = {"P": [15, 15, 45, 25], "Q": [5, 5, 30, 60]}
    f = bars(
        "Each dry sediment sample totals 100 g",
        ["Clay", "Silt", "Sand", "Gravel"],
        grain,
        80,
        "Mass (g)",
    )
    replace_item(
        t,
        23,
        "Use the sediment graph. Give P sand percentage and Q gravel percentage. Which sample more strongly supports higher-energy transport, assuming the same fluid and available grain sizes? Cite its coarser fraction.",
        [
            "P contains 45% sand",
            "Q contains 60% gravel",
            "Q has the larger gravel fraction, compatible with higher-energy transport",
        ],
        SOURCES["sedimentary"],
        fig=f,
        data={"masses_g": grain, "total_g": 100},
        seconds=45,
        tags=["grain_size", "percentage", "depositional_energy"],
    )
    f = diagram("Cross-set S", "cross_west")
    replace_item(
        t,
        25,
        "The cross-set is upright. Infer the approximate bedform migration direction, and explain which observed part of the structure supports the inference.",
        [
            "Westward migration or westward paleoflow",
            "The foresets dip westward; migration is generally down the foreset dip",
        ],
        SOURCES["sedimentary"],
        fig=f,
        data={"upright": True, "foreset_dip": "west"},
        seconds=25,
        tags=["cross_bedding"],
    )
    f = bars(
        "Grain-size distributions; each sample totals 100 g",
        ["Clay", "Silt", "Sand", "Gravel"],
        {"R": [0, 5, 90, 5], "S": [25, 25, 25, 25]},
        100,
        "Mass (g)",
    )
    replace_item(
        t,
        26,
        "Compare the sorting of R and S using the graph. Explain why these grain-size data alone cannot determine whether individual grains are rounded or angular.",
        [
            "R is better sorted than S; R is concentrated in the sand class while S spans all four classes",
            "Roundness concerns grain shape, which is not supplied by the grain-size distribution",
        ],
        SOURCES["sedimentary"],
        fig=f,
        data={"masses_g": {"R": [0, 5, 90, 5], "S": [25, 25, 25, 25]}},
        seconds=30,
        tags=["sorting", "roundness", "limitations"],
    )
    f = diagram("Ripple profile T", "ripples")
    replace_item(
        t,
        31,
        "Give a water-motion interpretation compatible with the near-symmetric ripple profile. State why that profile alone cannot identify one unique geographic depositional environment.",
        [
            "Oscillatory or wave motion is compatible",
            "Similar structures can form in more than one setting; more context is needed",
        ],
        SOURCES["sedimentary"],
        fig=f,
        data={"profile": "near-symmetric", "geographic_setting": None},
        seconds=25,
        tags=["ripple_marks", "depositional_environment"],
    )
    heat = {"L": [[0, 4.8], [10, 3.6], [40, 1.6], [100, 0.4]]}
    f = lineplot(
        "Recrystallized limestone beside an intrusion",
        heat,
        100,
        6,
        [0, 20, 40, 60, 80, 100],
        [0, 1, 2, 3, 4, 5, 6],
        "Distance from contact (m)",
        "Mean grain size (mm)",
    )
    replace_item(
        t,
        40,
        "Read the contact profile. By what factor is mean grain size at 0 m larger than at 100 m? Name the dominant metamorphism and its main heat source.",
        ["The factor is 12 (4.8/0.4)", "Contact metamorphism", "Heat from the adjacent intrusion"],
        SOURCES["metamorphic"],
        fig=f,
        data={"profile": heat, "ratio": 12},
        seconds=45,
        tags=["contact_metamorphism", "graph_interpretation"],
    )
    replace_item(
        t,
        47,
        "Peridotite reacts with circulating water while remaining solid, producing hydrous minerals. Identify the substance added, name the broad chemical process, and explain why this is not crystallization from a melt.",
        [
            "Water is added",
            "Hydration or water-rock chemical reaction forms hydrous minerals",
            "The rock remains solid; no melt is required",
        ],
        SOURCES["metamorphic"],
        seconds=25,
        tags=["protoliths", "hydration", "mineral_formation"],
    )
    replace_item(
        t,
        49,
        "Quartz-rich sandstone is heated without melting. Describe the expected textural change in its quartz grains and state whether the quartz must become a different mineral species.",
        [
            "Quartz grains recrystallize into an interlocking mosaic",
            "Quartz may remain quartz; a change of mineral species is not required",
        ],
        SOURCES["metamorphic"],
        seconds=20,
        tags=["recrystallization", "mineral_identity"],
    )
    f = bars(
        "Same foliated stone, same specimen geometry",
        ["Load parallel", "Load across"],
        {"Failure load": [12, 48]},
        60,
        "Load at failure (kN)",
    )
    replace_item(
        t,
        50,
        "The graph compares loads applied parallel to and across the foliation. Which loading orientation failed at the smaller load, and what geological texture can account for the directional weakness?",
        [
            "Loading parallel to foliation failed at the smaller load (12 kN)",
            "Aligned platy minerals or foliation create directional planes of weakness",
        ],
        SOURCES["metamorphic"],
        fig=f,
        data={"parallel_kN": 12, "across_kN": 48, "geometry": "equal"},
        seconds=25,
        tags=["foliation", "rock_uses"],
    )
    mass = {"Z": [[0, 0], [5, 16], [15, 48], [25, 80]]}
    f = lineplot(
        "Mass-volume observations for homogeneous sample Z",
        mass,
        35,
        120,
        [0, 5, 10, 15, 20, 25, 30, 35],
        [0, 20, 40, 60, 80, 100, 120],
        "Volume (cubic cm)",
        "Mass (g)",
    )
    replace_item(
        t,
        57,
        "Use the plot to calculate density Z. Assuming this homogeneous material retains that density, predict mass at 35 cubic cm. State what happens to density when the amount of material doubles.",
        [
            "Density is 3.2 g/cubic cm",
            "Mass at 35 cubic cm is 112 g",
            "Density remains 3.2 g/cubic cm when the sample amount doubles",
        ],
        SOURCES["minerals"],
        fig=f,
        data={"series": mass, "density": 3.2, "extrapolated_mass_g": 112},
        seconds=50,
        tags=["density", "extrapolation", "intensive_property"],
    )
    replace_item(
        t,
        63,
        "Classify NaCl and Ca5(PO4)3F by the families used on the official list, and name the characteristic anion or anion group of each.",
        [
            "NaCl: halide",
            "NaCl: chloride (Cl-)",
            "Ca5(PO4)3F: phosphate",
            "Ca5(PO4)3F: phosphate group (PO4 with 3- charge)",
        ],
        SOURCES["minerals"],
        seconds=25,
        tags=["halides", "phosphates", "chemical_composition"],
    )
    habits = diagram("Idealized mineral growth forms", "habits12")
    replace_item(
        t,
        64,
        "Name growth forms A and B in the diagram using permitted habit names.",
        ["A: radiating", "B: rosette"],
        SOURCES["minerals"],
        fig=habits,
        data={"A": "radiating", "B": "rosette", "C": "stalactitic", "D": "cubic"},
        seconds=20,
        tags=["mineral_habits"],
    )
    replace_item(
        t,
        83,
        "Name growth forms C and D in the diagram using permitted habit names.",
        ["C: stalactitic", "D: cubic"],
        SOURCES["minerals"],
        fig=habits,
        data={"A": "radiating", "B": "rosette", "C": "stalactitic", "D": "cubic"},
        seconds=20,
        tags=["mineral_habits"],
    )
    replace_item(
        t,
        66,
        "Zircon has nominal formula ZrSiO4 but some grains incorporate trace uranium. Explain why a trace-bearing grain can be radioactive and why one radiation count rate alone does not provide its crystallization age.",
        [
            "Unstable uranium nuclei can decay and emit radiation",
            "Count rate depends on amount, composition and measurement conditions, not simply age",
            "Dating requires appropriate isotope measurements and a reliable closed-system history",
        ],
        GEODATE,
        seconds=30,
        tags=["radioactivity", "trace_elements", "measurement_limits"],
    )
    replace_item(
        t,
        68,
        "A quartz crystal in an electronic timing device converts mechanical stress into electrical polarization. Name the property and identify one useful application of a stable vibrating quartz crystal.",
        [
            "Piezoelectricity",
            "A quartz oscillator can regulate timekeeping or electronic frequency",
        ],
        SOURCES["minerals"],
        seconds=20,
        tags=["piezoelectricity", "electronics", "mineral_uses"],
    )
    f = bars(
        "One mineral, equal lamp power and exposure time",
        ["Short-wave UV", "Long-wave UV"],
        {"Visible emission": [90, 5]},
        100,
        "Relative visible emission",
    )
    replace_item(
        t,
        77,
        "The mineral fluoresces strongly in one UV test and weakly in the other. Explain why a weak result under one lamp does not establish absence of fluorescence, and name the illumination variable changed here.",
        [
            "The emission response depends on the excitation wavelength; a weak response under one lamp does not rule out fluorescence",
            "The changed variable is UV wavelength (short-wave versus long-wave)",
        ],
        SOURCES["minerals"],
        fig=f,
        data={"short_wave": 90, "long_wave": 5, "lamp_power": "equal", "exposure": "equal"},
        seconds=25,
        tags=["fluorescence", "experimental_control"],
    )
    f = asset(
        text(30, 40, "Light transmitted through three plates", 25)
        + text(90, 120, "A", 26)
        + text(410, 120, "B", 26)
        + text(735, 120, "C", 26)
        + '<rect x="50" y="150" width="250" height="180" fill="#dff0ec" stroke="#44665c"/><rect x="370" y="150" width="250" height="180" fill="#e8eee8" stroke="#44665c"/><rect x="690" y="150" width="250" height="180" fill="#39433f" stroke="#44665c"/>'
        + text(95, 250, "ROCK", 43)
        + text(70, 390, "Sharp transmitted image", 17)
        + text(390, 390, "Diffuse transmitted light", 17)
        + text(710, 390, "No transmitted light", 17)
        + '<path d="M410 230q30 -40 60 0t60 0m-120 35q30 -40 60 0t60 0" fill="none" stroke="#b4c2b9" stroke-width="18"/>',
        "Transmitted-light observations for plates A, B and C",
    )
    replace_item(
        t,
        81,
        "Use the three transmitted-light observations. Name the diaphaneity of plates A, B and C, in order.",
        ["A: transparent", "B: translucent", "C: opaque"],
        SOURCES["minerals"],
        fig=f,
        data={
            "A": "sharp image",
            "B": "diffuse light, no clear image",
            "C": "no transmitted light",
        },
        seconds=20,
        tags=["diaphaneity", "observation"],
    )
    replace_item(
        t,
        82,
        "An oxide has an aluminum-to-oxygen atom ratio of 2:3. Write the simplest chemical formula and explain what establishes its oxide family.",
        [
            "Al2O3",
            "It consists of aluminum combined with oxygen as oxide, rather than a carbonate or other complex anion group",
        ],
        SOURCES["minerals"],
        seconds=20,
        tags=["formula_writing", "oxides"],
    )
    replace_item(
        t,
        84,
        "A sandstone contains zircon grains eroded from older igneous rocks. What earlier event can an undisturbed zircon age record? Explain why it need not equal the time the sandstone was deposited. No age calculation is required.",
        [
            "The zircon age can record crystallization in its older igneous source",
            "The grain existed before erosion, transport and sandstone deposition, so deposition can be younger",
        ],
        GEODATE,
        seconds=25,
        tags=["geochronology", "mineral_uses", "rock_cycle"],
    )
    replace_item(
        t,
        85,
        "A supplier needs material for plaster casts. Choose gypsum or corundum. Explain how heating gypsum to a partially dehydrated product and then adding water permits a cast to harden.",
        [
            "Gypsum is the appropriate starting material",
            "Partial dehydration produces plaster that rehydrates and sets when water is added",
        ],
        GYPSUM,
        seconds=25,
        tags=["mineral_uses", "medicine", "manufacturing"],
    )


def generate_suite():
    suite = deepcopy(json.loads(PRIOR.read_text()))
    pm = suite["meta"]["photo_map"]
    from app.services import rm_exam_assembler as asm

    merged = json.loads(asm.PHOTO_MAP_PATH.read_text())
    for folder in ["rm-generated-stations", "rm-expanded-2027", "rm-coach-2027"]:
        merged.update(
            json.loads((ROOT / f"data/review/{folder}/tests.json").read_text())["meta"].get(
                "photo_map", {}
            )
        )
    merged.update(pm)
    suite["meta"]["photo_map"] = merged
    replace_specimens(suite["tests"][1], merged)
    for variant, test in enumerate(suite["tests"]):
        before = deepcopy(json.loads(PRIOR.read_text())["tests"][variant]["items"])
        (optimize11 if variant == 0 else optimize12)(test)
        for i in test["items"]:
            if i["category"] != "identify" and i["spec"].get("criteria"):
                i["spec"]["criterion_scoring"] = True
            if i["category"] == "identify":
                i["estimated_seconds"] = 450 if i["position"] == 86 else 15
            elif (
                i["kind"] == "data_interpretation" and not i["assets"] and not i["spec"].get("data")
            ):
                i["kind"] = "concept_explanation"
            if (
                i["position"] != 86
                and i["category"] != "identify"
                and i["estimated_seconds"] not in [20, 25, 30, 35, 45, 50, 55]
            ):
                i["estimated_seconds"] = 45 if i["points"] == 6 else 25 if i["points"] == 4 else 20
            if i["position"] in test["tiebreaker_positions"]:
                i["presentation"]["tiebreaker"] = True
        test["instructions"] = (
            "50-minute strict continuous practice for 2027 Division B, State/National level (includes starred specimens). 86 numbered questions; Q86 contains 25 labeled identifications. 375 points, including 150 identification points (40%). Up to two students; one attached-page binder, one commercial field guide, one annotated 2027 list, one Class II calculator and magnifier. No specimens, taste tests or real acid. Use photographs plus supplied observations; numerical plots and diagrams use original illustrative practice records. Give concise answers: short phrases or one sentence unless a calculation is requested; show numerical work and units. Suggested budget: 35 minutes for Q1-85, 10 minutes for Q86, 5 minutes for checking. Leaving does not pause the timer. Original machine-checked practice, not an official exam. Pacing is an author estimate and awaits a real student pilot."
        )
        first = test["items"][0]
        oldctx = first["presentation"].get("context", "")
        idx = oldctx.find("Diagnostic observations")
        first["presentation"]["context"] = (
            test["instructions"] + "\n\n" + (oldctx[idx:] if idx >= 0 else oldctx)
        )
        test["title"] = (
            f"Rocks and Minerals B 2027: Mock {11 + variant} — Evidence and Specimen Challenge"
        )
        test["profile"] = exam_profile.summarize(test["items"])
        test["profile"]["rock_point_share"] = 0.52
        test["optimization"] = {
            "prior_spec_sha256": hashlib.sha256(PRIOR.read_bytes()).hexdigest(),
            "revised_question_positions": [
                i["position"] for i, old in zip(test["items"], before) if i != old
            ],
            "new_data_figure_positions": [
                i["position"]
                for i in test["items"]
                if any(a.get("figure_role") == "data_figure" for a in i["assets"])
            ],
            "human_sme_reviewed": False,
        }
        test["timing_review"] = {
            "target_seconds": 3000,
            "student_piloted": False,
            "author_estimate_seconds": sum(i["estimated_seconds"] for i in test["items"]),
            "method": "Different budgets for graph reading, calculations, concise concepts and specimen responses; includes separate check-time reserve. Estimates are not measured student completion times.",
        }
    sets = [
        {s for i in t["items"] if i["category"] == "identify" for s in i["asset_slugs"]}
        for t in suite["tests"]
    ]
    suite["comparison"] = {
        "shared_specimen_identities": sorted(sets[0] & sets[1]),
        "shared_specimen_photo_count": len(sets[0] & sets[1]),
        "previous_shared_photo_count": 36,
        "student_piloted": False,
    }
    suite["meta"]["generator_version"] = "rm-evidence-optimization-v1"
    suite["meta"]["key_source_path"] = (
        "app/services/rm_optimized_mocks.py; reviewed original data and per-question source-cited criteria"
    )
    return suite


def validate_suite(suite):
    from app.services.scoring import is_figure_missing

    errors = []
    rows = load_rows()
    photos = []
    for t in suite["tests"]:
        if len(t["items"]) != 86 or sum(i["points"] for i in t["items"]) != 375:
            errors.append("count/points")
        if sum(i["points"] for i in t["items"] if i["category"] == "identify") != 150:
            errors.append("identification balance")
        if len([i for i in t["items"] if i["category"] == "identify"]) != 26:
            errors.append("identification grouping")
        if len(t["optimization"]["new_data_figure_positions"]) < 12:
            errors.append("not enough evidence tasks")
        if t["timing_review"]["author_estimate_seconds"] > 2700:
            errors.append("no checking reserve")
        slugs = [s for i in t["items"] if i["category"] == "identify" for s in i["asset_slugs"]]
        if len(slugs) != len(set(slugs)) or len(slugs) != 50:
            errors.append("duplicate specimen slot")
        photos.append({suite["meta"]["photo_map"][s]["sha256"] for s in slugs})
        for i in t["items"]:
            if not i["reference_answer"] or not i["rubric"] or not i["spec"].get("source"):
                errors.append("missing scoring/source")
            if is_figure_missing(i["stem"], i["assets"]):
                errors.append(f"missing figure: {t['test_id']}/{i['position']}")
            if any(s not in rows or not rows[s]["usable"] for s in i["asset_slugs"]):
                errors.append("unusable specimen")
            for a in i["assets"]:
                if (
                    hashlib.sha256((ROOT / "app" / a["url"].lstrip("/")).read_bytes()).hexdigest()
                    != a["sha256"]
                ):
                    errors.append("asset bytes")
    if len(photos[0] & photos[1]) > 10:
        errors.append("cross-form photograph overlap")
    return errors


if __name__ == "__main__":
    suite = generate_suite()
    errors = validate_suite(suite)
    if errors:
        raise ValueError(errors)
    OUT.mkdir(parents=True, exist_ok=True)
    SPEC_PATH.write_text(json.dumps(suite, indent=1, ensure_ascii=False) + "\n")
    print(
        [
            (t["test_id"], t["timing_review"], len(t["optimization"]["new_data_figure_positions"]))
            for t in suite["tests"]
        ]
    )
    print(suite["comparison"])
