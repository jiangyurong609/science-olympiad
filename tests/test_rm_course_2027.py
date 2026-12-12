"""Rocks and Minerals B 2027 photo-lab course: lessons, Speed-ID / Station labs, loader, prod importer.

The keys in the lessons are computed from the property table by `app/services/rm_course.py`. These tests
re-derive every one of them from the raw JSON with their own code (nothing imported from `rm_axes` or
`rm_course`), so a bug in the builder cannot also be in the check.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TABLE = ROOT / "data" / "rocks_minerals" / "specimen_properties_2027.json"
MANIFEST = ROOT / "app" / "static" / "media" / "manifest.json"
SPEC_DIR = ROOT / "data" / "review" / "rm-course-2027"
COURSE = json.loads((SPEC_DIR / "course.json").read_text())
PRACTICE = json.loads((SPEC_DIR / "practice.json").read_text())
PHOTO_MAP = json.loads((SPEC_DIR / "practice_photo_map.json").read_text())
ROWS = {r["slug"]: r for r in json.loads(TABLE.read_text())["rows"]}
LIB = {m["slug"]: m for m in json.loads(MANIFEST.read_text())["rocks-and-minerals"]}


@pytest.fixture(autouse=True)
def reset_db():
    """Override the suite's autouse database reset: nothing here uses the shared test database (the loader
    tests build their own temporary sqlite file), and sharing it makes this module collide with any other
    test run in progress."""
    yield


_TRACKED: set[str] | None = None


def tracked(path: str) -> bool:
    """In the git index or HEAD (one `git ls-files` for the whole module, not one per photo)."""
    global _TRACKED
    if _TRACKED is None:
        out = subprocess.run(["git", "ls-files", "app/static/media/rocks-and-minerals", "app/static/media/rocks-and-minerals-b-practice"],
                             cwd=ROOT, capture_output=True, text=True, check=True)
        _TRACKED = set(out.stdout.splitlines())
    return path in _TRACKED


CONTESTED = json.loads((SPEC_DIR / "contested_fields.json").read_text())["fields"]


def certain(row, field):
    """Not in the row's `uncertain` list and not contested by the independent verifier."""
    return field not in (row.get("uncertain") or []) and field not in CONTESTED.get(row["slug"], {})


def name(row):
    return row["list_name"]


def lessons():
    return COURSE["lessons"]


def checkpoints():
    return [(l["slug"], b) for l in lessons() for b in l["blocks"] if b["type"] == "checkpoint"]


# --------------------------------------------------------------------------- coverage

def test_spec_matches_the_property_table_and_the_builder():
    from app.services import rm_course
    assert COURSE["table_sha256"] == rm_course.table_sha256()
    rebuilt = rm_course.build_course()
    assert json.dumps(rebuilt, sort_keys=True) == json.dumps(COURSE, sort_keys=True), \
        "course.json is stale: run `python -m scripts.build_rm_course_2027 generate` and review the diff"


def test_every_one_of_the_150_specimens_is_in_exactly_one_home_lesson_with_its_photo():
    assert len(ROWS) == 150
    homes: dict[str, list[str]] = {}
    for l in lessons():
        assert l["specimens"], l["slug"]
        for s in l["specimens"]:
            homes.setdefault(s, []).append(l["slug"])
    assert set(homes) == set(ROWS)
    assert all(len(v) == 1 for v in homes.values()), {s: v for s, v in homes.items() if len(v) > 1}
    for l in lessons():
        shown = {img["slug"]: img for b in l["blocks"] if b["type"] == "image_gallery" for img in b["images"]}
        assert set(shown) == set(l["specimens"]), (l["slug"], set(l["specimens"]) ^ set(shown))
        for s, img in shown.items():
            assert img["url"] == LIB[s]["url"] and img["label"] == name(ROWS[s])


def test_lesson_photos_are_tracked_open_licensed_and_credited_in_the_block():
    allowed = re.compile(r"^(CC BY(-SA)? \d\.\d( [a-z]{2})?|CC BY-SA 1\.0|CC0|Public domain)$")
    for l in lessons():
        for b in l["blocks"]:
            if b["type"] != "image_gallery":
                continue
            for img in b["images"]:
                m = LIB[img["slug"]]
                path = "app/static/media/rocks-and-minerals/" + img["slug"] + ".jpg"
                assert (ROOT / path).exists() and tracked(path), path
                assert img["license"] == m["license"] and allowed.match(img["license"]), (img["slug"], img["license"])
                assert "NC" not in img["license"].split() and not re.search(r"\bND\b", img["license"])
                assert img["attribution"].strip() and img["attribution"] != "Photo:", img["slug"]
                assert img["alt"].strip() and "for identification" not in img["alt"].lower()
                assert "\n" not in img["attribution"] and "http" not in img["attribution"]


def test_unusable_photos_are_shown_with_an_honest_caption_and_never_made_id_items():
    for s, r in ROWS.items():
        if r["usable"]:
            continue
        img = next(i for l in lessons() for b in l["blocks"] if b["type"] == "image_gallery"
                   for i in b["images"] if i["slug"] == s)
        assert img["note"].strip(), s
        assert s not in {rec["slug"] for rec in PHOTO_MAP.values()}, s


# --------------------------------------------------------------------------- shape of a lesson

def test_every_lesson_has_the_five_parts_the_task_asks_for():
    for l in lessons():
        types = [b["type"] for b in l["blocks"]]
        assert types[0] == "opening" and types[-1] == "summary", l["slug"]
        assert "image_gallery" in types
        cards = [b for b in l["blocks"] if b["type"] == "property_cards"]
        assert any("side by side" in b["heading"] for b in cards), l["slug"]          # the comparison table
        assert any("Look-alike" in b["heading"] for b in cards), l["slug"]
        assert any(b["type"] == "steps" and "station" in b["heading"] for b in l["blocks"]), l["slug"]
        cps = [b for b in l["blocks"] if b["type"] == "checkpoint"]
        assert len(cps) >= 3 and any(b["cognitive_level"] == "application" for b in cps), l["slug"]
        # Images stay beside the checks; students should not have to leave a checkpoint to
        # recover its specimen stimulus from a labelled gallery earlier in the lesson.
        assert sum(bool(b.get("images")) for b in cps) >= int(len(cps) * 0.8), l["slug"]
        assert sum(t in {"property_cards", "steps", "worked_example", "image_gallery"} for t in types) >= 3


def test_checkpoints_are_gradeable_distinct_and_carry_a_note_for_every_wrong_choice():
    from app.services import lesson_blocks
    from scripts.audit_checkpoints import audit_lesson
    for slug, b in checkpoints():
        assert lesson_blocks.is_gradeable(b), b["id"]
        assert 3 <= len(b["choices"]) <= 4 and len(set(b["choices"])) == len(b["choices"]), b["id"]
        assert set(b["misconception_by_choice"]) == {str(i) for i in range(len(b["choices"])) if i != b["correct_index"]}
        for image in b.get("images", []):
            assert image.get("url", "").startswith("/static/media/rocks-and-minerals/")
            assert image.get("alt", "").strip() and image.get("attribution", "").strip()
            assert not image.get("note"), "checkpoint stimulus must not add an answer-revealing diagnostic note"
    for l in lessons():
        assert audit_lesson(l["slug"], l["blocks"]) == [], l["slug"]
    # the key is not always in the same place
    positions = {b["correct_index"] for _, b in checkpoints()}
    assert positions == {0, 1, 2, 3}


def test_no_lesson_text_points_at_a_source_or_a_figure_it_does_not_show():
    from app.services import course_quality as cq
    for l in lessons():
        assert cq.blocks_citing_an_unavailable_source(l["blocks"]) == [], l["slug"]
        assert cq.blocks_referencing_absent_media(l["blocks"]) == [], l["slug"]


def test_lessons_never_write_a_review_decision_or_approval():
    text = json.dumps(COURSE)
    for token in ("sme_approved", "editor_approved", '"approved"', "ReviewDecision"):
        assert token not in text


# --------------------------------------------------------------------------- keys, re-derived

STREAK = lambda r: r["streak_color"] if certain(r, "streak_color") and r["kind"] == "mineral" else None
GETTERS = {
    "streak_color": STREAK,
    "acid": lambda r: r["acid"] if certain(r, "acid") else None,
    "family": lambda r: r["family"] if r["kind"] == "mineral" and certain(r, "family") else None,
    "cleavage_planes": lambda r: str(r["cleavage_planes"]) if r["kind"] == "mineral" and certain(r, "cleavage_planes")
    and r.get("cleavage_planes") is not None else None,
    "metallic": lambda r: r["metallic"] if r["kind"] == "mineral" and certain(r, "metallic") else None,
    "scratches_glass": lambda r: (None if r["kind"] != "mineral" or not certain(r, "mohs") or not r.get("mohs")
                                  else "yes" if r["mohs"][0] >= 6 else "no" if r["mohs"][1] <= 5 else None),
    "magnetic": lambda r: ("yes" if r["magnetic"] else "no") if r["kind"] == "mineral" else None,
    "setting": lambda r: r["axes"]["setting"] if r["family"] == "igneous" and certain(r, "setting") else None,
    "silica": lambda r: r["axes"]["silica"] if r["family"] == "igneous" and certain(r, "silica") else None,
    "igneous_grain": lambda r: r["axes"]["grain"] if r["family"] == "igneous" and certain(r, "grain") else None,
    "origin": lambda r: r["axes"]["origin"] if r["family"] == "sedimentary" and certain(r, "origin") else None,
    "sed_grain": lambda r: (r["axes"]["grain"] if r["family"] == "sedimentary" and r["axes"]["origin"] == "clastic"
                            and certain(r, "grain") else None),
    "foliation": lambda r: r["axes"]["foliation"] if r["family"] == "metamorphic" and certain(r, "foliation") else None,
    "rock_class": lambda r: r["family"] if r["kind"] == "rock" and certain(r, "family") else None,
}


def interval(r, field):
    """Published range of a row that carries one (monomineralic rocks such as rock salt carry Mohs too)."""
    return tuple(r[field]) if r.get(field) and certain(r, field) else None


def ordinal(r, axis):
    a = r.get("axes") or {}
    if axis == "silica" and r["family"] == "igneous" and certain(r, "silica"):
        return ["ultramafic", "mafic", "intermediate", "felsic"].index(a["silica"])
    if axis == "igneous_crystal_size" and r["family"] == "igneous" and certain(r, "grain"):
        return ["glassy", "fine", "coarse", "very_coarse"].index(a["grain"])
    if axis == "sediment_grain_size" and r["family"] == "sedimentary" and a.get("origin") == "clastic" and certain(r, "grain"):
        return ["mud", "sand", "gravel"].index(a["grain"])
    if axis == "metamorphic_grade" and r["family"] == "metamorphic" and a.get("foliation") == "foliated" \
            and certain(r, "foliation"):
        return a.get("grade")
    if axis == "coal_rank" and r["family"] == "sedimentary":
        return a.get("coal_rank")
    return None


def by_name(display):
    hits = [s for s, r in ROWS.items() if name(r) == display]
    assert len(hits) == 1, display
    return hits[0]


def test_unique_value_checkpoints_have_exactly_one_certain_match():
    seen = 0
    for _, b in checkpoints():
        sp = b["spec"]
        if sp["gen"] != "unique_value":
            continue
        seen += 1
        axis, value = sp["axis"], sp["value"]
        names = [by_name(c) for c in b["choices"]]
        assert names[b["correct_index"]] == sp["answer"]
        assert sorted(names) == sorted([sp["answer"], *sp["wrong"]])
        assert GETTERS[axis](ROWS[sp["answer"]]) == value, b["id"]
        for w in sp["wrong"]:
            got = GETTERS[axis](ROWS[w])
            assert got is not None and got != value, (b["id"], w)
            assert ROWS[w]["root"] != ROWS[sp["answer"]]["root"]
            assert not ROWS[w]["group_row"]
        assert not ROWS[sp["answer"]]["group_row"]
        if axis == "metallic":                 # the plainly-metallic / plainly-not rule, spelled out
            for s in [sp["answer"], *sp["wrong"]]:
                text = (ROWS[s]["luster"] or "").lower()
                assert ROWS[s]["metallic"] in ("metallic", "non_metallic") and "sub" not in text
        if axis == "igneous_grain":
            allowed = {"coarse": {"fine", "glassy"}, "very_coarse": {"fine", "glassy"},
                       "fine": {"coarse", "very_coarse"}, "glassy": {"coarse", "very_coarse"}}[value]
            assert all(GETTERS[axis](ROWS[w]) in allowed for w in sp["wrong"]), b["id"]
        if axis == "acid":                      # only the fizzing end is asked; nothing weak anywhere in the item
            assert value == "strong" and all(ROWS[w]["acid"] == "none" for w in sp["wrong"])
        assert axis != "origin"
    assert seen >= 15


RANK_MARGIN = {"hardness": 1.0, "specific_gravity": 0.2}
VARIETIES = {"rock-crystal", "milky-quartz", "rose-quartz", "smoky-quartz", "amethyst", "citrine", "aventurine",
             "agate-chalcedony", "jasper", "tiger-s-eye", "emerald-beryl", "aquamarine-beryl", "morganite-beryl",
             "kunzite-spodumene", "hiddenite-spodumene", "peridot-olivine", "ruby-corundum", "sapphire-corundum",
             "alabaster-massive-gypsum", "satin-spar-fibrous-gypsum", "selenite-crystalline-gypsum", "fluorapatite"}


def test_rank_checkpoints_have_one_correct_order_with_no_ties_and_no_uncertain_value():
    seen = 0
    for _, b in checkpoints():
        sp = b["spec"]
        if sp["gen"] != "rank":
            continue
        seen += 1
        order, axis = sp["order"], sp["axis"]
        assert 3 <= len(order) <= 4 and len(set(order)) == len(order)
        assert not any(ROWS[s]["group_row"] or s in VARIETIES for s in order)
        assert axis not in RANK_MARGIN or not any(ROWS[s]["kind"] == "organic" for s in order)

        def key_of(s):
            if axis in ("hardness", "specific_gravity"):
                iv = interval(ROWS[s], "mohs" if axis == "hardness" else "sg")
                assert iv is not None, (b["id"], s, "uncertain or missing")
                return iv
            v = ordinal(ROWS[s], axis)
            assert v is not None, (b["id"], s)
            return v

        keys = [key_of(s) for s in order]
        if axis in RANK_MARGIN:
            for lo, hi in zip(keys, keys[1:]):
                assert hi[0] - lo[1] >= RANK_MARGIN[axis], (b["id"], keys)
        else:
            assert all(a < c for a, c in zip(keys, keys[1:])), (b["id"], keys)          # strict: a tie is a refusal

        def is_ascending(choice):
            parts = [by_name(p.strip()) for p in choice.split("<")]
            ks = [key_of(p) for p in parts]
            if axis in RANK_MARGIN:
                return all(h[0] >= l[1] for l, h in zip(ks, ks[1:]))
            return all(a < c for a, c in zip(ks, ks[1:]))

        correct = [i for i, c in enumerate(b["choices"]) if is_ascending(c)]
        assert correct == [b["correct_index"]], (b["id"], correct)
    assert seen >= 25


def separates(key, a, b):
    """Independent: does test `key` give a certain, different result for these two specimens?"""
    ra, rb = ROWS[a], ROWS[b]
    both_min = ra["kind"] == rb["kind"] == "mineral"
    if key == "acid":
        return certain(ra, "acid") and certain(rb, "acid") and ra["acid"] != rb["acid"] and "weak" not in (ra["acid"], rb["acid"]) \
            or (certain(ra, "acid") and certain(rb, "acid") and ra["acid"] != rb["acid"])
    if key == "hardness":
        x, y = interval(ra, "mohs"), interval(rb, "mohs")
        return bool(x and y and (x[1] < y[0] or y[1] < x[0]))
    if key == "specific_gravity":
        x, y = interval(ra, "sg"), interval(rb, "sg")
        return bool(x and y and (x[1] < y[0] or y[1] < x[0]))
    if key == "streak":
        return both_min and bool(STREAK(ra) and STREAK(rb) and STREAK(ra) != STREAK(rb))
    if key == "cleavage":
        return both_min and certain(ra, "cleavage_planes") and certain(rb, "cleavage_planes") \
            and ra["cleavage_planes"] != rb["cleavage_planes"]
    if key == "cleavage_angle":
        return both_min and bool(ra.get("cleavage_angle") and rb.get("cleavage_angle")
                                 and ra["cleavage_angle"] != rb["cleavage_angle"])
    if key == "luster":
        return both_min and certain(ra, "metallic") and certain(rb, "metallic") and ra["metallic"] != rb["metallic"]
    if key == "magnetism":
        return both_min and ra["magnetic"] != rb["magnetic"]
    if key == "foliation":
        return ra["family"] == rb["family"] == "metamorphic" and GETTERS["foliation"](ra) and GETTERS["foliation"](rb) \
            and GETTERS["foliation"](ra) != GETTERS["foliation"](rb)
    if key == "texture":
        return ra["family"] == rb["family"] == "igneous" and GETTERS["igneous_grain"](ra) and GETTERS["igneous_grain"](rb) \
            and GETTERS["igneous_grain"](ra) != GETTERS["igneous_grain"](rb)
    if key == "composition":
        return ra["family"] == rb["family"] == "igneous" and GETTERS["silica"](ra) and GETTERS["silica"](rb) \
            and GETTERS["silica"](ra) != GETTERS["silica"](rb)
    if key == "grain_size":
        return GETTERS["sed_grain"](ra) and GETTERS["sed_grain"](rb) and GETTERS["sed_grain"](ra) != GETTERS["sed_grain"](rb)
    if key == "roundness":
        pa, pb = (ra.get("props") or {}).get("roundness"), (rb.get("props") or {}).get("roundness")
        return bool(pa and pb and pa != pb)
    if key == "grade":
        ga, gb = ordinal(ra, "metamorphic_grade"), ordinal(rb, "metamorphic_grade")
        return bool(ga and gb and ga != gb)
    if key == "coal_rank":
        ga, gb = ordinal(ra, "coal_rank"), ordinal(rb, "coal_rank")
        return bool(ga and gb and ga != gb)
    raise AssertionError(key)


FOIL_LABEL_TO_KEYS = {
    "Reaction to dilute HCl": ["acid"], "Hardness (the scratch test)": ["hardness"], "Streak color": ["streak"],
    "Number of cleavage directions": ["cleavage"], "Luster: metallic or not": ["luster"],
    "Specific gravity (heft)": ["specific_gravity"], "Attraction to a magnet": ["magnetism"],
    "Rock family (igneous, sedimentary or metamorphic)": ["family"], "Foliation (aligned minerals or layers)": ["foliation"],
    "Intrusive or extrusive setting": ["setting"], "Silica content (felsic to ultramafic)": ["composition"],
    "Gravel, sand or mud grain size": ["grain_size"], "Grain roundness": ["roundness"],
}
ANSWER_LABEL_TO_KEYS = {
    "Reaction to dilute HCl": "acid", "Hardness (the scratch test)": "hardness", "Streak color": "streak",
    "Number of cleavage directions": "cleavage", "Angle between the cleavage planes": "cleavage_angle",
    "Luster: metallic or not": "luster", "Specific gravity (heft)": "specific_gravity",
    "Attraction to a magnet": "magnetism", "Foliation (aligned minerals or layers)": "foliation",
    "Crystal size (texture)": "texture", "Silica content (felsic to ultramafic)": "composition",
    "Gravel, sand or mud grain size": "grain_size", "Grain roundness": "roundness",
    "Coal rank (carbon content)": "coal_rank", "Metamorphic grade (grain coarseness)": "grade",
}


def test_lookalike_checkpoints_name_a_test_that_splits_the_pair_and_foils_that_do_not():
    seen = 0
    for _, b in checkpoints():
        sp = b["spec"]
        if sp["gen"] != "lookalike":
            continue
        seen += 1
        a, c = sp["a"], sp["b"]
        assert ROWS[a]["root"] != ROWS[c]["root"] and ROWS[a]["kind"] == ROWS[c]["kind"]
        answer = b["choices"][b["correct_index"]]
        assert separates(ANSWER_LABEL_TO_KEYS[answer], a, c), (b["id"], answer)
        for i, label in enumerate(b["choices"]):
            if i == b["correct_index"]:
                continue
            for key in FOIL_LABEL_TO_KEYS[label]:
                if key in ("family",):
                    assert ROWS[a]["family"] == ROWS[c]["family"]
                    continue
                if key == "setting":
                    assert GETTERS["setting"](ROWS[a]) and GETTERS["setting"](ROWS[a]) == GETTERS["setting"](ROWS[c])
                    continue
                assert not separates(key, a, c), (b["id"], label)
                # and the foil is a real result for both specimens, not a missing value
                if key == "hardness":
                    assert interval(ROWS[a], "mohs") and interval(ROWS[c], "mohs")
                if key == "specific_gravity":
                    assert interval(ROWS[a], "sg") and interval(ROWS[c], "sg")
                if key == "streak":
                    assert STREAK(ROWS[a]) and STREAK(ROWS[c])
                if key == "cleavage":
                    assert GETTERS["cleavage_planes"](ROWS[a]) and GETTERS["cleavage_planes"](ROWS[c])
                if key == "luster":
                    assert GETTERS["metallic"](ROWS[a]) and GETTERS["metallic"](ROWS[c])
    assert seen >= 15


def a_lookalikes(slug):
    return set(ROWS[slug]["lookalikes"]) | {s for s, r in ROWS.items() if slug in r["lookalikes"]}


def test_ore_and_next_grade_checkpoints():
    ore = [b for _, b in checkpoints() if b["spec"]["gen"] == "ore"]
    nxt = [b for _, b in checkpoints() if b["spec"]["gen"] == "next_grade"]
    assert ore and nxt
    for b in ore:
        sp = b["spec"]
        assert ROWS[sp["answer"]]["ore_of"] == sp["element"] and ROWS[sp["answer"]]["family"] != "native element"
        assert ROWS[sp["answer"]]["list_name"].lower() != sp["element"]
        for w in sp["wrong"]:
            assert w not in a_lookalikes(sp["answer"])
            assert ROWS[w]["ore_of"] and ROWS[w]["ore_of"] != sp["element"]
            assert sp["element"] not in str(ROWS[w].get("also_ore_of") or "")
    for b in nxt:
        sp = b["spec"]
        assert ROWS[sp["from"]]["axes"]["metamorphic_to"] == sp["to"]
        assert b["choices"][b["correct_index"]] == name(ROWS[sp["to"]])
        assert all(ROWS[w]["family"] == "metamorphic" and w != sp["to"] for w in sp["wrong"])


def test_two_clue_checkpoints_need_both_clues():
    seen = 0
    for _, b in checkpoints():
        sp = b["spec"]
        if sp["gen"] != "two_clue":
            continue
        seen += 1
        a1, a2 = sp["axes"]
        v1, v2 = sp["values"]
        assert a1 != a2 and a1 != "origin" and a2 != "origin"
        assert GETTERS[a1](ROWS[sp["answer"]]) == v1 and GETTERS[a2](ROWS[sp["answer"]]) == v2
        combos = set()
        for w in sp["wrong"]:
            g1, g2 = GETTERS[a1](ROWS[w]), GETTERS[a2](ROWS[w])
            assert g1 is not None and g2 is not None, (b["id"], w)
            assert ROWS[w]["root"] != ROWS[sp["answer"]]["root"] and not ROWS[w]["group_row"]
            for a, v, g in ((a1, v1, g1), (a2, v2, g2)):
                if a == "igneous_grain" and g != v:
                    assert g in {"coarse": {"fine", "glassy"}, "very_coarse": {"fine", "glassy"},
                                 "fine": {"coarse", "very_coarse"}, "glassy": {"coarse", "very_coarse"}}[v], (b["id"], w)
            combos.add((g1 == v1, g2 == v2))
        assert combos == {(True, False), (False, True), (False, False)}, (b["id"], combos)
        assert b["choices"][b["correct_index"]] == name(ROWS[sp["answer"]])
    assert seen >= 10


def test_application_checkpoints_have_one_choice_with_the_use_ore_or_hazard():
    seen = 0
    for _, b in checkpoints():
        sp = b["spec"]
        if sp["gen"] != "application":
            continue
        seen += 1
        kind, _, value = sp["basis"].partition("=")
        a, wrong = ROWS[sp["answer"]], [ROWS[w] for w in sp["wrong"]]
        assert len(wrong) == 3 and b["choices"][b["correct_index"]] == name(a)
        assert not (set(sp["wrong"]) & a_lookalikes(sp["answer"])), "a look-alike may share the use"
        if kind == "primary_use":
            assert a["primary_use"] == value and certain(a, "use")
            assert all(w["primary_use"] != value for w in wrong)
        elif kind == "ore_of":
            assert a["ore_of"] == value and a["kind"] == "rock"
            assert all(w.get("ore_of") != value and value not in (w.get("also_ore_of") or []) for w in wrong)
        elif kind == "env_tag":
            assert value != "asbestos", "a hazard several choices could share is not asked"
            assert value in a["env_tags"]
            assert all(value not in w["env_tags"] for w in wrong)
            if value == "acid_mine_drainage":
                assert all("acid_mine_drainage_minor" not in w["env_tags"] for w in wrong)
        else:
            raise AssertionError(kind)
    assert seen >= 8


def test_parent_rock_checkpoints():
    seen = 0
    for _, b in checkpoints():
        sp = b["spec"]
        if sp["gen"] != "parent_rock":
            continue
        seen += 1
        assert ROWS[sp["answer"]]["axes"]["metamorphic_to"] == sp["child"] and ROWS[sp["answer"]]["family"] == "sedimentary"
        assert ROWS[sp["child"]]["family"] == "metamorphic"
        # no sedimentary distractor: sandstone and arkose also make quartzite, chalk and coquina also make marble
        assert all(ROWS[w]["family"] in ("igneous", "metamorphic") and certain(ROWS[w], "family") for w in sp["wrong"])
        assert not any(ROWS[w]["axes"].get("metamorphic_to") == sp["child"] for w in sp["wrong"])
        assert b["choices"][b["correct_index"]] == name(ROWS[sp["answer"]])
    assert seen >= 2


def test_every_checkpoint_spec_is_one_of_the_checked_generators():
    assert {b["spec"]["gen"] for _, b in checkpoints()} <= {
        "unique_value", "rank", "lookalike", "ore", "next_grade", "two_clue", "application", "parent_rock"}


# --------------------------------------------------------------------------- uncertainty

GUARDS = [
    (re.compile(r"streak", re.I), "streak_color"),
    (re.compile(r"mohs|hardness|scratch|fingernail|softer|harder|\bsoft\b", re.I), "mohs"),
    (re.compile(r"dens|heft|heav", re.I), "sg"),
    (re.compile(r"luster|lustre|metallic", re.I), "metallic"),
    (re.compile(r"cleavage|fracture", re.I), "cleavage_planes"),
]


def lesson_text(l, skip_checkpoints=False):
    out = []

    def walk(n):
        if isinstance(n, str):
            out.append(n)
        elif isinstance(n, dict):
            for k, v in n.items():
                if k not in ("spec", "type", "id", "url", "source_url", "license_url", "slug"):
                    walk(v)
        elif isinstance(n, list):
            for x in n:
                walk(x)
    walk([b for b in l["blocks"] if not (skip_checkpoints and b["type"] == "checkpoint")])
    return " ".join(out)


def test_no_uncertain_value_is_stated_as_fact_on_a_card():
    stated_total = 0
    for l in lessons():
        for b in l["blocks"]:
            if b["type"] != "property_cards" or "stated" not in b.get("spec", {}):
                continue
            for card, slug in zip(b["cards"], b["spec"]["slugs"]):
                row, text = ROWS[slug], card["cue"] + " " + card["detail"]
                stated_total += 1
                unc = set(row.get("uncertain") or []) | set(CONTESTED.get(slug, {}))
                assert not (unc & set(b["spec"]["stated"][slug])), (slug, unc)
                if "acid" in CONTESTED.get(slug, {}):
                    assert "Acid:" not in text, slug
                if "foliation" in CONTESTED.get(slug, {}):
                    assert "non-foliated" not in text.lower(), slug
                if "mohs" in unc:
                    assert not re.search(r"Mohs \d", text), slug
                if "sg" in unc:
                    assert "SG " not in text, slug
                if "streak_color" in unc:
                    assert "streak" not in text.lower(), slug
                if "metallic" in unc:
                    assert "Luster:" not in text, slug
                if "family" in unc and row["kind"] == "mineral":
                    assert not any(f" {w} " in f" {card['cue']} " for w in ("oxide", "silicate", "sulfide", "carbonate")) \
                        or "family" not in b["spec"]["stated"][slug], slug
                if "cleavage_planes" in unc:
                    assert "Breakage" not in text and "Cleavage directions" not in text, slug
                if "family" in unc:
                    assert "family" not in b["spec"]["stated"][slug]
                for axis in ("silica", "grain", "origin", "foliation"):
                    if axis in unc and row["kind"] == "rock":
                        value = str(row["axes"].get(axis, "")).replace("_", "-").replace("na", "~~")
                        if value and axis != "grain":
                            assert value not in card["cue"].split(" · "), (slug, axis)
    assert stated_total >= 140


def test_a_diag_line_about_an_uncertain_property_never_reaches_a_lesson():
    for l in lessons():
        text = lesson_text(l)
        for s in l["specimens"]:
            row = ROWS[s]
            for line in row["diag"]:
                for pattern, field in GUARDS:
                    if pattern.search(line) and field in (row.get("uncertain") or []):
                        assert line not in text, (l["slug"], s, line)


def test_checkpoints_only_use_certain_fields_of_every_specimen_they_name():
    for _, b in checkpoints():
        sp = b["spec"]
        if sp["gen"] == "unique_value":
            for s in [sp["answer"], *sp["wrong"]]:
                assert GETTERS[sp["axis"]](ROWS[s]) is not None, (b["id"], s)
        if sp["gen"] == "rank":
            axis = sp["axis"]
            for s in sp["order"]:
                if axis in ("hardness", "specific_gravity"):
                    assert interval(ROWS[s], "mohs" if axis == "hardness" else "sg"), (b["id"], s)
                else:
                    assert ordinal(ROWS[s], axis) is not None


# --------------------------------------------------------------------------- practice labs

OPAQUE = re.compile(r"^/static/media/rocks-and-minerals-b-practice/([0-9a-f]{20})\.jpg$")


def all_practice_items():
    for s in PRACTICE["sets"]:
        for it in s["items"]:
            yield s, it


def test_practice_photos_are_opaque_tracked_unmodified_and_open_licensed():
    from app.services.specimen_table import names_in_text
    import hashlib
    allowed = re.compile(r"^(CC BY(-SA)? \d\.\d( [a-z]{2})?|CC BY-SA 1\.0|CC0|Public domain)$")
    files = set()
    for s, it in all_practice_items():
        assert it["figures"], it["id"]
        for fig in it["figures"]:
            m = OPAQUE.match(fig["url"])
            assert m, fig["url"]
            files.add(m.group(1))
            assert allowed.match(fig["license"]) and fig["credit"].strip()
            for field in ("alt", "label", "credit"):
                assert not names_in_text(fig[field], ROWS), (it["id"], field, fig[field])
            assert re.fullmatch(r"(|Specimen \d[A-E]|Unlabeled specimen photograph)", fig["alt"]), fig["alt"]
    directory = ROOT / "app" / "static" / "media" / "rocks-and-minerals-b-practice"
    assert {p.stem for p in directory.glob("*.jpg")} == files == {Path(f).stem for f in PHOTO_MAP}
    for fname, rec in PHOTO_MAP.items():
        path = directory / fname
        assert tracked(f"app/static/media/rocks-and-minerals-b-practice/{fname}")
        assert hashlib.sha256(path.read_bytes()).hexdigest() == rec["sha256"]
        assert hashlib.sha256((ROOT / f"app/static/media/rocks-and-minerals/{rec['slug']}.jpg").read_bytes()).hexdigest() \
            == rec["sha256"], "practice photo must be a byte copy of the library photo"
        assert fname.startswith(rec["sha256"][:20])


def test_practice_items_never_name_a_specimen_in_the_prompt():
    """Speed-ID prompts name nothing. A station stem may use an element word ('an ore of copper') but never the
    name of a specimen at its own station, which would hand over the identification."""
    from app.services.specimen_table import names_in_text
    for s, it in all_practice_items():
        slugs = list(ROWS) if s["kind"] == "speed_id" else s["specimens"]
        hits = names_in_text(it["prompt"], ROWS, slugs)
        assert not hits, (it["id"], hits, it["prompt"])


SERVED = {"id", "prompt", "property_profile", "figures", "choices", "correct_index", "explanation",
          "misconception_by_choice"}
HIDDEN_FROM_STUDENT = {"correct_index", "explanation", "misconception_by_choice"}


def test_an_item_carries_nothing_beyond_what_the_runner_serves_and_no_spec_that_names_the_answer():
    """`_safe_practice_item` strips only the key, the explanation and the notes. Anything else on an item, such as the
    generator's spec (which holds the answer's slug or the keyed order), is sent to the browser verbatim."""
    for s, it in all_practice_items():
        assert set(it) == SERVED, (it["id"], set(it) ^ SERVED)
    for s in PRACTICE["sets"]:
        if s["kind"] == "station_lab":
            assert set(s["item_specs"]) == {it["id"] for it in s["items"]}


def test_the_served_item_never_contains_its_key(client=None):
    from app.api.routes import _safe_practice_item
    for s, it in all_practice_items():
        served = _safe_practice_item(it)
        assert not (set(served) & HIDDEN_FROM_STUDENT)
        blob = json.dumps(served)
        assert it["explanation"] not in blob or it["explanation"] in it["choices"]
        assert set(served) == SERVED - HIDDEN_FROM_STUDENT


def test_practice_items_are_gradeable_and_the_runner_will_not_crash_on_them():
    for s, it in all_practice_items():
        assert it["property_profile"] == []                 # the runner calls .map on it
        assert 3 <= len(it["choices"]) <= 5 and len(set(it["choices"])) == len(it["choices"]), it["id"]
        assert 0 <= it["correct_index"] < len(it["choices"])
        assert it["explanation"].strip() and it["prompt"].strip()
        assert set(it["misconception_by_choice"]) == {str(i) for i in range(len(it["choices"])) if i != it["correct_index"]}
    ids = [it["id"] for _, it in all_practice_items()]
    assert len(ids) == len(set(ids))


def test_every_usable_specimen_is_drilled_by_a_photo_item_with_the_right_key():
    seen = {}
    for s, it in all_practice_items():
        if s["kind"] != "speed_id":
            continue
        fig = it["figures"][0]
        slug = PHOTO_MAP[OPAQUE.match(fig["url"]).group(1) + ".jpg"]["slug"]
        seen.setdefault(slug, []).append(it)
        base = re.sub(r"\s*\(.*?\)", "", name(ROWS[slug])).split("/")[0].strip().replace(" Group", "")
        assert it["choices"][it["correct_index"]] == base, (it["id"], slug)
        for i, c in enumerate(it["choices"]):
            if i != it["correct_index"]:
                other = [r for r in ROWS.values() if re.sub(r"\s*\(.*?\)", "", r["list_name"]).split("/")[0].strip()
                         .replace(" Group", "") == c]
                assert other and other[0]["slug"] != slug
                # a variety question may use sibling varieties; any other distractor is a different species
                if not (slug in VARIETIES and other[0]["slug"] in VARIETIES):
                    assert other[0]["root"] != ROWS[slug]["root"], (it["id"], c)
    usable = {s for s, r in ROWS.items() if r["usable"]}
    assert set(seen) == usable
    assert all(len(v) == 1 for v in seen.values())


def test_a_lookalike_distractor_is_allowed_only_with_a_test_result_printed_in_the_prompt():
    for s, it in all_practice_items():
        if s["kind"] != "speed_id":
            continue
        slug = PHOTO_MAP[OPAQUE.match(it["figures"][0]["url"]).group(1) + ".jpg"]["slug"]
        look = set(ROWS[slug]["lookalikes"])
        for c in it["choices"]:
            other = [r for r in ROWS.values() if re.sub(r"\s*\(.*?\)", "", r["list_name"]).split("/")[0].strip()
                     .replace(" Group", "") == c][0]
            if other["slug"] in look or slug in other["lookalikes"]:
                assert "(Test result:" in it["prompt"], (it["id"], c)


def test_station_labs_cover_every_kind_the_real_papers_ask():
    kinds = set()
    for s in PRACTICE["sets"]:
        if s["kind"] == "station_lab":
            kinds |= {s["item_specs"][it["id"]]["kind"] for it in s["items"]}
    assert {"identify", "classify_set", "classify_one", "rank", "application", "recall_photo"} <= kinds
    assert len([s for s in PRACTICE["sets"] if s["kind"] == "station_lab"]) >= 10
    assert len([s for s in PRACTICE["sets"] if s["kind"] == "speed_id"]) >= 10


def test_station_identify_items_are_keyed_to_the_photo_shown():
    n = 0
    for s, it in all_practice_items():
        if s["kind"] != "station_lab" or s["item_specs"][it["id"]]["kind"] != "identify":
            continue
        n += 1
        slug = s["item_specs"][it["id"]]["specimen"]
        photo = PHOTO_MAP[OPAQUE.match(it["figures"][0]["url"]).group(1) + ".jpg"]["slug"]
        assert photo == slug
        base = re.sub(r"\s*\(.*?\)", "", name(ROWS[slug])).split("/")[0].strip().replace(" Group", "")
        assert it["choices"][it["correct_index"]] == base
    assert n >= 50


# --------------------------------------------------------------------------- loader and importer

@pytest.fixture()
def seeded_db(tmp_path, monkeypatch):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from app.core.database import Base
    from app.models.entities import Course, Event
    engine = create_engine(f"sqlite:///{tmp_path / 'x.db'}")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False)
    with Session() as db:
        event = Event(slug="rocks-and-minerals-b-2027", name="Rocks and Minerals", division="B", season=2027,
                      modality="stations", description="", active=True, season_status="current")
        db.add(event)
        db.flush()
        db.add(Course(event_id=event.id, slug="rocks-and-minerals-b-2027", title="R&M", summary="",
                      status="review_required", current_version=1))
        db.commit()
    return Session


def test_loader_is_additive_idempotent_withheld_by_default_and_exposes_only_as_unreviewed_practice(seeded_db):
    from sqlalchemy import func, select
    from app.models.entities import (
        Lesson, LessonSkill, LessonVersion, PracticeSet, ReviewDecision, Skill, User,
    )
    from app.services import rm_course_loader as loader
    from app.services.student_visibility import lesson_is_student_visible
    kw = dict(event_slug="rocks-and-minerals-b-2027", season=2027)
    with seeded_db() as db:
        dry = loader.load_course(db, COURSE, expose=False, write=False, **kw)
        assert {x["action"] for x in dry["lessons"]} == {"create"}
        assert db.scalar(select(func.count()).select_from(Lesson)) == 0            # a dry run writes nothing
        loader.load_course(db, COURSE, expose=False, write=True, **kw)
        loader.load_practice(db, PRACTICE, expose=False, write=True, **kw)
        db.commit()
        n_lessons = db.scalar(select(func.count()).select_from(Lesson))
        assert n_lessons == len(lessons())
        student = User(email="s@example.org", full_name="S", role="student", password_hash="x") \
            if "password_hash" in User.__table__.columns else User(email="s@example.org", full_name="S", role="student")
        assert all(l.status == "draft" and l.disposition == "pending_disposition" and l.disposition_version is None
                   for l in db.scalars(select(Lesson)))
        assert all(not lesson_is_student_visible(db, student, l) for l in db.scalars(select(Lesson)))
        assert all(p.status == "draft" for p in db.scalars(select(PracticeSet)))
        # second run: nothing changes
        again = loader.load_course(db, COURSE, expose=False, write=True, **kw)
        loader.load_practice(db, PRACTICE, expose=False, write=True, **kw)
        db.commit()
        assert {x["action"] for x in again["lessons"]} == {"unchanged"}
        assert db.scalar(select(func.count()).select_from(LessonVersion)) == n_lessons
        assert db.scalar(select(func.count()).select_from(LessonSkill)) == n_lessons
        for v in db.scalars(select(LessonVersion)):
            assert not any("spec" in b for b in v.content), "the builder's spec names the answer; it is not stored"
        # exposure = unreviewed_practice with the version pinned, and never a review decision
        loader.load_course(db, COURSE, expose=True, write=True, **kw)
        loader.load_practice(db, PRACTICE, expose=True, write=True, **kw)
        db.commit()
        for l in db.scalars(select(Lesson)):
            assert (l.status, l.disposition, l.disposition_version) == ("published", "unreviewed_practice", l.current_version)
            assert lesson_is_student_visible(db, student, l)
        assert db.scalar(select(func.count()).select_from(ReviewDecision)) == 0
        assert all(p.status == "published" for p in db.scalars(select(PracticeSet)))
        # changed content = new version, and exposure is NOT carried to it silently
        changed = json.loads(json.dumps(COURSE))
        changed["lessons"][0]["blocks"][0]["body"] += " Edited."
        out = loader.load_course(db, changed, expose=False, write=True, **kw)
        db.commit()
        assert [x["action"] for x in out["lessons"]].count("new_version") == 1
        first = db.scalar(select(Lesson).where(Lesson.slug == changed["lessons"][0]["slug"]))
        assert first.current_version == 2 and first.disposition_version == 1
        assert not lesson_is_student_visible(db, student, first)                     # fails closed on the stale pin
        # rollback withdraws exactly our rows
        res = loader.rollback(db, COURSE, PRACTICE, write=True, **kw)
        db.commit()
        assert res["lessons"] == len(lessons())
        assert all(l.status == "withdrawn" for l in db.scalars(select(Lesson)))
        assert db.scalar(select(func.count()).select_from(Skill).where(Skill.status != "withdrawn")) == 0
        # and a re-run restores them, still withheld
        loader.load_course(db, COURSE, expose=False, write=True, **kw)
        db.commit()
        assert all(l.status == "draft" for l in db.scalars(select(Lesson)))


def test_loader_never_touches_other_lessons_or_scaffolds(seeded_db):
    from sqlalchemy import select
    from app.models.entities import Course, Event, Lesson
    from app.services import rm_course_loader as loader
    with seeded_db() as db:
        event = db.scalar(select(Event))
        db.add(Lesson(event_id=event.id, slug="someone-elses-lesson", title="Mine", summary="", status="published",
                      current_version=3, sequence=5, estimated_minutes=10, disposition="unreviewed_practice",
                      disposition_version=3))
        db.commit()
        loader.load_course(db, COURSE, event_slug="rocks-and-minerals-b-2027", season=2027, expose=False, write=True)
        db.commit()
        other = db.scalar(select(Lesson).where(Lesson.slug == "someone-elses-lesson"))
        assert (other.status, other.current_version, other.disposition_version) == ("published", 3, 3)
        db.delete(db.scalar(select(Course)))
        db.commit()
        with pytest.raises(LookupError):
            loader.load_course(db, COURSE, event_slug="rocks-and-minerals-b-2027", season=2027, expose=False, write=True)
        with pytest.raises(LookupError):
            loader.load_course(db, COURSE, event_slug="no-such-event", season=2027, expose=False, write=False)


def test_prod_importer_refuses_sqlite_and_unguarded_writes(monkeypatch, capsys, seeded_db):
    from scripts import import_rm_course_prod as imp
    monkeypatch.setenv("DATABASE_URL", "")
    assert imp.main([]) == 2
    monkeypatch.setenv("DATABASE_URL", "sqlite:///x.db")
    assert imp.main([]) == 2
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@127.0.0.1:5434/db")
    monkeypatch.delenv("SOPLAT_PROD_WRITE", raising=False)
    assert imp.main(["--apply"]) == 2
    monkeypatch.setenv("SOPLAT_PROD_WRITE", "1")
    monkeypatch.delenv("SOPLAT_PROD_EXPOSE", raising=False)
    assert imp.main(["--apply", "--expose"]) == 2
    assert imp.main(["--apply", "--expose", "--rollback"]) == 2
    err = capsys.readouterr().err
    assert "SOPLAT_PROD_EXPOSE" in err and "SOPLAT_PROD_WRITE" in err


def test_prod_importer_dry_run_is_the_default_and_writes_nothing(monkeypatch, capsys, seeded_db):
    from sqlalchemy import func, select
    import app.core.database as database
    from app.models.entities import Lesson
    from scripts import import_rm_course_prod as imp
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@127.0.0.1:5434/db")      # never connected: SessionLocal is swapped
    monkeypatch.setattr(database, "SessionLocal", seeded_db)
    assert imp.main([]) == 0
    out = capsys.readouterr().out
    assert "DRY-RUN (nothing written)" in out and "create" in out
    with seeded_db() as db:
        assert db.scalar(select(func.count()).select_from(Lesson)) == 0
    monkeypatch.setenv("SOPLAT_PROD_WRITE", "1")
    assert imp.main(["--apply"]) == 0
    assert "withheld" in capsys.readouterr().out
    with seeded_db() as db:
        assert db.scalar(select(func.count()).select_from(Lesson)) == len(lessons())
        assert all(l.status == "draft" for l in db.scalars(select(Lesson)))
    assert imp.main(["--apply"]) == 0
    assert "'unchanged': " in capsys.readouterr().out
    assert imp.main(["--apply", "--rollback"]) == 0
    with seeded_db() as db:
        assert all(l.status == "withdrawn" for l in db.scalars(select(Lesson)))


def test_gitignore_whitelists_the_practice_photo_directory():
    out = subprocess.run(["git", "check-ignore", "-q", "app/static/media/rocks-and-minerals-b-practice/" + next(iter(PHOTO_MAP))],
                         cwd=ROOT)
    assert out.returncode == 1, "the practice photos would be ignored by git and missing from a deploy"


# --------------------------------------------------------------------------- the coverage audit

def test_strict_matcher_does_not_credit_a_species_name_to_its_variety():
    from scripts.audit_rm_specimen_coverage import build_matcher
    match = build_matcher(ROWS)
    assert match("a ruby is a red corundum") == {"ruby-corundum", "corundum"}
    assert match("corundum") == {"corundum"}
    assert match("rose quartz") == {"rose-quartz"}
    assert match("Fluorapatite") == {"fluorapatite"}
    assert match("rock salt (halite)") >= {"rock-salt-halite"}
    assert match("Tiger’s Eye") == {"tiger-s-eye"}
    assert match("garnet") == {"garnet"}


def test_audit_after_spec_covers_every_specimen_with_a_lesson_photo():
    from scripts import audit_rm_specimen_coverage as audit
    maps = [PHOTO_MAP]
    resolve = audit.photo_resolver(ROWS, maps)
    ev = audit.evidence(audit.corpus_from_spec(SPEC_DIR), ROWS, resolve)
    summary = audit.summarize(ev, ROWS)
    assert summary["photo shown in a lesson"] == 150
    assert summary["named in a lesson"] == 150
    assert summary["photo drilled in practice"] == len([r for r in ROWS.values() if r["usable"]])


# --------------------------------------------------------------------------- the blind judges

def test_the_solver_report_judged_exactly_the_checkpoints_in_the_course_and_all_were_unanimous():
    """Checkpoint ids are positional and move when a lesson is reordered, so the report is matched on a fingerprint
    of stem + choices + key, not on the id. A report for a different version of the course fails here."""
    import hashlib
    report = json.loads((SPEC_DIR / "solver_report.json").read_text())
    assert report["table_sha256"] == COURSE["table_sha256"]
    assert report["rounds"] >= 3, "one pass is not enough: a single dissent in any round rejects an item"
    fp = lambda b: hashlib.sha256(json.dumps([b["question"], b["choices"], b["correct_index"]],
                                             ensure_ascii=False).encode()).hexdigest()[:16]
    now = {(slug, fp(b)): b["id"] for slug, b in checkpoints()}
    judged = {(r["lesson"], r["fingerprint"]): r for r in report["results"]}
    assert set(now) == set(judged), "solver_report.json is stale: re-run scripts.solve_rm_course_checkpoints"
    for r in judged.values():
        assert len(r["rounds"]) == report["rounds"]
        assert r["unanimous"], (r["id"], [x.get("verdict") or x.get("error") for x in r["rounds"]])


def test_no_a_an_slip_in_lessons_or_practice_text():
    """The verifier caught 'Corundum is a oxide' in round 1; a generated sentence needs its article chosen, not typed."""
    pat = re.compile(r"\b[Aa] (?=[aeio]\w)(?!one\b|eu)\w+|\b[Aa]n (?![aeiouh])\w+")
    hits = []

    def walk(n, where):
        if isinstance(n, str):
            hits.extend((where, m.group(0)) for m in pat.finditer(n))
        elif isinstance(n, dict):
            for k, v in n.items():
                if k not in ("spec", "url", "source_url", "id"):
                    walk(v, where)
        elif isinstance(n, list):
            for x in n:
                walk(x, where)

    for l in lessons():
        walk(l["blocks"], l["slug"])
    for s in PRACTICE["sets"]:
        walk(s["items"], s["slug"])
    assert hits == []


def test_every_fact_a_checkpoint_needs_is_on_a_card_shown_before_it():
    """The reviewer rejected 20 of 23 first-draft lessons for checks that asked about specimens or facts the lesson never
    presented. A check may only draw on specimens that have a card in its own lesson, ahead of it, carrying the field."""
    NEEDS = {  # axis -> the stated field its card must carry
        "streak_color": "streak", "acid": "acid", "family": "family", "cleavage_planes": "cleavage_planes",
        "metallic": "luster", "scratches_glass": "mohs", "setting": "setting", "silica": "silica",
        "igneous_grain": "grain", "sed_grain": "grain", "foliation": "foliation", "rock_class": "rock_class",
    }
    checked = 0
    for l in lessons():
        shown: dict[str, set[str]] = {}
        for b in l["blocks"]:
            if b["type"] == "property_cards" and "stated" in b.get("spec", {}):
                for slug, fields in b["spec"]["stated"].items():
                    shown[slug] = set(fields)
            if b["type"] != "checkpoint":
                continue
            sp = b["spec"]
            refs = set()
            if sp["gen"] in ("unique_value", "ore", "two_clue", "application"):
                refs = {sp["answer"], *sp["wrong"]}
            elif sp["gen"] == "rank":
                refs = set(sp["order"])
            elif sp["gen"] == "next_grade":
                refs = {sp["from"], sp["to"], *sp["wrong"]}
            if sp["gen"] == "parent_rock":
                refs = {sp["answer"], *sp["wrong"]}
            assert refs <= set(shown), (b["id"], refs - set(shown))
            if sp["gen"] == "unique_value":
                for s in refs:
                    assert NEEDS[sp["axis"]] in shown[s], (b["id"], s, sp["axis"])
            if sp["gen"] == "two_clue":
                for s in refs:
                    for axis in sp["axes"]:
                        assert NEEDS[axis] in shown[s], (b["id"], s, axis)
            if sp["gen"] == "rank":
                need = {"hardness": "mohs", "specific_gravity": "sg", "silica": "silica", "igneous_crystal_size": "grain",
                        "sediment_grain_size": "grain", "metamorphic_grade": "grade", "coal_rank": "coal_rank"}[sp["axis"]]
                assert all(need in shown[s] for s in refs), (b["id"], sp["axis"])
            if sp["gen"] == "ore":
                assert all("ore_of" in shown[s] for s in refs), b["id"]
            if sp["gen"] == "application":
                kind, _, value = sp["basis"].partition("=")
                need = {"primary_use": "use", "ore_of": "ore_of"}.get(kind)
                if need:
                    assert need in shown[sp["answer"]], (b["id"], sp["answer"])
            if sp["gen"] == "next_grade":
                assert "next" in shown[sp["from"]], b["id"]
            if sp["gen"] == "parent_rock":
                assert "next" in shown[sp["answer"]] and "rock_class" in shown[sp["answer"]], b["id"]
            checked += 1
    assert checked >= 100


def test_contested_fields_are_not_stated_asked_or_used_to_separate_a_pair():
    assert {"barite", "celestite-celestine", "marble-metamorphic", "serpentinite", "goethite-limonite"} <= set(CONTESTED)
    for slug, fields in CONTESTED.items():
        for field in fields:
            for _, b in checkpoints():
                sp = b["spec"]
                names = {sp.get("answer"), sp.get("a"), sp.get("b"), sp.get("from"), *(sp.get("wrong") or []), *(sp.get("order") or [])}
                if slug not in names:
                    continue
                axis_field = {"acid": "acid", "cleavage_planes": "cleavage_planes", "foliation": "foliation", "family": "family"}
                if sp["gen"] == "unique_value":
                    assert {"acid": "acid", "cleavage_planes": "cleavage_planes", "foliation": "foliation",
                            "family": "family"}.get(sp["axis"]) != field, (b["id"], slug, field)
                if sp["gen"] == "lookalike":
                    assert sp["answer_key"] not in {"acid": "acid", "cleavage": "cleavage_planes", "foliation": "foliation"} \
                        or {"acid": "acid", "cleavage": "cleavage_planes", "foliation": "foliation"}[sp["answer_key"]] != field
