from functools import lru_cache
from datetime import datetime
from pydantic import AliasChoices, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Science Olympiad Learning Platform"
    environment: str = "development"
    database_url: str = "sqlite:///./science_olympiad.db"
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 120
    auth_provider: str = "local"
    firebase_project_id: str | None = None
    firebase_web_api_key: str | None = None
    firebase_check_revoked: bool = True
    firebase_aws_audience: str | None = None
    firebase_service_account_email: str | None = None
    auth_dataset_id: str | None = None
    cognito_fallback_until: str = ""
    cognito_region: str = "us-east-1"
    cognito_user_pool_id: str | None = None
    cognito_client_id: str | None = None
    cognito_domain: str | None = None
    cognito_google_enabled: bool = False
    recovery_notice: str | None = None
    bootstrap_admin_emails: str = ""
    allowed_crawl_domains: str = "nasa.gov,noaa.gov,usgs.gov,nih.gov,cdc.gov,epa.gov,nist.gov"
    crawl_max_bytes: int = 5_000_000
    artifact_store_path: str = "./data/artifacts"
    artifact_store_backend: str = "local"
    artifact_store_bucket: str | None = None
    antivirus_command: str | None = None
    antivirus_required: bool = False
    openai_compatible_base_url: str | None = None
    openai_api_key: str | None = None
    openai_model: str = "gpt-4.1-mini"
    openai_embedding_model: str | None = None  # set to enable semantic similarity checks
    # Phase V — generated video lessons.
    # Accept either DEEPGRAM_API_KEY or the shorter DEEPGRAM that deployments already use.
    deepgram_api_key: str | None = Field(
        default=None, validation_alias=AliasChoices("DEEPGRAM_API_KEY", "DEEPGRAM")
    )
    deepgram_tts_model: str = "aura-2-thalia-en"
    video_render_worker_url: str | None = None   # dreamvibe Remotion worker (Cloud Run)
    # Neither user ADC nor Cloud Run metadata credentials can sign URLs locally; signing is
    # done by impersonating this service account through the IAM API.
    gcs_signing_service_account: str | None = None
    video_render_timeout_seconds: float = 960.0
    rate_limit_requests: int = 120
    rate_limit_window_seconds: int = 60
    redis_url: str | None = None
    worker_poll_seconds: float = 2.0
    crawl_scheduler_minutes: int = 15
    email_delivery_provider: str = "disabled"
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from_email: str | None = None
    ses_from_email: str | None = None
    public_app_url: str = "http://localhost:8000"
    tutor_daily_messages: int = 50
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def crawl_allowlist(self) -> set[str]:
        return {d.strip().lower() for d in self.allowed_crawl_domains.split(",") if d.strip()}

    @model_validator(mode="after")
    def validate_production_secrets(self):
        if self.auth_provider not in {"local", "firebase", "cognito"}:
            raise ValueError("AUTH_PROVIDER must be local, firebase or cognito")
        if bool(self.firebase_aws_audience) != bool(self.firebase_service_account_email):
            raise ValueError("Firebase AWS audience and service account must be configured together")
        if self.cognito_fallback_until:
            deadline = datetime.fromisoformat(self.cognito_fallback_until.replace('Z', '+00:00'))
            if deadline.tzinfo is None or not all((self.cognito_region, self.cognito_user_pool_id, self.cognito_client_id)):
                raise ValueError("Cognito transition requires a timezone-aware deadline and configured pool/client")
        if self.environment.lower() == "production" and self.auth_provider not in {"firebase", "cognito"}:
            raise ValueError("Managed Firebase or Cognito authentication is required in production")
        if self.auth_provider == "cognito" and not all((self.cognito_user_pool_id, self.cognito_client_id, self.cognito_domain)):
            raise ValueError("Cognito pool, client and domain are required")
        if self.auth_provider == "cognito" and not self.cognito_domain.startswith("https://"):
            raise ValueError("Cognito domain must use HTTPS")
        if self.environment.lower() == "production" and not self.artifact_store_path:
            raise ValueError("ARTIFACT_STORE_PATH is required in production")
        if self.artifact_store_backend not in {"local", "gcs", "s3"}:
            raise ValueError("ARTIFACT_STORE_BACKEND must be local, gcs or s3")
        if self.environment.lower() == "production" and self.artifact_store_backend in {"gcs", "s3"} and not self.artifact_store_bucket:
            raise ValueError("ARTIFACT_STORE_BUCKET is required when using cloud artifacts")
        if self.auth_provider == "firebase" and not self.firebase_project_id:
            raise ValueError("FIREBASE_PROJECT_ID is required when Firebase authentication is enabled")
        if self.auth_provider == "firebase" and not self.firebase_web_api_key:
            raise ValueError("FIREBASE_WEB_API_KEY is required when Firebase authentication is enabled")
        if self.environment.lower() == "production" and self.auth_provider == "local" and self.jwt_secret == "change-me-in-production":
            raise ValueError("JWT_SECRET must be explicitly configured in production")
        if self.environment.lower() == "production" and self.auth_provider == "local" and len(self.jwt_secret) < 32:
            raise ValueError("JWT_SECRET must contain at least 32 characters in production")
        if self.email_delivery_provider not in {"disabled", "smtp", "ses"}:
            raise ValueError("EMAIL_DELIVERY_PROVIDER must be disabled, smtp or ses")
        if self.environment.lower() == "production" and self.email_delivery_provider not in {"smtp", "ses"}:
            raise ValueError("SMTP or SES email delivery is required in production")
        if self.email_delivery_provider == "ses" and not self.ses_from_email:
            raise ValueError("SES_FROM_EMAIL is required for SES delivery")
        if self.email_delivery_provider == "smtp" and not all((self.smtp_host, self.smtp_from_email)):
            raise ValueError("SMTP_HOST and SMTP_FROM_EMAIL are required for SMTP delivery")
        if self.smtp_username and not self.smtp_password:
            raise ValueError("SMTP_PASSWORD is required when SMTP_USERNAME is configured")
        if self.environment.lower() == "production" and not self.public_app_url.startswith("https://"):
            raise ValueError("PUBLIC_APP_URL must use HTTPS in production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
