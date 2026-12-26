> **Archived document (historical snapshot).** Superseded by [SECURITY_AND_PRIVACY.md](../SECURITY_AND_PRIVACY.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Security Audit Report

**Audit Date:** 2026-12-25
**Auditor Role:** Principal Engineer & Independent QA/Security Auditor
**Scope:** Full source inspection of `backend/`, `frontend/`, `supabase/migrations/`, `frontend/public/sw.js`, `.github/workflows/ci.yml`, and Git history.

## 1. Confirmed Findings & Remediations

| ID | Severity | Area | Finding | Status | Fix / Verification |
| :--- | :--- | :--- | :--- | :--- | :--- |
| SEC-01 | **P0** | Frontend Auth / Multi-Account | `AuthProvider` did not call `queryClient.clear()` on `logout()`, `login()`, or `register()`. Switching accounts on one device could briefly expose User A's cached relatives, notes, and reminders to User B. | **Fixed** | `frontend/src/lib/auth.tsx` now calls `queryClient.clear()` on login, register, refresh failure, and logout. |
| SEC-02 | **P1** | Backend Auth / JWT Validation | `decode_hs256_jwt()` skipped JWT header `alg` pinning (`alg=none` / algorithm-confusion hardening), `nbf`, `iss`, and `aud` validation. | **Fixed** | `backend/app/auth.py` now strictly enforces `alg == "HS256"`, `typ == "JWT"`, numeric `exp`/`nbf`, `expected_issuer`, and `expected_audience` (including Supabase `aud="authenticated"` and `{SUPABASE_URL}/auth/v1`). Verified by `test_jwt_rejects_alg_none_wrong_iss_aud_and_expired`. |
| SEC-03 | **P1** | Backend Auth / Session Revocation | `POST /api/v1/auth/logout` was a no-op; a signed-out local JWT remained valid for up to 72 hours. | **Fixed** | Added `revoked_tokens` table storing SHA-256 hashes of revoked `jti` values with opportunistic expiry pruning. Verified by `test_logout_actually_revokes_active_jwt`. |
| SEC-04 | **P1** | Elder Links / Brute Force & Abuse | Public endpoints (`/elder-links/public/{token}`, `/reply`, `/tts`) lacked rate limiting, token length checks, and reply caps (risk of spam & Sarvam TTS credit exhaustion). | **Fixed** | Added `SlidingWindowRateLimiter` (`view`: 30/min, `reply`: 10/min, `tts`: 6/min), auth endpoint limits (20/min), minimum token length guard (20–128 chars), and `MAX_REPLIES_PER_LINK = 25`. Verified by `test_elder_link_headers_malformed_token_reply_cap_and_rate_limit`. |
| SEC-05 | **P1** | Elder Links / Referrer & Caching | Private API responses and elder links lacked `Cache-Control: no-store, private` and `Referrer-Policy: no-referrer`, risking token leakage in `Referer` headers or shared caches. | **Fixed** | Updated `backend/app/main.py` security middleware (`no-store, private` on `/api/*`, `no-referrer` on `/api/v1/elder-links/*`) and added `<meta name="referrer" content="no-referrer" />` in `frontend/index.html`. |
| SEC-06 | **P1** | Voice Upload Security | `/api/v1/voice/transcribe` trusted client-supplied `duration_seconds` without server-side audio checks or MIME allowlisting. | **Fixed** | Added `wave`-based server-side WAV duration inspection (rejects spoofed >30s clips with HTTP 400) and MIME allowlist (HTTP 415). Audio bytes are processed in memory and never persisted to disk/DB. |
| SEC-07 | **P1** | AI Prompt Injection & Secret Filtering | Post-call note text was interpolated into the LLM prompt without untrusted-data framing; offline fallback did not exclude OTP/password/Aadhaar/injection lines or flag uncertainty/negation. | **Fixed** | Wrapped note text in `<post_call_note>` delimiters with explicit untrusted-data instructions in `sarvam.py` + negation/uncertainty/secret filtering in `fallback.py`. Verified by `test_fallback_filters_secrets_injection_and_flags_uncertainty_negation`. |
| SEC-08 | **P1** | PWA Service Worker Hygiene | `sw.js` only skipped `/api/` and `/elder/` paths; did not prune stale caches, skip non-GET requests, skip cross-origin requests, or exclude `?token=` URLs. | **Fixed** | Upgraded `sw.js` to `aangan-shell-v2` with strict allowlist caching (`manifest.webmanifest`, `favicon.svg` only). |
| SEC-09 | **P1** | Frontend Supabase Auth Gap | `AuthProvider` fetched `supabase_url`/`supabase_anon_key` from `/auth/config` but never implemented Supabase REST Auth calls when `auth_mode === 'supabase'`. | **Fixed** | Wired `/auth/v1/signup`, `/auth/v1/token?grant_type=password`, and `/auth/v1/logout` directly into `frontend/src/lib/auth.tsx` (note: live Supabase project testing still pending credentials). |
| SEC-10 | **P2** | Distributed Rate Limiting | In-memory rate limiter resets on process restart and is per-worker. | **Open (Documented)** | Back with Redis or edge gateway (Cloudflare / Render) before multi-replica scaling. |
| SEC-11 | **P2** | Production Token Refresh | Local dev tokens expire after 72h with no refresh endpoint; Supabase mode requires refresh handling if long sessions are needed. | **Open (Documented)** | Add `/auth/v1/token?grant_type=refresh_token` handling alongside full `@supabase/supabase-js` SDK if adopting Supabase Auth in production. |

## 2. Secrets & Git History Check
- `git ls-files` verified: **no `.env`, `.pem`, `.key`, or `.db` files committed.**
- `LOCAL_JWT_SECRET` now logs a clear warning when auto-generated ephemerally in development; `APP_ENV=production` still hard-blocks `AUTH_MODE=local`.
- `SARVAM_API_KEY` and `SUPABASE_SERVICE_ROLE_KEY` are never referenced in `frontend/`.

## 3. Authorization & RLS Model
- Every backend query derives `owner_id` solely from the validated server-side bearer token (`user.user_id`), never from request payloads.
- Canonical Supabase migration (`supabase/migrations/20261225000001_initial_schema.sql`) enables RLS on all 10 tables using `TO authenticated`, `(select auth.uid()) = owner_id`, both `USING` and `WITH CHECK` on updates, and revokes all grants from `anon`.
- **Important note on privileged backend connections:** If FastAPI connects via Supabase's privileged `postgres` / `service_role` DB URL, Postgres RLS is bypassed on that connection—so FastAPI's explicit `.filter(Model.owner_id == user.user_id)` checks are **mandatory defense-in-depth** and are verified by cross-user isolation tests in `test_api_flow.py`.
- **Unverified live item:** PostgreSQL RLS execution against a live Supabase staging project has **not yet been executed** because no dedicated staging project credentials are present in this environment.
