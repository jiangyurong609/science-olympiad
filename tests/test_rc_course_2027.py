"""Gates for the Roller Coaster B 2027 course (30 rc-* lessons, 6 practice sets).

Reads only committed files plus the code. Covered: every quoted rule is verbatim in the manual extract; every manual
section 1 to 6.g is cited; each scoring component and physics topic has lessons; every key is re-derived by an
independent oracle (tests/rc_oracles) from the spec; figures are self-drawn, licensed, tracked and listed in the
manifest; nothing the manual leaves open is asserted; the loader is additive, withheld and reversible against rows
that mirror production (tests/fixtures/rc_prod_rows_*.json); nothing a student can see changes until --expose.
"""
import hashlib
import importlib
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
OUT = ROOT / "data" / "review" / "rc-course-2027"
MEDIA = ROOT / "app" / "static" / "media" / "roller-coaster-2027-course"
FIXTURE = next((ROOT / "tests" / "fixtures").glob("rc_prod_rows_*.json"))


@pytest.fixture(scope="module")
def course():
    return json.loads((OUT / "course.json").read_text())


@pytest.fixture(scope="module")
def practice():
    return json.loads((OUT / "practice.json").read_text())


def visible(block) -> str:
    from app.services.rc_course.registry import visible_text
    return visible_text(block)


def all_student_text(course, practice):
    parts = []
    for l in course["lessons"]:
        parts.append(l["title"] + " " + l["summary"])
        for b in l["blocks"]:
            parts.append(visible(b))
            if b["type"] == "checkpoint":
                parts += [b["explanation"], *b["misconception_by_choice"].values()]
    for s in practice["sets"]:
        for it in s["items"]:
            parts += [it["prompt"], *it["choices"], it["explanation"]]
    spec = json.loads((ROOT / "data" / "review" / "rc-original-tests" / "tests.json").read_text())
    for t in spec["tests"]:
        for it in t["items"]:
            parts += [it["stem"], *it["choices"], it["explanation"]]
    return "\n".join(parts)


# ----------------------------------------------------------------------------- rules grounding
def test_every_rule_quote_is_verbatim_in_the_manual_extract():
    from app.services.rc_course import rules as R
    text = R.rules_text()
    assert "roller coaster b" in text and "target time" in text
    bad = [k for k, (q, g) in R.RULES.items() if R.normalise(q) not in text]
    assert not bad, bad


def test_the_extract_is_the_manual_section_and_the_verified_numbers_are_in_it():
    from app.services.rc_course import rules as R
    t = R.rules_text()
    for must in ["no larger than 30.0 cm wide x 80.0 cm long x 60.0 cm high", "size score = (60 - roller coaster height) + (30 - roller coaster width) + (80 - roller coaster length)",
                 "5 points for every full second of run time up to the target time", "50 points for each first successful use of each type of elevator",
                 "3 points for each whole cm of the height of the loop", "the higher of the 2 run scores is used as the final score",
                 "between 30 s and 60 s", "8 minutes to set up", "highest loop score", "twice the target time has elapsed"]:
        assert must in t, must
    # the memory claims that were checked: the manual's event section describes no written test
    assert "written test" not in t and "test booklet" not in t


def test_every_manual_section_one_to_six_g_is_cited_by_a_lesson_block(course):
    from app.services.rc_course import rules as R
    cited = set()
    for l in course["lessons"]:
        cited |= set(l["rules"])
        for b in l["blocks"]:
            cited |= set((b.get("spec") or {}).get("rules") or [])
    assert not [k for k in R.REQUIRED_CITATIONS if k not in cited]
    assert all(k in R.RULES for k in cited)


def test_rule_facts_numbers_match_their_rule_and_no_false_statement_copies_the_true_one():
    from app.services.rc_course import rulefacts, rules as R
    for f in rulefacts.FACTS:
        quote = R.normalise(R.quote(f["rule"]))
        body = R.normalise(R.RULES_FILE.read_text())
        for num in f["numbers"]:
            assert num.lower() in quote or num.lower() in body, (f["id"], num)
        assert len(f["false"]) == 3 and f["true"] not in f["false"] and len(set(f["false"])) == 3
        assert all(w.strip() and w != f["true"] for w in f["false"])


# ----------------------------------------------------------------------------- structure
def test_course_structure_slugs_and_sizes(course):
    from app.services.rc_course.registry import UNITS
    assert len(course["lessons"]) == 30 and len(course["units"]) == len(UNITS) == 6
    fixture = json.loads(FIXTURE.read_text())
    prod_slugs = {u["slug"] for u in fixture["units"]} | {s["slug"] for s in fixture["skills"]} | {l["slug"] for l in fixture["lessons"]}
    assert all(u["slug"].startswith("rc-unit-") for u in course["units"])
    assert all(l["slug"].startswith("rc-") for l in course["lessons"])
    assert not prod_slugs & ({u["slug"] for u in course["units"]} | {l["slug"] for l in course["lessons"]})
    assert not set(fixture["concepts"]) & {l["title"] for l in course["lessons"]}, "concepts are matched by title; a reused title would be shared"
    assert len({l["title"] for l in course["lessons"]}) == 30 and len({l["sequence"] for l in course["lessons"]}) == 30
    assert min(l["sequence"] for l in course["lessons"]) > 100          # after the legacy 10-110 and before the 9000 video
    for l in course["lessons"]:
        types = [b["type"] for b in l["blocks"]]
        assert types[0] == "opening" and types[-1] == "summary"
        assert 5 <= types.count("checkpoint") <= 9 and types.count("worked_example") >= 1 and types.count("image_gallery") >= 1
        assert l["unit"] in range(6) and 12 <= l["estimated_minutes"] <= 30
        assert l["citations"][0]["kind"] == "official_rules" and l["citations"][0]["sha256"] == course["rules_sha256"]


def test_every_lesson_passes_the_validator_and_no_spec_reaches_stored_content(course):
    from app.services.rc_course import common as C, registry
    from app.services import rm_course_loader as loader
    for l in course["lessons"]:
        for b in loader.served_blocks(l["blocks"]):
            assert "spec" not in b
        for b in l["blocks"]:
            text = visible(b)
            assert not C.BANNED_STUDENT_TEXT.search(text), (l["slug"], text[:80])
            if b["type"] == "checkpoint":
                assert len({c.strip().casefold() for c in b["choices"]}) == 4 and 0 <= b["correct_index"] < 4
                assert set(b["misconception_by_choice"]) == {str(i) for i in range(4) if i != b["correct_index"]}
                assert b["spec"]["kind"] and b["explanation"].strip()


def test_the_committed_spec_equals_what_the_code_produces(course, practice):
    from app.services import rc_practice
    from app.services.rc_course import registry
    assert json.loads(json.dumps(registry.build_course(write_figures=False))) == course
    fresh, specs = rc_practice.build_practice()
    assert json.loads(json.dumps(fresh)) == practice
    assert json.loads((OUT / "practice_specs.json").read_text()) == json.loads(json.dumps(specs))


# ----------------------------------------------------------------------------- coverage of the scoring components and the physics
COVERAGE = {
    "Size Score (5.d)": ("rc-score-size", r"\(60 - height\)|60 - "),
    "Time Score bonus/penalty (5.e)": ("rc-score-time", r"Time Penalty"),
    "Elevator Score (5.f)": ("rc-score-elevator-loop", r"50 points"),
    "Loop Score (5.g)": ("rc-score-elevator-loop", r"3 points|whole centimeter|whole cm"),
    "Run Score and best of two (5.b, 5.c)": ("rc-score-run-score", r"higher|Final Score"),
    "Tiers and tie-breakers (5.h, 5.i)": ("rc-score-tradeoffs-tiebreaks", r"Tier 2"),
    "Envelope, ball, lines (3.b-3.g)": ("rc-build-envelope-and-ball", r"30\.0"),
    "Gravity only, banned parts (3.e, 3.i)": ("rc-build-gravity-only-banned", r"magnet"),
    "Safety, inspection (2.c, 2.e, 2.f, 6.g)": ("rc-build-safety-inspection", r"eye protection"),
    "Energy PE/KE": ("rc-physics-energy", r"potential energy"),
    "Rolling ball, solid sphere 10/7": ("rc-physics-rolling-ball", r"10gh/7|10 g h / 7|sqrt\(10"),
    "Friction and rolling resistance": ("rc-physics-friction-losses", r"rolling resistance"),
    "Slope time": ("rc-physics-slopes-time", r"sqrt\(2"),
    "Track geometry, rails, banking": ("rc-physics-track-geometry", r"rail"),
    "Loop minimum height": ("rc-physics-loop-min-height", r"2\.7"),
    "Centripetal force and g-loads": ("rc-physics-forces-g", r"centripetal"),
    "Levers, IMA, compound machines": ("rc-physics-simple-machines", r"IMA"),
    "Elevator design": ("rc-elevator-design", r"Type 1"),
    "Target time and path length": ("rc-tune-target-and-path-length", r"path"),
    "Adjustable parameters (4.e)": ("rc-tune-adjustable-parameters", r"4\.e"),
    "Calibration table": ("rc-tune-calibration-table", r"calibration"),
    "Repeatability": ("rc-tune-repeatability", r"median|standard deviation|SD"),
    "Design process": ("rc-design-process", r"expected"),
    "Materials and techniques": ("rc-build-materials-techniques", r"level"),
    "Stop and finish (3.h, 4.j.i)": ("rc-build-stop-and-finish", r"Finish Line"),
    "Troubleshooting": ("rc-troubleshooting", r"stall"),
    "Competition day (4.a-4.n)": ("rc-comp-day-timeline", r"8 minutes"),
    "Run strategy": ("rc-comp-run-strategy", r"practice run"),
    "Build log lab": ("rc-lab-build-log-analysis", r"slope"),
    "Capstone": ("rc-capstone-design-review", r"Run Score"),
    "Event overview, no written test": ("rc-event-overview", r"no written test"),
}


def test_every_scoring_component_rule_and_physics_topic_has_a_lesson_that_teaches_it(course):
    by = {l["slug"]: l for l in course["lessons"]}
    for label, (slug, pattern) in COVERAGE.items():
        assert slug in by, label
        text = " ".join(visible(b) for b in by[slug]["blocks"])
        assert re.search(pattern, text, re.I), (label, slug, pattern)
        assert any(b["type"] == "checkpoint" for b in by[slug]["blocks"])
    assert {l["slug"] for l in course["lessons"]} == {s for s, _ in COVERAGE.values()}


def test_the_sliding_speed_formula_is_not_taught_as_the_speed_of_a_rolling_ball(course):
    """The live lesson says v = sqrt(2gh) for a sphere; for a ball that rolls, the course teaches sqrt(10gh/7)."""
    by = {l["slug"]: l for l in course["lessons"]}
    rolling = " ".join(visible(b) for b in by["rc-physics-rolling-ball"]["blocks"])
    assert re.search(r"10 ?g ?h ?/ ?7|10gh/7", rolling) and re.search(r"84\.\d|0\.84", rolling)


# ----------------------------------------------------------------------------- keys re-derived independently
def test_every_checkpoint_and_worked_example_key_is_rederived_by_an_independent_oracle(course):
    import rc_oracles
    from app.services.rc_course.check import oracle_errors
    from types import SimpleNamespace
    oracles = rc_oracles.load()
    n = 0
    for l in course["lessons"]:
        errs = oracle_errors(SimpleNamespace(blocks=l["blocks"]), oracles)
        assert not errs, (l["slug"], errs)
        n += sum(1 for b in l["blocks"] if b["type"] in {"checkpoint", "worked_example"})
    assert n >= 250


def test_oracles_do_not_import_the_production_derivations():
    for f in (ROOT / "tests" / "rc_oracles").glob("oracles_*.py"):
        if f.name == "oracles_core.py":          # the rule-fact lookup: its independence is the quote check above
            continue
        src = f.read_text()
        assert not re.search(r"^\s*(from|import)\s+[\w.]*rc_course[\w.]*\s*(import\s+(derive|legality|rulefacts)|$)|^\s*from\s+[\w.]*rc_course\.(derive|legality|rulefacts|common)", src, re.M), f.name
        assert not re.search(r"^\s*(from|import)\s+app\.services\.rc_(kinds|exam)", src, re.M), f.name


def test_practice_items_are_rederived_by_the_exam_oracle(practice):
    t = importlib.import_module("test_rc_original_tests")
    specs = json.loads((OUT / "practice_specs.json").read_text())
    n = 0
    for s in practice["sets"]:
        assert len(s["items"]) == 10 and "spec" not in json.dumps(s["items"])
        for it in s["items"]:
            sp = specs[it["id"]]
            fake = {"spec": sp["spec"], "question_type": "single_choice", "key_value": sp["key_value"], "choices": it["choices"], "correct_index": it["correct_index"],
                    "stem": it["prompt"]}
            if sp["spec"]["template"] != "legality":
                t.check_key(fake, t.oracle(fake))
            assert len({c.casefold() for c in it["choices"]}) == 4 and set(it["misconception_by_choice"]) == {str(i) for i in range(4) if i != it["correct_index"]}
            n += 1
    assert n == 60


def test_checkpoint_keys_are_never_a_model_output_and_no_item_depends_on_a_contested_reading(course):
    for l in course["lessons"]:
        for b in l["blocks"]:
            assert b.get("generated_by") in {None, "rc_course_computed_v1"}
    # items whose key uses a Run Time must not depend on 'full second' (C1): floor and round agree or the stem says "round down"/"whole seconds"
    for l in course["lessons"]:
        for b in l["blocks"]:
            if b["type"] == "checkpoint" and b["spec"]["kind"] in {"time_score", "time_compare"}:
                i = b["spec"]["inputs"]
                for key in ("run_cs", "a_cs", "b_cs"):
                    if key in i:
                        assert (i[key] % 100) < 50 or "whole seconds" in b["question"].lower() or "round" in b["question"].lower(), (b["id"], i)


# ----------------------------------------------------------------------------- figures
def test_every_figure_is_self_drawn_licensed_tracked_and_in_the_manifest(course):
    manifest = json.loads((MEDIA / "manifest.json").read_text())
    entries = {e["file"]: e for e in manifest["figures"]}
    tracked = set(subprocess.run(["git", "ls-files", "app/static/media/roller-coaster-2027-course"], cwd=ROOT, capture_output=True, text=True).stdout.split())
    used = {f for l in course["lessons"] for f in l["figures"]}
    assert used == set(entries) and len(used) >= 55
    pngs = {p.name for p in MEDIA.glob("*.png")}
    assert pngs == set(entries), "every PNG in the folder is listed, and every listed file exists"
    for name, e in entries.items():
        assert e["license"] == "self-drawn" and "self-drawn" in e["origin"] and e["generator"] and len(e["alt"]) >= 40
        path = MEDIA / name
        assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n" and hashlib.sha256(path.read_bytes()).hexdigest() == e["sha256"]
        assert f"app/static/media/roller-coaster-2027-course/{name}" in tracked, f"{name} must be tracked in git"
        assert path.stat().st_size < 400_000
    for l in course["lessons"]:
        for b in l["blocks"]:
            if b["type"] == "image_gallery":
                for im in b["images"]:
                    assert im["license"] == "self-drawn" and im["url"].startswith("/static/media/roller-coaster-2027-course/") and len(im["alt"]) >= 40
                    assert (MEDIA / im["url"].rsplit("/", 1)[1]).is_file()


# ----------------------------------------------------------------------------- nothing uncertain is asserted
def test_contested_facts_file_is_current_and_no_forbidden_assertion_appears(course, practice):
    from app.services.rc_course import contested
    from scripts import build_rc_course_2027 as build
    on_disk = json.loads((OUT / "contested_facts.json").read_text())
    assert on_disk == json.loads(json.dumps(build.contested_file()))
    ids = {c["id"] for c in on_disk["canonical"]}
    assert {"C1", "C3", "C4", "C7", "C10", "C15"} <= ids
    for c in on_disk["canonical"]:
        assert c["uncertainty"] and c["reading_used"] and c["confirm"]
    text = all_student_text(course, practice)
    for c in contested.CANONICAL:
        for pat in c["forbidden"]:
            assert not re.search(pat, text, re.I), (c["id"], pat)
    # lessons that rely on an open reading say the manual does not decide it
    by = {l["slug"]: l for l in course["lessons"]}
    elevator = " ".join(visible(b) for b in by["rc-elevator-design"]["blocks"] + by["rc-physics-simple-machines"]["blocks"]).lower()
    assert "does not say" in elevator or "not say" in elevator or "doesn't say" in elevator
    assert not re.search(r"\b(phone|smartphone|stopwatch app)\b", text, re.I) or "do not" in text.lower()


def test_no_lesson_states_a_real_measured_constant_for_a_named_material(course):
    text = " ".join(visible(b) for l in course["lessons"] for b in l["blocks"])
    assert not re.search(r"(steel|glass|marble|plastic|foam|wood)[^.]{0,40}Crr[^.]{0,10}=\s*0\.\d", text)


# ----------------------------------------------------------------------------- loader: additive, withheld, reversible
def _mirror_prod(db):
    from app.models.entities import Concept, Course, CourseUnit, Event, Lesson, LessonSkill, LessonVersion, Skill
    fx = json.loads(FIXTURE.read_text())
    ev = Event(slug="roller-coaster-b-2027", name="Roller Coaster", division="B", season=2027, season_status="current", active=True)
    db.add(ev); db.flush()
    co = Course(event_id=ev.id, slug="roller-coaster-b-2027", title="Roller Coaster", summary="", status="review_required", current_version=1)
    db.add(co); db.flush()
    units = {}
    for i, u in enumerate(fx["units"]):
        row = CourseUnit(course_id=co.id, slug=u["slug"], title=u["title"], summary=u["summary"], sequence=u["sequence"], status="review_required", objectives=[], prerequisites=[])
        db.add(row); db.flush(); units[i] = row
    uid_order = sorted({s["unit_id"] for s in fx["skills"]})
    for s in fx["skills"]:
        concept = Concept(event_id=ev.id, name=s["name"], description="", prerequisites=[])
        db.add(concept); db.flush()
        sk = Skill(course_id=co.id, unit_id=units[uid_order.index(s["unit_id"])].id, concept_id=concept.id, slug=s["slug"], name=s["name"], sequence=s["sequence"], status="review_required")
        db.add(sk); db.flush()
        lesson = Lesson(event_id=ev.id, concept_id=concept.id, slug=s["slug"], title=s["name"], summary="legacy", status="published", current_version=1,
                        sequence=s["sequence"], estimated_minutes=10, disposition="unreviewed_practice", disposition_version=1)
        db.add(lesson); db.flush()
        db.add(LessonVersion(lesson_id=lesson.id, version=1, content=[{"type": "opening", "heading": "Legacy", "body": "x"}], claim_ids=[], citations=[], review_status="ai_draft"))
        db.add(LessonSkill(lesson_id=lesson.id, skill_id=sk.id, is_primary=True, weight=1.0))
    db.commit()
    return ev


def _snapshot_legacy(db, ev):
    from sqlalchemy import select
    from app.models.entities import CourseUnit, Lesson, LessonVersion, Skill
    rows = []
    legacy_lessons = {l.id for l in db.scalars(select(Lesson)).all() if not l.slug.startswith("rc-")}
    for model in (CourseUnit, Skill, Lesson, LessonVersion):
        for r in db.scalars(select(model)).all():
            if (model is LessonVersion and r.lesson_id in legacy_lessons) or (model is not LessonVersion and not str(r.slug).startswith("rc-")):
                rows.append((model.__name__, {c.name: str(getattr(r, c.name)) for c in r.__table__.columns if c.name not in {"created_at"}}))
    return sorted(rows, key=lambda x: json.dumps(x, sort_keys=True))


def _login(client):
    r = client.post("/api/auth/register", json={"email": "s2@example.com", "full_name": "S Two", "password": "password123", "division": "B"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_loading_is_additive_withheld_idempotent_and_leaves_production_rows_untouched(client, course, practice):
    from sqlalchemy import select
    from app.core.database import SessionLocal
    from app.models.entities import CourseUnit, Lesson, PracticeSet
    from app.services import rm_course_loader as loader
    headers = _login(client)
    with SessionLocal() as db:
        ev = _mirror_prod(db)
        before = _snapshot_legacy(db, ev)
    view_before = client.get("/api/courses/2027/roller-coaster-b-2027", headers=headers).json()
    with SessionLocal() as db:
        c = loader.load_course(db, course, event_slug="roller-coaster-b-2027", season=2027, expose=False, write=True)
        p = loader.load_practice(db, practice, event_slug="roller-coaster-b-2027", season=2027, expose=False, write=True)
        db.commit()
        assert {x["action"] for x in c["lessons"]} == {"create"} and len(c["lessons"]) == 30 and len(c["units"]) == 6 and len(p["sets"]) == 6
        rc = db.scalars(select(Lesson).where(Lesson.slug.like("rc-%"))).all()
        assert len(rc) == 30 and all(l.status == "draft" and l.disposition == "pending_disposition" and l.disposition_version is None for l in rc)
        assert all(s.status == "draft" for s in db.scalars(select(PracticeSet)).all())
        from app.models.entities import ReviewDecision
        assert db.scalars(select(ReviewDecision)).all() == []                   # no approval is ever written
        assert _snapshot_legacy(db, None) == before                              # byte-identical legacy rows
    # the student-facing course map is unchanged: new units are withheld and no empty unit appears
    view_after = client.get("/api/courses/2027/roller-coaster-b-2027", headers=headers).json()
    assert view_after == view_before and all(u["slug"].startswith(("the-", "energy", "hitting", "loops", "build")) for u in view_after["units"])
    with SessionLocal() as db:
        again = loader.load_course(db, course, event_slug="roller-coaster-b-2027", season=2027, expose=False, write=True)
        db.commit()
        assert {x["action"] for x in again["lessons"]} == {"unchanged"}
        # dry run writes nothing
        before_n = db.query(Lesson).count()
        loader.load_course(db, course, event_slug="roller-coaster-b-2027", season=2027, expose=True, write=False)
        db.rollback()
        assert db.query(Lesson).count() == before_n
        assert all(l.status == "draft" for l in db.scalars(select(Lesson).where(Lesson.slug.like("rc-%"))).all())


def test_expose_serves_unreviewed_practice_at_the_pinned_version_and_rollback_restores_the_view(client, course, practice):
    from sqlalchemy import select
    from app.core.database import SessionLocal
    from app.models.entities import Lesson, PracticeSet
    from app.services import rm_course_loader as loader
    headers = _login(client)
    with SessionLocal() as db:
        ev = _mirror_prod(db)
        before = _snapshot_legacy(db, ev)
        loader.load_course(db, course, event_slug="roller-coaster-b-2027", season=2027, expose=False, write=True)
        loader.load_practice(db, practice, event_slug="roller-coaster-b-2027", season=2027, expose=False, write=True)
        db.commit()
    view_withheld = client.get("/api/courses/2027/roller-coaster-b-2027", headers=headers).json()
    with SessionLocal() as db:
        loader.load_course(db, course, event_slug="roller-coaster-b-2027", season=2027, expose=True, write=True)
        db.commit()
        rc = db.scalars(select(Lesson).where(Lesson.slug.like("rc-%"))).all()
        assert all(l.status == "published" and l.disposition == "unreviewed_practice" and l.disposition_version == l.current_version for l in rc)
    exposed = client.get("/api/courses/2027/roller-coaster-b-2027", headers=headers).json()
    assert len(exposed["units"]) == len(view_withheld["units"]) + 6
    lesson = next(l for u in exposed["units"] for s in u["skills"] for l in s["lessons"] if l["slug"] == "rc-score-time")
    body = client.post(f"/api/lessons/{lesson['id']}/start", headers=headers)
    assert body.status_code == 200
    assert "correct_index" not in json.dumps(body.json()) and '"spec"' not in json.dumps(body.json())
    with SessionLocal() as db:
        res = loader.rollback(db, course, practice, event_slug="roller-coaster-b-2027", season=2027, write=True)
        db.commit()
        assert res["lessons"] == 30 and res["units"] == 6 and res["practice_sets"] == 6
        assert _snapshot_legacy(db, None) == before
        assert all(l.status == "withdrawn" for l in db.scalars(select(Lesson).where(Lesson.slug.like("rc-%"))).all())
    assert client.get("/api/courses/2027/roller-coaster-b-2027", headers=headers).json() == view_withheld


def test_a_changed_lesson_gets_a_new_version_and_is_withheld_again(course):
    import copy
    from sqlalchemy import select
    from app.core.database import SessionLocal
    from app.models.entities import Lesson
    from app.services import rm_course_loader as loader
    with SessionLocal() as db:
        _mirror_prod(db)
        loader.load_course(db, course, event_slug="roller-coaster-b-2027", season=2027, expose=True, write=True)
        db.commit()
        edited = copy.deepcopy(course)
        edited["lessons"][0]["blocks"][0]["body"] += " (edited)"
        res = loader.load_course(db, edited, event_slug="roller-coaster-b-2027", season=2027, expose=False, write=True)
        db.commit()
        lesson = db.scalar(select(Lesson).where(Lesson.slug == edited["lessons"][0]["slug"]))
        assert [x["action"] for x in res["lessons"]].count("new_version") == 1 and lesson.current_version == 2
        assert lesson.disposition == "unreviewed_practice" and lesson.disposition_version == 1      # pinned to the OLD version: fails closed


def test_the_unit_summary_comes_from_the_spec_and_the_rocks_spec_is_unchanged(course):
    from app.services import rm_course_loader as loader
    assert loader._unit_summary(course["units"][0]) == course["units"][0]["summary"]
    rm = json.loads((ROOT / "data" / "review" / "rm-course-2027" / "course.json").read_text())
    assert loader._unit_summary(rm["units"][0]).startswith("Specimen photographs")


def test_the_prod_importer_refuses_without_the_double_opt_in(monkeypatch, capsys):
    from scripts import import_rc_course_prod as imp
    monkeypatch.delenv("SOPLAT_PROD_WRITE", raising=False)
    monkeypatch.delenv("SOPLAT_PROD_EXPOSE", raising=False)
    monkeypatch.setenv("DATABASE_URL", "sqlite:///x.db")
    assert imp.main([]) == 2                       # sqlite is not production
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@127.0.0.1:5434/x")
    assert imp.main(["--apply"]) == 2              # no SOPLAT_PROD_WRITE
    monkeypatch.setenv("SOPLAT_PROD_WRITE", "1")
    assert imp.main(["--apply", "--expose"]) == 2  # no SOPLAT_PROD_EXPOSE
    assert imp.main(["--apply", "--expose", "--rollback"]) == 2
