import pytest
from app.core.config import (
    DEV_SQLITE_URL,
    Settings,
    build_engine_options,
    normalize_database_url,
)


def test_dev_empty_database_url_falls_back_to_sqlite():
    assert normalize_database_url("", require_postgres=False) == DEV_SQLITE_URL
    assert normalize_database_url("   ", require_postgres=False) == DEV_SQLITE_URL


def test_prod_empty_database_url_fails_fast():
    with pytest.raises(RuntimeError, match="DATABASE_URL is required in production"):
        normalize_database_url("", require_postgres=True)


def test_prod_sqlite_database_url_fails_fast():
    with pytest.raises(RuntimeError, match="SQLite DATABASE_URL is not allowed in production"):
        normalize_database_url("sqlite:///./jobora_dev.db", require_postgres=True)


def test_prod_non_postgres_scheme_fails_fast():
    with pytest.raises(RuntimeError, match="PostgreSQL scheme"):
        normalize_database_url("mysql://user:pass@host/db", require_postgres=True)


def test_error_never_leaks_connection_string():
    fake_url = "mysql://secretuser:supersecret@db.internal:3306/app"
    with pytest.raises(RuntimeError) as exc_info:
        normalize_database_url(fake_url, require_postgres=True)
    message = str(exc_info.value)
    assert "supersecret" not in message
    assert "secretuser" not in message
    assert fake_url not in message


def test_postgres_url_normalized_for_psycopg3_and_neon_ssl():
    normalized = normalize_database_url(
        "postgres://u:p@ep-cool-123-pooler.us-east-2.aws.neon.tech/neondb",
        require_postgres=True,
    )
    assert normalized.startswith("postgresql+psycopg://")
    assert "sslmode=require" in normalized


def test_postgresql_url_preserves_existing_sslmode():
    normalized = normalize_database_url(
        "postgresql://u:p@ep-cool-123.us-east-2.aws.neon.tech/neondb?sslmode=verify-full",
        require_postgres=True,
    )
    assert normalized.startswith("postgresql+psycopg://")
    assert "sslmode=verify-full" in normalized
    assert normalized.count("sslmode=") == 1


def test_local_postgres_does_not_force_ssl():
    for host in ("localhost", "127.0.0.1", "db"):
        normalized = normalize_database_url(
            f"postgresql://u:p@{host}:5432/jobora_db",
            require_postgres=True,
        )
        assert normalized.startswith("postgresql+psycopg://")
        assert "sslmode=" not in normalized


def test_build_engine_options_neon_pooler():
    s = Settings(
        ENVIRONMENT="production",
        DATABASE_URL="postgresql://u:p@ep-demo-pooler.us-east-2.aws.neon.tech/neondb",
    )
    opts = build_engine_options(s.resolved_database_url(), s)
    assert opts["pool_pre_ping"] is True
    assert opts["pool_size"] == 3
    assert opts["max_overflow"] == 5
    assert opts["pool_recycle"] == 300
    assert opts["connect_args"]["connect_timeout"] == 15
    assert opts["connect_args"]["prepare_threshold"] is None


def test_build_engine_options_neon_direct():
    s = Settings(
        ENVIRONMENT="production",
        DATABASE_URL="postgresql://u:p@ep-demo.us-east-2.aws.neon.tech/neondb",
    )
    opts = build_engine_options(s.resolved_database_url(), s)
    assert "prepare_threshold" not in opts["connect_args"]
    assert opts["connect_args"]["connect_timeout"] == 15


def test_build_engine_options_sqlite():
    s = Settings(ENVIRONMENT="development", DATABASE_URL="")
    opts = build_engine_options(s.resolved_database_url(), s)
    assert opts["connect_args"] == {"check_same_thread": False}
    assert opts["pool_pre_ping"] is True


def test_prod_settings_fail_fast_on_missing_db_url():
    s = Settings(ENVIRONMENT="production", DATABASE_URL="", _env_file=None)
    with pytest.raises(RuntimeError, match="DATABASE_URL is required in production"):
        s.resolved_database_url()
