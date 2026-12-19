"""Bind existing AWS users to verified Firebase identities; never recreate app users.

Dry-run by default. Run only as an audited one-off task against the fresh AWS DB.
The runtime role temporarily needs ListUsers on this one Cognito pool; Firebase
workload identity has only firebaseauth.viewer. Reports stay in private S3.
"""
import argparse
import json
import os
from datetime import datetime, timezone
from types import SimpleNamespace
import boto3
from sqlalchemy import select, text
from app.core.config import get_settings
from app.core.database import SessionLocal
from app.models.entities import User, AuditLog
from app.services.firebase_identity import _firebase_app

POOL = 'us-east-1_97eKawMVN'


def validate_mapping(user, source, firebase):
    attrs = {a['Name']: a['Value'] for a in source.get('Attributes', [])}
    if (attrs.get('sub') != user.cognito_uid or attrs.get('email', '').lower() != user.email.lower()
            or attrs.get('email_verified') != 'true' or not source.get('Enabled')
            or source.get('UserStatus') not in {'CONFIRMED', 'EXTERNAL_PROVIDER'}):
        raise ValueError(f'Cognito identity is not verified for app user {user.id}')
    if (firebase.disabled or not firebase.email_verified
            or (firebase.email or '').lower() != user.email.lower()):
        raise ValueError(f'Firebase identity is not verified for app user {user.id}')
    if user.firebase_uid and user.firebase_uid != firebase.uid:
        raise ValueError(f'App user {user.id} already has another Firebase identity')
    return firebase.uid


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--report-key', required=True)
    args = parser.parse_args()
    if args.apply and os.environ.get('SOPLAT_PROD_WRITE') != '1':
        raise SystemExit('Production write guard is required')
    s = get_settings()
    from sqlalchemy.engine import make_url
    target = make_url(s.database_url)
    if target.host != 'soplat-fresh.cobai0kcgxfi.us-east-1.rds.amazonaws.com' or target.database != 'soplat':
        raise SystemExit('Unexpected database target')
    if s.firebase_project_id != 'scieneolympiad':
        raise SystemExit('Unexpected Firebase project')
    if not args.report_key.startswith('recovery/firebase-auth-migration/'):
        raise SystemExit('Unexpected report key')
    identity = boto3.client('cognito-idp', region_name='us-east-1')
    sources = {}
    for page in identity.get_paginator('list_users').paginate(UserPoolId=POOL):
        for record in page['Users']:
            attrs = {a['Name']: a['Value'] for a in record.get('Attributes', [])}
            sources[attrs['sub']] = record
    from firebase_admin import auth
    app = _firebase_app()
    report = {'apply':args.apply,'project':'scieneolympiad','mappings':[], 'skipped':[], 'problems':[]}
    with SessionLocal() as db:
        if not args.apply:
            db.execute(text('SET TRANSACTION READ ONLY'))
        users = list(db.scalars(select(User).where(User.cognito_uid.is_not(None))))
        for user in users:
            source = sources.get(user.cognito_uid)
            if not user.is_active and source and not source.get('Enabled'):
                report['skipped'].append({'user_id':user.id,'reason':'disabled in both systems'})
                continue
            try:
                if not source:
                    raise ValueError(f'Missing Cognito identity for app user {user.id}')
                firebase = auth.get_user_by_email(user.email, app=app)
                uid = validate_mapping(user, source, firebase)
                duplicate = db.scalar(select(User).where(User.firebase_uid == uid, User.id != user.id))
                if duplicate:
                    raise ValueError(f'Firebase identity already belongs to app user {duplicate.id}')
                report['mappings'].append({'user_id':user.id, 'email':user.email,
                    'cognito_uid':user.cognito_uid,'old_firebase_uid':user.firebase_uid,'firebase_uid':uid})
            except Exception as exc:
                report['problems'].append({'user_id':user.id,'error_type':type(exc).__name__,'reason':str(exc)[:250]})
        if args.apply and not report['problems']:
            for mapping in report['mappings']:
                user = db.get(User,mapping['user_id'])
                if user.firebase_uid == mapping['firebase_uid']:
                    continue
                user.firebase_uid = mapping['firebase_uid']
                db.add(AuditLog(action='auth.firebase_identity_migrated',entity_type='user',
                    entity_id=str(user.id),details={**mapping,'preserved_app_user_and_work':True}))
            db.commit()
        else:
            db.rollback()
    report['completed_at'] = datetime.now(timezone.utc).isoformat()
    boto3.client('s3', region_name='us-east-1').put_object(
        Bucket=s.artifact_store_bucket, Key=args.report_key,
        Body=json.dumps(report,indent=2).encode(),ContentType='application/json')
    print(json.dumps({'apply':args.apply,'mapped_count':len(report['mappings']),
        'problem_count':len(report['problems']),'report_key':args.report_key}))
    if report['problems']:
        raise SystemExit('Identity migration blocked; inspect private report')


if __name__ == '__main__':
    main()
