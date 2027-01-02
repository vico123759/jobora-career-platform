import re
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.email import EmailDeliveryError
from app.db.session import Base, get_db
from app.main import app


def _make_test_client():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def test_register_verify_login_me_flow(monkeypatch):
    sent = {}

    def fake_send_email(to_email: str, subject: str, html: str) -> None:
        sent["to"] = to_email
        m = re.search(r"<strong>(\d{6})</strong>", html)
        sent["code"] = m.group(1) if m else ""

    monkeypatch.setattr("app.api.routes.auth.send_email", fake_send_email)
    client = _make_test_client()
    try:
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "email": "alice@example.com",
                "full_name": "Alice Example",
                "password": "StrongPassword123!",
                "marketing_consent": False,
            },
        )
        assert reg.status_code == 201
        assert len(sent["code"]) == 6

        verify = client.post(
            "/api/v1/auth/verify-email",
            json={"email": "alice@example.com", "code": sent["code"]},
        )
        assert verify.status_code == 200

        login = client.post(
            "/api/v1/auth/login",
            json={"email": "alice@example.com", "password": "StrongPassword123!"},
        )
        assert login.status_code == 200
        token = login.json()["access_token"]

        me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me.status_code == 200
        assert me.json()["email"] == "alice@example.com"
    finally:
        app.dependency_overrides.clear()


def test_register_rolls_back_when_email_delivery_fails(monkeypatch):
    def failing_send_email(to_email: str, subject: str, html: str) -> None:
        raise EmailDeliveryError(503, "Email delivery is unavailable: no email API provider is configured.")

    monkeypatch.setattr("app.api.routes.auth.send_email", failing_send_email)
    client = _make_test_client()
    try:
        r1 = client.post(
            "/api/v1/auth/register",
            json={
                "email": "bob@example.com",
                "full_name": "Bob Example",
                "password": "StrongPassword123!",
                "marketing_consent": False,
            },
        )
        assert r1.status_code == 503

        # Should not be stuck with 409 Conflict on retry
        r2 = client.post(
            "/api/v1/auth/register",
            json={
                "email": "bob@example.com",
                "full_name": "Bob Example",
                "password": "StrongPassword123!",
                "marketing_consent": False,
            },
        )
        assert r2.status_code == 503
    finally:
        app.dependency_overrides.clear()


def test_google_auth_missing_client_id(monkeypatch):
    monkeypatch.setattr("app.api.routes.auth.settings.GOOGLE_CLIENT_ID", "")
    client = _make_test_client()
    try:
        resp = client.post("/api/v1/auth/google", json={"credential": "dummy.id.token"})
        assert resp.status_code == 503
        assert "GOOGLE_CLIENT_ID" in resp.json()["detail"]
    finally:
        app.dependency_overrides.clear()


def test_google_auth_invalid_token_returns_401(monkeypatch):
    monkeypatch.setattr("app.api.routes.auth.settings.GOOGLE_CLIENT_ID", "test-client-id")

    def bad_verify(*args, **kwargs):
        raise ValueError("Invalid token")

    monkeypatch.setattr("google.oauth2.id_token.verify_oauth2_token", bad_verify)
    client = _make_test_client()
    try:
        resp = client.post("/api/v1/auth/google", json={"credential": "invalid.id.token"})
        assert resp.status_code == 401
    finally:
        app.dependency_overrides.clear()


def test_google_auth_valid_token_creates_and_logs_in_user(monkeypatch):
    monkeypatch.setattr("app.api.routes.auth.settings.GOOGLE_CLIENT_ID", "test-client-id")

    def good_verify(*args, **kwargs):
        return {
            "email": "googleuser@example.com",
            "email_verified": True,
            "name": "Google User",
        }

    monkeypatch.setattr("google.oauth2.id_token.verify_oauth2_token", good_verify)
    client = _make_test_client()
    try:
        # First call auto-creates verified user and returns JWT
        r1 = client.post("/api/v1/auth/google", json={"credential": "valid.id.token"})
        assert r1.status_code == 200
        data1 = r1.json()
        assert data1["token_type"] == "bearer"
        assert data1["user"]["email"] == "googleuser@example.com"
        assert data1["user"]["full_name"] == "Google User"

        # Second call logs in existing user
        r2 = client.post("/api/v1/auth/google", json={"credential": "valid.id.token"})
        assert r2.status_code == 200
        assert r2.json()["user"]["id"] == data1["user"]["id"]
    finally:
        app.dependency_overrides.clear()
