"""Verify the configured pool/client signature and check live token revocation."""
from functools import lru_cache
import httpx
from jose import jwt
from botocore.config import Config
from app.core.config import get_settings


class CognitoIdentityError(ValueError):
    pass


@lru_cache(maxsize=4)
def _keys(issuer):
    response = httpx.get(issuer + '/.well-known/jwks.json', timeout=10)
    response.raise_for_status()
    return response.json()['keys']


def verify_cognito_access_token(token):
    s = get_settings()
    issuer = f'https://cognito-idp.{s.cognito_region}.amazonaws.com/{s.cognito_user_pool_id}'
    try:
        header = jwt.get_unverified_header(token)
        keys = _keys(issuer)
        key = next((k for k in keys if k['kid'] == header.get('kid')), None)
        if key is None:
            _keys.cache_clear()
            key = next(k for k in _keys(issuer) if k['kid'] == header.get('kid'))
        claims = jwt.decode(token, key, algorithms=['RS256'], issuer=issuer,
                            options={'verify_aud': False, 'require_exp': True, 'require_sub': True})
        if claims.get('token_use') != 'access' or claims.get('client_id') != s.cognito_client_id:
            raise CognitoIdentityError('Token does not belong to this application')
        import boto3
        user = boto3.client('cognito-idp', region_name=s.cognito_region,
                            config=Config(connect_timeout=3, read_timeout=5, retries={'max_attempts': 1})).get_user(AccessToken=token)
        attrs = {a['Name']: a['Value'] for a in user['UserAttributes']}
        if attrs.get('sub') != claims['sub'] or attrs.get('email_verified') != 'true':
            raise CognitoIdentityError('Verify your email before signing in')
        return {'uid': claims['sub'], 'email': attrs['email'], 'email_verified': True}
    except CognitoIdentityError:
        raise
    except Exception as exc:
        raise CognitoIdentityError('Sign-in is invalid, expired or revoked. Please sign in again.') from exc
