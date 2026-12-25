# Aangan — Project Status

**Last Updated:** 2026-12-25 (Dedicated Supabase Staging Verified & Sarvam-Key-Ready)
**Status:** **Sarvam-API-Key-Ready, Staging-Deployable MVP** *(NOT yet cleared for public production until live Sarvam, deployed HTTPS E2E, and Android device checks pass).*

## Connected Supabase Staging (`aangan-staging`)
- **Project Ref:** `iztmnebiychpsbxcqvvp` (`ap-south-1`, `ACTIVE_HEALTHY`)
- **URL:** `https://iztmnebiychpsbxcqvvp.supabase.co`
- **Signing Algorithm:** `ES256` (live JWKS verified by `scripts/verify_live_integrations.py`)
- **Migrations Applied:** `initial_schema`, `add_fk_indexes`
- **RLS & Security:** 10/10 tables `rowsecurity = true`, 0 `anon` grants, 0 security advisors, 0 unindexed FK warnings, live 2-user RLS isolation & `ON DELETE CASCADE` passed.
- **Unrelated projects:** `Agrichain` and `Healthcare AI Platform` were never modified.

## Only Essential Remaining External Dependency
- **`SARVAM_API_KEY`** (backend environment variable). All Sarvam endpoints (`saaras:v4`, `sarvam-105b`, `bulbul:v4-flash`, `sarvam-translate:v1`) have verified defaults, timeouts, retries, strict validation, and graceful fallbacks.
- Hosting secrets for staging deploy: `DATABASE_URL` (from Supabase dashboard), `CORS_ORIGINS`, `PUBLIC_APP_URL` — template in `.env.staging.example`.

## Key Documentation
- [LIVE_INTEGRATION_REPORT.md](LIVE_INTEGRATION_REPORT.md)
- [STAGING_DEPLOYMENT.md](STAGING_DEPLOYMENT.md)
- [FINAL_RELEASE_CHECKLIST.md](FINAL_RELEASE_CHECKLIST.md)
- [AUDIT_REPORT.md](AUDIT_REPORT.md) & [SECURITY_AUDIT.md](SECURITY_AUDIT.md)
- [RUST_MIGRATION_PLAN.md](RUST_MIGRATION_PLAN.md)
