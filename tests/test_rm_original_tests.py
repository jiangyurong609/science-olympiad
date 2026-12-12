"""Quality gates for the ORIGINAL Rocks and Minerals B station tests.

These read only committed files (the property table, the concept facts, the committed test spec,
the photo map, the media manifest): no network, no model, no gitignored data. The key oracle at
the bottom re-derives every key from the raw JSON with its own code, so it shares nothing with
`rm_axes` / `rm_station_generator` except the data.
"""
import hashlib
import itertools
import json
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TABLE = ROOT / "data" / "rocks_minerals" / "specimen_properties_2027.json"
FACTS = ROOT / "data" / "rocks_minerals" / "concept_facts_2027.json"
SPEC = ROOT / "data" / "review" / "rm-generated-stations" / "tests.json"
PHOTO_MAP = ROOT / "data" / "review" / "rm-generated-stations" / "photo_map.json"
MANIFEST = ROOT / "app" / "static" / "media" / "manifest.json"
LIBRARY = ROOT / "app" / "static" / "media" / "rocks-and-minerals"
ORIGINAL = ROOT / "app" / "static" / "media" / "rocks-and-minerals-b-original"
OPEN_LICENSE = re.compile(r"public domain|cc0|cc[- ]by", re.I)
RESTRICTED = re.compile(r"(?<![a-z])(nc|nd)(?![a-z])|non-?commercial|no[- ]?deriv", re.I)


# ----------------------------------------------------------------------------- fixtures

@pytest.fixture(scope="module")
def table():
    d = json.loads(TABLE.read_text())
    return {r["slug"]: r for r in d["rows"]}


@pytest.fixture(scope="module")
def spec():
    return json.loads(SPEC.read_text())


@pytest.fixture(scope="module")
def facts():
    return {f["id"]: f for f in json.loads(FACTS.read_text())["facts"]}


@pytest.fixture(scope="module")
def photo_map():
    return json.loads(PHOTO_MAP.read_text())


def norm(text) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9'/. ]+", " ", str(text).lower())).strip()


def all_items(spec):
    for t in spec["tests"]:
        for it in t["items"]:
            yield t, it


# ----------------------------------------------------------------------------- the table

def test_property_table_is_structurally_clean():
    from app.services import specimen_table
    assert specimen_table.validate() == []


def test_the_table_covers_exactly_the_150_listed_specimens(table):
    scope = json.loads((ROOT / "docs/season_2027/division_b_scope.json").read_text())
    ents = [e for e in next(x for x in scope["events"] if x["event"] == "Rocks and Minerals")["named_entities"]
            if e not in ("Bowen's Reaction Series", "2027 National Rocks and Minerals List")]
    assert len(ents) == 150
    assert sorted(r["list_name"] for r in table.values()) == sorted(ents)
    for slug, r in table.items():
        assert r["source"].strip(), slug


def test_uncertain_fields_exist_and_are_never_the_basis_of_a_graded_item(spec, table):
    fields_by_kind = {"rank": {"hardness": "mohs", "specific_gravity": "sg", "silica": "silica",
                               "igneous_crystal_size": "grain", "sediment_grain_size": "grain",
                               "metamorphic_grade": "foliation", "explosiveness": "silica"}}
    for t, it in all_items(spec):
        sp = it["spec"]
        if sp["kind"] == "rank":
            f = fields_by_kind["rank"].get(sp["axis"])
            if f:
                for s in sp["listed"]:
                    assert f not in table[s]["uncertain"], (it["label"], s, f)
        if sp["kind"] in ("classify_set", "classify_one"):
            f = {"igneous_silica": "silica", "foliation": "foliation", "acid_reaction": "acid", "luster": "metallic",
                 "streak": "streak_color", "mineral_family": "family", "rock_family": "family",
                 "sedimentary_origin": "origin", "cleavage_count": "cleavage_planes"}.get(sp["axis"])
            if f:
                for s in sp["listed"]:
                    assert f not in table[s]["uncertain"], (it["label"], s, f)


# ----------------------------------------------------------------------------- structure

def test_three_distinct_tests_each_with_eight_stations(spec):
    assert len(spec["tests"]) == 3
    titles = [t["title"] for t in spec["tests"]]
    assert len(set(titles)) == 3
    stems = [{it["stem"] for it in t["items"]} for t in spec["tests"]]
    assert len(stems[0] & stems[1] & stems[2]) < 25          # different tests, not one test three times
    for t in spec["tests"]:
        assert len(t["stations"]) == 8
        assert 100 <= t["profile"]["total_points"] <= 150
        assert t["duration_minutes"] == 50
        for st in t["stations"]:
            assert [sp["letter"] for sp in st["specimens"]] == list("ABCDE")


def test_each_test_has_hard_stations_with_lookalike_pairs_and_fair_hints(spec, table):
    for t in spec["tests"]:
        hard = [s for s in t["stations"] if s["tier"] == "hard"]
        assert len(hard) >= 2
        for st in hard:
            assert st["lookalike_pairs"], st["title"]
            for a, b in st["lookalike_pairs"]:
                assert b in table[a]["lookalikes"] or a in table[b]["lookalikes"]
            for slug in st["hints"]:
                ids = [i for i in t["items"] if i["station"] == st["number"] and i["kind"] == "identify"
                       and i["spec"]["specimen"] == slug]
                assert ids and "Test result:" in ids[0]["stem"], slug
        for st in t["stations"]:
            if st["tier"] != "hard":
                assert not st["lookalike_pairs"], "an easy/medium station must not hold a look-alike pair"


def test_profile_is_inside_the_target_bands(spec):
    from app.services import exam_profile
    for t in spec["tests"]:
        summary = exam_profile.summarize(t["items"])
        assert exam_profile.check_profile(summary) == [], t["test_id"]
        assert summary["total_points"] == pytest.approx(t["profile"]["total_points"])
        assert 0.30 <= summary["identification_point_share"] <= 0.50


def test_test_2_meets_the_official_identification_points_floor(spec):
    from app.services.exam_profile import summarize
    test = next(t for t in spec["tests"] if t["test_id"] == "rm-orig-b-2")
    summary = summarize(test["items"])
    assert summary["identification_point_share"] >= 0.30
    assert {i["spec"]["specimen"] for i in test["items"]
            if i["category"] == "identify" and i["points"] == 2.0} >= {"syenite", "willemite"}


def test_profile_is_close_to_the_measured_real_papers(spec):
    from app.services.exam_profile import MEASURED, summarize
    real = MEASURED["pooled_station_papers"]
    assert real["n_items"] == 356 and len(real["papers"]) == 3
    for t in spec["tests"]:
        s = summarize(t["items"])
        assert abs(s["avg_points_per_item"] - real["avg_points"]) <= 0.35
        assert abs(s["photo_share"] - real["photo_share"]) <= 0.12
        assert abs(s["free_response_share"] - real["free_response_share"]) <= 0.10
        for cat in ("identify", "classify", "explain", "application"):
            assert abs(s["category_share"][cat] - real["category_share"][cat]) <= 0.08, cat
        assert abs(s["category_share"]["recall"] - real["category_share"]["recall"]) <= 0.15
        # ranking is deliberately raised to one per station, so it is held to the Rickards 2026 level
        assert 0.04 <= s["category_share"]["rank"] <= 0.12
        assert s["category_count"].get("rank", 0) >= 6


def test_points_add_up_and_every_item_has_a_key(spec):
    for t in spec["tests"]:
        assert sum(float(i["points"]) for i in t["items"]) == pytest.approx(t["profile"]["total_points"])
        for it in t["items"]:
            assert it["points"] > 0
            if it["question_type"] == "single_choice":
                assert isinstance(it["correct_index"], int) and 0 <= it["correct_index"] < len(it["choices"])
            else:
                assert it["reference_answer"].strip()
                assert norm(it["reference_answer"]) in {norm(a) for a in it["accepted"]} or it["kind"] in (
                    "rank", "classify_set", "explain")
                assert it["rubric"].strip()


def test_the_committed_spec_is_exactly_what_the_generator_produces(spec):
    """No hand edits: re-running the generator reproduces every stem and key."""
    from app.services import rm_exam_assembler as asm
    from app.services.rm_station_generator import StationGenerator
    from app.services.specimen_table import load_rows
    assert spec["meta"]["table_sha256"] == hashlib.sha256(TABLE.read_bytes()).hexdigest()
    gen = StationGenerator(load_rows())
    prior = {}
    for committed, plan in zip(spec["tests"], asm.TEST_PLANS):
        fresh = asm.assemble_test(gen, plan, prior)
        for st in fresh["stations"]:
            for sp in st["specimens"]:
                prior[sp["slug"]] = prior.get(sp["slug"], 0) + 1
        key = lambda items: [(i["label"], i["stem"], i["reference_answer"], i["correct_index"], i["points"])
                             for i in items]
        assert key(fresh["items"]) == key(committed["items"]), plan["test_id"]


# ----------------------------------------------------------------------------- leaks

def _names(row) -> set:
    names = {row["list_name"].lower(), row["name"].lower(), *[a.lower() for a in row["accept"]]}
    base = re.sub(r"\s*\(.*?\)", "", row["list_name"]).strip().lower()
    names |= {base, *[p.strip() for p in base.split("/")]}
    for inner in re.findall(r"\(([^)]*)\)", row["list_name"]):
        if inner.strip().lower() not in {"igneous", "sedimentary", "metamorphic", "mica", "garnet", "halite",
                                         "massive gypsum", "crystalline gypsum", "fibrous gypsum"}:
            names.add(inner.strip().lower())
    return {n for n in names if len(n) >= 3}


def test_no_stem_or_choice_names_a_specimen_used_anywhere_in_the_same_test(spec, table):
    for t in spec["tests"]:
        used = {sp["slug"] for st in t["stations"] for sp in st["specimens"]}
        for it in t["items"]:
            hay = " " + norm(it["stem"] + " " + " ".join(it["choices"])) + " "
            for slug in used:
                for name in _names(table[slug]):
                    assert f" {norm(name)} " not in hay, (t["test_id"], it["label"], name, it["stem"])


def test_every_specimen_item_needs_its_photo(spec):
    for t, it in all_items(spec):
        refs = set(re.findall(r"\b(\d+[A-E])\b", it["stem"]))
        shown = {a["specimen_label"] for a in it["assets"]}
        if it["kind"] == "identify":
            assert len(it["assets"]) == 1 and it["assets"][0]["specimen_label"] == it["label"]
        if it["kind"] != "recall_concept":
            assert shown, (it["label"], "specimen item without a photo")
            assert refs <= shown | set(), (it["label"], refs - shown)
        else:
            assert not it["assets"] and not refs


def test_a_specimen_appears_once_per_test_and_never_with_its_own_variety(spec, table):
    for t in spec["tests"]:
        slugs = [sp["slug"] for st in t["stations"] for sp in st["specimens"]]
        assert len(slugs) == len(set(slugs)) == 40
        for st in t["stations"]:
            roots = [table[sp["slug"]]["root"] for sp in st["specimens"]]
            assert len(roots) == len(set(roots)), st["title"]
            for sp in st["specimens"]:
                assert table[sp["slug"]]["usable"], sp["slug"]


# ----------------------------------------------------------------------------- photos

def _tracked() -> set:
    try:
        out = subprocess.run(["git", "ls-files", "app/static/media/rocks-and-minerals-b-original"],
                             cwd=ROOT, capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("git is not available")
    return set(out.split())


def test_every_served_photo_is_a_tracked_byte_copy_of_an_open_licensed_library_photo(spec, photo_map):
    manifest = {m["slug"]: m for m in json.loads(MANIFEST.read_text())["rocks-and-minerals"]}
    tracked = _tracked()
    served = {a["url"] for _, it in all_items(spec) for a in it["assets"]}
    by_url = {p["url"]: (slug, p) for slug, p in photo_map.items()}
    assert served and served <= set(by_url)
    for url in served:
        slug, p = by_url[url]
        rel = "app" + url
        assert rel in tracked, f"{rel} is not in git ls-files"
        f = ROOT / rel
        assert hashlib.sha256(f.read_bytes()).hexdigest() == p["sha256"]
        assert hashlib.sha256((LIBRARY / f"{slug}.jpg").read_bytes()).hexdigest() == p["sha256"]
        assert f.name == p["sha256"][:20] + ".jpg"
        m = manifest[slug]
        assert OPEN_LICENSE.search(m["license"]) and not RESTRICTED.search(m["license"]), (slug, m["license"])
        assert p["license"] == m["license"] and p["attribution"] == m["attribution"]
        assert p["attribution"].strip()


def test_served_photos_do_not_give_the_answer_away(spec, table, photo_map):
    for t, it in all_items(spec):
        for a in it["assets"]:
            assert re.fullmatch(r"/static/media/rocks-and-minerals-b-original/[0-9a-f]{20}\.jpg", a["url"])
            assert re.fullmatch(r"Specimen \d[A-E]", a["alt"])
            assert "source_url" not in a and "title" not in a
            slug = next(s for s, p in photo_map.items() if p["url"] == a["url"])
            cap = norm(a["attribution"] + " " + a["alt"])
            for name in _names(table[slug]):
                assert f" {norm(name)} " not in f" {cap} ", (slug, name, a["attribution"])


def test_the_hash_map_is_not_publicly_served():
    assert "static" not in PHOTO_MAP.relative_to(ROOT).parts and PHOTO_MAP.relative_to(ROOT).parts[0] == "data"
    assert ORIGINAL.is_dir()
    assert not any(p.name == "photo_map.json" for p in ORIGINAL.iterdir())


# ----------------------------------------------------------------------------- generator refusals

def _row(**kw):
    base = {"slug": "x", "kind": "mineral", "list_name": "X", "family": "silicate", "uncertain": [],
            "mohs": [7, 7], "sg": [2.65, 2.65], "axes": {}, "lookalikes": [], "root": "x", "usable": True,
            "accept": ["x"], "name": "X", "group_row": False}
    base.update(kw)
    return base


def test_ranking_refuses_ties_and_missing_or_uncertain_data():
    from app.services import rm_axes as ax
    hard = ax.RANK_AXES["hardness"]
    a, b = _row(slug="a", list_name="A", mohs=[6, 6]), _row(slug="b", list_name="B", mohs=[6, 6.5])
    res = ax.rank_ascending(hard, [a, b])
    assert not res.ok and "tie" in res.problems[0]                    # orthoclase vs pyrite
    c = _row(slug="c", list_name="C", mohs=[3, 3])
    assert ax.rank_ascending(hard, [c, a]).order == ["c", "a"]
    wide = _row(slug="w", list_name="W", mohs=[2, 6.5])
    assert not ax.rank_ascending(hard, [wide, _row(slug="m", list_name="M", mohs=[4, 4]), a]).ok   # swallowed range
    unc = _row(slug="u", list_name="U", mohs=[5, 6], uncertain=["mohs"])
    res = ax.rank_ascending(hard, [c, unc])
    assert not res.ok and "missing or uncertain" in res.problems[0]
    gr = _row(kind="rock", family="igneous", axes={"setting": "intrusive", "silica": "felsic", "grain": "coarse"})
    rh = dict(gr, slug="r", list_name="R", axes={"setting": "extrusive", "silica": "felsic", "grain": "fine"})
    res = ax.rank_ascending(ax.RANK_AXES["silica"], [gr, rh])        # granite vs rhyolite
    assert not res.ok and "both felsic" in res.problems[0]


def test_real_table_ties_are_refused_not_ranked(table):
    from app.services import rm_axes as ax
    rows = [table["pyrite"], table["orthoclase-feldspar"]]
    assert not ax.rank_ascending(ax.RANK_AXES["hardness"], rows).ok
    assert not ax.rank_ascending(ax.RANK_AXES["silica"], [table["granite-igneous"], table["obsidian-igneous"]]).ok
    assert not ax.rank_ascending(ax.RANK_AXES["hardness"], [table["hematite"], table["talc"]]).ok   # uncertain mohs
    assert ax.rank_ascending(ax.RANK_AXES["hardness"], [table[s] for s in ("talc", "gypsum", "calcite", "fluorite",
                                                                            "apatite", "orthoclase-feldspar", "quartz",
                                                                            "topaz", "corundum", "diamond")]).ok


def test_a_pair_with_no_separating_property_is_refused(table):
    from app.services import rm_axes as ax
    assert ax.distinguishing_properties(table["actinolite"], table["tremolite"]) == []
    props = ax.distinguishing_properties(table["calcite"], table["dolomite"])
    assert {p["key"] for p in props} >= {"acid", "hardness"}


# ----------------------------------------------------------------------------- the key oracle
# Independent re-derivation. Written against the raw JSON only.

SILICA_ORDER = ["ultramafic", "mafic", "intermediate", "felsic"]
IGN_GRAIN = ["glassy", "fine", "coarse", "very_coarse"]
SED_GRAIN = ["mud", "sand", "gravel"]


def _o_interval(r, f):
    return None if (f in r["uncertain"] or r.get(f) is None) else tuple(r[f])


def _o_rank_value(axis, r):
    ax_ = r.get("axes") or {}
    if axis == "hardness":
        return _o_interval(r, "mohs")
    if axis == "specific_gravity":
        return _o_interval(r, "sg")
    if axis == "silica":
        return SILICA_ORDER.index(ax_["silica"]) if r["kind"] == "rock" and r["family"] == "igneous" and "silica" not in r["uncertain"] else None
    if axis == "explosiveness":
        ok = r["kind"] == "rock" and r["family"] == "igneous" and ax_["setting"] == "extrusive" and "silica" not in r["uncertain"] and not ax_.get("pyroclastic")
        return SILICA_ORDER.index(ax_["silica"]) if ok else None
    if axis == "igneous_crystal_size":
        return IGN_GRAIN.index(ax_["grain"]) if r["family"] == "igneous" else None
    if axis == "sediment_grain_size":
        return SED_GRAIN.index(ax_["grain"]) if r["family"] == "sedimentary" and ax_["origin"] == "clastic" else None
    if axis == "metamorphic_grade":
        return ax_.get("grade") if r["family"] == "metamorphic" and ax_["foliation"] == "foliated" else None
    if axis == "coal_rank":
        return ax_.get("coal_rank")
    raise AssertionError(axis)


def _o_rank(axis, rows):
    vals = [(r["slug"], _o_rank_value(axis, r)) for r in rows]
    assert all(v is not None for _, v in vals), "ranked a specimen without usable data"
    if isinstance(vals[0][1], tuple):
        vals.sort(key=lambda sv: sv[1])
        for (_, a), (_, b) in itertools.combinations(vals, 2):
            assert a[1] < b[0], "overlapping ranges are a tie"
    else:
        vals.sort(key=lambda sv: sv[1])
        assert len({v for _, v in vals}) == len(vals), "a tie"
    return [s for s, _ in vals]


def _o_class_value(axis, r):
    ax_ = r.get("axes") or {}
    rock = r["kind"] == "rock"
    unc = r["uncertain"]
    if axis == "igneous_setting":
        return ax_["setting"] if r["family"] == "igneous" else None
    if axis == "igneous_silica":
        return ax_["silica"] if r["family"] == "igneous" and ax_["silica"] in ("felsic", "mafic") and "silica" not in unc else None
    if axis == "rock_family":
        return r["family"] if rock and "family" not in unc else None
    if axis == "sedimentary_origin":
        return ax_["origin"] if r["family"] == "sedimentary" and "origin" not in unc else None
    if axis == "foliation":
        return ax_["foliation"] if r["family"] == "metamorphic" and "foliation" not in unc else None
    if axis == "mineral_family":
        ok = (not rock and r["kind"] == "mineral" and not r["group_row"] and "family" not in unc
              and r["family"] in ("native element", "sulfide", "oxide", "halide", "carbonate", "sulfate", "phosphate", "borate", "silicate"))
        return r["family"] if ok else None
    if axis == "luster":
        return r["metallic"] if not rock and "metallic" not in unc and r["metallic"] in ("metallic", "non_metallic") else None
    if axis == "acid_reaction":
        if "acid" in unc or (rock and r["family"] == "igneous"):
            return None
        return "fizzes" if r["acid"] == "strong" else "no_fizz"
    if axis == "glass_scratch":
        m = _o_interval(r, "mohs")
        return None if m is None else ("scratches" if m[0] > 5.5 else "does_not" if m[1] < 5.5 else None)
    if axis == "harder_than_quartz":
        m = _o_interval(r, "mohs")
        return None if (m is None or rock) else ("yes" if m[0] > 7 else "no" if m[1] <= 7 else None)
    if axis == "cleavage_count":
        return None if rock or "cleavage_planes" in unc or r["cleavage_planes"] is None else r["cleavage_planes"]
    if axis == "streak":
        c = r["streak_color"]
        return c if not rock and "streak_color" not in unc and c in ("white", "black", "red", "yellow", "green", "blue", "brown", "gray") else None
    if axis == "magnetism":
        return None if rock else ("magnetic" if r.get("magnetic") else "not")
    if axis == "clast_size":
        return ax_["grain"] if r["family"] == "sedimentary" and ax_["origin"] == "clastic" and ax_["grain"] in ("gravel", "sand") else None
    if axis == "clast_roundness":
        p = (r.get("props") or {}).get("roundness")
        return p if r["family"] == "sedimentary" and ax_["origin"] == "clastic" and p in ("rounded", "angular") else None
    raise AssertionError(axis)


def _o_separates(key, a, b) -> bool:
    ra, rb = a.get("axes") or {}, b.get("axes") or {}

    def disjoint(x, y):
        return x is not None and y is not None and (x[1] < y[0] or y[1] < x[0])
    if key == "acid":
        return a["acid"] != b["acid"] and "acid" not in a["uncertain"] + b["uncertain"] and \
            (a["acid"] == "strong") != (b["acid"] == "strong")
    if key == "hardness":
        return disjoint(_o_interval(a, "mohs"), _o_interval(b, "mohs"))
    if key == "specific_gravity":
        return disjoint(_o_interval(a, "sg"), _o_interval(b, "sg"))
    if key == "cleavage":
        pa, pb = a.get("cleavage_planes"), b.get("cleavage_planes")
        return pa is not None and pb is not None and pa != pb and "cleavage_planes" not in a["uncertain"] + b["uncertain"]
    if key == "cleavage_angle":
        return bool(a.get("cleavage_angle")) and bool(b.get("cleavage_angle")) and a["cleavage_angle"] != b["cleavage_angle"]
    if key == "streak":
        return a["streak_color"] != b["streak_color"] and "streak_color" not in a["uncertain"] + b["uncertain"]
    if key == "luster":
        return a["metallic"] != b["metallic"] and "metallic" not in a["uncertain"] + b["uncertain"] \
            and "submetallic" not in (a["metallic"], b["metallic"])
    if key == "magnetism":
        return bool(a.get("magnetic")) != bool(b.get("magnetic"))
    if key == "texture":
        return ra["grain"] != rb["grain"]
    if key == "composition":
        return "silica" not in a["uncertain"] + b["uncertain"] and ra["silica"] != rb["silica"]
    if key == "grain_size":
        return ra["grain"] != rb["grain"] and ra["grain"] != "na"
    if key == "roundness":
        pa, pb = (a.get("props") or {}).get("roundness"), (b.get("props") or {}).get("roundness")
        return bool(pa and pb and pa != pb)
    if key == "grain_composition":
        pa, pb = (a.get("props") or {}).get("main_grains"), (b.get("props") or {}).get("main_grains")
        return bool(pa and pb and pa != pb)
    if key == "foliation":
        return ra["foliation"] != rb["foliation"] and "foliation" not in a["uncertain"] + b["uncertain"]
    if key == "grade":
        return bool(ra.get("grade")) and bool(rb.get("grade")) and ra["grade"] != rb["grade"]
    if key == "coal_rank":
        return bool(ra.get("coal_rank")) and bool(rb.get("coal_rank")) and ra["coal_rank"] != rb["coal_rank"]
    if key == "color_luster":
        pa, pb = (a.get("props") or {}).get("color_luster"), (b.get("props") or {}).get("color_luster")
        return bool(pa and pb and pa != pb)
    raise AssertionError(key)


LABEL_FOR_KEY = {"acid": "reaction to dilute hydrochloric acid", "hardness": "hardness", "cleavage": "cleavage",
                 "cleavage_angle": "cleavage angles", "streak": "streak", "luster": "luster",
                 "specific_gravity": "specific gravity", "magnetism": "magnetism", "texture": "crystal size",
                 "composition": "composition", "grain_size": "grain size", "roundness": "grain roundedness",
                 "grain_composition": "grain composition", "foliation": "foliation",
                 "grade": "metamorphic grade / grain coarseness", "coal_rank": "coal rank (carbon content)",
                 "color_luster": "color and luster"}

APPLICATION_FIELDS = {"ore_of": "ore_of", "primary_use": "primary_use"}


def _o_ref_name(r):
    return re.sub(r"\s*\(.*?\)", "", r["list_name"]).strip().split("/")[0].strip().replace(" Group", "")


def _o_recall(field, r):
    if field == "family":
        assert r["kind"] == "mineral" and not r["group_row"] and "family" not in r["uncertain"]
        return r["family"]
    if field == "formula":
        assert r["formula_simple"] and "formula" not in r["uncertain"]
        return r["formula"]
    if field == "streak":
        assert "streak_color" not in r["uncertain"]
        return r["streak_color"]
    if field == "cleavage_planes":
        assert "cleavage_planes" not in r["uncertain"] and r["cleavage_planes"] is not None
        return str(r["cleavage_planes"])
    if field == "texture":
        return {"coarse": "phaneritic", "fine": "aphanitic", "very_coarse": "pegmatitic", "glassy": "glassy"}[r["axes"]["grain"]]
    if field == "clast_size":
        return r["axes"]["grain"]
    if field == "metamorphic_to":
        return None
    raise AssertionError(field)


def test_every_key_is_rederived_from_the_table_by_an_independent_path(spec, table, facts):
    counts = {}
    for t in spec["tests"]:
        letters = {sp["slug"]: sp["label"] for st in t["stations"] for sp in st["specimens"]}
        for it in t["items"]:
            sp, kind = it["spec"], it["kind"]
            counts[kind] = counts.get(kind, 0) + 1
            assert sp["kind"] == kind
            lab = lambda s: letters[s]
            if kind == "identify":
                r = table[sp["specimen"]]
                assert it["label"] == lab(sp["specimen"])
                assert norm(_o_ref_name(r)) in {norm(a) for a in it["accepted"]}
                assert {norm(a) for a in it["accepted"]} <= {norm(n) for n in r["accept"]} | {norm(_o_ref_name(r))}
                assert r["usable"]
            elif kind in ("classify_set", "classify_one"):
                vals = {s: _o_class_value(sp["axis"], table[s]) for s in sp["listed"]}
                assert all(v is not None for v in vals.values()), (it["label"], vals)
                members = [s for s in sp["listed"] if vals[s] == sp["value"]]
                assert members and len(members) < len(sp["listed"])
                if kind == "classify_set":
                    assert it["reference_answer"] == ", ".join(lab(s) for s in members)
                    assert 1 <= len(members) <= 3
                    for perm in itertools.permutations(members):
                        assert ", ".join(lab(s) for s in perm).lower() in {a.lower() for a in it["accepted"]}
                else:
                    assert len(members) == 1
                    assert it["choices"][it["correct_index"]] == f"Specimen {lab(members[0])}"
                    assert [c for c in it["choices"]] == [f"Specimen {lab(s)}" for s in sp["listed"]]
            elif kind == "rank":
                order = _o_rank(sp["axis"], [table[s] for s in sp["listed"]])
                if sp["direction"] == "decreasing":
                    order = order[::-1]
                assert 3 <= len(order) <= 5
                assert it["reference_answer"] == ", ".join(lab(s) for s in order)
                assert ", ".join(lab(s) for s in order).lower() in {a.lower() for a in it["accepted"]}
                assert sp["answer"] == order
            elif kind == "explain":
                a, b = table[sp["a"]], table[sp["b"]]
                assert sp["valid_keys"] and sp["primary_key"] == sp["valid_keys"][0]
                for k in sp["valid_keys"]:
                    assert _o_separates(k, a, b), (it["label"], k)
                assert it["reference_answer"] == LABEL_FOR_KEY[sp["primary_key"]]
                if sp["excluded_key"]:
                    assert sp["excluded_key"] not in sp["valid_keys"]
                    assert _o_separates(sp["excluded_key"], a, b)
            elif kind == "application":
                field, _, value = sp["basis"].partition("=")
                listed = [table[s] for s in sp["listed"]]
                if field == "ore_of":
                    hits = [r["slug"] for r in listed if value in ([r.get("ore_of")] + list(r.get("also_ore_of") or []))]
                elif field == "primary_use":
                    hits = [r["slug"] for r in listed if r.get("primary_use") == value and "use" not in r["uncertain"]]
                else:
                    assert field == "env_tag"
                    hits = [r["slug"] for r in listed if value in r.get("env_tags", [])]
                    if value == "acid_mine_drainage":
                        assert not any("acid_mine_drainage_minor" in r.get("env_tags", []) for r in listed)
                assert hits == [sp["answer"]], (it["label"], hits)
                assert it["reference_answer"] == lab(sp["answer"])
            elif kind == "recall_photo":
                r = table[sp["specimen"]]
                f = sp["field"]
                if f == "metamorphic_to":
                    target = table[r["axes"]["metamorphic_to"]]
                    assert "family" not in r["uncertain"]
                    expect = _o_ref_name(target)
                else:
                    expect = _o_recall(f, r)
                assert it["reference_answer"] == expect, (it["label"], it["reference_answer"], expect)
                assert it["stem"].startswith(f"Specimen {lab(sp['specimen'])}:")
            elif kind == "recall_concept":
                fct = facts[sp["fact_id"]]
                assert it["reference_answer"] == fct["answer"] and it["stem"] == fct["question"]
                assert norm(fct["answer"]) in {norm(a) for a in fct["accepted"]}
            else:
                raise AssertionError(kind)
    assert set(counts) == {"identify", "classify_set", "classify_one", "rank", "explain", "application",
                           "recall_photo", "recall_concept"}


def test_no_item_gives_its_answer_away_through_a_lookalike_hint(spec):
    prop_for_axis = {"hardness": "hardness", "glass_scratch": "hardness", "harder_than_quartz": "hardness",
                     "specific_gravity": "specific_gravity", "acid_reaction": "acid", "streak": "streak",
                     "luster": "luster", "magnetism": "magnetism", "foliation": "foliation",
                     "cleavage_count": "cleavage", "igneous_silica": "composition", "silica": "composition",
                     "explosiveness": "composition", "igneous_crystal_size": "texture",
                     "sediment_grain_size": "grain_size", "clast_size": "grain_size", "clast_roundness": "roundness",
                     "metamorphic_grade": "grade"}
    hint_words = {"hardness": "Mohs hardness", "specific_gravity": "specific gravity", "acid": "HCl",
                  "streak": "streak", "grade": "metamorphic grade", "composition": "composition",
                  "roundness": "clasts", "cleavage": "cleavage"}
    for t in spec["tests"]:
        for st in t["stations"]:
            if not st["hints"]:
                continue
            hinted_text = " ".join(i["stem"] for i in t["items"] if i["station"] == st["number"]
                                   and i["kind"] == "identify" and "Test result" in i["stem"])
            shown = {k for k, w in hint_words.items() if w.lower() in hinted_text.lower()}
            for i in t["items"]:
                if i["station"] != st["number"] or i["kind"] in ("identify", "recall_concept"):
                    continue
                axis = i["spec"].get("axis")
                if i["kind"] in ("rank", "classify_set", "classify_one") and axis in prop_for_axis:
                    assert prop_for_axis[axis] not in shown, (t["test_id"], i["label"], axis, hinted_text)


# ----------------------------------------------------------------------------- load into a database

def _event(db):
    from app.models.entities import Event
    e = Event(slug="rocks-and-minerals-b", name="Rocks and Minerals", division="B", season=2026)
    db.add(e)
    db.flush()
    return e


def test_loading_creates_unpublished_unreviewed_original_exams(spec, photo_map):
    from app.core.database import SessionLocal
    from app.models.entities import Exam, ExamItem, Question
    from app.services import rm_exam_loader as loader
    from app.services import student_visibility as sv
    from app.services.exam_profile import MEASURED  # noqa: F401  (profile module imports cleanly)
    from app.services.scoring import is_gradeable
    from app.api.routes import RELEASE_LABELS
    from app.services.mock_exam import POOL_IMPORT_KINDS

    assert loader.IMPORT_KIND not in POOL_IMPORT_KINDS
    assert loader.RELEASE_CLASS in RELEASE_LABELS and loader.RELEASE_CLASS not in ("past_test", "imported_practice",
                                                                                    "reviewed_practice")
    test = spec["tests"][0]
    with SessionLocal() as db:
        event = _event(db)
        res = loader.load_test(db, event, test, spec["meta"])
        db.commit()
        assert res["action"] == "created_unpublished" and res["published"] is False
        exam = db.get(Exam, res["exam_id"])
        assert exam.published is False
        assert exam.disposition == sv.classify_exam(db, exam)             # stored as the classifier says
        assert exam.disposition != sv.DISPOSITION_IMPORTED_PRACTICE
        assert sv.can_start_new_attempt(db, exam)[0] is False            # unpublished, and unreviewed
        items = db.query(ExamItem).filter(ExamItem.exam_id == exam.id).order_by(ExamItem.position).all()
        assert len(items) == len(test["items"]) == res["items"]
        qs = {q.id: q for q in db.query(Question).filter(Question.event_id == event.id).all()}
        assert res["points"] == pytest.approx(test["profile"]["total_points"])
        for it, rec in zip(items, sorted(test["items"], key=lambda i: i["position"])):
            q = qs[it.question_id]
            assert q.status == "draft" and not q.validation_report
            prov = q.generation_provenance
            assert prov["import_kind"] == "generated_original_station" and prov["original"] is True
            assert prov["table_sha256"] == spec["meta"]["table_sha256"]
            assert prov["item_spec"] == rec["spec"]
            assert prov["topic"] == "rocks-and-minerals-2027-national-list" and prov["topic_tags"][0] == rec["theme"]
            assert is_gradeable(q.question_type, q.answer_spec)
            assert it.snapshot["assets"] == rec["assets"] and it.snapshot["stem"] == rec["stem"]
            for a in it.snapshot["assets"]:
                assert (ROOT / ("app" + a["url"])).is_file()
        assert exam.blueprint["topic"] == "rocks-and-minerals-2027-national-list" and exam.blueprint["season_fit"] == "2027"
        meta = exam.blueprint["generated_original"]
        assert set(meta["photo_credits"]) == {sp["slug"] for st in test["stations"] for sp in st["specimens"]}
        # idempotent, and rollback is retire (unpublished stays unpublished, nothing deleted)
        again = loader.load_test(db, event, test, spec["meta"])
        assert again["action"] == "skipped_exists"
        gone = loader.retire_test(db, event, test["test_id"])
        db.commit()
        assert gone["retired"] == [exam.id]
        assert db.get(Exam, exam.id).blueprint["retired"] is True and db.get(Exam, exam.id).published is False


# ----------------------------------------------------------------------------- the CLI's safety rails

def test_cli_refuses_a_prod_write_without_the_double_opt_in(monkeypatch, capsys):
    from scripts import build_rm_original_tests as cli
    monkeypatch.delenv("SOPLAT_PROD_WRITE", raising=False)
    assert cli.main(["load", "--target", "prod-unpublished", "--event-id", "61", "--apply"]) == 2
    assert cli.main(["load", "--target", "prod-unpublished"]) == 2
    assert cli.main(["load", "--db-url", "postgresql://x/y"]) == 2
    # a prod apply with the double opt-in but no (or a sqlite) DATABASE_URL must not fall back to the local file
    monkeypatch.setenv("SOPLAT_PROD_WRITE", "1")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert cli.main(["load", "--target", "prod-unpublished", "--event-id", "61", "--apply"]) == 2
    monkeypatch.setenv("DATABASE_URL", "sqlite:///./science_olympiad.db")
    assert cli.main(["load", "--target", "prod-unpublished", "--event-id", "61", "--apply"]) == 2
    monkeypatch.delenv("SOPLAT_PROD_WRITE", raising=False)
    capsys.readouterr()
    assert cli.main(["load", "--target", "prod-unpublished", "--event-id", "61"]) == 0       # dry run
    assert "PROD DRY-RUN (nothing written)" in capsys.readouterr().out


# ----------------------------------------------------------------------------- cross-item giveaways

def _words(text) -> list:
    return norm(text).split()


def test_no_stem_prints_the_answer_of_another_item_in_the_test(spec, facts):
    """A no-photo fact must not be spoiled by (or spoil) any other item of the same test."""
    for t in spec["tests"]:
        for it in t["items"]:
            if it["kind"] != "recall_concept":
                continue
            fact = facts[it["spec"]["fact_id"]]
            answers = {norm(a) for a in fact["accepted"] if len(a) >= 3 and not re.fullmatch(r"[\d. ]+", norm(a))}
            for other in t["items"]:
                if other is it:
                    continue
                hay_words = _words(other["stem"] + " " + " ".join(other["choices"]))
                hay = " " + " ".join(hay_words) + " "
                for a in answers:
                    assert f" {a} " not in hay, (t["test_id"], it["stem"], "answer printed in", other["stem"])
                    if " " not in a and len(a) >= 7:
                        root = a[:-2]
                        assert not any(w.startswith(root) for w in hay_words), (it["stem"], a, other["stem"])
                for term in fact.get("giveaway_terms", []):
                    assert not re.search(r"\b" + re.escape(term.lower()), other["stem"].lower()), (it["stem"], term, other["stem"])
                if other["kind"] != "classify_one":
                    assert norm(other["reference_answer"]) not in answers, (it["stem"], other["stem"])


def test_recall_stems_do_not_list_their_answer_among_examples(spec):
    for t, it in all_items(spec):
        if it["kind"] == "recall_photo":
            assert "for example" not in it["stem"].lower() and "answer " not in it["stem"].lower(), it["stem"]


def test_a_hard_pair_explain_item_does_not_accept_the_property_already_given_as_a_hint(spec):
    synonyms = {"acid": ["acid test", "acid reaction", "reaction to acid", "hcl test", "effervescence", "fizz test",
                         "reaction to hcl", "reactivity with acid", "reaction to dilute hydrochloric acid"],
                "hardness": ["hardness", "mohs hardness", "scratch test", "relative hardness", "hardness test", "scratch hardness"],
                "specific_gravity": ["specific gravity", "density", "heft", "relative density"],
                "cleavage": ["cleavage", "cleavage planes", "cleavage directions", "cleavage angles", "cleavage angle"],
                "cleavage_angle": ["cleavage", "cleavage planes", "cleavage directions", "cleavage angles", "cleavage angle"],
                "streak": ["streak", "streak color", "streak test"], "luster": ["luster", "lustre"],
                "roundness": ["grain roundedness", "roundness", "angularity"],
                "composition": ["composition", "silica content", "mineral composition"],
                "texture": ["crystal size", "grain size", "texture"], "grade": ["grain size", "metamorphic grade", "coarseness"],
                "color_luster": ["color and luster", "color", "luster"]}
    seen = 0
    for t, it in all_items(spec):
        if it["kind"] == "explain" and it["spec"]["excluded_key"]:
            seen += 1
            acc = {norm(a) for a in it["accepted"]}
            for word in synonyms[it["spec"]["excluded_key"]]:
                assert norm(word) not in acc, (t["test_id"], it["label"], word)
            assert norm(it["reference_answer"]) in acc
    assert seen >= 1
