"""Firebase Admin credentials from the ECS task role, without a service-account key."""
import os
import boto3
from firebase_admin.credentials import Base
from google.auth import aws, exceptions


class EcsAwsCredentialsSupplier(aws.AwsSecurityCredentialsSupplier):
    def __init__(self):
        self._session = boto3.Session()

    def get_aws_region(self, context, request):
        return os.environ.get('AWS_REGION', 'us-east-1')

    def get_aws_security_credentials(self, context, request):
        credentials = self._session.get_credentials()
        if credentials is None:
            raise exceptions.RefreshError('An AWS task identity is required')
        frozen = credentials.get_frozen_credentials()
        return aws.AwsSecurityCredentials(frozen.access_key, frozen.secret_key, frozen.token)


class FirebaseAwsCredential(Base):
    def __init__(self, audience, service_account_email):
        self._credential = aws.Credentials(
            audience=audience,
            subject_token_type='urn:ietf:params:aws:token-type:aws4_request',
            aws_security_credentials_supplier=EcsAwsCredentialsSupplier(),
            service_account_impersonation_url=(
                'https://iamcredentials.googleapis.com/v1/projects/-/serviceAccounts/'
                + service_account_email + ':generateAccessToken'
            ),
            scopes=['https://www.googleapis.com/auth/cloud-platform'],
        )

    def get_credential(self):
        return self._credential
