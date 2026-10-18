"""Read-only audit of the Roller Coaster B 2027 event: rows, lessons, practice sets, exams, progress.

Works against the local SQLite dev DB (default) or PRODUCTION through the Cloud SQL proxy
(`--prod`, 127.0.0.1:5434, opened READ ONLY; the URL is built in-process from Secret Manager and
never printed). Nothing is written to either database.

    PYTHONPATH=. python -m scripts.audit_rc_course [--prod] [--json out.json]
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import subprocess
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
EVENT_SLUG = "roller-coaster-b-2027"


def connect(prod: bool):
    if not prod:
        conn = sqlite3.connect(f"file:{ROOT / 'science_olympiad.db'}?mode=ro", uri=True)
        return conn, "?"
    import psycopg2
    raw = subprocess.check_output(
        ["gcloud", "secrets", "versions", "access", "latest", "--secret=soplat-database-url"], text=True).strip()
    user, password, dbname = re.match(r"(?:postgresql(?:\+\w+)?)://([^:]+):([^@]+)@[^/]*/([^?]+)", raw).groups()
    conn = psycopg2.connect(host="127.0.0.1", port=5434, user=unquote(user), password=unquote(password), dbname=dbname)
    conn.set_session(readonly=True)
    return conn, "%s"


def rows(conn, ph, sql, args=()):
    cur = conn.cursor()
    cur.execute(sql.replace("?", ph), args)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def as_json(v):
    return json.loads(v) if isinstance(v, str) else (v or [])


def audit(prod: bool) -> dict:
    conn, ph = connect(prod)
    out: dict = {"target": "prod" if prod else "local"}
    events = rows(conn, ph, "select * from events where slug = ?", (EVENT_SLUG,))
    out["events"] = events
    if not events:
        return out
    ev = events[0]["id"]
    out["courses"] = rows(conn, ph, "select id, slug, title, status, current_version from courses where event_id = ?", (ev,))
    cids = [c["id"] for c in out["courses"]]
    out["units"] = rows(conn, ph, "select id, slug, title, status, sequence from course_units where course_id in (%s) order by sequence" %
                        ",".join(map(str, cids or [0])))
    lessons = rows(conn, ph, "select id, slug, title, status, disposition, disposition_version, current_version, sequence, "
                             "estimated_minutes from lessons where event_id = ? order by sequence, id", (ev,))
    for l in lessons:
        v = rows(conn, ph, "select content, citations, review_status from lesson_versions where lesson_id = ? and version = ?",
                 (l["id"], l["current_version"]))
        blocks = as_json(v[0]["content"]) if v else []
        l["review_status"] = v[0]["review_status"] if v else None
        l["n_citations"] = len(as_json(v[0]["citations"])) if v else 0
        l["block_types"] = dict(Counter(b.get("type") for b in blocks))
        l["headings"] = [b.get("heading") or b.get("title") or "" for b in blocks][:40]
        l["text"] = " ".join(json.dumps(b, ensure_ascii=False) for b in blocks)[:60000]
        l["checkpoints"] = sum(1 for b in blocks if b.get("type") == "checkpoint")
        prog = rows(conn, ph, "select status, count(*) n from lesson_progress where lesson_id = ? group by status", (l["id"],))
        l["progress"] = {p["status"]: p["n"] for p in prog}
    out["lessons"] = lessons
    out["practice_sets"] = rows(conn, ph, "select id, slug, title, status, practice_type, current_version from practice_sets where event_id = ?", (ev,))
    for p in out["practice_sets"]:
        v = rows(conn, ph, "select items, review_status from practice_set_versions where practice_set_id = ? and version = ?",
                 (p["id"], p["current_version"]))
        p["n_items"] = len(as_json(v[0]["items"])) if v else 0
        p["review_status"] = v[0]["review_status"] if v else None
    out["exams"] = rows(conn, ph, "select id, title, published, disposition, release_class from exams where event_id = ?", (ev,))
    out["questions_by_status"] = rows(conn, ph, "select status, count(*) n from questions where event_id = ? group by status", (ev,))
    out["skills"] = rows(conn, ph, "select slug, name, status from skills where course_id in (%s)" % ",".join(map(str, cids or [0])))
    out["concepts"] = rows(conn, ph, "select count(*) n from concepts where event_id = ?", (ev,))
    out["sources"] = rows(conn, ph, "select count(*) n from event_source_maps where event_id = ?", (ev,))
    conn.rollback() if prod else None
    conn.close()
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prod", action="store_true")
    ap.add_argument("--json", default=None)
    args = ap.parse_args(argv)
    res = audit(args.prod)
    if args.json:
        Path(args.json).write_text(json.dumps(res, indent=1, ensure_ascii=False, default=str))
    for k in ("target", "events", "courses", "units", "practice_sets", "exams", "questions_by_status", "concepts", "sources"):
        print(k, json.dumps(res.get(k), default=str)[:1500])
    for l in res.get("lessons", []):
        print(f"{l['sequence']:>4} {l['slug']:<42} {l['status']:<10} {str(l['disposition']):<22} v{l['current_version']} "
              f"blocks={sum(l['block_types'].values())} cp={l['checkpoints']} {l['progress']} | {l['title']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
