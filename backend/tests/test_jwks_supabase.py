"""Asymmetric Supabase JWKS JWT verification tests (ES256 & RS256)."""

from __future__ import annotations

import json
import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec, rsa

from app import auth


def _jwk_from_public_key(pub_key, kid: str, alg: str) -> dict:
    raw = json.loads(jwt.algorithms.ECAlgorithm.to_jwk(pub_key) if alg == "ES256" else jwt.algorithms.RSAAlgorithm.to_jwk(pub_key))
    raw["kid"] = kid
    raw["alg"] = alg
    raw["use"] = "sig"
    return raw


def test_jwks_verifies_valid_es256_and_rejects_tampered_or_wrong_claims(monkeypatch):
    priv = ec.generate_private_key(ec.SECP256R1())
    other_priv = ec.generate_private_key(ec.SECP256R1())
    jwk = _jwk_from_public_key(priv.public_key(), kid="sb-es256-1", alg="ES256")
    iss = "https://example.supabase.co/auth/v1"
    jwks_url = f"{iss}/.well-known/jwks.json"

    auth.jwks_cache.clear()
    monkeypatch.setattr(auth, "_fetch_jwks", lambda _url, force_refresh=False: {"keys": [jwk]})

    now = int(time.time())
    good = jwt.encode(
        {"sub": "user-123", "email": "a@example.com", "iss": iss, "aud": "authenticated", "iat": now, "exp": now + 3600},
        priv,
        algorithm="ES256",
        headers={"kid": "sb-es256-1"},
    )
    decoded = auth.verify_supabase_jwks_jwt(good, jwks_url=jwks_url, expected_issuer=iss)
    assert decoded["sub"] == "user-123"

    # Wrong signing key rejected
    forged = jwt.encode(
        {"sub": "user-123", "iss": iss, "aud": "authenticated", "iat": now, "exp": now + 3600},
        other_priv,
        algorithm="ES256",
        headers={"kid": "sb-es256-1"},
    )
    with pytest.raises(jwt.InvalidSignatureError):
        auth.verify_supabase_jwks_jwt(forged, jwks_url=jwks_url, expected_issuer=iss)

    # Wrong audience rejected
    bad_aud = jwt.encode(
        {"sub": "user-123", "iss": iss, "aud": "anon", "iat": now, "exp": now + 3600},
        priv,
        algorithm="ES256",
        headers={"kid": "sb-es256-1"},
    )
    with pytest.raises(jwt.InvalidAudienceError):
        auth.verify_supabase_jwks_jwt(bad_aud, jwks_url=jwks_url, expected_issuer=iss)

    # HS256 rejected by asymmetric verifier
    hs = jwt.encode(
        {"sub": "user-123", "iss": iss, "aud": "authenticated", "exp": now + 3600},
        "a-test-hmac-secret-at-least-32-bytes-long",
        algorithm="HS256",
    )
    with pytest.raises(ValueError, match="Unsupported asymmetric"):
        auth.verify_supabase_jwks_jwt(hs, jwks_url=jwks_url, expected_issuer=iss)


def test_jwks_verifies_valid_rs256_and_handles_missing_kid_rotation(monkeypatch):
    priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwk = _jwk_from_public_key(priv.public_key(), kid="sb-rsa-rotated", alg="RS256")
    iss = "https://example.supabase.co/auth/v1"
    jwks_url = f"{iss}/.well-known/jwks.json"

    calls = {"count": 0}

    def fake_fetch(_url: str, force_refresh: bool = False):
        calls["count"] += 1
        # Simulate key rotation: first call returns old empty set, forced refresh returns new key.
        return {"keys": [jwk]} if force_refresh else {"keys": []}

    auth.jwks_cache.clear()
    monkeypatch.setattr(auth, "_fetch_jwks", fake_fetch)

    now = int(time.time())
    tok = jwt.encode(
        {"sub": "user-rsa", "iss": iss, "aud": "authenticated", "iat": now, "exp": now + 3600},
        priv,
        algorithm="RS256",
        headers={"kid": "sb-rsa-rotated"},
    )
    decoded = auth.verify_supabase_jwks_jwt(tok, jwks_url=jwks_url, expected_issuer=iss)
    assert decoded["sub"] == "user-rsa"
    assert calls["count"] == 2
