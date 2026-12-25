# Aangan — Project Status

**Last Updated:** 2026-12-25 (Post-MVP Audit & Release Hardening Complete)
**Status:** **Staging-Ready Hackathon MVP** (all local automated checks, security hardening, and Playwright E2E verified). Live cloud production verification awaits dedicated Supabase staging & Sarvam API credentials.

## Environment & Architecture
- **Single Backend:** FastAPI (`Python 3.12.10`) — see `openspec/adr/0001-backend-fastapi-contingency.md` and `RUST_MIGRATION_PLAN.md`.
- **Rust Toolchain Check (verified 2026-12-25):** `rustc 1.100.1` / `cargo 1.100.1` installed; `vswhere.exe`, `cl.exe`, `link.exe`, and `gcc.exe` are missing. Do NOT maintain a second backend.
- **External Credentials:** `SARVAM_API_KEY` and dedicated `SUPABASE_*` staging vars are unset locally; unrelated Supabase projects were untouched.

## Completed Audit Documents
- [AUDIT_REPORT.md](AUDIT_REPORT.md) — Feature verification matrix, performance before/after (`-50.2%` initial JS, `-98.9%` elder view JS), open P2/P3 items.
- [SECURITY_AUDIT.md](SECURITY_AUDIT.md) — 11 findings (1 P0, 8 P1 fixed & regression-tested; 2 P2 documented).
- [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md) — Release gates & Supabase staging SQL verification commands.
- [RUST_MIGRATION_PLAN.md](RUST_MIGRATION_PLAN.md) — Windows linker setup, `aangan-kinship` crate plan, FastAPI → Axum contract map.

## Verified Test Summary
- **Backend (`pytest -v`):** **22 passed** (4.23s) — 33+ kinship paths + half-sibling/conflict/cycle edge cases, full API lifecycle, owner isolation, cascade delete, JWT alg/iss/aud/exp/revocation, elder-link rate-limit/headers/reply-cap, server-side WAV duration & MIME checks, prompt-injection/secret/negation/uncertainty guards, Sarvam contract & fallback tests, reminder month-end & leap-year tests.
- **Frontend (`npm run typecheck && npm test && npm run build`):** **passed** — `tsc --noEmit` clean, Vitest **4/4 passed**, Vite production build **0 warnings** (`344.12 kB` initial JS, `7.77 kB` elder chunk).
- **Playwright E2E:** Re-run executed after hardening fixes (see latest run in `AUDIT_REPORT.md` / final report).

## Remaining Blockers for Production Gate
1. Dedicated Supabase staging project needed to execute `supabase/migrations/20261225000001_initial_schema.sql` and verify live PostgreSQL RLS policies.
2. Live `SARVAM_API_KEY` needed to test `saaras:v4`, `sarvam-105b`, `bulbul:v4-flash`, and `sarvam-translate:v1` against production APIs.
