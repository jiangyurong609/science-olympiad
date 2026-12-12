"""Independent numeric, topic, delivery and rollback checks for freshwater expansion."""

import copy
import json
from unittest.mock import patch
import pytest
from app.services.dp_coach_mocks import SPEC_PATH, generate_suite, INSTRUCTIONS
from app.services import dp_exam_profile as profile, dp_exam_loader as loader


@pytest.fixture(scope="module")
def suite():
    return json.loads(SPEC_PATH.read_text())


def test_blueprint_scope_workload_and_reproducibility(suite):
    assert generate_suite() == suite
    cases = []
    figures = []
    for t in suite["tests"]:
        assert profile.check_profile(profile.summarize(t["items"])) == []
        assert set(t["profile"]["topic_count"]) == set(profile.TOPIC_LABEL)
        assert "Two Class II calculators" in t["instructions"]
        assert t["duration_minutes"] == 50
        assert t["timing_target"]["student_calibrated"] is False
        assert (
            t["timing_target"]["estimated_work_seconds"]
            + t["timing_target"]["review_buffer_seconds"]
            == 3000
        )
        assert sum(i["tiebreaker"] for i in t["items"]) >= 1
        for i in t["items"]:
            assert i["science_source"] and i["rubric"]
            if "coach_case" in (i.get("spec") or {}):
                cases.append(i["stem"])
        figures += [s["figure"]["sha256"] for s in t["scenarios"]]
    assert len(cases) >= 38 and len(set(cases)) == len(cases)
    # Revised originals intentionally retain their original scenario data.
    fresh_figures = [sc["figure"]["sha256"] for t in suite["tests"][:3] for sc in t["scenarios"]]
    assert len(set(fresh_figures)) == len(fresh_figures)


def test_independent_numeric_and_property_oracles(suite):
    from test_dp_original_tests import oracle, oracle_calc, oracle_explain

    for t in suite["tests"]:
        scenes = {sc["scenario"]: sc for sc in t["scenarios"]}
        for i in t["items"]:
            if i["kind"] in {"concept", "load_pair"}:
                continue
            d = copy.deepcopy(scenes[i["scenario"]]["data"]) if i["scenario"] else None
            if d and i["kind"] == "aquifer":
                for w in d["wells"]:
                    if w["role"] == "confined_nonflowing":
                        w["role"] = "confined_dry"
            if i["kind"] == "calc":
                expected = oracle_calc(i["spec"]["template"], i["spec"]["params"])
            elif i.get("explain"):
                expected = oracle_explain(i["kind"], i["ask"], d, i["stem"])
                assert all(v.lower() in i["answer"].lower() for v in expected)
                continue
            elif i["kind"] == "karst_section" and i["ask"] == "id_shale":
                import re

                letter = re.search(r"marked ([A-F])", i["stem"]).group(1)
                assert d["letter_of"]["shale"] == letter
                assert "low-permeability" in i["choices"][i["correct_index"]]
                continue
            else:
                expected = oracle(i["kind"], i["ask"], d, i["stem"], i)
            if i["question_type"] == "numeric":
                assert i["answer"] == pytest.approx(round(float(expected), i["decimals"]))
                assert 0 <= i["tolerance"] <= 0.5 * 10 ** (-i["decimals"])
            elif (
                isinstance(expected, str)
                and expected == "Saturated, with little or no standing water"
            ):
                assert i["key_value"] == "Rare or brief standing water (fewer than 3 months)"
            elif isinstance(expected, (int, float)):
                if i["kind"] == "calc":
                    import re

                    printed = re.search(
                        r"-?\d+(?:\.\d+)?", i["choices"][i["correct_index"]]
                    ).group()
                    expected = round(expected, len(printed.split(".")[1]) if "." in printed else 0)
                assert float(i["key_value"]) == pytest.approx(
                    float(expected), abs=max(i.get("tolerance", 0), 0.01)
                )
            else:
                assert i["key_value"] == expected
    for t in suite["tests"]:
        for sc in t["scenarios"]:
            if sc["kind"] != "load_pair":
                continue
            d = sc["data"]
            flux = [c * q * 1000 / 1000 for c, q in zip(d["nitrate_mg_l"], d["discharge_m3_s"])]
            for i in t["items"]:
                if i["scenario"] != sc["scenario"]:
                    continue
                if i["ask"] == "load_b":
                    assert i["answer"] == flux[1]
                elif i["ask"] == "higher_load":
                    assert i["choices"][i["correct_index"]] == "grams per second"
                else:
                    assert str(flux[0]).split(".")[0] + " g/s" in i["answer"]
                    assert str(flux[1]).split(".")[0] + " g/s" in i["answer"]
                    assert i["grading_context"]["data"] == d


def test_loader_requires_verified_figure_transport(suite):
    with pytest.raises(ValueError, match="verified immutable storage key"):
        loader.served_assets(next(i for i in suite["tests"][0]["items"] if i["assets"]), {})


@pytest.mark.parametrize("paper_index", range(6))
def test_actual_start_payload_and_nondestructive_rollback(
    client, student_token, suite, paper_index
):
    from sqlalchemy import select, func
    from app.core.database import SessionLocal
    from app.models.entities import Event, Exam, Question, Attempt

    meta = {
        **suite["meta"],
        "asset_storage_keys": {
            a["sha256"]: "exam-assets/dp-2027/" + a["sha256"] + ".png"
            for t in suite["tests"]
            for i in t["items"]
            for a in i["assets"]
        },
    }
    with SessionLocal() as db:
        event = Event(
            slug="dynamic-planet-b-2027", name="Dynamic Planet", division="B", season=2027
        )
        db.add(event)
        db.flush()
        result = loader.load_test(db, event, suite["tests"][paper_index], meta)
        eid = result["exam_id"]
        db.get(Exam, eid).published = True
        event_id = event.id
        db.commit()
    with patch("app.services.media_storage.playback_urls", side_effect=lambda keys: {key: "https://example.org/retained/" + key for key in keys}):
        r = client.post(
            f"/api/exams/{eid}/start", headers={"Authorization": f"Bearer {student_token}"}
        )
    assert r.status_code == 200, r.text
    questions = r.json()["questions"]
    assert len(questions) == len(suite["tests"][paper_index]["items"])
    assert INSTRUCTIONS in questions[0]["presentation"]["section"]
    assert all(
        not {"answer_spec", "rubric", "grading_context", "key_value"} & set(q) for q in questions
    )
    assert all(not a.get("url", "").startswith("data:") for q in questions for a in q["assets"])
    with SessionLocal() as db:
        before = (
            db.scalar(select(func.count(Question.id))),
            db.scalar(select(func.count(Attempt.id))),
        )
        loader.retire_test(
            db, db.get(Event, event_id), suite["tests"][paper_index]["test_id"], "test rollback"
        )
        db.commit()
        assert not db.get(Exam, eid).published
        assert before == (
            db.scalar(select(func.count(Question.id))),
            db.scalar(select(func.count(Attempt.id))),
        )


def test_version_switch_and_rollback_preserve_original(client, suite):
    from app.core.database import SessionLocal
    from app.models.entities import Event, Exam
    from scripts.build_dp_coach_mocks import activate_one, rollback_one

    meta = {
        **suite["meta"],
        "asset_storage_keys": {
            a["sha256"]: "exam-assets/dp-2027/" + a["sha256"] + ".png"
            for t in suite["tests"]
            for i in t["items"]
            for a in i["assets"]
        },
    }
    with SessionLocal() as db:
        event = Event(
            id=58, slug="dynamic-planet-b-2027", name="Dynamic Planet", division="B", season=2027
        )
        db.add(event)
        db.flush()
        old = Exam(
            event_id=58,
            title="Original retained exam",
            published=True,
            blueprint={"original": True},
        )
        db.add(old)
        db.flush()
        old_id = old.id
        t = copy.deepcopy(suite["tests"][3])
        t["replaces_exam_id"] = old_id
        new_id = loader.load_test(db, event, t, meta)["exam_id"]
        new = db.get(Exam, new_id)
        activate_one(db, new, t)
        db.flush()
        assert new.published and not old.published
        rollback_one(db, event, t)
        db.flush()
        assert old.published and old.blueprint == {"original": True, "strict_timer": True} and not new.published
        assert db.get(Exam, old_id) is old


def test_checkpoint_version_apply_and_rollback_leave_old_content(client):
    from sqlalchemy import select
    from app.core.database import SessionLocal
    from app.models.entities import Event, Lesson, LessonVersion
    from scripts.correct_dp_wetland_checkpoint import (
        corrected,
        apply_one,
        rollback_one,
        payload_hash,
        BLOCK,
    )

    with SessionLocal() as db:
        event = Event(slug="dp-checkpoint-test", name="DP", division="B", season=2027)
        db.add(event)
        db.flush()
        lesson = Lesson(
            event_id=event.id,
            slug="wetland-check",
            title="Wetlands",
            current_version=1,
            disposition="unreviewed_practice",
            disposition_version=1,
        )
        db.add(lesson)
        db.flush()
        source = {
            "type": "checkpoint",
            "id": BLOCK,
            "question": "otherwise saturated, with little or no standing water",
            "choices": ["Other", "Saturated, with little or no standing water"],
            "correct_index": 1,
            "explanation": "Old explanation",
        }
        old = LessonVersion(
            lesson_id=lesson.id, version=1, content=[source], claim_ids=[], citations=[]
        )
        db.add(old)
        db.flush()
        block = corrected(source)
        # Synthetic review fixture tests transaction mechanics, not content certification.
        review = {
            "input_sha256": payload_hash(block),
            "result": {"passed": True, "rounds": [{"passed": True}] * 3},
        }
        manifest = apply_one(db, lesson, block, review)
        assert lesson.current_version == 2 and old.content == [source]
        rollback_one(db, manifest)
        db.flush()
        assert lesson.current_version == 1 and lesson.disposition_version == 1
        assert (
            db.scalar(
                select(LessonVersion).where(
                    LessonVersion.lesson_id == lesson.id, LessonVersion.version == 2
                )
            )
            is not None
        )
