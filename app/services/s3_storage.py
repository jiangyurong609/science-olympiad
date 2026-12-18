"""Private S3 objects using the SDK credential chain (task roles in AWS)."""
from datetime import timedelta
from functools import lru_cache
import hashlib

from botocore.exceptions import ClientError

from app.core.config import get_settings


class S3StorageError(RuntimeError):
    pass


@lru_cache(maxsize=1)
def client():
    import boto3
    from botocore.config import Config

    return boto3.client("s3", config=Config(
        signature_version="s3v4", connect_timeout=5, read_timeout=30,
        retries={"mode": "standard", "max_attempts": 3},
    ))


def _bucket():
    settings = get_settings()
    if settings.artifact_store_backend != "s3" or not settings.artifact_store_bucket:
        raise S3StorageError("S3 storage requires an explicitly configured bucket")
    return settings.artifact_store_bucket


def read(key: str) -> bytes:
    try:
        body = client().get_object(Bucket=_bucket(), Key=key)["Body"]
        try:
            return body.read()
        finally:
            body.close()
    except Exception as error:
        raise S3StorageError("S3 object read failed") from error


def write(key: str, content: bytes, content_type: str, *, immutable: bool = False):
    params = {
        "Bucket": _bucket(), "Key": key, "Body": content,
        "ContentType": content_type or "application/octet-stream",
        "ServerSideEncryption": "AES256",
        "Metadata": {"sha256": hashlib.sha256(content).hexdigest()},
    }
    if immutable:
        params["IfNoneMatch"] = "*"
    try:
        client().put_object(**params)
    except ClientError as error:
        if immutable and error.response.get("Error", {}).get("Code") == "PreconditionFailed":
            if read(key) == content:
                return
            raise S3StorageError("Stored immutable artifact differs from the requested content") from error
        raise S3StorageError("S3 object upload failed") from error
    except Exception as error:
        raise S3StorageError("S3 object upload failed") from error


def signed_url(key: str, ttl: timedelta, *, content_type: str | None = None) -> str:
    seconds = int(ttl.total_seconds())
    if not 1 <= seconds <= 604800:
        raise S3StorageError("S3 signed URL lifetime must be between 1 second and 7 days")
    params = {"Bucket": _bucket(), "Key": key}
    method, operation = "GET", "get_object"
    if content_type is not None:
        params["ContentType"] = content_type
        method, operation = "PUT", "put_object"
    try:
        return client().generate_presigned_url(
            operation, Params=params, ExpiresIn=seconds, HttpMethod=method,
        )
    except Exception as error:
        raise S3StorageError("S3 URL signing failed") from error
