# Aangan — Project Status

**Last Updated:** 2026-12-25 (Live Sarvam AI + Live Supabase Staging Verified)
**Status:** **Live-Integrated Staging-Deployable MVP** *(all 4 Sarvam APIs + Supabase `aangan-staging` verified live; public HTTPS hosting deploy & physical Android testing remain).*

## Live Verified External Services
- **Supabase Staging (`aangan-staging`, `iztmnebiychpsbxcqvvp`, `ap-south-1`):** `initial_schema` + `add_fk_indexes` applied; 10/10 tables `rowsecurity = true`; 0 `anon` grants; 0 security advisors; 0 FK warnings; 2-user RLS + `ON DELETE CASCADE` verified live; `ES256` JWKS live verified.
- **Sarvam AI (live via `.env`, key never committed or leaked):**
  - `sarvam-105b` memory extraction (EN/HI/Hinglish/MR): **PASS** (`413–555ms`, Marathi negation preserved, prompt-injection/OTP stripped)
  - `sarvam-105b` conversation starters: **PASS** (`724ms`)
  - `bulbul:v4-flash` TTS (`hi-IN`/`mr-IN`/`en-IN`): **PASS** (`705–847ms`)
  - `sarvam-translate:v1`: **PASS** (`843–937ms`)
  - `saaras:v4` STT (roundtrip WAV): **PASS** (`598ms`, exact transcript)

## Key Documentation
- [LIVE_INTEGRATION_REPORT.md](LIVE_INTEGRATION_REPORT.md)
- [STAGING_DEPLOYMENT.md](STAGING_DEPLOYMENT.md)
- [FINAL_RELEASE_CHECKLIST.md](FINAL_RELEASE_CHECKLIST.md)
- [AUDIT_REPORT.md](AUDIT_REPORT.md) & [SECURITY_AUDIT.md](SECURITY_AUDIT.md)
- [RUST_MIGRATION_PLAN.md](RUST_MIGRATION_PLAN.md)
