import importlib.util
import json
from pathlib import Path
from unittest.mock import Mock
import pytest

spec = importlib.util.spec_from_file_location('google_link', 'infra/aws/cognito_google_link.py')
link = importlib.util.module_from_spec(spec)
spec.loader.exec_module(link)


def event(email='learner@gmail.com', verified='true', source='PreSignUp_ExternalProvider', username='Google_12345'):
    return {'userPoolId':'pool','triggerSource':source,'userName':username,
            'request':{'userAttributes':{'email':email,'email_verified':verified}},'response':{}}


def native(**overrides):
    return {'Username':'existing-subject','Enabled':True,'UserStatus':'CONFIRMED',
            'Attributes':[{'Name':'email','Value':'learner@gmail.com'},
                          {'Name':'email_verified','Value':'true'}],**overrides}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv('USER_POOL_ID','pool')
    client=Mock();client.list_users.return_value={'Users':[native()]}
    monkeypatch.setattr(link.boto3,'client',lambda service:client)
    return client


@pytest.mark.parametrize('username',['Google_12345','google_12345'])
def test_google_preserves_existing_verified_gmail_subject(client,username):
    request=event(username=username);assert link.handler(request,None) is request
    args=client.admin_link_provider_for_user.call_args.kwargs
    assert args['DestinationUser']=={'ProviderName':'Cognito','ProviderAttributeValue':'existing-subject'}
    assert args['SourceUser']=={'ProviderName':'Google','ProviderAttributeName':'Cognito_Subject','ProviderAttributeValue':'12345'}
    assert request['response']=={}


@pytest.mark.parametrize('case',[event(verified='false'),event(email='learner@example.org'),
    event(source='PreSignUp_SignUp'),event(username='Other_123'),event(username='Google_bad'),
    event(email='learner@gmail.com" OR email != "x')])
def test_does_not_link_untrusted_or_native_signup(client,case):
    assert link.handler(case,None) is case
    client.list_users.assert_not_called();client.admin_link_provider_for_user.assert_not_called()


@pytest.mark.parametrize('target',[native(Enabled=False),native(UserStatus='UNCONFIRMED'),
    native(UserStatus='EXTERNAL_PROVIDER'),native(Attributes=[{'Name':'email','Value':'learner@gmail.com'}])])
def test_disabled_unverified_and_federated_accounts_cannot_be_link_targets(client,target):
    client.list_users.return_value={'Users':[target]}
    with pytest.raises(ValueError):link.handler(event(),None)
    client.admin_link_provider_for_user.assert_not_called()


def test_new_google_account_does_not_get_existing_identity(client):
    client.list_users.return_value={'Users':[]}
    link.handler(event(),None);client.admin_link_provider_for_user.assert_not_called()


def test_ambiguous_matches_fail_closed(client):
    client.list_users.return_value={'Users':[native(),native(Username='other')]}
    with pytest.raises(ValueError):link.handler(event(),None)
    client.admin_link_provider_for_user.assert_not_called()


def test_infrastructure_runs_exact_tested_code():
    template=json.loads(Path('infra/aws/google-signin.json').read_text())
    assert template['Resources']['LinkFunction']['Properties']['Code']['ZipFile']==Path('infra/aws/cognito_google_link.py').read_text()
    mapping=template['Resources']['GoogleProvider']['Properties']['AttributeMapping']
    assert mapping['email_verified']=='email_verified'


def test_wrong_pool_and_identity_service_failures_fail_closed(client):
    wrong=event();wrong['userPoolId']='other-pool'
    with pytest.raises(ValueError):link.handler(wrong,None)
    client.admin_link_provider_for_user.assert_not_called()
    client.list_users.side_effect=RuntimeError('identity service unavailable')
    with pytest.raises(RuntimeError):link.handler(event(),None)
    client.admin_link_provider_for_user.assert_not_called()


@pytest.mark.parametrize('source',['PreSignUp_SignUp','PreSignUp_ExternalProvider'])
def test_firebase_cutover_closes_new_cognito_registrations_without_touching_existing_accounts(client,monkeypatch,source):
    monkeypatch.setenv('REGISTRATION_CLOSED','true')
    with pytest.raises(ValueError,match='science-olympiad.com'):link.handler(event(source=source),None)
    client.list_users.assert_not_called();client.admin_link_provider_for_user.assert_not_called()
