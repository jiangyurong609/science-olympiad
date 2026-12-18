"""Verify private S3 reads, conditional writes and signed GET/PUT using disposable objects.

Dry-run by default. --apply requires SOPLAT_PROD_WRITE=1. Only unique diagnostic
keys are written, and their versions are removed afterwards. No student data is read.
"""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
from types import SimpleNamespace
import urllib.request
import uuid

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

from app.services import s3_storage


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bucket", required=True)
    parser.add_argument("--expected-account", required=True)
    parser.add_argument("--region", default="us-east-1")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    report = {"bucket": args.bucket, "account": args.expected_account,
              "region": args.region, "applied": args.apply, "verified": False}
    if not args.apply:
        print(json.dumps(report))
        return
    if os.getenv("SOPLAT_PROD_WRITE") != "1":
        raise SystemExit("Live verification requires SOPLAT_PROD_WRITE=1")
    session = boto3.Session(region_name=args.region)
    if session.client("sts").get_caller_identity()["Account"] != args.expected_account:
        raise SystemExit("AWS account differs from the expected deployment account")
    sdk = session.client("s3", config=Config(signature_version="s3v4",
                         connect_timeout=5, read_timeout=30))
    sdk.head_bucket(Bucket=args.bucket, ExpectedBucketOwner=args.expected_account)
    if sdk.get_bucket_versioning(Bucket=args.bucket)["Status"] != "Enabled":
        raise SystemExit("Diagnostic verification requires versioned storage")
    settings = SimpleNamespace(artifact_store_backend="s3", artifact_store_bucket=args.bucket)
    s3_storage.get_settings = lambda: settings
    s3_storage.client = lambda: sdk
    prefix = f"recovery-checks/{uuid.uuid4().hex}/"
    expected = {prefix + "read.txt": b"Private storage diagnostic; no student data.",
                prefix + "upload.txt": b"Private signed upload diagnostic."}
    report.update(prefix=prefix, checked_at=datetime.now(timezone.utc).isoformat())
    cleanup_errors = []
    try:
        key, data = next(iter(expected.items()))
        s3_storage.write(key, data, "text/plain", immutable=True)
        before = sdk.head_object(Bucket=args.bucket, Key=key)["VersionId"]
        s3_storage.write(key, data, "text/plain", immutable=True)
        assert sdk.head_object(Bucket=args.bucket, Key=key)["VersionId"] == before
        assert s3_storage.read(key) == data
        with urllib.request.urlopen(s3_storage.signed_url(key, timedelta(minutes=5)), timeout=30) as response:
            assert response.read() == data
        key = prefix + "upload.txt"
        request = urllib.request.Request(
            s3_storage.signed_url(key, timedelta(minutes=5), content_type="text/plain"),
            data=expected[key], headers={"Content-Type": "text/plain"}, method="PUT",
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            assert response.status == 200
        assert s3_storage.read(key) == expected[key]
        report["verified"] = True
    except Exception as error:
        # Do not print signed URLs or credential-bearing request details.
        report["error_type"] = type(error).__name__
    finally:
        for key, data in expected.items():
            try:
                head = sdk.head_object(Bucket=args.bucket, Key=key)
                if hashlib.sha256(s3_storage.read(key)).digest() != hashlib.sha256(data).digest():
                    raise RuntimeError("Diagnostic bytes differ; refusing cleanup")
                sdk.delete_object(Bucket=args.bucket, Key=key, VersionId=head["VersionId"],
                                  ExpectedBucketOwner=args.expected_account)
            except ClientError as error:
                if error.response.get("Error", {}).get("Code") not in {"404", "NoSuchKey"}:
                    cleanup_errors.append(type(error).__name__)
            except Exception as error:
                cleanup_errors.append(type(error).__name__)
        sdk.close()
    report["cleanup_succeeded"] = not cleanup_errors
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2))
    print(json.dumps(report))
    if not report["verified"] or cleanup_errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
