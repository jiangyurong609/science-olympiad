"""Tests for the Dynamic Planet 2027 (Earth's Fresh Waters) course.

Covers: required-topic coverage, the keyword/term audit, re-derivation of every computed
checkpoint key, figure files tracked + licensed, the gate record, and that nothing in the build or
import path approves a claim or a lesson by bypassing a gate. The tests read the tracked bundle
(`data/courses/dynamic-planet-b-2027-fw.bundle.json`) and the lesson modules; they never call a model.
"""
from __future__ import annotations

import ast
import gzip
import json
import math
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

from app.services import lesson_blocks
from app.services.fw_course import derive as D
from app.services.fw_course import registry
from app.services.fw_course.common import FIG_LICENSE, MEDIA_DIR, Refuse, checkpoint, fnum
from scripts.audit_fw_course import fold, has_term, load_topics, needed_hits

ROOT = Path(__file__).resolve().parent.parent
BLUEPRINT = ROOT / "data" / "courses" / "dynamic-planet-b-2027-fw.json"
BUNDLE = ROOT / "data" / "courses" / "dynamic-planet-b-2027-fw.bundle.json"
SOURCES = ROOT / "data" / "courses" / "dynamic-planet-b-2027-fw.sources.json.gz"
GATE_LOG = ROOT / "data" / "courses" / "dynamic-planet-b-2027-fw.gate_log.json"
MANIFEST = MEDIA_DIR / "manifest.json"


@pytest.fixture(scope="module")
def bundle() -> dict:
    return json.loads(BUNDLE.read_text())


@pytest.fixture(scope="module")
def blueprint() -> dict:
    return json.loads(BLUEPRINT.read_text())


def block_text(block: dict) -> str:
    skip = {"type", "id", "passage_refs", "claim_refs", "passage_ids", "claim_ids", "correct_index",
            "misconception_by_choice", "cognitive_level", "generated_by", "computed", "gate", "figure_ids",
            "images", "cite_terms"}
    parts: list[str] = []

    def walk(node):
        if isinstance(node, str):
            parts.append(node)
        elif isinstance(node, dict):
            for k, v in node.items():
                if k not in skip:
                    walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(block)
    for image in block.get("images") or []:
        parts.extend(str(image.get(k, "")) for k in ("alt", "label", "note"))
    return fold(" ".join(parts))


# ------------------------------------------------------------------ 1. required-topic coverage
def test_every_scope_topic_has_a_blueprint_lesson(blueprint):
    topics = {t["id"] for t in load_topics()}
    covered = Counter(c for u in blueprint["units"] for l in u["lessons"] for c in l["covers"])
    assert not (topics - set(covered)), f"scope items with no lesson: {sorted(topics - set(covered))}"
    assert not (set(covered) - topics), "a lesson claims a topic id that is not in the manifest"


def test_scope_manifest_matches_the_official_outline():
    """The manifest was written from the manual's section 3; every sub-item letter+numeral is present."""
    scope = (ROOT / "docs" / "season_2027" / "manual_scope" / "dynamic-planet.md").read_text()
    ids = {t["scope"] for t in load_topics()}
    for letter, count in {"a": 2, "b": 3, "c": 3, "d": 4, "e": 5, "f": 4, "g": 6, "h": 5, "i": 2, "j": 3, "k": 4}.items():
        for n in range(1, count + 1):
            assert f"3.{letter}.{['', 'i', 'ii', 'iii', 'iv', 'v', 'vi'][n]}" in ids
    assert "Hydrologic cycle, water budgets, and the critical zone" in scope


def test_course_has_every_lesson_in_the_bundle(bundle, blueprint):
    want = [l["slug"] for u in blueprint["units"] for l in u["lessons"]]
    got = [l["slug"] for l in bundle["lessons"]]
    assert sorted(got) == sorted(want)
    assert len(want) >= 30


def test_every_topic_is_taught_and_grounded_in_the_bundle(bundle):
    """>=1 lesson teaches the topic (enough of its terms) AND a block that names a term cites passages."""
    problems = []
    for t in load_topics():
        terms = [fold(x) for x in t["terms"]]
        need = needed_hits(t)
        ok_taught = ok_grounded = False
        for lesson in bundle["lessons"]:
            texts = [(b, block_text(b)) for b in lesson["blocks"]]
            full = " ".join(tx for _, tx in texts)
            if sum(1 for term in terms if has_term(term, full)) >= need:
                ok_taught = True
                if any(b.get("passage_refs") and any(has_term(term, tx) for term in terms) for b, tx in texts):
                    ok_grounded = True
        if not ok_taught or not ok_grounded:
            problems.append((t["id"], "taught" if ok_taught else "NOT taught", "grounded" if ok_grounded else "NOT grounded"))
    assert not problems, problems


# ------------------------------------------------------------------ 2. term audit
def test_required_terms_all_appear_in_the_course(bundle):
    full = " ".join(block_text(b) for l in bundle["lessons"] for b in l["blocks"])
    missing = [(t["id"], term) for t in load_topics() for term in t["terms"] if not has_term(term, full)]
    assert not missing, f"required terms that appear nowhere in the lessons: {missing}"


@pytest.mark.parametrize("term", [
    "Strahler", "hydraulic head", "hydraulic gradient", "potentiometric", "cone of depression", "karst",
    "sinkhole", "thermocline", "epilimnion", "hypolimnion", "recurrence interval", "hydrograph", "rating curve",
    "water table", "porosity", "permeability", "sinuosity", "knickpoint", "orographic", "rain shadow",
    "continentality", "lake effect", "playa", "evaporite", "bog", "fen", "marsh", "swamp", "cross-bedding",
    "mud crack", "paleochannel", "eutrophication", "residence time", "oxbow", "natural levee", "alluvial fan"])
def test_named_scope_term_appears(bundle, term):
    full = " ".join(block_text(b) for l in bundle["lessons"] for b in l["blocks"])
    assert has_term(term, full), term


# ------------------------------------------------------------------ 3. lesson structure
def test_every_lesson_has_the_full_set_of_parts(bundle):
    for lesson in bundle["lessons"]:
        blocks = lesson["blocks"]
        kinds = [b["type"] for b in blocks]
        slug = lesson["slug"]
        assert kinds[0] == "opening" and kinds[-1] == "summary", slug
        assert sum(k in {"property_cards", "steps"} for k in kinds) >= 1, slug
        assert kinds.count("image_gallery") == 1, slug
        assert kinds.count("worked_example") >= 1, slug
        computed = [b for b in blocks if b["type"] == "checkpoint" and b.get("generated_by") == "fw_course_computed_v1"]
        assert len(computed) >= 4, f"{slug}: only {len(computed)} computed checkpoints"
        assert sum(b["type"] == "checkpoint" for b in blocks) <= 12, slug
        assert any(b.get("cognitive_level") in {"application", "transfer"} for b in blocks
                   if b["type"] == "checkpoint"), slug
        for b in blocks:
            if b["type"] in {"property_cards", "steps", "worked_example", "checkpoint"}:
                assert b.get("passage_refs"), f"{slug}: {b['type']} block {b.get('id') or b.get('heading')} cites no passage"
        assert not lesson_blocks.ungradeable_checkpoints(
            [{**b, "correct_index": b.get("correct_index")} for b in blocks]), slug


def test_no_lesson_teaches_the_absence_of_its_own_evidence(bundle):
    from scripts.author_course_from_blueprint import ABSENCE
    for lesson in bundle["lessons"]:
        for b in lesson["blocks"]:
            text = json.dumps({k: v for k, v in b.items() if k not in {"passage_refs", "claim_refs", "gate", "computed"}})
            assert len(ABSENCE.findall(text)) < 2, (lesson["slug"], b.get("id") or b["type"])


def test_no_block_sends_a_student_to_material_they_never_saw(bundle):
    from app.services.course_quality import blocks_citing_an_unavailable_source, blocks_referencing_absent_media
    for lesson in bundle["lessons"]:
        assert not blocks_citing_an_unavailable_source(lesson["blocks"]), lesson["slug"]
        assert not blocks_referencing_absent_media(lesson["blocks"]), lesson["slug"]


def test_student_view_never_carries_keys_or_gate_data(bundle):
    for lesson in bundle["lessons"]:
        for index, b in enumerate(lesson["blocks"]):
            safe = lesson_blocks.student_safe(b, index)
            for forbidden in ("correct_index", "answer_index", "computed", "gate", "generated_by",
                              "misconception_by_choice", "explanation", "passage_refs", "claim_refs", "cite_terms"):
                assert forbidden not in safe, (lesson["slug"], forbidden)


# ------------------------------------------------------------------ 4. computed checkpoint keys re-derive
def test_every_module_builds_and_validates():
    mods = registry.lesson_modules()
    assert len(mods) >= 30
    for slug in sorted(mods):
        extras = registry.build_lesson(slug, write_figures=False)
        errors, _ = registry.validate_extras(slug, extras, check_files=False)
        assert not errors, (slug, errors)


def test_builds_are_deterministic():
    for slug in sorted(registry.lesson_modules())[:6]:
        a = registry.build_lesson(slug, write_figures=False)
        b = registry.build_lesson(slug, write_figures=False)
        assert [c["choices"] for c in a.checkpoints] == [c["choices"] for c in b.checkpoints]
        assert [c["correct_index"] for c in a.checkpoints] == [c["correct_index"] for c in b.checkpoints]
        assert a.facts == b.facts


def test_derived_answers_match_the_recorded_keys():
    n = 0
    for slug in sorted(registry.lesson_modules()):
        extras = registry.build_lesson(slug, write_figures=False)
        for c in extras.checkpoints:
            rec = c["computed"]
            kind = rec.get("kind")
            if kind in D.DERIVE and "inputs" in rec:
                got = D.DERIVE[kind](**rec["inputs"])
                if isinstance(got, (int, float)) and isinstance(rec.get("answer"), (int, float)):
                    assert math.isclose(got, rec["answer"], rel_tol=1e-9, abs_tol=1e-9), (c["id"], kind)
                    n += 1
    assert n >= 60, f"only {n} numeric keys were re-derived"


def test_bundle_checkpoints_are_exactly_what_the_modules_produce(bundle):
    """The shipped course is the generators' output: no hand edit can drift a key from its derivation."""
    by_slug = {l["slug"]: l for l in bundle["lessons"]}
    for slug, lesson in by_slug.items():
        extras = registry.build_lesson(slug, write_figures=False)
        shipped = {b["id"]: b for b in lesson["blocks"] if b["type"] == "checkpoint"}
        for c in extras.checkpoints:
            if c["id"] not in shipped:
                continue  # the grounding step may drop a block that no passage supports (reported)
            s = shipped[c["id"]]
            assert (s["question"], s["choices"], s["correct_index"]) == (c["question"], c["choices"], c["correct_index"]), c["id"]
            assert s["computed"] == json.loads(json.dumps(c["computed"])), c["id"]


@pytest.mark.parametrize("fn,args,want", [
    (D.residence_time, (1000.0, 40.0), 25.0),
    (D.storage_change, (1050, 640, 380), 30),
    (D.runoff_ratio, (450, 1250), 0.36),
    (D.discharge, (12.5, 0.8), 10.0),
    (D.hydraulic_radius, (12.0, 10.0), 1.2),
    (D.rect_wetted_perimeter, (10.0, 1.0), 12.0),
    (D.sinuosity, (15.0, 10.0), 1.5),
    (D.recurrence_interval, (49, 1), 50.0),
    (D.recurrence_interval, (49, 5), 10.0),
    (D.exceedance_probability, (100,), 0.01),
    (D.drainage_density, (45.0, 30.0), 1.5),
    (D.hydraulic_gradient, (105.0, 100.0, 250.0), 0.02),
    (D.darcy_flux, (10.0, 0.02), 0.2),
    (D.porosity, (30.0, 100.0), 0.3),
    (D.bifurcation_ratio, (8, 2), 4.0),
    (D.map_distance, (4.0, 24000), 0.96),
    (D.mass_load, (2.0, 5.0), 864.0),
    (D.dilution_mix, (10.0, 2.0, 2.0, 8.0), 3.6),
])
def test_derive_functions_pin_hand_worked_values(fn, args, want):
    assert math.isclose(fn(*args), want, rel_tol=1e-9)


def test_prob_at_least_one_flood():
    assert math.isclose(D.prob_at_least_one(100, 10), 1 - 0.99 ** 10)
    assert 0.09 < D.prob_at_least_one(100, 10) < 0.10     # the classic "100-year flood in a decade" ~ 9.6%


def test_strahler_two_unequal_orders_do_not_raise_order():
    # a second-order stream is joined by a first-order stream: the result stays second order
    tree = {"out": ["a", "b"], "a": ["c", "d"]}            # a = 1+1 -> 2 ; out = 2 (a) + 1 (b) -> stays 2
    orders = D.strahler_orders(tree)
    assert orders["a"] == 2 and orders["out"] == 2
    tree2 = {"out": ["a", "b"], "a": ["c", "d"], "b": ["e", "f"]}   # 2 + 2 -> 3
    assert D.strahler_orders(tree2)["out"] == 3


def test_checkpoint_builder_refuses_ties_and_bad_input():
    import random
    rng = random.Random(1)
    with pytest.raises(Refuse):
        checkpoint("x", "h", "stem stem stem stem stem", "A", [("A", "m"), ("B", "m"), ("C", "m")], "e", "recall", rng)
    with pytest.raises(Refuse):
        checkpoint("x", "h", "stem stem stem stem stem", "A", [("B", "m"), ("C", "m")], "e", "recall", rng)
    with pytest.raises(Refuse):
        checkpoint("x", "h", "stem stem stem stem stem", "A", [("B", "m"), ("C", "m"), ("D", "m")], "", "recall", rng)


# ------------------------------------------------------------------ 5. figures: tracked + licensed
def _image_urls(bundle):
    return sorted({i["url"] for l in bundle["lessons"] for b in l["blocks"] for i in (b.get("images") or [])})


def test_figures_exist_are_tracked_and_licensed(bundle):
    urls = _image_urls(bundle)
    assert len(urls) >= 60, f"only {len(urls)} figures"
    manifest = {e["file"]: e for e in json.loads(MANIFEST.read_text())["figures"]}
    tracked = set(subprocess.run(["git", "ls-files", "app/static/media/dynamic-planet-2027-course"], cwd=ROOT,
                                 capture_output=True, text=True).stdout.split())
    for url in urls:
        name = url.rsplit("/", 1)[1]
        path = MEDIA_DIR / name
        assert path.exists(), url
        assert f"app/static/media/dynamic-planet-2027-course/{name}" in tracked, f"{name} is not tracked in git"
        entry = manifest[name]
        assert entry["license"] == FIG_LICENSE and entry["attribution"] and entry["generator"].startswith("fw_course.")
        assert entry["sha256"] and entry["bytes"] == path.stat().st_size
        assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    for lesson in bundle["lessons"]:
        for b in lesson["blocks"]:
            for image in b.get("images") or []:
                assert image["alt"] and len(image["alt"]) >= 40 and image["license"] and image["attribution"]


def test_no_unlisted_figure_files():
    manifest = {e["file"] for e in json.loads(MANIFEST.read_text())["figures"]}
    on_disk = {p.name for p in MEDIA_DIR.glob("*.png")}
    assert on_disk == manifest, (sorted(on_disk - manifest), sorted(manifest - on_disk))


# ------------------------------------------------------------------ 6. gates
def test_every_shipped_checkpoint_cleared_three_unanimous_rounds(bundle):
    bad = []
    for lesson in bundle["lessons"]:
        for b in lesson["blocks"]:
            if b["type"] == "checkpoint":
                gate = b.get("gate") or {}
                if not (gate.get("unanimous") is True and gate.get("rounds", 0) >= 3):
                    bad.append((lesson["slug"], b["id"]))
    assert not bad, bad[:10]


def test_gate_log_records_rejections():
    log = json.loads(GATE_LOG.read_text())
    assert log["runs"], "the gate has never been run"
    for r in log["rejections"]:
        assert r["reasons"] and r["action"] in {"removed", "kept_flagged"}


# ------------------------------------------------------------------ 7. nothing approved by bypassing a gate
def test_no_claim_in_the_bundle_was_approved(bundle):
    assert bundle["claims"], "no claims linked"
    assert not [k for k, c in bundle["claims"].items() if c["approved_locally"]]


def test_build_and_import_code_never_approves_or_grants_by_itself():
    for name in ("import_fw_course.py", "enrich_fw_course.py", "gate_fw_checkpoints.py", "export_fw_course.py",
                 "seed_fw_sources_from_prod.py", "audit_fw_course.py"):
        tree = ast.parse((ROOT / "scripts" / name).read_text())
        for node in ast.walk(tree):
            # no ScientificClaim(...approved=True) and no `claim.approved = True`
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "ScientificClaim":
                for kw in node.keywords:
                    assert not (kw.arg == "approved" and isinstance(kw.value, ast.Constant) and kw.value.value is True), name
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Attribute) and t.attr == "approved" for t in node.targets):
                assert not (isinstance(node.value, ast.Constant) and node.value.value is True), (name, ".approved = True")
        source = (ROOT / "scripts" / name).read_text()
        assert "ReviewDecision" not in source.replace("No ReviewDecision", "").replace("no ReviewDecision", ""), name
    # the import grants exposure ONLY through the explicit, separately-flagged path
    text = (ROOT / "scripts" / "import_fw_course.py").read_text()
    assert text.count('disposition = "unreviewed_practice"') == 1
    assert 'disposition="pending_disposition"' in text


def test_import_refuses_prod_write_without_the_env_flag():
    r = subprocess.run([sys.executable, "-m", "scripts.import_fw_course", "--target", "prod", "--apply"], cwd=ROOT,
                       capture_output=True, text=True, env={"PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin",
                                                            "DATABASE_URL": "postgresql+psycopg2://x:y@127.0.0.1:1/z",
                                                            "PYTHONPATH": str(ROOT)})
    assert r.returncode == 2 and "SOPLAT_PROD_WRITE" in r.stderr


def test_import_refuses_a_sqlite_target_for_prod():
    r = subprocess.run([sys.executable, "-m", "scripts.import_fw_course", "--target", "prod"], cwd=ROOT,
                       capture_output=True, text=True, env={"PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin",
                                                            "DATABASE_URL": "sqlite:///./nonexistent.db",
                                                            "PYTHONPATH": str(ROOT)})
    assert r.returncode == 2


# ------------------------------------------------------------------ 8. bundle sources are open and cited
def test_every_cited_source_is_open_and_in_the_bundle(bundle):
    payload = json.loads(gzip.decompress(SOURCES.read_bytes()).decode())
    for url in bundle["source_urls"]:
        assert url in payload and payload[url]["text"], url
        assert not url.startswith("local://"), "an imported past test is never teaching evidence"
        assert payload[url]["rights_status"] in {"public_domain", "fact_grounding_allowed", "approved_with_attribution",
                                                 "derivative_generation_allowed"} or "wikipedia" in url, (url, payload[url]["rights_status"])
    for ref in bundle["passages"].values():
        assert ref["url"] in payload


def test_bundle_matches_the_course_blueprint_order(bundle, blueprint):
    seq = {l["slug"]: l["sequence"] for l in bundle["lessons"]}
    order = [l["slug"] for u in blueprint["units"] for l in u["lessons"]]
    assert sorted(order, key=lambda s: seq[s]) == order
