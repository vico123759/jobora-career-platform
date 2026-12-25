import hashlib
import hmac
import secrets
import base64
from urllib.parse import urlencode, quote
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse
import httpx
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.models import (
    User, Application, Company, CalendarEvent, StudyProgress,
    ResearchReport, GeneratedImage, AIConversation, Document
)
from app.schemas.schemas import UserRegister, UserLogin, TokenOut, UserOut, VerifyEmailIn, ForgotPasswordRequest, ResetPasswordRequest, PreferencesIn
from app.core.config import settings
from app.core.rate_limit import enforce_rate_limit
from app.core.security import hash_password, verify_password, create_access_token
from app.core.email import EmailDeliveryError, send_email
from app.api.deps import get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"
GOOGLE_TOKENINFO_URL = "https://oauth2.googleapis.com/tokeninfo"
OAUTH_STATE_COOKIE = "jobora_oauth_state"
OAUTH_VERIFIER_COOKIE = "jobora_oauth_verifier"


def _oauth_cookie_secure() -> bool:
    return settings.ENVIRONMENT.lower() == "production"


def _oauth_redirect_error(message: str) -> RedirectResponse:
    frontend_url = settings.FRONTEND_URL.rstrip("/") or "http://localhost:5173"
    return RedirectResponse(url=f"{frontend_url}/auth#oauth=error&message={quote(message, safe='')}", status_code=302)


@router.get("/google/login")
def google_login():
    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET or not settings.GOOGLE_REDIRECT_URI:
        raise HTTPException(status_code=503, detail="Google OAuth is not configured.")

    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    params = urlencode({
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "prompt": "select_account",
    })
    response = RedirectResponse(url=f"{GOOGLE_AUTH_URL}?{params}", status_code=302)
    response.set_cookie(OAUTH_STATE_COOKIE, state, httponly=True, secure=_oauth_cookie_secure(), samesite="lax", max_age=600)
    response.set_cookie(OAUTH_VERIFIER_COOKIE, verifier, httponly=True, secure=_oauth_cookie_secure(), samesite="lax", max_age=600)
    return response


@router.get("/google/callback")
def google_callback(request: Request, code: str = "", state: str = "", db: Session = Depends(get_db)):
    if not code or not state:
        return _oauth_redirect_error("Google OAuth did not return a valid authorization response.")

    expected_state = request.cookies.get(OAUTH_STATE_COOKIE)
    verifier = request.cookies.get(OAUTH_VERIFIER_COOKIE)
    if not expected_state or not hmac.compare_digest(state, expected_state) or not verifier:
        return _oauth_redirect_error("Google OAuth state validation failed.")

    try:
        with httpx.Client(timeout=10.0) as client:
            token_response = client.post(GOOGLE_TOKEN_URL, data={
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "code": code,
                "code_verifier": verifier,
                "grant_type": "authorization_code",
                "redirect_uri": settings.GOOGLE_REDIRECT_URI,
            })
            if not token_response.is_success:
                return _oauth_redirect_error("Google OAuth code exchange failed.")
            tokens = token_response.json()
            access_token = tokens.get("access_token")
            id_token = tokens.get("id_token")
            if not access_token:
                return _oauth_redirect_error("Google did not return an access token.")

            userinfo_response = client.get(GOOGLE_USERINFO_URL, headers={"Authorization": f"Bearer {access_token}"})
            if not userinfo_response.is_success:
                return _oauth_redirect_error("Google account verification failed.")
            google_user = userinfo_response.json()

            if id_token:
                tokeninfo_response = client.get(GOOGLE_TOKENINFO_URL, params={"id_token": id_token})
                if tokeninfo_response.is_success:
                    tokeninfo = tokeninfo_response.json()
                    if tokeninfo.get("aud") != settings.GOOGLE_CLIENT_ID or tokeninfo.get("iss") not in ("accounts.google.com", "https://accounts.google.com"):
                        return _oauth_redirect_error("Google identity verification failed.")
    except (httpx.HTTPError, ValueError):
        return _oauth_redirect_error("Google OAuth service is temporarily unavailable.")

    google_sub = str(google_user.get("sub") or "")
    email = str(google_user.get("email") or "").strip().lower()
    email_verified = google_user.get("email_verified") is True
    if not google_sub or not email or not email_verified:
        return _oauth_redirect_error("A verified Google email is required.")

    user = db.query(User).filter(User.google_sub == google_sub).first()
    if not user:
        user = db.query(User).filter(User.email == email).first()
        if user:
            if not user.is_verified:
                return _oauth_redirect_error("Linking requires an existing verified Jobora account.")
            user.google_sub = google_sub
        else:
            user = User(
                email=email,
                full_name=str(google_user.get("name") or email.split("@")[0])[:150],
                hashed_password=None,
                google_sub=google_sub,
                auth_provider="google",
                is_verified=True,
            )
            db.add(user)
    db.commit()
    db.refresh(user)

    app_token = create_access_token(str(user.id))
    frontend_url = settings.FRONTEND_URL.rstrip("/") or "http://localhost:5173"
    response = RedirectResponse(
        url=f"{frontend_url}/auth#oauth=success&access_token={quote(app_token, safe='')}",
        status_code=302,
    )
    response.delete_cookie(OAUTH_STATE_COOKIE, secure=_oauth_cookie_secure(), httponly=True, samesite="lax")
    response.delete_cookie(OAUTH_VERIFIER_COOKIE, secure=_oauth_cookie_secure(), httponly=True, samesite="lax")
    return response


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
