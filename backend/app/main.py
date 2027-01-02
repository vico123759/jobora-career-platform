from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from app.core.config import is_production_env, settings
from app.core.rate_limit import get_client_ip, rate_limiter
from app.db.session import Base, engine
import app.models.models  # noqa: F401
from app.api.routes import (
    admin,
    academy,
    applications,
    auth,
    dashboard,
    documents,
    matching,
    modules,
    outreach,
    resumes,
    tutor,
)

is_prod = is_production_env(settings.ENVIRONMENT)

if is_prod and settings.JWT_SECRET_KEY == "change-me-in-production-env":
    raise RuntimeError("SECURITY ERROR: JWT_SECRET_KEY must be set to a strong random value in production.")

# In production, schema changes must flow through Alembic migrations unless explicitly opted in.
if not is_prod or settings.AUTO_CREATE_TABLES:
    Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.2.0",
    docs_url=None if is_prod else "/docs",
    redoc_url=None if is_prod else "/redoc",
    openapi_url=None if is_prod else "/openapi.json",
)

# Restrict allowed Host headers in production
allowed_hosts = [h.strip() for h in settings.ALLOWED_HOSTS.split(",") if h.strip()]
if allowed_hosts and allowed_hosts != ["*"]:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts)

# Restrictive CORS
origins = [o.strip().rstrip("/") for o in settings.CORS_ORIGINS.split(",") if o.strip()]
if not origins:
    # No CORS origins configured — allow all origins without credentials
    # (safe fallback; set CORS_ORIGINS env var for production)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )
else:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )


@app.middleware("http")
async def security_headers_and_limits(request: Request, call_next):
    # 1. Request body size limit (helps prevent memory-exhaustion DoS)
    content_length = request.headers.get("content-length")
    if content_length and content_length.isdigit():
        if int(content_length) > settings.MAX_REQUEST_BODY_BYTES:
            return JSONResponse(
                status_code=413,
                content={"detail": "Request payload too large."},
            )

    # 2. Global API sliding-window rate limiter
    if request.url.path.startswith(settings.API_V1_PREFIX):
        ip = get_client_ip(request)
        allowed, retry_after = rate_limiter.check(
            f"api:{ip}",
            settings.API_RATE_LIMIT_MAX_REQUESTS,
            settings.API_RATE_LIMIT_WINDOW_SECONDS,
        )
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={"detail": f"Rate limit exceeded. Try again in {retry_after} seconds."},
                headers={"Retry-After": str(retry_after)},
            )

    response = await call_next(request)

    # 3. Standard HTTP security headers (OWASP recommendations)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Cache-Control"] = "no-store"
    if is_prod:
        response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains; preload"

    return response


@app.exception_handler(Exception)
async def safe_exception_handler(request: Request, exc: Exception):
    # Never leak raw stack traces or internal DB details to clients
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected internal error occurred."},
    )


app.include_router(auth.router, prefix=settings.API_V1_PREFIX)
app.include_router(applications.router, prefix=settings.API_V1_PREFIX)
app.include_router(dashboard.router, prefix=settings.API_V1_PREFIX)
app.include_router(documents.router, prefix=settings.API_V1_PREFIX)
app.include_router(modules.router, prefix=settings.API_V1_PREFIX)
app.include_router(resumes.router, prefix=settings.API_V1_PREFIX)
app.include_router(matching.router, prefix=settings.API_V1_PREFIX)
app.include_router(outreach.router, prefix=settings.API_V1_PREFIX)
app.include_router(academy.router, prefix=settings.API_V1_PREFIX)
app.include_router(admin.router, prefix=settings.API_V1_PREFIX)
app.include_router(tutor.router, prefix=settings.API_V1_PREFIX)


@app.get("/health")
def health():
    return {"status": "ok", "service": "jobora-api"}
