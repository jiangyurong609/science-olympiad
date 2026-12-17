# AWS recovery

The owner authorized an AWS move after the Google hosting project reported
`GCP_SUSPENDED`. `foundation.yaml` creates an immutable-tag ECR image repository,
an ECS cluster, a log group and two private, encrypted, versioned S3 buckets.
It does not create a replacement student database, start a public service or
change DNS. Repository and bucket resources are retained on stack deletion.

Use the existing AWS account only after checking `aws sts get-caller-identity`.
The initial recovery region is `us-east-1`. Validate before applying:

```sh
aws cloudformation validate-template --region us-east-1 \
  --template-body file://infra/aws/foundation.yaml
aws cloudformation deploy --region us-east-1 \
  --stack-name soplat-recovery \
  --template-file infra/aws/foundation.yaml \
  --capabilities CAPABILITY_IAM \
  --tags Application=science-olympiad Purpose=recovery
```

Run the release checks in `CLAUDE.md` before building/uploading a candidate.
Build the production `Dockerfile` for `linux/amd64`; the image startup runs
migrations, so do not start it against the source database merely to test it.
Upload only to the stack's ECR repository, with a unique candidate tag; obtain
registry login through `aws ecr get-login-password` piped directly to Docker.
Never put application secrets in image layers, build arguments or this file.

The optional AWS-side build avoids transferring large layers from a developer
machine. Its role can push only to this repository, archive source only under
the backup bucket's `source/` prefix and write build logs. It receives no student
database or application secrets. Always pin the manually started build to a
reviewed full Git commit using `--source-version`; automatic source triggers
are not configured. The build uploads an `aws-native-<commit>` image and the
matching source archive; it does not start the student service.

## Full-service release remains gated

Recover the original PostgreSQL database and stored objects. Provision an
isolated PostgreSQL restore, compare identifiers and immutable submissions,
and test encrypted backup/restore. Recover Firebase configuration and runtime
credentials, then verify identity/revocation checks from AWS. Do not replace
existing identities or clear student history to make the service start.

The current artifact implementation supports local storage and GCS. The
media-signing implementation requires GCS. Full AWS operation needs a tested
S3 implementation for both paths or confirmed continued GCS access. An empty
S3 bucket does not satisfy that requirement.

Run the web container and deadline worker from the same verified image. Avoid
both clouds finalizing the same attempts during cutover. Verify existing-user
login, courses and figures, save/resume, exact deadlines, submission, grading
retry, and staff authorization on a separate HTTPS endpoint. Change the public
domain only after that evidence exists. DNS rollback must preserve any new
submissions and cannot blindly return to an obsolete database.

## Foundation rollback

Stop builds and deployment activity and leave the retained image/buckets untouched.
Deleting the stack removes the empty cluster, build project and role, bucket
policies and log resource association; the buckets, images and logs are retained. Prefer leaving
the stack in place during recovery so its HTTPS-only bucket policies remain
managed. Do not delete stored recovery data as a rollback step.
