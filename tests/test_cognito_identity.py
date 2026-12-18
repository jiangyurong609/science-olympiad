from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from jose import jwt
from app.services import cognito_identity as identity
from app.core.database import SessionLocal
from app.models.entities import User
from sqlalchemy import select


def test_cognito_verifies_pool_client_signature_and_revocation(monkeypatch):
    s=SimpleNamespace(cognito_region='us-east-1',cognito_user_pool_id='pool',cognito_client_id='client')
    monkeypatch.setattr(identity,'get_settings',lambda:s)
    monkeypatch.setattr(identity,'_keys',lambda issuer:[{'kid':'key'}])
    monkeypatch.setattr(jwt,'get_unverified_header',lambda token:{'kid':'key'})
    decode=Mock(return_value={'sub':'subject','token_use':'access','client_id':'client'})
    monkeypatch.setattr(jwt,'decode',decode)
    aws=Mock();aws.get_user.return_value={'UserAttributes':[{'Name':'sub','Value':'subject'},{'Name':'email','Value':'learner@example.com'},{'Name':'email_verified','Value':'true'}]}
    monkeypatch.setattr('boto3.client',lambda *a,**kw:aws)
    assert identity.verify_cognito_access_token('access')['email']=='learner@example.com'
    assert decode.call_args.kwargs['issuer']=='https://cognito-idp.us-east-1.amazonaws.com/pool'
    assert decode.call_args.kwargs['algorithms']==['RS256']
    decode.return_value={'sub':'subject','token_use':'access','client_id':'other-client'}
    with pytest.raises(identity.CognitoIdentityError):identity.verify_cognito_access_token('wrong-client')
    decode.return_value={'sub':'subject','token_use':'id','client_id':'client'}
    with pytest.raises(identity.CognitoIdentityError):identity.verify_cognito_access_token('id-token')
    decode.return_value={'sub':'subject','token_use':'access','client_id':'client'}
    aws.get_user.side_effect=RuntimeError('revoked')
    with pytest.raises(identity.CognitoIdentityError):identity.verify_cognito_access_token('revoked')


def test_cognito_bootstrap_binds_subject_and_never_promotes_email(client,monkeypatch):
    monkeypatch.setattr('app.api.routes.get_settings',lambda:SimpleNamespace(auth_provider='cognito',environment='test'))
    claims={'uid':'aws-subject','email':'owner@example.com','email_verified':True}
    monkeypatch.setattr('app.api.routes.verify_cognito_access_token',lambda token:claims)
    r=client.post('/api/auth/cognito/bootstrap',headers={'Authorization':'Bearer verified'},json={'full_name':'New Student','division':'B','age_years':14,'role':'admin'})
    assert r.status_code==200 and r.json()['user']['role']=='student'
    with SessionLocal() as db:
        user=db.scalar(select(User).where(User.cognito_uid=='aws-subject'));assert user.firebase_uid is None
    assert client.get('/api/auth/me',headers={'Authorization':'Bearer verified'}).status_code==200
    claims['uid']='another-subject'
    assert client.get('/api/auth/me',headers={'Authorization':'Bearer verified'}).status_code==401
    assert client.post('/api/auth/cognito/bootstrap',headers={'Authorization':'Bearer verified'},json={'full_name':'Other Person','division':'B'}).status_code==409


def test_cognito_unverified_email_cannot_create_profile(client,monkeypatch):
    monkeypatch.setattr('app.api.routes.get_settings',lambda:SimpleNamespace(auth_provider='cognito',environment='test'))
    monkeypatch.setattr('app.api.routes.verify_cognito_access_token',lambda token:{'uid':'x','email':'x@example.com','email_verified':False})
    assert client.post('/api/auth/cognito/bootstrap',headers={'Authorization':'Bearer x'},json={'full_name':'Unverified','division':'B'}).status_code==403


def test_cognito_child_waits_for_explicit_guardian_approval(client,monkeypatch):
    from app.models.entities import NotificationOutbox
    from urllib.parse import parse_qs, urlparse
    monkeypatch.setattr('app.api.routes.get_settings',lambda:SimpleNamespace(auth_provider='cognito',environment='test'))
    monkeypatch.setattr('app.api.routes.verify_cognito_access_token',lambda token:{'uid':'child','email':'child@example.com','email_verified':True})
    r=client.post('/api/auth/cognito/bootstrap',headers={'Authorization':'Bearer child'},json={'full_name':'Child Student','division':'B','age_years':12,'guardian_email':'guardian@example.com'})
    assert r.status_code==200 and r.json()['pending_guardian_consent']
    with SessionLocal() as db:
        row=db.scalar(select(NotificationOutbox));assert row.recipient=='guardian@example.com'
        token=parse_qs(urlparse(row.payload['action_url']).query)['guardian_consent'][0]
    assert client.get('/api/auth/me',headers={'Authorization':'Bearer child'}).status_code==401
    assert client.post('/api/auth/guardian-consent/details',json={'token':token}).json()['student_name']=='Child Student'
    assert client.get('/api/auth/me',headers={'Authorization':'Bearer child'}).status_code==401
    assert client.post('/api/auth/guardian-consent',json={'token':token}).status_code==200
    assert client.get('/api/auth/me',headers={'Authorization':'Bearer child'}).status_code==200
    assert client.post('/api/auth/guardian-consent',json={'token':token}).status_code==404


def test_initial_admin_requires_verified_identity_and_private_allowlist(client,monkeypatch):
    monkeypatch.setattr('app.api.routes.get_settings',lambda:SimpleNamespace(auth_provider='cognito',environment='test',bootstrap_admin_emails='trusted@example.com'))
    claims={'uid':'owner-subject','email':'trusted@example.com','email_verified':False}
    monkeypatch.setattr('app.api.routes.verify_cognito_access_token',lambda token:claims)
    request=lambda:client.post('/api/auth/cognito/bootstrap',headers={'Authorization':'Bearer owner'},json={'full_name':'Owner Person','division':'B','age_years':30})
    assert request().status_code==403
    claims['email_verified']=True
    assert request().json()['user']['role']=='admin'
