"""Exercise SDK requests, immutable retries, failure isolation and private signing offline."""
from datetime import timedelta
import hashlib
import io
from urllib.parse import parse_qs, urlsplit

import boto3
from botocore.config import Config
from botocore.response import StreamingBody
from botocore.stub import Stubber
import pytest

from app.core.config import Settings
from app.services import artifacts, media_storage, s3_storage


@pytest.fixture
def s3(monkeypatch, tmp_path):
    settings = Settings(
        _env_file=None, environment="test", auth_provider="local",
        artifact_store_backend="s3", artifact_store_bucket="soplat-test",
        artifact_store_path=str(tmp_path), antivirus_command="", antivirus_required=False,
    )
    for module in (artifacts, media_storage, s3_storage):
        monkeypatch.setattr(module, "get_settings", lambda: settings)
    sdk = boto3.client(
        "s3", region_name="us-east-1", aws_access_key_id="testing",
        aws_secret_access_key="testing", aws_session_token="testing",
        config=Config(signature_version="s3v4"),
    )
    monkeypatch.setattr(s3_storage, "client", lambda: sdk)
    with Stubber(sdk) as stub:
        yield settings, sdk, stub
        stub.assert_no_pending_responses()
    sdk.close()


def upload_params(key, content, media_type, *, immutable=False):
    params = {
        "Bucket": "soplat-test", "Key": key, "Body": content,
        "ContentType": media_type, "ServerSideEncryption": "AES256",
        "Metadata": {"sha256": hashlib.sha256(content).hexdigest()},
    }
    if immutable:
        params["IfNoneMatch"] = "*"
    return params


def stored_body(content):
    raw = io.BytesIO(content)
    return raw, {"Body": StreamingBody(raw, len(content))}


def test_raw_artifact_roundtrip_retains_key_hash_and_closes_download(s3):
    _, _, stub = s3
    data = b"%PDF-1.4\nS3 diagnostic"
    sha = hashlib.sha256(data).hexdigest()
    key = f"{sha[:2]}/{sha}.pdf"
    stub.add_response("put_object", {}, upload_params(key, data, "application/pdf", immutable=True))
    raw, response = stored_body(data)
    stub.add_response("get_object", response, {"Bucket": "soplat-test", "Key": key})
    result = artifacts.store_raw_artifact(data, "application/pdf")
    assert result["storage_key"] == key and result["content_hash"] == sha
    assert result["byte_count"] == len(data)
    assert artifacts.read_raw_artifact(key) == data
    assert raw.closed


@pytest.mark.parametrize("existing", [b"same", b"different"])
def test_conditional_duplicate_preserves_original_and_rejects_corruption(s3, existing):
    _, _, stub = s3
    params = upload_params("content-addressed-key", b"same", "text/plain", immutable=True)
    stub.add_client_error("put_object", "PreconditionFailed", http_status_code=412, expected_params=params)
    raw, response = stored_body(existing)
    stub.add_response("get_object", response, {"Bucket": "soplat-test", "Key": "content-addressed-key"})
    if existing == b"same":
        s3_storage.write("content-addressed-key", b"same", "text/plain", immutable=True)
    else:
        with pytest.raises(s3_storage.S3StorageError, match="differs"):
            s3_storage.write("content-addressed-key", b"same", "text/plain", immutable=True)
    assert raw.closed


@pytest.mark.parametrize("code,status", [("AccessDenied", 403), ("ConditionalRequestConflict", 409)])
def test_upload_failure_cannot_report_success_or_fall_back_to_ephemeral_disk(s3, code, status):
    settings, _, stub = s3
    data = b"private artifact"
    sha = hashlib.sha256(data).hexdigest()
    key = f"{sha[:2]}/{sha}.bin"
    stub.add_client_error("put_object", code, http_status_code=status,
                          expected_params=upload_params(key, data, "application/octet-stream", immutable=True))
    with pytest.raises(artifacts.ArtifactError, match="S3 artifact upload failed"):
        artifacts.store_raw_artifact(data, "application/octet-stream")
    from pathlib import Path
    assert not list(Path(settings.artifact_store_path).rglob("*"))


def test_antivirus_rejection_happens_before_any_cloud_write(s3, monkeypatch):
    def reject(_):
        raise artifacts.ArtifactError("Antivirus rejected the artifact")
    monkeypatch.setattr(artifacts, "scan_artifact_bytes", reject)
    with pytest.raises(artifacts.ArtifactError, match="Antivirus rejected"):
        artifacts.store_raw_artifact(b"%PDF-1.4 test", "application/pdf")


def test_media_roundtrip_and_private_get_link(s3):
    _, _, stub = s3
    key = "figures/station 1.png"
    data = b"figure bytes"
    stub.add_response("put_object", {}, upload_params(key, data, "image/png"))
    raw, response = stored_body(data)
    stub.add_response("get_object", response, {"Bucket": "soplat-test", "Key": key})
    result = media_storage.upload_media(key, data, "image/png", ttl=timedelta(minutes=10))
    assert result.key == key
    url = urlsplit(result.url)
    assert url.scheme == "https" and "%20" in url.path
    assert parse_qs(url.query)["X-Amz-Expires"] == ["600"]
    assert "X-Amz-Signature" in parse_qs(url.query)
    assert media_storage.download_media(key) == data and raw.closed


def test_worker_upload_link_signs_put_and_the_content_type(s3, monkeypatch):
    _, sdk, _ = s3
    original = sdk.generate_presigned_url
    calls = []
    def capture(operation, **kwargs):
        calls.append((operation, kwargs))
        return original(operation, **kwargs)
    monkeypatch.setattr(sdk, "generate_presigned_url", capture)
    result = media_storage.signed_upload_url("video/output.mp4", ttl=timedelta(hours=1))
    operation, args = calls[0]
    assert operation == "put_object" and args["HttpMethod"] == "PUT"
    assert args["Params"]["ContentType"] == "video/mp4"
    query = parse_qs(urlsplit(result.url).query)
    assert query["X-Amz-Expires"] == ["3600"]
    assert "content-type" in query["X-Amz-SignedHeaders"][0]


def test_one_signing_failure_does_not_hide_the_other_exam_figures(s3, monkeypatch):
    _, sdk, _ = s3
    original = sdk.generate_presigned_url
    def sign(operation, **kwargs):
        if kwargs["Params"]["Key"] == "bad":
            raise RuntimeError("signing unavailable")
        return original(operation, **kwargs)
    monkeypatch.setattr(sdk, "generate_presigned_url", sign)
    links = media_storage.playback_urls(["good", "bad", "good"])
    assert set(links) == {"good"}


def test_read_permission_error_is_normalized(s3):
    _, _, stub = s3
    stub.add_client_error("get_object", "AccessDenied", http_status_code=403,
                          expected_params={"Bucket": "soplat-test", "Key": "unavailable"})
    with pytest.raises(media_storage.MediaStorageError, match="S3 media read failed"):
        media_storage.download_media("unavailable")


@pytest.mark.parametrize("seconds", [0, -1, 604801])
def test_signing_rejects_invalid_expiration(s3, seconds):
    with pytest.raises(s3_storage.S3StorageError, match="lifetime"):
        s3_storage.signed_url("key", timedelta(seconds=seconds))


def test_production_requires_a_bucket_for_s3():
    config = dict(
        _env_file=None, environment="production", auth_provider="firebase",
        firebase_project_id="test-project", firebase_web_api_key="test-public-key",
        email_delivery_provider="smtp", smtp_host="smtp.example.test",
        smtp_from_email="test@example.test", public_app_url="https://example.test",
        artifact_store_backend="s3", artifact_store_bucket="soplat-test",
    )
    assert Settings(**config).artifact_store_backend == "s3"
    config["artifact_store_bucket"] = ""
    with pytest.raises(ValueError, match="ARTIFACT_STORE_BUCKET"):
        Settings(**config)
