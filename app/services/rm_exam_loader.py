"""Load a committed original-station test spec into the database as an UNPUBLISHED exam.

The spec (`data/review/rm-generated-stations/tests.json`) is what was reviewed, so the loader
reads it and nothing else: no regeneration, no model call. What it deliberately does NOT do:

- it does not use `past_test_import.build_exam`: that path stamps `imported_practice`, which is
  reserved for transcribed past tests. The exam's disposition is whatever `classify_exam` returns
  for the items as stored (these are draft, model-free but expert-unreviewed questions, so it
  returns `unreviewed_practice`, which refuses new attempts until the owner decides otherwise);
- it writes no `validation_report` evidence (no solver, no verifier, no approved claims) because
  none was earned;
- it never sets `published`.
"""
from __future__ import annotations

import hashlib
import json

from sqlalchemy import select

from app.models.entities import AuditLog, Exam, ExamItem, Question, QuestionStatus, Source
from app.services.rm_exam_assembler import GENERATOR_VERSION, PHOTO_MAP_PATH
from app.services.student_visibility import classify_exam

IMPORT_KIND = "generated_original_station"
RELEASE_CLASS = "machine_practice"        # label: "AI Practice · Not Expert Reviewed"; see report
SECONDS_PER_POINT = 22                     # 50 minutes over about 135 points


def spec_sha256(test: dict) -> str:
    return hashlib.sha256(json.dumps(test, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def _answer_spec(item: dict) -> dict:
    if item["question_type"] == "single_choice":
        return {"correct_index": item["correct_index"], "points": item["points"], "distractor_error_types": {}}
    return {"answer": item["reference_answer"], "accepted": list(item["accepted"]),
            "points": item["points"], "rubric": item["rubric"]}


def _snapshot(q: Question) -> dict:
    # same keys as past_test_import._snapshot, so `start_exam` serves it unchanged
    return {"stem": q.stem, "choices": q.choices, "assets": q.assets, "question_type": q.question_type,
            "answer_spec": q.answer_spec, "explanation": q.explanation, "citations": q.citations,
            "concept_id": q.concept_id, "estimated_seconds": q.estimated_seconds}


def photo_credits(test: dict) -> dict:
    pm = json.loads(PHOTO_MAP_PATH.read_text())
    slugs = {sp["slug"] for st in test["stations"] for sp in st["specimens"]}
    return {s: {k: pm[s][k] for k in ("attribution", "license", "license_url", "source_url", "title", "url")}
            for s in sorted(slugs)}


def find_existing(db, event, test_id: str) -> list[Exam]:
    out = []
    for exam in db.scalars(select(Exam).where(Exam.event_id == event.id)).all():
        meta = (exam.blueprint or {}).get("generated_original") or {}
        if meta.get("test_id") == test_id:
            out.append(exam)
    return out


def load_test(db, event, test: dict, meta: dict, *, replace: bool = False) -> dict:
    """Create one unpublished exam from a spec test. Idempotent per (test_id, spec hash)."""
    sha = spec_sha256(test)
    existing = [e for e in find_existing(db, event, test["test_id"]) if not (e.blueprint or {}).get("retired")]
    current = [e for e in existing if (e.blueprint["generated_original"]).get("spec_sha256") == sha]
    if current and not replace:
        return {"action": "skipped_exists", "exam_ids": [e.id for e in current]}
    for old in existing:
        old.published = False
        old.blueprint = {**(old.blueprint or {}), "retired": True,
                         "retired_reason": "superseded by a re-load of the same test id"}
        db.add(AuditLog(actor_user_id=None, action="generated_original_exam_retired", entity_type="exam",
                        entity_id=str(old.id), details={"test_id": test["test_id"],
                                                        "reversible": "clear blueprint.retired, republish"}))
    url = f"generated-original://{test['test_id']}"
    source = db.scalar(select(Source).where(Source.url == url))
    if source is None:
        source = Source(url=url, title=test["title"], publisher="generated-original")
        db.add(source)
        db.flush()

    provenance_common = {
        "import_kind": IMPORT_KIND, "original": True, "generator_version": GENERATOR_VERSION,
        "table_sha256": meta["table_sha256"], "test_id": test["test_id"], "spec_sha256": sha,
        "answer_computed_from": "data/rocks_minerals/specimen_properties_2027.json",
        "unverified_auto_import": False,
    }
    questions = []
    for item in sorted(test["items"], key=lambda i: i["position"]):
        q = Question(
            event_id=event.id, source_id=source.id, status=QuestionStatus.DRAFT.value,
            question_type=item["question_type"], stem=item["stem"], choices=list(item["choices"]),
            assets=list(item["assets"]), answer_spec=_answer_spec(item),
            explanation=f"{item['reference_answer']}. {item['rubric']}".strip(),
            citations=[{"source_id": source.id}], difficulty={"easy": 0.3, "medium": 0.5, "hard": 0.7}[item["tier"]],
            cognitive_level={"identify": "recall", "recall": "recall", "classify": "application",
                             "rank": "analysis", "explain": "analysis", "application": "application"}[item["category"]],
            estimated_seconds=int(round(item["points"] * SECONDS_PER_POINT)),
            generation_provenance={
                **provenance_common, "section": item["section"], "label": item["label"], "station": item["station"],
                "kind": item["kind"], "category": item["category"], "item_spec": item["spec"],
                "topic": "rocks-and-minerals-2027-national-list",
                "topic_tags": [item["theme"], item["category"], item["kind"]],
                "image_dependent": bool(item["assets"]), "figure_resolved": bool(item["assets"]),
                "figure_match": "label_matched" if item["assets"] else "none"})
        db.add(q)
        db.flush()
        questions.append(q)

    exam = Exam(
        event_id=event.id, title=test["title"], duration_minutes=test["duration_minutes"],
        question_ids=[q.id for q in questions], published=False, disposition="pending_disposition",
        release_class=RELEASE_CLASS,
        blueprint={
            "import_kind": IMPORT_KIND, "feedback_mode": "after_submit", "question_count": len(questions),
            "snapshot_schema": 1,
            # every specimen is on the 2027 national list (the property table is built from it)
            "topic": "rocks-and-minerals-2027-national-list", "season_fit": "2027",
            "generated_original": {
                "test_id": test["test_id"], "spec_sha256": sha, "generator_version": GENERATOR_VERSION,
                "table_sha256": meta["table_sha256"], "profile": test["profile"],
                "stations": [{"number": s["number"], "title": s["title"], "tier": s["tier"],
                              "specimens": [sp["label"] + ":" + sp["slug"] for sp in s["specimens"]]}
                             for s in test["stations"]],
                "photo_credits": photo_credits(test), "original": True,
            }})
    db.add(exam)
    db.flush()
    for position, q in enumerate(questions):
        db.add(ExamItem(exam_id=exam.id, question_id=q.id, question_version=q.version, position=position,
                        snapshot=_snapshot(q)))
    db.flush()
    # stored exactly as the classifier says, never by hand
    exam.disposition = classify_exam(db, exam)
    db.add(AuditLog(actor_user_id=None, action="generated_original_exam_created_unpublished",
                    entity_type="exam", entity_id=str(exam.id),
                    details={"test_id": test["test_id"], "spec_sha256": sha, "retired": [e.id for e in existing],
                             "items": len(questions)}))
    return {"action": "created_unpublished", "exam_id": exam.id, "items": len(questions),
            "points": sum(float(q.answer_spec["points"]) for q in questions),
            "with_images": sum(1 for q in questions if q.assets), "published": exam.published,
            "disposition": exam.disposition, "retired": [e.id for e in existing]}


def retire_test(db, event, test_id: str, reason: str = "manual retire") -> dict:
    """Rollback: mark every exam of this test id retired and unpublished (rows are never deleted)."""
    done = []
    for exam in find_existing(db, event, test_id):
        exam.published = False
        exam.blueprint = {**(exam.blueprint or {}), "retired": True, "retired_reason": reason}
        db.add(AuditLog(actor_user_id=None, action="generated_original_exam_retired", entity_type="exam",
                        entity_id=str(exam.id), details={"test_id": test_id, "reason": reason}))
        done.append(exam.id)
    return {"retired": done}
