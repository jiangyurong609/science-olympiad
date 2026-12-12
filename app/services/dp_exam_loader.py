"""Load a committed Dynamic Planet hydrology test spec into the database as an UNPUBLISHED exam.

Mirrors `rm_exam_loader`. The spec (`data/review/dp-generated-hydrology/tests.json`) is what was
reviewed, so the loader reads it and nothing else: no regeneration, no model call. It does not use
`past_test_import.build_exam` (that stamps `imported_practice`, reserved for transcribed past tests);
the disposition is whatever `classify_exam` returns for the items as stored. It writes no
`validation_report` evidence and never sets `published`.
"""
from __future__ import annotations

import hashlib
import json

from sqlalchemy import select

from app.models.entities import AuditLog, Exam, ExamItem, Question, QuestionStatus, Source
from app.services.dp_exam_assembler import GENERATOR_VERSION
from app.services.student_visibility import classify_exam

IMPORT_KIND = "generated_original_hydrology"
RELEASE_CLASS = "machine_practice"
SECONDS_PER_POINT = 23                    # about 50 minutes over about 129 points
TOPIC = "hydrology-2027"


def spec_sha256(test: dict) -> str:
    return hashlib.sha256(json.dumps(test, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def _answer_spec(item: dict) -> dict:
    if item["question_type"] == "single_choice":
        labels = {str(i): lbl for i, c in enumerate(item["choices"]) for t, lbl in item["error_values"] if t == c}
        return {"correct_index": item["correct_index"], "points": item["points"], "distractor_error_types": labels}
    if item["question_type"] == "numeric":
        return {"answer": item["answer"], "tolerance": item["tolerance"], "points": item["points"], "rubric": item["rubric"]}
    return {"answer": item["answer"], "accepted": list(item["accepted"]), "points": item["points"], "rubric": item["rubric"],
            "grading_context": item.get("grading_context", {}),
            **({"rubric_criteria": list(item["rubric_criteria"])} if item.get("rubric_criteria") else {})}


def _snapshot(q: Question) -> dict:
    return {"stem": q.stem, "choices": q.choices, "assets": q.assets, "question_type": q.question_type,
            "presentation": {"section": q.generation_provenance.get("section", ""),
                             "topic": q.generation_provenance.get("subtopic", ""),
                             "figure_no": q.generation_provenance.get("figure_no"),
                             "cluster_positions": q.generation_provenance.get("cluster_positions", []),
                             "tiebreaker": q.generation_provenance.get("tiebreaker", False),
                             **({"context": q.generation_provenance["presentation_context"]} if q.generation_provenance.get("presentation_context") else {})},
            "answer_spec": q.answer_spec, "explanation": q.explanation, "citations": q.citations,
            "concept_id": q.concept_id, "estimated_seconds": q.estimated_seconds}


def find_existing(db, event, test_id: str) -> list[Exam]:
    out = []
    for exam in db.scalars(select(Exam).where(Exam.event_id == event.id)).all():
        meta = (exam.blueprint or {}).get("generated_original") or {}
        if meta.get("test_id") == test_id:
            out.append(exam)
    return out


def served_assets(item, meta):
    import copy
    assets = copy.deepcopy(item["assets"])
    for asset in assets:
        if asset.get("url", "").startswith("data:"):
            key = meta.get("asset_storage_keys", {}).get(asset["sha256"])
            if not key:
                raise ValueError("Inline figure requires a verified immutable storage key")
            asset.pop("url")
            asset["storage_key"] = key
    return assets


def load_test(db, event, test: dict, meta: dict, *, replace: bool = False) -> dict:
    """Create one unpublished exam from a spec test. Idempotent per (test_id, spec hash)."""
    sha = spec_sha256(test)
    existing = [e for e in find_existing(db, event, test["test_id"]) if not (e.blueprint or {}).get("retired")]
    current = [e for e in existing if (e.blueprint["generated_original"]).get("spec_sha256") == sha]
    if current and not replace:
        return {"action": "skipped_exists", "exam_ids": [e.id for e in current]}
    for old in existing:
        old.published = False
        old.blueprint = {**(old.blueprint or {}), "retired": True, "retired_reason": "superseded by a re-load of the same test id"}
        db.add(AuditLog(actor_user_id=None, action="generated_original_exam_retired", entity_type="exam", entity_id=str(old.id),
                        details={"test_id": test["test_id"], "reversible": "clear blueprint.retired, republish"}))
    url = f"generated-original://{test['test_id']}"
    source = db.scalar(select(Source).where(Source.url == url))
    if source is None:
        source = Source(url=url, title=test["title"], publisher="generated-original")
        db.add(source)
        db.flush()
    scen = {s["scenario"]: s for s in test["scenarios"]}
    common = {"import_kind": IMPORT_KIND, "original": True, "generator_version": meta.get("generator_version", GENERATOR_VERSION), "test_id": test["test_id"],
              "spec_sha256": sha, "answer_computed_from": meta.get("key_source_path", "data/review/dp-generated-hydrology/tests.json"),
              "unverified_auto_import": False}
    questions = []
    for item in sorted(test["items"], key=lambda i: i["position"]):
        sc = scen.get(item["scenario"]) if item["scenario"] else None
        q = Question(
            event_id=event.id, source_id=source.id, status=QuestionStatus.DRAFT.value, question_type=item["question_type"],
            stem=item["stem"], choices=list(item["choices"]), assets=served_assets(item, meta), answer_spec=_answer_spec(item),
            explanation=f"{item['answer']}. {item['explanation']}".strip(),
            citations=[{"source_id": source.id}, *(
                [{"url": item["science_source"], "title": "Scientific background"}]
                if item.get("science_source") else [])],
            difficulty={"easy": 0.3, "medium": 0.5, "hard": 0.7}[item["tier"]],
            cognitive_level="recall" if item["kind"] == "concept" else "analysis" if item["tier"] == "hard" else "application",
            estimated_seconds=int(item.get("estimated_seconds", round(item["points"] * SECONDS_PER_POINT))),
            generation_provenance={
                **common, "section": item["section"], "label": str(item["position"]), "kind": item["kind"], "ask": item["ask"],
                **({"presentation_context": item["presentation_context"]} if item.get("presentation_context") else {}),
                "scenario": item["scenario"], "figure_kind": sc["kind"] if sc else None, "topic": TOPIC, "subtopic": item["topic"],
                "figure_no": sc["figure_no"] if sc else None, "cluster_positions": sc["items"] if sc else [],
                "topic_tags": [item["topic"], item["kind"], item["tier"]], "tiebreaker": item["tiebreaker"],
                "key_value": item["key_value"], "item_spec": item.get("spec"),
                "image_dependent": bool(item["assets"]), "figure_resolved": bool(item["assets"]),
                "figure_match": "generated_from_data" if item["assets"] else "none"})
        db.add(q)
        db.flush()
        questions.append(q)
    exam = Exam(
        event_id=event.id, title=test["title"], duration_minutes=test["duration_minutes"], question_ids=[q.id for q in questions],
        published=False, disposition="pending_disposition", release_class=RELEASE_CLASS,
        blueprint={"import_kind": IMPORT_KIND, "feedback_mode": "after_submit", "question_count": len(questions), "snapshot_schema": 1, "strict_timer": True,
                   "topic": TOPIC, "season_fit": "2027",
                   "generated_original": {"test_id": test["test_id"], "spec_sha256": sha, "generator_version": meta.get("generator_version", GENERATOR_VERSION),
                                          "profile": test["profile"], "original": True,
                                          **({"timing_target": test["timing_target"]} if test.get("timing_target") else {}),
                                          "figures": [{"figure_no": s["figure_no"], "kind": s["kind"], "file": s["figure"]["file"],
                                                       "sha256": s["figure"]["sha256"]} for s in test["scenarios"]]}})
    db.add(exam)
    db.flush()
    for position, q in enumerate(questions):
        db.add(ExamItem(exam_id=exam.id, question_id=q.id, question_version=q.version, position=position, snapshot=_snapshot(q)))
    db.flush()
    exam.disposition = classify_exam(db, exam)          # stored exactly as the classifier says, never by hand
    db.add(AuditLog(actor_user_id=None, action="generated_original_exam_created_unpublished", entity_type="exam", entity_id=str(exam.id),
                    details={"test_id": test["test_id"], "spec_sha256": sha, "retired": [e.id for e in existing], "items": len(questions)}))
    return {"action": "created_unpublished", "exam_id": exam.id, "items": len(questions),
            "points": sum(float(q.answer_spec["points"]) for q in questions), "with_images": sum(1 for q in questions if q.assets),
            "published": exam.published, "disposition": exam.disposition, "retired": [e.id for e in existing]}


def retire_test(db, event, test_id: str, reason: str = "manual retire") -> dict:
    """Rollback: mark every exam of this test id retired and unpublished (rows are never deleted)."""
    done = []
    for exam in find_existing(db, event, test_id):
        exam.published = False
        exam.blueprint = {**(exam.blueprint or {}), "retired": True, "retired_reason": reason}
        db.add(AuditLog(actor_user_id=None, action="generated_original_exam_retired", entity_type="exam", entity_id=str(exam.id),
                        details={"test_id": test_id, "reason": reason}))
        done.append(exam.id)
    return {"retired": done}
