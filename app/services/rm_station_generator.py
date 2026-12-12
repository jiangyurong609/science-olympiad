"""Station generator for ORIGINAL Rocks and Minerals B practice tests.

A station is 5 specimens (photos 1A-1E) and about 13 items in the shape of the real invitational
papers: identify each specimen -> classify on one axis -> rank -> a "what distinguishes X from Y"
explanation -> an economic or environmental application -> a property recall, plus two no-photo
facts. Every key is computed from `specimen_table` rows (the reviewed property table) by the
functions in `rm_axes`; nothing is asked of a model.

Refusals are data, not exceptions: when two specimens tie on a ranked property, when a field is
uncertain or missing, or when no property separates a pair, the item is not generated and the
reason goes to the refusal log, which the CLI reports.
"""
from __future__ import annotations

import itertools
import json
import random
import re
from dataclasses import dataclass, field
from pathlib import Path

from app.services import rm_axes as ax
from app.services.specimen_table import (
    ROOT, certain, display_name, is_rock, load_rows, names_in_text,
)

CONCEPTS_PATH = ROOT / "data" / "rocks_minerals" / "concept_facts_2027.json"
LETTERS = "ABCDEF"

POINTS = {"identify": 1.0, "classify_set": 2.0, "classify_one": 1.0, "rank": 3.0, "explain": 2.0,
          "application": 2.0, "recall_photo": 1.0, "recall_concept": 1.0}

# These photos are not independently diagnostic at competition scale. Supply a 2027-rule
# compatible clue rather than making the key depend on a student guessing from the image.
REQUIRED_ID_CLUES = {
    "diatomite": "is composed mainly of microscopic silica remains of diatoms",
    "syenite": "is a coarse-grained intrusive igneous rock with abundant pink and white grains and few transparent grains",
    "tuff": "is made of consolidated volcanic ash and other pyroclastic fragments",
    "willemite": "has the zinc-silicate formula Zn2SiO4",
}

# specific varieties: the ID stem asks for "the specific variety"
VARIETY_SLUGS = {
    "rock-crystal", "milky-quartz", "rose-quartz", "smoky-quartz", "amethyst", "citrine", "aventurine",
    "agate-chalcedony", "jasper", "tiger-s-eye", "emerald-beryl", "aquamarine-beryl", "morganite-beryl",
    "kunzite-spodumene", "hiddenite-spodumene", "peridot-olivine", "ruby-corundum", "sapphire-corundum",
    "alabaster-massive-gypsum", "satin-spar-fibrous-gypsum", "selenite-crystalline-gypsum",
}

THEMES = {
    "clastic": {
        "title": "Sand, Gravel and Mud: Clastic Rocks",
        "pool": ["conglomerate-sedimentary", "breccia-sedimentary", "sandstone-sedimentary", "quartz-sandstone",
                 "arkose", "greywacke"],
        "anchors": [["conglomerate-sedimentary", "breccia-sedimentary", "arkose", "greywacke", "quartz-sandstone"]],
        "rank": ["sediment_grain_size"],
        "classify": ["clast_size", "clast_roundness"],
    },
    "igneous": {
        "title": "Fire and Melt: Igneous Rocks",
        "pool": ["granite-igneous", "obsidian-igneous", "pumice-igneous", "pegmatite", "syenite", "diorite-igneous",
                 "andesite-igneous", "gabbro-igneous", "basalt-igneous", "scoria", "peridotite", "tuff"],
        "anchors": [["peridotite", "basalt-igneous", "andesite-igneous", "granite-igneous"],
                    ["obsidian-igneous", "basalt-igneous", "gabbro-igneous", "pegmatite"],
                    ["granite-igneous", "diorite-igneous", "gabbro-igneous", "peridotite"]],
        "rank": ["silica", "igneous_crystal_size", "explosiveness"],
        "classify": ["igneous_setting", "igneous_silica", "rock_family"],
    },
    "chem_sed": {
        "title": "Shells, Salts and Coal: Chemical and Organic Rocks",
        "pool": ["oolitic-limestone", "fossil-limestone", "coquina", "diatomite", "rock-salt-halite",
                 "rock-gypsum-sedimentary", "chert-sedimentary", "bauxite", "lignite", "bituminous-coal", "anthracite"],
        "anchors": [["lignite", "bituminous-coal", "anthracite", "coquina", "rock-salt-halite"],
                    ["lignite", "bituminous-coal", "anthracite", "diatomite", "oolitic-limestone"]],
        "rank": ["coal_rank"],
        "classify": ["sedimentary_origin", "acid_reaction", "rock_family"],
    },
    "metamorphic": {
        "title": "Squeezed and Baked: Metamorphic Rocks",
        "pool": ["phyllite-metamorphic", "mica-schist", "garnet-schist", "gneiss-metamorphic",
                 "quartzite-metamorphic", "serpentinite", "talc-schist-soapstone"],
        "anchors": [["phyllite-metamorphic", "mica-schist", "gneiss-metamorphic", "quartzite-metamorphic", "serpentinite"],
                    ["phyllite-metamorphic", "garnet-schist", "gneiss-metamorphic", "quartzite-metamorphic",
                     "talc-schist-soapstone"]],
        "rank": ["metamorphic_grade"],
        "classify": ["foliation", "rock_family", "acid_reaction"],
    },
    "metallic": {
        "title": "Heavy Metal: Native Elements and Sulfides",
        "pool": ["copper", "gold", "silver", "graphite", "sulfur", "diamond", "pyrite", "chalcopyrite", "galena",
                 "sphalerite", "stibnite", "bornite", "magnetite", "hematite"],
        "anchors": [["copper", "galena", "chalcopyrite", "graphite", "stibnite"],
                    ["silver", "galena", "pyrite", "chalcopyrite", "sphalerite"],
                    ["graphite", "galena", "sphalerite", "pyrite", "diamond"]],
        "rank": ["specific_gravity", "hardness"],
        "classify": ["luster", "mineral_family", "streak", "magnetism", "glass_scratch", "cleavage_count"],
    },
    "carbonates": {
        "title": "Fizz Test: Carbonates and Their Look-Alikes",
        "pool": ["calcite", "dolomite", "aragonite", "magnesite", "siderite", "rhodochrosite", "malachite", "azurite",
                 "gypsum", "fluorite", "barite", "sodalite"],
        "anchors": [["calcite", "aragonite", "malachite", "gypsum", "fluorite"]],
        "rank": ["hardness", "specific_gravity"],
        "classify": ["acid_reaction", "mineral_family", "glass_scratch", "streak", "cleavage_count"],
    },
    "mohs": {
        "title": "Scratch and Rank: The Hardness Ladder",
        "pool": ["talc", "gypsum", "calcite", "fluorite", "apatite", "orthoclase-feldspar", "quartz", "topaz",
                 "corundum", "diamond", "halite", "kyanite"],
        "anchors": [["talc", "calcite", "apatite", "quartz", "corundum"],
                    ["gypsum", "fluorite", "orthoclase-feldspar", "topaz", "diamond"]],
        "rank": ["hardness"],
        "classify": ["glass_scratch", "mineral_family", "luster", "acid_reaction", "harder_than_quartz"],
    },
    "salts": {
        "title": "Left by Evaporation and Veins: Halides, Sulfates, Phosphates and Borates",
        "pool": ["halite", "gypsum", "selenite-crystalline-gypsum", "satin-spar-fibrous-gypsum", "barite",
                 "celestite-celestine", "fluorite", "ulexite", "apatite", "turquoise", "pyromorphite", "vanadinite",
                 "alabaster-massive-gypsum"],
        "anchors": [["halite", "gypsum", "barite", "fluorite", "apatite"],
                    ["ulexite", "celestite-celestine", "halite", "turquoise", "pyromorphite"]],
        "rank": ["hardness", "specific_gravity"],
        "classify": ["mineral_family", "glass_scratch", "luster", "acid_reaction", "cleavage_count"],
    },
    "silicates_framework": {
        "title": "Silica and Feldspar: Look-Alike Silicates",
        "pool": ["quartz", "albite", "labradorite", "amazonite", "orthoclase-feldspar", "topaz", "beryl", "tourmaline",
                 "zircon", "staurolite", "almandine-garnet", "olivine", "epidote", "grossular", "sodalite"],
        "anchors": [["quartz", "orthoclase-feldspar", "albite", "topaz", "zircon"],
                    ["quartz", "labradorite", "tourmaline", "almandine-garnet", "olivine"]],
        "rank": ["specific_gravity", "hardness"],
        "classify": ["mineral_family", "glass_scratch", "streak", "luster", "harder_than_quartz", "cleavage_count"],
    },
    "silicates_sheet_chain": {
        "title": "Flakes and Fibers: Micas, Amphiboles, Pyroxenes and Zeolites",
        "pool": ["biotite", "muscovite-mica", "lepidolite", "talc", "kaolinite", "hornblende", "actinolite", "tremolite",
                 "augite", "wollastonite", "spodumene", "apophyllite", "stilbite", "prehnite", "rhodonite", "willemite"],
        "anchors": [["biotite", "talc", "hornblende", "augite", "wollastonite"],
                    ["muscovite-mica", "kaolinite", "actinolite", "spodumene", "stilbite"]],
        "rank": ["hardness", "specific_gravity"],
        "classify": ["mineral_family", "glass_scratch", "streak", "luster", "harder_than_quartz", "cleavage_count"],
    },
    "gems": {
        "title": "Show Me the Sparkle: Gems and Organic Gems",
        "pool": ["amethyst", "citrine", "rose-quartz", "emerald-beryl", "aquamarine-beryl", "morganite-beryl",
                 "ruby-corundum", "kunzite-spodumene", "peridot-olivine", "hiddenite-spodumene", "topaz", "zircon",
                 "pearl", "amber", "diamond", "turquoise", "opal", "tiger-s-eye", "aventurine", "jasper"],
        "anchors": [["ruby-corundum", "emerald-beryl", "amethyst", "turquoise", "amber"],
                    ["diamond", "topaz", "kunzite-spodumene", "opal", "pearl"]],
        "rank": ["hardness", "specific_gravity"],
        "classify": ["mineral_family", "glass_scratch", "acid_reaction", "harder_than_quartz", "cleavage_count"],
    },
    "oxides_ores": {
        "title": "Metals in Waiting: Oxides, Hydroxides and Ore Minerals",
        "pool": ["hematite", "magnetite", "goethite-limonite", "pyrolusite", "rutile", "zincite", "corundum",
                 "malachite", "azurite", "chrysocolla", "spodumene", "lepidolite", "willemite", "stibnite", "sphalerite",
                 "bauxite"],
        "anchors": [["hematite", "magnetite", "rutile", "zincite", "malachite"],
                    ["hematite", "chrysocolla", "azurite", "spodumene", "sphalerite"]],
        "rank": ["specific_gravity", "hardness"],
        "classify": ["mineral_family", "magnetism", "streak", "luster", "cleavage_count"],
    },
}


# --------------------------------------------------------------------------- small helpers

def _prop_family(key: str) -> str:
    return {"cleavage_angle": "cleavage"}.get(key, key)


def hp_key_for(st, a: str, b: str) -> str:
    """Key of the property printed as the test result on the ID items of the pair (a, b)."""
    return st.hint_key[a][0]


def ref_name(row: dict) -> str:
    """The name written in the key for an identification item."""
    base = re.sub(r"\s*\(.*?\)", "", row["list_name"]).strip()
    base = base.split("/")[0].strip()
    base = base.replace(" Group", "")
    return base


def _forms(labels: list[str], letters: list[str], sep_words=(", ", ",", " and ")) -> list[str]:
    out = []
    for seq in (labels, letters):
        for sep in sep_words:
            out.append(sep.join(seq))
        out.append(" ".join(seq))
        out.append("".join(seq) if seq is letters else "")
    return [o for o in out if o]


def set_variants(labels: list[str], letters: list[str]) -> list[str]:
    """Every accepted way of writing an unordered set of specimens (all orders, <= 24)."""
    out: set[str] = set()
    for perm_l, perm_x in zip(itertools.permutations(labels), itertools.permutations(letters)):
        out.update(_forms(list(perm_l), list(perm_x)))
    return sorted(out)


def order_variants(labels: list[str], letters: list[str]) -> list[str]:
    out = set(_forms(labels, letters))
    for seq in (labels, letters):
        for sep in (" > ", ">", " -> ", "->", "→", " → ", " - ", "-", " then ", "; "):
            out.add(sep.join(seq))
    return sorted(out)


@dataclass
class Refusal:
    station_theme: str
    kind: str
    reason: str


@dataclass
class Station:
    number: int
    theme: str
    tier: str
    title: str
    slugs: list[str]                     # index = letter
    items: list[dict] = field(default_factory=list)
    refusals: list[Refusal] = field(default_factory=list)
    hints: dict = field(default_factory=dict)
    hint_key: dict = field(default_factory=dict)        # slug -> key of the property its hint shows
    pairs: list = field(default_factory=list)           # look-alike pairs present, each (a, b)

    def letter(self, slug: str) -> str:
        return LETTERS[self.slugs.index(slug)]

    def label(self, slug: str) -> str:
        return f"{self.number}{self.letter(slug)}"


# --------------------------------------------------------------------------- the generator

class StationGenerator:
    def __init__(self, rows: dict | None = None):
        self.rows = rows or load_rows()
        self.facts = json.loads(CONCEPTS_PATH.read_text())["facts"]

    # ---- specimen selection ------------------------------------------------
    def _usable(self, slug):
        return self.rows[slug]["usable"]

    def _conflict(self, a: str, b: str) -> bool:
        ra, rb = self.rows[a], self.rows[b]
        return ra["root"] == rb["root"] or b in ra["lookalikes"] or a in rb["lookalikes"]

    def hintable(self, a: str, b: str) -> list[dict]:
        """Separating properties whose printed test result names no specimen on the whole list."""
        out = []
        for p in ax.distinguishing_properties(self.rows[a], self.rows[b]):
            if not any(names_in_text(p["hint"][s], self.rows) for s in (a, b)):
                out.append(p)
        return out

    def hard_pairs(self, pool: list[str]) -> list[tuple[str, str]]:
        out = []
        for a, b in itertools.combinations(pool, 2):
            ra, rb = self.rows[a], self.rows[b]
            if ra["root"] == rb["root"]:
                continue
            if (b in ra["lookalikes"] or a in rb["lookalikes"]) and self.hintable(a, b):
                out.append((a, b))
        return out

    def draw(self, theme: str, tier: str, rng: random.Random, avoid: set[str], prior: dict) -> tuple[list[str], list]:
        spec = THEMES[theme]
        pool = [s for s in spec["pool"] if self._usable(s) and s not in avoid]
        pool.sort(key=lambda s: (prior.get(s, 0), rng.random()))
        chosen: list[str] = []
        hard = tier == "hard"

        def edge(a, b):
            return b in self.rows[a]["lookalikes"] or a in self.rows[b]["lookalikes"]

        def ok_with(s, chosen_):
            for c in chosen_:
                if self.rows[s]["root"] == self.rows[c]["root"]:
                    return False
                if edge(s, c) and not (hard and self.hintable(s, c)):
                    return False
            return True

        if hard:
            pairs = self.hard_pairs(pool)
            if not pairs:
                return [], []
            chosen = list(rng.choice(pairs))
        else:
            anchors = [a for a in spec["anchors"] if all(s in pool for s in a)]
            if anchors and rng.random() < 0.6:
                cand = rng.choice(anchors)
                trial: list[str] = []
                for s in cand:
                    if not ok_with(s, trial):
                        trial = []
                        break
                    trial.append(s)
                chosen = trial
        def fill(base: list[str], order: list[str]) -> list[str]:
            got = list(base)
            for s in order:
                if len(got) >= 5:
                    break
                if s in got or not ok_with(s, got):
                    continue
                got.append(s)
            return got

        base = list(chosen)
        chosen = fill(base, pool)                      # least-used first
        tries = 0
        while len(chosen) < 5 and tries < 40:         # greedy order can box itself in; shuffle and retry
            tries += 1
            order = list(pool)
            rng.shuffle(order)
            chosen = fill(base, order)
        if len(chosen) < 5:
            return [], []
        chosen = chosen[:5]
        pairs = [(a, b) for a, b in itertools.combinations(chosen, 2) if edge(a, b)]
        rng.shuffle(chosen)
        return chosen, pairs

    # ---- item builders -----------------------------------------------------
    def _assets(self, st: Station, slugs: list[str]) -> list[str]:
        return [s for s in st.slugs if s in slugs]

    def _leaks(self, text: str, all_slugs: list[str]) -> list:
        return names_in_text(text, self.rows, all_slugs)

    def _base(self, st: Station, kind: str, category: str, stem: str, listed: list[str], qtype: str, **kw) -> dict:
        item = {
            "station": st.number, "theme": st.theme, "kind": kind, "category": category,
            "question_type": qtype, "stem": stem, "asset_slugs": self._assets(st, listed),
            "points": POINTS[kind], "tier": st.tier, "choices": [], "correct_index": None,
            "reference_answer": "", "accepted": [], "rubric": "",
        }
        item.update(kw)
        return item

    def build_identify(self, st: Station) -> list[dict]:
        items = []
        for slug in st.slugs:
            r = self.rows[slug]
            variety = slug in VARIETY_SLUGS
            what = ("Identify the specific variety of the mineral shown." if variety
                    else "Identify the rock/mineral shown.")
            hint = st.hints.get(slug)
            if slug in REQUIRED_ID_CLUES:
                hint = REQUIRED_ID_CLUES[slug]
            stem = f"Specimen {st.label(slug)}: {what}"
            if hint:
                stem += f" (Test result: it {hint}.)"
            names = [ref_name(r).lower()] + [a for a in r["accept"]]
            accepted = sorted(set(names))
            items.append(self._base(
                st, "identify", "identify", stem, [slug], "short_answer",
                label=st.label(slug), reference_answer=ref_name(r), accepted=accepted,
                rubric=f"Accept any of: {', '.join(accepted)}.",
                spec={"kind": "identify", "specimen": slug, "hint": bool(hint)}))
        return items

    @staticmethod
    def _hint_props(st: Station) -> set:
        props = {k for k, _pair in st.hint_key.values()}
        if "cleavage_angle" in props:
            props.add("cleavage")                    # "two cleavages at 56/124" also tells the cleavage count
        return props

    def _axis_apply(self, st: Station, axis_id: str):
        axis = ax.CLASS_AXES[axis_id]
        vals = {s: axis.value(self.rows[s]) for s in st.slugs}
        return axis, {s: v for s, v in vals.items() if v is not None}

    def build_classify_set(self, st, rng, all_slugs, skip_axes) -> dict | None:
        order = list(THEMES[st.theme]["classify"])
        rng.shuffle(order)
        for axis_id in order:
            if axis_id in skip_axes:
                continue
            if ax.CLASS_PROPERTY.get(axis_id) in self._hint_props(st):
                st.refusals.append(Refusal(st.theme, "classify_set", f"{axis_id}: the look-alike test result already shows this property"))
                continue
            axis, vals = self._axis_apply(st, axis_id)
            listed = [s for s in st.slugs if s in vals]
            if len(listed) < 3:
                st.refusals.append(Refusal(st.theme, "classify_set", f"{axis_id}: only {len(listed)} specimens carry a certain value"))
                continue
            groups: dict = {}
            for s in listed:
                groups.setdefault(vals[s], []).append(s)
            if len(groups) < 2:
                st.refusals.append(Refusal(st.theme, "classify_set", f"{axis_id}: all listed specimens share one value"))
                continue
            targets = [v for v, m in groups.items() if 1 <= len(m) <= 3 and len(m) < len(listed)]
            if not targets:
                continue
            value = rng.choice(sorted(targets, key=str))
            members = groups[value]
            labels = [st.label(s) for s in listed]
            stem = (f"Which of the specimens {', '.join(labels)} {ax.phrase(axis, value, plural=True)}? "
                    f"List every one.")
            if self._leaks(stem, all_slugs):
                continue
            mlabels = [st.label(s) for s in members]
            mletters = [st.letter(s) for s in members]
            item = self._base(
                st, "classify_set", "classify", stem, listed, "short_answer",
                reference_answer=", ".join(mlabels), accepted=set_variants(mlabels, mletters),
                rubric=f"All and only: {', '.join(mlabels)} ({axis.note}: "
                       + "; ".join(f"{st.label(s)} {ax.phrase(axis, vals[s], plural=False)}" for s in listed) + ").",
                spec={"kind": "classify_set", "axis": axis_id, "value": value, "listed": listed,
                      "answer": members})
            skip_axes.add(axis_id)
            return item
        return None

    def build_classify_one(self, st, rng, all_slugs, skip_axes) -> dict | None:
        order = list(THEMES[st.theme]["classify"])
        rng.shuffle(order)
        for axis_id in order:
            if axis_id in skip_axes:
                continue
            if ax.CLASS_PROPERTY.get(axis_id) in self._hint_props(st):
                continue
            axis, vals = self._axis_apply(st, axis_id)
            listed = [s for s in st.slugs if s in vals]
            if len(listed) < 3:
                continue
            groups: dict = {}
            for s in listed:
                groups.setdefault(vals[s], []).append(s)
            targets = sorted((v for v, m in groups.items() if len(m) == 1), key=str)
            if not targets or len(groups) < 2:
                continue
            value = rng.choice(targets)
            ans = groups[value][0]
            labels = [st.label(s) for s in listed]
            stem = (f"Which ONE of the specimens {', '.join(labels)} "
                    f"{ax.phrase(axis, value, plural=False)}?")
            if self._leaks(stem, all_slugs):
                continue
            choices = [f"Specimen {st.label(s)}" for s in listed]
            skip_axes.add(axis_id)
            return self._base(
                st, "classify_one", "classify", stem, listed, "single_choice",
                choices=choices, correct_index=listed.index(ans), reference_answer=f"Specimen {st.label(ans)}",
                rubric=f"{axis.note}: " + "; ".join(f"{st.label(s)} {ax.phrase(axis, vals[s], plural=False)}" for s in listed),
                spec={"kind": "classify_one", "axis": axis_id, "value": value, "listed": listed, "answer": ans})
        return None

    def build_rank(self, st, rng, all_slugs) -> dict | None:
        order = list(THEMES[st.theme]["rank"])
        rng.shuffle(order)
        for axis_id in order:
            axis = ax.RANK_AXES[axis_id]
            if ax.RANK_PROPERTY.get(axis_id) in self._hint_props(st):
                st.refusals.append(Refusal(st.theme, "rank", f"{axis_id}: the look-alike test result already shows this property"))
                continue
            able = [s for s in st.slugs if ax.rankable(axis, self.rows[s])]
            full = [self.rows[s] for s in able]
            if len(full) < 3:
                st.refusals.append(Refusal(st.theme, "rank", f"{axis_id}: only {len(able)} of 5 specimens have usable data"))
                continue
            res = ax.rank_ascending(axis, full)
            chosen = None
            if res.ok:
                chosen = res
                subset = able
            else:
                st.refusals.append(Refusal(st.theme, "rank", f"{axis_id} over {[display_name(r) for r in full]}: " + "; ".join(res.problems[:2])))
                for k in (4, 3):
                    for combo in itertools.combinations(able, k):
                        r2 = ax.rank_ascending(axis, [self.rows[s] for s in combo])
                        if r2.ok:
                            chosen, subset = r2, list(combo)
                            break
                    if chosen:
                        break
            if not chosen:
                st.refusals.append(Refusal(st.theme, "rank", f"{axis_id}: no 3 specimens rank without a tie"))
                continue
            direction = rng.choice(["increasing", "decreasing"])
            asc = list(chosen.order)
            ordered = asc if direction == "increasing" else asc[::-1]
            note = axis.low_note if direction == "increasing" else axis.high_note
            listed = [s for s in st.slugs if s in subset]
            labels_listed = [st.label(s) for s in listed]
            stem = (f"Place Specimens {', '.join(labels_listed)} in order of {direction} {axis.noun} "
                    f"({note}). Write the specimen labels in order.")
            if self._leaks(stem, all_slugs):
                continue
            olabels = [st.label(s) for s in ordered]
            oletters = [st.letter(s) for s in ordered]
            return self._base(
                st, "rank", "rank", stem, listed, "short_answer",
                reference_answer=", ".join(olabels), accepted=order_variants(olabels, oletters),
                rubric=("All-or-nothing order. " + "; ".join(
                    f"{st.label(s)} = {ax.rubric_value(axis, self.rows[s])}" for s in ordered)
                        + f" ({axis.scale})."),
                spec={"kind": "rank", "axis": axis_id, "direction": direction, "listed": listed, "answer": ordered})
        return None

    def build_explain(self, st, rng, all_slugs) -> dict | None:
        cands = []                                    # (a, b, props, is_hard_pair)
        for a, b in itertools.combinations(st.slugs, 2):
            ra, rb = self.rows[a], self.rows[b]
            if is_rock(ra) != is_rock(rb):
                continue
            props = ax.distinguishing_properties(ra, rb)
            if any({a, b} == set(p) for p in st.pairs):
                shown = {st.hint_key.get(a), st.hint_key.get(b)}
                hp = self.hintable(a, b)
                own = (hp[0]["key"], tuple(sorted((a, b)))) if hp else None
                if len(props) >= 2 and shown == {own}:
                    props = [p for p in props if p["key"] == hp[0]["key"]] + [p for p in props if p["key"] != hp[0]["key"]]
                    cands.append((a, b, props, True))
                else:
                    st.refusals.append(Refusal(
                        st.theme, "explain", f"{display_name(ra)} vs {display_name(rb)}: look-alike pair with "
                        f"{len(props)} separating propert{'y' if len(props) == 1 else 'ies'}; the first is already "
                        f"the test result on the ID items, so no fresh property is left to ask"))
                continue
            if props:
                cands.append((a, b, props, False))
            else:
                st.refusals.append(Refusal(
                    st.theme, "explain", f"{display_name(ra)} vs {display_name(rb)}: no property in the table separates them"))
        if not cands:
            return None
        rng.shuffle(cands)
        cands.sort(key=lambda c: not c[3])            # a hard pair first when it can carry the item
        for a, b, props, hard in cands:
            la, lb = st.label(a), st.label(b)
            used = None
            if hard:
                used = next(p for p in props if p["key"] == hp_key_for(st, a, b))
                fam = _prop_family(used["key"])
                used_words = {used["label"].lower(), *[x.lower() for x in used["synonyms"]]}
                props = [p for p in props if p is not used and _prop_family(p["key"]) != fam]
                if not props:
                    continue
                stem = (f"Specimens {la} and {lb} look alike. The test result given for each on its identification "
                        f"question separates them. Name a DIFFERENT property that also differentiates them, and say "
                        f"how the two specimens differ in it.")
            else:
                stem = (f"What property can be used to differentiate Specimens {la} and {lb}? "
                        f"Explain how the two specimens differ.")
            if self._leaks(stem, all_slugs):
                continue
            primary = props[0]
            accepted = {s.lower() for p in props for s in [p["label"], *p["synonyms"]]}
            if used is not None:
                accepted -= used_words                         # the hinted property's words earn nothing
                if primary["label"].lower() in used_words:
                    continue
            accepted = sorted(accepted)
            rub = ("Full credit for any listed property with the correct contrast: "
                   + " | ".join(f"{p['label']}: {p['detail']}" for p in props)
                   + ". Naming a property without the contrast earns half.")
            return self._base(
                st, "explain", "explain", stem, [a, b], "short_answer",
                reference_answer=primary["label"], accepted=accepted, rubric=rub,
                spec={"kind": "explain", "a": a, "b": b, "valid_keys": [p["key"] for p in props],
                      "excluded_key": used["key"] if used else None, "primary_key": primary["key"]})
        return None

    def build_application(self, st, rng, all_slugs) -> dict | None:
        cands = ax.application_candidates([self.rows[s] for s in st.slugs])
        rng.shuffle(cands)
        listed = list(st.slugs)
        labels = [st.label(s) for s in listed]
        for c in cands:
            stem = f"Which of the specimens {', '.join(labels)} {c['fragment']}? Write its label."
            if self._leaks(stem, all_slugs):
                st.refusals.append(Refusal(st.theme, "application", f"stem would name a specimen in the test ({c['basis']})"))
                continue
            ans = c["answer_slug"]
            lab, letter = st.label(ans), st.letter(ans)
            return self._base(
                st, "application", "application", stem, listed, "short_answer",
                reference_answer=lab, accepted=sorted({lab.lower(), letter.lower(), f"specimen {lab}".lower(),
                                                       f"specimen {letter}".lower()}),
                rubric=f"Specimen {lab} {c['fragment']}; no other specimen in this station does "
                       f"(reviewed property table: {c['basis'].replace('_', ' ').replace('=', ' = ')}).",
                spec={"kind": "application", "basis": c["basis"], "listed": listed, "answer": ans})
        if not cands:
            st.refusals.append(Refusal(st.theme, "application", "no application with a unique answer among the five specimens"))
        return None

    def build_recall_photo(self, st, rng, all_slugs) -> dict | None:
        cands = []
        for s in st.slugs:
            r = self.rows[s]
            lab = st.label(s)
            if not is_rock(r) and r["kind"] == "mineral" and not r.get("group_row") and certain(r, "family") \
                    and r["family"] in ax.FAMILY_ACCEPT:
                cands.append((s, "family", f"Specimen {lab}: To which mineral family (chemical class) does this mineral belong?", r["family"],
                              ax.FAMILY_ACCEPT[r["family"]]))
            if not is_rock(r) and r.get("formula_simple") and certain(r, "formula"):
                cands.append((s, "formula", f"Specimen {lab}: What is the chemical formula of this mineral?",
                              r["formula"], ax.formula_variants(r["formula"])))
            if not is_rock(r) and certain(r, "streak_color") and r["streak_color"] in ax.STREAK_COLORS:
                cands.append((s, "streak", f"Specimen {lab}: What color is the streak of this mineral?",
                              r["streak_color"], ax.STREAK_ACCEPT[r["streak_color"]]))
            if not is_rock(r) and certain(r, "cleavage_planes") and r.get("cleavage_planes") is not None:
                n = r["cleavage_planes"]
                words = {0: "none", 1: "one", 2: "two", 3: "three", 4: "four", 6: "six"}
                cands.append((s, "cleavage_planes", f"Specimen {lab}: How many cleavage directions does this mineral "
                              f"show? (Write 0 if it breaks only by fracture.)", str(n),
                              [str(n), words[n], *(["no cleavage"] if n == 0 else [])]))
            if r["family"] == "igneous" and ax.texture_term(r):
                t = ax.texture_term(r)
                cands.append((s, "texture", f"Specimen {lab}: What textural term describes the crystal size of this "
                              f"igneous rock?", t, ax.TEXTURE_ACCEPT[t]))
            if r["family"] == "sedimentary" and r["axes"]["origin"] == "clastic" and certain(r, "grain") \
                    and r["axes"]["grain"] in ("gravel", "sand"):
                g = r["axes"]["grain"]
                cands.append((s, "clast_size", f"Specimen {lab}: Which Udden-Wentworth size class makes up the grains or "
                              f"clasts of this rock?", g,
                              {"gravel": ["gravel", "gravel-sized", "pebbles", "pebble-sized"],
                               "sand": ["sand", "sand-sized", "sandy"]}[g]))
            to = (r.get("axes") or {}).get("metamorphic_to") if is_rock(r) else None
            if to and to in self.rows and certain(r, "family"):
                tr = self.rows[to]
                ladder = r["family"] == "metamorphic"
                q = (f"Specimen {lab}: At the next higher grade of regional metamorphism, which rock on the 2027 list "
                     f"does this rock become?" if ladder else
                     f"Specimen {lab}: Which rock on the 2027 list forms when this rock undergoes metamorphism?")
                cands.append((s, "metamorphic_to", q, ref_name(tr), list(tr["accept"])))
        rng.shuffle(cands)
        for s, field_, stem, answer, accepted in cands:
            if ax.RECALL_PROPERTY.get(field_) in self._hint_props(st):
                continue
            if self._leaks(stem, all_slugs):
                continue
            return self._base(
                st, "recall_photo", "recall", stem, [s], "short_answer",
                reference_answer=answer, accepted=sorted({a.lower() for a in [answer, *accepted]}),
                rubric="Answer taken from this specimen's row in the reviewed property table.",
                spec={"kind": "recall_photo", "field": field_, "specimen": s})
        st.refusals.append(Refusal(st.theme, "recall_photo", "no specimen has a certain recall field"))
        return None

    def build_concepts(self, st, rng, all_slugs, used_fact_ids: set, n: int) -> list[dict]:
        theme_tags = {"clastic": ["clastic"], "igneous": ["igneous"], "chem_sed": ["chem_sed"],
                      "metamorphic": ["metamorphic"], "metallic": ["metallic"], "carbonates": ["carbonates"],
                      "mohs": ["general"], "salts": ["general", "chem_sed"],
                      "silicates_framework": ["silicates"], "silicates_sheet_chain": ["silicates"],
                      "gems": ["general", "silicates"], "oxides_ores": ["metallic"]}[st.theme]
        facts = [f for f in self.facts if set(f["themes"]) & set(theme_tags) and f["id"] not in used_fact_ids]
        general = [f for f in self.facts if "general" in f["themes"] and f["id"] not in used_fact_ids
                   and f not in facts]
        rng.shuffle(facts)
        rng.shuffle(general)
        out = []
        for f in facts + general:
            if len(out) >= n:
                break
            if self._leaks(f["question"], all_slugs):
                continue
            if self._leaks(f["answer"], all_slugs):          # the answer itself names a specimen in the test
                continue
            used_fact_ids.add(f["id"])
            out.append(self._base(
                st, "recall_concept", "recall", f["question"], [], "short_answer",
                reference_answer=f["answer"], accepted=f["accepted"],
                rubric=f"Concept fact '{f['id']}' ({f['source'][:60]}...).",
                spec={"kind": "recall_concept", "fact_id": f["id"]}))
        return out

    # ---- a station ------------------------------------------------------------
    def pair_hints(self, st: Station) -> dict:
        """Test results printed on the ID items of look-alike pairs, so the ID is fair.

        First property in teaching priority is shown. Records which property each hint shows.
        """
        hints, keys = {}, {}
        for a, b in st.pairs:
            props = self.hintable(a, b)
            if not props:
                continue
            for slug in (a, b):
                if slug not in hints:
                    hints[slug] = props[0]["hint"][slug]
                    keys[slug] = (props[0]["key"], tuple(sorted((a, b))))
        st.hint_key = keys
        return hints

    def build_items(self, st: Station, rng: random.Random, all_slugs: list[str], used_facts: set) -> list[dict]:
        st.items, st.refusals = [], []
        st.hints = self.pair_hints(st)
        items = self.build_identify(st)
        for it in items:
            if self._leaks(it["stem"], all_slugs):
                st.items = []
                return []                                    # score 0: the caller redraws
        skip: set = set()
        for builder in (lambda: self.build_classify_set(st, rng, all_slugs, skip),
                        lambda: self.build_rank(st, rng, all_slugs),
                        lambda: self.build_explain(st, rng, all_slugs),
                        lambda: self.build_application(st, rng, all_slugs),
                        lambda: self.build_classify_one(st, rng, all_slugs, skip),
                        lambda: self.build_recall_photo(st, rng, all_slugs)):
            it = builder()
            if it:
                items.append(it)
        items += self.build_concepts(st, rng, all_slugs, used_facts, 2)
        st.items = items
        return items

    @staticmethod
    def score(items: list[dict]) -> int:
        kinds = {i["kind"] for i in items}
        return sum(1 for k in ("classify_set", "classify_one", "rank", "explain", "application", "recall_photo")
                   if k in kinds) * 10 + sum(1 for i in items if i["kind"] == "recall_concept")
