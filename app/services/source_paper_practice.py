"""Earn saved past-paper practice without inventing keys for unresolved source items.

This class is explicitly not expert-reviewed. Every item stays in the attempt; held
items have blank operational keys and are excluded by the existing scorer. A release
is bound to the exact source, question versions, snapshots, figure hashes and totals.
"""
import hashlib
import json
import re

MODE = "source_paper_practice"


def snapshot_digest(items):
    rows = [{"question_id": i.question_id, "version": i.question_version,
             "position": i.position, "snapshot": i.snapshot} for i in items]
    return hashlib.sha256(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def release_passes(db, exam, items, questions):
    from app.models.entities import Source
    from app.services.scoring import is_gradeable

    bp = exam.blueprint or {}
    release = bp.get("source_paper_release") or {}
    if bp.get("publication_mode") != MODE or bp.get("import_kind") != "past_test":
        return False
    source = db.get(Source, bp.get("exam_source_id")) if bp.get("exam_source_id") else None
    if (not source or not re.fullmatch(r"[a-f0-9]{64}", source.content_hash or "")
            or source.content_hash != bp.get("source_sha256")
            or (source.metadata_json or {}).get("import_id") != bp.get("import_id")
            or release.get("snapshot_sha256") != snapshot_digest(items)
            or len(items) != bp.get("question_count")):
        return False
    original = scored = 0.0
    held = []
    figures = set()
    for row in items:
        q = questions.get(row.question_id)
        snap = row.snapshot or {}
        provenance = (q.generation_provenance or {}) if q else {}
        if (q is None or row.question_version != q.version or q.source_id != source.id
                or provenance.get("import_kind") != "past_test"
                or provenance.get("import_id") != bp.get("import_id")
                or not provenance.get("source_page") or not provenance.get("topic_tags")):
            return False
        if any(snap.get(k) != getattr(q, k) for k in ["stem", "choices", "assets", "question_type", "answer_spec"]):
            return False
        spec = snap.get("answer_spec") or {}
        points = spec.get("points")
        if not isinstance(points, (float, int)) or points <= 0:
            return False
        original += points
        gradeable = is_gradeable(snap.get("question_type"), spec)
        if gradeable:
            if provenance.get("hold_reasons") or snap.get("scored") is not True or snap.get("figure_missing"):
                return False
            if provenance.get("image_dependent") and not snap.get("assets"):
                return False
            scored += points
        else:
            if not provenance.get("hold_reasons") or snap.get("scored") is not False or not snap.get("scoring_note"):
                return False
            held.append(row.position + 1)
        for asset in snap.get("assets") or []:
            if not re.fullmatch(r"[a-f0-9]{64}", asset.get("sha256", "")) or not (asset.get("storage_key") or asset.get("url")):
                return False
            figures.add(asset["sha256"])
    return bool(scored > 0 and original == bp.get("total_points")
                and original == release.get("original_points") and scored == release.get("scored_points")
                and held == release.get("unscored_positions")
                and sorted(figures) == release.get("verified_figure_sha256"))
