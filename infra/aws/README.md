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

For a recovery of previous student history, recover the original PostgreSQL database and stored objects. Provision an
isolated PostgreSQL restore, compare identifiers and immutable submissions,
and test encrypted backup/restore. Recover Firebase configuration and runtime
credentials, then verify identity/revocation checks from AWS. Do not replace
existing identities or clear student history to make the service start.

The application supports S3 for both immutable uploads and private media URLs.
Use `ARTIFACT_STORE_BACKEND=s3`, set `ARTIFACT_STORE_BUCKET` to the stack's
`ArtifactBucket` output and attach `RuntimeRoleArn` as the ECS task role. This
role can read/write this artifact bucket; it has no access to backups or object
deletion. The SDK uses automatically refreshed task credentials. Local operator
checks can use `aws login` with the SDK's CRT support; static keys are not needed.
Links are signed per request. Immutable raw uploads use a conditional write and
verify existing bytes on a duplicate; permission errors and conflicting writes
fail without falling back to ephemeral storage.

The S3 implementation must be included in a newly verified image before these
settings are enabled. Copy the original objects with their exact keys and verify
their hashes before cutover. An empty S3 bucket does not restore existing files.

After renewing operator access, verify storage with disposable diagnostic objects:

```sh
python -m scripts.verify_s3_recovery --bucket <artifact-bucket> \
  --expected-account <account-id>
SOPLAT_PROD_WRITE=1 python -m scripts.verify_s3_recovery \
  --bucket <artifact-bucket> --expected-account <account-id> \
  --apply --report output/s3-live-verification.json
```

The first command is a dry run. The live check verifies account/bucket ownership,
private GET/PUT links and duplicate protection, then removes its diagnostic object
versions. It does not read or modify students' objects. Keep reports local.

Run the web container and deadline worker from the same verified image. Avoid
both clouds finalizing the same attempts during cutover. Verify existing-user
login, courses and figures, save/resume, exact deadlines, submission, grading
retry, and staff authorization on a separate HTTPS endpoint. Change the public
domain only after that evidence exists. DNS rollback must preserve any new
submissions and cannot blindly return to an obsolete database.

## Temporary HTTPS entry point

`entrypoint.yaml` creates a CloudFront distribution whose viewer-request function
returns a temporary-unavailable page with HTTP 503 and `Cache-Control: no-store`.
It does not run the application or read the private artifact bucket. An optional
issued ACM certificate in us-east-1 enables the apex and www aliases. Certificate
validation CNAMEs must be DNS-only in Cloudflare and retained for renewal.

Deploy this separately from the student service:

```sh
aws cloudformation deploy --region us-east-1 \
  --stack-name soplat-web-entrypoint --template-file infra/aws/entrypoint.yaml \
  --parameter-overrides ArtifactBucket=<private-artifact-bucket> \
  DisabledCachePolicy=4135ea2d-6df8-44a3-9df3-4b5a84be39ad \
  CertificateArn=<issued-us-east-1-certificate-arn>
```

Verify the returned PreviewURL in a browser and check HTTP 503, no-store, and the
temporary status header. Test apex/www TLS against that distribution with curl
`--connect-to` before changing their DNS. Preparing aliases does not move traffic.
Changing the primary domain to this page requires the owner's maintenance choice;
it must never be described as a restored student platform. A fresh database launch
also requires an explicit decision about unavailable previous student history.

Before any fresh-instance cutover, retain both apex/www record types, targets,
TTL and proxy settings in the pre-cutover manifest. The original origin is
unavailable: after fresh student work exists, use the maintenance rollback below,
not a DNS return to the old origin. For TLS-only preparation, roll back with
the same deployment command and `CertificateArn=''`; retain validation CNAMEs.
Do not delete buckets, images, recovery snapshots or submissions for rollback.

## Owner-authorized fresh launch

On 2026-12-17 the owner explicitly selected a fresh instance with saved courses
and exams and unavailable previous student history. `fresh-foundation.json`
creates private encrypted PostgreSQL with managed credentials, seven-day backups
and deletion protection, plus a Cognito email identity pool. `fresh-runtime.json`
starts with zero web, deadline and job tasks until the candidate is verified.
It requires an immutable image digest. Runtime secrets remain in Secrets Manager;
none are stored in these templates. Initial administrator emails are a private
deployment setting and grant roles only to verified managed identities.

`scripts/bootstrap_fresh_aws.py --apply` additionally requires
`SOPLAT_PROD_WRITE=1`. Run it as a one-off task under the bootstrap role, with the
master-secret ARN, content-seed object key and exact SHA-256. It creates the
restricted application database owner, runs migrations and imports a content-only
SQLite seed. It refuses a seed with users or student work and a nonempty target.
Its transaction and seed marker make retries safe. Never run `scripts.seed` here:
that development script creates demonstration users with known passwords.

The saved core-course plans and exam specs must pass their existing exact-input
review gates before being included. Exam drafts remain unpublished in the seed.
Publish and verify one exam at a time against the live preview, including figure
bytes, scoring, topics, startability and a real browser. Never copy old account
rows or confuse the older local recovery snapshot with current production data.

The app uses Cognito authorization code flow with S256 PKCE and callback state.
Backend requests verify the configured issuer, signing key, token purpose,
client and expiry, then check live account/token status. Guardian approval remains
mandatory for students who report an age under 13. SES must have verified domain
DKIM, production access and bounce/complaint suppression before student emails.

After web readiness and role/login checks, start both aligned workers and verify
browser-independent expiry, pending-grading retries and email delivery. Enable the
HTTPS application origin through `entrypoint.yaml` using `OriginDomain` and
`OriginSecretArn`. The ALB accepts only CloudFront network traffic and the private
header, and uses HTTPS with certificate verification. The edge origin helper
sets the origin Host/SNI to the application's certificate name so the preview
also uses valid origin TLS. Viewer authentication headers, query strings and
cookies are forwarded with caching disabled.

Traffic rollback is maintenance mode: deploy `OriginDomain='' OriginSecretArn=''`
to the entry-point stack, retaining `CertificateArn` and the private database.
Stop web/worker tasks with `DesiredCount=0` only after checking active work. Do not
restore old seed files over newly submitted student work or revert DNS to an
unavailable database. Database/application rollback retains the additive Cognito
column; its downgrade refuses to remove any existing identity binding.

## Live fresh-instance launch, 2026-12-17

The apex and www DNS now point to `d3kji28jvjdz65.cloudfront.net` with Cloudflare
proxying disabled. The canonical URL is `https://science-olympiad.com/`; www
redirects with HTTP 308 and preserves query parameters. ACM validation and SES
DKIM records must remain in DNS. SES granted production access under case
179757447200699; a worker-delivered email to the AWS simulator completed.

The content-only reconstruction offers 11 courses, 173 lessons and
27 individually verified public exams. Previous student history is unavailable.
Courses retain their `unreviewed_practice` label: automated checks do not confer
human scientific or editorial approval.
Users create a new verified email account; the configured administrator emails
receive their roles only after verified identity bootstrap. The launch notice
explains the fresh start on both the sign-in screen and the application.

Returning visitors can retain old browser state. The frontend binds cached login
state and new offline answers to the Cognito client ID. Unbound legacy login
state is discarded on initialization; legacy offline answers are preserved and
cannot attach to reused fresh-database attempt IDs. Logout revokes the refresh
token and exits the managed hosted-login session as well as clearing local auth.

For a static-only repair, `Dockerfile.static-update` may inherit a previously
verified image pinned by digest. Before building, fetch its source commit and
require an empty diff for all application files except the two copied static
files; verify the base image's source label too. Keep these checks in the saved
CodeBuild override, pin the new full source commit, and archive the matching
source. This is not a route for backend or dependency changes. Deploy the same
resulting immutable digest to web, deadline and jobs services and verify all
three stabilize. A full build remains required for backend/dependency changes.

Launch evidence, exact image digests, individual publication reports and browser
checks are private in `output/incidents/2026-12-17/`. The temporary operator tunnel
is for scoped, audited recovery writes only; remove its stack after verification.
Retire private QA exams and disable disposable identities while retaining their
test submissions. Never delete student work to clean up a launch.

## Foundation rollback procedure

Stop builds and deployment activity and leave the retained image/buckets untouched.
Deleting the stack removes the empty cluster, build project and IAM roles, bucket
policies and log resource association; the buckets, images and logs are retained. Prefer leaving
the stack in place during recovery so its HTTPS-only bucket policies remain
managed. Do not delete stored recovery data as a rollback step.

## Google sign-in on the AWS instance

The original authentication project is `scieneolympiad`, separate from the
suspended hosting project. Its existing Google OAuth web client and external
production audience are retained. The added callback is
`https://fieldstone-study-968053968165.auth.us-east-1.amazoncognito.com/oauth2/idpresponse`;
the original Firebase callback remains registered. Only `openid email profile`
are requested from Google. The existing credential is stored privately in AWS
Secrets Manager; never print provider details returned by Cognito, which include
that secret.

`google-signin.json` adds the provider and a pool-scoped linking function.
`GoogleSigninEnabled=true` and `GooglePreSignupArn=<function-arn>` on the fresh
foundation stack enable it on the existing pool/client. The matching runtime
parameter exposes the button only after the provider is ready. The button adds
`identity_provider=Google` to the existing S256 PKCE/state flow, bypassing the
managed password screen. Email sign-in remains available.

For an existing account, the first Google login may link only a Google-verified
`@gmail.com` address to one enabled, confirmed, email-verified native Cognito
identity with the exact same address. It retains the original Cognito subject
and application user, role and work. Do not extend automatic linking to arbitrary
Google-account email domains. Disabled/unverified/ambiguous matches fail closed;
other domains require an explicit separately authenticated account-link process.
The application bootstrap's duplicate-email protection remains in place.
CloudTrail retains Cognito linking API activity. The inline Lambda source in the
stack must exactly match the separately tested `cognito_google_link.py`.

Rollback: deploy the last verified runtime image with `GoogleSigninEnabled=false`
to hide the Google button. Then deploy the foundation with
`GoogleSigninEnabled=false GooglePreSignupArn=''` to disable federation and the
trigger, preserving email sign-in. Retain the provider secret, user pool, database
and all linked identities/submissions; never unlink or delete users as rollback.
Remove only the added Google callback if reverting its configuration. The
previous image and configuration, feature-off behavior and exact changes are
recorded under `output/incidents/2026-12-18/`.

## Owner-selected Firebase restoration, 2026-12-18

The owner selected Firebase Google sign-in with AWS hosting and student data.
This supersedes Cognito as the primary sign-in UI. Reuse the original
`scieneolympiad` Firebase app and its existing authorized production domains.
No Cloud Run service or old student database is involved. The Firebase Google
button stays on the application and uses the Firebase SDK popup/redirect flow.

Firebase Admin runs keylessly on ECS through the `fieldstone-aws` workload
identity pool and `ecs-runtime` AWS provider in the authentication project.
Only the recovery runtime role may impersonate
`fieldstone-aws-auth@scieneolympiad.iam.gserviceaccount.com`; that account has
`roles/firebaseauth.viewer`. The boto3-backed credential supplier handles ECS
credentials and refreshes rather than storing a Google service-account key.
Firebase signature, project, expiry, revocation and disabled-user checks remain
on. The Firebase web API key is public configuration, stored with the runtime
settings, and is never a substitute for these identity checks.

Before cutover, reconcile the verified Cognito email identities with Firebase.
A missing Firebase identity can be provisioned by the operator after checking
Cognito confirmation and verified email; application users are never recreated.
`scripts/migrate_aws_firebase_identities.py --report-key <private-S3-key>` is a
read-only plan. It checks both source and destination identity verification,
rejects disabled/ambiguous/differently bound identities, and defaults to no
application writes. `--apply` also requires `SOPLAT_PROD_WRITE=1`; it fills only
`users.firebase_uid` and audit logs. IDs, Cognito bindings, roles, progress,
submissions and attempts remain in place. Reports belong in the private artifact
bucket under `recovery/firebase-auth-migration/`. Grant its role `ListUsers` on
the one Cognito pool temporarily and remove that policy after verification.

Validate WIF from an ECS one-off task running the candidate image with
`scripts.verify_firebase_aws_identity`. Then run the mapping plan, inspect it,
and apply it. Stage the new image with primary `AuthProvider=cognito` and a
bounded `CognitoFallbackUntil` timestamp while both verified identity paths are
available. Once all three services stabilize, switch `AuthProvider=firebase`
using the same image and deadline. This avoids mixed deployments rejecting the
other provider's valid tokens. New sign-ins use Firebase, and established Cognito
sessions can finish work through the deadline. Expired old-provider requests
receive a refresh instruction without the client's destructive 401 path.
Bootstrap uses the same strict verifier selection during the transition.

The stable `AUTH_DATASET_ID` retains the fresh AWS offline-answer namespace
(originally named after the Cognito client ID). Switching providers clears only
incompatible cached credentials, preserves current offline answers, and never
loads old pre-AWS answers into reused IDs. Verified Firebase administrator emails
retain the private deployment allowlist; guardian approval and seven-day expiry
also apply to Firebase sign-ups. Cognito passwords cannot be exported to Firebase;
users who created an AWS-only password use Google or Firebase password reset.

Rollback by retaining this compatible image and setting `AuthProvider=cognito`
with the still-active transition deadline. Keep both identity columns, Firebase
users and every application row. Never undo successful mappings by deleting
accounts or submissions. Source identity service outages fail closed. Retain the
previous Cognito image as a secondary operational fallback; older images do not
accept Firebase sessions during a mixed rollout, so do not blindly change traffic
between incompatible authentication images.

After the Firebase-primary deployment and the final identity check, set
`RegistrationClosed=true` on the `soplat-google-signin` stack. Its pre-signup
trigger then directs new Cognito registrations to the main Firebase login.
Existing Cognito sessions and refresh are unaffected. This prevents old bookmarked
signup pages from creating app users under the retired provider after mapping.
Keep the trigger attached during the transition. For rollback, reopen registration
with `RegistrationClosed=false` before restoring Cognito-primary sign-in.

The Firebase cutover completed on 2026-12-18. Web, deadline and jobs services
stabilized on the same Firebase-compatible image built from commit `3e3a360`.
All three existing active application users retained their IDs and Cognito links
and received verified Firebase links. The post-cutover read-only check found no
unmapped Cognito accounts; saved progress, responses and immutable submissions
remain in the AWS database. The three disposable application QA accounts are
inactive, and the temporary Cognito migration-read policy was removed.

Production Firebase token verification and disabled-account rejection passed
against the live API. The browser Google button opened the original Firebase
Google account chooser. The owner then completed Google sign-in, created the
previously absent owner profile on the fresh instance, and reached the staff
workspace with the configured administrator role. Reload retained that session.
The retired Cognito registration trigger is closed and its live denial was
verified without creating an account. Existing Cognito sessions remain accepted
only until `2026-12-20T01:04:46Z` (UTC). The application and both workers retain
11 courses, 173 lessons and 27 public exams with strict timers; the additional QA
exam stays unpublished. Private deployment and identity evidence is recorded in
`output/incidents/2026-12-18/` and the private artifact bucket.
