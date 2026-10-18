"""Axes the original-station generator can rank, classify and distinguish specimens on.

Every function reads only the reviewed property table (`specimen_table`) and only trusts a field
that is not in the row's `uncertain` list. A ranking is refused, never fudged, when two ranked
specimens tie on the ranked property or when any of them lacks the data.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from app.services.specimen_table import (
    IGNEOUS_GRAIN, SEDIMENT_GRAIN, SILICA, certain, display_name, is_rock,
)

# --------------------------------------------------------------------------- ranking


@dataclass(frozen=True)
class RankAxis:
    id: str
    noun: str                 # "Mohs hardness"
    low_note: str             # "softest first"
    high_note: str            # "hardest first"
    scale: str                # human description of the scale, for the rubric
    # exactly one of these returns a value; None = this specimen cannot be ranked on the axis
    interval: Callable[[dict], tuple[float, float] | None] | None = None
    ordinal: Callable[[dict], int | None] | None = None
    ordinal_label: Callable[[dict], str] | None = None


def _mohs(r):
    if r.get("mohs") is None or not certain(r, "mohs"):
        return None
    return tuple(r["mohs"])


def _sg(r):
    if is_rock(r) or r.get("sg") is None or not certain(r, "sg"):
        return None
    return tuple(r["sg"])


def _silica(r):
    if r["family"] != "igneous" or not certain(r, "silica"):
        return None
    return SILICA.index(r["axes"]["silica"])


def _ig_grain(r):
    if r["family"] != "igneous" or not certain(r, "grain"):
        return None
    return IGNEOUS_GRAIN.index(r["axes"]["grain"])


def _sed_grain(r):
    if r["family"] != "sedimentary" or r["axes"]["origin"] != "clastic" or not certain(r, "grain"):
        return None
    return SEDIMENT_GRAIN.index(r["axes"]["grain"])


def _grade(r):
    if r["family"] != "metamorphic" or r["axes"].get("foliation") != "foliated" or not certain(r, "foliation"):
        return None
    return r["axes"].get("grade")


def _coal(r):
    return r["axes"].get("coal_rank") if r["family"] == "sedimentary" else None


def _explosive(r):
    if r["family"] != "igneous" or r["axes"]["setting"] != "extrusive" or not certain(r, "silica"):
        return None
    if r["axes"].get("pyroclastic"):
        return None
    return SILICA.index(r["axes"]["silica"])


RANK_AXES: dict[str, RankAxis] = {a.id: a for a in [
    RankAxis("hardness", "Mohs hardness", "softest first", "hardest first",
             "Mohs hardness ranges of the specimens do not overlap", interval=_mohs),
    RankAxis("specific_gravity", "specific gravity", "least dense first", "densest first",
             "specific gravity ranges of the specimens do not overlap", interval=_sg),
    RankAxis("silica", "silica content", "most mafic first", "most felsic first",
             "ultramafic < mafic < intermediate < felsic", ordinal=_silica,
             ordinal_label=lambda r: r["axes"]["silica"]),
    RankAxis("igneous_crystal_size", "crystal size", "finest first", "coarsest first",
             "glassy < aphanitic < phaneritic < pegmatitic", ordinal=_ig_grain,
             ordinal_label=lambda r: r["axes"]["grain"]),
    RankAxis("sediment_grain_size", "grain size", "finest first", "coarsest first",
             "mud < sand < gravel (Udden-Wentworth classes)", ordinal=_sed_grain,
             ordinal_label=lambda r: r["axes"]["grain"]),
    RankAxis("metamorphic_grade", "metamorphic grade", "lowest grade first", "highest grade first",
             "slate < phyllite < schist < gneiss", ordinal=_grade,
             ordinal_label=lambda r: f"grade {r['axes']['grade']}"),
    RankAxis("coal_rank", "coal rank (carbon content)", "lowest rank first", "highest rank first",
             "lignite < bituminous < anthracite", ordinal=_coal,
             ordinal_label=lambda r: f"rank {r['axes']['coal_rank']}"),
    RankAxis("explosiveness", "explosiveness of the lava that forms them", "least explosive first",
             "most explosive first",
             "more silica means a more viscous, gas-rich, explosive magma (extrusive rocks only)",
             ordinal=_explosive, ordinal_label=lambda r: r["axes"]["silica"]),
]}


@dataclass
class RankResult:
    ok: bool
    order: list[str]                 # slugs, ascending on the axis
    problems: list[str]


def rank_ascending(axis: RankAxis, rows: list[dict]) -> RankResult:
    """Ascending order of `rows` on `axis`, or the reason it cannot be keyed."""
    problems: list[str] = []
    keyed = []
    for r in rows:
        if axis.interval:
            v = axis.interval(r)
            if v is None:
                problems.append(f"missing or uncertain data: {display_name(r)} has no usable {axis.noun}")
                continue
            keyed.append((r, v))
        else:
            v = axis.ordinal(r)
            if v is None:
                problems.append(f"missing or uncertain data: {display_name(r)} has no usable {axis.noun}")
                continue
            keyed.append((r, v))
    if problems:
        return RankResult(False, [], problems)
    if axis.interval:
        keyed.sort(key=lambda kv: (kv[1][0], kv[1][1]))
        for (a, va), (b, vb) in zip(keyed, keyed[1:]):
            if not va[1] < vb[0]:
                problems.append(
                    f"tie: {display_name(a)} {list(va)} and {display_name(b)} {list(vb)} overlap on {axis.noun}")
        # also guard non-adjacent overlap (a wide range swallowing a later one)
        for i, (a, va) in enumerate(keyed):
            for b, vb in keyed[i + 2:]:
                if not va[1] < vb[0]:
                    problems.append(f"tie: {display_name(a)} and {display_name(b)} overlap on {axis.noun}")
    else:
        keyed.sort(key=lambda kv: kv[1])
        for (a, va), (b, vb) in zip(keyed, keyed[1:]):
            if va == vb:
                problems.append(
                    f"tie: {display_name(a)} and {display_name(b)} are both {axis.ordinal_label(a)} on {axis.noun}")
    if problems:
        return RankResult(False, [], problems)
    return RankResult(True, [r["slug"] for r, _ in keyed], [])


def rankable(axis: RankAxis, row: dict) -> bool:
    return (axis.interval(row) if axis.interval else axis.ordinal(row)) is not None


def rubric_value(axis: RankAxis, row: dict) -> str:
    if axis.interval:
        lo, hi = axis.interval(row)
        return f"{lo:g}" if lo == hi else f"{lo:g}-{hi:g}"
    return axis.ordinal_label(row).replace("_", " ")


# --------------------------------------------------------------------------- classification


@dataclass(frozen=True)
class ClassAxis:
    id: str
    value: Callable[[dict], object | None]     # None = cannot be classified (not applicable / uncertain)
    # value -> (plural predicate, singular predicate)
    phrases: dict
    note: str


def _setting(r):
    return r["axes"]["setting"] if r["family"] == "igneous" and certain(r, "setting") else None


def _silica_class(r):
    if r["family"] != "igneous" or not certain(r, "silica"):
        return None
    v = r["axes"]["silica"]
    return v if v in ("felsic", "mafic") else None      # two-way axis: intermediate/ultramafic left out


def _rock_family(r):
    if not is_rock(r) or not certain(r, "family"):
        return None
    return r["family"]


def _sed_origin(r):
    if r["family"] != "sedimentary" or not certain(r, "origin"):
        return None
    return r["axes"]["origin"]


def _clast_size(r):
    if r["family"] != "sedimentary" or r["axes"]["origin"] != "clastic" or not certain(r, "grain"):
        return None
    return r["axes"]["grain"] if r["axes"]["grain"] in ("gravel", "sand") else None


def _roundness(r):
    p = r.get("props") or {}
    if r["family"] != "sedimentary" or r["axes"]["origin"] != "clastic":
        return None
    return p.get("roundness") if p.get("roundness") in ("rounded", "angular") else None


def _foliation(r):
    if r["family"] != "metamorphic" or not certain(r, "foliation"):
        return None
    return r["axes"]["foliation"]


def _mineral_family(r):
    if is_rock(r) or r["kind"] != "mineral" or r.get("group_row") or not certain(r, "family"):
        return None
    return r["family"] if r["family"] in {"native element", "sulfide", "oxide", "halide", "carbonate",
                                          "sulfate", "phosphate", "borate", "silicate"} else None


def _luster(r):
    if is_rock(r) or not certain(r, "metallic"):
        return None
    return r["metallic"] if r["metallic"] in ("metallic", "non_metallic") else None


def _fizz(r):
    if not certain(r, "acid"):
        return None
    if is_rock(r) and r["family"] == "igneous":
        return None
    return "fizzes" if r["acid"] == "strong" else "no_fizz"


def _scratch_glass(r):
    m = _mohs(r)
    if m is None:
        return None
    if m[0] > 5.5:
        return "scratches"
    if m[1] < 5.5:
        return "does_not"
    return None


def _harder_quartz(r):
    m = _mohs(r)
    if m is None or is_rock(r):
        return None
    if m[0] > 7:
        return "yes"
    if m[1] <= 7:
        return "no"
    return None


def _cleavage(r):
    if is_rock(r) or not certain(r, "cleavage_planes") or r.get("cleavage_planes") is None:
        return None
    return r["cleavage_planes"]


STREAK_COLORS = ("white", "black", "red", "yellow", "green", "blue", "brown", "gray")


def _streak(r):
    if is_rock(r) or not certain(r, "streak_color"):
        return None
    return r["streak_color"] if r["streak_color"] in STREAK_COLORS else None


def _magnet(r):
    if is_rock(r):
        return None
    return "magnetic" if r.get("magnetic") else "not"


CLASS_AXES: dict[str, ClassAxis] = {a.id: a for a in [
    ClassAxis("igneous_setting", _setting, {
        "intrusive": ("{be} intrusive (plutonic) igneous rocks", "{be} an intrusive (plutonic) igneous rock"),
        "extrusive": ("{be} extrusive (volcanic) igneous rocks", "{be} an extrusive (volcanic) igneous rock")},
        "igneous setting"),
    ClassAxis("igneous_silica", _silica_class, {
        "felsic": ("{be} felsic in composition", "{be} felsic in composition"),
        "mafic": ("{be} mafic in composition", "{be} mafic in composition")}, "silica class"),
    ClassAxis("rock_family", _rock_family, {
        "igneous": ("{be} igneous rocks", "{be} an igneous rock"),
        "sedimentary": ("{be} sedimentary rocks", "{be} a sedimentary rock"),
        "metamorphic": ("{be} metamorphic rocks", "{be} a metamorphic rock")}, "rock family"),
    ClassAxis("sedimentary_origin", _sed_origin, {
        "clastic": ("{be} clastic sedimentary rocks", "{be} a clastic sedimentary rock"),
        "chemical": ("{be} chemical sedimentary rocks", "{be} a chemical sedimentary rock"),
        "biochemical": ("{be} biochemical (organic) sedimentary rocks",
                        "{be} a biochemical (organic) sedimentary rock")}, "sedimentary origin"),
    ClassAxis("clast_size", _clast_size, {
        "gravel": ("are made of gravel-sized clasts (coarser than 2 mm)", "is made of gravel-sized clasts (coarser than 2 mm)"),
        "sand": ("are made of sand-sized grains (1/16 to 2 mm)", "is made of sand-sized grains (1/16 to 2 mm)")},
        "clast size"),
    ClassAxis("clast_roundness", _roundness, {
        "rounded": ("have rounded clasts", "has rounded clasts"),
        "angular": ("have angular clasts", "has angular clasts")}, "clast roundness"),
    ClassAxis("foliation", _foliation, {
        "foliated": ("{be} foliated", "{be} foliated"),
        "non_foliated": ("{be} non-foliated", "{be} non-foliated")}, "foliation"),
    ClassAxis("mineral_family", _mineral_family, {
        "carbonate": ("{be} carbonate minerals", "{be} a carbonate mineral"),
        "sulfide": ("{be} sulfide minerals", "{be} a sulfide mineral"),
        "silicate": ("{be} silicate minerals", "{be} a silicate mineral"),
        "oxide": ("{be} oxide minerals", "{be} an oxide mineral"),
        "native element": ("{be} native elements", "{be} a native element"),
        "sulfate": ("{be} sulfate minerals", "{be} a sulfate mineral"),
        "phosphate": ("{be} phosphate minerals", "{be} a phosphate mineral"),
        "halide": ("{be} halide minerals", "{be} a halide mineral"),
        "borate": ("{be} borate minerals", "{be} a borate mineral")}, "mineral family"),
    ClassAxis("luster", _luster, {
        "metallic": ("{have} a metallic luster", "{have} a metallic luster"),
        "non_metallic": ("{have} a non-metallic luster", "{have} a non-metallic luster")}, "luster class"),
    ClassAxis("acid_reaction", _fizz, {
        "fizzes": ("fizz vigorously when cold dilute HCl is applied to the specimen itself",
                   "fizzes vigorously when cold dilute HCl is applied to the specimen itself"),
        "no_fizz": ("do not fizz when cold dilute HCl is applied to the specimen itself",
                    "does not fizz when cold dilute HCl is applied to the specimen itself")}, "acid reaction"),
    ClassAxis("glass_scratch", _scratch_glass, {
        "scratches": ("can scratch a glass plate", "can scratch a glass plate"),
        "does_not": ("cannot scratch a glass plate", "cannot scratch a glass plate")}, "glass scratch test"),
    ClassAxis("harder_than_quartz", _harder_quartz, {
        "yes": ("{be} harder than quartz", "{be} harder than quartz"),
        "no": ("{be} not harder than quartz", "{be} not harder than quartz")}, "hardness against quartz (Mohs 7)"),
    ClassAxis("cleavage_count", _cleavage, {
        0: ("show no cleavage (they only fracture)", "shows no cleavage (it only fractures)"),
        1: ("show exactly one cleavage direction", "shows exactly one cleavage direction"),
        2: ("show exactly two cleavage directions", "shows exactly two cleavage directions"),
        3: ("show exactly three cleavage directions", "shows exactly three cleavage directions"),
        4: ("show exactly four cleavage directions", "shows exactly four cleavage directions"),
        6: ("show exactly six cleavage directions", "shows exactly six cleavage directions")}, "cleavage count"),
    ClassAxis("magnetism", _magnet, {
        "magnetic": ("{be} strongly attracted to a magnet", "{be} strongly attracted to a magnet"),
        "not": ("{be} not attracted to a magnet", "{be} not attracted to a magnet")}, "magnetism"),
    ClassAxis("streak", _streak, {
        v: (f"leave a {v} streak", f"leaves a {v} streak") for v in STREAK_COLORS}, "streak colour"),
]}


def phrase(axis: ClassAxis, value, plural: bool) -> str:
    text = axis.phrases[value][0 if plural else 1]
    return text.replace("{be}", "are" if plural else "is").replace("{have}", "have" if plural else "has")


# --------------------------------------------------------------------------- distinguishing


def _disjoint(a, b):
    return a[1] < b[0] or b[1] < a[0]


def distinguishing_properties(a: dict, b: dict) -> list[dict]:
    """Properties, in teaching priority order, that separate `a` from `b` using certain data only.

    Each entry: key, label (the reference answer), synonyms, detail (how each behaves).
    """
    out: list[dict] = []
    name_a, name_b = display_name(a), display_name(b)

    def add(key, label, synonyms, detail, hint):
        out.append({"key": key, "label": label, "synonyms": synonyms, "detail": detail, "hint": hint})

    both_min = not is_rock(a) and not is_rock(b)
    both_rock = is_rock(a) and is_rock(b)
    if both_min or both_rock:
        fa, fb = _fizz(a), _fizz(b)
        if fa and fb and fa != fb:
            strong, weak = (a, b) if fa == "fizzes" else (b, a)
            powder = weak["acid"] == "weak"
            add("acid", "reaction to dilute hydrochloric acid",
                ["acid test", "acid reaction", "reaction to acid", "hcl test", "effervescence", "fizz test",
                 "reaction to hcl", "reactivity with acid"],
                f"{display_name(strong)} fizzes vigorously in cold dilute HCl; {display_name(weak)} does not"
                + (" (or only when powdered)" if powder else ""),
                {strong["slug"]: "fizzes vigorously in cold dilute HCl",
                 weak["slug"]: ("does not fizz in cold dilute HCl unless it is powdered" if powder
                                else "does not fizz in cold dilute HCl")})
    ma, mb = _mohs(a), _mohs(b)
    if (both_rock or both_min) and ma and mb and _disjoint(ma, mb):
        hi, lo = (a, b) if ma[0] > mb[0] else (b, a)
        add("hardness", "hardness", ["mohs hardness", "scratch test", "relative hardness", "hardness test",
                                     "scratch hardness"],
            f"{display_name(hi)} is harder (Mohs {_fmt(ma if hi is a else mb)}) than {display_name(lo)} "
            f"(Mohs {_fmt(mb if hi is a else ma)})",
            {a["slug"]: f"has a Mohs hardness of {_fmt(ma)}", b["slug"]: f"has a Mohs hardness of {_fmt(mb)}"})
    if both_min:
        aa, ab = a.get("cleavage_angle"), b.get("cleavage_angle")
        if aa and ab and aa != ab:
            add("cleavage_angle", "cleavage angles",
                ["angle between cleavage planes", "cleavage", "cleavage direction", "cleavage angle",
                 "angle of cleavage", "cleavage planes"],
                f"{display_name(a)} has cleavages at {aa} degrees; {display_name(b)} has cleavages at {ab} degrees",
                {a["slug"]: f"shows two cleavages at {aa} degrees", b["slug"]: f"shows two cleavages at {ab} degrees"})
        ca, cb = _cleavage(a), _cleavage(b)
        if ca is not None and cb is not None and ca != cb:
            add("cleavage", "cleavage",
                ["cleavage planes", "number of cleavage directions", "cleavage directions", "cleavage vs fracture",
                 "breakage"],
                f"{display_name(a)} has {ca} cleavage direction(s); {display_name(b)} has {cb}",
                {a["slug"]: f"shows {ca} cleavage direction(s)", b["slug"]: f"shows {cb} cleavage direction(s)"})
        sa, sb = _streak(a), _streak(b)
        if sa and sb and sa != sb:
            add("streak", "streak", ["streak color", "streak colour", "streak test", "color of the powder"],
                f"{display_name(a)} leaves a {sa} streak; {display_name(b)} leaves a {sb} streak",
                {a["slug"]: f"leaves a {sa} streak", b["slug"]: f"leaves a {sb} streak"})
        la, lb = _luster(a), _luster(b)
        if la and lb and la != lb:
            add("luster", "luster", ["metallic vs non-metallic luster", "lustre", "metallic luster"],
                f"{display_name(a)} has a {la.replace('_', '-')} luster; {display_name(b)} has a {lb.replace('_', '-')} luster",
                {a["slug"]: f"has a {la.replace('_', '-')} luster", b["slug"]: f"has a {lb.replace('_', '-')} luster"})
        ga, gb = _sg(a), _sg(b)
        if ga and gb and _disjoint(ga, gb):
            hi, lo = (a, b) if ga[0] > gb[0] else (b, a)
            add("specific_gravity", "specific gravity",
                ["density", "heft", "relative density", "how heavy it feels"],
                f"{display_name(hi)} is denser (SG {_fmt(_sg(hi))}) than {display_name(lo)} (SG {_fmt(_sg(lo))})",
                {a["slug"]: f"has a specific gravity of {_fmt(ga)}", b["slug"]: f"has a specific gravity of {_fmt(gb)}"})
        ma_, mb_ = _magnet(a), _magnet(b)
        if ma_ != mb_:
            m, n = (a, b) if ma_ == "magnetic" else (b, a)
            add("magnetism", "magnetism", ["magnetic", "attraction to a magnet", "magnet test"],
                f"{display_name(m)} is strongly magnetic; {display_name(n)} is not",
                {m["slug"]: "is strongly attracted to a magnet", n["slug"]: "is not attracted to a magnet"})
    if both_rock and a["family"] == b["family"] == "igneous":
        ga_, gb_ = _ig_grain(a), _ig_grain(b)
        if ga_ is not None and gb_ is not None and ga_ != gb_:
            big, small = (a, b) if ga_ > gb_ else (b, a)
            add("texture", "crystal size",
                ["grain size", "texture", "crystal size", "cooling rate", "grain size or texture"],
                f"{display_name(big)} has larger crystals ({big['axes']['grain'].replace('_', ' ')}) than "
                f"{display_name(small)} ({small['axes']['grain'].replace('_', ' ')})",
                {big["slug"]: "has crystals visible to the naked eye",
                 small["slug"]: "has crystals too small to see or is glassy"})
        sa_ = a["axes"]["silica"] if certain(a, "silica") else None
        sb_ = b["axes"]["silica"] if certain(b, "silica") else None
        if sa_ and sb_ and sa_ != sb_:
            add("composition", "composition",
                ["mineral composition", "silica content", "color", "felsic vs mafic", "mafic content",
                 "mineral content", "colour"],
                f"{display_name(a)} is {sa_}; {display_name(b)} is {sb_}",
                {a["slug"]: f"has a {sa_} composition", b["slug"]: f"has a {sb_} composition"})
    if both_rock and a["family"] == b["family"] == "sedimentary":
        ga_, gb_ = _sed_grain(a), _sed_grain(b)
        if ga_ is not None and gb_ is not None and ga_ != gb_:
            add("grain_size", "grain size", ["clast size", "particle size", "grain size"],
                f"{display_name(a)} is {a['axes']['grain']}-sized; {display_name(b)} is {b['axes']['grain']}-sized",
                {a["slug"]: f"is made of {a['axes']['grain']}-sized grains", b["slug"]: f"is made of {b['axes']['grain']}-sized grains"})
        pa, pb = a.get("props") or {}, b.get("props") or {}
        if pa.get("color_luster") and pb.get("color_luster") and pa["color_luster"] != pb["color_luster"]:
            add("color_luster", "color and luster", ["color", "luster", "shininess", "appearance", "colour"],
                f"{display_name(a)} is {pa['color_luster']}; {display_name(b)} is {pb['color_luster']}",
                {a["slug"]: f"is {pa['color_luster']}", b["slug"]: f"is {pb['color_luster']}"})
        ra_, rb_ = a["axes"].get("coal_rank"), b["axes"].get("coal_rank")
        if ra_ and rb_ and ra_ != rb_:
            hi_, lo_ = (a, b) if ra_ > rb_ else (b, a)
            add("coal_rank", "coal rank (carbon content)",
                ["rank", "carbon content", "coal rank", "energy content", "heating value", "degree of coalification",
                 "hardness"],
                f"{display_name(hi_)} is the higher rank (more carbon, harder) than {display_name(lo_)}",
                {hi_["slug"]: "has the higher carbon content and is harder", lo_["slug"]: "has the lower carbon content and is softer"})
        if pa.get("roundness") and pb.get("roundness") and pa["roundness"] != pb["roundness"]:
            add("roundness", "grain roundedness",
                ["roundness", "angularity", "clast shape", "grain shape", "rounded vs angular", "roundedness"],
                f"{display_name(a)} has {pa['roundness']} clasts; {display_name(b)} has {pb['roundness']} clasts",
                {a["slug"]: f"has {pa['roundness']} clasts", b["slug"]: f"has {pb['roundness']} clasts"})
        if pa.get("main_grains") and pb.get("main_grains") and pa["main_grains"] != pb["main_grains"]:
            add("grain_composition", "grain composition",
                ["composition", "mineral composition", "mineralogy", "feldspar content", "what the grains are made of"],
                f"{display_name(a)} is made of {pa['main_grains']}; {display_name(b)} is made of {pb['main_grains']}",
                {a["slug"]: f"is made of {pa['main_grains']}", b["slug"]: f"is made of {pb['main_grains']}"})
    if both_rock and a["family"] == b["family"] == "metamorphic":
        fa_, fb_ = _foliation(a), _foliation(b)
        if fa_ and fb_ and fa_ != fb_:
            f_, n_ = (a, b) if fa_ == "foliated" else (b, a)
            add("foliation", "foliation", ["foliated vs non-foliated", "banding", "layering", "mineral alignment"],
                f"{display_name(f_)} is foliated; {display_name(n_)} is not",
                {f_["slug"]: "shows aligned minerals or layering", n_["slug"]: "has a massive, unlayered texture"})
        ga_, gb_ = _grade(a), _grade(b)
        if ga_ and gb_ and ga_ != gb_:
            add("grade", "metamorphic grade / grain coarseness",
                ["grain size", "grain coarseness", "metamorphic grade", "crystal size", "coarseness", "texture"],
                f"{display_name(a)} is grade {ga_}; {display_name(b)} is grade {gb_} (coarser at higher grade)",
                {a["slug"]: f"is metamorphic grade {ga_} on a scale of 1 (lowest) to 4 (highest)",
                 b["slug"]: f"is metamorphic grade {gb_} on a scale of 1 (lowest) to 4 (highest)"})
    return out


def _fmt(rng):
    lo, hi = rng
    return f"{lo:g}" if lo == hi else f"{lo:g}-{hi:g}"


# --------------------------------------------------------------------------- applications

ENV_PHRASES = {
    "acid_mine_drainage": "weathers in mine waste to create acid mine drainage",
    "asbestos": "can occur in a fibrous (asbestiform) form that is an inhalation health hazard",
    "fossil_fuel": "is burned as a fuel and releases carbon dioxide",
    "lead_toxicity": "is a source of toxic lead that can contaminate soil and water",
    "salt_runoff": "is spread on roads in winter and raises the salinity of runoff",
    "fertilizer_runoff": "is processed into phosphate fertilizer whose runoff can cause algal blooms",
    "sulfur_dioxide": "burns to release sulfur dioxide, a cause of acid rain",
}
ENV_CONFLICTS = {"acid_mine_drainage": {"acid_mine_drainage_minor"}}

USE_PHRASES = {  # primary_use -> stem fragment
    "drywall and plaster": "is mined for drywall and plaster",
    "drilling mud": "is ground up as a weighting agent in oil-well drilling mud",
    "table salt and road de-icing": "is mined for table salt and road de-icing",
    "phosphate fertilizer": "is mined for phosphate fertilizer",
    "pencil cores and dry lubricant": "is used for pencil cores and as a dry lubricant",
    "making sulfuric acid": "is mined mainly to make sulfuric acid",
    "emery abrasives for sandpaper": "is the mineral of emery abrasives used on sandpaper",
    "garnet abrasive for sandpaper and waterjet cutting": "is crushed for garnet sandpaper and waterjet-cutting abrasive",
    "drill bits and cutting tools": "is set in industrial drill bits and cutting tools",
    "talcum powder": "is ground into talcum powder",
    "ceramics and paper coating": "is used in ceramics and as a paper coating",
    "fuel for power generation": "is burned for electric power generation",
    "radiometric dating of rocks": "is used for U-Pb radiometric dating of rocks",
    "filter aid and mild abrasive": "is used as a filter aid and a mild abrasive",
    "glass-making and hydraulic-fracturing sand": "is quarried for glass-making and hydraulic-fracturing sand",
}


def application_candidates(rows: list[dict]) -> list[dict]:
    """Application items with a UNIQUE answer among `rows` (the station's specimens).

    Each: kind, fragment (the stem's predicate), answer_slug, basis (table field), detail.
    """
    out = []
    by_el: dict[str, list[dict]] = {}
    for r in rows:
        for el in ([r["ore_of"]] if r.get("ore_of") else []) + list(r.get("also_ore_of") or []):
            by_el.setdefault(el, []).append(r)
    for el, rs in by_el.items():
        if len(rs) == 1 and rs[0].get("ore_of") == el:
            out.append({"kind": "ore", "fragment": f"is mined mainly as an ore of {el}", "answer_slug": rs[0]["slug"],
                        "basis": f"ore_of={el}", "words": [el]})
    by_use: dict[str, list[dict]] = {}
    for r in rows:
        if r.get("primary_use") and certain(r, "use"):
            by_use.setdefault(r["primary_use"], []).append(r)
    for use, rs in by_use.items():
        if len(rs) == 1 and use in USE_PHRASES:
            out.append({"kind": "use", "fragment": USE_PHRASES[use], "answer_slug": rs[0]["slug"],
                        "basis": f"primary_use={use}", "words": []})
    by_env: dict[str, list[dict]] = {}
    for r in rows:
        for tag in r.get("env_tags", []):
            by_env.setdefault(tag, []).append(r)
    for tag, rs in by_env.items():
        if tag in ENV_PHRASES and len(rs) == 1:
            conflict = ENV_CONFLICTS.get(tag, set())
            if any(t in conflict for r in rows for t in r.get("env_tags", [])):
                continue
            out.append({"kind": "environment", "fragment": ENV_PHRASES[tag], "answer_slug": rs[0]["slug"],
                        "basis": f"env_tag={tag}", "words": []})
    return out


# --------------------------------------------------------------------------- photo-recall items

FAMILY_ACCEPT = {
    "carbonate": ["carbonate", "carbonates", "carbonate mineral", "carbonate group", "carbonate class"],
    "sulfide": ["sulfide", "sulfides", "sulphide", "sulfide mineral", "sulfide group"],
    "silicate": ["silicate", "silicates", "silicate mineral", "silicate group"],
    "oxide": ["oxide", "oxides", "oxide mineral", "oxides/hydroxides", "oxide/hydroxide"],
    "native element": ["native element", "native elements", "native", "native metal", "element"],
    "sulfate": ["sulfate", "sulfates", "sulphate", "sulfate mineral"],
    "phosphate": ["phosphate", "phosphates", "phosphate mineral"],
    "halide": ["halide", "halides", "halide mineral"],
    "borate": ["borate", "borates", "borate mineral"],
}

IGNEOUS_TEXTURE_TERM = {"coarse": "phaneritic", "fine": "aphanitic", "very_coarse": "pegmatitic", "glassy": "glassy"}
TEXTURE_ACCEPT = {
    "phaneritic": ["phaneritic", "coarse-grained", "coarse grained"],
    "aphanitic": ["aphanitic", "fine-grained", "fine grained"],
    "pegmatitic": ["pegmatitic"],
    "glassy": ["glassy", "vitreous", "glass"],
}


def texture_term(r: dict) -> str | None:
    if r["family"] != "igneous" or not certain(r, "grain") or r["axes"].get("pyroclastic"):
        return None
    if r["slug"] in ("pumice-igneous", "scoria"):      # vesicular: texture term is "vesicular"
        return None
    if r["axes"]["grain"] == "glassy" and r["slug"] != "obsidian-igneous":
        return None
    return IGNEOUS_TEXTURE_TERM[r["axes"]["grain"]]


def formula_variants(formula: str) -> list[str]:
    sub = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
    # subscript digits that follow a letter or ')' only
    uni, prev = [], ""
    for ch in formula:
        if ch.isdigit() and (prev.isalpha() or prev == ")"):
            uni.append(ch.translate(sub))
        else:
            uni.append(ch)
        prev = ch
    uni_s = "".join(uni)
    return sorted({formula, uni_s, formula.replace(" ", ""), uni_s.replace(" ", "")})


# Which separating property (see `distinguishing_properties`) each axis or recall field would
# reveal. A look-alike pair's ID items print that property as a test result, so an item keyed on
# the same property for the same station would hand over its answer and is skipped.
RANK_PROPERTY = {"hardness": "hardness", "specific_gravity": "specific_gravity", "silica": "composition",
                 "igneous_crystal_size": "texture", "sediment_grain_size": "grain_size",
                 "metamorphic_grade": "grade", "coal_rank": "coal_rank", "explosiveness": "composition"}
CLASS_PROPERTY = {"igneous_silica": "composition", "acid_reaction": "acid", "glass_scratch": "hardness",
                  "harder_than_quartz": "hardness", "streak": "streak", "luster": "luster", "magnetism": "magnetism",
                  "foliation": "foliation", "clast_size": "grain_size", "clast_roundness": "roundness",
                  "cleavage_count": "cleavage"}
RECALL_PROPERTY = {"streak": "streak", "cleavage_planes": "cleavage", "texture": "texture",
                   "clast_size": "grain_size"}


STREAK_ACCEPT = {
    "white": ["white", "colorless", "colourless", "none (white)"],
    "black": ["black", "greenish-black", "grayish-black", "greenish black", "dark gray", "dark grey"],
    "red": ["red", "red-brown", "reddish-brown", "reddish brown", "brownish-red", "red brown"],
    "yellow": ["yellow", "golden yellow", "golden-yellow", "orange-yellow"],
    "green": ["green", "light green", "pale green"],
    "blue": ["blue", "light blue", "pale blue"],
    "brown": ["brown", "yellow-brown", "yellowish-brown", "yellowish brown", "yellow brown"],
    "gray": ["gray", "grey", "lead-gray", "lead gray", "lead-grey"],
}
