"""Phase B hardening regression tests (R-01, R-03, R-05)."""

from __future__ import annotations

import base64

from fastapi.testclient import TestClient

from app.ai.safety import contains_sensitive_data
from app.security import rate_limiter


def _register(client: TestClient, email: str) -> tuple[str, dict[str, str]]:
    r = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "display_name": "Hardening Tester",
            "family_name": "Test Family",
        },
    )
    assert r.status_code == 201
    tok = r.json()["access_token"]
    return tok, {"Authorization": f"Bearer {tok}"}


def test_r03_urlsafe_base64_and_hex_secrets_blocked_without_false_positives():
    urlsafe_b64 = base64.urlsafe_b64encode(b"my_otp=492817\xfe\xff"[:13]).decode("ascii").rstrip("=")
    # Build a URL-safe base64 payload that contains '-' or '_' when encoded.
    urlsafe_secret = base64.urlsafe_b64encode(b"otp:492817??bank").decode("ascii").rstrip("=")
    hex_secret = b"otp is 492817 now".hex()

    assert contains_sensitive_data(f"token: {urlsafe_secret}")
    assert contains_sensitive_data(f"encoded: {hex_secret}")
    assert urlsafe_b64  # smoke

    # Legitimate family notes, dates, ages, postal PIN codes, and normal long words remain allowed.
    for safe in (
        "Her Pune pin code is 411001.",
        "Deliver Diwali sweets to PIN code 400001.",
        "Celebrated 75th birthday on 2026-12-25 with grandparents.",
        "Loves listening to Kishore Kumar songs every evening.",
        "आजींना दररोज सकाळी बागकाम करायला आवडते.",
        "Deadbeefcafe1234 is a harmless hex-like nickname.",
    ):
        assert not contains_sensitive_data(safe), f"Unexpected false positive: {safe}"


def test_r01_unverified_streaming_upload_capped_at_1mb(client: TestClient):
    _tok, headers = _register(client, "r01cap@example.com")
    streaminfo_zero = bytearray(34)
    streaminfo_zero[10:18] = ((16000 << 44) | 0).to_bytes(8, "big")
    over_1mb_flac = b"fLaC" + bytes([0x80, 0x00, 0x00, 34]) + bytes(streaminfo_zero) + (b"\x00" * (1024 * 1024 + 64))

    r_over = client.post(
        "/api/v1/voice/transcribe",
        headers=headers,
        files={"file": ("stream.flac", over_1mb_flac, "audio/flac")},
        data={"consent_given": "true"},
    )
    assert r_over.status_code == 400
    assert "1 MB" in r_over.json()["detail"]


def test_r05_llm_endpoints_enforce_rate_limits(client: TestClient):
    rate_limiter.reset()
    _tok, headers = _register(client, "r05limit@example.com")
    rel = client.post("/api/v1/relatives", headers=headers, json={"full_name": "Dadi Limit"}).json()

    note = client.post(
        "/api/v1/notes",
        headers=headers,
        json={"relative_id": rel["id"], "content": "Short test note.", "source": "typed"},
    ).json()["note"]

    # propose-memories: limit 10/min
    propose_statuses = [
        client.post(f"/api/v1/notes/{note['id']}/propose-memories", headers=headers).status_code
        for _ in range(11)
    ]
    assert 429 in propose_statuses

    # prep-card: limit 30/min
    rate_limiter.reset()
    prep_statuses = [
        client.get(f"/api/v1/relatives/{rel['id']}/prep-card", headers=headers).status_code
        for _ in range(31)
    ]
    assert 429 in prep_statuses

    # notes create: limit 20/min
    rate_limiter.reset()
    note_statuses = [
        client.post(
            "/api/v1/notes",
            headers=headers,
            json={"relative_id": rel["id"], "content": f"Note {i}", "source": "typed", "auto_propose_memories": False},
        ).status_code
        for i in range(21)
    ]
    assert 429 in note_statuses
