"""The Rocks and Minerals B 2027 photo-lab course, assembled from the reviewed property table.

The 41 lessons already serving event 61 teach concepts in prose and show no photograph of any
specimen. This course is the missing half: one lesson per specimen family, each carrying the photos
(with credit), a comparison of the diagnostic properties, the look-alike pairs and the test that
separates them, a routine for the station, and knowledge checks.

Nothing here talks to a database or a model. Every statement about a specimen comes from a row of
`data/rocks_minerals/specimen_properties_2027.json`, and a field in a row's `uncertain` list is
never stated and never keys a checkpoint. A checkpoint that cannot be keyed without a tie or an
uncertain value is not written: the refusal goes to the build log instead.
"""
from __future__ import annotations

import hashlib
import itertools
import random
import re
from dataclasses import dataclass, field

from app.services import rm_axes as ax
from app.services.specimen_table import (
    TABLE_PATH, certain, display_name, is_rock, load_rows, photo_manifest,
)

PHOTO_URL = "/static/media/rocks-and-minerals"
# named varieties of one species (amethyst, kunzite, ...): their hardness and density are the species' own
VARIETY_NAMES = {
    "rock-crystal", "milky-quartz", "rose-quartz", "smoky-quartz", "amethyst", "citrine", "aventurine",
    "agate-chalcedony", "jasper", "tiger-s-eye", "emerald-beryl", "aquamarine-beryl", "morganite-beryl",
    "kunzite-spodumene", "hiddenite-spodumene", "peridot-olivine", "ruby-corundum", "sapphire-corundum",
    "alabaster-massive-gypsum", "satin-spar-fibrous-gypsum", "selenite-crystalline-gypsum", "fluorapatite",
}
COURSE_VERSION = "rm-photo-lab-v1"
TABLE_CITATION_TITLE = ("2027 Rocks and Minerals property table (machine-authored from standard "
                        "references and cross-checked; not yet read by a geologist)")

# --------------------------------------------------------------------------- the groups
# One lesson per family. Together they partition the 150 specimens of the 2027 National List
# (asserted in tests/test_rm_course_2027.py), so every specimen has exactly one home lesson where
# its photo is shown. Group rows of the List (e.g. "Amphibole Group") sit with their members.

UNITS = [
    {"slug": "photo-lab-metals-and-ores", "title": "Photo Lab: Metals, Ores and Oxides"},
    {"slug": "photo-lab-salts-and-carbonates", "title": "Photo Lab: Carbonates, Salts and Phosphates"},
    {"slug": "photo-lab-quartz-and-feldspar", "title": "Photo Lab: Quartz and the Feldspars"},
    {"slug": "photo-lab-silicate-families", "title": "Photo Lab: Chain, Sheet and Island Silicates"},
    {"slug": "photo-lab-gems-and-silicates", "title": "Photo Lab: Gem Varieties and Other Silicates"},
    {"slug": "photo-lab-igneous", "title": "Photo Lab: Igneous Rocks"},
    {"slug": "photo-lab-clastic-and-carbonate-rocks", "title": "Photo Lab: Clastic and Carbonate Rocks"},
    {"slug": "photo-lab-chemical-sedimentary", "title": "Photo Lab: Evaporites, Silica, Iron and Coal"},
    {"slug": "photo-lab-metamorphic", "title": "Photo Lab: Metamorphic Rocks"},
]

GROUPS = [
    {"slug": "native-elements-photo-lab", "unit": 0, "title": "Native Elements: Metals, Sulfur and Carbon",
     "kind": "mineral", "specimens": ["copper", "gold", "silver", "graphite", "diamond", "sulfur"],
     "intro": "A native element is a mineral made of a single element. Four of these six are metallic; "
              "graphite and diamond are both pure carbon yet sit at opposite ends of the Mohs scale."},
    {"slug": "sulfides-photo-lab", "unit": 0, "title": "Sulfides: The Metallic Ore Minerals",
     "kind": "mineral", "specimens": ["pyrite", "chalcopyrite", "bornite", "galena", "sphalerite", "stibnite"],
     "intro": "Sulfides combine a metal with sulfur. Most are heavy and metallic, which makes streak and "
              "color the quickest first checks."},
    {"slug": "oxides-photo-lab", "unit": 0, "title": "Iron, Manganese and Titanium Oxides",
     "kind": "mineral",
     "specimens": ["hematite", "magnetite", "goethite-limonite", "pyrolusite", "rutile", "zincite"],
     "intro": "Oxides pair a metal with oxygen. They include the main ores of iron, manganese, titanium "
              "and zinc, and streak color separates several that look alike."},
    {"slug": "carbonates-photo-lab", "unit": 1, "title": "Carbonates and Their Fizz Test",
     "kind": "mineral",
     "specimens": ["calcite", "aragonite", "dolomite", "magnesite", "siderite", "rhodochrosite",
                   "malachite", "azurite"],
     "intro": "Carbonates contain the carbonate ion. Acid reaction is the test that links them, and the "
              "written acid descriptions on a paper stand in for a bottle of HCl, which is never used."},
    {"slug": "halides-sulfates-photo-lab", "unit": 1, "title": "Halides and Sulfates: Evaporites and Vein Minerals",
     "kind": "mineral",
     "specimens": ["halite", "fluorite", "gypsum", "selenite-crystalline-gypsum", "satin-spar-fibrous-gypsum",
                   "alabaster-massive-gypsum", "barite", "celestite-celestine"],
     "intro": "Halite and gypsum form where water evaporates. Gypsum appears under three names on the "
              "List (selenite, satin spar and alabaster), so habit, not chemistry, tells them apart."},
    {"slug": "phosphates-borates-photo-lab", "unit": 1, "title": "Phosphates and the Borate Ulexite",
     "kind": "mineral",
     "specimens": ["apatite", "fluorapatite", "turquoise", "pyromorphite", "vanadinite", "ulexite"],
     "intro": "Apatite is the Mohs 5 index mineral. The other phosphates here are known by color and by "
              "habit, and ulexite is the borate on the List."},
    {"slug": "quartz-crystals-photo-lab", "unit": 2, "title": "Quartz and Its Macrocrystalline Varieties",
     "kind": "mineral",
     "specimens": ["quartz", "rock-crystal", "milky-quartz", "rose-quartz", "smoky-quartz", "amethyst", "citrine"],
     "intro": "Every specimen here is the same mineral, silicon dioxide. Color is the only thing that "
              "changes, and trace elements and radiation explain why."},
    {"slug": "quartz-microcrystalline-photo-lab", "unit": 2,
     "title": "Chalcedony, Jasper, Tiger's Eye, Aventurine and Opal",
     "kind": "mineral", "specimens": ["agate-chalcedony", "jasper", "tiger-s-eye", "aventurine", "opal"],
     "intro": "These are the quartz look-alikes that show no crystals: chalcedony and its relatives, a "
              "quartz with inclusions, and opal, which the List places alongside them."},
    {"slug": "feldspars-photo-lab", "unit": 2, "title": "The Feldspar Group: Plagioclase and Potassium Feldspar",
     "kind": "mineral",
     "specimens": ["feldspar-group", "plagioclase-feldspars", "potassium-feldspars", "albite", "labradorite",
                   "orthoclase-feldspar", "amazonite"],
     "intro": "Feldspars are the most abundant minerals in the crust. Two cleavages near 90 degrees and "
              "Mohs 6 are the group's signature."},
    {"slug": "pyroxene-amphibole-photo-lab", "unit": 3, "title": "Pyroxenes and Amphiboles: Read the Cleavage Angle",
     "kind": "mineral",
     "specimens": ["pyroxene-group", "augite", "amphibole-group", "hornblende", "actinolite", "tremolite"],
     "intro": "Dark, stubby or elongated prisms with two cleavages. The angle between the cleavage planes "
              "is the test that splits the two groups."},
    {"slug": "micas-clays-photo-lab", "unit": 3, "title": "Micas, Talc and Kaolinite: The Sheet Silicates",
     "kind": "mineral",
     "specimens": ["mica-group", "biotite", "muscovite-mica", "lepidolite", "talc", "kaolinite"],
     "intro": "Sheet silicates peel into flakes (micas) or feel soft and slippery (talc, kaolinite). Hardness "
              "and flake color are the first reads."},
    {"slug": "garnets-index-silicates-photo-lab", "unit": 3, "title": "Garnets and the Metamorphic Index Silicates",
     "kind": "mineral",
     "specimens": ["garnet", "almandine-garnet", "grossular", "kyanite", "staurolite", "topaz", "zircon",
                   "epidote", "tourmaline"],
     "intro": "Garnet, kyanite and staurolite grow in metamorphic rock, while topaz, zircon and tourmaline "
              "are hard accessory and gem minerals. Habit and color carry most of the identification."},
    {"slug": "gems-beryl-spodumene-photo-lab", "unit": 4, "title": "Beryl and Spodumene Gem Varieties",
     "kind": "mineral",
     "specimens": ["beryl", "emerald-beryl", "aquamarine-beryl", "morganite-beryl", "spodumene",
                   "kunzite-spodumene", "hiddenite-spodumene"],
     "intro": "One mineral, many names: a gem variety is named for its color, and the color comes from a "
              "trace element in an otherwise identical crystal."},
    {"slug": "gems-corundum-olivine-organic-photo-lab", "unit": 4,
     "title": "Corundum, Olivine, Pearl and Amber",
     "kind": "mineral",
     "specimens": ["corundum", "ruby-corundum", "sapphire-corundum", "olivine", "peridot-olivine", "pearl", "amber"],
     "intro": "Ruby and sapphire are corundum, peridot is olivine, and pearl and amber are not minerals "
              "at all because living things made them."},
    {"slug": "other-silicates-photo-lab", "unit": 4, "title": "Zeolites, Pectolite Look-Alikes and Copper Silicates",
     "kind": "mineral",
     "specimens": ["apophyllite", "stilbite", "prehnite", "sodalite", "wollastonite", "rhodonite", "willemite",
                   "dioptase", "chrysocolla"],
     "intro": "The remaining silicates on the List are each identified by one standout trait: a color, a "
              "habit or a luster. This lesson collects those traits."},
    {"slug": "intrusive-igneous-photo-lab", "unit": 5, "title": "Intrusive Igneous Rocks: Granite to Peridotite",
     "kind": "rock",
     "specimens": ["granite-igneous", "pegmatite", "syenite", "diorite-igneous", "gabbro-igneous", "peridotite"],
     "intro": "Magma that cools slowly underground grows crystals big enough to see. Crystal size says how "
              "slowly it cooled; the dark-to-light mix of minerals says how much silica it held."},
    {"slug": "extrusive-igneous-photo-lab", "unit": 5, "title": "Extrusive Igneous Rocks: Rhyolite, Basalt, Glass and Ash",
     "kind": "rock",
     "specimens": ["rhyolite-igneous", "andesite-igneous", "basalt-igneous", "obsidian-igneous",
                   "pumice-igneous", "scoria", "tuff", "tuff-breccia"],
     "intro": "Lava that cools at the surface is fine-grained, glassy or full of bubbles. Pumice, scoria and "
              "tuff are told apart by what they are full of, not by crystals."},
    {"slug": "clastic-sedimentary-photo-lab", "unit": 6, "title": "Clastic Sedimentary Rocks: Gravel, Sand and Mud",
     "kind": "rock",
     "specimens": ["conglomerate-sedimentary", "breccia-sedimentary", "sandstone-sedimentary", "quartz-sandstone",
                   "arkose", "greywacke", "shale-sedimentary"],
     "intro": "Clastic rocks are made of broken pieces. The size of the pieces names the rock, their "
              "roundness tells how far they traveled, and what they are made of splits the sandstones."},
    {"slug": "carbonate-rocks-photo-lab", "unit": 6, "title": "Limestone and Its Relatives",
     "kind": "rock",
     "specimens": ["limestone-sedimentary", "fossil-limestone", "coquina", "chalk", "oolitic-limestone",
                   "travertine", "dolostone"],
     "intro": "All of these are made of carbonate minerals, so acid is the first test. Differences in how "
              "the carbonate got there (shells, ooids, spring water) set the names."},
    {"slug": "evaporite-silica-iron-photo-lab", "unit": 7, "title": "Rock Salt, Rock Gypsum, Chert, Diatomite and Banded Iron",
     "kind": "rock",
     "specimens": ["rock-salt-halite", "rock-gypsum-sedimentary", "chert-sedimentary", "diatomite",
                   "banded-iron-formation"],
     "intro": "Chemical and biochemical rocks that are not carbonates: salts left by evaporation, silica "
              "from water or from microscopic shells, and iron-rich bands."},
    {"slug": "coal-bauxite-photo-lab", "unit": 7, "title": "Coal Ranks and Bauxite",
     "kind": "rock", "specimens": ["lignite", "bituminous-coal", "anthracite", "bauxite"],
     "intro": "Coal is a sedimentary rock made of plant matter. Its rank rises with burial: lignite, "
              "then bituminous, then anthracite. Bauxite is the residue of intense weathering."},
    {"slug": "foliated-metamorphic-photo-lab", "unit": 8, "title": "Foliated Metamorphic Rocks: Slate to Gneiss",
     "kind": "rock",
     "specimens": ["slate-metamorphic", "phyllite-metamorphic", "mica-schist", "garnet-schist",
                   "gneiss-metamorphic", "amphibolite", "talc-schist-soapstone"],
     "intro": "Directed pressure aligns minerals into layers. The ladder from slate to phyllite to schist to "
              "gneiss is a ladder of grade, and grain coarseness climbs with it."},
    {"slug": "non-foliated-metamorphic-photo-lab", "unit": 8, "title": "Non-Foliated Metamorphic Rocks: Marble, Quartzite, Serpentinite",
     "kind": "rock", "specimens": ["marble-metamorphic", "quartzite-metamorphic", "serpentinite"],
     "intro": "Heat without strong directed pressure, or a rock made of only one mineral, recrystallizes "
              "into an interlocking mass with no layers."},
]

# Reviewed wording. The agentic reviewer read the first drafts as a student would and rejected a hand-written line in
# six of them ("four of the six are metallic", "color is the only thing that changes", "dark pyroxenes and amphiboles"
# over a white tremolite, a "Pectolite" title with no pectolite on the List). Every sentence below is a statement a
# reader can check against the cards in the same lesson.
COPY = {
    "native-elements-photo-lab": ("Native Elements: Metals, Carbon and Sulfur",
        "A native element is a mineral made of a single element. This lesson covers the metals copper, gold and silver, "
        "the two carbon minerals graphite and diamond, and sulfur."),
    "sulfides-photo-lab": ("Sulfides: The Metallic Ore Minerals",
        "Sulfides combine one or more metals with sulfur. Many are heavy and metallic, which makes streak, color and "
        "heft the quickest first checks."),
    "oxides-photo-lab": ("Oxides and Hydroxides: Hematite, Magnetite, Goethite, Rutile and More",
        "Oxides pair a metal with oxygen, and goethite and limonite are hydrated iron oxides. Several of these are ores "
        "of iron, manganese, titanium or zinc, and streak color separates iron minerals that look alike."),
    "carbonates-photo-lab": ("Carbonates and Their Fizz Test",
        "Carbonates contain the carbonate ion, and many of them react with dilute hydrochloric acid. A paper may "
        "describe the acid reaction in writing: HCl is never used or provided at the event."),
    "halides-sulfates-photo-lab": ("Halides and Sulfates: Evaporites and Vein Minerals",
        "Halite and gypsum form where water evaporates. Gypsum appears under three names on the List (selenite, satin "
        "spar and alabaster), so habit tells them apart, not chemistry."),
    "phosphates-borates-photo-lab": ("Phosphates and the Borate Ulexite",
        "Apatite is the Mohs 5 index mineral. The other phosphates here are known by color and by habit, and ulexite "
        "is the borate on the List."),
    "quartz-crystals-photo-lab": ("Quartz and Its Macrocrystalline Varieties",
        "Every specimen here is quartz, silicon dioxide. The varieties differ in color and clarity, and trace "
        "elements and natural radiation explain much of the color."),
    "quartz-microcrystalline-photo-lab": ("Chalcedony, Jasper, Tiger's Eye, Aventurine and Opal",
        "Agate and chalcedony, jasper, tiger's eye and aventurine are forms of quartz that show no obvious crystals, "
        "and opal is related silica that is not crystalline."),
    "feldspars-photo-lab": ("The Feldspar Group: Plagioclase and Potassium Feldspar",
        "Feldspars are the most abundant minerals in the crust. Two cleavages near 90 degrees and a hardness near 6 are "
        "the group's signature."),
    "pyroxene-amphibole-photo-lab": ("Pyroxenes and Amphiboles: Read the Cleavage Angle",
        "Pyroxenes and amphiboles both show two cleavages. The angle between the cleavage planes splits the two groups: "
        "near 90 degrees for pyroxenes, near 56 and 124 degrees for amphiboles."),
    "micas-clays-photo-lab": ("Micas, Talc and Kaolinite: The Sheet Silicates",
        "Micas split into thin flexible sheets. Talc and kaolinite are sheet silicates too, and both are very soft."),
    "garnets-index-silicates-photo-lab": ("Garnets and the Metamorphic Index Silicates",
        "Garnet, kyanite and staurolite are minerals of metamorphic rock, while topaz, zircon, tourmaline and epidote "
        "are known by habit and color. Habit and color carry most of the identification."),
    "gems-beryl-spodumene-photo-lab": ("Beryl and Spodumene Gem Varieties",
        "One mineral, several names: emerald, aquamarine and morganite are varieties of beryl, and kunzite and hiddenite "
        "are varieties of spodumene. The trade name goes with the color, and the color comes from a trace element in an "
        "otherwise identical crystal."),
    "gems-corundum-olivine-organic-photo-lab": ("Corundum, Olivine, Pearl and Amber",
        "Ruby and sapphire are corundum, peridot is olivine, and pearl and amber are not minerals because living "
        "things made them."),
    "other-silicates-photo-lab": ("Distinctive Silicates: Zeolites, Prehnite, Sodalite, Dioptase and More",
        "The remaining silicates on the List are each known by one standout trait: a color, a habit or a luster. This "
        "lesson collects those traits."),
    "intrusive-igneous-photo-lab": ("Intrusive Igneous Rocks: Granite to Peridotite",
        "Magma that cools slowly underground grows crystals big enough to see. Crystal size says how slowly it cooled; "
        "the mix of light and dark minerals says how much silica it held."),
    "extrusive-igneous-photo-lab": ("Extrusive Igneous Rocks: Rhyolite, Basalt, Glass and Ash",
        "Lava that cools at the surface is fine-grained or glassy. Pumice and scoria are full of gas bubbles, and tuff is "
        "consolidated volcanic ash."),
    "clastic-sedimentary-photo-lab": ("Clastic Sedimentary Rocks: Gravel, Sand and Mud",
        "Clastic rocks are made of broken pieces. The size of the pieces names the rock, rounded or angular pieces are a "
        "clue to how they were carried, and arkose, greywacke and quartz sandstone are named varieties of sandstone."),
    "carbonate-rocks-photo-lab": ("Limestone and Its Relatives",
        "These rocks are made of carbonate minerals, so the acid test comes first. How the carbonate got there (shells, "
        "ooids, spring water) sets the names."),
    "evaporite-silica-iron-photo-lab": ("Rock Salt, Rock Gypsum, Chert, Diatomite and Banded Iron",
        "Chemical and biochemical rocks that are not limestones: salts left by evaporation, silica from water or from "
        "microscopic shells, and iron-rich bands."),
    "coal-bauxite-photo-lab": ("Coal Ranks and Bauxite",
        "Coal forms from buried plant matter, and its rank rises with burial and heat: lignite, then bituminous coal, "
        "then anthracite. Bauxite is the residue of intense weathering."),
    "foliated-metamorphic-photo-lab": ("Slate, Phyllite, Schist and Gneiss: The Metamorphic Ladder",
        "Directed pressure aligns minerals into layers. The ladder from slate to phyllite to schist to gneiss is a ladder "
        "of grade, and grain coarseness climbs with it."),
    "non-foliated-metamorphic-photo-lab": ("Marble, Quartzite and Serpentinite: Metamorphic Rocks Without Strong Layering",
        "These three metamorphic rocks show little or no layering, so foliation does not help identify them. Marble comes "
        "from limestone or dolostone, quartzite from quartz sandstone, and serpentinite from ultramafic rock."),
}
for _group in GROUPS:
    _group["title"], _group["intro"] = COPY[_group["slug"]]


# --------------------------------------------------------------------------- facts, said safely

FAMILY_LABEL = {
    "native element": "native element", "sulfide": "sulfide", "oxide": "oxide", "halide": "halide",
    "carbonate": "carbonate", "sulfate": "sulfate", "phosphate": "phosphate", "borate": "borate",
    "silicate": "silicate",
}
PURE_FAMILIES = list(FAMILY_LABEL)

# a diag line is a claim about a property; drop it when the property it talks about is uncertain
_DIAG_GUARDS = [
    (re.compile(r"streak", re.I), "streak_color"),
    (re.compile(r"mohs|hardness|scratch|fingernail|softer|harder|\bsoft\b", re.I), "mohs"),
    (re.compile(r"dens|heft|heav", re.I), "sg"),
    (re.compile(r"luster|lustre|metallic", re.I), "metallic"),
    (re.compile(r"cleavage", re.I), "cleavage_planes"),
    (re.compile(r"fracture", re.I), "cleavage_planes"),
    (re.compile(r"acid|fizz|effervesc", re.I), "acid"),
]


CONTESTED_PATH = TABLE_PATH.parent.parent / "review" / "rm-course-2027" / "contested_fields.json"


def contested() -> dict[str, dict[str, str]]:
    """Fields an independent verifier disputed while checkpoints were being gated; treated as uncertain."""
    import json
    return json.loads(CONTESTED_PATH.read_text())["fields"] if CONTESTED_PATH.exists() else {}


def ok(row: dict, field_name: str) -> bool:
    return certain(row, field_name) and field_name not in contested().get(row["slug"], {})


PROP_FIELD = {
    "acid": "acid", "hardness": "mohs", "specific_gravity": "sg", "streak": "streak_color", "cleavage": "cleavage_planes",
    "cleavage_angle": "cleavage_planes", "luster": "metallic", "magnetism": "magnetic", "foliation": "foliation",
    "texture": "grain", "composition": "silica", "grade": "foliation",
}


def distinguishing(a: dict, b: dict) -> list[dict]:
    """The reviewed separating properties of a pair, minus any that rests on a contested field of either specimen."""
    bad = contested()
    out = []
    for prop in ax.distinguishing_properties(a, b):
        field = PROP_FIELD.get(prop["key"])
        if field and (field in bad.get(a["slug"], {}) or field in bad.get(b["slug"], {})):
            continue
        out.append(prop)
    return out


def rng_for(*parts: str) -> random.Random:
    digest = hashlib.sha256("|".join(parts).encode()).hexdigest()
    return random.Random(int(digest[:16], 16))


def fmt_range(rng_) -> str:
    lo, hi = rng_
    return f"{lo:g}" if lo == hi else f"{lo:g}–{hi:g}"


def safe_diag(row: dict) -> list[str]:
    out = []
    for line in row.get("diag") or []:
        if any(pat.search(line) and not ok(row, f) for pat, f in _DIAG_GUARDS):
            continue
        # the card prints an Acid line for every certain acid result; repeating it from `diag` only adds noise,
        # except for a partial reaction ("fizzes only when powdered"), which `diag` states and Acid cannot
        if _DIAG_GUARDS[-1][0].search(line) and ok(row, "acid") and row.get("acid") in ("strong", "none"):
            continue
        out.append(line)
    return out


ACID_TEXT = {
    "strong": "fizzes vigorously in cold dilute HCl",
    "weak": "fizzes weakly in cold dilute HCl (often only when powdered)",
    "none": "no visible fizzing in cold dilute HCl",
}


def _next_step(row: dict, rows: dict | None = None) -> str | None:
    to = (row.get("axes") or {}).get("metamorphic_to") if is_rock(row) else None
    if not to:
        return None
    rows = rows or load_rows()
    return display_name(rows[to]) if to in rows else None


def stated_fields(row: dict) -> dict[str, str]:
    """field -> the exact text the cards say about it. Uncertain and contested fields are absent by construction."""
    out: dict[str, str] = {}
    if is_rock(row):
        ax_ = row.get("axes") or {}
        if ok(row, "family"):
            out["rock_class"] = row["family"]
        if row["family"] == "igneous":
            if ok(row, "setting") and ax_.get("setting"):
                out["setting"] = ax_["setting"]
            if ok(row, "silica") and ax_.get("silica"):
                out["silica"] = ax_["silica"]
            if ok(row, "grain") and ax_.get("grain"):
                out["grain"] = ax_["grain"].replace("_", " ")
        elif row["family"] == "sedimentary":
            if ok(row, "grain") and (ax_.get("origin") == "clastic") and ax_.get("grain") not in (None, "na"):
                out["grain"] = ax_["grain"]
            if "coal_rank" in ax_:
                out["coal_rank"] = str(ax_["coal_rank"])
        else:
            if ok(row, "foliation") and ax_.get("foliation"):
                out["foliation"] = ax_["foliation"].replace("_", "-")
            if ax_.get("grade"):
                out["grade"] = str(ax_["grade"])
        if row.get("composition") and ok(row, "composition"):
            out["composition"] = row["composition"]
        if ok(row, "acid"):
            out["acid"] = ACID_TEXT[row["acid"]]
        if row.get("primary_use") and ok(row, "use"):
            out["use"] = row["primary_use"]
        if row.get("ore_of"):
            out["ore_of"] = row["ore_of"]
        if _next_step(row) and ok(row, "family"):
            out["next"] = _next_step(row)
        return out
    if row.get("mohs") and ok(row, "mohs"):
        out["mohs"] = fmt_range(row["mohs"])
    if row.get("sg") and ok(row, "sg"):
        out["sg"] = fmt_range(row["sg"])
    if row.get("streak") and ok(row, "streak_color"):
        out["streak"] = row["streak"]
    if row.get("luster") and ok(row, "metallic"):
        out["luster"] = row["luster"]
    if row.get("cleavage") and ok(row, "cleavage_planes"):
        out["cleavage"] = row["cleavage"]
        if row.get("cleavage_planes") is not None:
            out["cleavage_planes"] = str(row["cleavage_planes"])
    if row.get("formula") and ok(row, "formula"):
        out["formula"] = row["formula"]
    if ok(row, "acid"):
        out["acid"] = ACID_TEXT[row["acid"]]
    if row.get("ore_of"):
        out["ore_of"] = row["ore_of"]
    if row.get("primary_use") and ok(row, "use"):
        out["use"] = row["primary_use"]
    if "magnetic" in row and row["magnetic"] and ok(row, "magnetic"):
        out["magnetic"] = "yes"
    if row["kind"] == "mineral" and ok(row, "family") and row["family"] in FAMILY_LABEL:
        out["family"] = row["family"]
    return out


def card_for(row: dict) -> dict:
    """One specimen as one comparison row: cue = the measurable values, detail = how to recognise it.

    Everything a checkpoint in the same lesson can ask about a specimen is on its card (class, hardness, density,
    streak, luster class, cleavage count, acid, ore, use, next metamorphic step), so a check never needs a fact the
    student was not shown. A field that is uncertain or contested is not on the card and is never asked.
    """
    s = stated_fields(row)
    cue_parts: list[str] = []
    detail_parts: list[str] = []
    if is_rock(row):
        if "rock_class" in s:
            cue_parts.append(f"{s['rock_class']} rock")
        for key in ("setting", "silica", "grain", "foliation"):
            if key in s:
                cue_parts.append(("grain: " if key == "grain" else "") + s[key])
        if "coal_rank" in s:
            cue_parts.append(f"coal rank {s['coal_rank']} of 3")
        if "grade" in s:
            cue_parts.append(f"grade {s['grade']} of 4")
        if row.get("texture"):
            detail_parts.append(f"Texture: {row['texture']}.")
        if "composition" in s:
            detail_parts.append(f"Made of {s['composition']}.")
        if "acid" in s:
            detail_parts.append(f"Acid: {s['acid']}.")
        if "use" in s:
            detail_parts.append(f"Used for: {s['use']}.")
        if "ore_of" in s:
            detail_parts.append(f"Mined as an ore of {s['ore_of']}.")
        if "next" in s:
            lead = "At the next higher grade it becomes" if row["family"] == "metamorphic" else "When first metamorphosed it becomes"
            detail_parts.append(f"{lead} {s['next']}.")
    else:
        if "family" in s:
            cue_parts.append(s["family"] if row["kind"] == "mineral" else "")
        if "mohs" in s:
            cue_parts.append(f"Mohs {s['mohs']}")
        else:
            cue_parts.append("hardness: references disagree")
        if "sg" in s:
            cue_parts.append(f"SG {s['sg']}")
        if "streak" in s:
            cue_parts.append(f"streak {s['streak']}")
        if "luster" in s:
            # the class in brackets only where the luster text is one plain word of that class; "metallic to earthy"
            # is both, and a bracket that picks one contradicts the text beside it
            klass = {"metallic": "metallic", "non_metallic": "non-metallic"}.get(row.get("metallic")) \
                if _clean_metallic_split(row) else None
            detail_parts.append(f"Luster: {s['luster']}" + (f" ({klass})" if klass else "") + ".")
        if "cleavage" in s:
            detail_parts.append(f"Breakage: {s['cleavage']}.")
        if "cleavage_planes" in s:
            n = s["cleavage_planes"]
            detail_parts.append("Cleavage directions: " + ("none (breaks by fracture)" if n == "0" else n) + ".")
        if "acid" in s:
            detail_parts.append(f"Acid: {s['acid']}.")
        if "magnetic" in s:
            detail_parts.append("Attracted to a magnet.")
        if "ore_of" in s and row["family"] != "native element":
            detail_parts.append(f"Ore of {s['ore_of']}.")
        elif "ore_of" in s:
            detail_parts.append(f"Mined as a source of {s['ore_of']}.")
        if "use" in s:
            detail_parts.append(f"Used for: {s['use']}.")
    for line in safe_diag(row)[:3]:
        detail_parts.append(line[0].upper() + line[1:] + ("" if line.endswith(".") else "."))
    return {
        "name": display_name(row),
        "cue": " \u00b7 ".join(p for p in cue_parts if p),
        "detail": " ".join(detail_parts),
    }


def one_tell(row: dict) -> str:
    lines = safe_diag(row)
    if lines:
        return lines[0]
    return row.get("texture") or row.get("composition") or ""


# --------------------------------------------------------------------------- photos

def _caveat(row: dict) -> str:
    reason = (row.get("exclude_reason") or "").lower()
    if not reason:
        return ""
    if "group row" in reason:
        return ("The List names the whole group; this photo shows one member, so at a station expect to "
                "be told which member.")
    if "cut stone" in reason or "jewelry" in reason:
        return "A cut stone in jewelry: a station would show a rough or tumbled piece."
    if "outcrop" in reason or "landscape" in reason or "cliff" in reason or "terraces" in reason \
            or "roof" in reason or "stone block" in reason:
        return "A field or building photo, not a hand sample: stations show a palm-sized piece, so learn the hand-sample tells below."
    if "slab" in reason:
        return "A polished slab; a station sample would be a rough piece."
    if "apatite" in reason:
        return "Looks the same as apatite to the eye; a station would give you a test result."
    return ""


def photo_record(slug: str, row: dict) -> dict:
    from app.services.rm_exam_assembler import clean_credit
    m = photo_manifest()[slug]
    credit = clean_credit(m["attribution"])
    note = _caveat(row) or one_tell(row)
    return {
        "url": m["url"], "label": display_name(row), "alt": f"{display_name(row)}, photographed specimen",
        "note": note[:240], "attribution": f"Photo: {credit}" if credit else "Photo credit on file",
        "license": m["license"], "license_url": m.get("license_url", ""), "source_url": m.get("source_url", ""),
        "slug": slug,
    }


# --------------------------------------------------------------------------- checkpoints

@dataclass
class Candidate:
    gen: str
    level: str                  # recall | application
    block: dict
    spec: dict


@dataclass
class BuildLog:
    refusals: list[str] = field(default_factory=list)

    def refuse(self, group: str, gen: str, why: str) -> None:
        self.refusals.append(f"{group} / {gen}: {why}")


def _place(correct: str, wrong: list[str], rng: random.Random) -> tuple[list[str], int]:
    items = [(correct, True)] + [(w, False) for w in wrong]
    rng.shuffle(items)
    choices = [t for t, _ in items]
    return choices, next(i for i, (_, c) in enumerate(items) if c)


def _checkpoint(gid: str, heading: str, question: str, choices: list[str], key: int, explanation: str,
                notes: dict[int, str], level: str, spec: dict) -> dict:
    return {
        "type": "checkpoint", "id": gid, "heading": heading, "question": question, "choices": choices,
        "correct_index": key, "explanation": explanation,
        "misconception_by_choice": {str(i): notes[i] for i in range(len(choices)) if i != key},
        "cognitive_level": level, "spec": spec,
    }


# unique-value generators: "Which of these <phrase>?" — exactly one choice has the value, all certain
def _mineral_values(row: dict) -> dict[str, str]:
    vals: dict[str, str] = {}
    if row["kind"] == "mineral" and row.get("streak_color") and ok(row, "streak_color"):
        vals["streak_color"] = row["streak_color"]
    if ok(row, "acid") and row.get("acid"):
        vals["acid"] = row["acid"]
    if row["kind"] == "mineral" and ok(row, "metallic") and row.get("metallic"):
        vals["metallic"] = row["metallic"]
    if row["kind"] == "mineral" and ok(row, "family") and row["family"] in FAMILY_LABEL:
        vals["family"] = row["family"]
    if row["kind"] == "mineral" and ok(row, "cleavage_planes") and row.get("cleavage_planes") is not None:
        vals["cleavage_planes"] = str(row["cleavage_planes"])
    if row["kind"] == "mineral" and ok(row, "mohs") and row.get("mohs"):
        lo, hi = row["mohs"]
        if lo >= 6:
            vals["scratches_glass"] = "yes"
        elif hi <= 5:
            vals["scratches_glass"] = "no"
    if row["kind"] == "mineral" and "magnetic" in row:
        vals["magnetic"] = "yes" if row["magnetic"] else "no"
    return vals


def _rock_values(row: dict) -> dict[str, str]:
    vals: dict[str, str] = {}
    a = row.get("axes") or {}
    if row["family"] == "igneous":
        if ok(row, "setting"):
            vals["setting"] = a["setting"]
        if ok(row, "silica"):
            vals["silica"] = a["silica"]
        if ok(row, "grain"):
            vals["igneous_grain"] = a["grain"]
    elif row["family"] == "sedimentary":
        if ok(row, "origin"):
            vals["origin"] = a["origin"]
        if a.get("origin") == "clastic" and ok(row, "grain"):
            vals["sed_grain"] = a["grain"]
    elif row["family"] == "metamorphic":
        if ok(row, "foliation"):
            vals["foliation"] = a["foliation"]
    if ok(row, "acid"):
        vals["acid"] = row["acid"]
    if ok(row, "family"):                 # anthracite is sedimentary or metamorphic depending on the scheme
        vals["rock_class"] = row["family"]
    return vals


def values_of(row: dict) -> dict[str, str]:
    return _rock_values(row) if is_rock(row) else _mineral_values(row)


UNIQUE_PHRASES = {
    ("streak_color", None): lambda v: f"leaves a {v} streak on a streak plate",
    ("acid", "strong"): lambda v: "fizzes vigorously in cold dilute hydrochloric acid",
    ("acid", "none"): lambda v: "shows no reaction in cold dilute hydrochloric acid",
    ("metallic", "metallic"): lambda v: "has a metallic luster",
    ("metallic", "non_metallic"): lambda v: "has a non-metallic luster",
    ("family", None): lambda v: f"belongs to the {v} class of minerals",
    ("cleavage_planes", None): lambda v: ("shows no cleavage (it breaks by fracture)" if v == "0" else
                                           f"shows exactly {v} cleavage direction{'s' if v != '1' else ''}"),
    ("scratches_glass", "yes"): lambda v: "can scratch glass (its hardness is at least 6)",
    ("scratches_glass", "no"): lambda v: "cannot scratch glass (its hardness is 5 or less)",
    ("magnetic", "yes"): lambda v: "is attracted to a magnet",
    ("setting", None): lambda v: f"is an {v} igneous rock" if v == "intrusive" else f"is an {v} igneous rock",
    ("silica", None): lambda v: f"is {v} in composition",
    ("igneous_grain", "glassy"): lambda v: "is glassy, with no crystals",
    ("igneous_grain", "fine"): lambda v: "is fine-grained, with crystals too small to see",
    ("igneous_grain", "coarse"): lambda v: "is coarse-grained, with crystals you can see",
    ("igneous_grain", "very_coarse"): lambda v: "has very coarse crystals, larger than 1 cm",
    ("origin", None): lambda v: f"is a {v} sedimentary rock",
    ("sed_grain", "gravel"): lambda v: "is made of gravel-sized clasts (larger than 2 mm)",
    ("sed_grain", "sand"): lambda v: "is made of sand-sized grains",
    ("sed_grain", "mud"): lambda v: "is made of mud-sized particles",
    ("foliation", "foliated"): lambda v: "is foliated",
    ("foliation", "non_foliated"): lambda v: "is non-foliated",
    ("rock_class", None): lambda v: f"is {'an' if v == 'igneous' else 'a'} {v} rock",
}

# The blind verifier found three wordings that a careful reader can argue with, so they are not asked:
#  * "no reaction in HCl" as the answer (apatite does dissolve slowly, a conglomerate may have a carbonate
#    cement): only the fizzing end of the acid axis is a question; non-fizzing specimens are distractors;
#  * 'weak' acid reactions are never an answer or a distractor;
#  * a rock's origin (coquina is bioclastic and so, in some schemes, clastic): the axis is not asked.
_BANNED_ANSWER = {("acid", "weak"), ("acid", "none")}
_BANNED_DISTRACTOR = {("acid", "weak")}
SKIPPED_AXES = {"origin"}
# Crystal-size classes overlap in what a student can see: pegmatite crystals are also "visible", and a fine
# rock and a glass both show no crystals. The verifier rejected both pairings, so an answer is only ever set
# against the classes that cannot be argued to share its description.
DISTRACTOR_VALUES = {
    ("igneous_grain", "coarse"): {"fine", "glassy"},
    ("igneous_grain", "very_coarse"): {"fine", "glassy"},
    ("igneous_grain", "fine"): {"coarse", "very_coarse"},
    ("igneous_grain", "glassy"): {"coarse", "very_coarse"},
}


def _phrase(axis: str, value: str) -> str | None:
    if (axis, value) in _BANNED_ANSWER:
        return None
    fn = UNIQUE_PHRASES.get((axis, value)) or UNIQUE_PHRASES.get((axis, None))
    return fn(value) if fn else None


def a_an(word: str) -> str:
    return "an" if word[:1].lower() in "aeiou" else "a"


def _fact_note(row: dict, axis: str) -> str:
    v = values_of(row).get(axis)
    n = display_name(row)
    table = {
        "streak_color": lambda: f"{n} leaves a {v} streak",
        "acid": lambda: f"{n}: {ACID_TEXT.get(v, '')}",
        "metallic": lambda: f"{n} has a {str(v).replace('_', '-')} luster",
        "family": lambda: f"{n} is {a_an(v)} {v}",
        "cleavage_planes": lambda: (f"{n} shows no cleavage (it breaks by fracture)" if v == "0" else
                                     f"{n} shows {'one' if v == '1' else v} cleavage direction{'s' if v != '1' else ''}"),
        "scratches_glass": lambda: f"{n} has Mohs {fmt_range(row['mohs'])}",
        "magnetic": lambda: f"{n} {'is' if v == 'yes' else 'is not'} magnetic",
        "setting": lambda: f"{n} is {v}",
        "silica": lambda: f"{n} is {v}",
        "igneous_grain": lambda: f"{n} is {str(v).replace('_', ' ')}-grained",
        "origin": lambda: f"{n} is {v}",
        "sed_grain": lambda: f"{n} is {v}-sized",
        "foliation": lambda: f"{n} is {str(v).replace('_', '-')}",
        "rock_class": lambda: f"{n} is {v}",
    }
    return table[axis]()


def _clean_metallic_split(row: dict) -> bool:
    """A luster class a student can call from the photo: plainly metallic or plainly not.

    Sub-metallic rows (rutile, hematite, ...) and rows whose luster text mixes the two are left out of the
    metallic/non-metallic question, because a careful reader can defend either answer for them.
    """
    text = (row.get("luster") or "").lower()
    if row.get("metallic") == "metallic":
        return "metallic" in text and "sub" not in text and "non" not in text and "to" not in text.split()
    if row.get("metallic") == "non_metallic":
        return "metallic" not in text and "adamantine" not in text
    return False


def gen_unique_value(group_slug: str, rows: dict, pool: list[str], cands: list[str], log: BuildLog,
                     rng: random.Random, used_axes: set) -> list[Candidate]:
    out: list[Candidate] = []
    # an answer is a group member; distractors come from the group first, then foils
    for answer in pool:
        arow = rows[answer]
        if arow["group_row"]:
            continue
        for axis, value in sorted(values_of(arow).items()):
            if axis in used_axes or axis in SKIPPED_AXES:
                continue
            if axis == "rock_class" and not is_rock(arow):
                continue
            if _phrase(axis, value) is None:
                continue
            if axis == "metallic" and not _clean_metallic_split(arow):
                continue
            allowed = DISTRACTOR_VALUES.get((axis, value))
            wrong_pool = [c for c in cands if c != answer and rows[c]["root"] != arow["root"]
                          and not rows[c]["group_row"]
                          and (allowed is None or values_of(rows[c]).get(axis) in allowed)
                          and (axis != "metallic" or _clean_metallic_split(rows[c]))
                          and axis in values_of(rows[c]) and values_of(rows[c])[axis] != value
                          and (axis, values_of(rows[c])[axis]) not in _BANNED_DISTRACTOR
                          and rows[c]["kind"] == arow["kind"]]
            if len(wrong_pool) < 3:
                continue
            # the answer must be the ONLY choice with the value: the three wrong ones all differ
            wrong = []
            seen_vals = set()
            for c in wrong_pool:
                v = values_of(rows[c])[axis]
                if axis in ("family", "streak_color", "cleavage_planes") and v in seen_vals and len(
                        {values_of(rows[x])[axis] for x in wrong_pool}) >= 3:
                    continue                      # prefer three different values for variety
                wrong.append(c)
                seen_vals.add(v)
                if len(wrong) == 3:
                    break
            if len(wrong) < 3:
                continue
            ph = _phrase(axis, value)
            gid = f"{group_slug}:unique:{axis}:{answer}"
            r2 = rng_for(gid)
            choices, key = _place(display_name(arow), [display_name(rows[w]) for w in wrong], r2)
            notes = {}
            for i, name in enumerate(choices):
                if i == key:
                    continue
                w = next(x for x in wrong if display_name(rows[x]) == name)
                notes[i] = _fact_note(rows[w], axis) + "."
            question = f"Which specimen {ph}?"
            expl = f"{_fact_note(arow, axis)}."
            blk = _checkpoint(gid, "Which one fits the test?", question, choices, key, expl, notes,
                              "application" if axis in ("scratches_glass",) else "recall",
                              {"gen": "unique_value", "axis": axis, "value": value, "answer": answer,
                               "wrong": wrong, "choices": [answer] + wrong})
            level = "application" if axis in ("scratches_glass", "acid") else "recall"
            out.append(Candidate("unique_value:" + axis, level, blk, blk["spec"]))
            used_axes.add(axis)
            break
    return out


# rankings
def _mineral_interval(row: dict, field_name: str):
    if is_rock(row) or not row.get(field_name) or not ok(row, field_name):
        return None
    return tuple(row[field_name])


# Table ranges that merely do not touch are not enough to rank on: SG 2.60-2.64 versus 2.65 is a rounding
# difference between references, and a blind reader rightly objects. Adjacent specimens must be a clear
# step apart on the measured scales (the ordinal scales are classes, so they need no margin).
MARGIN = {"hardness": 1.0, "specific_gravity": 0.2}


def _rank_ok(row: dict) -> bool:
    return not row["group_row"] and row["slug"] not in VARIETY_NAMES and row["kind"] != "organic"


def _min_gap(axis_id: str, axis, order: list[str], rows: dict) -> float:
    if axis_id not in MARGIN:
        return 1.0
    spans = [axis.interval(rows[s]) for s in order]
    return min(b[0] - a[1] for a, b in zip(spans, spans[1:]))


def _margins_ok(axis_id: str, axis, order: list[str], rows: dict) -> bool:
    gap = MARGIN.get(axis_id)
    if gap is None:
        return True
    spans = [axis.interval(rows[s]) for s in order]
    return all(b[0] - a[1] >= gap for a, b in zip(spans, spans[1:]))


def gen_rank(group_slug: str, rows: dict, pool: list[str], cands: list[str], log: BuildLog,
             rng: random.Random, used_axes: set) -> list[Candidate]:
    out: list[Candidate] = []
    axes_map = {
        "hardness": ax.RANK_AXES["hardness"], "specific_gravity": ax.RANK_AXES["specific_gravity"],
        "silica": ax.RANK_AXES["silica"], "igneous_crystal_size": ax.RANK_AXES["igneous_crystal_size"],
        "metamorphic_grade": ax.RANK_AXES["metamorphic_grade"], "coal_rank": ax.RANK_AXES["coal_rank"],
        "sediment_grain_size": ax.RANK_AXES["sediment_grain_size"],
    }
    order_words = {
        "hardness": "softest to hardest", "specific_gravity": "lowest to highest specific gravity",
        "silica": "least to most silica", "igneous_crystal_size": "finest to coarsest crystals",
        "metamorphic_grade": "lowest to highest metamorphic grade", "coal_rank": "lowest to highest coal rank",
        "sediment_grain_size": "finest to coarsest grains",
    }
    for axis_id, axis in axes_map.items():
        if f"rank:{axis_id}" in used_axes:
            continue
        able = [s for s in pool if ax.rankable(axis, rows[s]) and _rank_ok(rows[s])]
        if len(able) < 2:
            continue                       # this axis is not about this family; nothing to refuse
        extra = [s for s in cands if s not in pool and ax.rankable(axis, rows[s]) and _rank_ok(rows[s])]
        universe = able + extra
        best = None
        for size in (4, 3):
            if len(universe) < size:
                continue
            # of every valid ordering, the one with the most specimens from this lesson, then the one whose neighbours are
            # furthest apart: a rank item a careful reader could get wrong over a rounding difference is not worth asking
            for combo in itertools.combinations(universe, size):
                if sum(c in pool for c in combo) < min(2, len(pool)):
                    continue
                if len({rows[c]["root"] for c in combo}) < size:
                    continue
                res = ax.rank_ascending(axis, [rows[c] for c in combo])
                if res.ok and _margins_ok(axis_id, axis, res.order, rows):
                    score = (sum(c in pool for c in combo), _min_gap(axis_id, axis, res.order, rows))
                    if best is None or score > best[2]:
                        best = (combo, res, score)
            if best:
                break
        if not best:
            log.refuse(group_slug, f"rank:{axis_id}", "no 3 or 4 specimens rank without a tie or uncertain value")
            continue
        combo, res, _score = best
        asc = list(res.order)
        names = [display_name(rows[s]) for s in asc]
        gid = f"{group_slug}:rank:{axis_id}"
        r2 = rng_for(gid)
        correct = " < ".join(names)
        wrongs = []
        perms = list(itertools.permutations(names))
        r2.shuffle(perms)
        for p in perms:
            txt = " < ".join(p)
            if txt != correct and txt not in wrongs:
                wrongs.append(txt)
            if len(wrongs) == 3:
                break
        choices, key = _place(correct, wrongs, r2)
        stem_names = sorted(names)
        ranked = ", ".join(f"{display_name(rows[s])} ({ax.rubric_value(axis, rows[s])})" for s in asc)
        notes = {i: "That order puts at least one pair the wrong way round." for i in range(len(choices)) if i != key}
        question = (f"Put these specimens in order from {order_words[axis_id]}: {', '.join(stem_names)}. "
                    f"Read each “<” as “is lower than”.")
        why = ("None of the ranges overlap and each neighbouring pair is a clear step apart."
               if axis_id in MARGIN else "These are classes on a fixed scale, so each rock has exactly one place on it.")
        blk = _checkpoint(gid, "Rank them", question, choices, key,
                          f"Lowest to highest: {ranked}. {why}",
                          notes, "application",
                          {"gen": "rank", "axis": axis_id, "order": asc})
        out.append(Candidate("rank:" + axis_id, "application", blk, blk["spec"]))
        used_axes.add(f"rank:{axis_id}")
    return out


def _eq_certain(a: dict, b: dict, getter) -> bool:
    va, vb = getter(a), getter(b)
    return va is not None and vb is not None and va == vb


def _ax(row: dict, key: str, guard: str | None = None):
    if not is_rock(row) or not ok(row, guard or key):
        return None
    return (row.get("axes") or {}).get(key)


# label -> (applies to, result-is-the-same test) for the foils of a "which test separates" item
MINERAL_FOILS = {
    "Hardness (the scratch test)": lambda a, b: bool(_mineral_interval(a, "mohs") and _mineral_interval(b, "mohs")
                                                      and not ax._disjoint(_mineral_interval(a, "mohs"), _mineral_interval(b, "mohs"))),
    "Streak color": lambda a, b: bool(a.get("streak_color") and b.get("streak_color") and ok(a, "streak_color")
                                      and ok(b, "streak_color") and a["streak_color"] == b["streak_color"]),
    "Number of cleavage directions": lambda a, b: bool(ok(a, "cleavage_planes") and ok(b, "cleavage_planes")
                                                       and a.get("cleavage_planes") == b.get("cleavage_planes")
                                                       and a.get("cleavage_planes") is not None),
    "Luster: metallic or not": lambda a, b: bool(ok(a, "metallic") and ok(b, "metallic")
                                                 and a.get("metallic") == b.get("metallic")),
    "Specific gravity (heft)": lambda a, b: bool(_mineral_interval(a, "sg") and _mineral_interval(b, "sg")
                                                  and not ax._disjoint(_mineral_interval(a, "sg"), _mineral_interval(b, "sg"))),
    "Reaction to dilute HCl": lambda a, b: bool(ok(a, "acid") and ok(b, "acid") and a["acid"] == b["acid"]),
    "Attraction to a magnet": lambda a, b: bool("magnetic" in a and "magnetic" in b and a["magnetic"] == b["magnetic"]),
}
ROCK_FOILS = {
    "Reaction to dilute HCl": lambda a, b: bool(ok(a, "acid") and ok(b, "acid") and a["acid"] == b["acid"]),
    "Rock family (igneous, sedimentary or metamorphic)": lambda a, b: a["family"] == b["family"],
    "Foliation (aligned minerals or layers)": lambda a, b: _eq_certain(a, b, lambda r: _ax(r, "foliation")),
    "Intrusive or extrusive setting": lambda a, b: _eq_certain(a, b, lambda r: _ax(r, "setting")),
    "Silica content (felsic to ultramafic)": lambda a, b: _eq_certain(a, b, lambda r: _ax(r, "silica")),
    "Gravel, sand or mud grain size": lambda a, b: (
        a["family"] == b["family"] == "sedimentary"
        and _eq_certain(a, b, lambda r: _ax(r, "grain") if _ax(r, "origin") == "clastic" else None)),
    "Grain roundness": lambda a, b: bool((a.get("props") or {}).get("roundness")
                                         and (a.get("props") or {}).get("roundness") == (b.get("props") or {}).get("roundness")),
}
SEPARATING_LABEL = {
    "acid": "Reaction to dilute HCl", "hardness": "Hardness (the scratch test)", "streak": "Streak color",
    "cleavage": "Number of cleavage directions", "cleavage_angle": "Angle between the cleavage planes",
    "luster": "Luster: metallic or not", "specific_gravity": "Specific gravity (heft)",
    "magnetism": "Attraction to a magnet",
    "foliation": "Foliation (aligned minerals or layers)", "texture": "Crystal size (texture)",
    "composition": "Silica content (felsic to ultramafic)", "grain_size": "Gravel, sand or mud grain size",
    "roundness": "Grain roundness",
    "coal_rank": "Coal rank (carbon content)",
    "grade": "Metamorphic grade (grain coarseness)",
}


def gen_lookalike_test(group_slug: str, rows: dict, pool: list[str], log: BuildLog, used: set) -> list[Candidate]:
    out: list[Candidate] = []
    for a in pool:
        for b in rows[a]["lookalikes"]:
            if b not in rows or (a, b) in used or (b, a) in used or rows[a]["root"] == rows[b]["root"]:
                continue
            ra, rb = rows[a], rows[b]
            if is_rock(ra) != is_rock(rb):
                continue
            foil_table = ROCK_FOILS if is_rock(ra) else MINERAL_FOILS
            props = [p for p in distinguishing(ra, rb) if p["key"] in SEPARATING_LABEL]
            # a rock pair separated by hardness (e.g. rock salt vs rock gypsum) uses the monomineralic Mohs value
            if not props:
                continue
            sep_labels = {SEPARATING_LABEL[p["key"]] for p in props}
            foils = [lab for lab, fn in foil_table.items() if lab not in sep_labels and fn(ra, rb)]
            if len(foils) < 2:
                log.refuse(group_slug, f"lookalike:{a}/{b}", f"only {len(foils)} tests give the same result for both")
                continue
            primary = props[0]
            gid = f"{group_slug}:lookalike:{a}:{b}"
            r2 = rng_for(gid)
            wrong = foils[:]
            r2.shuffle(wrong)
            wrong = wrong[:3]
            choices, key = _place(SEPARATING_LABEL[primary["key"]], wrong, r2)
            notes = {}
            for i, lab in enumerate(choices):
                if i != key:
                    notes[i] = (f"{display_name(ra)} and {display_name(rb)} give the same result on "
                                f"{lab[0].lower() + lab[1:]}, so it cannot split them.")
            question = (f"{display_name(ra)} and {display_name(rb)} are easy to confuse. "
                        f"Which test separates them?")
            expl = primary["detail"] + "."
            blk = _checkpoint(gid, "Split the look-alikes", question, choices, key, expl, notes, "application",
                              {"gen": "lookalike", "a": a, "b": b, "answer_key": primary["key"],
                               "separating": sorted(p["key"] for p in props), "foils": wrong})
            out.append(Candidate("lookalike", "application", blk, blk["spec"]))
            used.add((a, b))
    return out


def gen_ore(group_slug: str, rows: dict, pool: list[str], cands: list[str], log: BuildLog,
            rng: random.Random) -> list[Candidate]:
    out: list[Candidate] = []
    for answer in pool:
        a = rows[answer]
        el = a.get("ore_of")
        if not el or is_rock(a):
            continue
        if el.lower() == display_name(a).lower() or a["family"] == "native element":
            continue                      # "Copper is an ore of copper" is circular, not a question
        # no other choice may be an ore of the same element, principal or secondary
        wrong_pool = [c for c in cands if c != answer and rows[c].get("ore_of") and rows[c]["ore_of"] != el
                      and c not in a["lookalikes"] and answer not in rows[c]["lookalikes"]
                      and el not in str(rows[c].get("also_ore_of") or "") and rows[c]["root"] != a["root"]
                      and not is_rock(rows[c])]
        if len(wrong_pool) < 3:
            continue
        if any(rows[c].get("ore_of") == el for c in wrong_pool):
            continue
        wrong = []
        seen = set()
        for c in wrong_pool:
            if rows[c]["ore_of"] in seen:
                continue
            seen.add(rows[c]["ore_of"])
            wrong.append(c)
            if len(wrong) == 3:
                break
        if len(wrong) < 3:
            continue
        gid = f"{group_slug}:ore:{el}"
        r2 = rng_for(gid)
        choices, key = _place(display_name(a), [display_name(rows[w]) for w in wrong], r2)
        notes = {}
        for i, nm in enumerate(choices):
            if i != key:
                w = next(x for x in wrong if display_name(rows[x]) == nm)
                notes[i] = f"{nm} is mined as an ore of {rows[w]['ore_of']}, not of {el}."
        blk = _checkpoint(gid, "Name the ore", f"Which of these minerals is mined as an ore of {el}?", choices, key,
                          f"{display_name(a)} is an ore of {el}.", notes, "application",
                          {"gen": "ore", "element": el, "answer": answer, "wrong": wrong})
        out.append(Candidate("ore", "application", blk, blk["spec"]))
        break
    return out


# the blind verifier found "can occur in an asbestiform form" arguable for every fibrous amphibole and
# serpentine rock, so a hazard that several choices could share is not asked
EXCLUDED_BASES = {"env_tag=asbestos"}


def gen_application(group_slug: str, rows: dict, pool: list[str], cands: list[str], log: BuildLog) -> list[Candidate]:
    """'Which one is used for / mined as / a hazard of ...': a use, ore or environmental tag only one choice has."""
    out: list[Candidate] = []
    for answer in pool:
        arow = rows[answer]
        if arow["group_row"]:
            continue
        others = [c for c in cands if c != answer and not rows[c]["group_row"] and rows[c]["root"] != arow["root"]
                  and c not in arow["lookalikes"] and answer not in rows[c]["lookalikes"]]
        for target in ax.application_candidates([arow]):
            if target["basis"] in EXCLUDED_BASES:
                continue
            if target["answer_slug"] != answer or target["kind"] == "ore" and not is_rock(arow):
                continue                  # mineral ores are asked by gen_ore, which has the ore-specific rules
            wrong = []
            for c in others:
                if any(t["answer_slug"] == c and t["fragment"] == target["fragment"]
                       for t in ax.application_candidates([rows[c]])):
                    continue
                trial = ax.application_candidates([arow] + [rows[w] for w in wrong + [c]])
                if any(t["answer_slug"] == answer and t["fragment"] == target["fragment"] for t in trial):
                    wrong.append(c)
                if len(wrong) == 3:
                    break
            if len(wrong) < 3:
                continue
            gid = f"{group_slug}:application:{target['basis']}:{answer}"
            r2 = rng_for(gid)
            choices, key = _place(display_name(arow), [display_name(rows[w]) for w in wrong], r2)
            notes = {i: f"{nm} is not the one that {target['fragment'].replace('is ', '', 1) if target['fragment'].startswith('is ') else target['fragment']}."
                     for i, nm in enumerate(choices) if i != key}
            blk = _checkpoint(gid, "Apply it", f"Which specimen {target['fragment']}?", choices, key,
                              f"{display_name(arow)} {target['fragment']}.", notes, "application",
                              {"gen": "application", "basis": target["basis"], "answer": answer, "wrong": wrong})
            out.append(Candidate("application", "application", blk, blk["spec"]))
            break
        if out:
            break
    return out


def gen_two_clue(group_slug: str, rows: dict, pool: list[str], cands: list[str], log: BuildLog,
                 rng: random.Random) -> list[Candidate]:
    """Two clues that must be combined: each clue alone fits a distractor, only the answer fits both."""
    out: list[Candidate] = []
    for answer in pool:
        arow = rows[answer]
        if arow["group_row"]:
            continue
        vals = {a: v for a, v in values_of(arow).items()
                if a not in SKIPPED_AXES and _phrase(a, v) is not None}
        axes = sorted(vals)
        found = None
        for a1, a2 in itertools.combinations(axes, 2):
            v1, v2 = vals[a1], vals[a2]
            only1, only2, neither = [], [], []
            for c in cands:
                r = rows[c]
                if c == answer or r["group_row"] or r["root"] == arow["root"] or r["kind"] != arow["kind"]:
                    continue
                cv = values_of(r)
                if a1 not in cv or a2 not in cv or ("acid", cv.get("acid")) in _BANNED_DISTRACTOR:
                    continue
                has1, has2 = cv[a1] == v1, cv[a2] == v2
                # a clue on an overlapping class (coarse vs very coarse crystals) cannot be set against its neighbour
                if (not has1 and (a1, v1) in DISTRACTOR_VALUES and cv[a1] not in DISTRACTOR_VALUES[(a1, v1)]) \
                        or (not has2 and (a2, v2) in DISTRACTOR_VALUES and cv[a2] not in DISTRACTOR_VALUES[(a2, v2)]):
                    continue
                (only1 if has1 and not has2 else only2 if has2 and not has1 else neither if not (has1 or has2) else []).append(c)
            if only1 and only2 and neither:
                found = (a1, a2, only1[0], only2[0], neither[0])
                break
        if not found:
            continue
        a1, a2, b, c2, d = found
        gid = f"{group_slug}:two-clue:{answer}"
        r2 = rng_for(gid)
        wrong = [b, c2, d]
        choices, key = _place(display_name(arow), [display_name(rows[w]) for w in wrong], r2)
        notes = {}
        for i, nm in enumerate(choices):
            if i == key:
                continue
            w = next(x for x in wrong if display_name(rows[x]) == nm)
            fits = a1 if w == b else a2
            misses = a2 if w == b else a1
            notes[i] = f"{_fact_note(rows[w], fits)}, but {_fact_note(rows[w], misses)}."
        q = f"Which specimen {_phrase(a1, vals[a1])} and also {_phrase(a2, vals[a2])}?"
        blk = _checkpoint(gid, "Combine two clues", q, choices, key,
                          f"{_fact_note(arow, a1)}, and {_fact_note(arow, a2)}.", notes, "application",
                          {"gen": "two_clue", "answer": answer, "axes": [a1, a2], "values": [vals[a1], vals[a2]],
                           "wrong": wrong})
        out.append(Candidate("two_clue", "application", blk, blk["spec"]))
        break
    return out


def gen_parent_rock(group_slug: str, rows: dict, pool: list[str], cands: list[str], log: BuildLog) -> list[Candidate]:
    """'Which rock becomes X when it is metamorphosed?', against rocks that cannot be its parent."""
    out: list[Candidate] = []
    for child in pool:
        parents = [s for s, r in rows.items() if (r.get("axes") or {}).get("metamorphic_to") == child
                   and r["family"] == "sedimentary" and ok(r, "family")]
        if not parents or not is_rock(rows[child]) or rows[child]["family"] != "metamorphic":
            continue
        answer = parents[0]
        # sedimentary look-alikes could be parents too (sandstone and arkose also make quartzite), so every
        # distractor is an igneous or a metamorphic rock
        wrong_pool = [c for c in cands if rows[c]["family"] in ("igneous", "metamorphic") and c != child
                      and rows[c]["root"] != rows[child]["root"] and not rows[c]["group_row"]
                      and ok(rows[c], "family")]
        if len(wrong_pool) < 3:
            continue
        wrong = wrong_pool[:3]
        gid = f"{group_slug}:parent:{child}"
        r2 = rng_for(gid)
        choices, key = _place(display_name(rows[answer]), [display_name(rows[w]) for w in wrong], r2)
        notes = {i: "That is an igneous or an already-metamorphic rock, not the sedimentary rock this one forms from."
                 for i in range(len(choices)) if i != key}
        blk = _checkpoint(gid, "Work backwards to the parent rock",
                          f"Which of these rocks is metamorphosed into {display_name(rows[child])}?", choices, key,
                          f"{display_name(rows[answer])} becomes {display_name(rows[child])} when it is first metamorphosed.",
                          notes, "application",
                          {"gen": "parent_rock", "child": child, "answer": answer, "wrong": wrong})
        out.append(Candidate("parent_rock", "application", blk, blk["spec"]))
    return out


def gen_metamorphic_next(group_slug: str, rows: dict, pool: list[str], cands: list[str], log: BuildLog) -> list[Candidate]:
    """'what does it first become' for a rock whose product is a rock on the List (single-valued in the table)."""
    out: list[Candidate] = []
    for s in pool:
        r = rows[s]
        to = (r.get("axes") or {}).get("metamorphic_to")
        if not to or to not in rows or not is_rock(r):
            continue
        wrong_pool = [c for c in cands if c not in (s, to) and rows[c]["family"] == "metamorphic"
                      and rows[c]["root"] != rows[to]["root"] and rows[c]["root"] != r["root"]]
        if len(wrong_pool) < 3:
            continue
        gid = f"{group_slug}:next-grade:{s}"
        r2 = rng_for(gid)
        wrong = wrong_pool[:3]
        choices, key = _place(display_name(rows[to]), [display_name(rows[w]) for w in wrong], r2)
        notes = {i: "That is not the rock this one becomes first." for i in range(len(choices)) if i != key}
        if r["family"] == "metamorphic":
            q = f"At the next higher metamorphic grade, {display_name(r)} becomes which rock on the List?"
        else:
            q = f"When {display_name(r)} is first metamorphosed, which rock on the List does it become?"
        blk = _checkpoint(gid, "Follow the rock into metamorphism", q, choices, key,
                          f"{display_name(r)} becomes {display_name(rows[to])}.", notes, "application",
                          {"gen": "next_grade", "from": s, "to": to, "wrong": wrong})
        out.append(Candidate("next_grade", "application", blk, blk["spec"]))
        break
    return out


# --------------------------------------------------------------------------- lesson assembly

def _chunks(items: list, n: int) -> list[list]:
    """Chunks of at most n, as even in size as possible (5 items with n=4 -> 3 + 2, not 4 + 1)."""
    if not items:
        return []
    parts = -(-len(items) // n)
    size, extra = divmod(len(items), parts)
    out, i = [], 0
    for k in range(parts):
        take = size + (1 if k < extra else 0)
        out.append(items[i:i + take])
        i += take
    return out


ROUTINES = {
    "mineral": [
        ("Look before you test", "Name the luster first: metallic or not. Then note color, crystal shape (habit) and whether you see flat shiny faces."),
        ("Scratch it", "In a field kit a fingernail is about 2.5, a copper coin about 3.5, an iron nail about 4.5, glass about 5.5 and a steel file about 6.5. Decide only softer than, or harder than, each tool."),
        ("Read the break", "Flat, repeating shiny faces are cleavage; count the directions and note the angle. Curved or uneven breaks are fracture."),
        ("Use the paper clues", "Acid reaction, streak color and magnetism are often printed for you. Take them as given."),
        ("Check it against the List", "Identification is limited to the 2027 National List, so choose from names that are on it and use your annotated copy."),
        ("Write the reason", "A name with one observed property beats a bare name; if you are unsure between two, write the test that would separate them."),
    ],
    "igneous": [
        ("Glass, bubbles or crystals?", "Glassy rocks show no crystals, vesicular rocks are full of bubble holes, and crystalline rocks show interlocking grains."),
        ("Size the crystals", "The crystal-size ladder runs glassy, fine, coarse, very coarse. Crystals large enough to see usually mean slow cooling underground (intrusive); crystals too small to see usually mean fast cooling at the surface (extrusive). Large crystals in a fine groundmass (porphyritic) mix the two, so judge the groundmass."),
        ("Light or dark minerals", "Silica rises from ultramafic to mafic to intermediate to felsic. As a first guess, light rocks are rich in quartz and feldspar (felsic) and dark rocks are rich in pyroxene and olivine (mafic or ultramafic)."),
        ("Use the paper clues", "A printed composition or texture is a clue meant to settle look-alikes. Use it."),
        ("Check it against the List", "Only List names count. Annotate your List copy with the single tell for each rock."),
        ("Write the reason", "State the texture, the composition and the one observation that decided it."),
    ],
    "sedimentary": [
        ("Pieces, shells or crystals?", "Look for broken pieces (clastic), visible shells or ooids, interlocking crystals, or banding."),
        ("Size and shape the pieces", "Gravel is larger than 2 mm, sand is 1/16 to 2 mm and mud is finer. Well-rounded pieces have usually been carried farther than sharp, angular ones."),
        ("Ask about acid", "A written acid result separates carbonate rocks from silica- and salt-rich ones. HCl is never used at the event."),
        ("Use the paper clues", "A printed hardness, use or composition is a clue meant to settle look-alikes. Use it."),
        ("Check it against the List", "Only List names count. Annotate your List copy with the single tell for each rock."),
        ("Write the reason", "State what it is made of, how big the pieces are and the one observation that decided it."),
    ],
    "metamorphic": [
        ("Layers or interlocking grains?", "Aligned minerals or banding mean foliation; a uniform interlocking mass means little or no foliation."),
        ("Climb the ladder", "For foliated rocks, grain coarseness rises with grade: slate, then phyllite, then schist, then gneiss."),
        ("Name the visible minerals", "Mica flakes, garnet crystals or a soapy feel point to the parent rock and the conditions."),
        ("Use the paper clues", "A printed parent rock, acid result or texture is a clue meant to settle look-alikes. Use it."),
        ("Check it against the List", "Only List names count. Annotate your List copy with the single tell for each rock."),
        ("Write the reason", "State foliated or not, the grade if foliated, and the one observation that decided it."),
    ],
}


def _routine(kind: str, group: dict, rows: dict | None = None) -> dict:
    key = "mineral"
    if kind == "rock":
        rows = rows or load_rows()
        key = rows[group["specimens"][0]]["family"]
    return {"type": "steps", "heading": "How to identify these at a station",
            "steps": [{"label": a, "detail": b} for a, b in ROUTINES[key]]}


_HOME = {sp: (g["unit"], gi) for gi, g in enumerate(GROUPS) for sp in g["specimens"]}


def _foil_rank(slug: str, group: dict) -> tuple:
    """Neighbours first: same unit, then nearby units, so a distractor is something the student has met."""
    unit, gi = _HOME[slug]
    here = _HOME[group["specimens"][0]]
    return (abs(unit - here[0]), abs(gi - here[1]), slug)


def build_group_lesson(group: dict, rows: dict, log: BuildLog) -> dict:
    slug = group["slug"]
    members = group["specimens"]
    kind = group["kind"]
    foils_all = [s for s, r in rows.items() if (is_rock(r) == (kind == "rock")) and s not in members
                 and not r["group_row"]]
    # foils: same family first, so a distractor is a plausible neighbour
    foils = sorted(foils_all, key=lambda s: _foil_rank(s, group))
    cands = members + foils
    blocks: list[dict] = []
    names = [display_name(rows[s]) for s in members]
    blocks.append({
        "type": "opening", "kicker": "Photo lab", "heading": group["title"],
        "body": f"{group['intro']} This lesson covers {len(members)} specimens from the 2027 National List: "
                f"{', '.join(names)}. You will see each one, compare the measurable properties, learn which "
                f"test separates the look-alikes, and practise the routine you will use at a station.",
    })
    # photos + comparison, in chunks of four so every photo is large enough to read
    for i, chunk in enumerate(_chunks(members, 4)):
        images = [photo_record(s, rows[s]) for s in chunk]
        blocks.append({
            "id": f"{slug}-gallery-{i + 1}", "type": "image_gallery", "kicker": "Observe before you infer",
            "heading": "Meet the specimens" if len(members) <= 4 else f"Meet the specimens ({i + 1} of {len(_chunks(members, 4))})",
            "body": "Study the color, luster, crystal shape and texture before reading the numbers. At a station "
                    "the label is missing, so say what you see first.",
            "images": images,
            "spec": {"slugs": chunk},
        })
    for i, chunk in enumerate(_chunks(members, 5)):
        cards = [card_for(rows[s]) for s in chunk]
        blocks.append({
            "id": f"{slug}-compare-{i + 1}", "type": "property_cards",
            "heading": "Diagnostic properties side by side" + (f" ({i + 1} of {len(_chunks(members, 5))})" if len(members) > 5 else ""),
            "body": "Each card is one specimen. A property that is missing means the references disagree about it, "
                    "so it is left out rather than guessed.",
            "cards": cards,
            "spec": {"slugs": chunk, "stated": {s: sorted(stated_fields(rows[s])) for s in chunk}},
        })
    # look-alike pairs
    pair_cards, pair_specs, seen = [], [], set()
    for a in members:
        for b in rows[a]["lookalikes"]:
            if b not in rows or frozenset((a, b)) in seen:
                continue
            seen.add(frozenset((a, b)))
            props = [p for p in distinguishing(rows[a], rows[b]) if p["key"] in SEPARATING_LABEL]
            if not props:
                # no measured property in the table splits them: set the two reliable tells side by side
                ta, tb = safe_diag(rows[a]), safe_diag(rows[b])
                if not ta or not tb:
                    continue
                pair_cards.append({
                    "name": f"{display_name(rows[a])} vs {display_name(rows[b])}",
                    "cue": "Compare the tells",
                    "detail": f"{display_name(rows[a])}: {ta[0]}. {display_name(rows[b])}: {tb[0]}."})
                pair_specs.append({"a": a, "b": b, "keys": [], "tells_only": True})
                continue
            top = props[0]
            more = f" Also: {props[1]['label']}." if len(props) > 1 else ""
            pair_cards.append({"name": f"{display_name(rows[a])} vs {display_name(rows[b])}",
                               "cue": f"Test: {top['label']}", "detail": top["detail"] + "." + more})
            pair_specs.append({"a": a, "b": b, "keys": [p["key"] for p in props]})
    for i, chunk in enumerate(_chunks(list(zip(pair_cards, pair_specs)), 6)):
        blocks.append({
            "id": f"{slug}-lookalikes-{i + 1}", "type": "property_cards", "heading": "Look-alike pairs and the test that separates them",
            "body": "These pairs are the ones that cost points. Where the table has a measured test that splits a pair, it is named; otherwise the two tells are set side by side.",
            "cards": [c for c, _ in chunk], "spec": {"pairs": [s for _, s in chunk]},
        })
    if not pair_cards:
        log.refuse(slug, "lookalike-block", "no look-alike pair among the members has a separating property in the table")
    blocks.append(_routine(kind, group, rows))
    # worked example on the first pair that has two or more separating properties, else one with one
    ex = None
    inside = [spc for spc in pair_specs if spc["keys"] and spc["a"] in members and spc["b"] in members]
    anywhere = [spc for spc in pair_specs if spc["keys"]]
    for spc in pair_specs:
        spc["keys"] = [k for k in spc["keys"] if k in SEPARATING_LABEL]
    for pool_ in (inside, anywhere):
        if pool_:
            ex = max(pool_, key=lambda spc: len(spc["keys"]))
            break
    if ex:
        a, b = ex["a"], ex["b"]
        props = [p for p in distinguishing(rows[a], rows[b]) if p["key"] in SEPARATING_LABEL]
        steps = [f"Start with the photo: both {display_name(rows[a])} and {display_name(rows[b])} could fit what you see."]
        for p in props[:3]:
            steps.append(f"{p['label'][0].upper() + p['label'][1:]}: {p['detail']}.")
        top = props[0]
        steps.append(f"Suppose the paper prints a test result beside the specimen. If it says the specimen "
                     f"{top['hint'][a]}, write {display_name(rows[a])}; if it says the specimen {top['hint'][b]}, "
                     f"write {display_name(rows[b])}.")
        blocks.append({"id": f"{slug}-worked", "type": "worked_example",
                       "heading": f"Worked comparison: {display_name(rows[a])} or {display_name(rows[b])}?",
                       "prompt": "A photo fits two specimens on the List. Work out which test settles it.",
                       "steps": steps, "spec": {"a": a, "b": b}})
    # checkpoints: aim for five, mixing recall and application, never repeating an axis
    rng = rng_for(slug, "checkpoints")
    used_axes: set = set()
    pool = [m for m in members]
    cps: list[Candidate] = []
    cps += gen_lookalike_test(slug, rows, pool, log, set())
    cps += gen_rank(slug, rows, pool, cands, log, rng, used_axes)
    cps += gen_unique_value(slug, rows, pool, cands, log, rng, used_axes)
    cps += gen_ore(slug, rows, pool, cands, log, rng)
    cps += gen_two_clue(slug, rows, pool, cands, log, rng)
    cps += gen_application(slug, rows, pool, cands, log)
    cps += gen_metamorphic_next(slug, rows, pool, cands, log)
    cps += gen_parent_rock(slug, rows, pool, cands, log)
    # choose: first application ones then recall, one per generator family, up to 5; keep distinct answers
    chosen: list[Candidate] = []
    seen_gen = set()
    answers = set()
    for c in sorted(cps, key=lambda c: (c.level != "application", c.gen)):
        if c.gen in seen_gen:
            continue
        key = tuple(sorted(str(v) for v in c.spec.values() if isinstance(v, str)))
        if key in answers:
            continue
        seen_gen.add(c.gen)
        answers.add(key)
        chosen.append(c)
        if len(chosen) == 5:
            break
    if len(chosen) < 4:
        # allow a second question of a family already used before giving up on the minimum
        for c in cps:
            if c in chosen:
                continue
            chosen.append(c)
            if len(chosen) >= 4:
                break
    # spread checkpoints through the lesson: after the first comparison, after look-alikes, after the routine, end
    # order by what they need the student to have seen: measured values first, look-alike tests after the
    # look-alike cards, whole-station applications last
    needs = {"rank": 0, "unique_value": 0, "ore": 1, "next_grade": 1, "application": 2, "two_clue": 2, "parent_rock": 1, "lookalike": 3}
    tail = sorted(chosen, key=lambda c: (needs.get(c.spec["gen"], 1), c.gen))
    for i, c in enumerate(tail):
        c.block["id"] = f"{slug}-check-{i + 1}"
        # Keep the visual evidence beside the prompt. The previous lesson layout put a labelled
        # gallery many screens before a text-only check, forcing students to navigate away while
        # answering. These checks ask about named comparison specimens, so the names are kept.
        shown = sorted(referenced(c.spec))
        if shown:
            check_images = [photo_record(s, rows[s]) for s in shown if s in rows]
            # Keep credits and accessible specimen names, but omit extra diagnostic prose here:
            # a note can reveal the answer or repeat a property the source table marks uncertain.
            for image in check_images:
                image["note"] = ""
            c.block["images"] = check_images
    # A check may only ask about facts the student was shown. Specimens that come from other lessons as choices get
    # their own cards here, placed before the first check.
    needed: set[str] = set()
    for c in tail:
        needed |= referenced(c.spec)
    neighbours = sorted(needed - set(members), key=lambda s: display_name(rows[s]))
    if neighbours:
        at = max(i for i, b in enumerate(blocks) if "-compare-" in str(b.get("id", ""))) + 1
        parts = _chunks(neighbours, 6)
        for k, chunk in enumerate(parts):
            blocks.insert(at + k, {
                "id": f"{slug}-neighbours-{k + 1}", "type": "property_cards",
                "heading": "Neighbours you will compare against" + (f" ({k + 1} of {len(parts)})" if len(parts) > 1 else ""),
                "body": "The checks in this lesson also set your specimens against these others from the List. Their photos "
                        "are in their own lessons; these cards give the facts the checks use.",
                "cards": [card_for(rows[x]) for x in chunk],
                "spec": {"slugs": chunk, "stated": {x: sorted(stated_fields(rows[x])) for x in chunk}},
            })
    return {"group": group, "blocks": blocks, "checkpoints": [c.block for c in tail]}


def referenced(spec: dict) -> set[str]:
    """Every specimen a checkpoint names as an answer or a choice (a look-alike pair is on its own card)."""
    g = spec["gen"]
    if g in {"unique_value", "ore", "two_clue", "application", "parent_rock"}:
        return {spec["answer"], *spec["wrong"]}
    if g == "rank":
        return set(spec["order"])
    if g == "next_grade":
        return {spec["from"], spec["to"], *spec["wrong"]}
    return set()


def interleave(blocks: list[dict], checkpoints: list[dict]) -> list[dict]:
    """Checkpoints follow the teaching they test: never before the first comparison, never ahead of the photos.

    Anchors are the comparison, look-alike, routine and worked-example blocks; checkpoints are dealt out to them
    in order and any left over go after the last one.
    """
    out = [blocks[0]]
    rest = blocks[1:]
    anchors = [i for i, b in enumerate(rest) if b["type"] in {"property_cards", "steps", "worked_example"}]
    # no check before every card it can draw on has been shown: the last comparison / neighbour block comes first
    ready = max([i for i, b in enumerate(rest) if "-compare-" in str(b.get("id", "")) or "-neighbours-" in str(b.get("id", ""))],
                default=0)
    anchors = [i for i in anchors if i >= ready]
    cps = list(checkpoints)
    # spread the checkpoints over the anchors: later anchors take the surplus
    slots: dict[int, list[dict]] = {}
    if anchors and cps:
        for k, cp in enumerate(cps):
            slots.setdefault(anchors[min(len(anchors) - 1, k * len(anchors) // len(cps))], []).append(cp)
        # never put two in a row if an anchor further on is free
    for i, b in enumerate(rest):
        out.append(b)
        out.extend(slots.get(i, []))
    if not anchors:
        out.extend(cps)
    return out


def summary_block(group: dict, rows: dict) -> dict:
    points = []
    for s in group["specimens"]:
        r = rows[s]
        tell = one_tell(r)
        if tell:
            points.append(f"{display_name(r)}: {tell}.")
    points.append("Identification at a station is limited to the 2027 National List, and a printed test result "
                  "is a clue meant to settle a look-alike pair.")
    return {"type": "summary", "heading": "What to carry to the station", "points": points,
            "next_step": "Drill these in the Speed-ID lab, where the photos carry no labels."}


def table_sha256() -> str:
    return hashlib.sha256(TABLE_PATH.read_bytes()).hexdigest()


def citations() -> list[dict]:
    return [{
        "title": TABLE_CITATION_TITLE, "publisher": "Science Olympiad platform", "url": "",
        "kind": "reviewed_property_table", "path": "data/rocks_minerals/specimen_properties_2027.json",
        "sha256": table_sha256(), "source_passage_id": None,
    }]


def build_course() -> dict:
    rows = load_rows()
    log = BuildLog()
    lessons = []
    for i, group in enumerate(GROUPS):
        built = build_group_lesson(group, rows, log)
        blocks = interleave(built["blocks"], built["checkpoints"])
        blocks.append(summary_block(group, rows))
        n = len(group["specimens"])
        lessons.append({
            "slug": f"photo-lab-{group['slug'].replace('-photo-lab', '')}",
            "title": f"Photo Lab: {group['title']}",
            "summary": f"Photos, side-by-side properties, look-alike tests and checks for {n} specimens on the "
                       f"2027 List: {', '.join(display_name(rows[s]) for s in group['specimens'])}.",
            "estimated_minutes": max(12, min(30, 8 + 2 * n)),
            "unit": group["unit"], "sequence": 410 + i * 10,
            "specimens": group["specimens"], "blocks": blocks, "citations": citations(),
        })
    return {
        "version": COURSE_VERSION, "table_sha256": table_sha256(),
        "units": [{**u, "sequence": 110 + i * 10} for i, u in enumerate(UNITS)],
        "lessons": lessons, "refusals": log.refusals,
    }
