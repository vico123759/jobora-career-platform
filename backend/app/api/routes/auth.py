import hashlib
import hmac
import logging
import secrets
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.models import (
    User, Application, Company, CalendarEvent, StudyProgress,
    ResearchReport, GeneratedImage, AIConversation, Document, Resume
)
from app.schemas.schemas import UserRegister, UserLogin, GoogleAuthIn, TokenOut, UserOut, VerifyEmailIn, ForgotPasswordRequest, ResetPasswordRequest, PreferencesIn
from app.core.config import settings
from app.core.rate_limit import enforce_rate_limit
from app.core.security import hash_password, verify_password, create_access_token
from app.core.email import EmailDeliveryError, send_email
from app.api.deps import get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])
logger = logging.getLogger("jobora.auth")
def send_verification_email(to_email: str, code: str):
    try:
        send_email(to_email, "Verify your Jobora account", f"<p>Your verification code is: <strong>{code}</strong></p>")
    except EmailDeliveryError:
        raise

def make_reset_code() -> str:
     return f"{secrets.randbelow(1_000_000):06d}"

def hash_code(code: str, secret: str) -> str:
    return hmac.new(
        secret.encode("utf-8"),
        code.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
def send_reset_email(to_email: str, code: str):
    try:
        send_email(to_email, "Reset your Jobora password", f"<p>Your password reset code is:</p><p><strong>{code}</strong></p>")
    except EmailDeliveryError:
        raise


def _as_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, request: Request, db: Session = Depends(get_db)):
    enforce_rate_limit(
        request,
        bucket="auth_register",
        max_requests=settings.REGISTER_RATE_LIMIT_MAX_ATTEMPTS,
        window_seconds=settings.REGISTER_RATE_LIMIT_WINDOW_SECONDS,
    )
    normalized_email = payload.email.strip().lower()
    existing = db.query(User).filter(User.email == normalized_email).first()
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    raw_verification_code = f"{secrets.randbelow(1_000_000):06d}"
    verification_code_hash = hash_code(raw_verification_code, settings.JWT_SECRET_KEY)
    user = User(
        email=normalized_email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        marketing_consent=payload.marketing_consent,
        verification_code=verification_code_hash,
        verification_expires_at=datetime.now(timezone.utc) + timedelta(minutes=15),
        verification_attempts=0,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    try:
        send_verification_email(user.email, raw_verification_code)
    except EmailDeliveryError as exc:
        db.delete(user)
        db.commit()
        raise HTTPException(status_code=exc.status_code, detail=exc.detail)
    return {"message": "Verification code sent to your email."}

@router.post("/verify-email")
def verify_email(payload: VerifyEmailIn, db: Session = Depends(get_db)):
    normalized_email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == normalized_email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    if user.is_verified:
        return {"message": "Email already verified."}
    if user.verification_attempts >= 5:
        raise HTTPException(status_code=429, detail="Too many failed attempts. Please register again or request a new code.")
    expires_at = _as_utc(user.verification_expires_at)
    if not expires_at or datetime.now(timezone.utc) > expires_at:
        raise HTTPException(status_code=400, detail="Verification code expired.")
    if user.verification_code != hash_code(payload.code.strip(), settings.JWT_SECRET_KEY):
        user.verification_attempts += 1
        db.commit()
        raise HTTPException(status_code=400, detail="Invalid verification code.")

    user.is_verified = True
    user.verification_code = None
    user.verification_expires_at = None
    user.verification_attempts = 0
    db.commit()
    return {"message": "Email verified successfully."}

@router.post("/login", response_model=TokenOut)
def login(payload: UserLogin, request: Request, db: Session = Depends(get_db)):
    enforce_rate_limit(
        request,
        bucket="auth_login",
        max_requests=settings.LOGIN_RATE_LIMIT_MAX_ATTEMPTS,
        window_seconds=settings.LOGIN_RATE_LIMIT_WINDOW_SECONDS,
    )
    now = datetime.now(timezone.utc)
    normalized_email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == normalized_email).first()

    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    if not user.is_verified:
        raise HTTPException(status_code=403, detail="Please verify your email before logging in.")
    # Check if the account is currently locked
    locked_until = _as_utc(user.locked_until)
    if locked_until and locked_until > now:
        remaining_seconds = int((locked_until - now).total_seconds())
        remaining_minutes = max(1, (remaining_seconds + 59) // 60)
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail=(
                f"Account temporarily locked due to too many failed login attempts. "
                f"Please try again in {remaining_minutes} minute(s)."
            ),
            headers={"Retry-After": str(max(1, remaining_seconds))},
        )

    # Clear expired lockout before verifying password
    if locked_until and locked_until <= now:
        user.failed_login_attempts = 0
        user.locked_until = None

    password_valid = bool(user.hashed_password) and verify_password(payload.password, user.hashed_password)
    if not password_valid:
        user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
        if user.failed_login_attempts >= settings.MAX_FAILED_LOGIN_ATTEMPTS:
            user.locked_until = now + timedelta(minutes=settings.ACCOUNT_LOCKOUT_MINUTES)
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail=(
                    f"Account locked after {settings.MAX_FAILED_LOGIN_ATTEMPTS} failed login attempts. "
                    f"Please try again in {settings.ACCOUNT_LOCKOUT_MINUTES} minute(s)."
                ),
                headers={"Retry-After": str(settings.ACCOUNT_LOCKOUT_MINUTES * 60)},
            )
        remaining_attempts = settings.MAX_FAILED_LOGIN_ATTEMPTS - user.failed_login_attempts
        db.commit()
        raise HTTPException(
            status_code=401,
            detail=f"Invalid email or password. {remaining_attempts} attempt(s) remaining before account lockout.",
        )

    # Reset failed login counter on successful sign-in.
    user.failed_login_attempts = 0
    user.locked_until = None
    db.commit()

    token = create_access_token(str(user.id))
    return TokenOut(access_token=token, user=user)


@router.post("/google", response_model=TokenOut)
def google_auth(payload: GoogleAuthIn, db: Session = Depends(get_db)):
    client_id = settings.GOOGLE_CLIENT_ID.strip()
    if not client_id:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google Sign-In is not configured on this server (GOOGLE_CLIENT_ID is missing).",
        )

    from google.auth.transport import requests as google_requests
    from google.oauth2 import id_token

    raw_token = payload.resolved_token()
    if len(raw_token) < 10:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Missing Google ID token (expected 'credential').",
        )

    try:
        idinfo = id_token.verify_oauth2_token(
            raw_token,
            google_requests.Request(),
            client_id,
        )
    except Exception as exc:
        logger.warning("Google ID token verification failed: %s: %s", type(exc).__name__, str(exc)[:200])
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired Google ID token.",
        )

    email = str(idinfo.get("email") or "").strip().lower()
    if not email or not idinfo.get("email_verified", False):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google account email is missing or not verified.",
        )

    user = db.query(User).filter(User.email == email).first()
    try:
        if not user:
            display_name = str(idinfo.get("name") or email.split("@")[0]).strip()[:150] or "Jobora User"
            unusable_password = secrets.token_urlsafe(48)
            user = User(
                email=email,
                full_name=display_name,
                hashed_password=hash_password(unusable_password),
                is_verified=True,
                is_active=True,
                marketing_consent=False,
            )
            db.add(user)
            db.commit()
            db.refresh(user)
        else:
            if not user.is_active:
                raise HTTPException(status_code=403, detail="Account is inactive.")
            if not user.is_verified:
                user.is_verified = True
                db.commit()
    except HTTPException:
        raise
    except Exception as exc:
        db.rollback()
        logger.exception("Google sign-in DB error: %s: %s", type(exc).__name__, str(exc)[:200])
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to complete Google sign-in. Please try again.",
        )

    token = create_access_token(str(user.id))
    return TokenOut(access_token=token, user=user)


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user


@router.patch("/preferences")
def update_preferences(payload: PreferencesIn, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    current_user.marketing_consent = payload.marketing_consent
    db.commit()
    return {"marketing_consent": current_user.marketing_consent}


@router.get("/export")
def export_all_user_data(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    apps = db.query(Application).filter(Application.user_id == current_user.id).all()
    companies = db.query(Company).filter(Company.user_id == current_user.id).all()
    events = db.query(CalendarEvent).filter(CalendarEvent.user_id == current_user.id).all()
    progress = db.query(StudyProgress).filter(StudyProgress.user_id == current_user.id).all()
    reports = db.query(ResearchReport).filter(ResearchReport.user_id == current_user.id).all()
    images = db.query(GeneratedImage).filter(GeneratedImage.user_id == current_user.id).all()
    convos = db.query(AIConversation).filter(AIConversation.user_id == current_user.id).all()
    docs = db.query(Document).filter(Document.user_id == current_user.id).all()
    resumes = db.query(Resume).filter(Resume.user_id == current_user.id).all()
    return {
        "user": {"id": current_user.id, "email": current_user.email, "full_name": current_user.full_name, "marketing_consent": current_user.marketing_consent},
        "applications": [
            {
                "id": a.id,
                "company": a.company_name,
                "role": a.job_title,
                "status": a.status,
                "match_score": a.match_score,
                "recruiter_email": a.recruiter_email,
                "email_subject": a.email_subject,
                "resume_id": a.resume_id,
            }
            for a in apps
        ],
        "companies": [{"id": c.id, "name": c.name, "industry": c.industry} for c in companies],
        "calendar_events": [{"id": e.id, "title": e.title, "start_time": e.start_time.isoformat()} for e in events],
        "study_progress": [{"subject": p.subject, "lesson": p.lesson_slug, "completed": p.completed} for p in progress],
        "research_reports": [{"id": r.id, "query": r.query, "summary": r.summary} for r in reports],
        "generated_images": [{"id": i.id, "prompt": i.prompt} for i in images],
        "ai_conversations": [{"id": c.id, "title": c.title, "mode": c.mode} for c in convos],
        "documents": [{"id": d.id, "filename": d.filename, "category": d.category} for d in docs],
        "resumes": [
            {
                "id": r.id,
                "title": r.title,
                "source_type": r.source_type,
                "work_mode_preference": r.work_mode_preference,
                "preferred_locations": r.preferred_locations,
                "is_default": r.is_default,
                "parsed_text": r.parsed_text,
                "structured_json": r.structured_json,
            }
            for r in resumes
        ],
    }


@router.delete("/account", status_code=status.HTTP_200_OK)
def delete_account(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(current_user)
    db.commit()
    return {"message": "Account and associated records permanently deleted."}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user:
        return {"message": "If that email exists, a reset code has been sent."}

    code = make_reset_code()
    user.reset_code_hash = hash_code(code, settings.JWT_SECRET_KEY)
    user.reset_code_expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)
    db.commit()

    try:
        send_reset_email(user.email, code)
    except EmailDeliveryError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail)
    return {"message": "If that email exists, a reset code has been sent."}


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    code = (payload.token or "").strip()
    if not code:
        raise HTTPException(status_code=400, detail="Invalid or expired reset code.")

    expected_hash = hash_code(code, settings.JWT_SECRET_KEY)
    user = db.query(User).filter(User.reset_code_hash == expected_hash).first()
    if not user or not user.reset_code_hash or not user.reset_code_expires_at:
        raise HTTPException(status_code=400, detail="Invalid or expired reset code.")

    expires_at = (
        user.reset_code_expires_at.replace(tzinfo=timezone.utc)
        if user.reset_code_expires_at.tzinfo is None
        else user.reset_code_expires_at
    )
    if datetime.now(timezone.utc) > expires_at:
        raise HTTPException(status_code=400, detail="Invalid or expired reset code.")

    if not hmac.compare_digest(user.reset_code_hash, expected_hash):
        raise HTTPException(status_code=400, detail="Invalid or expired reset code.")

    user.hashed_password = hash_password(payload.new_password)
    user.failed_login_attempts = 0
    user.locked_until = None
    user.reset_code_hash = None
    user.reset_code_expires_at = None
    db.commit()
    return {"message": "Password has been reset successfully."}
