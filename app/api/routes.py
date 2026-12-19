from collections import defaultdict
from datetime import datetime, timedelta, timezone
import hashlib
import json
import logging
import math
import secrets
from urllib.parse import urlparse
from typing import Literal
from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Query, UploadFile
from jose import JWTError, jwt
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, load_only
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from app.models.entities import (
    AccommodationChange, AccommodationProfile, Assignment, Attempt, AttemptStatus, AuditLog,
    AssessmentBlueprint, Concept, ContentChallenge, ContentChallengeEvent, ContentGap, Course,
    CourseSourceCoverage, CourseUnit, CourseVersion, ContentRelease, Event, Exam, ExamItem, GuardianConsent, ParentMaterialShare, ParentStudentLink,
    GenerationRun, Lesson, LessonProgress, LessonSkill, LessonVersion, MasteryState, PracticeSession,
    PracticeSet, PracticeSetVersion, Question, QuestionCalibration, QuestionReview, RemediationCase,
    Response, ResponseRevision, ReviewDecision, RightsStatus,
    EventSourceMap, EventTaxonScope, ExtractionAsset, IngestionRun, RawArtifact, ScientificClaim, Skill, Source,
    SourcePassage, SourceSnapshot, SpecimenAsset, StudentContentFeedback, Taxon,
    StudentAssignment, Team, TeamMembership, TransferAttempt, TutorMessage, TutorSession, UploadChunk, UploadSubmission, User, UserNotification,
)
from app.schemas.api import (
    AccommodationUpdateRequest, AdminUserUpdate, AnswerKeyUpdate, ClaimCreateRequest, ClaimExtractionRequest,
    ContentChallengeCreateRequest, ContentChallengeResolveRequest, ContentChallengeTriageRequest,
    ExamCreateRequest,
    FirebaseBootstrapRequest,
    GuardianConsentRequest, LoginRequest,
    LessonCheckpointRequest, LessonProgressRequest, LessonReviewRequest, MockExamRequest, PracticeAnswerRequest,
    VideoQaRequest,
    PracticeStartRequest, QuestionCalibrationRequest, QuestionGenerateRequest, QuestionReviewRequest, ReflectionRequest, RegisterRequest,
    ResponseSaveRequest,
    SourceCreate, StudentContentFeedbackRequest, TeamCreateRequest, TeamMemberRequest, TransferAnswerRequest,
    TutorMessageRequest, TutorSessionCreateRequest,
)
from app.services import lesson_blocks
from app.services.crawler import CrawlError, crawl_source
from app.services.generation import generate_questions
from app.services.claim_extraction import extract_claims
from app.services.scoring import finalize_attempt, score_response, is_gradeable, _question_from_snapshot
from app.services.season_status import ARCHIVED_SEASON_STATUSES, HIDDEN_SEASON_STATUSES
from app.services.answer_grading import grade_attempt_overrides, grade_single
from app.services.model_provider import ModelProviderError
from app.services.mock_exam import assemble_mock_exam, event_question_pool
from app.services.blueprint import blueprint_for
from app.services.remediation import build_delayed_review, build_transfer_question, grade_delayed_review, grade_transfer
from app.services.firebase_identity import FirebaseIdentityError, verify_firebase_id_token
from app.services.cognito_identity import CognitoIdentityError, verify_cognito_access_token
from app.services.validation import build_similarity_report
from app.services.source_coverage import event_source_coverage
from app.services.lesson_media import compose_multimedia_blocks
from app.services.calibration import calculate_item_calibration
from app.services.content_corrections import apply_score_correction
from app.services.notifications import create_notification
from app.services.daily_plan import build_daily_plan
from app.services.targeted_assignments import for_student as targeted_for_student, attempt_presentation
from app.services.tutor import TutorAccessError, create_tutor_session, respond_to_tutor
from app.services.course_quality import (
    audit_course, blocks_citing_an_unavailable_source, blocks_referencing_absent_media,
    checkpoints_the_solver_disputed,
)
from app.services.content_release import (
    ReleaseError, build_manifest, publish_release, release_drift, rollback_release,
)
from app.services.artifacts import ArtifactError, read_raw_artifact, store_raw_artifact
from app.services.jobs import enqueue_job, run_next_job
from app.services.video_transcripts import youtube_video_id
from app.services import student_visibility as sv

router = APIRouter(prefix="/api")
_log = logging.getLogger("soplat.api")

# Answer keys / answer sheets are ingested for exam grading, never exposed as
# browsable study materials (a student could otherwise just read the key).
WITHHELD_MATERIAL_PURPOSES = {"answer_key", "answer_sheet"}


def _public_material_url(url: str) -> str:
    return url if url.startswith(("http://", "https://")) else ""


RELEASE_LABELS = {
    "competition_ready": "Competition Ready",
    "foundational_practice": "Foundational Practice",
    "reviewed_practice": "Reviewed Practice",
    "past_test": "Past Test",
    "mock_shuffled": "Mock Exam",
    "machine_practice": "AI Practice",
    "imported_practice": "Past Test · Transcribed, Not Reviewed",
    "study_pack_practice": "Study Pack Practice",
    "ungraded_paper_preview": "Ungraded Paper Preview",
    "source_paper_practice": "Past Paper Practice",
    "targeted_practice": "Assigned Review · Source Questions",
    # An exam whose items have not been reviewed is not offered for new attempts. It stays
    # in the catalogue, labelled for what it is, rather than showing a Start button that the
    # server will refuse.
    "unreviewed_practice": "Practice · Held For Review",
}
# An unrecognised release class used to fall back to "Reviewed Practice" — the *strongest*
# claim available, asserted about content nobody could classify. A default must be the weakest
# claim, never the strongest.
UNKNOWN_RELEASE_LABEL = "Unreviewed"


def _finalize_graded(db: Session, attempt, submission_kind: str = "system"):
    """Preserve submission on every path; leave unavailable prose grades pending."""
    try:
        overrides = grade_attempt_overrides(db, attempt)
    except Exception:  # noqa: BLE001 — preserve submission and defer semantic grading
        _log.warning("llm_grading_pending",
                     exc_info=True, extra={"attempt_id": attempt.id})
        overrides = None
    try:
        return finalize_attempt(db, attempt, submission_kind=submission_kind, overrides=overrides,
                                defer_ungraded_short=True)
    except IntegrityError:
        # Several autosaves in flight when the clock runs out each try to grade the attempt.
        # The unique constraints let exactly one win; the others must not turn into a 500.
        db.rollback()
        db.refresh(attempt)
        if attempt.status == AttemptStatus.IN_PROGRESS.value:
            raise
        return attempt


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _iso_utc(value: datetime | None) -> str | None:
    if value is None:
        return None
    return _aware(value).astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _normalized_evidence(value: str) -> str:
    return " ".join(value.casefold().split())


def _audit(db: Session, actor: User | None, action: str, entity_type: str, entity_id, **details):
    db.add(AuditLog(
        actor_user_id=actor.id if actor else None,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        details=details,
    ))


def _bearer_token(authorization: str | None) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    return authorization.split(" ", 1)[1]


def _managed_identity_provider(token, settings):
    provider = settings.auth_provider
    transition = getattr(settings, 'cognito_fallback_until', '')
    if provider in {'firebase', 'cognito'} and transition:
        # Unverified issuer selects a verifier only. It never grants access: the
        # selected Cognito verifier still checks signature, pool, client and revocation.
        try:
            issuer = jwt.get_unverified_claims(token).get('iss')
        except JWTError:
            issuer = None
        active = datetime.now(timezone.utc) < datetime.fromisoformat(transition.replace('Z', '+00:00'))
        cognito_issuer = f'https://cognito-idp.{settings.cognito_region}.amazonaws.com/{settings.cognito_user_pool_id}'
        firebase_issuer = f'https://securetoken.google.com/{getattr(settings, "firebase_project_id", "")}'
        if issuer == cognito_issuer and provider == 'firebase':
            if not active:
                # A 409 asks old pages to refresh without their 401 handler
                # deleting offline answers before they can sign in again.
                raise HTTPException(status_code=409, detail='Sign-in has moved to Google. Refresh the page and sign in again; your saved work is retained.')
            provider = 'cognito'
        elif issuer == firebase_issuer and provider == 'cognito' and active:
            provider = 'firebase'
    return provider


def current_user(authorization: str | None = Header(default=None), db: Session = Depends(get_db)) -> User:
    token = _bearer_token(authorization)
    provider = _managed_identity_provider(token, get_settings())
    if provider == "cognito":
        try:
            claims = verify_cognito_access_token(token)
        except CognitoIdentityError as exc:
            raise HTTPException(status_code=401, detail=str(exc)) from exc
        user = db.scalar(select(User).where(User.cognito_uid == claims['uid']))
    elif provider == "firebase":
        try:
            claims = verify_firebase_id_token(token)
        except FirebaseIdentityError as exc:
            raise HTTPException(status_code=401, detail=str(exc)) from exc
        user = db.scalar(select(User).where(User.firebase_uid == claims["uid"]))
    else:
        try:
            user_id = int(decode_access_token(token))
        except (ValueError, JWTError):
            raise HTTPException(status_code=401, detail="Invalid token")
        user = db.get(User, user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User profile not found or inactive")
    return user


class ClientEvent(BaseModel):
    kind: str = Field(max_length=40)
    detail: dict = Field(default_factory=dict)
    at: str = Field(default="", max_length=40)


class ClientEventBatch(BaseModel):
    events: list[ClientEvent] = Field(max_length=20)
    page: str = Field(default="", max_length=120)
    build: str = Field(default="", max_length=40)


@router.post("/client-events", status_code=204)
def client_events(payload: ClientEventBatch, authorization: str | None = Header(default=None),
                  user_agent: str | None = Header(default=None), db: Session = Depends(get_db)):
    """Browser-side breadcrumbs: a click on a dead button or a script error never reaches the
    server, so the server log could not tell "he never tried" from "it silently failed". These
    land in the request log as `client_event` lines. No answers or free text are accepted:
    only short scalar facts, each truncated."""
    uid = None
    if authorization:
        try:
            uid = current_user(authorization, db).id
        except HTTPException:
            uid = None
    for event in payload.events:
        detail = {str(k)[:40]: (str(v)[:200] if not isinstance(v, (int, float, bool)) else v)
                  for k, v in list(event.detail.items())[:12]}
        _log.warning("client_event %s", json.dumps({
            "kind": event.kind, "user": uid, "page": payload.page, "build": payload.build,
            "at": event.at, "ua": (user_agent or "")[:120], **{"d": detail}}))


def require_content_staff(user: User = Depends(current_user)) -> User:
    if user.role not in {"admin", "editor", "sme", "calibrator"}:
        raise HTTPException(status_code=403, detail="Content staff role required")
    return user


def require_parent(user: User = Depends(current_user)) -> User:
    if user.role != "parent":
        raise HTTPException(status_code=403, detail="Parent role required")
    return user


def require_admin(user: User = Depends(current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Administrator role required")
    return user


def require_exam_manager(user: User = Depends(current_user)) -> User:
    if user.role not in {"admin", "editor", "coach"}:
        raise HTTPException(status_code=403, detail="Exam manager role required")
    return user


def _effective_accommodation(db: Session, user: User, now: datetime | None = None) -> AccommodationProfile | None:
    now = now or datetime.now(timezone.utc)
    profile = db.scalar(select(AccommodationProfile).where(
        AccommodationProfile.user_id == user.id,
        AccommodationProfile.active.is_(True),
    ))
    if not profile:
        return None
    if _aware(profile.effective_from) > now:
        return None
    if profile.effective_until and _aware(profile.effective_until) <= now:
        return None
    return profile


def _accommodation_response(profile: AccommodationProfile | None) -> dict:
    return {
        "active": profile.active if profile else False,
        "time_multiplier": profile.time_multiplier if profile else 1.0,
        "reduced_distraction": profile.reduced_distraction if profile else False,
        "screen_reader_alternative": profile.screen_reader_alternative if profile else False,
        "breaks_allowed": profile.breaks_allowed if profile else False,
        "effective_from": _iso_utc(profile.effective_from) if profile else None,
        "effective_until": _iso_utc(profile.effective_until) if profile else None,
    }


def _managed_student(db: Session, actor: User, student_id: int) -> User:
    student = db.get(User, student_id)
    if not student or student.role != "student":
        raise HTTPException(status_code=404, detail="Student not found")
    if actor.role == "admin":
        return student
    if not actor.organization_id or student.organization_id != actor.organization_id:
        raise HTTPException(status_code=404, detail="Student not found")
    actor_team_ids = set(db.scalars(select(TeamMembership.team_id).where(
        TeamMembership.user_id == actor.id,
        TeamMembership.membership_role == "coach",
    )).all())
    shares_team = db.scalar(select(TeamMembership.id).where(
        TeamMembership.user_id == student.id,
        TeamMembership.team_id.in_(actor_team_ids),
    )) if actor_team_ids else None
    if not shares_team:
        raise HTTPException(status_code=403, detail="Coach must share a team with the student")
    return student


@router.get("/health")
def health():
    return {"status": "ok", "service": get_settings().app_name}


@router.get("/auth/config")
def auth_config():
    settings = get_settings()
    return {
        "provider": settings.auth_provider,
        **({'auth_dataset_id': settings.auth_dataset_id} if settings.auth_dataset_id else {}),
        "firebase_project_id": settings.firebase_project_id
        if settings.auth_provider == "firebase" else None,
        "firebase_web_api_key": settings.firebase_web_api_key
        if settings.auth_provider == "firebase" else None,
        **({'cognito_domain': settings.cognito_domain, 'cognito_client_id': settings.cognito_client_id,
            'cognito_google_enabled': settings.cognito_google_enabled}
           if settings.auth_provider == 'cognito' else {}),
        **({'recovery_notice': settings.recovery_notice} if settings.recovery_notice else {}),
    }


@router.get("/auth/me")
def auth_me(user: User = Depends(current_user)):
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "division": user.division,
    }


@router.get("/me/accommodations")
def my_accommodations(
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return _accommodation_response(_effective_accommodation(db, user))


@router.put("/students/{student_id}/accommodations")
def update_student_accommodations(
    student_id: int,
    payload: AccommodationUpdateRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_exam_manager),
):
    student = _managed_student(db, actor, student_id)
    profile = db.scalar(select(AccommodationProfile).where(
        AccommodationProfile.user_id == student.id
    ))
    previous = _accommodation_response(profile) if profile else {}
    values = {
        "time_multiplier": payload.time_multiplier,
        "active": payload.active,
        "effective_from": payload.effective_from or datetime.now(timezone.utc),
        "effective_until": payload.effective_until,
        "approved_by_user_id": actor.id,
    }
    if profile:
        for key, value in values.items():
            setattr(profile, key, value)
    else:
        profile = AccommodationProfile(user_id=student.id, **values)
        db.add(profile)
        db.flush()
    new_values = _accommodation_response(profile)
    db.add(AccommodationChange(
        profile_id=profile.id,
        student_user_id=student.id,
        actor_user_id=actor.id,
        previous_values=previous,
        new_values=new_values,
        reason=payload.reason,
    ))
    _audit(db, actor, "accommodation.update", "accommodation_profile", profile.id,
           student_user_id=student.id, previous=previous, current=new_values)
    db.commit()
    db.refresh(profile)
    return {"student_id": student.id, **_accommodation_response(_effective_accommodation(db, student))}


@router.get("/students/{student_id}/accommodations")
def get_student_accommodations(
    student_id: int,
    db: Session = Depends(get_db),
    actor: User = Depends(require_exam_manager),
):
    student = _managed_student(db, actor, student_id)
    profile = db.scalar(select(AccommodationProfile).where(
        AccommodationProfile.user_id == student.id
    ))
    return {"student_id": student.id, "student_name": student.full_name,
            **_accommodation_response(profile)}


@router.post("/auth/register")
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    if get_settings().auth_provider != "local":
        raise HTTPException(status_code=404, detail="Use Firebase Authentication to create an account")
    if db.scalar(select(User).where(User.email == payload.email.lower())):
        raise HTTPException(status_code=409, detail="Email already registered")
    requires_consent = payload.age_years is not None and payload.age_years < 13
    if requires_consent and not payload.guardian_email:
        raise HTTPException(status_code=422, detail="Guardian email is required for students under 13")
    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
        role="student",
        division=payload.division,
        is_active=not requires_consent,
    )
    db.add(user)
    db.flush()
    consent_token = None
    if requires_consent:
        consent_token = secrets.token_urlsafe(32)
        db.add(GuardianConsent(
            student_user_id=user.id,
            guardian_email=str(payload.guardian_email).lower(),
            consent_token_hash=hashlib.sha256(consent_token.encode()).hexdigest(),
        ))
    _audit(db, user, "auth.register", "user", user.id, assigned_role="student", pending_guardian_consent=requires_consent)
    db.commit()
    db.refresh(user)
    result = {
        "access_token": None if requires_consent else create_access_token(str(user.id)),
        "pending_guardian_consent": requires_consent,
        "user": {"id": user.id, "email": user.email, "full_name": user.full_name, "role": user.role, "division": user.division},
    }
    if consent_token and get_settings().environment in {"development", "test"}:
        result["development_consent_token"] = consent_token
    return result


@router.post("/auth/guardian-consent")
def guardian_consent(payload: GuardianConsentRequest, db: Session = Depends(get_db)):
    token_hash = hashlib.sha256(payload.token.encode()).hexdigest()
    consent = db.scalar(select(GuardianConsent).where(GuardianConsent.consent_token_hash == token_hash))
    if not consent or consent.status != "pending":
        raise HTTPException(status_code=404, detail="Consent request not found or already used")
    if get_settings().auth_provider in {'cognito', 'firebase'}:
        created = consent.created_at.replace(tzinfo=timezone.utc) if consent.created_at.tzinfo is None else consent.created_at
        if (datetime.now(timezone.utc) - created).days >= 7:
            raise HTTPException(status_code=410, detail='This guardian approval link has expired. Contact Fieldstone support.')
    user = db.get(User, consent.student_user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Student account not found")
    consent.status = "granted"
    consent.consented_at = datetime.now(timezone.utc)
    user.is_active = True
    _audit(db, user, "guardian.consent", "guardian_consent", consent.id)
    db.commit()
    return {"status": "granted", "student_user_id": user.id}


@router.post('/auth/guardian-consent/details')
def guardian_consent_details(payload: GuardianConsentRequest, db: Session = Depends(get_db)):
    consent = db.scalar(select(GuardianConsent).where(
        GuardianConsent.consent_token_hash == hashlib.sha256(payload.token.encode()).hexdigest(),
        GuardianConsent.status == 'pending'))
    if not consent:
        raise HTTPException(status_code=404, detail='Approval link not found or already used')
    created = consent.created_at.replace(tzinfo=timezone.utc) if consent.created_at.tzinfo is None else consent.created_at
    if (datetime.now(timezone.utc) - created).days >= 7:
        raise HTTPException(status_code=410, detail='This approval link has expired')
    user = db.get(User, consent.student_user_id)
    return {'student_name': user.full_name}


@router.post("/auth/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    if get_settings().auth_provider != "local":
        raise HTTPException(status_code=404, detail="Use Firebase Authentication to sign in")
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if not user or not user.password_hash or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    _audit(db, user, "auth.login", "user", user.id)
    db.commit()
    return {
        "access_token": create_access_token(str(user.id)),
        "user": {"id": user.id, "email": user.email, "full_name": user.full_name, "role": user.role, "division": user.division},
    }


@router.post("/auth/firebase/bootstrap")
@router.post("/auth/cognito/bootstrap")
def bootstrap_firebase_profile(
    payload: FirebaseBootstrapRequest,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    if settings.auth_provider not in {"firebase", "cognito"}:
        raise HTTPException(status_code=404, detail="Managed authentication is not enabled")
    provider = _managed_identity_provider(_bearer_token(authorization), settings)
    try:
        claims = (verify_cognito_access_token if provider == 'cognito' else verify_firebase_id_token)(_bearer_token(authorization))
    except (FirebaseIdentityError, CognitoIdentityError) as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    email = str(claims.get("email") or "").strip().lower()
    if not email or not claims.get("email_verified"):
        raise HTTPException(status_code=403, detail="Verify your email before creating a profile")
    identity_column = User.cognito_uid if provider == 'cognito' else User.firebase_uid
    existing = db.scalar(select(User).where(identity_column == claims["uid"]))
    if existing:
        return {
            "pending_guardian_consent": not existing.is_active,
            "user": {
                "id": existing.id, "email": existing.email, "full_name": existing.full_name,
                "role": existing.role, "division": existing.division,
            },
        }
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(
            status_code=409,
            detail="An account already uses this email. Ask an administrator to link the identity safely.",
        )
    requires_consent = payload.age_years is not None and payload.age_years < 13
    if requires_consent and not payload.guardian_email:
        raise HTTPException(status_code=422, detail="Guardian email is required for students under 13")
    user = User(
        email=email,
        full_name=payload.full_name,
        password_hash=None,
        **{('cognito_uid' if provider == 'cognito' else 'firebase_uid'): claims['uid']},
        role=('admin' if email in {
            e.strip().lower() for e in getattr(get_settings(), 'bootstrap_admin_emails', '').split(',') if e.strip()
        } else 'student'),
        division=payload.division,
        is_active=not requires_consent,
    )
    db.add(user)
    db.flush()
    consent_token = None
    if requires_consent:
        consent_token = secrets.token_urlsafe(32)
        db.add(GuardianConsent(
            student_user_id=user.id,
            guardian_email=str(payload.guardian_email).lower(),
            consent_token_hash=hashlib.sha256(consent_token.encode()).hexdigest(),
        ))
    if consent_token and provider in {'cognito', 'firebase'}:
        from app.services.notifications import create_notification
        from app.models.entities import NotificationOutbox
        notice = create_notification(db, user_id=user.id, notification_type='guardian_consent',
            title='Guardian approval needed', body='Your account is waiting for guardian approval.',
            action_url='', dedupe_key=f'guardian-consent:{user.id}')
        db.flush()
        row = db.scalar(select(NotificationOutbox).where(NotificationOutbox.notification_id == notice.id))
        row.recipient = str(payload.guardian_email).lower()
        row.payload = {'subject': f'Approve {user.full_name}’s Fieldstone account',
            'body': 'A student requested your approval to use Fieldstone for Science Olympiad study. Review the request and approve only if you are their parent or guardian. The account remains inactive until you approve. This link expires in seven days.',
            'action_url': f'/?guardian_consent={consent_token}'}
    _audit(db, user, f"auth.{provider}_bootstrap", "user", user.id, pending_guardian_consent=requires_consent)
    db.commit()
    result = {
        "pending_guardian_consent": requires_consent,
        "user": {
            "id": user.id, "email": user.email, "full_name": user.full_name,
            "role": user.role, "division": user.division,
        },
    }
    if consent_token and get_settings().environment in {"development", "test"}:
        result["development_consent_token"] = consent_token
    return result


import re as _re

# Retired consolidation twins are the only events removed from the catalog: they are exact
# duplicates of a canonical event, so showing them would be noise.
# Statuses whose events must never reach a student. `superseded` marks a duplicate whose twin
# holds more content — 34 events existed once per season, the newer copy carrying stubs — and
# it was missing here, so retiring them changed nothing until now.
# Defined in app/services/season_status.py so the catalog filter and the past-test importer
# cannot drift apart: `in_development` (a season's event being authored) had to be hidden from
# students AND refused by the importer, and two separate literal sets is how the last hole of
# this kind stayed open. `in_development` is deliberately not `superseded`, which means
# "duplicate twin of a canonical event" and carries different consequences.
RETIRED_SEASON_STATUSES = set(HIDDEN_SEASON_STATUSES)
# Prior-season practice is NOT retired — those events rotated out of the current season but
# still hold real lessons, questions and exams, so they stay in the catalog (labelled by
# season_status) rather than disappearing. Both appear on the archive surface.
ARCHIVE_SEASON_STATUSES = set(ARCHIVED_SEASON_STATUSES)


def _norm_event_key(event: Event) -> tuple[str, str]:
    return (_re.sub(r"[^a-z0-9]+", " ", (event.name or "").lower()).strip(), event.division)


def _canonical_event_for(db: Session, event: Event) -> Event | None:
    """The live canonical event sharing this event's (normalized name, division)."""
    key = _norm_event_key(event)
    for candidate in db.scalars(select(Event).where(
        Event.active.is_(True),
        Event.season_status.notin_(ARCHIVE_SEASON_STATUSES),
        # An event still being authored is not a canonical destination for archived content.
        Event.season_status.notin_(RETIRED_SEASON_STATUSES),
    )).all():
        if _norm_event_key(candidate) == key and candidate.id != event.id:
            return candidate
    return None


@router.get("/events")
def list_events(db: Session = Depends(get_db)):
    """Only events a student can actually compete in this season.

    Prior-season events used to be listed here, labelled, on the reasoning that they still hold
    real lessons. In practice the picker filled with subjects that are not on the 2027 roster at
    all — Ecology, Entomology, Helicopter, Machines, Metric Mastery, Mission Possible, Potions
    and Poisons — and, once a season's course was published beside the one it replaces, with two
    entries reading "Dynamic Planet · Div B" where picking the wrong one means studying
    oceanography for a freshwater year.

    A catalog of what a student can enter is more useful than a catalog of everything that
    exists. Prior-season content is not deleted and stays reachable on the archive surface
    (`/catalog/archive`), which is what that surface is for.
    """
    events = db.scalars(select(Event).where(
        Event.active.is_(True),
        Event.season_status.notin_(RETIRED_SEASON_STATUSES),
        Event.season_status.notin_(ARCHIVE_SEASON_STATUSES),
    ).order_by(Event.name)).all()
    lesson_counts = dict(db.execute(
        select(Lesson.event_id, func.count(Lesson.id))
        .where(Lesson.status == "published").group_by(Lesson.event_id)
    ).all())
    exam_counts = dict(db.execute(
        select(Exam.event_id, func.count(Exam.id))
        .where(Exam.published.is_(True)).group_by(Exam.event_id)
    ).all())
    material_counts = dict(db.execute(
        select(EventSourceMap.event_id, func.count(EventSourceMap.id))
        .where(EventSourceMap.reviewed.is_(True))
        .group_by(EventSourceMap.event_id)
    ).all())
    return [{
        "id": e.id, "slug": e.slug, "name": e.name, "division": e.division,
        "season": e.season, "season_status": e.season_status,
        "modality": e.modality, "description": e.description,
        "category": e.category, "topic_focus": e.topic_focus,
        "official_url": e.official_url,
        "lesson_count": lesson_counts.get(e.id, 0),
        "exam_count": exam_counts.get(e.id, 0),
        "material_count": material_counts.get(e.id, 0),
    } for e in events]


@router.get("/catalog/archive")
def list_archive(db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Authenticated archive surface (R-C6): prior-season practice + retired consolidation
    twins, so archived content stays reachable through a supported app path rather than being
    silently hidden. Each entry links to its live canonical event where one exists."""
    events = db.scalars(select(Event).where(
        Event.season_status.in_(ARCHIVE_SEASON_STATUSES)
    ).order_by(Event.name, Event.season)).all()
    lesson_counts = dict(db.execute(
        select(Lesson.event_id, func.count(Lesson.id)).group_by(Lesson.event_id)
    ).all())
    question_counts = dict(db.execute(
        select(Question.event_id, func.count(Question.id)).group_by(Question.event_id)
    ).all())
    exam_counts = dict(db.execute(
        select(Exam.event_id, func.count(Exam.id)).group_by(Exam.event_id)
    ).all())
    out = []
    for e in events:
        canonical = _canonical_event_for(db, e)
        out.append({
            "id": e.id, "slug": e.slug, "name": e.name, "division": e.division,
            "season": e.season, "season_status": e.season_status, "active": e.active,
            "kind": "prior_season_practice" if e.season_status == "prior_season_practice" else "archived",
            "lesson_count": lesson_counts.get(e.id, 0),
            "question_count": question_counts.get(e.id, 0),
            "exam_count": exam_counts.get(e.id, 0),
            "canonical_event_id": canonical.id if canonical else None,
            "canonical_slug": canonical.slug if canonical else None,
        })
    return out


@router.get("/events/by-slug/{slug}")
def resolve_event_slug(slug: str, db: Session = Depends(get_db)):
    """Resolve any event slug — including a retired consolidation twin — to the live canonical
    event (R-C6 canonical redirect). Returns {redirect: true, ...} when the slug is archived."""
    event = db.scalar(select(Event).where(Event.slug == slug))
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    if event.active and event.season_status not in ARCHIVE_SEASON_STATUSES:
        return {"redirect": False, "event_id": event.id, "slug": event.slug}
    canonical = _canonical_event_for(db, event)
    if canonical is None:
        # archived with no live canonical (e.g. prior-season-only) — resolve to itself
        return {"redirect": False, "event_id": event.id, "slug": event.slug, "archived": True}
    return {
        "redirect": True, "from_slug": event.slug,
        "event_id": canonical.id, "slug": canonical.slug,
    }


@router.get("/events/{event_id}/concepts")
def list_concepts(event_id: int, db: Session = Depends(get_db)):
    concepts = db.scalars(select(Concept).where(Concept.event_id == event_id).order_by(Concept.name)).all()
    return [{"id": c.id, "name": c.name, "description": c.description, "prerequisites": c.prerequisites} for c in concepts]


@router.get("/events/{event_id}/taxonomy")
def event_taxonomy(
    event_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    event = db.get(Event, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    scopes = db.scalars(select(EventTaxonScope).where(
        EventTaxonScope.event_id == event.id,
    ).order_by(EventTaxonScope.designation, EventTaxonScope.id)).all()
    taxa = db.scalars(select(Taxon).where(
        Taxon.id.in_([scope.taxon_id for scope in scopes])
    )).all() if scopes else []
    taxon_by_id = {taxon.id: taxon for taxon in taxa}
    assets = db.scalars(select(SpecimenAsset).where(
        SpecimenAsset.taxon_id.in_(taxon_by_id),
    )).all() if taxa else []
    assets_by_taxon: dict[int, list[SpecimenAsset]] = {}
    for asset in assets:
        assets_by_taxon.setdefault(asset.taxon_id, []).append(asset)
    approved_rights = {
        RightsStatus.PUBLIC_DOMAIN.value,
        RightsStatus.APPROVED_WITH_ATTRIBUTION.value,
        RightsStatus.DERIVATIVE_GENERATION_ALLOWED.value,
    }
    entries = []
    for scope in scopes:
        taxon = taxon_by_id.get(scope.taxon_id)
        if not taxon:
            continue
        taxon_assets = assets_by_taxon.get(taxon.id, [])
        ready_assets = [asset for asset in taxon_assets if (
            asset.review_status == "approved"
            and asset.rights_status in approved_rights
            and asset.taxon_verified
            and bool(asset.alt_text.strip())
            and bool(asset.long_description.strip())
            and bool(asset.attribution.strip())
        )]
        entries.append({
            "taxon_id": taxon.id,
            "scientific_name": taxon.scientific_name,
            "common_name": taxon.common_name,
            "rank": taxon.rank,
            "parent_id": taxon.parent_id,
            "nomenclatural_status": taxon.nomenclatural_status,
            "taxonomy_authority": taxon.taxonomy_authority,
            "taxonomy_version": taxon.taxonomy_version,
            "diagnostic_traits": taxon.diagnostic_traits,
            "designation": scope.designation,
            "list_version": scope.list_version,
            "reviewed": taxon.reviewed and scope.reviewed,
            "asset_count": len(taxon_assets),
            "ready_asset_count": len(ready_assets),
        })
    official_entries = [entry for entry in entries if entry["designation"] == "official"]
    return {
        "event_id": event.id,
        "event": event.name,
        "season": event.season,
        "scope_status": "official" if official_entries else "foundational",
        "official_list_verified": bool(official_entries) and all(entry["reviewed"] for entry in official_entries),
        "image_release_ready": bool(official_entries) and all(entry["ready_asset_count"] > 0 for entry in official_entries),
        "entries": entries,
    }


def _lesson_version_for_user(db: Session, lesson: Lesson, user: User) -> tuple[LessonVersion, LessonProgress | None]:
    progress = db.scalar(select(LessonProgress).where(
        LessonProgress.lesson_id == lesson.id,
        LessonProgress.user_id == user.id,
    ))
    version_number = progress.lesson_version if progress else lesson.current_version
    version = db.scalar(select(LessonVersion).where(
        LessonVersion.lesson_id == lesson.id,
        LessonVersion.version == version_number,
    ))
    if not version:
        raise HTTPException(status_code=409, detail="Published lesson version is unavailable")
    return version, progress


_block_id = lesson_blocks.block_id


def _student_lesson_content(content: list) -> list:
    return [lesson_blocks.student_safe(block, index)
            for index, block in enumerate(content or [])]


def _lesson_response(lesson: Lesson, version: LessonVersion, progress: LessonProgress | None) -> dict:
    return {
        "id": lesson.id,
        "event_id": lesson.event_id,
        "concept_id": lesson.concept_id,
        "slug": lesson.slug,
        "title": lesson.title,
        "summary": lesson.summary,
        "estimated_minutes": lesson.estimated_minutes,
        "version": version.version,
        "review_status": version.review_status,
        "is_reference": lesson.status == "reference",
        "content": _student_lesson_content(version.content),
        "citations": version.citations,
        "progress": {
            "status": progress.status if progress else "not_started",
            "current_block": progress.current_block if progress else 0,
            "completed_block_ids": progress.completed_block_ids if progress else [],
            "checkpoint_results": progress.checkpoint_results if progress else {},
        },
    }


def _lesson_is_reviewed(
    db: Session,
    lesson: Lesson,
    version: LessonVersion | None = None,
) -> bool:
    """Whether a human accepted this exact lesson version (editor and SME)."""
    version = version or db.scalar(select(LessonVersion).where(
        LessonVersion.lesson_id == lesson.id,
        LessonVersion.version == lesson.current_version,
    ))
    if version is None:
        return False
    decisions = db.execute(select(
        ReviewDecision.stage, ReviewDecision.decision,
    ).where(
        ReviewDecision.entity_type == "lesson",
        ReviewDecision.entity_id == lesson.id,
        ReviewDecision.entity_version == version.version,
    )).all()
    approved = {stage for stage, decision in decisions if decision == "approved"}
    return {"editor", "sme"}.issubset(approved)


def _lesson_is_student_visible(
    db: Session,
    user: User,
    lesson: Lesson,
    version: LessonVersion | None = None,
) -> bool:
    """Delegates to the one definition in `student_visibility`."""
    return sv.lesson_is_student_visible(db, user, lesson, version)


@router.get("/events/{event_id}/lessons")
def list_event_lessons(
    event_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    collection: str = "core",
):
    if not db.get(Event, event_id):
        raise HTTPException(status_code=404, detail="Event not found")
    lesson_query = select(Lesson).where(Lesson.event_id == event_id)
    if collection not in {"core", "reference"}:
        raise HTTPException(status_code=422, detail="Unknown lesson collection")
    if collection == "reference":
        # References are an explicit, previously exposed collection. Show the specimen
        # library and this learner's saved work, rather than another required course.
        saved_ids = select(LessonProgress.lesson_id).where(LessonProgress.user_id == user.id)
        lesson_query = lesson_query.where(Lesson.status == "reference",
            (Lesson.slug.like("photo-lab-%")) | (Lesson.id.in_(saved_ids)))
    else:
        lesson_query = lesson_query.where(Lesson.status != "reference")
    if user.role not in {"admin", "editor", "sme", "calibrator"}:
        # `student_preview` used to *widen* what a student could open, from published lessons
        # to every non-withdrawn one — drafts included. Preview is meant to mean "this course
        # is visible before formal release", not "unreviewed drafts are now readable", and the
        # difference is the whole Phase 0 invariant: unreviewed content must not be servable.
        #
        # It was not theoretical. Moving the pilot to student_preview to correct an unrelated
        # inconsistency put 24 unreviewed lessons in front of students — lessons carrying 30
        # checkpoints an independent verifier disputes and 13 blocks that read from figures
        # the lesson never shows. A student's view no longer depends on the course's release
        # state; staff still see everything.
        lesson_query = lesson_query.where(Lesson.status == ("reference" if collection == "reference" else "published"))
    lessons = db.scalars(lesson_query.order_by(Lesson.sequence, Lesson.id)).all()
    versions = sv.current_lesson_versions(db, lessons)
    lessons = sv.visible_lessons(db, user, lessons, versions)
    progress_rows = db.scalars(select(LessonProgress).where(
        LessonProgress.user_id == user.id,
        LessonProgress.lesson_id.in_([lesson.id for lesson in lessons]),
    )).all() if lessons else []
    progress_by_lesson = {row.lesson_id: row for row in progress_rows}
    return [{
        "id": lesson.id,
        "slug": lesson.slug,
        "title": lesson.title,
        "summary": lesson.summary,
        "concept_id": lesson.concept_id,
        "sequence": lesson.sequence,
        "estimated_minutes": lesson.estimated_minutes,
        "version": lesson.current_version,
        "is_reference": lesson.status == "reference",
        "progress": {
            "status": progress_by_lesson[lesson.id].status,
            "current_block": progress_by_lesson[lesson.id].current_block,
        } if lesson.id in progress_by_lesson else {"status": "not_started", "current_block": 0},
    } for lesson in lessons]


@router.get("/events/{event_id}/lessons/lookup/{lesson_slug}")
def lookup_event_lesson(event_id: int, lesson_slug: str,
                        db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Keep saved lesson links usable after a course is condensed, without widening gates."""
    lesson = db.scalar(select(Lesson).where(Lesson.event_id == event_id, Lesson.slug == lesson_slug))
    staff = user.role in {"admin", "editor", "sme", "calibrator"}
    if not lesson or (lesson.status not in {"published", "reference"} and not staff):
        raise HTTPException(status_code=404, detail="Lesson not found")
    if not _lesson_is_student_visible(db, user, lesson):
        raise HTTPException(status_code=404, detail="Lesson not found")
    return {"id": lesson.id, "slug": lesson.slug, "is_reference": lesson.status == "reference"}


def _mastery_level(probability: float, evidence_count: int) -> str:
    if evidence_count <= 0:
        return "not_started"
    if probability < 0.5:
        return "attempted"
    if probability < 0.7:
        return "familiar"
    if probability < 0.9:
        return "proficient"
    return "mastered"


@router.get("/courses")
def list_courses(
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    courses = db.scalars(
        select(Course).where(Course.status == "published").order_by(Course.title)
    ).all()
    events = {
        row.id: row for row in db.scalars(
            select(Event).where(Event.id.in_([course.event_id for course in courses]))
        ).all()
    } if courses else {}
    units_by_course = dict(db.execute(
        select(CourseUnit.course_id, func.count(CourseUnit.id))
        .where(CourseUnit.status == "published")
        .group_by(CourseUnit.course_id)
    ).all())
    skills_by_course = dict(db.execute(
        select(Skill.course_id, func.count(Skill.id))
        .where(Skill.status == "published")
        .group_by(Skill.course_id)
    ).all())
    return [{
        "id": course.id,
        "slug": course.slug,
        "title": course.title,
        "summary": course.summary,
        "status": course.status,
        "version": course.current_version,
        "event_id": course.event_id,
        "event_slug": events[course.event_id].slug if course.event_id in events else "",
        "season": events[course.event_id].season if course.event_id in events else None,
        "division": events[course.event_id].division if course.event_id in events else "",
        "unit_count": units_by_course.get(course.id, 0),
        "skill_count": skills_by_course.get(course.id, 0),
    } for course in courses if course.event_id in events and (
        not user.division or events[course.event_id].division in {user.division, "B/C"}
    )]


def skill_payload_has_lessons(skill_payload: dict, skill) -> bool:
    return any(entry["id"] == skill.id and entry["lessons"]
               for entry in skill_payload.get(skill.unit_id, []))


@router.get("/courses/{season}/{event_slug}")
def get_course_map(
    season: int,
    event_slug: str,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    event = db.scalar(select(Event).where(Event.season == season, Event.slug == event_slug))
    if not event:
        raise HTTPException(status_code=404, detail="Course event not found")
    course = db.scalar(select(Course).where(Course.event_id == event.id))
    staff = user.role in {"admin", "editor", "sme", "calibrator"}
    # A current-season course whose lessons are served as labelled unreviewed practice has no
    # editorial release yet, and the map used to 404 for every student — so each 2027 course
    # rendered as a flat list and the page showed the lesson count as the unit count. The map
    # is structure, not content: in practice mode it shows the units and skills, but only the
    # lessons the student can already open, and it says what it is rather than "published".
    practice = bool(course) and not staff \
        and course.status not in {"published", "student_preview", "withdrawn"} \
        and event.season_status == "current"
    if not course or (course.status not in {"published", "student_preview"}
                      and not staff and not practice):
        raise HTTPException(status_code=404, detail="Course map is not published")
    course_version = db.scalar(select(CourseVersion).where(
        CourseVersion.course_id == course.id,
        CourseVersion.version == course.current_version,
    ))
    unit_query = select(CourseUnit).where(
        CourseUnit.course_id == course.id,
        CourseUnit.status != "withdrawn",
    )
    preview = course.status == "student_preview" and not staff
    if not staff and not preview and not practice:
        unit_query = unit_query.where(CourseUnit.status == "published")
    units = db.scalars(unit_query.order_by(CourseUnit.sequence, CourseUnit.id)).all()
    skills = db.scalars(select(Skill).where(
        Skill.course_id == course.id,
        Skill.unit_id.in_([unit.id for unit in units]),
        Skill.status != "withdrawn",
        *(tuple() if staff or practice else (Skill.status == "published",)),
    ).order_by(Skill.sequence, Skill.id)).all() if units else []
    skill_ids = [skill.id for skill in skills]
    lesson_links = db.scalars(select(LessonSkill).where(
        LessonSkill.skill_id.in_(skill_ids)
    )).all() if skill_ids else []
    lesson_ids = list({link.lesson_id for link in lesson_links})
    lesson_query = select(Lesson).where(Lesson.id.in_(lesson_ids))
    if not staff and not preview:
        lesson_query = lesson_query.where(Lesson.status == "published")
    elif preview:
        lesson_query = lesson_query.where(Lesson.status != "withdrawn")
    lessons = db.scalars(lesson_query).all() if lesson_ids else []
    if not staff:
        lessons = sv.visible_lessons(db, user, lessons)
    lessons_by_id = {lesson.id: lesson for lesson in lessons}
    progress_rows = db.scalars(select(LessonProgress).where(
        LessonProgress.user_id == user.id,
        LessonProgress.lesson_id.in_(lesson_ids),
    )).all() if lesson_ids else []
    progress_by_lesson = {row.lesson_id: row for row in progress_rows}
    links_by_skill: dict[int, list[LessonSkill]] = {}
    for link in lesson_links:
        if link.lesson_id in lessons_by_id:
            links_by_skill.setdefault(link.skill_id, []).append(link)
    concept_ids = [skill.concept_id for skill in skills if skill.concept_id]
    mastery_rows = db.scalars(select(MasteryState).where(
        MasteryState.user_id == user.id,
        MasteryState.concept_id.in_(concept_ids),
    )).all() if concept_ids else []
    mastery_by_concept = {row.concept_id: row for row in mastery_rows}
    blueprint_query = select(AssessmentBlueprint).where(
        AssessmentBlueprint.course_id == course.id,
    )
    if not staff:
        blueprint_query = blueprint_query.where(
            AssessmentBlueprint.status == "published",
        )
    blueprints = db.scalars(blueprint_query).all()
    blueprints_by_unit: dict[int | None, list[AssessmentBlueprint]] = {}
    for blueprint in blueprints:
        blueprints_by_unit.setdefault(blueprint.unit_id, []).append(blueprint)

    skill_payload = {}
    for skill in skills:
        mastery = mastery_by_concept.get(skill.concept_id)
        probability = mastery.mastery_probability if mastery else 0.0
        evidence_count = mastery.evidence_count if mastery else 0
        linked_lessons = sorted(
            links_by_skill.get(skill.id, []),
            key=lambda link: (not link.is_primary, lessons_by_id[link.lesson_id].sequence, link.id),
        )
        skill_payload[skill.unit_id] = skill_payload.get(skill.unit_id, []) + [{
            "id": skill.id,
            "slug": skill.slug,
            "name": skill.name,
            "description": skill.description,
            "sequence": skill.sequence,
            "weight": skill.weight,
            "prerequisites": skill.prerequisites,
            "mastery": {
                "level": _mastery_level(probability, evidence_count),
                "probability": probability,
                "evidence_count": evidence_count,
                "next_review_at": mastery.next_review_at if mastery else None,
            },
            "lessons": [{
                "id": lessons_by_id[link.lesson_id].id,
                "slug": lessons_by_id[link.lesson_id].slug,
                "title": lessons_by_id[link.lesson_id].title,
                "summary": lessons_by_id[link.lesson_id].summary,
                "estimated_minutes": lessons_by_id[link.lesson_id].estimated_minutes,
                "is_primary": link.is_primary,
                "progress": {
                    "status": progress_by_lesson[link.lesson_id].status,
                    "current_block": progress_by_lesson[link.lesson_id].current_block,
                } if link.lesson_id in progress_by_lesson else {
                    "status": "not_started", "current_block": 0,
                },
            } for link in linked_lessons],
        }]

    if practice:
        # only structure that leads somewhere the student may go
        skills = [skill for skill in skills if skill_payload_has_lessons(skill_payload, skill)]
        for unit_id in list(skill_payload):
            skill_payload[unit_id] = [s for s in skill_payload[unit_id] if s["lessons"]]
        units = [unit for unit in units if skill_payload.get(unit.id)]
        if not units:
            raise HTTPException(status_code=404, detail="Course map is not published")
    total_skills = len(skills)
    mastered_skills = 0
    for skill in skills:
        mastery = mastery_by_concept.get(skill.concept_id)
        if mastery and _mastery_level(
            mastery.mastery_probability, mastery.evidence_count
        ) == "mastered":
            mastered_skills += 1
    return {
        "id": course.id,
        "slug": course.slug,
        "title": course.title,
        "summary": course.summary,
        "status": "unreviewed_practice" if practice else course.status,
        "version": course.current_version,
        "has_references": bool(db.scalar(select(Lesson.id).where(
            Lesson.event_id == event.id, Lesson.status == "reference",
            or_(Lesson.slug.like('photo-lab-%'),Lesson.id.in_(select(LessonProgress.lesson_id).where(LessonProgress.user_id==user.id)))).limit(1))),
        "objectives": course_version.objectives if course_version else [],
        "event": {
            "id": event.id, "slug": event.slug, "name": event.name,
            "season": event.season, "division": event.division,
            "category": event.category, "official_url": event.official_url,
        },
        "progress": {
            "mastered_skills": mastered_skills,
            "total_skills": total_skills,
            "percent": round(mastered_skills / total_skills * 100) if total_skills else 0,
        },
        "course_assessments": [{
            "id": item.id, "type": item.assessment_type,
            "title": item.title, "specification": item.specification,
        } for item in blueprints_by_unit.get(None, [])],
        "units": [{
            "id": unit.id,
            "slug": unit.slug,
            "title": unit.title,
            "summary": unit.summary,
            "sequence": unit.sequence,
            "objectives": unit.objectives,
            "prerequisites": unit.prerequisites,
            "skills": skill_payload.get(unit.id, []),
            "assessments": [{
                "id": item.id, "type": item.assessment_type,
                "title": item.title, "specification": item.specification,
            } for item in blueprints_by_unit.get(unit.id, [])],
        } for unit in units],
    }


@router.get("/content/courses/{course_id}/coverage")
def get_course_source_coverage(
    course_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_content_staff),
):
    course = db.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    event = db.get(Event, course.event_id)
    rows = db.scalars(select(CourseSourceCoverage).where(
        CourseSourceCoverage.course_id == course.id,
    ).order_by(CourseSourceCoverage.id)).all()
    source_ids = [row.source_id for row in rows]
    sources = {
        row.id: row for row in db.scalars(select(Source).where(
            Source.id.in_(source_ids)
        )).all()
    } if source_ids else {}
    skills = {
        row.id: row for row in db.scalars(select(Skill).where(
            Skill.course_id == course.id
        )).all()
    }
    units = {
        row.id: row for row in db.scalars(select(CourseUnit).where(
            CourseUnit.course_id == course.id
        )).all()
    }
    gaps = db.scalars(select(ContentGap).where(
        ContentGap.course_id == course.id
    ).order_by(ContentGap.status, ContentGap.id)).all()
    unexplained_states = {"imported", "link_only", "extraction_failed", "unmapped"}
    unexplained = [
        row.id for row in rows
        if (
            row.extraction_status in unexplained_states
            or not row.instructional_role
            or (
                not row.student_destination
                and not row.withdrawal_reason
                and row.instructional_role != "reference_only"
            )
        )
    ]
    return {
        "course": {
            "id": course.id, "title": course.title, "status": course.status,
            "event_slug": event.slug if event else "",
            "season": event.season if event else None,
        },
        "summary": {
            "sources": len(rows),
            "reviewed_sources": sum(row.review_status == "approved" for row in rows),
            "passages": sum(row.passage_count for row in rows),
            "claims": sum(row.claim_count for row in rows),
            "open_gaps": sum(row.status == "open" for row in gaps),
            "unexplained_source_ids": unexplained,
            "release_ready": not unexplained
            and not any(row.status == "open" for row in gaps)
            and bool(rows),
        },
        "sources": [{
            "coverage_id": row.id,
            "source_id": row.source_id,
            "title": sources[row.source_id].title if row.source_id in sources else "",
            "url": sources[row.source_id].url if row.source_id in sources else "",
            "snapshot_id": row.source_snapshot_id,
            "sheet_row": row.sheet_row,
            "source_type": row.source_type,
            "authority_tier": row.authority_tier,
            "instructional_role": row.instructional_role,
            "extraction_status": row.extraction_status,
            "rights_status": row.rights_status,
            "passage_count": row.passage_count,
            "claim_count": row.claim_count,
            "units": [
                {"id": unit_id, "title": units[unit_id].title}
                for unit_id in row.mapped_unit_ids if unit_id in units
            ],
            "skills": [
                {"id": skill_id, "name": skills[skill_id].name}
                for skill_id in row.mapped_skill_ids if skill_id in skills
            ],
            "lesson_ids": row.lesson_ids,
            "practice_set_ids": row.practice_set_ids,
            "question_ids": row.question_ids,
            "review_status": row.review_status,
            "student_destination": row.student_destination,
            "decision_reason": row.decision_reason,
            "withdrawal_reason": row.withdrawal_reason,
            "last_verified_at": row.last_verified_at,
        } for row in rows],
        "gaps": [{
            "id": row.id,
            "unit_id": row.unit_id,
            "unit_title": units[row.unit_id].title if row.unit_id in units else "",
            "skill_id": row.skill_id,
            "skill_name": skills[row.skill_id].name if row.skill_id in skills else "",
            "gap_type": row.gap_type,
            "description": row.description,
            "status": row.status,
            "owner": row.owner,
            "resolution_notes": row.resolution_notes,
        } for row in gaps],
    }


@router.get("/content/courses/{course_id}/quality")
def get_course_quality_report(
    course_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_content_staff),
):
    try:
        return audit_course(db, course_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


def _course_release_blockers(db: Session, course: Course) -> list[str]:
    """Return deterministic blockers before a course can enter student preview."""
    quality = audit_course(db, course.id)
    blockers: list[str] = [
        str(row["code"]) for row in quality.get("blockers", [])
        if row.get("code") != "release_missing"
    ]
    lessons = db.scalars(select(Lesson).join(LessonSkill, LessonSkill.lesson_id == Lesson.id)
                         .join(Skill, Skill.id == LessonSkill.skill_id)
                         .where(Skill.course_id == course.id).distinct()).all()
    if not lessons and "no_lessons" not in blockers:
        blockers.append("no_lessons")
        return blockers
    for lesson in lessons:
        if lesson.status == "withdrawn":
            continue
        version = db.scalar(select(LessonVersion).where(
            LessonVersion.lesson_id == lesson.id,
            LessonVersion.version == lesson.current_version,
        ))
        if not version:
            blockers.append(f"lesson_{lesson.id}_missing_current_version")
            continue
        decisions = db.scalars(select(ReviewDecision).where(
            ReviewDecision.entity_type == "lesson",
            ReviewDecision.entity_id == lesson.id,
            ReviewDecision.entity_version == version.version,
            ReviewDecision.decision == "approved",
        )).all()
        stages = {row.stage for row in decisions}
        if "editor" not in stages:
            blockers.append(f"lesson_{lesson.id}_editor_review")
        if "sme" not in stages:
            blockers.append(f"lesson_{lesson.id}_sme_review")
    return blockers


@router.get("/content/releases")
def list_content_releases(
    db: Session = Depends(get_db),
    actor: User = Depends(require_content_staff),
):
    """Release-manager inbox: every course, its current version, and blockers."""
    courses = db.scalars(select(Course).order_by(Course.created_at.desc(), Course.id.desc())).all()
    rows = []
    for course in courses:
        event = db.get(Event, course.event_id)
        version = db.scalar(select(CourseVersion).where(
            CourseVersion.course_id == course.id,
            CourseVersion.version == course.current_version,
        ))
        blockers = _course_release_blockers(db, course)
        rows.append({
            "id": course.id,
            "title": course.title,
            "slug": course.slug,
            "status": course.status,
            "version": course.current_version,
            "review_status": version.review_status if version else "missing",
            "release_notes": version.release_notes if version else "",
            "event": {
                "id": event.id, "name": event.name, "slug": event.slug,
                "season": event.season, "division": event.division,
            } if event else None,
            "release_ready": not blockers,
            "blockers": blockers,
        })
    return rows


@router.get("/content/releases/{course_id}/history")
def content_release_history(
    course_id: int,
    db: Session = Depends(get_db),
    actor: User = Depends(require_content_staff),
):
    """Return the immutable release transitions for one course.

    The course's mutable status is only the current pointer.  This history is
    the operational record used to explain who released, withdrew, or rolled
    back a version and why.
    """
    course = db.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    releases = db.scalars(select(ContentRelease).where(
        ContentRelease.course_id == course.id,
    ).order_by(ContentRelease.created_at.desc(), ContentRelease.id.desc())).all()
    transitions = db.scalars(select(AuditLog).where(
        AuditLog.entity_type == "course",
        AuditLog.entity_id == str(course.id),
        AuditLog.action.like("course.release.%"),
    ).order_by(AuditLog.created_at.desc(), AuditLog.id.desc())).all()
    return {
        "course_id": course.id,
        "current_version": course.current_version,
        "current_status": course.status,
        "releases": [{
            "id": release.id,
            "version": release.version,
            "status": release.status,
            "release_notes": release.release_notes,
            "manifest": release.manifest,
            "published_by_user_id": release.published_by_user_id,
            "published_at": release.published_at,
            "created_at": release.created_at,
        } for release in releases],
        "transitions": [{
            "id": transition.id,
            "decision": transition.action.removeprefix("course.release."),
            "actor_user_id": transition.actor_user_id,
            "details": transition.details,
            "created_at": transition.created_at,
        } for transition in transitions],
    }


@router.post("/content/releases/{course_id}")
def decide_content_release(
    course_id: int,
    decision: str = Form(...),
    notes: str = Form(""),
    db: Session = Depends(get_db),
    actor: User = Depends(require_content_staff),
):
    """Move a course through preview, published, withdrawn, or rollback states."""
    course = db.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    decision = decision.strip().lower()
    if decision not in {"preview", "published", "withdrawn", "rollback"}:
        raise HTTPException(status_code=422, detail="Unsupported release decision")
    if decision in {"preview", "published"}:
        blockers = _course_release_blockers(db, course)
        if blockers:
            raise HTTPException(status_code=409, detail={
                "message": "Course is not release-ready",
                "blockers": blockers,
            })
    released: ContentRelease | None = None
    if decision == "preview":
        course.status = "student_preview"
    elif decision == "published":
        # publishing must record *what* was published, not only that it was. Without a
        # manifest a rollback could only restore a version number, while the lessons and
        # items under it had already moved on.
        try:
            released = publish_release(db, actor, course, notes.strip())
        except ReleaseError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        course.status = "published"
    elif decision == "withdrawn":
        course.status = "withdrawn"
        for row in db.scalars(select(ContentRelease).where(
            ContentRelease.course_id == course.id,
            ContentRelease.status == "published",
        )).all():
            row.status = "withdrawn"
    else:
        try:
            released = rollback_release(db, actor, course)
        except ReleaseError:
            # courses released before manifests existed have only version history to fall back on
            previous = db.scalar(select(CourseVersion).where(
                CourseVersion.course_id == course.id,
                CourseVersion.version < course.current_version,
            ).order_by(CourseVersion.version.desc()))
            if not previous:
                raise HTTPException(status_code=409, detail="No prior course version is available for rollback")
            course.current_version = previous.version
        course.status = "student_preview"
    version = db.scalar(select(CourseVersion).where(
        CourseVersion.course_id == course.id,
        CourseVersion.version == course.current_version,
    ))
    if version:
        version.review_status = "released" if decision in {"preview", "published"} else decision
    _audit(db, actor, f"course.release.{decision}", "course", course.id,
           version=course.current_version, notes=notes.strip())
    db.commit()
    return {
        "course_id": course.id,
        "status": course.status,
        "version": course.current_version,
        "decision": decision,
        "release": {
            "id": released.id, "version": released.version, "status": released.status,
            "digest": (released.manifest or {}).get("digest"),
            "counts": (released.manifest or {}).get("counts"),
        } if released is not None else None,
        "blockers": _course_release_blockers(db, course) if course.status not in {"published", "student_preview"} else [],
    }


@router.get("/content/lessons/{lesson_id}/versions/diff")
def lesson_version_diff(
    lesson_id: int,
    from_version: int = Query(..., ge=1),
    to_version: int = Query(..., ge=1),
    db: Session = Depends(get_db),
    actor: User = Depends(require_content_staff),
):
    """Return a review-friendly, immutable diff between two lesson versions."""
    lesson = db.get(Lesson, lesson_id)
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")
    versions = db.scalars(select(LessonVersion).where(
        LessonVersion.lesson_id == lesson.id,
        LessonVersion.version.in_([from_version, to_version]),
    )).all()
    by_version = {row.version: row for row in versions}
    if from_version not in by_version or to_version not in by_version:
        raise HTTPException(status_code=404, detail="Requested lesson version not found")
    before, after = by_version[from_version], by_version[to_version]
    before_blocks = before.content or []
    after_blocks = after.content or []
    changed = []
    for index in range(max(len(before_blocks), len(after_blocks))):
        old = before_blocks[index] if index < len(before_blocks) else None
        new = after_blocks[index] if index < len(after_blocks) else None
        if old != new:
            changed.append({"position": index + 1, "before": old, "after": new})
    return {
        "lesson_id": lesson.id,
        "title": lesson.title,
        "from_version": from_version,
        "to_version": to_version,
        "changed_blocks": changed,
        "citations_added": [item for item in (after.citations or []) if item not in (before.citations or [])],
        "citations_removed": [item for item in (before.citations or []) if item not in (after.citations or [])],
        "claim_ids_added": [item for item in (after.claim_ids or []) if item not in (before.claim_ids or [])],
        "claim_ids_removed": [item for item in (before.claim_ids or []) if item not in (after.claim_ids or [])],
    }


@router.post("/content/lessons/media-enrich")
def enrich_lessons_with_grounded_media(
    event_id: int | None = Form(default=None),
    db: Session = Depends(get_db),
    actor: User = Depends(require_content_staff),
):
    """Add approved video/specimen media without mutating attempted versions.

    Published lessons receive a new editor-review version; draft lessons can
    be composed in place. No URL or image is accepted from the model itself.
    """
    query = select(Lesson).order_by(Lesson.event_id, Lesson.sequence, Lesson.id)
    if event_id is not None:
        if not db.get(Event, event_id):
            raise HTTPException(status_code=404, detail="Event not found")
        query = query.where(Lesson.event_id == event_id)
    lessons = db.scalars(query).all()
    changed, versioned = [], []
    for lesson in lessons:
        version = db.scalar(select(LessonVersion).where(
            LessonVersion.lesson_id == lesson.id,
            LessonVersion.version == lesson.current_version,
        ))
        event = db.get(Event, lesson.event_id)
        if not version or not event:
            continue
        composed = compose_multimedia_blocks(db, event, version.content or [])
        if composed == (version.content or []):
            continue
        if lesson.status in {"published", "student_preview"} or version.review_status in {"published", "released", "sme_approved"}:
            next_version = db.scalar(select(func.max(LessonVersion.version)).where(
                LessonVersion.lesson_id == lesson.id,
            )) or lesson.current_version
            next_version += 1
            db.add(LessonVersion(
                lesson_id=lesson.id, version=next_version, content=composed,
                citations=version.citations, claim_ids=version.claim_ids,
                review_status="editor_review",
            ))
            lesson.current_version = next_version
            lesson.status = "draft"
            versioned.append(lesson.id)
        else:
            version.content = composed
            version.review_status = "editor_review"
        changed.append(lesson.id)
        _audit(db, actor, "lesson.media_enrich", "lesson", lesson.id,
               version=lesson.current_version, media_types=[block.get("type") for block in composed if block.get("type") in {"video", "image_gallery"}])
    db.commit()
    return {"changed_lessons": changed, "new_versions": versioned, "count": len(changed)}


@router.get("/events/{event_id}/materials")
def list_event_materials(
    event_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    """List the downloaded reference materials (rules, handouts, sample tests, …)
    linked to an event, with an excerpt of each one's extracted text."""
    if not db.get(Event, event_id):
        raise HTTPException(status_code=404, detail="Event not found")
    mappings = db.scalars(select(EventSourceMap).where(
        EventSourceMap.event_id == event_id,
    ).order_by(EventSourceMap.purpose, EventSourceMap.id)).all()
    guided_lessons = {}
    lessons = db.scalars(select(Lesson).where(Lesson.event_id == event_id, Lesson.status == 'published')).all()
    versions = sv.current_lesson_versions(db, lessons)
    for lesson in sv.visible_lessons(db, user, lessons, versions):
        version = versions.get(lesson.id)
        lesson_blocks = version.content if version else []
        for block in lesson_blocks:
            if block.get('type') == 'video' and block.get('transcript_source'):
                guided_lessons[block['transcript_source']] = dict(
                    id=lesson.id, title=lesson.title, summary=lesson.summary,
                    estimated_minutes=lesson.estimated_minutes,
                    checkpoint_count=sum(item.get('type') == 'checkpoint' for item in lesson_blocks))
    mappings = [m for m in mappings if m.purpose not in WITHHELD_MATERIAL_PURPOSES]
    sources = {s.id:s for s in db.scalars(select(Source).where(
        Source.id.in_({m.source_id for m in mappings}), Source.approved.is_(True)))}
    # Rank by the original timestamp + id ordering; do not assume insertion order is time order.
    ranked = select(SourceSnapshot.id, func.row_number().over(
        partition_by=SourceSnapshot.source_id,
        order_by=(SourceSnapshot.created_at.desc(), SourceSnapshot.id.desc())).label('rn')
    ).where(SourceSnapshot.source_id.in_(sources)).subquery()
    text_value = func.coalesce(SourceSnapshot.extracted_text, '')
    snapshots = {r.source_id:r for r in db.execute(select(
        SourceSnapshot.id, SourceSnapshot.source_id, SourceSnapshot.content_type, SourceSnapshot.byte_count,
        func.substr(text_value, 1, 1200).label('excerpt'), func.length(text_value).label('text_chars'))
        .join(ranked, ranked.c.id == SourceSnapshot.id).where(ranked.c.rn == 1))} if sources else {}
    # Preserve Python's Unicode whitespace semantics even for an unusual long blank prefix.
    ambiguous = [r.id for r in snapshots.values() if r.text_chars > 1200 and not r.excerpt.strip()]
    remaining_text = dict(db.execute(select(SourceSnapshot.id, SourceSnapshot.extracted_text).where(
        SourceSnapshot.id.in_(ambiguous))).all()) if ambiguous else {}
    artifacts = {}
    if snapshots:
        for artifact in db.execute(select(RawArtifact.id, RawArtifact.snapshot_id,
                RawArtifact.detected_media_type, RawArtifact.byte_count).where(
                RawArtifact.snapshot_id.in_([r.id for r in snapshots.values()])).order_by(RawArtifact.id)):
            artifacts.setdefault(artifact.snapshot_id, artifact)
    materials = []
    for mapping in mappings:
        source = sources.get(mapping.source_id)
        if source is None:
            continue
        snapshot = snapshots.get(source.id)
        artifact = artifacts.get(snapshot.id) if snapshot else None
        excerpt = snapshot.excerpt if snapshot else ''
        has_text = bool((remaining_text.get(snapshot.id) if snapshot and snapshot.id in remaining_text else excerpt or '').strip())
        materials.append({
            'source_id':source.id, 'title':source.title, 'url':_public_material_url(source.url),
            'purpose':mapping.purpose, 'publisher':source.publisher,
            'content_type':snapshot.content_type if snapshot else '',
            'media_type':artifact.detected_media_type if artifact else '',
            'byte_count':artifact.byte_count if artifact else snapshot.byte_count if snapshot else 0,
            'text_chars':snapshot.text_chars if snapshot else 0, 'excerpt':excerpt,
            'has_text':has_text, 'fetched_at':source.last_successful_crawl_at,
            'guided_lesson':guided_lessons.get(source.id),
        })
    return {
        "event_id": event_id,
        "material_count": len(materials),
        "materials": materials,
    }


@router.post("/content/intake/imports")
def submit_content_import(
    url: str = Form(...),
    event_id: int | None = Form(default=None),
    rights_attestation: str = Form(default=""),
    title: str = Form(default=""),
    db: Session = Depends(get_db),
    user: User = Depends(require_content_staff),
):
    """Queue a URL/YouTube transcript import into the same quarantined path.

    Import extraction is allowed only for staff review; the source remains
    unapproved and invisible to students until the normal review endpoint is
    used. The worker fetches captions only for YouTube and never downloads the
    video itself.
    """
    parsed = urlparse(url.strip())
    if parsed.scheme != "https" or not parsed.hostname:
        raise HTTPException(status_code=422, detail="Imports require a public HTTPS URL")
    if len(rights_attestation.strip()) < 10:
        raise HTTPException(status_code=422, detail="Rights/ownership attestation is required")
    if event_id is not None and not db.get(Event, event_id):
        raise HTTPException(status_code=404, detail="Event not found")
    canonical = url.strip().rstrip("/")
    source = db.scalar(select(Source).where(Source.url == canonical))
    if source:
        job = enqueue_job(db, "ingest_source", {"source_id": source.id}, actor_user_id=user.id)
        return {"source_id": source.id, "job_id": job.id, "status": "queued", "deduplicated": True}
    source = Source(
        url=canonical,
        title=title.strip() or canonical,
        publisher=parsed.hostname or "",
        rights_status=RightsStatus.QUARANTINED.value,
        license_name="pending_review",
        metadata_json={"origin_type": "url_import", "imported_by": user.id, "youtube": bool(youtube_video_id(canonical))},
        approved=False,
        crawl_status="queued",
    )
    db.add(source)
    db.flush()
    if event_id is not None:
        db.add(EventSourceMap(
            event_id=event_id, source_id=source.id, purpose="submitted_material",
            source_tier=0, required=False, required_artifact_types=["youtube_transcript" if youtube_video_id(canonical) else "url"],
            source_universe_version="import-v1", freshness_minutes=0, reviewed=False,
            notes="Imported through Content Studio; pending extraction, rights, and topic review",
        ))
    source.metadata_json = {**(source.metadata_json or {}), "rights_attestation": rights_attestation.strip()}
    job = enqueue_job(db, "ingest_source", {"source_id": source.id}, actor_user_id=user.id)
    _audit(db, user, "content.import.received", "source", source.id, job_id=job.id, event_id=event_id)
    db.commit()
    return {"source_id": source.id, "job_id": job.id, "status": "queued", "deduplicated": False}


@router.get("/content/intake/imports")
def list_content_imports(
    db: Session = Depends(get_db),
    user: User = Depends(require_content_staff),
):
    """List URL/YouTube imports alongside file submissions in the staff inbox."""
    sources = db.scalars(select(Source).where(
        Source.metadata_json["origin_type"].as_string() == "url_import"
    ).order_by(Source.created_at.desc()).limit(200)).all()
    rows = []
    for source in sources:
        snapshot = db.scalar(select(SourceSnapshot).where(
            SourceSnapshot.source_id == source.id,
        ).order_by(SourceSnapshot.created_at.desc(), SourceSnapshot.id.desc()))
        mapping = db.scalar(select(EventSourceMap).where(EventSourceMap.source_id == source.id).order_by(EventSourceMap.id.desc()))
        metadata = source.metadata_json or {}
        rows.append({
            "id": source.id, "source_id": source.id, "url": source.url, "title": source.title,
            "event_id": mapping.event_id if mapping else None, "status": "accepted" if source.approved else "needs_review",
            "approved": source.approved, "text_chars": len(snapshot.extracted_text or "") if snapshot else 0,
            "snapshot_id": snapshot.id if snapshot else None, "metadata": metadata,
        })
    return rows


@router.post("/content/intake/process-next")
def process_next_content_intake_job(
    db: Session = Depends(get_db),
    actor: User = Depends(require_content_staff),
):
    """Process one queued intake job when no separate worker is running."""
    job = run_next_job(db)
    if not job:
        return {"ran": False}
    return {"ran": True, "id": job.id, "job_type": job.job_type, "status": job.status,
            "result": job.result, "error": job.error}


@router.post("/content/intake/imports/{source_id}/review")
def review_content_import(
    source_id: int,
    decision: str = Form(...),
    rights_status: str = Form(default=RightsStatus.DERIVATIVE_GENERATION_ALLOWED.value),
    event_id: int | None = Form(default=None),
    notes: str = Form(default=""),
    db: Session = Depends(get_db),
    actor: User = Depends(require_admin),
):
    source = db.get(Source, source_id)
    if not source or (source.metadata_json or {}).get("origin_type") != "url_import":
        raise HTTPException(status_code=404, detail="Imported source not found")
    snapshot = db.scalar(select(SourceSnapshot).where(SourceSnapshot.source_id == source.id).order_by(SourceSnapshot.id.desc()))
    if not snapshot:
        raise HTTPException(status_code=409, detail="Import has not completed extraction")
    if decision not in {"accepted", "rejected"}:
        raise HTTPException(status_code=422, detail="Decision must be accepted or rejected")
    if decision == "accepted":
        valid_rights = {status.value for status in RightsStatus}
        if rights_status not in valid_rights or rights_status in {RightsStatus.BLOCKED.value, RightsStatus.QUARANTINED.value}:
            raise HTTPException(status_code=422, detail="Accepted imports require a non-quarantined rights status")
        source.rights_status = rights_status
        source.license_name = "staff-reviewed import"
        source.approved = True
        if event_id is not None:
            if not db.get(Event, event_id):
                raise HTTPException(status_code=404, detail="Event not found")
            mapping = db.scalar(select(EventSourceMap).where(
                EventSourceMap.source_id == source.id, EventSourceMap.purpose == "submitted_material",
            ))
            if mapping:
                mapping.event_id = event_id
                mapping.reviewed = True
                mapping.reviewed_by_user_id = actor.id
                mapping.notes = notes.strip() or "Accepted in Content Studio"
            else:
                db.add(EventSourceMap(
                    event_id=event_id, source_id=source.id, purpose="submitted_material", source_tier=0,
                    required=False, required_artifact_types=["url"], source_universe_version="import-v1",
                    freshness_minutes=0, reviewed=True, reviewed_by_user_id=actor.id,
                    notes=notes.strip() or "Accepted in Content Studio",
                ))
        else:
            mapping = db.scalar(select(EventSourceMap).where(EventSourceMap.source_id == source.id).order_by(EventSourceMap.id.desc()))
            if mapping:
                mapping.reviewed = True
                mapping.reviewed_by_user_id = actor.id
    else:
        source.rights_status = RightsStatus.BLOCKED.value
        source.approved = False
    source.metadata_json = {**(source.metadata_json or {}), "review_decision": decision, "review_notes": notes.strip(), "reviewed_by": actor.id}
    _audit(db, actor, f"content.import.{decision}", "source", source.id, notes=notes.strip())
    db.commit()
    return {"source_id": source.id, "status": decision, "source_approved": source.approved}


@router.post("/content/intake/uploads")
async def submit_content_upload(
    file: UploadFile = File(...),
    event_id: int | None = Form(default=None),
    rights_attestation: str = Form(default=""),
    db: Session = Depends(get_db),
    user: User = Depends(require_content_staff),
):
    """Accept an artifact into quarantine; extraction runs asynchronously."""
    if len(rights_attestation.strip()) < 10:
        raise HTTPException(status_code=422, detail="Rights/ownership attestation is required")
    if event_id is not None and not db.get(Event, event_id):
        raise HTTPException(status_code=404, detail="Event not found")
    content = await file.read()
    if len(content) > 25_000_000:
        raise HTTPException(status_code=413, detail="Upload exceeds the 25 MB safety limit")
    try:
        artifact = store_raw_artifact(content, file.content_type or "application/octet-stream")
    except ArtifactError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    existing = db.scalar(select(UploadSubmission).where(UploadSubmission.sha256 == artifact["content_hash"]))
    if existing:
        return {"upload_id": existing.id, "status": existing.status, "deduplicated": True}
    upload = UploadSubmission(
        uploader_user_id=user.id, event_id=event_id, filename=file.filename or "uploaded-material",
        declared_media_type=artifact["detected_media_type"], artifact_key=artifact["storage_key"],
        sha256=artifact["content_hash"], byte_count=artifact["byte_count"],
        rights_attestation=rights_attestation.strip(), status="received",
    )
    db.add(upload)
    db.flush()
    run = IngestionRun(upload_id=upload.id, stage="received", status="queued")
    db.add(run)
    db.commit()
    db.refresh(upload)
    db.refresh(run)
    enqueue_job(db, "ingest_upload", {"ingestion_run_id": run.id}, actor_user_id=user.id)
    _audit(db, user, "content.upload.received", "upload_submission", upload.id, ingestion_run_id=run.id)
    db.commit()
    return {"upload_id": upload.id, "ingestion_run_id": run.id, "status": upload.status, "deduplicated": False}


@router.post("/content/intake/uploads/resumable")
def start_resumable_content_upload(
    filename: str = Form(...),
    media_type: str = Form(default="application/octet-stream"),
    total_bytes: int = Form(...),
    event_id: int | None = Form(default=None),
    rights_attestation: str = Form(default=""),
    db: Session = Depends(get_db),
    user: User = Depends(require_content_staff),
):
    """Create a durable chunk session; chunks may be retried independently."""
    if total_bytes <= 0 or total_bytes > 25_000_000:
        raise HTTPException(status_code=422, detail="total_bytes must be between 1 byte and 25 MB")
    if len(rights_attestation.strip()) < 10:
        raise HTTPException(status_code=422, detail="Rights/ownership attestation is required")
    if event_id is not None and not db.get(Event, event_id):
        raise HTTPException(status_code=404, detail="Event not found")
    upload = UploadSubmission(
        uploader_user_id=user.id, event_id=event_id, filename=filename.strip() or "resumable-material",
        declared_media_type=media_type, artifact_key="", sha256=f"pending-{secrets.token_hex(24)}",
        byte_count=total_bytes, rights_attestation=rights_attestation.strip(), status="uploading",
    )
    db.add(upload)
    db.commit()
    db.refresh(upload)
    chunk_size = 1_000_000
    return {"upload_id": upload.id, "chunk_size": chunk_size, "total_chunks": math.ceil(total_bytes / chunk_size), "status": upload.status}


@router.put("/content/intake/uploads/{upload_id}/chunks/{chunk_index}")
async def upload_content_chunk(
    upload_id: int,
    chunk_index: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(require_content_staff),
):
    upload = db.get(UploadSubmission, upload_id)
    if not upload or upload.uploader_user_id != user.id:
        raise HTTPException(status_code=404, detail="Resumable upload not found")
    if upload.status != "uploading":
        raise HTTPException(status_code=409, detail="Upload is not accepting chunks")
    if chunk_index < 0:
        raise HTTPException(status_code=422, detail="chunk_index must be non-negative")
    content = await file.read()
    if not content or len(content) > 1_100_000:
        raise HTTPException(status_code=413, detail="Chunk must be between 1 byte and 1.1 MB")
    digest = hashlib.sha256(content).hexdigest()
    existing = db.scalar(select(UploadChunk).where(UploadChunk.upload_id == upload.id, UploadChunk.chunk_index == chunk_index))
    if existing:
        if existing.content_hash != digest:
            raise HTTPException(status_code=409, detail="Chunk index already exists with a different checksum")
        return {"upload_id": upload.id, "chunk_index": chunk_index, "deduplicated": True, "byte_count": existing.byte_count}
    try:
        artifact = store_raw_artifact(content, "application/octet-stream")
    except ArtifactError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    db.add(UploadChunk(upload_id=upload.id, chunk_index=chunk_index, artifact_key=artifact["storage_key"], content_hash=digest, byte_count=len(content)))
    db.commit()
    return {"upload_id": upload.id, "chunk_index": chunk_index, "deduplicated": False, "byte_count": len(content)}


@router.post("/content/intake/uploads/{upload_id}/complete")
def complete_resumable_content_upload(
    upload_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_content_staff),
):
    upload = db.get(UploadSubmission, upload_id)
    if not upload or upload.uploader_user_id != user.id:
        raise HTTPException(status_code=404, detail="Resumable upload not found")
    if upload.status != "uploading":
        run = db.scalar(select(IngestionRun).where(IngestionRun.upload_id == upload.id).order_by(IngestionRun.id.desc()))
        if run:
            return {"upload_id": upload.id, "ingestion_run_id": run.id, "status": upload.status, "byte_count": upload.byte_count, "deduplicated": True}
        raise HTTPException(status_code=409, detail="Upload is not awaiting completion")
    chunks = db.scalars(select(UploadChunk).where(UploadChunk.upload_id == upload.id).order_by(UploadChunk.chunk_index)).all()
    expected = math.ceil(upload.byte_count / 1_000_000)
    if len(chunks) != expected or [chunk.chunk_index for chunk in chunks] != list(range(expected)):
        raise HTTPException(status_code=409, detail={"message": "Upload is missing chunks", "received": [chunk.chunk_index for chunk in chunks], "expected": expected})
    try:
        content = b"".join(read_raw_artifact(chunk.artifact_key) for chunk in chunks)
        if len(content) != upload.byte_count:
            raise ArtifactError("Assembled upload size does not match total_bytes")
        artifact = store_raw_artifact(content, upload.declared_media_type)
    except ArtifactError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    upload.artifact_key = artifact["storage_key"]
    upload.sha256 = artifact["content_hash"]
    upload.status = "received"
    run = IngestionRun(upload_id=upload.id, stage="received", status="queued")
    db.add(run)
    db.flush()
    job = enqueue_job(db, "ingest_upload", {"ingestion_run_id": run.id}, actor_user_id=user.id)
    _audit(db, user, "content.upload.resumable_completed", "upload_submission", upload.id, ingestion_run_id=run.id, job_id=job.id)
    db.commit()
    return {"upload_id": upload.id, "ingestion_run_id": run.id, "job_id": job.id, "status": upload.status, "byte_count": upload.byte_count}


@router.get("/content/intake/uploads")
def list_content_uploads(
    status: str | None = Query(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(require_content_staff),
):
    query = select(UploadSubmission).order_by(UploadSubmission.created_at.desc())
    if status:
        query = query.where(UploadSubmission.status == status)
    rows = db.scalars(query.limit(200)).all()
    runs = {run.upload_id: run for run in db.scalars(select(IngestionRun).where(
        IngestionRun.upload_id.in_([row.id for row in rows])
    )).all()} if rows else {}
    assets = {asset.upload_id: asset for asset in db.scalars(select(ExtractionAsset).where(
        ExtractionAsset.upload_id.in_([row.id for row in rows])
    )).all()} if rows else {}
    return [{
        "id": row.id, "filename": row.filename, "event_id": row.event_id,
        "status": row.status, "sha256": row.sha256, "byte_count": row.byte_count,
        "created_at": row.created_at,
        "ingestion": ({"id": runs[row.id].id, "stage": runs[row.id].stage,
                       "status": runs[row.id].status, "diagnostics": runs[row.id].diagnostics_json,
                       "source_id": runs[row.id].source_id,
                       "extraction": ({"page_count": assets[row.id].page_count, "text_chars": assets[row.id].text_chars,
                                       "status": assets[row.id].status, "version": assets[row.id].extraction_version,
                                       "diagnostics": assets[row.id].diagnostics_json} if row.id in assets else None),
                       } if row.id in runs else None),
    } for row in rows]


@router.get("/content/intake/sources/{source_id}")
def get_intake_source_detail(
    source_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_content_staff),
):
    """Source-review payload with stable passage locators for the split-pane editor."""
    source = db.get(Source, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    snapshots = db.scalars(select(SourceSnapshot).where(SourceSnapshot.source_id == source.id).order_by(SourceSnapshot.created_at.desc(), SourceSnapshot.id.desc())).all()
    snapshot = snapshots[0] if snapshots else None
    passages = db.scalars(select(SourcePassage).where(
        SourcePassage.source_id == source.id,
        SourcePassage.source_snapshot_id == snapshot.id if snapshot else False,
    ).order_by(SourcePassage.sequence, SourcePassage.id)).all() if snapshot else []
    mappings = db.scalars(select(EventSourceMap).where(EventSourceMap.source_id == source.id)).all()
    return {
        "source": {"id": source.id, "title": source.title, "url": source.url, "publisher": source.publisher, "approved": source.approved, "rights_status": source.rights_status, "metadata": source.metadata_json},
        "snapshot": {"id": snapshot.id, "content_hash": snapshot.content_hash, "content_type": snapshot.content_type, "created_at": snapshot.created_at, "metadata": snapshot.metadata_json} if snapshot else None,
        "passages": [{"id": passage.id, "sequence": passage.sequence, "locator": passage.locator, "heading": passage.heading, "passage_type": passage.passage_type, "text": passage.text, "content_hash": passage.content_hash} for passage in passages],
        "mappings": [{"event_id": mapping.event_id, "purpose": mapping.purpose, "reviewed": mapping.reviewed, "notes": mapping.notes} for mapping in mappings],
    }


@router.post("/content/intake/uploads/{upload_id}/review")
def review_content_upload(
    upload_id: int,
    decision: str = Form(...),
    rights_status: str = Form(default=RightsStatus.DERIVATIVE_GENERATION_ALLOWED.value),
    notes: str = Form(default=""),
    event_id: int | None = Form(default=None),
    student_user_id: int | None = Form(default=None),
    team_id: int | None = Form(default=None),
    db: Session = Depends(get_db),
    actor: User = Depends(require_admin),
):
    """Accept or reject an extracted upload before any grounded authoring."""
    upload = db.get(UploadSubmission, upload_id)
    if not upload:
        raise HTTPException(status_code=404, detail="Upload not found")
    run = db.scalar(select(IngestionRun).where(IngestionRun.upload_id == upload.id).order_by(IngestionRun.id.desc()))
    if not run or not run.source_id:
        raise HTTPException(status_code=409, detail="Upload has not completed extraction")
    if decision not in {"accepted", "rejected"}:
        raise HTTPException(status_code=422, detail="Decision must be accepted or rejected")
    source = db.get(Source, run.source_id)
    if decision == "accepted":
        valid_rights = {status.value for status in RightsStatus}
        if rights_status not in valid_rights or rights_status in {RightsStatus.BLOCKED.value, RightsStatus.QUARANTINED.value}:
            raise HTTPException(status_code=422, detail="Accepted uploads require a non-quarantined rights status")
        source.rights_status = rights_status
        source.license_name = "staff-reviewed upload"
        source.approved = True
        upload.status = "accepted"
        if event_id is not None:
            if not db.get(Event, event_id):
                raise HTTPException(status_code=404, detail="Event not found")
            upload.event_id = event_id
        if student_user_id is not None:
            student = db.get(User, student_user_id)
            if not student or student.role != "student":
                raise HTTPException(status_code=422, detail="student_user_id must reference an active student")
            share = db.scalar(select(ParentMaterialShare).where(ParentMaterialShare.upload_id == upload.id))
            if share:
                if team_id is not None:
                    team = db.get(Team, team_id)
                    if not team:
                        raise HTTPException(status_code=404, detail="Team not found")
                    student_membership = db.scalar(select(TeamMembership).where(
                        TeamMembership.team_id == team.id,
                        TeamMembership.user_id == student.id,
                        TeamMembership.membership_role == "student",
                    ))
                    if not student_membership:
                        raise HTTPException(status_code=422, detail="Student is not a member of the selected team")
                relationship = db.scalar(select(ParentStudentLink).where(
                    ParentStudentLink.parent_user_id == share.parent_user_id,
                    ParentStudentLink.student_user_id == student.id,
                    ParentStudentLink.status == "approved",
                    *(tuple() if team_id is None else (ParentStudentLink.team_id == team_id,)),
                ))
                if not relationship:
                    raise HTTPException(status_code=403, detail="Parent/student relationship must be approved for the selected team before assignment")
                share.student_user_id = student.id
                share.team_id = team_id or relationship.team_id
        if upload.event_id:
            mapping = db.scalar(select(EventSourceMap).where(
                EventSourceMap.event_id == upload.event_id,
                EventSourceMap.source_id == source.id,
                EventSourceMap.purpose == "submitted_material",
            ))
            if mapping:
                mapping.reviewed = True
                mapping.reviewed_by_user_id = actor.id
                mapping.notes = notes.strip() or "Accepted in Content Studio"
            else:
                db.add(EventSourceMap(
                    event_id=upload.event_id, source_id=source.id, purpose="submitted_material",
                    source_tier=0, required=False, required_artifact_types=[upload.declared_media_type],
                    source_universe_version="upload-v1", freshness_minutes=0, reviewed=True,
                    reviewed_by_user_id=actor.id, notes=notes.strip() or "Accepted in Content Studio",
                ))
    else:
        source.rights_status = RightsStatus.BLOCKED.value
        source.approved = False
        upload.status = "rejected"
    run.stage = "ready_for_authoring" if decision == "accepted" else "withdrawn"
    # "Accept for authoring" used to approve the source and stop. Nothing extracted claims from
    # it and nothing authored anything, so an accepted upload produced no lesson and the button
    # named the one thing it did not do. Accepting now queues the two steps that turn material
    # into a lesson: claims first, because authoring grounds in them, then the lesson pass for
    # the event this material was filed under.
    queued_jobs: list[int] = []
    if decision == "accepted":
        claim_job = enqueue_job(db, "extract_claims", {"source_id": source.id, "limit": 24},
                                actor_user_id=actor.id)
        queued_jobs.append(claim_job.id)
        if upload.event_id:
            author_job = enqueue_job(db, "author_event_lessons", {"event_id": upload.event_id},
                                     actor_user_id=actor.id)
            queued_jobs.append(author_job.id)
    run.diagnostics_json = {**(run.diagnostics_json or {}), "review_decision": decision, "review_notes": notes.strip(), "reviewed_by": actor.id}
    _audit(db, actor, f"content.upload.{decision}", "upload_submission", upload.id, source_id=source.id, notes=notes.strip())
    db.commit()
    return {"upload_id": upload.id, "source_id": source.id, "status": upload.status,
            "source_approved": source.approved, "rights_status": source.rights_status,
            "queued_jobs": queued_jobs,
            # An accepted upload with no event cannot be authored against anything, and saying
            # so here is better than leaving the reviewer to wonder where the lesson went.
            "needs_event": decision == "accepted" and not upload.event_id}


@router.post("/parent/materials")
async def parent_submit_material(
    file: UploadFile = File(...),
    rights_attestation: str = Form(default=""),
    team_id: int | None = Form(default=None),
    db: Session = Depends(get_db),
    parent: User = Depends(require_parent),
):
    """Parent contribution endpoint: no event assignment and no publication authority."""
    if len(rights_attestation.strip()) < 10:
        raise HTTPException(status_code=422, detail="Rights/ownership attestation is required")
    if team_id is not None:
        team = db.get(Team, team_id)
        membership = db.scalar(select(TeamMembership).where(
            TeamMembership.team_id == team_id,
            TeamMembership.user_id == parent.id,
            TeamMembership.membership_role == "parent",
        )) if team else None
        if not team or not membership:
            raise HTTPException(status_code=403, detail="Parent must be an approved member of the selected team")
    content = await file.read()
    if len(content) > 25_000_000:
        raise HTTPException(status_code=413, detail="Upload exceeds the 25 MB safety limit")
    try:
        artifact = store_raw_artifact(content, file.content_type or "application/octet-stream")
    except ArtifactError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    existing = db.scalar(select(UploadSubmission).where(
        UploadSubmission.sha256 == artifact["content_hash"],
        UploadSubmission.uploader_user_id == parent.id,
    ))
    if existing:
        return {"upload_id": existing.id, "status": existing.status, "deduplicated": True}
    upload = UploadSubmission(
        uploader_user_id=parent.id, filename=file.filename or "parent-material",
        declared_media_type=artifact["detected_media_type"], artifact_key=artifact["storage_key"],
        sha256=artifact["content_hash"], byte_count=artifact["byte_count"],
        rights_attestation=rights_attestation.strip(), status="received",
    )
    db.add(upload)
    db.flush()
    db.add(ParentMaterialShare(upload_id=upload.id, parent_user_id=parent.id, team_id=team_id))
    db.add(IngestionRun(upload_id=upload.id, stage="received", status="queued"))
    db.commit()
    db.refresh(upload)
    run = db.scalar(select(IngestionRun).where(IngestionRun.upload_id == upload.id).order_by(IngestionRun.id.desc()))
    enqueue_job(db, "ingest_upload", {"ingestion_run_id": run.id}, actor_user_id=parent.id)
    _audit(db, parent, "parent.material.received", "upload_submission", upload.id, private_scope="parent")
    db.commit()
    return {"upload_id": upload.id, "ingestion_run_id": run.id, "status": upload.status, "deduplicated": False}


@router.get("/parent/materials")
def parent_list_materials(
    db: Session = Depends(get_db),
    parent: User = Depends(require_parent),
):
    rows = db.scalars(select(UploadSubmission).join(
        ParentMaterialShare, ParentMaterialShare.upload_id == UploadSubmission.id,
    ).where(ParentMaterialShare.parent_user_id == parent.id).order_by(UploadSubmission.created_at.desc())).all()
    runs = {run.upload_id: run for run in db.scalars(select(IngestionRun).where(
        IngestionRun.upload_id.in_([row.id for row in rows])
    )).all()} if rows else {}
    return [{"id": row.id, "filename": row.filename, "status": row.status,
             "created_at": row.created_at, "ingestion_stage": runs[row.id].stage if row.id in runs else "received",
             "message": "Private contribution; staff review is required."} for row in rows]


@router.post("/parent/relationships")
def parent_request_relationship(
    student_email: str = Form(...),
    notes: str = Form(default=""),
    team_id: int | None = Form(default=None),
    db: Session = Depends(get_db),
    parent: User = Depends(require_parent),
):
    student = db.scalar(select(User).where(User.email == student_email.strip().lower(), User.role == "student"))
    if not student:
        raise HTTPException(status_code=404, detail="Student account not found")
    if student.id == parent.id:
        raise HTTPException(status_code=422, detail="A parent account cannot link to itself")
    if team_id is not None:
        parent_membership = db.scalar(select(TeamMembership).where(
            TeamMembership.team_id == team_id, TeamMembership.user_id == parent.id,
            TeamMembership.membership_role == "parent",
        ))
        student_membership = db.scalar(select(TeamMembership).where(
            TeamMembership.team_id == team_id, TeamMembership.user_id == student.id,
            TeamMembership.membership_role == "student",
        ))
        if not parent_membership or not student_membership:
            raise HTTPException(status_code=403, detail="Both parent and student must belong to the selected team")
    link = db.scalar(select(ParentStudentLink).where(
        ParentStudentLink.parent_user_id == parent.id, ParentStudentLink.student_user_id == student.id,
    ))
    if link:
        return {"relationship_id": link.id, "status": link.status, "deduplicated": True}
    link = ParentStudentLink(parent_user_id=parent.id, student_user_id=student.id, team_id=team_id, notes=notes.strip())
    db.add(link)
    db.flush()
    _audit(db, parent, "parent.relationship.requested", "parent_student_link", link.id, student_user_id=student.id, team_id=team_id)
    db.commit()
    return {"relationship_id": link.id, "status": link.status, "deduplicated": False}


@router.get("/parent/relationships")
def parent_list_relationships(
    db: Session = Depends(get_db),
    parent: User = Depends(require_parent),
):
    links = db.scalars(select(ParentStudentLink).where(ParentStudentLink.parent_user_id == parent.id).order_by(ParentStudentLink.created_at.desc())).all()
    return [{"id": link.id, "student_user_id": link.student_user_id, "team_id": link.team_id, "status": link.status, "scope": link.consent_scope, "notes": link.notes} for link in links]


@router.get("/content/parent-relationships")
def list_parent_relationships(
    status: str | None = Query(default="pending"),
    db: Session = Depends(get_db),
    actor: User = Depends(require_admin),
):
    query = select(ParentStudentLink).order_by(ParentStudentLink.created_at.desc())
    if status:
        query = query.where(ParentStudentLink.status == status)
    links = db.scalars(query.limit(200)).all()
    return [{"id": link.id, "parent_user_id": link.parent_user_id, "student_user_id": link.student_user_id, "team_id": link.team_id, "status": link.status, "notes": link.notes, "created_at": link.created_at} for link in links]


@router.post("/content/parent-relationships/{relationship_id}/review")
def review_parent_relationship(
    relationship_id: int,
    decision: str = Form(...),
    notes: str = Form(default=""),
    db: Session = Depends(get_db),
    actor: User = Depends(require_admin),
):
    link = db.get(ParentStudentLink, relationship_id)
    if not link:
        raise HTTPException(status_code=404, detail="Relationship request not found")
    if decision not in {"approved", "rejected", "revoked"}:
        raise HTTPException(status_code=422, detail="Decision must be approved, rejected, or revoked")
    link.status = decision
    link.approved_by_user_id = actor.id if decision == "approved" else None
    link.approved_at = datetime.now(timezone.utc) if decision == "approved" else None
    link.notes = notes.strip()
    _audit(db, actor, f"parent.relationship.{decision}", "parent_student_link", link.id, student_user_id=link.student_user_id)
    db.commit()
    return {"relationship_id": link.id, "status": link.status}


@router.post("/content/authoring/events/{event_id}/lessons")
def queue_event_lesson_authoring(
    event_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_content_staff),
):
    """Queue a grounded lesson-course draft; drafts are never student-visible."""
    if not db.get(Event, event_id):
        raise HTTPException(status_code=404, detail="Event not found")
    job = enqueue_job(db, "author_event_lessons", {"event_id": event_id}, actor_user_id=user.id)
    _audit(db, user, "content.authoring.queued", "event", event_id, job_id=job.id, output_status="draft")
    db.commit()
    return {"job_id": job.id, "event_id": event_id, "status": "queued", "output_status": "draft"}


@router.get("/materials/{source_id}")
def get_material_text(
    source_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    """Return the full extracted text of a single downloaded material."""
    source = db.get(Source, source_id)
    if source is None:
        raise HTTPException(status_code=404, detail="Material not found")
    if (source.metadata_json or {}).get("role") in WITHHELD_MATERIAL_PURPOSES:
        raise HTTPException(status_code=403, detail="This material is not available")
    snapshot = db.scalar(select(SourceSnapshot).where(
        SourceSnapshot.source_id == source.id,
    ).order_by(SourceSnapshot.created_at.desc(), SourceSnapshot.id.desc()))
    if snapshot is None:
        raise HTTPException(status_code=404, detail="Material has no retained content")
    return {
        "source_id": source.id,
        "title": source.title,
        "url": _public_material_url(source.url),
        "final_url": _public_material_url(snapshot.final_url),
        "content_type": snapshot.content_type,
        "text_chars": len(snapshot.extracted_text or ""),
        "extracted_text": snapshot.extracted_text or "",
        "fetched_at": source.last_successful_crawl_at,
    }


@router.post("/content/feedback")
def submit_student_content_feedback(
    payload: StudentContentFeedbackRequest,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    """Collect preview feedback without making it graded or mastery-bearing."""
    if user.role != "student":
        raise HTTPException(status_code=403, detail="Student feedback is only available to students")
    entity = db.get(Lesson, payload.entity_id) if payload.entity_type == "lesson" else db.get(AssessmentBlueprint, payload.entity_id)
    if not entity:
        raise HTTPException(status_code=404, detail="Preview content not found")
    if payload.entity_type == "lesson":
        event_id = entity.event_id
        course = db.scalar(select(Course).where(Course.event_id == event_id))
        version = db.scalar(select(LessonVersion).where(
            LessonVersion.lesson_id == entity.id,
            LessonVersion.version == entity.current_version,
        ))
        content_version = version.version if version else entity.current_version
    else:
        course = db.get(Course, entity.course_id)
        event_id = course.event_id if course else None
        content_version = entity.version
    if not course or course.status != "student_preview" or not event_id:
        raise HTTPException(status_code=409, detail="Feedback is only available for student preview content")
    row = StudentContentFeedback(
        user_id=user.id, event_id=event_id, course_id=course.id,
        entity_type=payload.entity_type, entity_id=payload.entity_id,
        content_version=content_version, rating=payload.rating,
        category=payload.category, feedback=payload.feedback.strip(),
    )
    db.add(row)
    db.commit()
    return {"saved": True, "feedback_id": row.id, "message": "Thanks — your feedback will help improve this preview."}


@router.get("/content/feedback")
def list_student_content_feedback(
    event_id: int | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_content_staff),
):
    query = select(StudentContentFeedback).order_by(StudentContentFeedback.created_at.desc())
    if event_id:
        query = query.where(StudentContentFeedback.event_id == event_id)
    rows = db.scalars(query.limit(500)).all()
    return [{
        "id": row.id, "event_id": row.event_id, "course_id": row.course_id,
        "entity_type": row.entity_type, "entity_id": row.entity_id,
        "content_version": row.content_version, "rating": row.rating,
        "category": row.category, "feedback": row.feedback,
        "created_at": row.created_at,
    } for row in rows]


@router.post("/lessons/{lesson_id}/start")
def start_lesson(lesson_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    lesson = db.get(Lesson, lesson_id)
    preview_course = db.scalar(select(Course).where(Course.event_id == lesson.event_id)) if lesson else None
    if not lesson or (
        lesson.status not in {"published", "reference"}
        and not (preview_course and preview_course.status == "student_preview")
        and user.role not in {"admin", "editor", "sme", "calibrator"}
    ):
        raise HTTPException(status_code=404, detail="Lesson not found")
    version, progress = _lesson_version_for_user(db, lesson, user)
    if not _lesson_is_student_visible(db, user, lesson, version):
        raise HTTPException(status_code=404, detail="Lesson not found")
    now = datetime.now(timezone.utc)
    if not progress:
        progress = LessonProgress(
            user_id=user.id,
            lesson_id=lesson.id,
            lesson_version=version.version,
            status="in_progress",
            started_at=now,
            last_viewed_at=now,
        )
        db.add(progress)
    else:
        if progress.status == "not_started":
            progress.status = "in_progress"
            progress.started_at = now
        progress.last_viewed_at = now
    _audit(db, user, "lesson.start", "lesson", lesson.id, version=version.version)
    db.commit()
    db.refresh(progress)
    return _lesson_response(lesson, version, progress)


@router.put("/lessons/{lesson_id}/progress")
def save_lesson_progress(
    lesson_id: int,
    payload: LessonProgressRequest,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    lesson = db.get(Lesson, lesson_id)
    preview_course = db.scalar(select(Course).where(Course.event_id == lesson.event_id)) if lesson else None
    if not lesson or (
        lesson.status not in {"published", "reference"}
        and not (preview_course and preview_course.status == "student_preview")
        and user.role not in {"admin", "editor", "sme", "calibrator"}
    ):
        raise HTTPException(status_code=404, detail="Lesson not found")
    version, progress = _lesson_version_for_user(db, lesson, user)
    if not _lesson_is_student_visible(db, user, lesson, version):
        raise HTTPException(status_code=404, detail="Lesson not found")
    if not progress:
        raise HTTPException(status_code=409, detail="Start the lesson before saving progress")
    if payload.current_block >= len(version.content):
        raise HTTPException(status_code=422, detail="Lesson block is out of range")
    valid_ids = {_block_id(block, index) for index, block in enumerate(version.content)}
    completed_ids = list(dict.fromkeys(payload.completed_block_ids))
    if not set(completed_ids).issubset(valid_ids):
        raise HTTPException(status_code=422, detail="Completed lesson block is invalid")
    # Keyed off the raw `id`, this guard simply did not see checkpoints authored without one,
    # so a student could mark those complete without ever answering them.
    checkpoint_ids = set(lesson_blocks.checkpoint_ids(version.content))
    checkpoint_results = progress.checkpoint_results or {}
    invalid_checkpoints = {
        block_id for block_id in completed_ids
        if block_id in checkpoint_ids
        and not (checkpoint_results.get(block_id, {}).get("correct")
                 or checkpoint_results.get(block_id, {}).get("exhausted"))
    }
    if invalid_checkpoints:
        raise HTTPException(
            status_code=422,
            detail="A checkpoint can be completed only after it has been answered",
        )
    progress.current_block = payload.current_block
    progress.completed_block_ids = completed_ids
    progress.last_viewed_at = datetime.now(timezone.utc)
    db.commit()
    return {
        "saved": True,
        "status": progress.status,
        "current_block": progress.current_block,
        "completed_block_ids": progress.completed_block_ids,
    }


@router.get("/lessons/{lesson_id}/videos")
def list_lesson_videos(
    lesson_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    """Watchable video chapters for a lesson.

    Students see only renders that passed post-render QA; content staff can also see
    pending ones so they can check work in context before approving it.
    """
    from app.services import video_library

    lesson = db.get(Lesson, lesson_id)
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")
    staff = user.role in {"admin", "editor", "sme", "calibrator"}
    # Video was gated on `lesson.status` alone while the lesson's own text is gated on review
    # evidence. That is a weaker rule for the same content: a lesson published without review
    # and without the explicit `unreviewed_practice` grandfather would have refused its text
    # and served its video. No lesson is in that state today — the 402 published ones all
    # carry the disposition — so this is a latent inconsistency rather than a live leak, and
    # it is the same shape as the `student_preview` bypass that was live.
    if not _lesson_is_student_visible(db, user, lesson):
        raise HTTPException(status_code=404, detail="Lesson not found")
    try:
        chapters = video_library.lesson_chapters(db, lesson_id, include_pending=staff)
    except Exception as exc:                     # storage misconfigured should not 500 the lesson
        _log.warning("video playback unavailable for lesson %s: %s", lesson_id, str(exc)[:200])
        return {"lesson_id": lesson_id, "chapters": [], "available": False}
    return {"lesson_id": lesson_id, "chapters": chapters, "available": True}


@router.get("/content/video-renders")
def list_video_renders(
    status: str = "pending",
    db: Session = Depends(get_db),
    user: User = Depends(require_content_staff),
):
    """Review queue: rendered videos awaiting someone actually watching them."""
    from app.services import video_library

    return {"status": status, "renders": video_library.review_queue(db, status=status)}


@router.post("/content/video-renders/{render_id}/qa")
def review_video_render(
    render_id: int,
    payload: VideoQaRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_content_staff),
):
    """Approve a render for students, or reject it with notes the author renders against."""
    from app.services import video_library

    try:
        render = video_library.record_qa(
            db, render_id, payload.decision,
            [note.model_dump() for note in payload.notes], actor.id,
        )
    except video_library.VideoLibraryError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    _audit(db, actor, "video.qa", "video_render", render.id,
           decision=payload.decision, notes=len(render.qa_notes or []))
    db.commit()
    return {"render_id": render.id, "qa_status": render.qa_status, "qa_notes": render.qa_notes}


@router.get("/events/{event_slug}/placement")
def placement_diagnostic(
    event_slug: str,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    """A short diagnostic that decides where to start, or a refusal saying what is missing.

    It refuses rather than running thin: a placement drawn from too few items or too few
    concepts reports a result with the authority of a measurement it did not make.
    """
    from app.services import placement

    try:
        return placement.build_diagnostic(db, event_slug)
    except placement.PlacementError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.post("/events/{event_slug}/placement")
def submit_placement(
    event_slug: str,
    payload: dict,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    """Seed mastery from a diagnostic, never overruling evidence the student earned."""
    from app.services import placement

    responses = {int(k): int(v) for k, v in (payload.get("responses") or {}).items()}
    try:
        result = placement.record_placement(db, user, event_slug, responses)
    except placement.PlacementError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except (TypeError, ValueError):
        raise HTTPException(status_code=422, detail="responses must map item id to choice index")
    _audit(db, user, "placement.submit", "event", 0, event=event_slug,
           seeded=result["concepts_seeded"])
    db.commit()
    return result


@router.get("/lessons/{lesson_id}/checkpoint/{checkpoint_id}/hint")
def lesson_checkpoint_hint(
    lesson_id: int,
    checkpoint_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    """Scaffolding for one checkpoint, on request.

    A separate request rather than a field on the block: a hint the student asked for says
    something about their confidence, while one delivered beside the question is just part of
    the question. Asking is recorded on their progress.

    Refusals are reported, not hidden — an unreviewed lesson, or a hint an independent solver
    showed was giving the answer away, both come back `available: false` with the reason.
    """
    from app.services import lesson_hints

    lesson = db.get(Lesson, lesson_id)
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")
    version, _ = _lesson_version_for_user(db, lesson, user)
    if version is None or not _lesson_is_student_visible(db, user, lesson, version):
        raise HTTPException(status_code=404, detail="Lesson not found")
    try:
        result = lesson_hints.hint_for(db, user, lesson, version, checkpoint_id)
    except lesson_hints.HintError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    db.commit()
    return result


@router.post("/lessons/{lesson_id}/checkpoint")
def submit_lesson_checkpoint(
    lesson_id: int,
    payload: LessonCheckpointRequest,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    lesson = db.get(Lesson, lesson_id)
    preview_course = db.scalar(select(Course).where(Course.event_id == lesson.event_id)) if lesson else None
    if not lesson or (
        lesson.status not in {"published", "reference"}
        and not (preview_course and preview_course.status == "student_preview")
        and user.role not in {"admin", "editor", "sme", "calibrator"}
    ):
        raise HTTPException(status_code=404, detail="Lesson not found")
    version, progress = _lesson_version_for_user(db, lesson, user)
    if not _lesson_is_student_visible(db, user, lesson, version):
        raise HTTPException(status_code=404, detail="Lesson not found")
    if not progress:
        raise HTTPException(status_code=409, detail="Start the lesson before answering checkpoints")
    # Match on the id the student was actually served. Matching on the raw `id` field meant
    # every checkpoint authored without one — 41 of the pilot's 73 — answered 404 to the only
    # request that can ever be made about it.
    checkpoint = next((block for index, block in enumerate(version.content)
                       if block.get("type") == "checkpoint"
                       and _block_id(block, index) == payload.checkpoint_id), None)
    if not checkpoint:
        raise HTTPException(status_code=404, detail="Checkpoint not found")
    choices = checkpoint.get("choices", [])
    if payload.selected_index >= len(choices):
        raise HTTPException(status_code=422, detail="Checkpoint answer is out of range")
    answer_index = lesson_blocks.checkpoint_answer_index(checkpoint)
    if answer_index is None:
        # No key under any name. Marking every answer wrong — which is what comparing against
        # a missing `correct_index` did — is worse than admitting the block cannot be graded.
        raise HTTPException(status_code=422, detail="This checkpoint has no answer key")
    correct = payload.selected_index == answer_index
    results = dict(progress.checkpoint_results or {})
    previous = results.get(payload.checkpoint_id, {})
    if previous.get("correct") or previous.get("exhausted"):
        raise HTTPException(status_code=409, detail="This knowledge check is already resolved")
    attempts = int(previous.get("attempts", 0)) + 1
    exhausted = not correct and attempts >= 2
    entry = dict(previous)  # keep flags other writers set, e.g. the hint endpoint's hint_used
    entry.update({
        "correct": correct,
        "attempts": attempts,
        "selected_index": payload.selected_index,
    })
    if exhausted:
        # The answer is revealed on the second miss; keep what was shown so a page
        # reload renders the same reveal instead of an answerable form.
        entry["exhausted"] = True
        entry["revealed"] = {
            "correct_index": answer_index,
            "explanation": checkpoint.get("explanation", ""),
        }
    results[payload.checkpoint_id] = entry
    progress.checkpoint_results = results
    progress.last_viewed_at = datetime.now(timezone.utc)
    # `block["id"]` raised KeyError on any lesson holding an id-less checkpoint, which took
    # down answering the *well-formed* checkpoints beside it too.
    ids = lesson_blocks.checkpoint_ids(version.content)
    resolved = [results.get(cid, {}) for cid in ids]
    completed = bool(ids) and all(r.get("correct") or r.get("exhausted") for r in resolved)
    if completed:
        progress.status = "completed"
        progress.completed_at = datetime.now(timezone.utc)
        # A checkpoint resolved by running out of tries is recorded as missed:
        # the lesson finishes, but a reveal is not evidence of mastery.
        if lesson.concept_id and all(r.get("correct") for r in resolved):
            mastery = db.scalar(select(MasteryState).where(
                MasteryState.user_id == user.id,
                MasteryState.concept_id == lesson.concept_id,
            ))
            if not mastery:
                mastery = MasteryState(
                    user_id=user.id,
                    concept_id=lesson.concept_id,
                    mastery_probability=0.25,
                    evidence_count=0,
                    misconception_risk=0.5,
                )
            mastery.mastery_probability = max(mastery.mastery_probability, 0.45)
            mastery.evidence_count += 1
            mastery.last_practiced_at = datetime.now(timezone.utc)
            db.add(mastery)
    _audit(db, user, "lesson.checkpoint", "lesson", lesson.id,
           checkpoint_id=payload.checkpoint_id, correct=correct, attempts=attempts)
    db.commit()
    # The key, explanation and misconception leave the server only once the checkpoint
    # is resolved — returning them on a retryable miss hands the retry its answer.
    reveal = correct or exhausted
    return {
        "correct": correct,
        "reveal": reveal,
        "correct_index": answer_index if reveal else None,
        "correct_choice": choices[answer_index] if reveal and answer_index < len(choices) else None,
        "explanation": checkpoint.get("explanation", "") if reveal else "",
        "misconception": (checkpoint.get("misconception_by_choice") or {}).get(str(payload.selected_index)) if reveal else None,
        "lesson_status": progress.status,
        "attempts": attempts,
        "remaining_attempts": 0 if reveal else 2 - attempts,
    }


@router.get("/student/dashboard")
def student_dashboard(
    event_slug: str | None = None,
    db: Session = Depends(get_db), user: User = Depends(current_user),
):
    mastery_rows = db.scalars(
        select(MasteryState).where(MasteryState.user_id == user.id)
    ).all()
    mastery_by_concept = {row.concept_id: row for row in mastery_rows}
    concepts = db.scalars(
        select(Concept).join(Event).where(Event.active.is_(True)).order_by(Event.name, Concept.name)
    ).all()
    open_cases = db.scalars(
        select(RemediationCase).where(
            RemediationCase.user_id == user.id,
            RemediationCase.status.not_in(["resolved"]),
        ).order_by(RemediationCase.created_at.desc())
    ).all()
    team_ids = db.scalars(
        select(TeamMembership.team_id).where(TeamMembership.user_id == user.id)
    ).all()
    assignments = db.scalars(
        select(Assignment).where(Assignment.team_id.in_(team_ids)).order_by(Assignment.due_at)
    ).all() if team_ids else []
    assignments = [a for a in assignments if (a.exam.blueprint or {}).get('target_student_id') in {None, user.id}]
    question_ids = [case.question_id for case in open_cases if case.question_id]
    questions = db.scalars(select(Question).where(Question.id.in_(question_ids))).all() if question_ids else []
    question_by_id = {question.id: question for question in questions}
    targeted = targeted_for_student(db, user.id)
    return {
        "student": {
            "id": user.id,
            "full_name": user.full_name,
            "division": user.division,
        },
        "concepts": [
            {
                "id": concept.id,
                "event_id": concept.event_id,
                "name": concept.name,
                "description": concept.description,
                "mastery_probability": mastery_by_concept[concept.id].mastery_probability
                if concept.id in mastery_by_concept else 0.0,
                "evidence_count": mastery_by_concept[concept.id].evidence_count
                if concept.id in mastery_by_concept else 0,
                "misconception_risk": mastery_by_concept[concept.id].misconception_risk
                if concept.id in mastery_by_concept else 0.0,
            }
            for concept in concepts
        ],
        "open_remediation": [
            {
                "id": case.id,
                "status": case.status,
                "error_type": case.error_type,
                "question_stem": question_by_id[case.question_id].stem
                if case.question_id in question_by_id
                else (case.diagnosis or {}).get("question_stem", ""),
                "next_action": (case.plan or {}).get("next_step", "Continue guided practice"),
                "source_type": case.source_type,
                "diagnosis": case.diagnosis,
                "plan": case.plan,
                # A past test's key ships a grading note ("All three areas required."), not a
                # worked explanation; the notebook labels it as the key's words, not a coach's.
                "explanation_source": "answer_key"
                if case.question_id in question_by_id
                and (question_by_id[case.question_id].generation_provenance or {}).get("import_kind") == "past_test"
                else "explanation",
                "student_reflection": case.student_reflection,
                "next_review_at": (case.plan or {}).get("next_review_at"),
            }
            for case in open_cases
        ],
        "assignments": [
            {
                "id": assignment.id,
                "title": assignment.title,
                "exam_id": assignment.exam_id,
                "due_at": assignment.due_at,
            }
            for assignment in assignments
        ],
        "targeted_assignments": targeted,
        "daily_plan": build_daily_plan(db, user, event_slug, targeted_assignments=targeted),
    }


def _tutor_message_payload(message: TutorMessage) -> dict:
    return {
        "id": message.id, "role": message.role, "content": message.content,
        "citations": message.citations, "verification": message.verification,
        "created_at": _iso_utc(message.created_at),
    }


@router.post("/tutor/sessions")
def start_tutor_session(
    payload: TutorSessionCreateRequest,
    db: Session = Depends(get_db), user: User = Depends(current_user),
):
    try:
        session = create_tutor_session(
            db, user, payload.context_type, payload.context_id, payload.mode
        )
    except TutorAccessError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    _audit(db, user, "tutor.session_start", "tutor_session", session.id,
           context_type=session.context_type, context_id=session.context_id, mode=session.mode)
    db.commit()
    return {
        "id": session.id, "context_type": session.context_type,
        "context_id": session.context_id, "context_version": session.context_version,
        "mode": session.mode, "status": session.status,
    }


@router.get("/tutor/sessions/{session_id}")
def get_tutor_session(
    session_id: int, db: Session = Depends(get_db), user: User = Depends(current_user),
):
    session = db.get(TutorSession, session_id)
    if not session or session.user_id != user.id:
        raise HTTPException(status_code=404, detail="Tutor session not found")
    messages = db.scalars(select(TutorMessage).where(
        TutorMessage.session_id == session.id
    ).order_by(TutorMessage.id)).all()
    return {
        "id": session.id, "context_type": session.context_type,
        "context_id": session.context_id, "mode": session.mode,
        "status": session.status,
        "messages": [_tutor_message_payload(message) for message in messages],
    }


@router.post("/tutor/sessions/{session_id}/messages")
def send_tutor_message(
    session_id: int, payload: TutorMessageRequest,
    db: Session = Depends(get_db), user: User = Depends(current_user),
):
    session = db.get(TutorSession, session_id)
    if not session or session.user_id != user.id:
        raise HTTPException(status_code=404, detail="Tutor session not found")
    try:
        message = respond_to_tutor(db, user, session, payload.message)
    except TutorAccessError as exc:
        status = 429 if "limit reached" in str(exc).lower() else 409
        raise HTTPException(status_code=status, detail=str(exc)) from exc
    _audit(db, user, "tutor.message", "tutor_session", session.id,
           assistant_message_id=message.id, provider=message.provider,
           claim_ids=(message.verification or {}).get("claim_ids", []))
    db.commit()
    return _tutor_message_payload(message)


def _practice_version(db: Session, practice_set: PracticeSet, version: int) -> PracticeSetVersion:
    row = db.scalar(select(PracticeSetVersion).where(
        PracticeSetVersion.practice_set_id == practice_set.id,
        PracticeSetVersion.version == version,
    ))
    if not row:
        raise HTTPException(status_code=409, detail="Practice set version is unavailable")
    return row


def _safe_practice_item(item: dict | None) -> dict | None:
    if not item:
        return None
    return {
        key: value for key, value in item.items()
        if key not in {"correct_index", "explanation", "misconception_by_choice"}
    }


def _practice_item_by_id(version: PracticeSetVersion, item_id: str) -> dict | None:
    return next((item for item in version.items if item.get("id") == item_id), None)


def _practice_session_response(
    practice_set: PracticeSet,
    version: PracticeSetVersion,
    session: PracticeSession,
) -> dict:
    current_id = (
        session.item_order[session.current_index]
        if session.current_index < len(session.item_order) else None
    )
    current_item = _practice_item_by_id(version, current_id) if current_id else None
    return {
        "session_id": session.id,
        "practice_set": {
            "id": practice_set.id,
            "title": practice_set.title,
            "summary": practice_set.summary,
            "practice_type": practice_set.practice_type,
            "version": version.version,
            "review_status": version.review_status,
            "unreviewed": version.review_status not in {"sme_approved", "calibrated"},
            "citations": version.citations,
        },
        "status": session.status,
        "mode": session.mode,
        "time_multiplier": session.time_multiplier,
        "accommodation_applied": session.time_multiplier > 1.0,
        "base_seconds_per_item": session.base_seconds_per_item,
        "seconds_per_item": session.seconds_per_item,
        "item_deadline_at": _iso_utc(
            _aware(session.item_started_at) + timedelta(seconds=session.seconds_per_item)
        ) if session.mode == "station" and session.seconds_per_item and current_item else None,
        "current_index": session.current_index,
        "total_items": len(session.item_order),
        "score": session.score,
        "current_item": _safe_practice_item(current_item),
    }


@router.get("/events/{event_id}/practice-sets")
def list_practice_sets(
    event_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    if not db.get(Event, event_id):
        raise HTTPException(status_code=404, detail="Event not found")
    sets = db.scalars(select(PracticeSet).where(
        PracticeSet.event_id == event_id,
        PracticeSet.status == "published",
    ).order_by(PracticeSet.id)).all()
    sessions = db.scalars(select(PracticeSession).where(
        PracticeSession.user_id == user.id,
        PracticeSession.practice_set_id.in_([row.id for row in sets]),
    ).order_by(PracticeSession.id.desc())).all() if sets else []
    latest = {}
    for session in sessions:
        latest.setdefault(session.practice_set_id, session)
    return [{
        "id": row.id,
        "slug": row.slug,
        "title": row.title,
        "summary": row.summary,
        "practice_type": row.practice_type,
        "estimated_minutes": row.estimated_minutes,
        "version": row.current_version,
        "latest_session": {
            "id": latest[row.id].id,
            "status": latest[row.id].status,
            "score": latest[row.id].score,
            "current_index": latest[row.id].current_index,
            "total_items": len(latest[row.id].item_order),
            "mode": latest[row.id].mode,
        } if row.id in latest else None,
    } for row in sets]


@router.post("/practice-sets/{practice_set_id}/start")
def start_practice_set(
    practice_set_id: int,
    payload: PracticeStartRequest | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    practice_set = db.get(PracticeSet, practice_set_id)
    if not practice_set or practice_set.status != "published":
        raise HTTPException(status_code=404, detail="Practice set not found")
    requested = payload or PracticeStartRequest()
    accommodation = _effective_accommodation(db, user)
    time_multiplier = accommodation.time_multiplier if accommodation else 1.0
    base_seconds_per_item = (requested.seconds_per_item or 45) if requested.mode == "station" else None
    seconds_per_item = (
        math.ceil(base_seconds_per_item * time_multiplier)
        if base_seconds_per_item is not None else None
    )
    session = db.scalar(select(PracticeSession).where(
        PracticeSession.user_id == user.id,
        PracticeSession.practice_set_id == practice_set.id,
        PracticeSession.status == "in_progress",
        PracticeSession.mode == requested.mode,
        PracticeSession.base_seconds_per_item == base_seconds_per_item,
    ).order_by(PracticeSession.id.desc()))
    if session:
        version = _practice_version(db, practice_set, session.practice_set_version)
        session.last_active_at = datetime.now(timezone.utc)
    else:
        version = _practice_version(db, practice_set, practice_set.current_version)
        # Machine-gated labs serve as *labelled* practice, the same policy machine_practice
        # exams follow. Requiring human sign-off here while the catalog showed the card meant
        # every start attempt since launch 409'd — zero practice sessions were ever created.
        if version.review_status not in {"machine_validated", "sme_approved", "calibrated"}:
            raise HTTPException(status_code=409, detail="Practice set has not completed review")
        item_ids = [str(item["id"]) for item in version.items if item.get("id")]
        if not item_ids:
            raise HTTPException(status_code=409, detail="Practice set contains no items")
        session = PracticeSession(
            user_id=user.id,
            practice_set_id=practice_set.id,
            practice_set_version=version.version,
            mode=requested.mode,
            time_multiplier=time_multiplier,
            base_seconds_per_item=base_seconds_per_item,
            seconds_per_item=seconds_per_item,
            item_started_at=datetime.now(timezone.utc),
            item_order=item_ids,
            status="in_progress",
            current_index=0,
            results={},
            score=0,
        )
        db.add(session)
        db.flush()
        _audit(db, user, "practice.start", "practice_session", session.id,
               practice_set_id=practice_set.id, version=version.version, mode=requested.mode,
               time_multiplier=time_multiplier, base_seconds_per_item=base_seconds_per_item)
    db.commit()
    db.refresh(session)
    return _practice_session_response(practice_set, version, session)


@router.post("/practice/sessions/{session_id}/answer")
def answer_practice_item(
    session_id: int,
    payload: PracticeAnswerRequest,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    session = db.get(PracticeSession, session_id)
    if not session or session.user_id != user.id:
        raise HTTPException(status_code=404, detail="Practice session not found")
    practice_set = db.get(PracticeSet, session.practice_set_id)
    version = _practice_version(db, practice_set, session.practice_set_version)
    existing = (session.results or {}).get(payload.item_id)
    if existing:
        return {**existing, "duplicate": True, **_practice_session_response(
            practice_set, version, session
        )}
    if session.status != "in_progress":
        raise HTTPException(status_code=409, detail="Practice session is already complete")
    expected_id = session.item_order[session.current_index]
    if payload.item_id != expected_id:
        raise HTTPException(status_code=409, detail="Answer the current practice item first")
    item = _practice_item_by_id(version, payload.item_id)
    if not item:
        raise HTTPException(status_code=409, detail="Practice item is unavailable")
    deadline = (
        _aware(session.item_started_at) + timedelta(seconds=session.seconds_per_item)
        if session.mode == "station" and session.seconds_per_item else None
    )
    now = datetime.now(timezone.utc)
    expired = bool(deadline and now >= deadline)
    if payload.timed_out and not expired:
        raise HTTPException(status_code=409, detail="Station time has not expired")
    timed_out = expired or payload.timed_out
    choices = item.get("choices", [])
    if not timed_out and payload.selected_index is not None and payload.selected_index >= len(choices):
        raise HTTPException(status_code=422, detail="Practice answer is out of range")
    correct = False if timed_out else payload.selected_index == item.get("correct_index")
    remediation_case = None
    if not correct:
        source_ref = f"practice:{session.id}:{payload.item_id}"
        remediation_case = db.scalar(select(RemediationCase).where(
            RemediationCase.user_id == user.id,
            RemediationCase.source_type == "practice",
            RemediationCase.source_ref == source_ref,
        ))
        if not remediation_case:
            remediation_case = RemediationCase(
                attempt_id=None,
                user_id=user.id,
                question_id=None,
                concept_id=practice_set.concept_id,
                source_type="practice",
                source_ref=source_ref,
                error_type="time_management" if timed_out else (
                    "data_reasoning" if practice_set.practice_type == "data_interpretation"
                    else "misidentification"
                ),
                diagnosis={
                    "question_stem": item.get("prompt", "Identify the specimen."),
                    "student_answer": None if timed_out else choices[payload.selected_index],
                    "correct_answer": choices[item.get("correct_index", 0)],
                    "timed_out": timed_out,
                    "evidence_profile": item.get("property_profile", []),
                    "transfer_source": {
                        "question_type": "single_choice",
                        "stem": item.get("prompt", "Identify the specimen."),
                        # a photo item must still show its photo when it comes back as a transfer check
                        "figures": item.get("figures") or [],
                        "choices": choices,
                        "answer_spec": {"correct_index": item.get("correct_index", 0)},
                        "explanation": item.get("explanation", ""),
                        "concept_id": practice_set.concept_id,
                    },
                },
                plan={
                    "steps": [
                        "Name the diagnostic evidence you overlooked",
                        "Compare your choice with the keyed specimen",
                        "Complete an unseen identification check",
                        "Return for a delayed retention check",
                    ],
                    "explanation": item.get("explanation", ""),
                    "citations": version.citations,
                    "next_step": "Explain which clue should drive your next identification",
                    "resolution_requires": "delayed_unseen_check",
                },
            )
            db.add(remediation_case)
            db.flush()
    result = {
        "item_id": payload.item_id,
        "selected_index": None if timed_out else payload.selected_index,
        "timed_out": timed_out,
        "correct": correct,
        "correct_index": item.get("correct_index"),
        "explanation": item.get("explanation", ""),
        "misconception": "Station time expired before an identification was committed."
        if timed_out else (item.get("misconception_by_choice") or {}).get(
            str(payload.selected_index)
        ),
        "remediation_case_id": remediation_case.id if remediation_case else None,
    }
    results = dict(session.results or {})
    results[payload.item_id] = result
    session.results = results
    session.score += 1 if correct else 0
    session.current_index += 1
    session.last_active_at = now
    session.item_started_at = now
    if session.current_index >= len(session.item_order):
        session.status = "completed"
        session.completed_at = datetime.now(timezone.utc)
        if practice_set.concept_id:
            mastery = db.scalar(select(MasteryState).where(
                MasteryState.user_id == user.id,
                MasteryState.concept_id == practice_set.concept_id,
            ))
            if not mastery:
                mastery = MasteryState(
                    user_id=user.id,
                    concept_id=practice_set.concept_id,
                    mastery_probability=0.25,
                    evidence_count=0,
                    misconception_risk=0.5,
                )
            accuracy = session.score / len(session.item_order)
            mastery.mastery_probability = max(
                mastery.mastery_probability,
                min(0.75, 0.3 + accuracy * 0.45),
            )
            mastery.misconception_risk = max(0.0, 1.0 - accuracy)
            mastery.evidence_count += len(session.item_order)
            mastery.last_practiced_at = datetime.now(timezone.utc)
            db.add(mastery)
    _audit(db, user, "practice.answer", "practice_session", session.id,
           item_id=payload.item_id, correct=correct, timed_out=timed_out)
    db.commit()
    db.refresh(session)
    response = _practice_session_response(practice_set, version, session)
    return {**result, "duplicate": False, **response}


@router.post("/sources")
def create_source(payload: SourceCreate, db: Session = Depends(get_db), actor: User = Depends(require_content_staff)):
    if db.scalar(select(Source).where(Source.url == payload.url)):
        raise HTTPException(status_code=409, detail="Source already exists")
    valid_rights = {status.value for status in RightsStatus}
    if payload.rights_status not in valid_rights:
        raise HTTPException(status_code=422, detail="Unknown rights status")
    source = Source(
        url=payload.url, title=payload.title or payload.url, publisher=payload.publisher,
        rights_status=payload.rights_status, license_name=payload.license_name,
    )
    db.add(source)
    db.flush()
    _audit(db, actor, "source.create", "source", source.id, rights_status=source.rights_status)
    db.commit()
    db.refresh(source)
    return {"id": source.id, "url": source.url, "rights_status": source.rights_status, "approved": source.approved}


@router.post("/sources/{source_id}/approve")
def approve_source(source_id: int, db: Session = Depends(get_db), actor: User = Depends(require_admin)):
    source = db.get(Source, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    if source.rights_status in {RightsStatus.BLOCKED.value, RightsStatus.QUARANTINED.value}:
        raise HTTPException(status_code=400, detail="Blocked sources cannot be approved")
    source.approved = True
    _audit(db, actor, "source.approve", "source", source.id, rights_status=source.rights_status)
    db.commit()
    return {"id": source.id, "approved": True}


@router.post("/sources/{source_id}/crawl")
def crawl(source_id: int, db: Session = Depends(get_db), actor: User = Depends(require_content_staff)):
    source = db.get(Source, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    try:
        result = crawl_source(db, source)
    except (CrawlError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    _audit(db, actor, "source.crawl", "source", source.id, content_hash=result.content_hash)
    db.commit()
    return {
        "id": result.id, "content_hash": result.content_hash, "fetched_at": result.fetched_at,
        "characters": len(result.extracted_text or ""), "final_url": result.metadata_json.get("final_url"),
    }




@router.post("/sources/{source_id}/extract-claims")
def extract_source_claims(source_id: int, payload: ClaimExtractionRequest, db: Session = Depends(get_db), actor: User = Depends(require_content_staff)):
    source = db.get(Source, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    if payload.concept_id and not db.get(Concept, payload.concept_id):
        raise HTTPException(status_code=404, detail="Concept not found")
    try:
        rows = extract_claims(db, source, payload.concept_id, payload.limit)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    _audit(db, actor, "claim.extract", "source", source.id, claim_count=len(rows))
    db.commit()
    return [{"id": row.id, "claim_text": row.claim_text, "confidence": row.confidence, "approved": row.approved} for row in rows]


@router.post("/claims")
def create_claim(payload: ClaimCreateRequest, db: Session = Depends(get_db), actor: User = Depends(require_content_staff)):
    source = db.get(Source, payload.source_id)
    if not source or not source.approved:
        raise HTTPException(status_code=400, detail="Claim source must be approved")
    if payload.concept_id and not db.get(Concept, payload.concept_id):
        raise HTTPException(status_code=404, detail="Concept not found")
    snapshot = db.get(SourceSnapshot, payload.source_snapshot_id)
    if not snapshot or snapshot.source_id != source.id:
        raise HTTPException(status_code=400, detail="Claim snapshot must belong to the approved source")
    claim = ScientificClaim(
        source_id=source.id, source_snapshot_id=snapshot.id,
        concept_id=payload.concept_id, claim_text=payload.claim_text,
        evidence_excerpt=payload.evidence_excerpt, locator=payload.locator,
        confidence=payload.confidence, approved=False,
    )
    db.add(claim)
    db.flush()
    _audit(db, actor, "claim.create", "scientific_claim", claim.id, source_id=source.id, source_snapshot_id=snapshot.id)
    db.commit()
    db.refresh(claim)
    return {"id": claim.id, "approved": claim.approved, "claim_text": claim.claim_text}


@router.post("/claims/{claim_id}/approve")
def approve_claim(claim_id: int, db: Session = Depends(get_db), actor: User = Depends(require_admin)):
    claim = db.get(ScientificClaim, claim_id)
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    source = db.get(Source, claim.source_id)
    if not source or not source.approved:
        raise HTTPException(status_code=400, detail="Claim source must remain approved")
    snapshot = db.get(SourceSnapshot, claim.source_snapshot_id) if claim.source_snapshot_id else None
    if not snapshot or snapshot.source_id != source.id:
        raise HTTPException(status_code=400, detail="Claim requires an immutable snapshot from its source")
    excerpt = _normalized_evidence(claim.evidence_excerpt)
    snapshot_text = _normalized_evidence(snapshot.extracted_text)
    if len(excerpt) < 12 or excerpt not in snapshot_text:
        raise HTTPException(status_code=400, detail="Evidence excerpt must quote text present in the linked snapshot")
    if not claim.locator.strip():
        raise HTTPException(status_code=400, detail="Claim requires a human-readable evidence locator")
    claim.approved = True
    _audit(db, actor, "claim.approve", "scientific_claim", claim.id)
    db.commit()
    return {"id": claim.id, "approved": True}


@router.post("/questions/generate")
def generate(payload: QuestionGenerateRequest, db: Session = Depends(get_db), actor: User = Depends(require_content_staff)):
    event = db.get(Event, payload.event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    concept = db.get(Concept, payload.concept_id) if payload.concept_id else None
    if concept and concept.event_id != event.id:
        raise HTTPException(status_code=400, detail="Concept does not belong to event")
    questions = generate_questions(db, event, concept, payload.count, payload.difficulty, payload.cognitive_level, payload.question_type)
    run = GenerationRun(
        actor_user_id=actor.id, event_id=event.id, concept_id=concept.id if concept else None,
        provider=questions[0].generation_provenance.get("provider", "unknown") if questions else "unknown",
        model=questions[0].generation_provenance.get("model", "") if questions else "",
        prompt_version="question-generation-v3",
        request_json=payload.model_dump(),
        result_json={"question_ids": [q.id for q in questions]},
        status="completed",
    )
    db.add(run)
    for question in questions:
        _audit(db, actor, "question.generate", "question", question.id, event_id=event.id)
    db.commit()
    return [{
        "id": q.id, "stem": q.stem, "choices": q.choices, "status": q.status,
        "validation_report": q.validation_report,
    } for q in questions]


def _resolve_asset_urls(assets, signed_urls=None) -> list:
    """Give each stored figure a URL the browser can actually load.

    Recovered figures are recorded with a `storage_key` and no URL, deliberately: a signed
    URL expires, so persisting one would leave the descriptor holding a dead link. The URL is
    minted per request instead. A key that cannot be signed yields an asset without a URL
    rather than a broken image, and the item then reads as figure-missing — which is the
    honest state, since the student cannot see the figure either.
    """
    resolved = []
    for asset in assets or []:
        if not isinstance(asset, dict):
            continue
        if asset.get("url") or not asset.get("storage_key"):
            resolved.append(asset)
            continue
        try:
            from app.services import media_storage
            url = signed_urls.get(asset["storage_key"]) if signed_urls is not None else media_storage.playback_url(asset["storage_key"])
            resolved.append({**asset, "url": url} if url else asset)
        except Exception:
            resolved.append(asset)
    return resolved


def _exam_asset_urls(items):
    """Shared figures need one fresh signature each, not one per question."""
    from app.services import media_storage
    keys = list(dict.fromkeys(
        asset['storage_key'] for item in items
        for asset in item.snapshot.get('assets', [])
        if isinstance(asset, dict) and asset.get('storage_key') and not asset.get('url')
    ))
    return media_storage.playback_urls(keys) if keys else {}


def _snapshot_question(q: Question) -> dict:
    return {
        "question_id": q.id, "question_version": q.version, "concept_id": q.concept_id,
        "question_type": q.question_type, "stem": q.stem, "choices": q.choices,
        "assets": q.assets or [],
        "answer_spec": q.answer_spec, "explanation": q.explanation, "citations": q.citations,
        "difficulty": q.difficulty, "cognitive_level": q.cognitive_level,
        "estimated_seconds": q.estimated_seconds,
    }


REVIEW_CHECKS = {
    "editor": {"clear_language", "single_best_answer", "distractors_plausible", "age_appropriate", "original_wording"},
    "sme": {"factually_supported", "answer_key_verified", "citations_verified", "no_material_ambiguity"},
}


LESSON_REVIEW_CHECKS = {
    "editor": {
        "objective_measurable",
        "sequence_coherent",
        "reading_level_appropriate",
        "interactions_useful",
        "feedback_actionable",
        "no_ai_filler",
    },
    "sme": {
        "claims_supported",
        "citations_verified",
        "examples_accurate",
        "answer_keys_verified",
        "misconceptions_accurate",
        "competition_alignment",
    },
}


def _passage_cache(db: Session, passage_ids) -> dict:
    """Load every cited passage, source and snapshot in three queries.

    The review queues fetched these one citation at a time — three `db.get()` calls each,
    inside a loop over every lesson or item. Against a local SQLite file that is invisible;
    against Cloud SQL it is thousands of round trips, and the admin page took 83 seconds for
    38 lessons and 103 for 500 items.
    """
    ids = {p for p in passage_ids if p}
    if not ids:
        return {"passages": {}, "sources": {}, "snapshots": {}}
    passages = {row.id: row for row in db.scalars(
        select(SourcePassage).where(SourcePassage.id.in_(ids))).all()}
    source_ids = {row.source_id for row in passages.values() if row.source_id}
    snapshot_ids = {row.source_snapshot_id for row in passages.values() if row.source_snapshot_id}
    sources = {row.id: row for row in db.scalars(
        select(Source).where(Source.id.in_(source_ids))).all()} if source_ids else {}
    snapshots = {row.id: row for row in db.scalars(
        select(SourceSnapshot).where(SourceSnapshot.id.in_(snapshot_ids))).all()} if snapshot_ids else {}
    return {"passages": passages, "sources": sources, "snapshots": snapshots}


def _lesson_citation_evidence(
    db: Session,
    version: LessonVersion,
    cache: dict | None = None,
) -> list[dict]:
    evidence = []
    seen = set()
    for citation in version.citations or []:
        passage_id = citation.get("source_passage_id")
        if not passage_id or passage_id in seen:
            continue
        seen.add(passage_id)
        if cache is not None:
            passage = cache["passages"].get(passage_id)
            source = cache["sources"].get(passage.source_id) if passage else None
            snapshot = cache["snapshots"].get(passage.source_snapshot_id) if passage else None
        else:
            passage = db.get(SourcePassage, passage_id)
            source = db.get(Source, passage.source_id) if passage else None
            snapshot = db.get(SourceSnapshot, passage.source_snapshot_id) if passage else None
        evidence.append({
            "passage_id": passage.id if passage else passage_id,
            "text": passage.text if passage else "",
            "locator": passage.locator if passage else "Missing passage",
            "passage_type": passage.passage_type if passage else "",
            "source_id": source.id if source else citation.get("source_id"),
            "source_title": source.title if source else "Missing source",
            "source_url": source.url if source else "",
            "publisher": source.publisher if source else "",
            "snapshot_id": snapshot.id if snapshot else None,
            "snapshot_hash": snapshot.content_hash if snapshot else "",
            "blocks": [
                {
                    "type": block.get("type", ""),
                    "heading": block.get("heading") or block.get("title") or "",
                }
                for block in version.content or []
                if passage_id in (block.get("passage_ids") or [])
            ],
        })
    return evidence


@router.get("/content/lessons/review-queue")
def lesson_review_queue(
    compact: bool = False,
    db: Session = Depends(get_db),
    actor: User = Depends(require_content_staff),
):
    versions = db.scalars(select(LessonVersion).where(
        LessonVersion.review_status != "published",
    ).order_by(LessonVersion.lesson_id, LessonVersion.version)).all()
    # one batch for the whole queue, instead of three round trips per citation per lesson
    passage_cache = _passage_cache(db, [
        row.get("source_passage_id")
        for version in versions for row in (version.citations or [])
        if isinstance(row, dict)
    ])
    # Everything the loop below used to fetch one lesson at a time. Seven round trips per
    # lesson is unnoticeable locally and is most of a 14-second page against Cloud SQL.
    lesson_ids = [v.lesson_id for v in versions]
    lessons_by_id = {row.id: row for row in db.scalars(
        select(Lesson).where(Lesson.id.in_(lesson_ids))).all()} if lesson_ids else {}
    links_by_lesson: dict[int, list] = {}
    for link in (db.scalars(select(LessonSkill).where(
        LessonSkill.lesson_id.in_(lesson_ids),
    ).order_by(LessonSkill.is_primary.desc(), LessonSkill.id)).all() if lesson_ids else []):
        links_by_lesson.setdefault(link.lesson_id, []).append(link)
    skills_by_id = {row.id: row for row in db.scalars(select(Skill).where(
        Skill.id.in_({l.skill_id for group in links_by_lesson.values() for l in group} or {-1}),
    )).all()}
    units_by_id = {row.id: row for row in db.scalars(select(CourseUnit).where(
        CourseUnit.id.in_({s.unit_id for s in skills_by_id.values() if s.unit_id} or {-1}))).all()}
    courses_by_id = {row.id: row for row in db.scalars(select(Course).where(
        Course.id.in_({s.course_id for s in skills_by_id.values() if s.course_id} or {-1}))).all()}
    events_by_id = {row.id: row for row in db.scalars(select(Event).where(
        Event.id.in_(
            {c.event_id for c in courses_by_id.values()}
            | {l.event_id for l in lessons_by_id.values()}
            or {-1}
        ))).all()}
    decisions_by_key: dict[tuple, list] = {}
    for row in (db.scalars(select(ReviewDecision).where(
        ReviewDecision.entity_type == "lesson",
        ReviewDecision.entity_id.in_(lesson_ids),
    ).order_by(ReviewDecision.created_at, ReviewDecision.id)).all() if lesson_ids else []):
        decisions_by_key.setdefault((row.entity_id, row.entity_version), []).append(row)

    queue = []
    for version in versions:
        lesson = lessons_by_id.get(version.lesson_id)
        if (
            not lesson
            or lesson.status == "withdrawn"
            or version.version != lesson.current_version
        ):
            continue
        links = links_by_lesson.get(lesson.id, [])
        skill = skills_by_id.get(links[0].skill_id) if links else None
        unit = units_by_id.get(skill.unit_id) if skill else None
        course = courses_by_id.get(skill.course_id) if skill else None
        # A published course used to be skipped here, on the assumption that publication
        # implies review. That is the inverse of the actual history: several write paths
        # published lessons that were never reviewed, so this filter hid precisely the
        # backlog a reviewer needs to see. Completion is decided below by whether the
        # editor and SME approvals exist, which is the real question.
        #
        # A missing course link must not hide the lesson either: author_event_lessons
        # creates lessons for events that have no course scaffolding yet, and requiring
        # skill->course here made every freshly authored lesson invisible in the very
        # queue the accept button points the reviewer at. The lesson's own event scopes it.
        event = events_by_id.get(course.event_id if course else lesson.event_id)
        # Reviewing lessons that belong to a retired duplicate is wasted work: whatever the
        # reviewer decides can never reach a student, because the event is not in the catalog.
        if not event or not event.active or event.season_status in RETIRED_SEASON_STATUSES:
            continue
        decisions = decisions_by_key.get((lesson.id, version.version), [])
        latest_by_stage = {}
        for decision in decisions:
            latest_by_stage[decision.stage] = decision
        editor = latest_by_stage.get("editor")
        sme = latest_by_stage.get("sme")
        blocked = next((
            decision for decision in (editor, sme)
            if decision and decision.decision != "approved"
        ), None)
        if blocked:
            next_stage = "revision_required"
        elif not editor or editor.decision != "approved":
            next_stage = "editor"
        elif not sme or sme.decision != "approved":
            next_stage = "sme"
        else:
            # both approvals are on this exact version. The row is still returned, with a
            # terminal stage, because the admin UI filters `complete` itself and uses the
            # row to show what has already been signed off.
            next_stage = "complete"
        queue.append({
            "id": lesson.id,
            "slug": lesson.slug,
            "version": version.version,
            "status": lesson.status,
            "review_status": version.review_status,
            "next_stage": next_stage,
            "title": lesson.title,
            "summary": lesson.summary,
            "estimated_minutes": lesson.estimated_minutes,
            "event": {
                "id": event.id,
                "name": event.name,
                "slug": event.slug,
                "season": event.season,
                "division": event.division,
            },
            "course": {
                "id": course.id,
                "title": course.title,
                "slug": course.slug,
            } if course else None,
            "unit": {
                "id": unit.id,
                "title": unit.title,
                "slug": unit.slug,
            } if unit else None,
            "skill": {
                "id": skill.id,
                "name": skill.name,
                "slug": skill.slug,
            } if skill else None,
            "blocks": [{
                "type": block.get("type", ""),
                "heading": block.get("heading") or block.get("title") or "",
                "checkpoint": block.get("question", ""),
            } for block in version.content or []],
            "evidence": [({key:value for key,value in row.items() if key != 'text'} if compact else row)
                         for row in _lesson_citation_evidence(db, version, passage_cache)],
            "evidence_loaded": not compact,
            # blocks pointing the student at material they were never given; a checkpoint
            # doing it is unanswerable, which a reviewer should see before approving
            "unavailable_source_blocks": blocks_citing_an_unavailable_source(version.content),
            # checkpoints an independent blind solver could not reproduce the key for
            "disputed_checkpoints": checkpoints_the_solver_disputed(version.content),
            # blocks reading from a figure this part never shows
            "absent_media_blocks": blocks_referencing_absent_media(version.content),
            "decisions": [{
                "stage": decision.stage,
                "decision": decision.decision,
                "reviewer_user_id": decision.reviewer_user_id,
                "notes": decision.notes,
                "created_at": decision.created_at,
            } for decision in decisions],
            "preview_url": (
                f"/courses/{event.season}/{event.slug}/lesson/{lesson.slug}"
            ),
        })
    return queue


@router.get("/content/lessons/{lesson_id}/review-evidence")
def lesson_review_evidence(lesson_id: int, version: int, db: Session = Depends(get_db),
                           actor: User = Depends(require_content_staff)):
    lesson = db.get(Lesson, lesson_id)
    record = db.scalar(select(LessonVersion).where(LessonVersion.lesson_id == lesson_id,
                                                  LessonVersion.version == version))
    if not lesson or not record:
        raise HTTPException(404, 'Lesson version not found')
    return {'lesson_id': lesson_id, 'version': version, 'evidence': _lesson_citation_evidence(db, record)}


@router.post("/content/lessons/{lesson_id}/reviews")
def review_lesson(
    lesson_id: int,
    payload: LessonReviewRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_content_staff),
):
    lesson = db.get(Lesson, lesson_id)
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")
    version = db.scalar(select(LessonVersion).where(
        LessonVersion.lesson_id == lesson.id,
        LessonVersion.version == lesson.current_version,
    ))
    if not version:
        raise HTTPException(status_code=409, detail="Current lesson version is missing")
    if payload.stage == "editor" and actor.role not in {"editor", "admin"}:
        raise HTTPException(status_code=403, detail="Editor or administrator role required")
    if payload.stage == "sme" and actor.role not in {"sme", "admin"}:
        raise HTTPException(status_code=403, detail="SME or administrator role required")
    decisions = db.scalars(select(ReviewDecision).where(
        ReviewDecision.entity_type == "lesson",
        ReviewDecision.entity_id == lesson.id,
        ReviewDecision.entity_version == version.version,
    ).order_by(ReviewDecision.created_at, ReviewDecision.id)).all()
    if any(row.decision != "approved" for row in decisions):
        raise HTTPException(
            status_code=409,
            detail="This version requires revision; create a new version before reviewing again",
        )
    existing = next((
        row for row in reversed(decisions)
        if row.stage == payload.stage and row.decision == "approved"
    ), None)
    if existing:
        raise HTTPException(
            status_code=409,
            detail=f"{payload.stage} already approved this lesson version",
        )
    missing = sorted(
        LESSON_REVIEW_CHECKS[payload.stage]
        - {key for key, passed in payload.checklist.items() if passed}
    )
    if payload.decision == "approved" and missing:
        raise HTTPException(status_code=422, detail={
            "message": "Required lesson review checks are incomplete",
            "missing_checks": missing,
        })
    if payload.decision != "approved" and len(payload.notes.strip()) < 10:
        raise HTTPException(
            status_code=422,
            detail="Revision and rejection decisions require actionable notes",
        )
    if payload.stage == "sme":
        editor = next((
            row for row in reversed(decisions)
            if row.stage == "editor" and row.decision == "approved"
        ), None)
        if not editor:
            raise HTTPException(
                status_code=409,
                detail="An editor approval for this version is required",
            )
        if editor.reviewer_user_id == actor.id:
            raise HTTPException(
                status_code=409,
                detail="SME approval must be independent from editor approval",
            )
    decision = ReviewDecision(
        entity_type="lesson",
        entity_id=lesson.id,
        entity_version=version.version,
        stage=payload.stage,
        decision=payload.decision,
        reviewer_user_id=actor.id,
        checklist=payload.checklist,
        notes=payload.notes.strip(),
    )
    db.add(decision)
    if payload.decision == "approved":
        version.review_status = (
            "editor_reviewed" if payload.stage == "editor" else "sme_approved"
        )
    else:
        version.review_status = "revision_required"
        lesson.status = "draft"
    _audit(
        db,
        actor,
        "lesson.review",
        "lesson",
        lesson.id,
        stage=payload.stage,
        decision=payload.decision,
        version=version.version,
    )
    db.commit()
    db.refresh(decision)
    return {
        "review_id": decision.id,
        "lesson_id": lesson.id,
        "version": version.version,
        "review_status": version.review_status,
        "student_visible": False,
    }


def _claim_cache(db: Session, questions) -> dict:
    """Every cited claim, source and snapshot for a batch of items, in three queries."""
    claim_ids = {c.get("claim_id") for q in questions for c in (q.citations or []) if c.get("claim_id")}
    if not claim_ids:
        return {"claims": {}, "sources": {}, "snapshots": {}}
    claims = {row.id: row for row in db.scalars(
        select(ScientificClaim).where(ScientificClaim.id.in_(claim_ids))).all()}
    source_ids = {row.source_id for row in claims.values() if row.source_id}
    snapshot_ids = {row.source_snapshot_id for row in claims.values() if row.source_snapshot_id}
    sources = {row.id: row for row in db.scalars(
        select(Source).where(Source.id.in_(source_ids))).all()} if source_ids else {}
    snapshots = {row.id: row for row in db.scalars(
        select(SourceSnapshot).where(SourceSnapshot.id.in_(snapshot_ids))).all()} if snapshot_ids else {}
    return {"claims": claims, "sources": sources, "snapshots": snapshots}


def _citation_evidence(db: Session, question: Question, cache: dict | None = None) -> list[dict]:
    evidence = []
    for citation in question.citations or []:
        if cache is not None:
            claim = cache["claims"].get(citation.get("claim_id"))
            source = cache["sources"].get(claim.source_id) if claim else None
            snapshot = cache["snapshots"].get(claim.source_snapshot_id) if claim else None
        else:
            claim = db.get(ScientificClaim, citation.get("claim_id")) if citation.get("claim_id") else None
            source = db.get(Source, claim.source_id) if claim else None
            snapshot = db.get(SourceSnapshot, claim.source_snapshot_id) if claim and claim.source_snapshot_id else None
        evidence.append({
            "claim_id": claim.id if claim else citation.get("claim_id"),
            "claim_text": claim.claim_text if claim else "",
            "evidence_excerpt": claim.evidence_excerpt if claim else "",
            "locator": claim.locator if claim else "",
            "approved": bool(claim and claim.approved),
            "source_id": source.id if source else citation.get("source_id"),
            "source_title": source.title if source else "Missing source",
            "source_url": source.url if source else "",
            "snapshot_id": snapshot.id if snapshot else None,
            "snapshot_hash": snapshot.content_hash if snapshot else "",
        })
    return evidence


def _as_mapping(value) -> dict:
    """Reports from different generator eras store the same field as a dict, a bare string,
    a bool, or nothing. Normalise rather than assume the newest shape."""
    if isinstance(value, dict):
        return value
    if value is None:
        return {}
    return {"value": value}


def _review_evidence(question: Question) -> dict:
    """The facts that decide an item review, lifted out of the raw reports.

    All of this already sat inside `validation_report`, several levels down. A reviewer with
    72 items to clear should not read nested JSON to learn whether the blind solver agreed
    with the key — that is the most decisive signal there is, and burying it is why these
    reports went unread.

    `gates_run` matters as much as the verdicts. Only 136 of 820 machine-validated items have
    solver evidence at all; the rest predate the hardened generator and were never blind-solved.
    Rendering a missing gate as a passing one would tell a reviewer that 684 unvetted items had
    been checked.
    """
    report = question.validation_report or {}
    solver = _as_mapping(report.get("independent_solver"))
    verifier = _as_mapping(report.get("independent_verifier"))
    grounding = _as_mapping(report.get("factual_grounding"))
    rights = _as_mapping(report.get("rights_check"))
    similarity = question.similarity_report or {}
    return {
        "gates_run": bool(report.get("independent_solver")) and bool(
            report.get("independent_verifier")),
        "solver_agreed": solver.get("passed"),
        "solver_verdict": solver.get("verdict"),
        "solver_choice": solver.get("chosen_index"),
        # Some verifier payloads put a list of per-check findings in `passed` rather than a
        # boolean. That detail is worth showing, but not under a name that reads as a verdict:
        # a reviewer glancing at `verifier_passed: [...]` would take a truthy list for a pass.
        "verifier_passed": (
            verifier.get("passed") if isinstance(verifier.get("passed"), bool)
            else (not verifier.get("errors") if verifier else None)),
        "verifier_checks": (verifier.get("passed")
                            if isinstance(verifier.get("passed"), list) else []),
        "verifier_errors": verifier.get("errors") or [],
        "verifier_warnings": verifier.get("warnings") or [],
        "grounding": grounding.get("value", grounding.get("grounded")),
        "claim_ids": report.get("claim_ids") or [],
        "max_similarity": similarity.get("max_similarity"),
        "similarity_outcome": similarity.get("outcome"),
        "rights_cleared": rights.get("value", rights.get("passed")),
        "validation_passed": report.get("passed"),
    }


@router.get("/content/questions/review-queue")
def question_review_queue(
    event_id: int | None = None,
    course_id: int | None = None,
    limit: int = Query(500, ge=1, le=5000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    actor: User = Depends(require_content_staff),
):
    """Items awaiting review, scoped so a reviewer can clear one course at a time.

    The default cap is a page size, not a total: a caller that omits `limit` and counts the
    rows it gets back reads a 1,444-item backlog as exactly 500. The admin badge did that and
    understated the queue by two thirds, so callers that want the whole queue must ask for it.

    This returned every machine-validated item in the catalog — 820 of them — in one
    unpaginated response. A reviewer working a single course had no way to see only its items,
    which makes a bounded task look unbounded.
    """
    allowed = ["machine_validated"] if actor.role == "editor" else ["machine_validated", "editor_reviewed", "sme_approved"]
    query = select(Question).where(Question.status.in_(allowed))
    if event_id:
        query = query.where(Question.event_id == event_id)
    if course_id:
        course = db.get(Course, course_id)
        if not course:
            raise HTTPException(status_code=404, detail="Course not found")
        concept_ids = [s.concept_id for s in db.scalars(select(Skill).where(
            Skill.course_id == course.id, Skill.status != "withdrawn")).all() if s.concept_id]
        # a course with no skill mapped to a concept must return nothing rather than
        # everything, which an empty IN () would otherwise do
        query = query.where(Question.event_id == course.event_id).where(
            Question.concept_id.in_(concept_ids or [-1]))
    # The response stays a bare list: the admin UI binds it straight to its queue state, and
    # wrapping it in a {total, questions} envelope to add a count would break that screen for
    # a number the client can derive.
    questions = db.scalars(
        query.order_by(Question.created_at).limit(limit).offset(offset)).all()
    claim_cache = _claim_cache(db, questions)
    # "Pending review" spans two very different situations: an item nobody can see until a
    # human decides, and an item already serving students under a labelled practice
    # disposition, where review is a promotion rather than an unblocking. The queue at one
    # point held 996 items of which 649 were the second kind; without this flag the whole
    # number reads as urgent and the reviewer cannot triage.
    #
    # Serving has two paths: exam_items rows of a published exam, and published skill labs,
    # whose versions embed items that point back via a question_id key. An exam-only check
    # here once marked 159 lab-serving questions as dark — and nearly got them withdrawn
    # as unreferenced surplus.
    page_ids = {q.id for q in questions}
    served_ids = set(db.scalars(
        select(ExamItem.question_id)
        .join(Exam, Exam.id == ExamItem.exam_id)
        .where(Exam.published, ExamItem.question_id.in_(list(page_ids) or [-1]))
    ).all()) if questions else set()
    if page_ids:
        for version in db.scalars(select(PracticeSetVersion).join(
            PracticeSet, PracticeSet.id == PracticeSetVersion.practice_set_id,
        ).where(PracticeSet.status == "published")).all():
            for item in version.items or []:
                if isinstance(item, dict) and item.get("question_id") in page_ids:
                    served_ids.add(item["question_id"])
    return [{
        "id": q.id, "version": q.version, "status": q.status, "event_id": q.event_id,
        "serving_students": q.id in served_ids,
        "stem": q.stem, "choices": q.choices, "answer_spec": q.answer_spec,
        "explanation": q.explanation, "citations": q.citations,
        "citation_evidence": _citation_evidence(db, q),
        "review_evidence": _review_evidence(q),
        "validation_report": q.validation_report, "similarity_report": q.similarity_report,
    } for q in questions]


@router.post("/content/questions/{question_id}/reviews")
def review_question(question_id: int, payload: QuestionReviewRequest, db: Session = Depends(get_db), actor: User = Depends(require_content_staff)):
    question = db.get(Question, question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    if payload.stage == "editor" and actor.role not in {"editor", "admin"}:
        raise HTTPException(status_code=403, detail="Editor or administrator role required")
    if payload.stage == "sme" and actor.role not in {"sme", "admin"}:
        raise HTTPException(status_code=403, detail="SME or administrator role required")
    expected_status = "machine_validated" if payload.stage == "editor" else "editor_reviewed"
    if question.status != expected_status:
        raise HTTPException(status_code=409, detail=f"{payload.stage} review requires question status {expected_status}")
    missing = sorted(REVIEW_CHECKS[payload.stage] - {key for key, passed in payload.checklist.items() if passed})
    if payload.decision == "approved" and missing:
        raise HTTPException(status_code=422, detail={"message": "Required review checks are incomplete", "missing_checks": missing})
    if payload.stage == "sme":
        editor = db.scalar(select(QuestionReview).where(
            QuestionReview.question_id == question.id,
            QuestionReview.question_version == question.version,
            QuestionReview.stage == "editor",
            QuestionReview.decision == "approved",
        ).order_by(QuestionReview.created_at.desc()))
        if not editor:
            raise HTTPException(status_code=409, detail="An editor approval for this version is required")
        if editor.reviewer_user_id == actor.id:
            raise HTTPException(status_code=409, detail="SME approval must be independent from editor approval")
    review = QuestionReview(
        question_id=question.id, question_version=question.version, stage=payload.stage,
        decision=payload.decision, reviewer_user_id=actor.id,
        checklist=payload.checklist, notes=payload.notes,
    )
    db.add(review)
    if payload.decision == "approved":
        if payload.stage == "sme" and (question.generation_provenance or {}).get("import_kind") == "video_transcript_candidate":
            source = db.get(Source, question.source_id) if question.source_id else None
            if not (payload.checklist.get("source_rights_verified") and source and source.approved and source.rights_status == RightsStatus.DERIVATIVE_GENERATION_ALLOWED.value):
                raise HTTPException(status_code=422, detail="Video-derived questions require verified source rights before SME approval")
            question.generation_provenance = {**(question.generation_provenance or {}), "import_kind": "video_transcript_approved", "review_status": "approved"}
        question.status = "editor_reviewed" if payload.stage == "editor" else "sme_approved"
    else:
        question.status = "draft"
    _audit(db, actor, "question.review", "question", question.id, stage=payload.stage, decision=payload.decision, version=question.version)
    db.commit()
    db.refresh(review)
    return {"review_id": review.id, "question_id": question.id, "version": question.version, "status": question.status}


@router.post("/content/questions/{question_id}/publish")
def publish_question(question_id: int, db: Session = Depends(get_db), actor: User = Depends(require_content_staff)):
    if actor.role not in {"sme", "admin"}:
        raise HTTPException(status_code=403, detail="SME or administrator role required")
    question = db.get(Question, question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    if question.status != "sme_approved":
        raise HTTPException(status_code=409, detail="Current question version requires editor and independent SME approval")
    blockers = []
    if (question.generation_provenance or {}).get("import_kind") == "video_transcript_candidate":
        blockers.append("video_source_rights_not_verified")
    if not (question.validation_report or {}).get("passed"):
        blockers.append("machine_validation_not_passed")
    if not question.citations:
        blockers.append("citations_required")
    similarity = question.similarity_report or build_similarity_report(
        db, question.stem, question.choices or [], exclude_question_id=question.id
    )
    question.similarity_report = similarity
    if similarity.get("outcome") == "blocked":
        blockers.append("similarity_blocked")
    claim_ids = {citation.get("claim_id") for citation in question.citations if citation.get("claim_id")}
    approved_claims = db.scalars(select(ScientificClaim).where(
        ScientificClaim.id.in_(claim_ids), ScientificClaim.approved.is_(True),
        ScientificClaim.source_snapshot_id.is_not(None),
    )).all() if claim_ids else []
    if len(approved_claims) != len(claim_ids):
        blockers.append("approved_claim_evidence_required")
    claims_by_id = {claim.id: claim for claim in approved_claims}
    for citation in question.citations:
        claim = claims_by_id.get(citation.get("claim_id"))
        if claim and citation.get("source_id") != claim.source_id:
            blockers.append("citation_source_claim_mismatch")
            break
    if blockers:
        db.rollback()
        raise HTTPException(status_code=409, detail={"message": "Question is not release-ready", "blockers": blockers})
    question.status = "published"
    _audit(db, actor, "question.publish", "question", question.id, version=question.version)
    db.commit()
    return {"question_id": question.id, "version": question.version, "status": question.status}


@router.get("/content/questions/calibration-queue")
def calibration_queue(db: Session = Depends(get_db), actor: User = Depends(require_content_staff)):
    questions = db.scalars(select(Question).where(
        Question.status == "published"
    ).order_by(Question.created_at)).all()
    return [{
        "id": question.id, "version": question.version, "event_id": question.event_id,
        "stem": question.stem, "choices": question.choices,
        **calculate_item_calibration(db, question),
    } for question in questions]


@router.post("/content/questions/{question_id}/calibration")
def calibrate_question(
    question_id: int, payload: QuestionCalibrationRequest,
    db: Session = Depends(get_db), actor: User = Depends(require_content_staff),
):
    if actor.role not in {"calibrator", "admin"}:
        raise HTTPException(status_code=403, detail="Calibrator or administrator role required")
    question = db.get(Question, question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    if question.status != "published":
        raise HTTPException(status_code=409, detail="Calibration requires a published practice question version")
    prior_reviewers = set(db.scalars(select(QuestionReview.reviewer_user_id).where(
        QuestionReview.question_id == question.id,
        QuestionReview.question_version == question.version,
        QuestionReview.decision == "approved",
    )).all())
    if actor.id in prior_reviewers:
        raise HTTPException(status_code=409, detail="Calibration review must be independent from editorial and SME approval")
    result = calculate_item_calibration(db, question)
    if payload.decision == "accepted" and not result["passed"]:
        raise HTTPException(status_code=409, detail={
            "message": "Pilot evidence does not meet calibration thresholds",
            "failures": result["failures"], "metrics": result["metrics"],
        })
    record = QuestionCalibration(
        question_id=question.id, question_version=question.version,
        sample_size=result["metrics"]["sample_size"], metrics=result["metrics"],
        thresholds=result["thresholds"], deterministic_passed=result["passed"],
        decision=payload.decision, reviewer_user_id=actor.id, notes=payload.notes,
    )
    db.add(record)
    if payload.decision == "accepted":
        question.status = "calibrated"
    _audit(db, actor, "question.calibrate", "question", question.id,
           version=question.version, decision=payload.decision, sample_size=record.sample_size)
    db.commit()
    db.refresh(record)
    return {
        "calibration_id": record.id, "question_id": question.id,
        "version": question.version, "status": question.status,
        "decision": record.decision, "metrics": record.metrics,
    }


@router.get("/events/{event_id}/blueprint")
def get_event_blueprint(event_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    """The event's test blueprint (LLM-analyzed if available, else derived from
    its question pool) plus how many questions are available to draw from."""
    event = db.get(Event, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    pool = event_question_pool(db, event)
    if not pool:
        raise HTTPException(status_code=409, detail="No questions available for this event yet")
    return {"event_id": event.id, "slug": event.slug, "pool_size": len(pool),
            "blueprint": blueprint_for(db, event, pool)}


@router.post("/exams/mock")
def create_mock_exam(
    payload: MockExamRequest, db: Session = Depends(get_db), user: User = Depends(current_user),
):
    """Assemble a fresh shuffled mock exam from an event's past-test question pool.
    Any signed-in student can generate one; each call is a new randomized draw."""
    event = db.get(Event, payload.event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    try:
        exam = assemble_mock_exam(
            db, event, size=payload.size, feedback_mode=payload.feedback_mode,
            shuffle_choices=payload.shuffle_choices, title=payload.title,
            use_blueprint=payload.use_blueprint,
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    _audit(db, user, "exam.mock_create", "exam", exam.id,
           event_id=event.id, size=len(exam.question_ids))
    db.commit()
    return {
        "exam_id": exam.id,
        "title": exam.title,
        "question_count": len(exam.question_ids),
        "duration_minutes": exam.duration_minutes,
        "feedback_mode": payload.feedback_mode,
        "release_class": exam.release_class,
    }


@router.post("/exams")
def create_exam(payload: ExamCreateRequest, db: Session = Depends(get_db), actor: User = Depends(require_exam_manager)):
    event = db.get(Event, payload.event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    coverage = event_source_coverage(db, event)
    if payload.release_class == "competition_ready":
        blockers = []
        if event.season_status != "current":
            blockers.append("event_is_not_current_season")
        if not coverage["summary"]["competition_release_ready"]:
            blockers.append("event_source_coverage_not_release_ready")
        if blockers:
            raise HTTPException(status_code=409, detail={
                "message": "Competition-ready release is blocked",
                "blockers": blockers,
                "coverage": coverage["summary"],
                "next_step": "Resolve the event source-map and freshness gaps before release",
            })
    # The student-ready set is defined once in `student_visibility`; spelling it out here
    # again is how two places drift apart, which is the shape of every visibility defect
    # found in this codebase so far.
    allowed_statuses = (["calibrated"] if payload.release_class == "competition_ready"
                        else sorted(sv.STUDENT_READY_ITEM_STATUSES))
    questions = db.scalars(
        select(Question).where(
            Question.event_id == event.id,
            Question.status.in_(allowed_statuses),
        ).limit(payload.question_count)
    ).all()
    if len(questions) < payload.question_count:
        raise HTTPException(status_code=409, detail={
            "message": "Not enough published questions for this exam",
            "requested": payload.question_count,
            "available": len(questions),
            "next_step": "Generate, validate, independently review, publish, and calibrate questions required for this release class",
        })
    selected = questions[:payload.question_count]
    if payload.release_class == "competition_ready":
        missing_calibration = []
        for question in selected:
            calibration = db.scalar(select(QuestionCalibration).where(
                QuestionCalibration.question_id == question.id,
                QuestionCalibration.question_version == question.version,
                QuestionCalibration.decision == "accepted",
                QuestionCalibration.deterministic_passed.is_(True),
            ).order_by(QuestionCalibration.created_at.desc(), QuestionCalibration.id.desc()))
            if not calibration:
                missing_calibration.append(question.id)
        if missing_calibration:
            raise HTTPException(status_code=409, detail={
                "message": "Competition-ready release requires accepted calibration evidence",
                "blockers": ["calibration_evidence_missing"],
                "question_ids": missing_calibration,
            })
    release_class = payload.release_class
    if release_class == "reviewed_practice" and event.season_status != "current":
        release_class = "foundational_practice"
    coverage_snapshot = {
        "captured_at": _iso_utc(datetime.now(timezone.utc)),
        "event": coverage["event"],
        "summary": coverage["summary"],
        "sources": [{
            "source_id": row["source_id"], "coverage_state": row["coverage_state"],
            "source_universe_version": row["source_universe_version"],
        } for row in coverage["sources"]],
    }
    if payload.published:
        # This claims DISPOSITION_REVIEWED — "every item human-reviewed, fully serveable" —
        # on the strength of the caller passing published=True. The pool filter above should
        # already guarantee it; asserting it here means a future change to that filter fails
        # loudly instead of silently publishing unreviewed items, which is what
        # `mock_exam` does for the same reason.
        sv.assert_publishable(db, [q.id for q in selected], what="exam")
    exam = Exam(
        event_id=event.id, organization_id=actor.organization_id, title=payload.title,
        duration_minutes=payload.duration_minutes, question_ids=[q.id for q in selected],
        published=payload.published,
        disposition=(sv.DISPOSITION_REVIEWED if payload.published else sv.DISPOSITION_PENDING),
        release_class=release_class, coverage_snapshot=coverage_snapshot,
        published_by_user_id=actor.id if payload.published else None,
        published_at=datetime.now(timezone.utc) if payload.published else None,
        blueprint={"question_count": payload.question_count, "event": event.slug, "snapshot_schema": 1,
                   "requested_release_class": payload.release_class},
    )
    db.add(exam)
    db.flush()
    for position, question in enumerate(selected):
        db.add(ExamItem(
            exam_id=exam.id, question_id=question.id, question_version=question.version,
            position=position, snapshot=_snapshot_question(question),
        ))
    _audit(db, actor, "exam.create", "exam", exam.id, published=exam.published, question_count=len(selected))
    db.commit()
    db.refresh(exam)
    return {
        "id": exam.id, "title": exam.title, "duration_minutes": exam.duration_minutes,
        "question_count": len(selected), "published": exam.published,
        "release_class": exam.release_class,
    }


@router.get("/exams")
def list_exams(db: Session = Depends(get_db), user: User = Depends(current_user), event_id: int | None = None):
    # Ephemeral, per-student shuffled mock exams are not part of the shared catalog;
    # they are taken immediately after generation, not browsed here.
    query = select(Exam).where(Exam.published.is_(True), Exam.release_class != "mock_shuffled")
    if event_id is not None:
        query = query.where(Exam.event_id == event_id)
    if user.organization_id is not None:
        query = query.where((Exam.organization_id.is_(None)) | (Exam.organization_id == user.organization_id))
    else:
        query = query.where(Exam.organization_id.is_(None))
    exams = db.scalars(query.order_by(Exam.created_at.desc())).all()
    exams = [e for e in exams if not (e.blueprint or {}).get("target_student_id")
             or (e.blueprint or {}).get("target_student_id") == user.id]
    accommodation = _effective_accommodation(db, user)
    multiplier = accommodation.time_multiplier if accommodation else 1.0
    # An attempt left open by "Save & Exit" is resumable by design, but the card said
    # "Start Exam" and gave no sign one was waiting — so a student unknowingly resumed a
    # half-spent clock, and the open attempt silently disabled the tutor with nothing on
    # screen naming the exam responsible.
    open_attempts = {
        row.exam_id: row for row in db.scalars(select(Attempt).where(
            Attempt.user_id == user.id,
            Attempt.status.in_([AttemptStatus.IN_PROGRESS.value, "content_hold"]),
        )).all()
    }
    # Classify each paper once for this request. Pending and private assignments need
    # snapshot/provenance checks; repeating those checks for every card field was expensive.
    policies = {e.id: sv.exam_start_policy(db, e) for e in exams}
    release_classes = {e.id: _effective_release_class(db, e, disposition=policies[e.id][0]) for e in exams}
    # Even an unanswered strict attempt has a real deadline. An expired attempt is
    # offered as a result/new attempt, never silently restarted on the same clock.
    return [{
        "id": e.id, "title": e.title, "duration_minutes": e.duration_minutes,
        "effective_duration_minutes": math.ceil(e.duration_minutes * multiplier),
        "time_multiplier": multiplier,
        "accommodation_applied": multiplier > 1.0,
        "event_id": e.event.id, "event_slug": e.event.slug,
        "event": e.event.name, "event_division": e.event.division,
        "question_count": len(e.question_ids),
        "instructions": str((e.blueprint or {}).get("instructions") or ""),
        "event_season": e.event.season, "season_status": e.event.season_status,
        "disposition": sv.exam_disposition(e),
        "unreviewed": sv.is_unreviewed_practice(e),
        # `release_class` is a stored column; whether an attempt is allowed is decided by
        # `can_start_exam` from the DISPOSITION. They disagreed for 136 published exams —
        # every one advertised the startable `imported_practice` class and its badge, and
        # then answered the Start button with a 409. The catalogue now reports what the
        # start endpoint will actually do, and carries the refusal text with it so the card
        # can explain itself instead of appearing to do nothing.
        "release_class": release_classes[e.id],
        "release_label": RELEASE_LABELS.get(release_classes[e.id],
                                            UNKNOWN_RELEASE_LABEL),
        "startable": policies[e.id][1][0],
        "blocked_reason": policies[e.id][1][1],
        "paper_preview_url": _paper_preview_url(e),
        "corrected_edition": bool((e.blueprint or {}).get("corrected_edition")),
        "difficulty_calibration": (e.blueprint or {}).get("difficulty_calibration"),
        "open_attempt": (
            {"attempt_id": open_attempts[e.id].id,
             "deadline_at": open_attempts[e.id].deadline_at.isoformat()
             if open_attempts[e.id].deadline_at else None,
             "started_at": open_attempts[e.id].started_at.isoformat(),
             "paused": open_attempts[e.id].paused_at is not None,
             "expired": _attempt_expired(open_attempts[e.id]),
             "remaining_seconds": _remaining_seconds(open_attempts[e.id])}
            if e.id in open_attempts else None),
    } for e in exams]


def _exam_startability(db: Session, exam: Exam) -> tuple[bool, str]:
    """Exactly what `start_exam` will do, computed for the catalogue."""
    return sv.can_start_new_attempt(db, exam)


def _effective_release_class(db: Session, exam: Exam, *, disposition: str | None = None) -> str:
    """The release class the exam actually behaves as.

    A stored `imported_practice` on an exam whose disposition is `unreviewed_practice` is a
    promise the start endpoint will not keep. Report the disposition in that case, so the
    badge and the button agree with the server.
    """
    if _paper_preview_url(exam):
        return "ungraded_paper_preview"
    disposition = sv.exam_disposition(exam) if disposition is None else disposition
    if disposition == sv.DISPOSITION_PENDING:
        disposition = sv.classify_exam(db, exam)
    if disposition == sv.DISPOSITION_SOURCE_PAPER_PRACTICE:
        return "source_paper_practice"
    if exam.release_class in {"imported_practice", "machine_practice", "study_pack_practice", "source_paper_practice"} \
            and disposition == sv.DISPOSITION_UNREVIEWED_PRACTICE:
        return sv.DISPOSITION_UNREVIEWED_PRACTICE
    return exam.release_class


def _paper_preview_url(exam: Exam) -> str | None:
    from app.services.exam_preview import paper_preview_url
    return paper_preview_url(exam)


@router.post("/exams/{exam_id}/start")
def start_exam(
    exam_id: int, x_exam_client_session: str | None = Header(default=None),
    db: Session = Depends(get_db), user: User = Depends(current_user),
):
    if x_exam_client_session and (
        not 8 <= len(x_exam_client_session) <= 80
        or not all(character.isalnum() or character in {"-", "_"} for character in x_exam_client_session)
    ):
        raise HTTPException(status_code=422, detail="Invalid exam client session identifier")
    exam = db.get(Exam, exam_id)
    held_attempt = db.scalar(select(Attempt).where(
        Attempt.exam_id == exam_id, Attempt.user_id == user.id,
        Attempt.status == "content_hold",
    ))
    if held_attempt:
        raise HTTPException(status_code=409, detail="This attempt is temporarily paused while a reported content issue is reviewed; your saved responses are preserved")
    if not exam:
        raise HTTPException(status_code=404, detail="Published exam not found")
    if (exam.blueprint or {}).get("target_student_id") not in {None, user.id}:
        raise HTTPException(status_code=404, detail="Exam not found")
    # Phase 0: resumption is resolved BEFORE any publication/disposition gate. Withdrawing or
    # unpublishing an exam must never strand a student mid-attempt — their work continues from
    # immutable ExamItem snapshots. Only the creation of a *new* attempt is gated.
    resuming = db.scalar(select(Attempt).where(
        Attempt.exam_id == exam.id, Attempt.user_id == user.id,
        Attempt.status == AttemptStatus.IN_PROGRESS.value,
    ).with_for_update())
    previous_attempt_auto_submitted = False
    if resuming and _attempt_expired(resuming):
        if not exam.published and not _has_saved_answers(db, resuming):
            raise HTTPException(status_code=404, detail="Published exam not found")
        # The deadline already ended this attempt in spirit; make it so in fact, then treat
        # the click as what the student meant: begin again. This used to 409 with "reopen the
        # exam to begin a permitted new attempt" — an instruction to click the same button a
        # second time, which reads as the button being broken. An expired attempt is not a
        # resumption, so the fresh attempt below still clears every new-attempt gate.
        _finalize_graded(db, resuming, submission_kind="deadline_expired")
        previous_attempt_auto_submitted = True
        resuming = None
    if not resuming:
        if not exam.published:
            raise HTTPException(status_code=404, detail="Published exam not found")
        allowed, reason = sv.can_start_new_attempt(db, exam)
        if not allowed:
            raise HTTPException(status_code=409, detail=reason)
    if exam.organization_id is not None and exam.organization_id != user.organization_id:
        raise HTTPException(status_code=404, detail="Exam not found")
    existing = db.scalar(select(Attempt).where(
        Attempt.exam_id == exam.id, Attempt.user_id == user.id,
        Attempt.status == AttemptStatus.IN_PROGRESS.value,
    ))
    if existing:
        lease_fresh = bool(
            existing.client_lease_at
            and datetime.now(timezone.utc) - _aware(existing.client_lease_at) < timedelta(seconds=90)
        )
        if (x_exam_client_session and existing.active_client_session_id
                and existing.active_client_session_id != x_exam_client_session and lease_fresh):
            raise HTTPException(status_code=409, detail="This exam is already active in another browser tab or device; close it or wait 90 seconds before recovering here")
    items = db.scalars(select(ExamItem).where(ExamItem.exam_id == exam.id).order_by(ExamItem.position)).all()
    signed_urls = _exam_asset_urls(items)
    required_keys = {a['storage_key'] for item in items for a in item.snapshot.get('assets', [])
                     if isinstance(a, dict) and a.get('storage_key') and not a.get('url')
                     and not item.snapshot.get('figure_missing')
                     and (item.snapshot.get('answer_spec') or {}).get('scored') is not False
                     and is_gradeable(item.snapshot['question_type'], item.snapshot.get('answer_spec') or {})}
    if required_keys - signed_urls.keys():
        raise HTTPException(status_code=503, detail="Exam figures could not be loaded. Please try again; your saved answers are preserved.")
    if existing:
        changed = False
        if existing.paused_at is not None:
            # The clock was stopped at `paused_at`; move the deadline forward by however long
            # the student was away, so they resume with exactly the time that was left.
            paused_for = datetime.now(timezone.utc) - _aware(existing.paused_at)
            if existing.deadline_at is not None:
                existing.deadline_at = _aware(existing.deadline_at) + paused_for
            existing.paused_at = None
            _audit(db, user, "attempt.resume", "attempt", existing.id,
                   paused_seconds=int(paused_for.total_seconds()))
            changed = True
        if x_exam_client_session:
            existing.active_client_session_id = x_exam_client_session
            existing.client_lease_at = datetime.now(timezone.utc)
            changed = True
        if changed:
            db.commit()
        attempt = existing
    else:
        now = datetime.now(timezone.utc)
        accommodation = _effective_accommodation(db, user, now)
        time_multiplier = accommodation.time_multiplier if accommodation else 1.0
        attempt = Attempt(
            exam_id=exam.id, user_id=user.id, started_at=now,
            deadline_at=now + timedelta(minutes=exam.duration_minutes * time_multiplier),
            time_multiplier=time_multiplier,
            active_client_session_id=x_exam_client_session,
            client_lease_at=now if x_exam_client_session else None,
        )
        db.add(attempt)
        db.flush()
        _audit(db, user, "attempt.start", "attempt", attempt.id, exam_id=exam.id,
               time_multiplier=time_multiplier)
        db.commit()
        db.refresh(attempt)
    responses = db.scalars(select(Response).where(Response.attempt_id == attempt.id)).all()
    response_by_question = {response.question_id: response for response in responses}
    return {
        "attempt_id": attempt.id, "title": exam.title,
        # Whether "Save & Exit" stops the clock for this paper; the runner words its leave
        # dialog from this rather than promising a pause that would not happen.
        "pausable": _exam_pausable(exam),
        # Tells the runner to say what just happened — the prior attempt was graded at its
        # deadline and this is a fresh one — instead of silently presenting an empty paper.
        "previous_attempt_auto_submitted": previous_attempt_auto_submitted,
        # The runner's provenance banner is chosen from this. It must be the class the exam
        # actually behaves as, for the same reason the catalogue reports it that way.
        "release_class": _effective_release_class(db, exam),
        "feedback_mode": (exam.blueprint or {}).get("feedback_mode", "after_submit"),
        "release_label": RELEASE_LABELS.get(_effective_release_class(db, exam),
                                            UNKNOWN_RELEASE_LABEL),
        # the banner in the exam runner is driven by the same rule that decides whether the
        # exam may be served, so a labelling gap cannot open between them
        "unreviewed": sv.is_unreviewed_practice(exam),
        "scoring_summary": (exam.blueprint or {}).get("scoring_summary"),
        "instructions": str((exam.blueprint or {}).get("instructions") or ""),
        "corrected_edition": bool((exam.blueprint or {}).get("corrected_edition")),
        "edition_note": (exam.blueprint or {}).get("edition_note", ""),
        "duration_minutes": math.ceil(exam.duration_minutes * attempt.time_multiplier),
        "base_duration_minutes": exam.duration_minutes,
        "time_multiplier": attempt.time_multiplier,
        "accommodation_applied": attempt.time_multiplier > 1.0,
        "started_at": _iso_utc(attempt.started_at), "deadline_at": _iso_utc(attempt.deadline_at),
        "questions": [{
            "id": item.question_id, "stem": item.snapshot["stem"],
            "choices": item.snapshot.get("choices", []),
            "assets": _resolve_asset_urls(item.snapshot.get("assets", []), signed_urls),
            "figure_missing": bool(item.snapshot.get("figure_missing")),
            "scored": is_gradeable(item.snapshot["question_type"], item.snapshot.get("answer_spec") or {}) and not item.snapshot.get("figure_missing", False),
            "scoring_note": item.snapshot.get("scoring_note", ""),
            "question_type": item.snapshot["question_type"],
            "points": float((item.snapshot.get("answer_spec") or {}).get("points", 1)),
            "presentation": (attempt_presentation(item, items)
                             if (exam.blueprint or {}).get('target_student_id') else item.snapshot.get("presentation", {})),
            "estimated_seconds": item.snapshot.get("estimated_seconds", 90),
            "version": item.question_version,
            "saved_answer": response_by_question[item.question_id].answer if item.question_id in response_by_question else None,
            "saved_confidence": response_by_question[item.question_id].confidence if item.question_id in response_by_question else None,
            "saved_sequence_number": response_by_question[item.question_id].sequence_number if item.question_id in response_by_question else 0,
            "saved_time_spent_seconds": response_by_question[item.question_id].time_spent_seconds if item.question_id in response_by_question else 0,
        } for item in items],
        "restored_response_count": len(responses),
        "strict_timer": True,
        "server_now": _iso_utc(datetime.now(timezone.utc)),
    }


def _has_saved_answers(db: Session, attempt) -> bool:
    return db.scalar(select(Response.id).where(Response.attempt_id == attempt.id).limit(1)) is not None


def _attempt_expired(attempt) -> bool:
    """Past its deadline AND running. A paused attempt's clock is stopped, so it cannot be late."""
    return (attempt.paused_at is None and attempt.deadline_at is not None
            and datetime.now(timezone.utc) >= _aware(attempt.deadline_at))


def _exam_pausable(exam) -> bool:
    """All exams use strict elapsed time; leaving a page never pauses its clock."""
    return False


def _remaining_seconds(attempt) -> int | None:
    """Time left on the clock: frozen at `paused_at` while paused, otherwise live."""
    if attempt.deadline_at is None:
        return None
    reference = _aware(attempt.paused_at) if attempt.paused_at else datetime.now(timezone.utc)
    return max(0, int((_aware(attempt.deadline_at) - reference).total_seconds()))


def _ensure_editable(db: Session, attempt: Attempt) -> None:
    if attempt.status == "content_hold":
        raise HTTPException(status_code=409, detail="This attempt is paused for content review; your prior responses remain saved")
    if attempt.status != AttemptStatus.IN_PROGRESS.value:
        raise HTTPException(status_code=409, detail="Attempt is not editable")
    if attempt.paused_at is not None:
        raise HTTPException(status_code=409, detail="This test is paused; resume it from Practice & Exams to keep answering")
    if attempt.deadline_at and datetime.now(timezone.utc) >= _aware(attempt.deadline_at):
        _finalize_graded(db, attempt, submission_kind="deadline_expired")
        db.commit()
        raise HTTPException(status_code=409, detail="Exam time expired; attempt was automatically submitted")


@router.put("/attempts/{attempt_id}/responses")
def save_response(attempt_id: int, payload: ResponseSaveRequest, db: Session = Depends(get_db), user: User = Depends(current_user)):
    attempt = db.scalar(select(Attempt).where(Attempt.id == attempt_id).with_for_update())
    if not attempt or attempt.user_id != user.id:
        raise HTTPException(status_code=404, detail="Attempt not found")
    _ensure_editable(db, attempt)
    item = db.scalar(select(ExamItem).where(ExamItem.exam_id == attempt.exam_id, ExamItem.question_id == payload.question_id))
    if not item:
        raise HTTPException(status_code=400, detail="Question not in exam")
    serialized_answer = json.dumps(payload.answer, sort_keys=True, separators=(",", ":"))
    if len(serialized_answer.encode()) > 10_000:
        raise HTTPException(status_code=422, detail="Answer payload is too large")
    allowed_metadata = {"offline_replay", "client_session_id", "connection", "user_agent_family", "timing_version"}
    if set(payload.client_metadata) - allowed_metadata:
        raise HTTPException(status_code=422, detail="Unsupported client metadata")
    client_metadata = {
        key: (str(value)[:160] if not isinstance(value, bool) else value)
        for key, value in payload.client_metadata.items()
    }
    client_session_id = client_metadata.get("client_session_id")
    if (attempt.active_client_session_id and client_session_id != attempt.active_client_session_id):
        raise HTTPException(status_code=409, detail="This save came from a browser tab that no longer owns the active exam session")
    if client_session_id:
        attempt.client_lease_at = datetime.now(timezone.utc)
    duplicate_revision = db.scalar(select(ResponseRevision).where(
        ResponseRevision.idempotency_key == payload.idempotency_key,
        ResponseRevision.attempt_id == attempt.id,
        ResponseRevision.question_id == payload.question_id,
    ))
    if duplicate_revision:
        response = db.get(Response, duplicate_revision.response_id)
        return {
            "saved": True, "duplicate": True,
            "sequence_number": duplicate_revision.sequence_number,
            "revision_id": duplicate_revision.id, "updated_at": response.updated_at,
        }
    response = db.scalar(select(Response).where(
        Response.attempt_id == attempt.id, Response.question_id == payload.question_id
    ))
    if response and payload.sequence_number <= response.sequence_number:
        raise HTTPException(status_code=409, detail="Stale response update")
    if not response:
        response = Response(attempt_id=attempt.id, question_id=payload.question_id)
        db.add(response)
        db.flush()
    previous = db.scalar(select(ResponseRevision).where(
        ResponseRevision.response_id == response.id
    ).order_by(ResponseRevision.sequence_number.desc(), ResponseRevision.id.desc()))
    response.answer = payload.answer
    response.confidence = payload.confidence
    response.time_spent_seconds = payload.time_spent_seconds
    response.sequence_number = payload.sequence_number
    response.idempotency_key = payload.idempotency_key
    db.add(response)
    revision_state = {
        "answer": payload.answer, "confidence": payload.confidence,
        "time_spent_seconds": payload.time_spent_seconds,
        "sequence_number": payload.sequence_number,
    }
    revision_hash = hashlib.sha256(json.dumps(
        revision_state, sort_keys=True, separators=(",", ":")
    ).encode()).hexdigest()
    revision = ResponseRevision(
        response_id=response.id, attempt_id=attempt.id, question_id=payload.question_id,
        previous_revision_id=previous.id if previous else None,
        answer=payload.answer, confidence=payload.confidence,
        time_spent_seconds=payload.time_spent_seconds,
        sequence_number=payload.sequence_number,
        idempotency_key=payload.idempotency_key, content_hash=revision_hash,
        client_metadata=client_metadata,
    )
    db.add(revision)
    db.flush()
    _audit(db, user, "response.revision_accept", "response_revision", revision.id,
           attempt_id=attempt.id, question_id=payload.question_id,
           sequence_number=payload.sequence_number, offline_replay=bool(client_metadata.get("offline_replay")))
    db.commit()
    db.refresh(response)
    return {"saved": True, "duplicate": False, "sequence_number": response.sequence_number,
            "revision_id": revision.id, "content_hash": revision.content_hash, "updated_at": response.updated_at}


@router.post("/attempts/{attempt_id}/pause")
def pause_attempt(
    attempt_id: int, x_exam_client_session: str | None = Header(default=None),
    db: Session = Depends(get_db), user: User = Depends(current_user),
):
    """Legacy clients receive a clear refusal: every exam now has a strict clock."""
    attempt = db.get(Attempt, attempt_id)
    if not attempt or attempt.user_id != user.id:
        raise HTTPException(status_code=404, detail="Attempt not found")
    if attempt.status != AttemptStatus.IN_PROGRESS.value:
        raise HTTPException(status_code=409, detail="Attempt is not in progress")
    if _attempt_expired(attempt):
        _finalize_graded(db, attempt, submission_kind="deadline_expired")
        db.commit()
        raise HTTPException(status_code=409, detail="Exam time expired; attempt was automatically submitted")
    raise HTTPException(status_code=409, detail="All exams use strict timing; the clock cannot be paused")


@router.get("/attempts/{attempt_id}/clock")
def attempt_clock(attempt_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Read the authoritative clock without trusting the device's wall-clock time."""
    attempt = db.get(Attempt, attempt_id)
    if not attempt or attempt.user_id != user.id:
        raise HTTPException(status_code=404, detail="Attempt not found")
    now = datetime.now(timezone.utc)
    reference = _aware(attempt.paused_at) if attempt.paused_at else now
    remaining_ms = (max(0, (_aware(attempt.deadline_at) - reference).total_seconds() * 1000)
                    if attempt.deadline_at else 0)
    return {"attempt_id": attempt.id, "status": attempt.status, "strict_timer": True,
            "server_now": _iso_utc(now), "deadline_at": _iso_utc(attempt.deadline_at),
            "remaining_ms": remaining_ms, "expired": _attempt_expired(attempt),
            "legacy_paused": attempt.paused_at is not None}


@router.post("/attempts/{attempt_id}/submit")
def submit_attempt(
    attempt_id: int, x_exam_client_session: str | None = Header(default=None),
    db: Session = Depends(get_db), user: User = Depends(current_user),
):
    attempt = db.scalar(select(Attempt).where(Attempt.id == attempt_id).with_for_update())
    if not attempt or attempt.user_id != user.id:
        raise HTTPException(status_code=404, detail="Attempt not found")
    # An attempt past its deadline is no longer anyone's to hold: a student returning from a
    # different browser must be able to collect the result without waiting out a stale lease.
    if attempt.status == AttemptStatus.IN_PROGRESS.value and attempt.paused_at is not None:
        # A second tab left open on the exam hits zero on its own timer and auto-submits. The
        # lease was cleared by the pause, so nothing else would stop it from grading a paused
        # attempt at its old deadline. A pause ends only by resuming.
        raise HTTPException(status_code=409, detail="This test is paused; resume it from Practice & Exams to finish or submit it")
    expired = attempt.status == AttemptStatus.IN_PROGRESS.value and _attempt_expired(attempt)
    if (not expired and attempt.active_client_session_id and
            x_exam_client_session != attempt.active_client_session_id):
        raise HTTPException(status_code=409, detail="Only the browser session that owns this exam may submit it")
    if attempt.status == AttemptStatus.IN_PROGRESS.value:
        attempt = _finalize_graded(
            db, attempt, submission_kind="deadline_expired" if expired else "manual")
        _audit(db, user, "attempt.submit", "attempt", attempt.id, score=attempt.score, max_score=attempt.max_score)
        db.commit()
    return {"id": attempt.id, "status": attempt.status, "score": attempt.score, "max_score": attempt.max_score}


@router.get("/attempts/{attempt_id}/review")
def review_attempt(attempt_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    attempt = db.get(Attempt, attempt_id)
    if not attempt or attempt.user_id != user.id:
        raise HTTPException(status_code=404, detail="Attempt not found")
    cases = db.scalars(select(RemediationCase).where(RemediationCase.attempt_id == attempt.id)).all()
    items = db.scalars(select(ExamItem).where(
        ExamItem.exam_id == attempt.exam_id
    ).order_by(ExamItem.position)).all()
    challenges = db.scalars(select(ContentChallenge).where(
        ContentChallenge.user_id == user.id, ContentChallenge.attempt_id == attempt.id,
    )).all()
    challenge_by_question = {challenge.question_id: challenge for challenge in challenges}
    return {
        "attempt": {"id": attempt.id, "score": attempt.score, "max_score": attempt.max_score, "status": attempt.status},
        "remediation_cases": [{
            "id": c.id, "question_id": c.question_id, "error_type": c.error_type,
            "status": c.status, "diagnosis": c.diagnosis, "plan": c.plan,
            "student_reflection": c.student_reflection,
            "next_review_at": (c.plan or {}).get("next_review_at"),
        } for c in cases],
        "challengeable_items": [{
            "question_id": item.question_id,
            "question_version": item.question_version,
            "position": display_position,
            "stem": item.snapshot["stem"],
            "challenge": ({
                "id": challenge_by_question[item.question_id].id,
                "status": challenge_by_question[item.question_id].status,
                "category": challenge_by_question[item.question_id].category,
                "public_note": (challenge_by_question[item.question_id].resolution or {}).get("public_note", ""),
            } if item.question_id in challenge_by_question else None),
        } for display_position, item in enumerate(items, 1)],
    }


@router.post("/attempts/{attempt_id}/retry-grading")
def retry_attempt_grading(attempt_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    attempt = db.get(Attempt, attempt_id)
    if not attempt or attempt.user_id != user.id:
        raise HTTPException(status_code=404, detail="Attempt not found")
    if attempt.status != AttemptStatus.SUBMITTED.value or attempt.score is not None:
        raise HTTPException(status_code=409, detail="This attempt is not waiting for grading")
    attempt = _finalize_graded(db, attempt, submission_kind="grading_retry")
    _audit(db, user, "attempt.retry_grading", "attempt", attempt.id, pending=attempt.score is None)
    db.commit()
    return {"id": attempt.id, "status": attempt.status, "score": attempt.score, "max_score": attempt.max_score}


def _reference_answer(snapshot: dict) -> str:
    spec = snapshot.get("answer_spec", {}) or {}
    if snapshot.get("question_type") == "single_choice":
        idx = spec.get("correct_index")
        choices = snapshot.get("choices", []) or []
        return str(choices[idx]) if isinstance(idx, int) and 0 <= idx < len(choices) else ""
    answer = str(spec.get("answer", "")).strip()
    accepted = [str(a) for a in (spec.get("accepted") or []) if str(a).strip() and str(a).strip() != answer]
    if accepted:
        answer = f"{answer} (also accepted: {', '.join(accepted)})" if answer else ", ".join(accepted)
    rubric = str(spec.get("rubric", "")).strip()
    return f"{answer} — {rubric}" if rubric else answer


@router.post("/attempts/{attempt_id}/questions/{question_id}/check")
def check_response(
    attempt_id: int, question_id: int,
    db: Session = Depends(get_db), user: User = Depends(current_user),
):
    """Per-question immediate feedback (mode 2). Grades the currently saved answer
    and reveals the reference answer. Only allowed on per_question exams."""
    attempt = db.get(Attempt, attempt_id)
    if not attempt or attempt.user_id != user.id:
        raise HTTPException(status_code=404, detail="Attempt not found")
    exam = db.get(Exam, attempt.exam_id)
    if (exam.blueprint or {}).get("feedback_mode") != "per_question":
        raise HTTPException(status_code=409, detail="This exam does not provide per-question feedback")
    item = db.scalar(select(ExamItem).where(
        ExamItem.exam_id == attempt.exam_id, ExamItem.question_id == question_id,
    ))
    if not item:
        raise HTTPException(status_code=404, detail="Question not part of this exam")
    response = db.scalar(select(Response).where(
        Response.attempt_id == attempt.id, Response.question_id == question_id,
    ))
    if not response:
        raise HTTPException(status_code=409, detail="Answer this question before checking it")
    question = _question_from_snapshot(item)
    try:
        correct, points, diagnostic = grade_single(item.snapshot, response.answer or {})
    except ModelProviderError:
        raise HTTPException(status_code=503, detail="Your answer is saved. Written-answer grading is temporarily unavailable; please retry.")
    return {
        "question_id": question_id,
        "correct": correct,
        "points_awarded": points,
        "max_points": float(question.answer_spec.get("points", 1)),
        "your_answer": response.answer,
        "reference_answer": _reference_answer(item.snapshot),
        "explanation": item.snapshot.get("explanation", ""),
        "diagnostic": diagnostic,
    }


@router.get("/attempts/{attempt_id}/answers")
def attempt_answers(attempt_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    """End-of-exam answer key (mode 1): per-question correctness + reference answers,
    available only once the attempt has been submitted/scored."""
    attempt = db.get(Attempt, attempt_id)
    if not attempt or attempt.user_id != user.id:
        raise HTTPException(status_code=404, detail="Attempt not found")
    if attempt.status not in {AttemptStatus.SUBMITTED.value, AttemptStatus.SCORED.value,
                              "remediation_open", "remediation_complete"}:
        raise HTTPException(status_code=409, detail="Answers are revealed after you submit the exam")
    exam = db.get(Exam, attempt.exam_id)
    if exam and exam.release_class == "competition_ready":
        raise HTTPException(status_code=403, detail="The answer key is not released for competition-ready exams")
    items = db.scalars(select(ExamItem).where(
        ExamItem.exam_id == attempt.exam_id
    ).order_by(ExamItem.position)).all()
    responses = {r.question_id: r for r in db.scalars(select(Response).where(
        Response.attempt_id == attempt.id
    )).all()}
    from app.services.grade_feedback import answer_state, breakdown
    signed_urls = _exam_asset_urls(items)
    questions = []
    for display_position, item in enumerate(items, 1):
        question = _question_from_snapshot(item)
        response = responses.get(item.question_id)
        if response and response.is_correct is None:
            # Intentionally excluded by finalize (ungradeable / figure-missing):
            # show it as "not scored", never re-score it into a wrong answer.
            correct, points, scored = None, 0.0, False
        elif response:
            correct, points, scored = response.is_correct, response.points_awarded, True
        else:
            correct, points, _ = score_response(question, {})
            scored = True
        # Surface the specific misconception behind the student's wrong choice.
        selected = (response.answer or {}).get("selected_index") if response else None
        misconception = None
        if correct is False and isinstance(selected, int):
            misconception = ((item.snapshot.get("answer_spec") or {}).get(
                "misconception_by_choice") or {}).get(str(selected))
        questions.append({
            "misconception": misconception,
            "question_id": item.question_id,
            "position": display_position,
            "stem": item.snapshot["stem"],
            "question_type": item.snapshot["question_type"],
            "assets": _resolve_asset_urls(item.snapshot.get("assets", []), signed_urls),
            "presentation": item.snapshot.get("presentation", {}),
            "choices": item.snapshot.get("choices", []),
            "answer_state": answer_state(response.answer if response else {}, correct, points,
                pending=bool(response and (response.diagnostic or {}).get('grading_pending')), scored=scored),
            "grading_breakdown": breakdown(item.snapshot, (response.diagnostic or {}) if response else {}),
            "your_answer": response.answer if response else None,
            "correct": correct,
            "scored": scored,
            "grading_pending": bool(response and (response.diagnostic or {}).get("grading_pending")),
            "points_awarded": points,
            "max_points": float(question.answer_spec.get("points", 1)) if scored else 0.0,
            "reference_answer": _reference_answer(item.snapshot),
            "explanation": item.snapshot.get("explanation", ""),
            "grader": (response.diagnostic or {}).get("grader", "deterministic") if response else "deterministic",
            "rationale": (response.diagnostic or {}).get("rationale", "") if response else "",
        })
    return {
        "attempt_id": attempt.id,
        "feedback_mode": (exam.blueprint or {}).get("feedback_mode", "after_submit"),
        "score": attempt.score,
        "max_score": attempt.max_score,
        "questions": questions,
    }


@router.post("/attempts/{attempt_id}/challenges")
def submit_content_challenge(
    attempt_id: int, payload: ContentChallengeCreateRequest,
    db: Session = Depends(get_db), user: User = Depends(current_user),
):
    attempt = db.get(Attempt, attempt_id)
    if not attempt or attempt.user_id != user.id or not attempt.submitted_at:
        raise HTTPException(status_code=404, detail="Completed attempt not found")
    item = db.scalar(select(ExamItem).where(
        ExamItem.exam_id == attempt.exam_id, ExamItem.question_id == payload.question_id,
    ))
    if not item:
        raise HTTPException(status_code=400, detail="Question does not belong to this attempt")
    existing = db.scalar(select(ContentChallenge).where(
        ContentChallenge.user_id == user.id, ContentChallenge.attempt_id == attempt.id,
        ContentChallenge.question_id == item.question_id,
    ))
    if existing:
        raise HTTPException(status_code=409, detail="You already reported this question; track its status in your exam review")
    challenge = ContentChallenge(
        user_id=user.id, attempt_id=attempt.id, exam_id=attempt.exam_id,
        question_id=item.question_id, question_version=item.question_version,
        category=payload.category, description=payload.description,
    )
    db.add(challenge)
    db.flush()
    db.add(ContentChallengeEvent(
        challenge_id=challenge.id, actor_user_id=user.id, event_type="submitted",
        from_status=None, to_status="submitted", details={"category": challenge.category},
    ))
    _audit(db, user, "content_challenge.submit", "content_challenge", challenge.id,
           attempt_id=attempt.id, question_id=item.question_id, question_version=item.question_version)
    db.commit()
    return {"id": challenge.id, "status": challenge.status, "question_id": challenge.question_id}


@router.get("/me/challenges")
def my_content_challenges(db: Session = Depends(get_db), user: User = Depends(current_user)):
    rows = db.scalars(select(ContentChallenge).where(
        ContentChallenge.user_id == user.id
    ).order_by(ContentChallenge.created_at.desc())).all()
    return [{
        "id": row.id, "attempt_id": row.attempt_id, "question_id": row.question_id,
        "category": row.category, "status": row.status, "severity": row.severity,
        "public_note": (row.resolution or {}).get("public_note", ""),
        "created_at": _iso_utc(row.created_at), "resolved_at": _iso_utc(row.resolved_at),
    } for row in rows]


@router.get("/notifications")
def list_notifications(db: Session = Depends(get_db), user: User = Depends(current_user)):
    rows = db.scalars(select(UserNotification).where(
        UserNotification.user_id == user.id
    ).order_by(UserNotification.created_at.desc(), UserNotification.id.desc()).limit(50)).all()
    unread = db.scalar(select(func.count(UserNotification.id)).where(
        UserNotification.user_id == user.id, UserNotification.read_at.is_(None),
    )) or 0
    return {
        "unread_count": int(unread),
        "notifications": [{
            "id": row.id, "type": row.notification_type, "title": row.title,
            "body": row.body, "action_url": row.action_url,
            "read": row.read_at is not None, "created_at": _iso_utc(row.created_at),
            "metadata": row.metadata_json,
        } for row in rows],
    }


@router.post("/notifications/{notification_id}/read")
def read_notification(notification_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    notification = db.get(UserNotification, notification_id)
    if not notification or notification.user_id != user.id:
        raise HTTPException(status_code=404, detail="Notification not found")
    if not notification.read_at:
        notification.read_at = datetime.now(timezone.utc)
        db.commit()
    return {"id": notification.id, "read": True}


@router.post("/notifications/read-all")
def read_all_notifications(db: Session = Depends(get_db), user: User = Depends(current_user)):
    rows = db.scalars(select(UserNotification).where(
        UserNotification.user_id == user.id, UserNotification.read_at.is_(None),
    )).all()
    now = datetime.now(timezone.utc)
    for row in rows:
        row.read_at = now
    db.commit()
    return {"read": len(rows)}


@router.get("/content/challenges")
def list_content_challenges(db: Session = Depends(get_db), actor: User = Depends(require_content_staff)):
    rows = db.scalars(select(ContentChallenge).order_by(
        ContentChallenge.resolved_at.is_not(None), ContentChallenge.created_at
    ).limit(50)).all()
    result = []
    for row in rows:
        item = db.scalar(select(ExamItem).where(
            ExamItem.exam_id == row.exam_id, ExamItem.question_id == row.question_id,
            ExamItem.question_version == row.question_version,
        ))
        duplicate_count = db.scalar(select(func.count(ContentChallenge.id)).where(
            ContentChallenge.question_id == row.question_id,
            ContentChallenge.question_version == row.question_version,
        )) or 0
        result.append({
            "id": row.id, "question_id": row.question_id, "question_version": row.question_version,
            "attempt_id": row.attempt_id, "exam_id": row.exam_id, "category": row.category,
            "description": row.description, "status": row.status, "severity": row.severity,
            "stem": item.snapshot["stem"] if item else "Question snapshot unavailable",
            "choices": item.snapshot.get("choices", []) if item else [],
            "original_answer_spec": item.snapshot.get("answer_spec", {}) if item else {},
            "report_count_for_version": int(duplicate_count),
            "resolution": row.resolution, "created_at": _iso_utc(row.created_at),
        })
    return result


@router.post("/content/challenges/{challenge_id}/triage")
def triage_content_challenge(
    challenge_id: int, payload: ContentChallengeTriageRequest,
    db: Session = Depends(get_db), actor: User = Depends(require_content_staff),
):
    if actor.role not in {"editor", "sme", "admin"}:
        raise HTTPException(status_code=403, detail="Editor, SME, or administrator role required")
    challenge = db.get(ContentChallenge, challenge_id)
    if not challenge:
        raise HTTPException(status_code=404, detail="Challenge not found")
    if challenge.status != "submitted":
        raise HTTPException(status_code=409, detail="Only submitted challenges can be triaged")
    question = db.get(Question, challenge.question_id)
    items = db.scalars(select(ExamItem).where(
        ExamItem.question_id == challenge.question_id,
        ExamItem.question_version == challenge.question_version,
    )).all()
    exams = [db.get(Exam, exam_id) for exam_id in {item.exam_id for item in items}]
    hold = {
        "question_status_before_hold": question.status if question else None,
        "exam_publication_before_hold": {str(exam.id): exam.published for exam in exams if exam},
        "attempt_status_before_hold": {},
    }
    active_attempts = []
    if payload.severity in {"high", "critical"}:
        if question:
            question.status = "quarantined"
        for exam in exams:
            if exam:
                exam.published = False
        active_attempts = db.scalars(select(Attempt).where(
            Attempt.exam_id.in_([exam.id for exam in exams if exam]),
            Attempt.status == AttemptStatus.IN_PROGRESS.value,
        )).all() if exams else []
        for attempt in active_attempts:
            hold["attempt_status_before_hold"][str(attempt.id)] = attempt.status
            attempt.status = "content_hold"
    create_notification(
        db, user_id=challenge.user_id, notification_type="challenge_triaged",
        title="Your content report is under review",
        body=f"Content staff classified your report as {payload.severity} severity. You will receive the final decision here.",
        action_url="/#errors", dedupe_key=f"challenge:{challenge.id}:triaged:{challenge.user_id}",
        metadata={"challenge_id": challenge.id, "status": "triaged"},
    )
    for attempt in active_attempts:
        create_notification(
            db, user_id=attempt.user_id, notification_type="exam_content_hold",
            title="Your exam is temporarily paused",
            body="A potential content problem is under review. Your saved responses are preserved and no further action is needed yet.",
            action_url="/#overview", dedupe_key=f"challenge:{challenge.id}:hold:{attempt.user_id}",
            metadata={"challenge_id": challenge.id, "attempt_id": attempt.id},
        )
    challenge.status = "triaged"
    challenge.severity = payload.severity
    challenge.triaged_by_user_id = actor.id
    challenge.resolution = {"triage_note": payload.notes, "hold": hold}
    db.add(ContentChallengeEvent(
        challenge_id=challenge.id, actor_user_id=actor.id, event_type="triaged",
        from_status="submitted", to_status="triaged",
        details={"severity": payload.severity, "notes": payload.notes, "hold": hold},
    ))
    _audit(db, actor, "content_challenge.triage", "content_challenge", challenge.id,
           severity=payload.severity, exams_paused=sum(1 for exam in exams if exam and not exam.published))
    db.commit()
    return {"id": challenge.id, "status": challenge.status, "severity": challenge.severity}


@router.post("/content/challenges/{challenge_id}/resolve")
def resolve_content_challenge(
    challenge_id: int, payload: ContentChallengeResolveRequest,
    db: Session = Depends(get_db), actor: User = Depends(require_admin),
):
    challenge = db.get(ContentChallenge, challenge_id)
    if not challenge:
        raise HTTPException(status_code=404, detail="Challenge not found")
    if challenge.status != "triaged":
        raise HTTPException(status_code=409, detail="Challenge must be triaged before resolution")
    if challenge.triaged_by_user_id == actor.id:
        raise HTTPException(status_code=409, detail="A different administrator must resolve the triaged challenge")
    question = db.get(Question, challenge.question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    if payload.correction_type == "correct_key":
        correct_index = (payload.corrected_answer_spec or {}).get("correct_index")
        if not isinstance(correct_index, int) or not 0 <= correct_index < len(question.choices or []):
            raise HTTPException(status_code=422, detail="Corrected answer specification requires a valid correct_index")
    impact = {"affected_attempts": 0, "changed_scores": 0, "voided_remediation_cases": 0, "opened_remediation_cases": 0, "affected_user_ids": []}
    if payload.decision == "upheld" and payload.correction_type in {"exclude_item", "correct_key"}:
        impact = apply_score_correction(
            db, challenge_id=challenge.id, question=question,
            question_version=challenge.question_version,
            correction_type=payload.correction_type,
            corrected_answer_spec=payload.corrected_answer_spec,
            reason=payload.public_note, actor_user_id=actor.id,
        )
    hold = (challenge.resolution or {}).get("hold", {})
    if payload.decision == "upheld":
        question.status = "withdrawn"
        affected_items = db.scalars(select(ExamItem).where(
            ExamItem.question_id == challenge.question_id,
            ExamItem.question_version == challenge.question_version,
        )).all()
        for exam_id in {item.exam_id for item in affected_items}:
            exam = db.get(Exam, exam_id)
            if exam:
                exam.published = False
        for attempt_id in hold.get("attempt_status_before_hold", {}):
            attempt = db.get(Attempt, int(attempt_id))
            if attempt and attempt.status == "content_hold":
                attempt.status = "cancelled_content_correction"
    else:
        other_hold = db.scalar(select(ContentChallenge.id).where(
            ContentChallenge.id != challenge.id,
            ContentChallenge.question_id == challenge.question_id,
            ContentChallenge.question_version == challenge.question_version,
            ContentChallenge.status == "triaged",
            ContentChallenge.severity.in_(["high", "critical"]),
        ))
        if not other_hold and hold.get("question_status_before_hold"):
            question.status = hold["question_status_before_hold"]
            for exam_id, was_published in hold.get("exam_publication_before_hold", {}).items():
                exam = db.get(Exam, int(exam_id))
                if exam:
                    exam.published = bool(was_published)
            for attempt_id, prior_status in hold.get("attempt_status_before_hold", {}).items():
                attempt = db.get(Attempt, int(attempt_id))
                if attempt and attempt.status == "content_hold":
                    attempt.status = prior_status
    previous = challenge.status
    challenge.status = payload.decision
    challenge.resolved_by_user_id = actor.id
    challenge.resolved_at = datetime.now(timezone.utc)
    challenge.resolution = {
        **(challenge.resolution or {}), "decision": payload.decision,
        "correction_type": payload.correction_type,
        "corrected_answer_spec": payload.corrected_answer_spec,
        "public_note": payload.public_note, "internal_note": payload.internal_note,
        "impact": impact,
    }
    reporter_title = "Your content report was upheld" if payload.decision == "upheld" else "Your content report review is complete"
    create_notification(
        db, user_id=challenge.user_id, notification_type="challenge_resolved",
        title=reporter_title, body=payload.public_note, action_url="/#errors",
        dedupe_key=f"challenge:{challenge.id}:resolved:{challenge.user_id}",
        metadata={"challenge_id": challenge.id, "decision": payload.decision},
    )
    for user_id in impact.get("affected_user_ids", []):
        create_notification(
            db, user_id=user_id, notification_type="score_correction",
            title="A completed exam was corrected", body=payload.public_note,
            action_url="/#errors", dedupe_key=f"challenge:{challenge.id}:score:{user_id}",
            metadata={"challenge_id": challenge.id, "question_id": challenge.question_id},
        )
    for attempt_id in hold.get("attempt_status_before_hold", {}):
        held_attempt = db.get(Attempt, int(attempt_id))
        if held_attempt:
            create_notification(
                db, user_id=held_attempt.user_id,
                notification_type="exam_cancelled" if payload.decision == "upheld" else "exam_resumed",
                title="Your paused exam was cancelled" if payload.decision == "upheld" else "Your paused exam is ready to resume",
                body=("The item issue was upheld, so this attempt will not be scored. Your saved work remains in the audit record."
                      if payload.decision == "upheld" else "The content review confirmed the form. Resume from your saved responses when you are ready."),
                action_url="/#practice" if payload.decision == "not_upheld" else "/#overview",
                dedupe_key=f"challenge:{challenge.id}:attempt-resolution:{held_attempt.user_id}",
                metadata={"challenge_id": challenge.id, "attempt_id": held_attempt.id},
            )
    db.add(ContentChallengeEvent(
        challenge_id=challenge.id, actor_user_id=actor.id, event_type="resolved",
        from_status=previous, to_status=challenge.status,
        details={"decision": payload.decision, "correction_type": payload.correction_type, "impact": impact},
    ))
    _audit(db, actor, "content_challenge.resolve", "content_challenge", challenge.id,
           decision=payload.decision, correction_type=payload.correction_type, **impact)
    db.commit()
    return {"id": challenge.id, "status": challenge.status, "impact": impact}


@router.put("/remediation/{case_id}/reflection")
def save_reflection(case_id: int, payload: ReflectionRequest, db: Session = Depends(get_db), user: User = Depends(current_user)):
    case = db.get(RemediationCase, case_id)
    if not case or case.user_id != user.id:
        raise HTTPException(status_code=404, detail="Remediation case not found")
    case.student_reflection = payload.reflection
    case.status = "guided_practice"
    _audit(db, user, "remediation.reflect", "remediation_case", case.id)
    db.commit()
    return {"id": case.id, "status": case.status}


@router.post("/remediation/{case_id}/resolve")
def resolve_case_compat(case_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    case = db.get(RemediationCase, case_id)
    if not case or case.user_id != user.id:
        raise HTTPException(status_code=404, detail="Remediation case not found")
    if len(case.student_reflection.strip()) < 10:
        raise HTTPException(status_code=400, detail="Complete a meaningful reflection before continuing")
    case.status = "delayed_review"
    case.plan = {**case.plan, "resolution_note": "Reflection complete; unseen transfer item remains required."}
    db.commit()
    return {"id": case.id, "status": case.status, "next_step": "unseen_transfer_item"}


@router.post("/remediation/{case_id}/transfer")
def create_transfer(case_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    case = db.get(RemediationCase, case_id)
    if not case or case.user_id != user.id:
        raise HTTPException(status_code=404, detail="Remediation case not found")
    if len(case.student_reflection.strip()) < 10:
        raise HTTPException(status_code=400, detail="Complete a meaningful reflection before transfer practice")
    try:
        transfer = build_transfer_question(db, case)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    payload = transfer.question_payload
    return {
        "transfer_id": transfer.id, "status": case.status,
        "question": {"stem": payload["stem"], "choices": payload.get("choices", []), "question_type": payload["question_type"],
                     "figures": payload.get("figures", [])},
    }


@router.post("/remediation/transfer/{transfer_id}/submit")
def submit_transfer(transfer_id: int, payload: TransferAnswerRequest, db: Session = Depends(get_db), user: User = Depends(current_user)):
    transfer = db.get(TransferAttempt, transfer_id)
    if not transfer or transfer.user_id != user.id:
        raise HTTPException(status_code=404, detail="Transfer attempt not found")
    if transfer.completed_at is not None:
        raise HTTPException(status_code=409, detail="Transfer attempt already completed")
    transfer = grade_transfer(db, transfer, payload.answer)
    case = db.get(RemediationCase, transfer.remediation_case_id)
    _audit(db, user, "remediation.transfer_submit", "transfer_attempt", transfer.id, correct=transfer.is_correct)
    db.commit()
    return {
        "transfer_id": transfer.id, "correct": transfer.is_correct,
        "diagnostic": transfer.diagnostic, "remediation_status": case.status if case else "unknown",
        "next_step": "delayed_review" if transfer.is_correct else "guided_practice",
    }




@router.get("/remediation/due")
def due_remediation(db: Session = Depends(get_db), user: User = Depends(current_user)):
    now = datetime.now(timezone.utc)
    rows = db.scalars(select(RemediationCase).where(RemediationCase.user_id == user.id, RemediationCase.status == "delayed_review")).all()
    due = []
    for row in rows:
        due_text = (row.plan or {}).get("next_review_at")
        if due_text and datetime.fromisoformat(due_text).replace(tzinfo=datetime.fromisoformat(due_text).tzinfo or timezone.utc) <= now:
            due.append({"id": row.id, "question_id": row.question_id, "error_type": row.error_type, "next_review_at": due_text})
    return due


@router.post("/remediation/{case_id}/delayed-review")
def create_delayed_review(case_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    case = db.get(RemediationCase, case_id)
    if not case or case.user_id != user.id:
        raise HTTPException(status_code=404, detail="Remediation case not found")
    try:
        transfer = build_delayed_review(db, case)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    payload = transfer.question_payload
    return {"transfer_id": transfer.id, "question": {"stem": payload["stem"], "choices": payload.get("choices", []), "question_type": payload["question_type"],
                                                     "figures": payload.get("figures", [])}}


@router.post("/remediation/delayed-review/{transfer_id}/submit")
def submit_delayed_review(transfer_id: int, payload: TransferAnswerRequest, db: Session = Depends(get_db), user: User = Depends(current_user)):
    transfer = db.get(TransferAttempt, transfer_id)
    if not transfer or transfer.user_id != user.id:
        raise HTTPException(status_code=404, detail="Delayed review not found")
    if transfer.completed_at is not None:
        raise HTTPException(status_code=409, detail="Delayed review already completed")
    try:
        transfer = grade_delayed_review(db, transfer, payload.answer)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    case = db.get(RemediationCase, transfer.remediation_case_id)
    _audit(db, user, "remediation.delayed_submit", "transfer_attempt", transfer.id, correct=transfer.is_correct)
    db.commit()
    return {"transfer_id": transfer.id, "correct": transfer.is_correct, "remediation_status": case.status if case else "unknown"}


@router.get("/mastery")
def list_mastery(db: Session = Depends(get_db), user: User = Depends(current_user)):
    rows = db.scalars(select(MasteryState).where(MasteryState.user_id == user.id)).all()
    return [{
        "concept_id": row.concept_id, "mastery_probability": row.mastery_probability,
        "evidence_count": row.evidence_count, "misconception_risk": row.misconception_risk,
        "last_practiced_at": row.last_practiced_at, "next_review_at": row.next_review_at,
    } for row in rows]


@router.post("/teams")
def create_team(payload: TeamCreateRequest, db: Session = Depends(get_db), actor: User = Depends(require_exam_manager)):
    if not actor.organization_id:
        raise HTTPException(status_code=400, detail="An organization is required to create a team")
    existing = db.scalar(select(Team).where(Team.organization_id == actor.organization_id, Team.name == payload.name))
    if existing:
        raise HTTPException(status_code=409, detail="Team already exists")
    team = Team(organization_id=actor.organization_id, name=payload.name, division=payload.division, season=payload.season, created_by_user_id=actor.id)
    db.add(team)
    db.flush()
    db.add(TeamMembership(team_id=team.id, user_id=actor.id, membership_role="coach"))
    _audit(db, actor, "team.create", "team", team.id)
    db.commit()
    return {"id": team.id, "name": team.name, "division": team.division, "season": team.season}


@router.post("/teams/{team_id}/members")
def add_team_member(team_id: int, payload: TeamMemberRequest, db: Session = Depends(get_db), actor: User = Depends(require_exam_manager)):
    team = db.get(Team, team_id)
    if not team or team.organization_id != actor.organization_id:
        raise HTTPException(status_code=404, detail="Team not found")
    member = db.scalar(select(User).where(User.email == payload.user_email.lower()))
    if not member or member.organization_id != actor.organization_id:
        raise HTTPException(status_code=404, detail="User not found in your organization")
    existing = db.scalar(select(TeamMembership).where(TeamMembership.team_id == team.id, TeamMembership.user_id == member.id))
    if existing:
        return {"id": existing.id, "team_id": team.id, "user_id": member.id, "membership_role": existing.membership_role}
    row = TeamMembership(team_id=team.id, user_id=member.id, membership_role=payload.membership_role)
    db.add(row)
    _audit(db, actor, "team.member_add", "team", team.id, user_id=member.id)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "team_id": team.id, "user_id": member.id, "membership_role": row.membership_role}


@router.get("/teams")
def list_teams(db: Session = Depends(get_db), user: User = Depends(current_user)):
    if not user.organization_id:
        return []
    rows = db.scalars(select(Team).where(Team.organization_id == user.organization_id).order_by(Team.name)).all()
    return [{"id": row.id, "name": row.name, "division": row.division, "season": row.season} for row in rows]


# --- Platform administration (user & role management) ---------------------

def _admin_user_view(u: User) -> dict:
    return {
        "id": u.id, "email": u.email, "full_name": u.full_name, "role": u.role,
        "division": u.division, "is_active": u.is_active,
        "organization_id": u.organization_id, "created_at": _iso_utc(u.created_at),
    }


@router.get("/admin/users")
def admin_list_users(
    q: str | None = None,
    role: str | None = None,
    active: bool | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    stmt = select(User)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(User.email.ilike(like), User.full_name.ilike(like)))
    if role:
        stmt = stmt.where(User.role == role)
    if active is not None:
        stmt = stmt.where(User.is_active.is_(active))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(
        stmt.order_by(User.created_at.desc()).limit(limit).offset(offset)
    ).all()
    by_role = dict(db.execute(select(User.role, func.count()).group_by(User.role)).all())
    return {
        "total": total, "limit": limit, "offset": offset,
        "role_counts": by_role,
        "users": [_admin_user_view(u) for u in rows],
    }


@router.patch("/admin/users/{user_id}")
def admin_update_user(
    user_id: int,
    payload: AdminUserUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    # An admin can't lock themselves out or strip their own admin rights — that
    # is the only path back into this console.
    if user.id == admin.id and payload.role is not None and payload.role != "admin":
        raise HTTPException(status_code=400, detail="You cannot change your own admin role")
    if user.id == admin.id and payload.is_active is False:
        raise HTTPException(status_code=400, detail="You cannot deactivate your own account")
    # Never remove the last remaining active admin. Lock the other active-admin
    # rows FOR UPDATE so two simultaneous demotions can't each see the other as
    # "still an admin" and both commit, leaving zero admins (TOCTOU).
    if user.role == "admin" and (payload.role not in (None, "admin") or payload.is_active is False):
        other_admins = db.scalars(select(User.id).where(
            User.role == "admin", User.is_active.is_(True), User.id != user.id
        ).with_for_update()).all()
        if not other_admins:
            raise HTTPException(status_code=400, detail="At least one active administrator must remain")
    previous_role = user.role
    if payload.role is not None:
        user.role = payload.role
    if payload.is_active is not None:
        user.is_active = payload.is_active
    _audit(db, admin, "admin.user_update", "user", user.id,
           role=user.role, is_active=user.is_active)
    # Granting administrator is the one change that hands over control of the platform:
    # the new admin can publish to students, change any other role, and grant admin again.
    # An audit row records it, but nobody reads an audit table unprompted. Tell the other
    # administrators, so a grant nobody intended is noticed by someone who can undo it.
    if payload.role is not None and previous_role != user.role and "admin" in (previous_role, user.role):
        granted = user.role == "admin"
        for other in db.scalars(select(User).where(
            User.role == "admin", User.is_active.is_(True), User.id != user.id,
        )).all():
            create_notification(
                db,
                user_id=other.id,
                notification_type="admin_role_change",
                title="Administrator access " + ("granted" if granted else "removed"),
                body=(
                    f"{admin.full_name or admin.email} "
                    f"{'granted administrator access to' if granted else 'removed administrator access from'} "
                    f"{user.full_name or user.email}."
                ),
                action_url="#content",
                # the recipient belongs in the key: without it every administrator after the
                # first deduped against the same row and was never told
                dedupe_key=(
                    f"admin-role:{user.id}:{previous_role}->{user.role}:{admin.id}:{other.id}"
                ),
                metadata={"target_user_id": user.id, "actor_user_id": admin.id,
                          "from_role": previous_role, "to_role": user.role},
            )
    db.commit()
    db.refresh(user)
    return _admin_user_view(user)


@router.get("/me/attempts")
def my_attempts(
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    """A student's own past exam results, most recent first, so results stay
    revisitable and progress is visible over time."""
    rows = db.scalars(
        select(Attempt).where(
            Attempt.user_id == user.id, Attempt.submitted_at.isnot(None)
        ).order_by(Attempt.submitted_at.desc()).limit(limit)
    ).all()
    # Batch the exam/event lookups (avoid an N+1 across the page of attempts).
    exams = {e.id: e for e in db.scalars(
        select(Exam).where(Exam.id.in_({a.exam_id for a in rows})))} if rows else {}
    event_names = dict(db.execute(select(Event.id, Event.name).where(
        Event.id.in_({e.event_id for e in exams.values()}))).all()) if exams else {}
    # Fixes still owed per exam: a case waiting on its dated recheck, or already resolved,
    # is not outstanding.
    owed = dict(db.execute(
        select(RemediationCase.attempt_id, func.count(RemediationCase.id)).where(
            RemediationCase.user_id == user.id,
            RemediationCase.attempt_id.in_([a.id for a in rows] or [0]),
            RemediationCase.status.not_in(["resolved", "delayed_review"]),
        ).group_by(RemediationCase.attempt_id)).all())
    out = []
    for a in rows:
        exam = exams.get(a.exam_id)
        out.append({
            "open_fixes": owed.get(a.id, 0),
            "attempt_id": a.id, "exam_id": a.exam_id,
            "exam_title": exam.title if exam else "Exam",
            "event": event_names.get(exam.event_id, "") if exam else "",
            "score": a.score, "max_score": a.max_score,
            "ratio": (a.score / a.max_score) if a.max_score and a.score is not None else None,
            "submitted_at": _iso_utc(a.submitted_at), "status": a.status,
        })
    return {"attempts": out}


# --- Teacher-style insights: who is learning what, and where it hurts ------

PENDING_REVIEW_STATUSES = ("machine_validated", "editor_reviewed", "sme_approved")
# A handed-in paper, whatever grading decided to do with it afterwards.
GRADED_ATTEMPT_STATUSES = {
    AttemptStatus.SUBMITTED.value, AttemptStatus.SCORED.value,
    AttemptStatus.REMEDIATION_OPEN.value, AttemptStatus.REMEDIATION_COMPLETE.value,
}


@router.get("/content/insights")
def content_insights(
    db: Session = Depends(get_db),
    actor: User = Depends(require_content_staff),
):
    """Per-event participation, progress, outcomes, and open issues, in one payload.

    Every aggregate is scoped to active student accounts: staff walk the student app for
    verification, and counting their probes as participation would invent an audience.
    Aggregation happens in a fixed number of grouped queries — never per event — because
    this endpoint's whole reason to exist is being glanced at often.
    """
    student_ids = set(db.scalars(select(User.id).where(
        User.role == "student", User.is_active)).all())
    events = db.scalars(select(Event).where(
        Event.active, Event.season_status.notin_(RETIRED_SEASON_STATUSES))).all()

    def _grouped(query):
        return {row[0]: row[1:] for row in db.execute(query).all()}

    lessons_pub = _grouped(select(Lesson.event_id, func.count()).where(
        Lesson.status == "published").group_by(Lesson.event_id))
    exams_pub = _grouped(select(Exam.event_id, func.count()).where(
        Exam.published).group_by(Exam.event_id))
    labs_pub = _grouped(select(PracticeSet.event_id, func.count()).where(
        PracticeSet.status == "published").group_by(PracticeSet.event_id))

    progress = db.execute(
        select(Lesson.event_id, LessonProgress.user_id, LessonProgress.status)
        .join(Lesson, Lesson.id == LessonProgress.lesson_id)
    ).all()
    attempts = db.execute(
        select(Exam.event_id, Attempt.user_id, Attempt.status, Attempt.score,
               Attempt.max_score, Attempt.started_at)
        .join(Exam, Exam.id == Attempt.exam_id)
    ).all()
    practice = db.execute(
        select(PracticeSet.event_id, PracticeSession.user_id)
        .join(PracticeSet, PracticeSet.id == PracticeSession.practice_set_id)
    ).all()
    graded = db.execute(
        select(Question.event_id, Response.is_correct)
        .join(Question, Question.id == Response.question_id)
        .join(Attempt, Attempt.id == Response.attempt_id)
        .where(Response.is_correct.is_not(None), Attempt.user_id.in_(student_ids or {-1}))
    ).all()
    mix = db.execute(
        select(Question.event_id, Question.cognitive_level, func.count())
        .where(Question.status.in_(("published", "calibrated") + PENDING_REVIEW_STATUSES))
        .group_by(Question.event_id, Question.cognitive_level)
    ).all()
    challenges = _grouped(
        select(Question.event_id, func.count())
        .join(ContentChallenge, ContentChallenge.question_id == Question.id)
        .where(ContentChallenge.status.in_(["submitted", "triaged"]))
        .group_by(Question.event_id))
    remediation = _grouped(
        select(Question.event_id, func.count())
        .join(RemediationCase, RemediationCase.question_id == Question.id)
        .where(RemediationCase.status == "open")
        .group_by(Question.event_id))
    keyless_rows = db.scalars(select(Question).where(
        Question.question_type == "short_answer",
        Question.status.in_(("published", "calibrated") + PENDING_REVIEW_STATUSES))).all()
    keyless: dict[int, int] = {}
    for row in keyless_rows:
        if not is_gradeable("short_answer", row.answer_spec or {}):
            keyless[row.event_id] = keyless.get(row.event_id, 0) + 1

    month_ago = datetime.now(timezone.utc) - timedelta(days=30)
    per_event: dict[int, dict] = {}

    def bucket(event_id):
        return per_event.setdefault(event_id, {
            "participants": set(), "recent": set(), "completed": 0, "in_progress": 0,
            "attempts": 0, "submitted": 0, "ratios": [], "graded": 0, "correct": 0,
            "mix": {},
        })

    for event_id, user_id, status in progress:
        if user_id not in student_ids:
            continue
        b = bucket(event_id)
        b["participants"].add(user_id)
        if status == "completed":
            b["completed"] += 1
        elif status == "in_progress":
            b["in_progress"] += 1
    for event_id, user_id, status, score, max_score, started_at in attempts:
        if user_id not in student_ids:
            continue
        b = bucket(event_id)
        b["participants"].add(user_id)
        b["attempts"] += 1
        if started_at and _aware(started_at) >= month_ago:
            b["recent"].add(user_id)
        # An attempt never rests at `submitted`: finalize_attempt moves it straight to
        # remediation_open/remediation_complete depending on whether anything was missed.
        # Matching on `submitted` alone meant every graded paper in production — all of them —
        # was counted as unfinished, so the teaching view's average score could only ever
        # render "—", which is exactly what it did.
        if status in GRADED_ATTEMPT_STATUSES and score is not None and (max_score or 0) > 0:
            b["submitted"] += 1
            b["ratios"].append(score / max_score)
    for event_id, user_id in practice:
        if user_id in student_ids:
            bucket(event_id)["participants"].add(user_id)
    for event_id, is_correct in graded:
        b = bucket(event_id)
        b["graded"] += 1
        b["correct"] += 1 if is_correct else 0
    for event_id, level, count in mix:
        bucket(event_id)["mix"][level or "unlabelled"] = count

    rows = []
    for event in events:
        b = per_event.get(event.id)
        published = {
            "lessons": (lessons_pub.get(event.id) or [0])[0],
            "exams": (exams_pub.get(event.id) or [0])[0],
            "practice_sets": (labs_pub.get(event.id) or [0])[0],
        }
        if not b and not any(published.values()):
            continue
        b = b or bucket(event.id)
        question_total = sum(b["mix"].values())
        recall_share = (b["mix"].get("recall", 0) / question_total) if question_total else None
        correct_pct = round(100 * b["correct"] / b["graded"], 1) if b["graded"] else None
        avg_score_pct = round(100 * sum(b["ratios"]) / len(b["ratios"]), 1) if b["ratios"] else None
        flags = []
        if not b["participants"] and any(published.values()):
            flags.append("no_participation")
        if recall_share is not None and question_total >= 20 and recall_share >= 0.3:
            flags.append("recall_heavy")
        # A high correct rate is a difficulty finding, not a success story — but only
        # once enough real answers exist to mean anything.
        if b["graded"] >= 30 and correct_pct is not None and correct_pct >= 85:
            flags.append("possibly_too_easy")
        elif b["graded"] < 30 and b["graded"] >= 0:
            flags.append("insufficient_response_data")
        rows.append({
            "event": {"id": event.id, "name": event.name, "slug": event.slug,
                      "division": event.division, "season": event.season},
            "published": published,
            "participation": {"students": len(b["participants"]),
                              "active_last_30d": len(b["recent"])},
            "lessons": {"completions": b["completed"], "in_progress": b["in_progress"]},
            "exams": {"attempts": b["attempts"], "submitted": b["submitted"],
                      "avg_score_pct": avg_score_pct},
            "responses": {"graded": b["graded"], "correct_pct": correct_pct},
            "questions": {"total": question_total, "by_level": b["mix"],
                          "recall_share": round(recall_share, 2) if recall_share is not None else None},
            "issues": {"open_challenges": (challenges.get(event.id) or [0])[0],
                       "open_remediation": (remediation.get(event.id) or [0])[0],
                       "missing_answer_keys": keyless.get(event.id, 0)},
            "flags": flags,
        })
    rows.sort(key=lambda row: (-row["participation"]["students"],
                               -row["exams"]["attempts"], row["event"]["name"]))
    return {
        "totals": {
            "active_students": len(student_ids),
            "participating_students": len({u for b in per_event.values() for u in b["participants"]}),
            "events_reported": len(rows),
        },
        "events": rows,
    }


@router.get("/content/insights/{event_id}")
def content_insights_detail(
    event_id: int,
    db: Session = Depends(get_db),
    actor: User = Depends(require_content_staff),
):
    """One subject, broken out: who is learning it, which courses exist, which exams exist.

    The subject table answers "where does it hurt"; this answers the question staff ask
    immediately afterwards, which is "who, and in which lesson or exam". Student rows are
    restricted to active student accounts for the same reason the summary is — a staff
    walkthrough is verification, not participation.
    """
    event = db.get(Event, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    students = {u.id: u for u in db.scalars(select(User).where(
        User.role == "student", User.is_active)).all()}

    lessons = db.scalars(select(Lesson).where(Lesson.event_id == event_id)
                         .order_by(Lesson.sequence, Lesson.id)).all()
    lesson_ids = [lesson.id for lesson in lessons]
    progress = db.execute(select(
        LessonProgress.lesson_id, LessonProgress.user_id, LessonProgress.status, LessonProgress.last_viewed_at
    ).where(LessonProgress.lesson_id.in_(lesson_ids or [-1]))).all()

    exams = db.scalars(select(Exam).where(Exam.event_id == event_id)
                       .order_by(Exam.created_at.desc())).all()
    exam_ids = [exam.id for exam in exams]
    attempts = db.scalars(select(Attempt).where(Attempt.exam_id.in_(exam_ids or [-1]))).all()
    item_counts = dict(db.execute(
        select(ExamItem.exam_id, func.count()).where(ExamItem.exam_id.in_(exam_ids or [-1]))
        .group_by(ExamItem.exam_id)).all())
    correct = db.execute(
        select(Response.attempt_id, Response.is_correct)
        .join(Attempt, Attempt.id == Response.attempt_id)
        .where(Attempt.exam_id.in_(exam_ids or [-1]), Response.is_correct.is_not(None))).all()
    correct_by_attempt: dict[int, list[int]] = defaultdict(list)
    for attempt_id, is_correct in correct:
        correct_by_attempt[attempt_id].append(1 if is_correct else 0)

    def ratio(scores):
        return round(100 * sum(scores) / len(scores), 1) if scores else None

    per_student: dict[int, dict] = defaultdict(
        lambda: {"completed": 0, "in_progress": 0, "attempts": 0, "ratios": [],
                 "answers": [], "last_active": None,"core_completed":0,"earlier_completed":0})
    current_core={lesson.id for lesson in lessons if lesson.status=='published'}
    for lesson_id, user_id, status, last_viewed in progress:
        if user_id not in students:
            continue
        row = per_student[user_id]
        if last_viewed and (row['last_active'] is None or _aware(last_viewed) > row['last_active']):
            row['last_active'] = _aware(last_viewed)
        if status == "completed":
            row["completed"] += 1
            row['core_completed' if lesson_id in current_core else 'earlier_completed']+=1
        elif status == "in_progress":
            row["in_progress"] += 1
    for attempt in attempts:
        if attempt.user_id not in students:
            continue
        row = per_student[attempt.user_id]
        row["attempts"] += 1
        if attempt.status in GRADED_ATTEMPT_STATUSES and attempt.score is not None \
                and (attempt.max_score or 0) > 0:
            row["ratios"].append(attempt.score / attempt.max_score)
        row["answers"].extend(correct_by_attempt.get(attempt.id, []))
        stamp = attempt.submitted_at or attempt.started_at
        if stamp and (row["last_active"] is None or _aware(stamp) > row["last_active"]):
            row["last_active"] = _aware(stamp)

    student_rows = [{
        "id": uid,
        "name": students[uid].full_name or students[uid].email,
        "email": students[uid].email,
        "division": students[uid].division,
        "lessons_completed": row["completed"],
        "core_lessons_completed":row['core_completed'],
        "earlier_lessons_completed":row['earlier_completed'],
        "lessons_in_progress": row["in_progress"],
        "attempts": row["attempts"],
        "avg_score_pct": ratio(row["ratios"]),
        "correct_pct": ratio(row["answers"]),
        "last_active": _iso_utc(row["last_active"]) if row["last_active"] else None,
    } for uid, row in per_student.items()]
    student_rows.sort(key=lambda r: (-(r["attempts"] + r["lessons_completed"]), r["name"]))

    completions = defaultdict(int)
    started = defaultdict(int)
    for lesson_id, user_id, status, last_viewed in progress:
        if user_id not in students:
            continue
        (completions if status == "completed" else started)[lesson_id] += 1

    attempts_by_exam = defaultdict(list)
    for attempt in attempts:
        if attempt.user_id in students:
            attempts_by_exam[attempt.exam_id].append(attempt)

    return {
        "event": {"id": event.id, "name": event.name, "slug": event.slug,
                  "division": event.division, "season": event.season},
        "students": student_rows,
        "lessons": [{
            "id": lesson.id, "title": lesson.title, "slug": lesson.slug,
            "status": lesson.status, "version": lesson.current_version,
            "estimated_minutes": lesson.estimated_minutes,
            "completions": completions.get(lesson.id, 0),
            "in_progress": started.get(lesson.id, 0),
        } for lesson in lessons],
        "exams": [{
            "id": exam.id, "title": exam.title, "published": bool(exam.published),
            "disposition": exam.disposition, "release_class": exam.release_class,
            "items": item_counts.get(exam.id, 0),
            "attempts": len(attempts_by_exam.get(exam.id, [])),
            "avg_score_pct": ratio([
                a.score / a.max_score for a in attempts_by_exam.get(exam.id, [])
                if a.status in GRADED_ATTEMPT_STATUSES and a.score is not None
                and (a.max_score or 0) > 0]),
        } for exam in exams],
    }


# --- Answer-key authoring (fix ungradeable short-answer questions) ---------

@router.get("/content/questions/needs-key")
def questions_needing_key(
    event_id: int | None = None,
    limit: int = Query(30, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    staff: User = Depends(require_content_staff),
):
    """Short-answer questions with no usable reference answer — the queue of
    items a student could never be graded on until an editor supplies a key."""
    # Gradeability is a JSON-shape check that can't be pushed to SQL portably, so
    # we still scan short-answer rows — but select only the 4 columns needed
    # instead of hydrating full Question ORM objects for the whole table.
    stmt = select(Question.id, Question.stem, Question.event_id, Question.answer_spec).where(
        Question.question_type == "short_answer")
    if event_id:
        stmt = stmt.where(Question.event_id == event_id)
    rows = db.execute(stmt.order_by(Question.event_id, Question.id)).all()
    ungradeable = [r for r in rows if not is_gradeable("short_answer", r.answer_spec or {})]
    events = dict(db.execute(select(Event.id, Event.name)).all())
    page = ungradeable[offset:offset + limit]
    return {
        "total": len(ungradeable), "limit": limit, "offset": offset,
        "questions": [{
            "id": r.id, "stem": r.stem, "event": events.get(r.event_id, ""),
            "event_id": r.event_id, "answer_spec": r.answer_spec or {},
        } for r in page],
    }


@router.patch("/content/questions/{question_id}/answer-key")
def set_answer_key(
    question_id: int,
    payload: AnswerKeyUpdate,
    db: Session = Depends(get_db),
    staff: User = Depends(require_content_staff),
):
    question = db.get(Question, question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    if question.question_type != "short_answer":
        raise HTTPException(status_code=422, detail="Answer keys apply to short-answer questions")
    spec = dict(question.answer_spec or {})
    spec["answer"] = payload.answer.strip()
    spec["accepted"] = [a.strip() for a in payload.accepted if a.strip()]
    if payload.rubric is not None:
        spec["rubric"] = payload.rubric.strip()
    spec.setdefault("points", 1.0)
    question.answer_spec = spec
    _audit(db, staff, "question.answer_key_set", "question", question.id)
    db.commit()
    return {"id": question.id, "answer_spec": spec,
            "gradeable": is_gradeable(question.question_type, spec)}


# Teaching evidence is restricted to content staff; creating private assignments requires admin.
@router.get('/content/insights/{event_id}/students/{student_id}')
def insight_student(event_id: int, student_id: int, db: Session = Depends(get_db),
                    actor: User = Depends(require_content_staff),
                    section: Literal['full', 'overview'] = 'full'):
    from app.services import teaching_insights as ti, targeted_assignments as ta
    student = db.get(User, student_id)
    if not db.get(Event, event_id) or not student or student.role != 'student' or not student.is_active:
        raise HTTPException(404, 'Student or subject not found')
    rows = (ti.exam_summary_evidence(db, event_id, student_id) if section == 'overview'
            else ti.exam_evidence(db, event_id, student_id=student_id, per_exam=True))
    summary_rows = rows if section == 'overview' else ti.latest_question_evidence(rows)
    if section == 'full':
        cache = ta.eligibility_cache(db, rows)
        for row in rows:
            row['assignment_blocked_reason'] = ta.eligibility(db, row, cache)
            row['assignable'] = row['assignment_blocked_reason'] is None
    saved_lessons=select(LessonProgress.lesson_id).where(LessonProgress.user_id==student_id)
    course_query = select(Lesson).where(Lesson.event_id == event_id,
        or_(Lesson.status=='published',Lesson.id.in_(saved_lessons))).order_by(Lesson.sequence,Lesson.id)
    if section == 'overview':
        course_count = db.scalar(select(func.count()).select_from(course_query.subquery())) or 0
        courses = []
    else:
        courses = db.scalars(course_query).all()
        course_count = len(courses)
    attempts = db.execute(select(Attempt, Exam.title).join(Exam).where(
        Attempt.user_id == student_id, Exam.event_id == event_id).options(load_only(
            Attempt.id, Attempt.exam_id, Attempt.status, Attempt.score, Attempt.max_score,
            Attempt.time_spent_seconds, Attempt.submitted_at, Attempt.started_at))
        .order_by(Attempt.started_at.desc())).all()
    assignments = [a for a in ta.for_student(db, student_id) if a['event_id'] == event_id]
    event=db.get(Event,event_id)
    from app.services.academic_coaching import coverage
    return dict(kind='student', id=student.id, title=student.full_name, event_id=event_id,
                coverage=coverage(summary_rows,event.slug),
                evidence_notes=sorted({r['exclusion']for r in rows if r.get('exclusion')}),
                summary=ti.summary(summary_rows), topics=ti.topic_rows(summary_rows,event.slug),
                questions=ti.question_rows(rows) if section == 'full' else [],
                guidance=ti.guidance(summary_rows), can_assign=actor.role == 'admin',
                counts=dict(attempts=len(attempts), lessons=course_count, questions=len(rows), assignments=len(assignments)),
                attempts=[dict(id=a.id, exam_id=a.exam_id, title=title, status=a.status,
                               score=a.score, max_score=a.max_score, seconds=a.time_spent_seconds if a.submitted_at else None,
                               submitted_at=ti.iso(a.submitted_at), started_at=ti.iso(a.started_at)) for a, title in attempts],
                lessons=ti.course_details(db, courses, student_id), assignments=assignments)


@router.get('/content/insights/{event_id}/exams/{exam_id}')
def insight_exam(event_id: int, exam_id: int, db: Session = Depends(get_db),
                 actor: User = Depends(require_content_staff)):
    from app.services import teaching_insights as ti
    exam = db.get(Exam, exam_id)
    if not exam or exam.event_id != event_id:
        raise HTTPException(404, 'Exam not found in this subject')
    rows = ti.exam_evidence(db, event_id, exam_id=exam_id)
    questions = ti.question_rows(rows)
    observed = {(q['question_id'], q['version']) for q in questions}
    # Also show every untouched question: no observations must not look like success.
    for item in db.scalars(select(ExamItem).where(ExamItem.exam_id == exam_id).order_by(ExamItem.position)):
        if (item.question_id, item.question_version) not in observed:
            snap = item.snapshot or {}
            questions.append(dict(question_id=item.question_id, version=item.question_version, position=item.position,
                stem=snap.get('stem', 'Original question snapshot unavailable'), assets=ti.resolve_assets(snap.get('assets', [])),
                presentation=snap.get('presentation', {}), choices=snap.get('choices', []),
                answer_spec=snap.get('answer_spec', {}), explanation=snap.get('explanation', ''),
                topic='No graded evidence', stats=ti.summary([]), patterns={}, responses=[],
                guidance=ti.guidance([])))
    return dict(kind='exam', id=exam.id, title=exam.title, event_id=event_id,
                summary=ti.summary(rows), topics=ti.topic_rows(rows,exam.event.slug), questions=sorted(questions, key=lambda q:q['position']),
                guidance=ti.guidance(rows), duration_minutes=exam.duration_minutes,
                strict_timer=bool((exam.blueprint or {}).get('strict_timer')), learners=[])


@router.get('/content/insights/{event_id}/lessons/{lesson_id}')
def insight_lesson(event_id: int, lesson_id: int, db: Session = Depends(get_db),
                   actor: User = Depends(require_content_staff)):
    from app.services import teaching_insights as ti
    lesson = db.get(Lesson, lesson_id)
    if not lesson or lesson.event_id != event_id:
        raise HTTPException(404, 'Course not found in this subject')
    return {**ti.course_detail(db, lesson), 'event_id': event_id}


class TargetedAssignmentRequest(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    response_ids: list[int] = Field(min_length=1, max_length=100)
    duration_minutes: int = Field(ge=1, le=180)
    instructions: str = Field(default='', max_length=5000)
    due_at: datetime | None = None
    request_key: str = Field(min_length=16, max_length=80, pattern=r'^[a-zA-Z0-9_-]+$')


@router.post('/content/insights/{event_id}/students/{student_id}/assignments')
def assign_targeted_review(event_id: int, student_id: int, payload: TargetedAssignmentRequest,
                           db: Session = Depends(get_db), actor: User = Depends(require_admin)):
    from app.services import teaching_insights as ti, targeted_assignments as ta
    student = db.get(User, student_id)
    if not db.get(Event, event_id) or not student or student.role != 'student' or not student.is_active:
        raise HTTPException(404, 'Student or subject not found')
    existing = db.scalar(select(StudentAssignment).where(StudentAssignment.request_key == payload.request_key))
    if existing:
        if (existing.student_id != student_id or existing.event_id != event_id or existing.created_by_user_id != actor.id):
            raise HTTPException(409, 'Assignment request key already used')
        previous_exam = db.get(Exam, existing.exam_id)
        previous_ids = [source['response_id'] for source in (previous_exam.blueprint or {}).get('targeted_sources', [])]
        if (previous_ids != payload.response_ids or previous_exam.title != payload.title.strip()
                or previous_exam.duration_minutes != payload.duration_minutes
                or existing.instructions != payload.instructions.strip()
                or _iso_utc(existing.due_at) != _iso_utc(payload.due_at)):
            raise HTTPException(409, 'This request key belongs to a different assignment. Refresh the builder.')
        return dict(id=existing.id, exam_id=existing.exam_id, student_id=student_id, existing=True)
    if not payload.title.strip():
        raise HTTPException(422, 'An assignment title is required')
    if payload.due_at and _aware(payload.due_at) <= datetime.now(timezone.utc):
        raise HTTPException(422, 'Choose a due date in the future')
    candidates = {r['response_id']: r for r in ti.exam_evidence(db, event_id, student_id=student_id, per_exam=True)}
    rows = [candidates.get(rid) for rid in payload.response_ids]
    if any(r is None for r in rows):
        raise HTTPException(409, 'Selection is outdated or does not belong to this student. Refresh the evidence.')
    if len({r['question_id'] for r in rows}) != len(rows):
        raise HTTPException(422, 'Select each question once')
    cache = ta.eligibility_cache(db, rows)
    for row in rows:
        reason = ta.eligibility(db, row, cache)
        if reason:
            raise HTTPException(409, reason)
    try:
        assignment = ta.create(db, actor=actor, student=student, event_id=event_id, rows=rows,
            title=payload.title.strip(), minutes=payload.duration_minutes, instructions=payload.instructions.strip(),
            due_at=_aware(payload.due_at) if payload.due_at else None, request_key=payload.request_key)
        _audit(db, actor, 'assignment.individual.create', 'exam', assignment.exam_id,
               student_id=student_id, assignment_id=assignment.id, source_response_ids=payload.response_ids)
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.scalar(select(StudentAssignment).where(StudentAssignment.request_key == payload.request_key))
        if existing and existing.student_id == student_id and existing.created_by_user_id == actor.id:
            return dict(id=existing.id, exam_id=existing.exam_id, student_id=student_id, existing=True)
        raise HTTPException(409, 'Assignment changed while saving. Refresh before trying again.')
    except ValueError as error:
        db.rollback()
        raise HTTPException(409, str(error))
    return dict(id=assignment.id, exam_id=assignment.exam_id, student_id=student_id, existing=False)


@router.post('/content/insights/{event_id}/students/{student_id}/assignments/{assignment_id}/retire')
def retire_targeted_review(event_id: int, student_id: int, assignment_id: int,
                           db: Session = Depends(get_db), actor: User = Depends(require_admin)):
    assignment = db.get(StudentAssignment, assignment_id)
    if not assignment or assignment.student_id != student_id or assignment.event_id != event_id:
        raise HTTPException(404, 'Assignment not found')
    exam = db.get(Exam, assignment.exam_id)
    exam.published = False
    _audit(db, actor, 'assignment.individual.retire', 'exam', exam.id, assignment_id=assignment.id, student_id=student_id)
    db.commit()
    return dict(id=assignment.id, retired=True)


@router.get('/student/assignments')
def student_assignments(db: Session = Depends(get_db), user: User = Depends(current_user)):
    from app.services.targeted_assignments import student_assignment_rows
    rows = student_assignment_rows(db, user.id)
    accommodation = _effective_accommodation(db, user)
    multiplier = accommodation.time_multiplier if accommodation else 1.0
    for row in rows:
        row['effective_duration_minutes'] = math.ceil(row['duration_minutes'] * multiplier)
        if row['attempt_id'] and row['deadline_at']:
            attempt = db.get(Attempt, row['attempt_id'])
            row['effective_duration_minutes'] = math.ceil(row['duration_minutes'] * attempt.time_multiplier)
            row['expired'] = _attempt_expired(attempt)
        else:
            row['expired'] = False
    return dict(assignments=rows, server_now=_iso_utc(datetime.now(timezone.utc)))
