# Aangan — Project Status

**Last Updated:** 2026-12-25 (Live Integration & Release Readiness Prep)
**Status:** **Staging-Ready Locally** — production release gates await external credentials (`SARVAM_API_KEY`, dedicated `aangan-staging` Supabase project), a hosting target, and an attached Android device.

## Architecture
- **Single Backend:** FastAPI (`Python 3.12.10`) — see `openspec/adr/0001-backend-fastapi-contingency.md` and `RUST_MIGRATION_PLAN.md`.
- **Auth Verifier:** Now supports **asymmetric Supabase JWKS (`ES256` / `RS256`)** with TTL cache & rotation refresh, legacy `HS256` (when `SUPABASE_JWT_SECRET` set), `/auth/v1/user` fallback, and local dev `scrypt`/revoked-`jti` JWTs (hard-blocked when `APP_ENV=production`).

## Key Reports & Checklists
- [LIVE_INTEGRATION_REPORT.md](LIVE_INTEGRATION_REPORT.md) — Strict separation of local, mocked, live API, device, and staging results.
- [STAGING_DEPLOYMENT.md](STAGING_DEPLOYMENT.md) — Zero-secret Render/Railway/Vercel + Supabase staging runbook.
- [FINAL_RELEASE_CHECKLIST.md](FINAL_RELEASE_CHECKLIST.md) — Remaining release & Android device gates.
- [AUDIT_REPORT.md](AUDIT_REPORT.md) & [SECURITY_AUDIT.md](SECURITY_AUDIT.md) — Post-MVP audit & P0/P1 fixes.
- [RUST_MIGRATION_PLAN.md](RUST_MIGRATION_PLAN.md) — Future single-cutover Rust assessment.

## Automated Checks
- Backend `pytest -v`: **24 passed** *(verified after JWKS upgrade)*
- Frontend `typecheck` / `vitest` / `vite build`: **clean / 4 passed / 0 warnings**
- Playwright E2E (local Chromium): **passed at `ab42a6b`**
- Live harness: `python scripts/verify_live_integrations.py` (honestly reports `BLOCKED` until env credentials are provided).
