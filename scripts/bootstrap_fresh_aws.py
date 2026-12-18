"""Initialize an explicitly empty AWS database from a content-only seed.

Requires --apply and SOPLAT_PROD_WRITE=1. Never imports users or student work.
Retries verify the seed marker; no existing rows are deleted or replaced.
"""
import argparse
import hashlib
import json
import os
import sqlite3
import subprocess
import tempfile
from datetime import datetime


CONTENT_TABLES = {
    'events', 'courses', 'course_versions', 'course_units', 'skills', 'lessons',
    'lesson_versions', 'lesson_skills', 'sources', 'source_snapshots', 'questions',
    'exams', 'exam_items', 'audit_logs',
}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--apply', action='store_true')
    args = p.parse_args()
    if not args.apply:
        print(json.dumps({'dry_run': True, 'action': 'initialize empty AWS database from content-only seed'}))
        return
    if os.environ.get('SOPLAT_PROD_WRITE') != '1':
        raise SystemExit('Requires SOPLAT_PROD_WRITE=1')
    import boto3
    import psycopg2
    from psycopg2 import sql
    from sqlalchemy.engine import make_url
    url = make_url(os.environ['DATABASE_URL'])
    assert url.host.endswith('.us-east-1.rds.amazonaws.com') and url.database == 'soplat'
    assert url.username == 'soplat_app'
    master = json.loads(boto3.client('secretsmanager').get_secret_value(
        SecretId=os.environ['BOOTSTRAP_MASTER_SECRET'])['SecretString'])
    admin = psycopg2.connect(host=url.host, dbname='postgres', user=master['username'],
                             password=master['password'], sslmode='require')
    admin.autocommit = True
    with admin.cursor() as c:
        c.execute("SELECT 1 FROM pg_roles WHERE rolname='soplat_app'")
        if not c.fetchone():
            c.execute(sql.SQL('CREATE ROLE soplat_app LOGIN PASSWORD {}').format(sql.Literal(url.password)))
        c.execute('ALTER DATABASE soplat OWNER TO soplat_app')
    admin.close()
    subprocess.run(['alembic', 'upgrade', 'head'], check=True)
    from app.core.database import engine, Base
    from app.models import entities  # noqa: F401
    from sqlalchemy import select, text, DateTime, JSON, Boolean
    raw = boto3.client('s3').get_object(Bucket=os.environ['ARTIFACT_STORE_BUCKET'],
                                       Key=os.environ['FRESH_CONTENT_KEY'])['Body'].read()
    digest = hashlib.sha256(raw).hexdigest()
    assert digest == os.environ['FRESH_CONTENT_SHA256'], 'Seed hash mismatch'
    with tempfile.NamedTemporaryFile(suffix='.sqlite3') as f:
        f.write(raw); f.flush()
        seed = sqlite3.connect(f.name)
        seed.row_factory = sqlite3.Row
        for table in ['users', 'attempts', 'attempt_submissions', 'responses', 'lesson_progress']:
            assert seed.execute(f'SELECT count(*) FROM "{table}"').fetchone()[0] == 0, 'Seed contains student data'
        with engine.begin() as db:
            db.execute(text('SELECT pg_advisory_xact_lock(734620272)'))
            marker = db.execute(text("SELECT details FROM audit_logs WHERE action='aws_fresh_content_seed'")).scalar()
            if marker:
                assert marker['sha256'] == digest, 'A different seed was already applied'
                print(json.dumps({'already_applied': True, 'sha256': digest})); return
            for table in Base.metadata.sorted_tables:
                if table.name not in CONTENT_TABLES:
                    assert db.scalar(select(__import__('sqlalchemy').func.count()).select_from(table)) == 0, 'Target contains non-content data'
            assert db.scalar(text('SELECT count(*) FROM events')) == 0, 'Target is not empty'
            counts = {}
            for table in Base.metadata.sorted_tables:
                if table.name not in CONTENT_TABLES:
                    continue
                rows = []
                for row in seed.execute(f'SELECT * FROM "{table.name}"'):
                    values = dict(row)
                    for column in table.columns:
                        value = values.get(column.name)
                        if value is not None and isinstance(column.type, JSON):
                            values[column.name] = json.loads(value)
                        elif value is not None and isinstance(column.type, DateTime):
                            values[column.name] = datetime.fromisoformat(value)
                        elif value is not None and isinstance(column.type, Boolean):
                            values[column.name] = bool(value)
                    rows.append(values)
                if rows:
                    db.execute(table.insert(), rows)
                    counts[table.name] = len(rows)
                    if 'id' in table.c:
                        name = table.name
                        db.execute(text(f"SELECT setval(pg_get_serial_sequence('{name}', 'id'), (SELECT max(id) FROM \"{name}\"), true)"))
            db.execute(Base.metadata.tables['audit_logs'].insert().values(
                action='aws_fresh_content_seed', entity_type='database', entity_id='fresh',
                details={'sha256': digest, 'counts': counts, 'previous_student_history': 'unavailable'}))
        seed.close()
    print(json.dumps({'initialized': True, 'content_counts': counts, 'student_users_imported': 0}))


if __name__ == '__main__':
    main()
