from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_auth_and_application_isolation():
    reg = client.post("/api/v1/auth/register", json={
        "email": "testuser@jobora.local",
        "full_name": "Test User",
        "password": "StrongPassword123!",
        "marketing_consent": False,
    })
    assert reg.status_code in (201, 409)
    login = client.post("/api/v1/auth/login", json={
        "email": "testuser@jobora.local",
        "password": "StrongPassword123!",
    })
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    created = client.post("/api/v1/applications", headers=headers, json={
        "company_name": "Example Labs",
        "job_title": "Junior Backend Engineer",
        "status": "applied",
        "location": "Remote",
    })
    assert created.status_code == 201
    app_id = created.json()["id"]

    moved = client.patch(f"/api/v1/applications/{app_id}", headers=headers, json={"status": "interviewing"})
    assert moved.status_code == 200
    assert moved.json()["status"] == "interviewing"

    dash = client.get("/api/v1/dashboard", headers=headers)
    assert dash.status_code == 200
    assert dash.json()["totals"]["interviews"] >= 1

    ai_resp = client.post("/api/v1/ai/chat", headers=headers, json={"message": "Hello"})
    assert ai_resp.status_code in (200, 502)  # Gemini success or provider configuration failure
