"""Archive old Dynamic Planet rotations without deleting learning records.

Dry run by default. Production requires --prod --apply and SOPLAT_PROD_WRITE=1.
An exact before/after manifest supports rollback with --restore MANIFEST --apply.
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from scripts.audit_rc_course import connect, rows

ROOT = Path(__file__).resolve().parent.parent
FIELDS = {
    "events": ("active", "season_status"),
    "courses": ("status",),
    "lessons": ("status", "disposition"),
    "exams": ("published",),
    "practice_sets": ("status",),
    "questions": ("status",),
}


def plan(conn, ph):
    events = rows(conn, ph, "select id, slug, season from events where slug in (?, ?)",
                  ("dynamic-planet-b", "dynamic-planet-c"))
    if len(events) != 2 or any(e["season"] != 2026 for e in events):
        raise ValueError("Expected the two 2026 Dynamic Planet events; refusing broader changes")
    ids = [e["id"] for e in events]
    changes = []
    for table, fields in FIELDS.items():
        where = "id" if table == "events" else "event_id"
        found = rows(conn, ph, f"select id, {', '.join(fields)} from {table} "
                     f"where {where} in (?, ?) order by id", ids)
        desired = ({"active": False, "season_status": "prior_season_practice"}
                   if table == "events" else {"published": False} if table == "exams"
                   else {k: "withdrawn" for k in fields})
        for row in found:
            before = {k: row[k] for k in fields}
            if before != desired:
                changes.append({"table": table, "id": row["id"], "before": before,
                                "after": desired.copy()})
    return changes


def apply_changes(conn, ph, changes, restore=False):
    cur = conn.cursor()
    for table, fields in FIELDS.items():
        group = [c for c in changes if c["table"] == table]
        if not group:
            continue
        current = {r['id']: {k: r[k] for k in fields} for r in rows(
            conn, ph, f"select id, {', '.join(fields)} from {table} where id in ("
            + ', '.join('?' for _ in group) + ')', tuple(c['id'] for c in group))}
        for change in group:
            expected = change["after"] if restore else change["before"]
            if current.get(change['id']) != expected:
                raise ValueError(f"Concurrent change on {table} {change['id']}; refusing overwrite")
        sql = f"update {table} set " + ", ".join(f"{k} = {ph}" for k in fields) + f" where id = {ph}"
        values = [tuple((c["before"] if restore else c["after"])[k] for k in fields) + (c["id"],)
                  for c in group]
        # Batch on Postgres to avoid a network round-trip for each question.
        if ph == "%s":
            from psycopg2.extras import execute_batch
            execute_batch(cur, sql, values)
        else:
            cur.executemany(sql, values)
        cur.execute("insert into audit_logs (actor_user_id, action, entity_type, entity_id, details, created_at) "
                    f"values (NULL, {ph}, {ph}, {ph}, {ph}, {ph})",
                    ("dp_prior_rotation.restore" if restore else "dp_prior_rotation.archive",
                     table, "dynamic-planet-2026",
                     json.dumps({"reason": "Owner requested archiving non-2027 oceanography rotations",
                                 "changes": group}), datetime.now(timezone.utc).isoformat()))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--prod", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--restore")
    ap.add_argument("--manifest", required=True)
    args = ap.parse_args()
    if args.prod and args.apply and os.environ.get("SOPLAT_PROD_WRITE") != "1":
        raise SystemExit("Production writes require SOPLAT_PROD_WRITE=1")
    if args.apply and not args.prod:
        import sqlite3
        conn, ph = sqlite3.connect(ROOT / "science_olympiad.db"), "?"
    else:
        conn, ph = connect(args.prod)
    try:
        if args.prod:
            conn.set_session(readonly=not args.apply)
        if args.restore:
            saved = json.loads(Path(args.restore).read_text())
            if saved["target"] != ("prod" if args.prod else "local"):
                raise ValueError("Manifest target does not match database")
            changes = saved["changes"]
            for c in changes:
                if c["table"] not in FIELDS or set(c["before"]) != set(FIELDS[c["table"]]):
                    raise ValueError("Invalid restore manifest")
        else:
            changes = plan(conn, ph)
        payload = {"target": "prod" if args.prod else "local", "changes": changes,
                   "applied": False, "restore": bool(args.restore)}
        path = Path(args.manifest)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2, default=str) + "\n")
        if args.apply:
            apply_changes(conn, ph, changes, bool(args.restore))
            conn.commit()
            payload["applied"] = True
            path.write_text(json.dumps(payload, indent=2, default=str) + "\n")
        from collections import Counter
        print(json.dumps({"target": payload["target"], "applied": payload["applied"],
                          "rows": dict(Counter(c["table"] for c in changes))}))
    finally:
        conn.rollback()
        conn.close()


if __name__ == "__main__":
    main()
