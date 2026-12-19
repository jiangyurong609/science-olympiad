from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from google.auth import exceptions
from app.services import firebase_aws_credentials as credentials
from scripts.migrate_aws_firebase_identities import validate_mapping


def test_ecs_supplier_uses_refreshable_task_credentials(monkeypatch):
    session=Mock();monkeypatch.setattr(credentials.boto3,'Session',lambda:session)
    session.get_credentials.return_value.get_frozen_credentials.return_value=SimpleNamespace(access_key='temporary',secret_key='secret',token='session')
    supplier=credentials.EcsAwsCredentialsSupplier();first=supplier.get_aws_security_credentials(None,None)
    assert first.access_key_id=='temporary' and first.session_token=='session'
    session.get_credentials.return_value.get_frozen_credentials.return_value=SimpleNamespace(access_key='rotated',secret_key='new',token='new-session')
    assert supplier.get_aws_security_credentials(None,None).access_key_id=='rotated'


def test_firebase_admin_credentials_use_wif_impersonation_not_a_key(monkeypatch):
    constructor=Mock();monkeypatch.setattr(credentials.aws,'Credentials',constructor)
    monkeypatch.setattr(credentials.boto3,'Session',Mock())
    result=credentials.FirebaseAwsCredential('//iam.googleapis.com/projects/123/pool/provider','auth@example.iam.gserviceaccount.com')
    assert result.get_credential() is constructor.return_value
    args=constructor.call_args.kwargs
    assert args['subject_token_type']=='urn:ietf:params:aws:token-type:aws4_request'
    assert args['service_account_impersonation_url'].endswith('/auth@example.iam.gserviceaccount.com:generateAccessToken')
    assert 'private_key' not in args


def test_missing_task_credentials_fail_closed(monkeypatch):
    session=Mock();session.get_credentials.return_value=None
    monkeypatch.setattr(credentials.boto3,'Session',lambda:session)
    with pytest.raises(exceptions.RefreshError):credentials.EcsAwsCredentialsSupplier().get_aws_security_credentials(None,None)


def records():
    user=SimpleNamespace(id=7,email='student@gmail.com',cognito_uid='existing-subject',firebase_uid=None,role='student')
    source={'Enabled':True,'UserStatus':'CONFIRMED','Attributes':[{'Name':'sub','Value':'existing-subject'},{'Name':'email','Value':'student@gmail.com'},{'Name':'email_verified','Value':'true'}]}
    firebase=SimpleNamespace(uid='old-firebase-uid',email='student@gmail.com',email_verified=True,disabled=False)
    return user,source,firebase


def test_identity_mapping_retains_the_application_user_and_role():
    user,source,firebase=records();before=vars(user).copy()
    assert validate_mapping(user,source,firebase)=='old-firebase-uid'
    assert vars(user)==before


@pytest.mark.parametrize('field,value',[('email_verified',False),('disabled',True),('email','other@gmail.com')])
def test_untrusted_firebase_identity_cannot_take_existing_work(field,value):
    user,source,firebase=records();setattr(firebase,field,value)
    with pytest.raises(ValueError):validate_mapping(user,source,firebase)


@pytest.mark.parametrize('change',['disabled','unverified','subject','email','existing_binding'])
def test_source_mismatch_or_existing_binding_blocks_mapping(change):
    user,source,firebase=records()
    if change=='disabled':source['Enabled']=False
    if change=='unverified':source['Attributes'][2]['Value']='false'
    if change=='subject':source['Attributes'][0]['Value']='other-subject'
    if change=='email':source['Attributes'][1]['Value']='other@gmail.com'
    if change=='existing_binding':user.firebase_uid='another-firebase-user'
    with pytest.raises(ValueError):validate_mapping(user,source,firebase)


def test_restored_firebase_keeps_verified_admin_allowlist(client,monkeypatch):
    from app.api import routes
    monkeypatch.setattr(routes,'get_settings',lambda:SimpleNamespace(auth_provider='firebase',environment='test',bootstrap_admin_emails='owner@gmail.com'))
    monkeypatch.setattr(routes,'verify_firebase_id_token',lambda token:{'uid':'verified-owner','email':'owner@gmail.com','email_verified':True})
    response=client.post('/api/auth/firebase/bootstrap',headers={'Authorization':'Bearer verified'},json={'full_name':'Owner','division':'B'})
    assert response.status_code==200 and response.json()['user']['role']=='admin'


def test_restored_firebase_sends_guardian_approval_and_expires_it(client,monkeypatch):
    from app.api import routes
    from app.core.database import SessionLocal
    from app.models.entities import GuardianConsent,NotificationOutbox,User
    from sqlalchemy import select
    from datetime import datetime,timedelta,timezone
    monkeypatch.setattr(routes,'get_settings',lambda:SimpleNamespace(auth_provider='firebase',environment='test',bootstrap_admin_emails=''))
    monkeypatch.setattr(routes,'verify_firebase_id_token',lambda token:{'uid':'child-firebase','email':'child@gmail.com','email_verified':True})
    response=client.post('/api/auth/firebase/bootstrap',headers={'Authorization':'Bearer verified'},json={'full_name':'Child','division':'B','age_years':12,'guardian_email':'parent@gmail.com'})
    assert response.status_code==200 and response.json()['pending_guardian_consent']
    with SessionLocal() as db:
        assert not db.get(User,response.json()['user']['id']).is_active
        outbox=db.scalar(select(NotificationOutbox));assert outbox.recipient=='parent@gmail.com'
        consent=db.scalar(select(GuardianConsent));consent.created_at=datetime.now(timezone.utc)-timedelta(days=8);db.commit()
    result=client.post('/api/auth/guardian-consent',json={'token':response.json()['development_consent_token']})
    assert result.status_code==410


@pytest.mark.parametrize('expired',[False,True])
def test_transition_auth_preserves_existing_subject_and_expires_without_discarding_offline_work(client,monkeypatch,expired):
    from app.api import routes
    from app.core.database import SessionLocal
    from app.models.entities import User
    from datetime import datetime,timedelta,timezone
    deadline=datetime.now(timezone.utc)+timedelta(hours=-1 if expired else 1)
    monkeypatch.setattr(routes,'get_settings',lambda:SimpleNamespace(auth_provider='firebase',cognito_fallback_until=deadline.isoformat(),cognito_region='us-east-1',cognito_user_pool_id='pool'))
    monkeypatch.setattr(routes.jwt,'get_unverified_claims',lambda token:{'iss':'https://cognito-idp.us-east-1.amazonaws.com/pool'})
    verifier=Mock(return_value={'uid':'native-subject'});monkeypatch.setattr(routes,'verify_cognito_access_token',verifier)
    with SessionLocal() as db:
        user=User(email='learner@gmail.com',full_name='Existing student',cognito_uid='native-subject',firebase_uid='firebase-subject',role='student',division='B');db.add(user);db.commit();uid=user.id
    response=client.get('/api/auth/me',headers={'Authorization':'Bearer existing-session'})
    if expired:
        assert response.status_code==409;verifier.assert_not_called()
    else:
        assert response.status_code==200 and response.json()['id']==uid;verifier.assert_called_once()


def test_staging_accepts_firebase_with_full_verification_before_primary_ui_switch(client,monkeypatch):
    from app.api import routes
    from app.core.database import SessionLocal
    from app.models.entities import User
    from datetime import datetime,timedelta,timezone
    settings=SimpleNamespace(auth_provider='cognito',cognito_fallback_until=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat(),cognito_region='us-east-1',cognito_user_pool_id='pool',firebase_project_id='project',environment='test')
    monkeypatch.setattr(routes,'get_settings',lambda:settings)
    monkeypatch.setattr(routes.jwt,'get_unverified_claims',lambda token:{'iss':'https://securetoken.google.com/project'})
    verifier=Mock(return_value={'uid':'firebase-subject','email':'student@gmail.com','email_verified':True});monkeypatch.setattr(routes,'verify_firebase_id_token',verifier)
    with SessionLocal() as db:
        user=User(email='student@gmail.com',full_name='Same student',cognito_uid='native-subject',firebase_uid='firebase-subject',role='student',division='B');db.add(user);db.commit();uid=user.id
    response=client.get('/api/auth/me',headers={'Authorization':'Bearer firebase-session'})
    assert response.status_code==200 and response.json()['id']==uid;verifier.assert_called_once()
    response=client.post('/api/auth/firebase/bootstrap',headers={'Authorization':'Bearer firebase-session'},json={'full_name':'Same student','division':'B'})
    assert response.status_code==200 and response.json()['user']['id']==uid


def test_transition_issuer_hint_never_bypasses_actual_signature_verification(client,monkeypatch):
    from app.api import routes
    from datetime import datetime,timedelta,timezone
    settings=SimpleNamespace(auth_provider='firebase',cognito_fallback_until=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat(),cognito_region='us-east-1',cognito_user_pool_id='pool',firebase_project_id='project')
    monkeypatch.setattr(routes,'get_settings',lambda:settings)
    monkeypatch.setattr(routes.jwt,'get_unverified_claims',lambda token:{'iss':'https://cognito-idp.us-east-1.amazonaws.com/pool'})
    monkeypatch.setattr(routes,'verify_cognito_access_token',Mock(side_effect=routes.CognitoIdentityError('bad signature')))
    assert client.get('/api/auth/me',headers={'Authorization':'Bearer forged-session'}).status_code==401
