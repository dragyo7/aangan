from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Annotated, Any

import httpx
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.database import get_db
from app.models import FamilySpace, LocalUser, RevokedToken

bearer_scheme = HTTPBearer(auto_error=False)

LOCAL_JWT_ISSUER = "aangan-local-api"
LOCAL_JWT_AUDIENCE = "aangan-authenticated"
SUPABASE_ASYMMETRIC_ALGS = ("ES256", "RS256")
JWKS_CACHE_TTL_SECONDS = 300


@dataclass(frozen=True)
class AuthenticatedUser:
    user_id: str
    email: str | None = None
    jti: str | None = None
    exp: int | None = None
    # Signup details from Supabase. The user can edit these: treat as display text only.
    profile: dict[str, str] = field(default_factory=dict)
    # True for Supabase anonymous demo sessions (receives tighter AI/seed quotas).
    is_anonymous: bool = False


_PROFILE_LIMITS = {"display_name": 120, "family_name": 120, "preferred_language": 16}


def _profile_from_metadata(metadata: Any) -> dict[str, str]:
    if not isinstance(metadata, dict):
        return {}
    out: dict[str, str] = {}
    for key, limit in _PROFILE_LIMITS.items():
        value = metadata.get(key)
        if isinstance(value, str) and value.replace("\x00", "").strip():
            out[key] = value.replace("\x00", "").strip()[:limit]
    return out


class _JWKSCache:
    """Thread-safe TTL cache for Supabase asymmetric JWKS keys."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._entries: dict[str, tuple[float, dict[str, Any]]] = {}

    def get(self, url: str) -> dict[str, Any] | None:
        with self._lock:
            entry = self._entries.get(url)
            if entry and time.monotonic() < entry[0]:
                return entry[1]
            return None

    def set(self, url: str, data: dict[str, Any], ttl: int = JWKS_CACHE_TTL_SECONDS) -> None:
        with self._lock:
            self._entries[url] = (time.monotonic() + ttl, data)

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()


jwks_cache = _JWKSCache()


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt${_b64url_encode(salt)}${_b64url_encode(dk)}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algo, salt_b64, dk_b64 = stored_hash.split("$", 2)
        if algo != "scrypt":
            return False
        salt = _b64url_decode(salt_b64)
        expected = _b64url_decode(dk_b64)
        actual = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=len(expected))
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def create_hs256_jwt(payload: dict, secret: str, expire_hours: int) -> str:
    now = int(time.time())
    body = {
        **payload,
        "jti": secrets.token_urlsafe(24),
        "iss": payload.get("iss", LOCAL_JWT_ISSUER),
        "aud": payload.get("aud", LOCAL_JWT_AUDIENCE),
        "iat": now,
        "nbf": now,
        "exp": now + expire_hours * 3600,
    }
    header_b64 = _b64url_encode(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    payload_b64 = _b64url_encode(json.dumps(body, separators=(",", ":")).encode())
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    sig = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(sig)}"


def decode_hs256_jwt(
    token: str,
    secret: str,
    *,
    expected_issuer: str | None = None,
    expected_audience: str | None = None,
) -> dict:
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Malformed token")
    header_b64, payload_b64, sig_b64 = parts

    # Strict algorithm pinning — reject alg=none or any non-HS256 header.
    try:
        header = json.loads(_b64url_decode(header_b64).decode("utf-8"))
    except Exception as exc:
        raise ValueError("Malformed JWT header") from exc
    if not isinstance(header, dict) or header.get("alg") != "HS256":
        raise ValueError("Unsupported JWT algorithm")
    typ = header.get("typ")
    if typ is not None and str(typ).upper() != "JWT":
        raise ValueError("Invalid JWT type")

    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected_sig = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    try:
        actual_sig = _b64url_decode(sig_b64)
    except Exception as exc:
        raise ValueError("Malformed token signature") from exc
    if not hmac.compare_digest(expected_sig, actual_sig):
        raise ValueError("Invalid token signature")

    try:
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    except Exception as exc:
        raise ValueError("Malformed JWT payload") from exc
    if not isinstance(payload, dict):
        raise ValueError("Invalid JWT payload")

    now = int(time.time())
    exp = payload.get("exp")
    if not isinstance(exp, (int, float)) or int(exp) <= now:
        raise ValueError("Token expired")
    nbf = payload.get("nbf")
    if nbf is not None and (not isinstance(nbf, (int, float)) or int(nbf) > now + 30):
        raise ValueError("Token not yet valid")

    if expected_issuer is not None and payload.get("iss") != expected_issuer:
        raise ValueError("Invalid token issuer")

    if expected_audience is not None:
        aud = payload.get("aud")
        aud_ok = (isinstance(aud, str) and aud == expected_audience) or (
            isinstance(aud, list) and expected_audience in aud
        )
        if not aud_ok:
            raise ValueError("Invalid token audience")

    return payload


def _fetch_jwks(jwks_url: str, *, force_refresh: bool = False) -> dict[str, Any]:
    if not force_refresh:
        cached = jwks_cache.get(jwks_url)
        if cached is not None:
            return cached
    resp = httpx.get(jwks_url, timeout=10.0)
    resp.raise_for_status()
    data = resp.json()
    if not isinstance(data, dict) or not isinstance(data.get("keys"), list):
        raise ValueError("Malformed JWKS document")
    jwks_cache.set(jwks_url, data)
    return data


def verify_supabase_jwks_jwt(
    token: str,
    *,
    jwks_url: str,
    expected_issuer: str,
    expected_audience: str = "authenticated",
) -> dict[str, Any]:
    """Verify an asymmetric Supabase JWT (ES256 / RS256) against JWKS."""
    header = jwt.get_unverified_header(token)
    alg = header.get("alg")
    if alg not in SUPABASE_ASYMMETRIC_ALGS:
        raise ValueError(f"Unsupported asymmetric JWT algorithm: {alg}")

    kid = header.get("kid")
    jwks = _fetch_jwks(jwks_url)
    jwk_dict = _select_jwk(jwks["keys"], kid)
    if jwk_dict is None:
        # Handle key rotation once by refreshing JWKS cache.
        jwks = _fetch_jwks(jwks_url, force_refresh=True)
        jwk_dict = _select_jwk(jwks["keys"], kid)
    if jwk_dict is None:
        raise ValueError("No matching signing key found in JWKS")

    signing_key = jwt.PyJWK.from_dict(jwk_dict).key
    return jwt.decode(
        token,
        signing_key,
        algorithms=list(SUPABASE_ASYMMETRIC_ALGS),
        issuer=expected_issuer,
        audience=expected_audience,
        options={"require": ["exp", "sub", "iss", "aud"]},
    )


def _select_jwk(keys: list[dict[str, Any]], kid: str | None) -> dict[str, Any] | None:
    if kid:
        for k in keys:
            if k.get("kid") == kid:
                return k
        return None
    return keys[0] if len(keys) == 1 else None


def hash_elder_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def hash_jti(jti: str) -> str:
    return hashlib.sha256(jti.encode("utf-8")).hexdigest()


def revoke_local_token(db: Session, jti: str | None, exp: int | None) -> None:
    if not jti or not exp:
        return
    jti_digest = hash_jti(jti)
    existing = db.query(RevokedToken).filter(RevokedToken.jti_hash == jti_digest).first()
    if existing is None:
        db.add(
            RevokedToken(
                jti_hash=jti_digest,
                expires_at=datetime.fromtimestamp(int(exp), tz=timezone.utc),
            )
        )
    # Opportunistic pruning of expired revocations keeps the table bounded.
    db.query(RevokedToken).filter(RevokedToken.expires_at < datetime.now(timezone.utc)).delete()
    db.commit()


def ensure_family_space(
    db: Session,
    user_id: str,
    display_name: str,
    family_name: str = "Our Aangan",
    preferred_language: str = "en-IN",
) -> FamilySpace:
    space = db.query(FamilySpace).filter(FamilySpace.owner_id == user_id).first()
    if space is None:
        space = FamilySpace(
            owner_id=user_id,
            display_name=display_name,
            family_name=family_name,
            preferred_language=preferred_language,
            onboarding_completed=False,
        )
        db.add(space)
        try:
            db.commit()
        except IntegrityError as exc:
            # Either a parallel first request created it, or the login identity was deleted.
            db.rollback()
            space = db.query(FamilySpace).filter(FamilySpace.owner_id == user_id).first()
            if space is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED, detail="Account no longer exists."
                ) from exc
            return space
        db.refresh(space)
    return space


def _verify_supabase_token(token: str, settings: Settings) -> AuthenticatedUser:
    base_url = settings.supabase_url.rstrip("/") if settings.supabase_url else ""
    expected_iss = f"{base_url}/auth/v1" if base_url else None

    # 1. Preferred: asymmetric JWKS verification (ES256 / RS256 — modern Supabase signing keys).
    try:
        header = jwt.get_unverified_header(token)
        alg = header.get("alg")
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Malformed session token.") from exc

    if alg in SUPABASE_ASYMMETRIC_ALGS and base_url and expected_iss:
        try:
            payload = verify_supabase_jwks_jwt(
                token,
                jwks_url=f"{base_url}/auth/v1/.well-known/jwks.json",
                expected_issuer=expected_iss,
                expected_audience="authenticated",
            )
            return AuthenticatedUser(
                user_id=str(payload["sub"]),
                email=payload.get("email"),
                profile=_profile_from_metadata(payload.get("user_metadata")),
                is_anonymous=bool(payload.get("is_anonymous")),
            )
        except (jwt.PyJWTError, ValueError, httpx.HTTPError):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired Supabase session.")

    # 2. Legacy symmetric HS256 verification (only when SUPABASE_JWT_SECRET is explicitly set).
    if alg == "HS256" and settings.supabase_jwt_secret:
        try:
            payload = decode_hs256_jwt(
                token,
                settings.supabase_jwt_secret,
                expected_issuer=expected_iss,
                expected_audience="authenticated",
            )
            sub = payload.get("sub")
            if not sub:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Supabase token.")
            return AuthenticatedUser(
                user_id=str(sub),
                email=payload.get("email"),
                profile=_profile_from_metadata(payload.get("user_metadata")),
                is_anonymous=bool(payload.get("is_anonymous")),
            )
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired Supabase token.") from exc

    # 3. Authoritative fallback: verify directly against Supabase Auth API.
    if not settings.supabase_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase auth is enabled but SUPABASE_URL / SUPABASE_ANON_KEY are not configured.",
        )
    try:
        resp = httpx.get(
            f"{base_url}/auth/v1/user",
            headers={
                "Authorization": f"Bearer {token}",
                "apikey": settings.supabase_anon_key,
            },
            timeout=10.0,
        )
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Could not reach Supabase Auth service.",
        ) from exc

    if resp.status_code != 200:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired session.")
    data = resp.json()
    return AuthenticatedUser(
        user_id=str(data["id"]),
        email=data.get("email"),
        profile=_profile_from_metadata(data.get("user_metadata")),
        is_anonymous=bool(data.get("is_anonymous")),
    )


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AuthenticatedUser:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    token = credentials.credentials
    if settings.auth_mode.lower() == "supabase":
        return _verify_supabase_token(token, settings)

    try:
        payload = decode_hs256_jwt(
            token,
            settings.local_jwt_secret,
            expected_issuer=LOCAL_JWT_ISSUER,
            expected_audience=LOCAL_JWT_AUDIENCE,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session token.",
        ) from exc

    jti = payload.get("jti")
    if isinstance(jti, str):
        revoked = db.query(RevokedToken).filter(RevokedToken.jti_hash == hash_jti(jti)).first()
        if revoked is not None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session has been signed out.",
            )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session token.")
    user = db.query(LocalUser).filter(LocalUser.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account no longer exists.")
    return AuthenticatedUser(
        user_id=user.id,
        email=user.email,
        jti=jti if isinstance(jti, str) else None,
        exp=int(payload["exp"]),
    )
