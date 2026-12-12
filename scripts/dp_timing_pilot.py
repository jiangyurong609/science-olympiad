"""Read-only Dynamic Planet timing pilot setup and reporting.

Freeze production forms (own Cloud SQL proxy must be running):
  python -m scripts.dp_timing_pilot freeze --prod --out docs/season_2027/dp_pilot
Copy roster-template.csv to a private folder, add coach-confirmed attempt IDs, then:
  python -m scripts.dp_timing_pilot report --prod --pilot docs/season_2027/dp_pilot

No command recruits students, creates accounts/attempts, publishes content,
changes grades, or accepts calibration. An empty roster produces an honest
awaiting-students report. Pair evidence is never counted as two independent
student observations. Outputs contain pseudonyms, not names or answers.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import statistics
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Attempt, AttemptSubmission, Event, Exam, ExamItem, Response, ResponseRevision, User
from app.services.scoring import has_answer

ROOT = Path(__file__).resolve().parent.parent
TIMING_VERSION = "visible-dwell-v2"
ROSTER_FIELDS = ["pair_id", "paper", "attempt_id", "student_a_code", "student_b_code",
                 "preparedness", "prior_exposure", "conditions_confirmed", "interruptions",
                 "stop_seconds", "finished_seconds", "observer_notes"]
FEEDBACK_FIELDS = ["pair_id", "paper", "position", "issue", "comment"]
POLICY = {"minimum_pairs_per_paper": 3, "minimum_prepared_pairs_per_paper": 2,
          "item_omission_review_fraction": 0.25, "item_dwell_review_seconds": 180,
          "prepared_omission_review_fraction": 0.10, "duration_seconds": 3000}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def aware(value):
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def median(values):
    return round(statistics.median(values), 2) if values else None


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def read_csv(path):
    with Path(path).open(newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, fields, rows):
    with Path(path).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def frozen_form(db, exam, paper):
    items = db.scalars(select(ExamItem).where(ExamItem.exam_id == exam.id).order_by(ExamItem.position)).all()
    if not items or any(not math.isfinite(float(i.snapshot["answer_spec"]["points"]))
                        or float(i.snapshot["answer_spec"]["points"]) <= 0 for i in items):
        raise ValueError("Frozen papers must have items with positive finite point values")
    return {"paper": paper, "exam_id": exam.id, "title": exam.title,
            "duration_minutes": exam.duration_minutes,
            "spec_sha256": (exam.blueprint or {}).get("generated_original", {}).get("spec_sha256"),
            "total_points": sum(float(i.snapshot["answer_spec"]["points"]) for i in items),
            "items": [{"position": i.position + 1, "question_id": i.question_id,
                       "question_version": i.question_version, "snapshot_sha256": digest(i.snapshot),
                       "points": float(i.snapshot["answer_spec"]["points"]),
                       "type": i.snapshot["question_type"],
                       "section": i.snapshot.get("presentation", {}).get("section", ""),
                       "figure_no": i.snapshot.get("presentation", {}).get("figure_no")}
                      for i in items]}


def freeze(db, target, pilot_id="dp-freshwater-2027-timing-v1", exam_ids=None):
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,79}", pilot_id):
        raise ValueError("Use a short lowercase alphanumeric pilot ID")
    event = db.scalar(select(Event).where(Event.slug == "dynamic-planet-b-2027", Event.season == 2027,
                                         Event.division == "B", Event.active.is_(True)))
    if not event:
        raise ValueError("Active Division B 2027 freshwater event required")
    exams = db.scalars(select(Exam).where(Exam.event_id == event.id, Exam.published.is_(True))).all()
    forms = []
    if exam_ids is not None:
        if not exam_ids or len(set(exam_ids)) != len(exam_ids):
            raise ValueError("Choose distinct published freshwater exam IDs")
        by_id = {e.id: e for e in exams}
        chosen = [by_id.get(eid) for eid in exam_ids]
        if any(e is None or e.duration_minutes != 50 or not (e.blueprint or {}).get("generated_original") for e in chosen):
            raise ValueError("Every selected form must be a published 50-minute authored freshwater paper")
        forms = [frozen_form(db, e, str(n)) for n, e in enumerate(chosen, 1)]
    else:
        for n in range(1, 4):
            matches = [e for e in exams if (e.blueprint or {}).get("generated_original", {}).get("test_id", "")
                       .startswith(f"dp-orig-hydro-{n}-2027-")]
            if len(matches) != 1 or matches[0].duration_minutes != 50:
                raise ValueError(f"Expected exactly one published 50-minute corrected paper {n}")
            forms.append(frozen_form(db, matches[0], str(n)))
    result = {"pilot_id": pilot_id, "target": target,
            "created_at": datetime.now(timezone.utc).isoformat(), "status": "awaiting_students",
            "policy": POLICY, "policy_note": "Local screening heuristics, not official Science Olympiad calibration standards.",
            "forms": forms, "formal_item_calibration": "Separate individual-student evidence and independent acceptance required."}
    result["pilot_integrity_sha256"] = digest(result)
    return result


def check_frozen(db, manifest):
    if digest({k: v for k, v in manifest.items() if k != "pilot_integrity_sha256"}) != manifest["pilot_integrity_sha256"]:
        raise ValueError("Pilot manifest was edited; create a separately versioned pilot")
    for form in manifest["forms"]:
        exam = db.get(Exam, form["exam_id"])
        if not exam or frozen_form(db, exam, form["paper"]) != form:
            raise ValueError(f"Frozen paper {form['paper']} changed; do not pool versions")


def sealed_answers(db, attempt, responses):
    submission = db.scalar(select(AttemptSubmission).where(AttemptSubmission.attempt_id == attempt.id))
    if not submission or digest(submission.response_manifest) != submission.manifest_hash:
        return False
    sealed = {x["question_id"]: x for x in submission.response_manifest}
    if len(sealed) != len(submission.response_manifest) or not set(sealed).issubset({r.question_id for r in responses}):
        return False
    for response in responses:
        if not has_answer(response.answer) and response.question_id not in sealed:
            continue  # finalize creates unvisited blank response rows after sealing
        record = sealed.get(response.question_id, {})
        content = {"answer": response.answer, "confidence": response.confidence,
                   "time_spent_seconds": response.time_spent_seconds, "sequence_number": response.sequence_number}
        if record.get("response_id") != response.id or record.get("content_hash") != digest(content):
            return False
    return True


def analyze(db, manifest, roster, feedback):
    check_frozen(db, manifest)
    policy = manifest["policy"]
    roster = [{k: str(v or "").strip() for k, v in row.items()} for row in roster]
    feedback = [{k: str(v or "").strip() for k, v in row.items()} for row in feedback]
    forms = {f["paper"]: f for f in manifest["forms"]}
    # This is a private coach export; enrollment is explicit, never inferred
    # from existing tests, staff QA, expired attempts, or a score cutoff.
    rejected, planned, candidates = [], [], []
    pairs_seen, attempts_seen = set(), set()
    for row in roster:
        pair = row.get("pair_id", "").strip()
        if not pair or pair in pairs_seen:
            raise ValueError("Roster pair IDs must be unique and nonempty")
        pairs_seen.add(pair)
        if not row.get("attempt_id", "").strip():
            planned.append(pair)
            continue
        try:
            aid = int(row["attempt_id"])
        except ValueError:
            raise ValueError(f"Invalid attempt ID for {pair}") from None
        if aid in attempts_seen:
            raise ValueError("One attempt cannot represent multiple independent pairs")
        attempts_seen.add(aid)
        a = db.get(Attempt, aid)
        if not a:
            rejected.append({"pair_id": pair, "reason": "attempt_not_found"})
            continue
        candidates.append((a, row))
    candidates.sort(key=lambda x: (aware(x[0].started_at), x[0].id))
    enrolled_rows = {row["pair_id"]: row for _, row in candidates}
    accepted, people, accounts = [], set(), set()
    for a, row in candidates:
        pair, paper = row["pair_id"], row.get("paper")
        reason = None
        person_codes = {row.get("student_a_code", "").strip().casefold(), row.get("student_b_code", "").strip().casefold()}
        form = forms.get(paper)
        user = db.get(User, a.user_id)
        first_id = db.scalar(select(Attempt.id).where(Attempt.user_id == a.user_id,
            Attempt.exam_id.in_([f["exam_id"] for f in forms.values()]))
            .order_by(Attempt.started_at, Attempt.id).limit(1))
        if not form or a.exam_id != form["exam_id"]:
            reason = "wrong_paper_or_version"
        elif aware(a.started_at) < datetime.fromisoformat(manifest["created_at"]):
            reason = "started_before_pilot_freeze"
        elif len(person_codes) != 2 or "" in person_codes:
            reason = "two_distinct_participant_codes_required"
        elif people.intersection(p.casefold() for p in person_codes) or a.user_id in accounts:
            reason = "repeated_participant_or_account"
        elif first_id != a.id or row.get("prior_exposure", "").lower() != "no":
            reason = "prior_exposure_or_not_confirmed"
        elif not user or user.role != "student" or user.division != "B":
            reason = "division_b_student_required"
        elif row.get("conditions_confirmed", "").lower() != "yes" or row.get("interruptions", "").lower() != "none":
            reason = "standard_conditions_not_confirmed"
        elif row.get("preparedness") not in {"prepared", "developing", "new"}:
            reason = "coach_preparedness_missing"
        elif a.time_multiplier != 1:
            reason = "accommodated_session_report_separately"
        elif not a.submitted_at or a.status == "in_progress":
            reason = "not_submitted"
        if reason:
            rejected.append({"pair_id": pair, "reason": reason})
            continue
        try:
            stop = float(row["stop_seconds"])
            finish = float(row["finished_seconds"]) if row.get("finished_seconds", "").strip() else None
            if (not math.isfinite(stop) or not 0 < stop <= policy["duration_seconds"] + 5
                    or (finish is not None and (not math.isfinite(finish) or not 0 < finish <= stop))):
                raise ValueError()
        except (ValueError, KeyError):
            rejected.append({"pair_id": pair, "reason": "valid_observer_stop_and_finish_times_required"})
            continue
        responses = db.scalars(select(Response).where(Response.attempt_id == a.id)).all()
        if (not {r.question_id for r in responses}.issubset({i["question_id"] for i in form["items"]})
                or not sealed_answers(db, a, responses)):
            rejected.append({"pair_id": pair, "reason": "submission_missing_or_answer_manifest_mismatch"})
            continue
        people.update(p.casefold() for p in person_codes)
        accounts.add(a.user_id)
        by_q = {r.question_id: r for r in responses}
        submission = db.scalar(select(AttemptSubmission).where(AttemptSubmission.attempt_id == a.id))
        revision_ids = [x["revision_id"] for x in submission.response_manifest if x.get("revision_id")]
        revisions = db.scalars(select(ResponseRevision).where(ResponseRevision.id.in_(revision_ids or [-1]))).all()
        timing_version = {r.question_id: (r.client_metadata or {}).get("timing_version") for r in revisions}
        measurements = []
        for item in form["items"]:
            response = by_q.get(item["question_id"])
            answered = bool(response and has_answer(response.answer))
            dwell = (response.time_spent_seconds if response and
                     timing_version.get(item["question_id"]) == TIMING_VERSION else None)
            measurements.append({"position": item["position"], "answered": answered,
                                 "dwell_seconds": dwell,
                                 "credit": (float(response.points_awarded) / item["points"]
                                            if response and response.is_correct is not None
                                            and response.points_awarded is not None else None)})
        timing_warnings = []
        if (any(m["dwell_seconds"] is not None and m["dwell_seconds"] < 0 for m in measurements)
                or sum(m["dwell_seconds"] or 0 for m in measurements) > stop + len(measurements) + 10):
            timing_warnings.append("inconsistent_dwell_totals_use_observer_time")
            for measurement in measurements:
                measurement["dwell_seconds"] = None
        server_elapsed = (aware(a.submitted_at) - aware(a.started_at)).total_seconds()
        score_ready = (a.score is not None and a.max_score == form["total_points"]
                       and all(m["credit"] is not None for m in measurements))
        accepted.append({"pair_id": pair, "paper": paper, "preparedness": row["preparedness"],
                         "observer_stop_seconds": stop, "observer_finished_seconds": finish,
                         "server_elapsed_seconds": round(server_elapsed, 2),
                         "answered_fraction": sum(m["answered"] for m in measurements) / len(measurements),
                         "score_fraction": a.score / a.max_score if score_ready else None,
                         "grading_pending": not score_ready, "timing_warnings": timing_warnings, "items": measurements})
    summaries = []
    for paper, form in forms.items():
        rows = [r for r in accepted if r["paper"] == paper]
        prepared = [r for r in rows if r["preparedness"] == "prepared"]
        sufficient = len(rows) >= policy["minimum_pairs_per_paper"] and len(prepared) >= policy["minimum_prepared_pairs_per_paper"]
        item_rows, clusters = [], defaultdict(list)
        for item in form["items"]:
            ms = [r["items"][item["position"] - 1] for r in rows]
            omissions = sum(not m["answered"] for m in ms)
            times = [m["dwell_seconds"] for m in ms if m["dwell_seconds"] is not None]
            credits = [m["credit"] for m in ms if m["credit"] is not None]
            flags = []
            if rows and omissions / len(rows) >= policy["item_omission_review_fraction"]:
                flags.append("review_omissions")
            if times and median(times) >= policy["item_dwell_review_seconds"]:
                flags.append("review_dwell_time")
            item_rows.append({"position": item["position"], "figure_no": item["figure_no"], "section": item["section"],
                              "omission_fraction": omissions / len(rows) if rows else None,
                              "mean_credit_fraction": round(statistics.mean(credits), 3) if credits else None,
                              "graded_pairs": len(credits), "timed_pairs": len(times),
                              "median_dwell_seconds": median(times), "review_flags": flags})
            cluster = f"Figure {item['figure_no']}" if item["figure_no"] else f"Text Q{item['position']}"
            clusters[cluster].append(item["position"])
        cluster_rows = []
        for label, positions in clusters.items():
            totals = [sum(r["items"][i - 1]["dwell_seconds"] for i in positions) for r in rows
                      if all(r["items"][i - 1]["dwell_seconds"] is not None for i in positions)]
            cluster_rows.append({"cluster": label, "positions": positions,
                                 "timed_pairs": len(totals), "median_dwell_seconds": median(totals)})
        prepared_unfinished = sum(r["observer_finished_seconds"] is None for r in prepared)
        summaries.append({"paper": paper, "exam_id": form["exam_id"], "eligible_pairs": len(rows),
                          "prepared_pairs": len(prepared), "enough_for_initial_directional_review": sufficient,
                          "prepared_unfinished_pairs": prepared_unfinished,
                          "prepared_median_finished_seconds": median([r["observer_finished_seconds"] for r in prepared if r["observer_finished_seconds"] is not None]),
                          "prepared_median_omission_fraction": median([1 - r["answered_fraction"] for r in prepared]),
                          "median_score_fraction": median([r["score_fraction"] for r in rows if r["score_fraction"] is not None]),
                          "grading_pending_pairs": sum(r["grading_pending"] for r in rows),
                          "timing_revision_review": bool(prepared_unfinished or any(1 - r["answered_fraction"] > policy["prepared_omission_review_fraction"] for r in prepared)),
                          "items": item_rows, "clusters": cluster_rows})
    eligible_pairs = {r["pair_id"]: r for r in accepted}
    clean_feedback = []
    for f in feedback:
        if not any(str(v).strip() for v in f.values()):
            continue
        if f.get("pair_id") not in enrolled_rows:
            raise ValueError("Feedback must identify an enrolled pair with an actual attempt")
        if f.get("paper") not in forms or f.get("paper") != enrolled_rows[f["pair_id"]]["paper"]:
            raise ValueError("Feedback paper does not match the pair's attempt")
        try:
            position = int(f["position"])
            if not 1 <= position <= len(forms[f["paper"]]["items"]):
                raise ValueError()
        except ValueError:
            raise ValueError("Feedback needs a valid question position") from None
        if f.get("issue") not in {"wording", "figure", "calculation", "time", "grading", "other"}:
            raise ValueError("Choose a supported feedback issue category")
        clean_feedback.append({**{k: f.get(k, "") for k in FEEDBACK_FIELDS},
                               "included_in_timing_cohort": f["pair_id"] in eligible_pairs})
    return {"pilot_id": manifest["pilot_id"], "generated_at": datetime.now(timezone.utc).isoformat(),
            "status": "awaiting_students" if not accepted else "initial_pilot_evidence_for_coach_review",
            "policy": policy, "eligible_pair_count": len(accepted), "planned_pair_ids": planned,
            "excluded": rejected, "pairs": accepted, "papers": summaries, "feedback": clean_feedback,
            "formal_calibration": "not_performed", "release_labels_changed": False,
            "interpretation": ["Local pilot flags are screening prompts, not official standards or automatic content changes.",
                "Use observer stop/finish times for pacing. Server elapsed includes submission, network and grading delays.",
                "Question dwell is approximate visible-screen time; it is not combined cognitive time of both partners.",
                "Missing or legacy dwell stays unknown, never zero. Unfinished-at-50 sessions are not finished-at-50 samples.",
                "Pending written grades stay unknown. Small paired samples do not meet formal individual-item calibration requirements."]}


def write_report(output, result):
    output.parent.mkdir(parents=True, exist_ok=True)
    write_json(output, result)
    paper_rows, question_rows, cluster_rows = [], [], []
    for p in result["papers"]:
        paper_rows.append({k: v for k, v in p.items() if k not in {"items", "clusters"}})
        question_rows.extend({"paper": p["paper"], **q, "review_flags": "; ".join(q["review_flags"])} for q in p["items"])
        cluster_rows.extend({"paper": p["paper"], **c, "positions": ", ".join(map(str, c["positions"]))} for c in p["clusters"])
    for name, rows in [("paper-summary", paper_rows), ("question-metrics", question_rows), ("cluster-metrics", cluster_rows)]:
        if rows:
            write_csv(output.parent / f"{name}.csv", list(rows[0]), rows)
    text = ["Dynamic Planet timing pilot", f"Status: {result['status']}",
            f"Eligible pairs: {result['eligible_pair_count']}; planned slots not yet linked: {len(result['planned_pair_ids'])}", ""]
    for p in result["papers"]:
        finish = p["prepared_median_finished_seconds"]
        text.append(f"Paper {p['paper']}: {p['eligible_pairs']} eligible pairs, {p['prepared_pairs']} prepared; "
                    f"{p['prepared_unfinished_pairs']} prepared pairs unfinished. "
                    f"Median declared finish: {round(finish / 60, 1) if finish is not None else 'unknown'} minutes.")
    text.extend(["", "Review the cohort counts, pending grades and feedback before changing a paper.",
                 "Blank CSV cells mean unknown, not zero. Pair evidence is not formal individual-item calibration."])
    (output.parent / "summary.txt").write_text("\n".join(text) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["freeze", "report"])
    ap.add_argument("--prod", action="store_true")
    ap.add_argument("--exam-id", type=int, action="append", help="Freeze these exact published forms, in order; repeat for each form")
    ap.add_argument("--db-url", default=f"sqlite:///{ROOT}/science_olympiad.db")
    ap.add_argument("--out", type=Path, default=ROOT / "docs/season_2027/dp_pilot")
    ap.add_argument("--pilot-id", default="dp-freshwater-2027-timing-v1")
    ap.add_argument("--pilot", type=Path, default=ROOT / "docs/season_2027/dp_pilot")
    ap.add_argument("--roster", type=Path)
    ap.add_argument("--feedback", type=Path)
    ap.add_argument("--report-out", type=Path)
    args = ap.parse_args()
    from scripts.release_dp_2027_revision import connect_engine
    engine = connect_engine(args.prod, args.db_url)
    with Session(engine) as db:
        db.connection().exec_driver_sql("SET TRANSACTION READ ONLY" if args.prod else "PRAGMA query_only=ON")
        if args.command == "freeze":
            out = args.out
            out.mkdir(parents=True, exist_ok=True)
            if any((out / f).exists() for f in ["manifest.json", "roster-template.csv", "feedback-template.csv"]):
                raise ValueError("Do not overwrite a pilot. Use a new directory to freeze a new version.")
            manifest = freeze(db, "prod" if args.prod else "local", args.pilot_id, args.exam_id)
            write_json(out / "manifest.json", manifest)
            roster = [{**dict.fromkeys(ROSTER_FIELDS, ""), "pair_id": f"P{i:02}", "paper": str(1 + (i - 1) // 3)} for i in range(1, 3 * len(manifest["forms"]) + 1)]
            write_csv(out / "roster-template.csv", ROSTER_FIELDS, roster)
            write_csv(out / "feedback-template.csv", FEEDBACK_FIELDS, [])
            print(f"Frozen {len(manifest['forms'])} forms; {len(roster)} planned pairs. No students enrolled or contacted.")
        else:
            manifest = json.loads((args.pilot / "manifest.json").read_text())
            if manifest["target"] != ("prod" if args.prod else "local"):
                raise ValueError("Pilot database target mismatch")
            result = analyze(db, manifest, read_csv(args.roster or args.pilot / "roster-template.csv"),
                             read_csv(args.feedback or args.pilot / "feedback-template.csv"))
            output = args.report_out or ROOT / "data/artifacts/pilots" / manifest["pilot_id"] / "report.json"
            write_report(output, result)
            print(f"Pilot status: {result['status']}; eligible pairs: {result['eligible_pair_count']}")
        db.rollback()
    engine.dispose()


if __name__ == "__main__":
    main()
