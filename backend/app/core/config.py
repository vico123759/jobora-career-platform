from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from pydantic_settings import BaseSettings, SettingsConfigDict


DEFAULT_GEMINI_MODEL = "gemini-3.5-flash"
DEV_SQLITE_URL = "sqlite:///./jobora_dev.db"
LOCAL_POSTGRES_HOSTS = {"localhost", "127.0.0.1", "::1", "db"}


def is_production_env(environment: str) -> bool:
    return (environment or "").strip().lower() == "production"


def normalize_database_url(raw_url: str, *, require_postgres: bool = False) -> str:
    """Validate and normalize DATABASE_URL for SQLAlchemy + psycopg v3.

    Never includes the raw URL or credentials in raised error messages.
    """
    url = (raw_url or "").strip().strip('"').strip("'").strip()
    if not url:
        if require_postgres:
            raise RuntimeError(
                "DATABASE_URL is required in production. SQLite fallback is disabled."
            )
        return DEV_SQLITE_URL

    lower = url.lower()
    if lower.startswith("sqlite"):
        if require_postgres:
            raise RuntimeError(
                "SQLite DATABASE_URL is not allowed in production. Configure a PostgreSQL URL."
            )
        return url

    if lower.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://"):]
    elif lower.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]

    parsed = urlsplit(url)
    if not parsed.scheme.startswith("postgresql"):
        if require_postgres:
            raise RuntimeError(
                "DATABASE_URL must use a PostgreSQL scheme in production."
            )
        return url

    # Enforce SSL for remote Postgres hosts (e.g., Neon) unless sslmode is already set.
    hostname = (parsed.hostname or "").lower()
    query_params = dict(parse_qsl(parsed.query, keep_blank_values=True))
    if hostname and hostname not in LOCAL_POSTGRES_HOSTS and "sslmode" not in query_params:
        query_params["sslmode"] = "require"
        url = urlunsplit(parsed._replace(query=urlencode(query_params)))

    return url


def build_engine_options(database_url: str, settings_obj: "Settings") -> dict:
    """Return SQLAlchemy create_engine kwargs tuned for SQLite or Neon Free Postgres."""
    if database_url.lower().startswith("sqlite"):
        return {
            "connect_args": {"check_same_thread": False},
            "pool_pre_ping": True,
        }

    connect_args: dict = {"connect_timeout": settings_obj.DB_CONNECT_TIMEOUT_SECONDS}
    hostname = (urlsplit(database_url).hostname or "").lower()
    if "-pooler" in hostname:
        # Disable psycopg3 client-side prepared statements for PgBouncer transaction pooling.
        connect_args["prepare_threshold"] = None

    return {
        "connect_args": connect_args,
        "pool_pre_ping": True,
        "pool_size": settings_obj.DB_POOL_SIZE,
        "max_overflow": settings_obj.DB_MAX_OVERFLOW,
        "pool_recycle": settings_obj.DB_POOL_RECYCLE_SECONDS,
        "pool_timeout": settings_obj.DB_POOL_TIMEOUT_SECONDS,
    }


class Settings(BaseSettings):
    PROJECT_NAME: str = "Jobora API"
    API_V1_PREFIX: str = "/api/v1"
    ENVIRONMENT: str = "development"  # set to "production" in deployment
    DATABASE_URL: str = ""
    DB_POOL_SIZE: int = 3
    DB_MAX_OVERFLOW: int = 5
    DB_POOL_RECYCLE_SECONDS: int = 300
    DB_POOL_TIMEOUT_SECONDS: int = 30
    DB_CONNECT_TIMEOUT_SECONDS: int = 15
    AUTO_CREATE_TABLES: bool = False
    JWT_SECRET_KEY: str = "change-me-in-production-env"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    CORS_ORIGINS: str = ""
    ALLOWED_HOSTS: str = "localhost,127.0.0.1,*"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = DEFAULT_GEMINI_MODEL
    GEMINI_FALLBACK_MODEL: str = ""
    GOOGLE_CLIENT_ID: str = ""
    UPLOAD_DIR: str = "./uploads"
    BREVO_API_KEY: str = ""
    SENDGRID_API_KEY: str = ""
    EMAIL_PROVIDER: str = "brevo"
    EMAIL_FROM: str = ""
    MAIL_FROM: str = ""
    EMAIL_TIMEOUT_SECONDS: float = 10
    # Multi-source job aggregation & Neon cache bounds
    JOBS_CACHE_TTL_SECONDS: int = 1800  # 30 minutes
    JOBS_CACHE_MAX_ROWS: int = 2000  # bounded storage for Neon 1 GB free tier
    JOBS_FETCH_TIMEOUT_SECONDS: float = 12.0
    JOBS_USER_AGENT: str = "Jobora/1.2 (+https://github.com/DarkVicoNox/jobora-career-platform)"
    # Security: Account lockout & Rate limiting
    MAX_FAILED_LOGIN_ATTEMPTS: int = 5
    ACCOUNT_LOCKOUT_MINUTES: int = 15
    LOGIN_RATE_LIMIT_MAX_ATTEMPTS: int = 10
    LOGIN_RATE_LIMIT_WINDOW_SECONDS: int = 900  # 15 minutes
    REGISTER_RATE_LIMIT_MAX_ATTEMPTS: int = 5
    REGISTER_RATE_LIMIT_WINDOW_SECONDS: int = 3600  # 1 hour
    API_RATE_LIMIT_MAX_REQUESTS: int = 120
    API_RATE_LIMIT_WINDOW_SECONDS: int = 60  # 1 minute
    MAX_REQUEST_BODY_BYTES: int = 12 * 1024 * 1024  # 12 MB cap (allows 10 MB uploads)

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    def resolved_database_url(self) -> str:
        return normalize_database_url(
            self.DATABASE_URL,
            require_postgres=is_production_env(self.ENVIRONMENT),
        )


settings = Settings()
