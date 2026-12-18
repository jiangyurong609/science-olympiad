"""Connect through a pinned, localhost-only SSH tunnel; never print database secrets."""
import json
import os
import boto3
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url


def connect():
    caller = boto3.client('sts', region_name='us-east-1').get_caller_identity()
    if caller['Account'] != '968053968165':
        raise RuntimeError('Unexpected AWS account')
    config = json.loads(boto3.client('secretsmanager', region_name='us-east-1').get_secret_value(
        SecretId='soplat/fresh/runtime')['SecretString'])
    url = make_url(config['DATABASE_URL'])
    if url.host != 'soplat-fresh.cobai0kcgxfi.us-east-1.rds.amazonaws.com' or url.database != 'soplat':
        raise RuntimeError('Unexpected database target')
    os.environ.update(AUTH_PROVIDER='cognito', COGNITO_USER_POOL_ID='us-east-1_97eKawMVN',
        COGNITO_CLIENT_ID='1kc1liha6jphskn42o6fttr1hl',
        COGNITO_DOMAIN='https://fieldstone-study-968053968165.auth.us-east-1.amazoncognito.com',
        EMAIL_DELIVERY_PROVIDER='ses', SES_FROM_EMAIL='notifications@science-olympiad.com',
        PUBLIC_APP_URL='https://science-olympiad.com', ARTIFACT_STORE_BACKEND='s3',
        ARTIFACT_STORE_BUCKET='soplat-recovery-artifacts-1nhenmqxrueg')
    from app.core.config import get_settings
    get_settings.cache_clear()
    return create_engine(url.set(host='127.0.0.1', port=int(os.environ.get('SOPLAT_DB_TUNNEL_PORT', '15438'))),
                         connect_args={'connect_timeout': 10}, pool_pre_ping=True)
