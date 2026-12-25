"""Tests for GDPR/DPDP-aligned user data export (GET /api/v1/auth/export)."""

from __future__ import annotations

import json

from fastapi.testclient import TestClient

from app.security import rate_limiter


def _register(client: TestClient, email: str) -> dict[str, str]:
    r = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "display_name": "Export User",
            "family_name": "Export Family",
        },
    )
    assert r.status_code == 201
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_export_requires_auth(client: TestClient):
    assert client.get("/api/v1/auth/export").status_code == 401


def test_export_isolates_families_and_excludes_secrets(client: TestClient):
    rate_limiter.reset()
    hdr_a = _register(client, "exp-a@example.com")
    hdr_b = _register(client, "exp-b@example.com")

    rel_a = client.post("/api/v1/relatives", headers=hdr_a, json={"full_name": "Dadi Alpha"}).json()
    client.post("/api/v1/relatives", headers=hdr_b, json={"full_name": "Dadi Beta"})
    client.post(
        "/api/v1/elder-links",
        headers=hdr_a,
        json={"relative_id": rel_a["id"], "display_message": "Namaste Alpha", "language_code": "hi-IN"},
    )

    resp = client.get("/api/v1/auth/export", headers=hdr_a)
    assert resp.status_code == 200
    body = resp.json()
    serialized = json.dumps(body)

    assert "Dadi Alpha" in serialized
    assert "Dadi Beta" not in serialized
    assert "token_hash" not in serialized
    assert "password_hash" not in serialized
    assert len(body["elder_links"]) == 1
    assert body["schema_version"] == "1.0"


def test_export_is_rate_limited(client: TestClient):
    rate_limiter.reset()
    hdr = _register(client, "exp-limit@example.com")
    statuses = [client.get("/api/v1/auth/export", headers=hdr).status_code for _ in range(6)]
    assert 429 in statuses
