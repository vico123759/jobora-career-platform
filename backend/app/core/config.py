from pydantic_settings import BaseSettings, SettingsConfigDict


DEFAULT_GEMINI_MODEL = "gemini-3.5-flash"


class Settings(BaseSettings):
    PROJECT_NAME: str = "Jobora API"
    API_V1_PREFIX: str = "/api/v1"
    ENVIRONMENT: str = "development"  # set to "production" in deployment
    DATABASE_URL: str = "sqlite:///./jobora_dev.db"
    JWT_SECRET_KEY: str = "change-me-in-production-env"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    CORS_ORIGINS: str = "http://localhost:5173"
    ALLOWED_HOSTS: str = "localhost,127.0.0.1,*"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = DEFAULT_GEMINI_MODEL
    GEMINI_FALLBACK_MODEL: str = ""
    UPLOAD_DIR: str = "./uploads"
    BREVO_API_KEY: str = ""
    SENDGRID_API_KEY: str = ""
    EMAIL_PROVIDER: str = "brevo"
    EMAIL_FROM: str = ""
    MAIL_FROM: str = ""
    EMAIL_TIMEOUT_SECONDS: float = 10
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = ""
    FRONTEND_URL: str = "http://localhost:5173"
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


settings = Settings()
