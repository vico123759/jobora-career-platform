import math
import secrets
import resend
import jwt 
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.models import (
    User, Application, Company, CalendarEvent, StudyProgress,
    ResearchReport, GeneratedImage, AIConversation, Document
)
from app.schemas.schemas import UserRegister, UserLogin, TokenOut, UserOut, VerifyEmailIn, ForgotPasswordRequest, ResetPasswordRequest
from app.core.config import settings
from app.core.rate_limit import enforce_rate_limit
from app.core.security import hash_password, verify_password, create_access_token
from app.api.deps import get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])
def send_verification_email(to_email: str, code: str):
    if not settings.RESEND_API_KEY:
        print(f"[DEV] Verification code for {to_email}: {code}")
        return
    resend.api_key = settings.RESEND_API_KEY
    resend.Emails.send({
        "from": settings.EMAIL_FROM,
        "to": [to_email],
        "subject": "Verify your Jobora account",
        "html": f"<p>Your verification code is: <strong>{code}</strong></p><p>It expires in 15 minutes.</p>",
    })
def send_reset_email(to_email: str, token: str):
    if not settings.RESEND_API_KEY:
        print(f"[DEV] Password reset token for {to_email}: {token}")
        return
    resend.api_key = settings.RESEND_API_KEY
    try:
        response = resend.Emails.send({
            "from": settings.EMAIL_FROM,
            "to": [to_email],
            "subject": "Reset your Jobora password",
            "html": f"<p>Your password reset token is:</p><p><strong>{token}</strong></p>",
        })
        print(f"[RESEND] Reset email sent to {to_email}: {response}")
    except Exception as exc:
        print(f"[RESEND ERROR] Failed to send reset email to {to_email}: {exc}")

class PreferencesIn(BaseModel):
    marketing_consent: bool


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
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        marketing_consent=payload.marketing_consent,
        is_verified=False,
    verification_code=f"{secrets.randbelow(1000000):06d}",
    verification_expires_at=datetime.now(timezone.utc) + timedelta(minutes=15),
    verification_attempts=0,

    )
    db.add(user)
    db.commit()
    db.refresh(user)
    send_verification_email(user.email, user.verification_code)
    return {"message": "Verification code sent to your email."}
@router.post("/verify-email")
def verify_email(payload: VerifyEmailIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    if user.is_verified:
        return {"message": "Email already verified."}
    if user.verification_attempts >= 5:
        raise HTTPException(status_code=429, detail="Too many failed attempts. Please register again or request a new code.")
    expires_at = _as_utc(user.verification_expires_at)
    if not expires_at or datetime.now(timezone.utc) > expires_at:
        raise HTTPException(status_code=400, detail="Verification code expired.")
    if user.verification_code != payload.code.strip():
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
    user = db.query(User).filter(User.email == payload.email.lower()).first()

    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    if not user.is_verified:
        raise HTTPException(status_code=403, detail="Please verify your email before logging in.")
    # Check if the account is currently locked
    locked_until = _as_utc(user.locked_until)
    if locked_until and locked_until > now:
        remaining_seconds = int((locked_until - now).total_seconds())
        remaining_minutes = max(1, math.ceil(remaining_seconds / 60))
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

    if not verify_password(payload.password, user.hashed_password):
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

    # Reset failed login counter on successful sign-in
    if user.failed_login_attempts or user.locked_until:
        user.failed_login_attempts = 0
        user.locked_until = None
        db.commit()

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
    return {
        "user": {"id": current_user.id, "email": current_user.email, "full_name": current_user.full_name, "marketing_consent": current_user.marketing_consent},
        "applications": [{"id": a.id, "company": a.company_name, "role": a.job_title, "status": a.status} for a in apps],
        "companies": [{"id": c.id, "name": c.name, "industry": c.industry} for c in companies],
        "calendar_events": [{"id": e.id, "title": e.title, "start_time": e.start_time.isoformat()} for e in events],
        "study_progress": [{"subject": p.subject, "lesson": p.lesson_slug, "completed": p.completed} for p in progress],
        "research_reports": [{"id": r.id, "query": r.query, "summary": r.summary} for r in reports],
        "generated_images": [{"id": i.id, "prompt": i.prompt} for i in images],
        "ai_conversations": [{"id": c.id, "title": c.title, "mode": c.mode} for c in convos],
        "documents": [{"id": d.id, "filename": d.filename, "category": d.category} for d in docs],
    }


@router.delete("/account", status_code=status.HTTP_200_OK)
def delete_account(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(current_user)
    db.commit()
    return {"message": "Account and associated records permanently deleted."}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user:
        return {"message": "If that email exists, a reset token has been sent."}

    expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    reset_token = jwt.encode(
        {"sub": user.email, "type": "password_reset", "exp": expire},
        settings.JWT_SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )
    send_reset_email(user.email, reset_token)
    return {"message": "If that email exists, a reset token has been sent."}


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    try:
        data = jwt.decode(
            payload.token, settings.JWT_SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        if data.get("type") != "password_reset":
            raise HTTPException(status_code=400, detail="Invalid reset token")
        email = data.get("sub")
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Reset token is invalid or has expired",
        )

    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.password_hash = hash_password(payload.new_password)
    db.commit()
    return {"message": "Password has been reset successfully."}
    