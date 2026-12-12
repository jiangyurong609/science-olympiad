"""Cloud Run Job entry point: browser-independent expiry and deferred grading.

The dedicated PostgreSQL session lock prevents overlapping scheduled executions.
A crash releases the lock; frozen submissions are retried on the next execution.
"""
import argparse
import json
import os
from sqlalchemy import text
from app.core.database import engine, SessionLocal
from app.services.attempt_deadlines import sweep_deadlines


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    if not args.apply:
        print(json.dumps({'dry_run': True, 'action': 'submit expired attempts and retry pending grades'}))
        return
    if os.environ.get('SOPLAT_PROD_WRITE') != '1':
        raise SystemExit('Applying requires SOPLAT_PROD_WRITE=1')
    with engine.connect() as lease:
        postgres = engine.dialect.name == 'postgresql'
        if postgres and not lease.scalar(text('SELECT pg_try_advisory_lock(734620271)')):
            print(json.dumps({'skipped': 'deadline_sweep_already_running'}))
            return
        try:
            with SessionLocal() as db:
                result = sweep_deadlines(db)
            print(json.dumps(result))
            if result['failed']:
                raise RuntimeError('Deadline sweep had failures; inspect attempt IDs in structured output')
        finally:
            if postgres:
                lease.execute(text('SELECT pg_advisory_unlock(734620271)'))


if __name__ == '__main__':
    main()
