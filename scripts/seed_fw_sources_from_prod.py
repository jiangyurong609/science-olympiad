"""Copy event 58's open teaching sources from PRODUCTION (read-only) into the local dev database.

Why not just re-fetch them? The lesson import remaps every passage citation by
(source URL, passage content hash). Passages are cut from a snapshot's text deterministically, so
two databases holding the SAME snapshot produce the SAME passage hashes, and a lesson authored
locally cites exactly the passages prod already holds. A fresh fetch of a Wikipedia page a day
later is a different snapshot, and every hash after the first edit differs.

Reads production through the Cloud SQL proxy on 127.0.0.1:5434 inside a READ ONLY transaction.
The URL is built in-process from Secret Manager and never printed. Writes only to the database
named by DATABASE_URL, and refuses to run if that is not SQLite.

Only http(s) teaching sources and the official-rules source are copied. Imported past tests
(`local://`) are never teaching evidence and are skipped.

    DATABASE_URL=sqlite:///./science_olympiad.db PYTHONPATH=. python -m scripts.seed_fw_sources_from_prod
    ... --apply
"""
from __future__ import annotations

import argparse
import re
import subprocess
from urllib.parse import unquote

import psycopg2
from sqlalchemy import select

from app.core.database import SessionLocal, engine
from app.models.entities import Event, EventSourceMap, Source, SourceSnapshot

EVENT_SLUG = "dynamic-planet-b-2027"
PROXY_PORT = 5434


def prod_connection():
    raw = subprocess.check_output(
        ["gcloud", "secrets", "versions", "access", "latest", "--secret=soplat-database-url"],
        text=True).strip()
    m = re.match(r"(?:postgresql(?:\+\w+)?)://([^:]+):([^@]+)@[^/]*/([^?]+)", raw)
    user, password, dbname = m.groups()
    conn = psycopg2.connect(host="127.0.0.1", port=PROXY_PORT, user=unquote(user),
                            password=unquote(password), dbname=dbname)
    conn.set_session(readonly=True)
    return conn


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    if engine.dialect.name != "sqlite":
        raise SystemExit("refusing: this script writes only to a local SQLite database")

    conn = prod_connection()
    cur = conn.cursor()
    cur.execute("""
        select s.id, s.url, s.title, s.publisher, s.rights_status, s.license_name, s.approved,
               s.crawl_status
        from sources s join event_source_maps m on m.source_id = s.id
        join events e on e.id = m.event_id
        where e.slug = %s and (s.url like 'http%%' or s.url like 'rules://%%')
        order by s.id""", (EVENT_SLUG,))
    prod_sources = cur.fetchall()
    stats = {"prod_sources": len(prod_sources), "sources_added": 0, "snapshots_added": 0,
             "already_local": 0, "no_snapshot": 0, "maps_added": 0}
    with SessionLocal() as db:
        event = db.scalar(select(Event).where(Event.slug == EVENT_SLUG))
        if event is None:
            raise SystemExit(f"no local event {EVENT_SLUG}")
        for pid, url, title, publisher, rights, license_name, approved, crawl_status in prod_sources:
            cur.execute("""select final_url, content_hash, content_type, byte_count, extracted_text,
                           metadata_json, change_kind from source_snapshots
                           where source_id = %s order by id desc limit 1""", (pid,))
            snap = cur.fetchone()
            source = db.scalar(select(Source).where(Source.url == url))
            if snap is None or not (snap[4] or "").strip():
                stats["no_snapshot"] += 1
                continue
            if source is None:
                stats["sources_added"] += 1
                if args.apply:
                    source = Source(url=url, title=title, publisher=publisher or "",
                                    rights_status=rights, license_name=license_name or "",
                                    approved=bool(approved), crawl_status=crawl_status or "ok",
                                    content_hash=snap[1], extracted_text=snap[4])
                    db.add(source)
                    db.flush()
            else:
                stats["already_local"] += 1
            if source is not None and args.apply:
                have = db.scalar(select(SourceSnapshot).where(
                    SourceSnapshot.source_id == source.id,
                    SourceSnapshot.content_hash == snap[1]))
                if have is None:
                    db.add(SourceSnapshot(
                        source_id=source.id, final_url=snap[0], content_hash=snap[1],
                        content_type=snap[2] or "text/html", byte_count=snap[3] or len(snap[4]),
                        extracted_text=snap[4], metadata_json=snap[5] or {},
                        change_kind=snap[6] or "new"))
                    stats["snapshots_added"] += 1
                if not db.scalar(select(EventSourceMap).where(
                        EventSourceMap.event_id == event.id, EventSourceMap.source_id == source.id)):
                    db.add(EventSourceMap(
                        event_id=event.id, source_id=source.id, purpose="fact_grounding",
                        source_tier=0, required=False, required_artifact_types=["parsed_text"],
                        source_universe_version="hydrology", reviewed=True,
                        notes="copied from production by seed_fw_sources_from_prod"))
                    stats["maps_added"] += 1
        if args.apply:
            db.commit()
    conn.close()
    print(("APPLIED " if args.apply else "DRY-RUN ") + str(stats))


if __name__ == "__main__":
    main()
