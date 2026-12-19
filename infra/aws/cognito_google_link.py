"""Preserve an existing verified Gmail login when Google first federates to Cognito.

Only Google is authoritative for Gmail addresses. Third-party Google-account
emails are deliberately not linked based on their email_verified flag alone.
Cognito authenticates the upstream Google subject before invoking this trigger.
"""
import os
import re
import boto3


def handler(event, context):
    pool = os.environ['USER_POOL_ID']
    if event.get('userPoolId') != pool:
        raise ValueError('Unexpected identity pool')
    if (os.environ.get('REGISTRATION_CLOSED') == 'true'
            and event.get('triggerSource') in {'PreSignUp_SignUp', 'PreSignUp_ExternalProvider'}):
        raise ValueError('New sign-ins use Google at https://science-olympiad.com/. Return there to continue.')
    if event.get('triggerSource') != 'PreSignUp_ExternalProvider':
        return event
    username = event.get('userName', '')
    if not re.fullmatch(r'(?i:Google)_[0-9]+', username):
        return event
    attrs = event.get('request', {}).get('userAttributes', {})
    email = attrs.get('email', '').strip().lower()
    if attrs.get('email_verified') not in ('true', True):
        return event
    if not re.fullmatch(r'[a-z0-9.!#$%&\x27*+/=?^_`{|}~-]+@gmail\.com', email):
        return event
    client = boto3.client('cognito-idp')
    result = client.list_users(UserPoolId=pool, Filter=f'email = "{email}"', Limit=60)
    matches = [u for u in result.get('Users', [])
               if {a['Name']: a['Value'] for a in u.get('Attributes', [])}.get('email', '').lower() == email]
    if result.get('PaginationToken') or len(matches) > 1:
        raise ValueError('Multiple accounts need an administrator to link them')
    if not matches:
        return event
    target = matches[0]
    target_attrs = {a['Name']: a['Value'] for a in target.get('Attributes', [])}
    if (not target.get('Enabled') or target.get('UserStatus') != 'CONFIRMED'
            or target_attrs.get('email_verified') != 'true'
            or target['Username'].lower().startswith('google_')):
        raise ValueError('Use your existing email login or ask an administrator for help')
    client.admin_link_provider_for_user(
        UserPoolId=pool,
        DestinationUser={'ProviderName': 'Cognito', 'ProviderAttributeValue': target['Username']},
        SourceUser={'ProviderName': 'Google', 'ProviderAttributeName': 'Cognito_Subject',
                    'ProviderAttributeValue': username.split('_', 1)[1]},
    )
    return event
