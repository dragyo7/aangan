# Aangan — Final Release Checklist

Use clear evidence categories: **Local** | **Mocked** | **Live External** | **Staging/Device**.

## Core Quality & Security Gates
- [x] **[Local]** Clean Git baseline at `ab42a6b`, zero secrets committed (`git ls-files` verified).
- [x] **[Local]** Backend unit, kinship (33+ paths + edge cases), security, reminder math, and cascade delete (`pytest`: **24/24 passed**).
- [x] **[Local]** Frontend typecheck (`tsc --noEmit`), Vitest (**4/4 passed**), and production Vite build (**0 warnings**, `344.12 kB` initial JS, `7.77 kB` elder chunk).
- [x] **[Local]** Desktop & mobile Chromium Playwright E2E passed (`0` page errors) at `ab42a6b`.
- [x] **[Mocked]** Sarvam AI contracts (`saaras:v4`, `sarvam-105b`, `bulbul:v4-flash`, 503 & malformed JSON fallbacks) verified via `httpx.MockTransport`.
- [x] **[Mocked]** Supabase asymmetric JWKS verification (`ES256` & `RS256` + key rotation + `aud`/`iss`/`alg` enforcement) verified using generated EC/RSA keys.
- [x] **[Local]** Deployment manifests prepared (`render.yaml`, `backend/railway.json`, `backend/Dockerfile`, `frontend/vercel.json` with security headers, `.github/workflows/ci.yml`).

## External Integration Gates (Pending Credentials / Host / Device)
- [ ] **[Live External]** Dedicated `aangan-staging` Supabase project created & migration SQL applied.
- [ ] **[Live External]** PostgreSQL RLS verified with 2 independent users (User A cannot SELECT/UPDATE/DELETE User B's rows) + cascade delete on real Postgres.
- [ ] **[Live External]** Backend JWT verifier tested against the actual staging Supabase signing key (`ES256`/`RS256` JWKS or legacy `HS256`) + logout verified.
- [ ] **[Live External]** Live `SARVAM_API_KEY` tests passed (English, Hinglish, Marathi) for `saaras:v4`, `sarvam-105b`, `bulbul:v4-flash`, and `sarvam-translate:v1` with recorded latencies.
- [ ] **[Staging]** Backend & frontend deployed to HTTPS staging with strict `CORS_ORIGINS`, `APP_ENV=production`, `AUTH_MODE=supabase`, and verified `/health`.
- [ ] **[Staging]** Complete Playwright E2E executed against deployed public staging URL.

## Real Android Device Checklist (Pending Attached Phone)
- [ ] **[Device]** Sign in, persist session across reload, sign out, and switch accounts with zero private data bleed.
- [ ] **[Device]** Grant microphone permission, record <30s clip, confirm Sarvam transcription & edit flow.
- [ ] **[Device]** Deny microphone permission and verify typed fallback works smoothly.
- [ ] **[Device]** Open elder link on mobile Chrome, verify large high-contrast text & zero private note leak.
- [ ] **[Device]** Test voice playback (Bulbul v4 Flash + Web Speech fallback).
- [ ] **[Device]** Submit elder reply, confirm it appears in owner timeline.
- [ ] **[Device]** Revoke elder link and confirm immediate lockout (`Link unavailable`).
- [ ] **[Device]** Install PWA to home screen and verify `/api/` & `/elder/` are never served from SW cache.
