"""Restore Rocks & Minerals course rows to the versions visible before the 2026-10-24 release.

Read-only by default. Apply with SOPLAT_PROD_WRITE=1. Immutable lesson/practice versions and student
progress are retained; only current pointers and prior metadata are restored.
"""
from __future__ import annotations
import argparse, json, os, subprocess
from pathlib import Path
from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
ROOT=Path(__file__).resolve().parent.parent
MANIFEST=ROOT/'docs/history/rm-course-quality-release-2026-10-24.json'

def connect():
    raw=subprocess.check_output(['gcloud','secrets','versions','access','latest','--secret=soplat-database-url','--project=video-agent-493605'],text=True).strip()
    url=make_url(raw).set(drivername='postgresql+psycopg2',host='127.0.0.1',port=5434).difference_update_query(['host','port'])
    return create_engine(url,pool_pre_ping=True)

def restore_manifest(db, manifest, *, apply=True):
    from app.models.entities import AuditLog, Lesson, PracticeSet, Skill
    changes=[]
    for entry in manifest['lessons']:
        row=db.get(Lesson,entry['id'])
        if row is None or row.slug != entry['slug'] or row.current_version != entry['expected_after_version']:
            raise ValueError(f"lesson changed since release: {entry['slug']}")
        if apply:
            for key,value in entry['before'].items(): setattr(row,key,value)
        changes.append(('lesson',row.id))
    for entry in manifest['skills']:
        row=db.get(Skill,entry['id'])
        if row is None or row.slug != entry['slug']:
            raise ValueError(f"skill changed since release: {entry['slug']}")
        if apply:
            for key,value in entry['before'].items(): setattr(row,key,value)
        changes.append(('skill',row.id))
    for entry in manifest['practice_sets']:
        row=db.get(PracticeSet,entry['id'])
        if row is None or row.slug != entry['slug'] or row.current_version != entry['expected_after_version']:
            raise ValueError(f"practice set changed since release: {entry['slug']}")
        if apply:
            for key,value in entry['before'].items(): setattr(row,key,value)
        changes.append(('practice_set',row.id))
    if apply:
        db.add(AuditLog(actor_user_id=None,action='rm_quality_content_rollback',entity_type='event',
                        entity_id=str(manifest['event_id']),details={'restored':len(changes),'student_work_preserved':True}))
    return changes

def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--apply',action='store_true'); args=ap.parse_args(argv)
    if args.apply and os.environ.get('SOPLAT_PROD_WRITE')!='1': raise SystemExit('refusing: --apply requires SOPLAT_PROD_WRITE=1')
    manifest=json.loads(MANIFEST.read_text()); engine=connect()
    try:
        with Session(engine) as db:
            if not args.apply: db.execute(text('SET TRANSACTION READ ONLY'))
            try: changes=restore_manifest(db,manifest,apply=args.apply)
            except ValueError as ex: raise SystemExit(f'refusing: {ex}')
            result={'action':'restored' if args.apply else 'rollback_dry_run','lessons':sum(t=='lesson' for t,_ in changes),
                    'skills':sum(t=='skill' for t,_ in changes),'practice_sets':sum(t=='practice_set' for t,_ in changes),
                    'versions_and_student_work_deleted':False}
            if args.apply: db.commit()
            else: db.rollback()
            print(json.dumps(result,indent=2))
    finally: engine.dispose()
    return 0
if __name__=='__main__': raise SystemExit(main())
