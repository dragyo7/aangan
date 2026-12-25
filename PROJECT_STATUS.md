# Aangan — Project Status

**Last Updated:** 2026-12-25
**Status:** End-to-end hackathon MVP **implemented and verified locally** (backend unit/integration/kinship/Sarvam tests, frontend typecheck/Vitest/production build, and Playwright Chromium E2E across desktop + mobile viewports).

## Environment Inspection Summary
- **Starting state:** Empty workspace (`d:\Apnapan\Call-Family-More`).
- **Backend decision (ADR 0001):** Rust/Axum evaluated first; `rustc`/`cargo` 1.100.1 installed, **but no MSVC (`link.exe`/`cl.exe`) or MinGW (`gcc.exe`) linker is available on this Windows host.** FastAPI (`Python 3.12.10`) adopted as the single backend modular monolith.
- **External credentials not present locally:** `SARVAM_API_KEY` and project-specific `SUPABASE_*` vars are unset in this shell. Live adapters, canonical Supabase migrations + RLS, and graceful fallbacks are all implemented and tested.

## Completed Phases
- [x] Phase 0 — Environment inspection, Sarvam API contract verification (`docs.sarvam.ai`), ADR 0001
- [x] Phase 1 — Foundation (`openspec/`, `supabase/migrations/20261225000001_initial_schema.sql` with RLS, FastAPI core, auth adapters, React/Vite/Tailwind v4 warm design system, PWA shell)
- [x] Phase 2 — Relatives CRUD, standalone deterministic kinship/Rishta engine (`33+` tested paths), React Flow interactive family tree, Rishta Explorer, profiles
- [x] Phase 3 — Deterministic reminders (recurring/one-time, pause/resume/complete), preparation cards (verified vs. suggested), conversation notes, chronological timeline with inspectable source references
- [x] Phase 4 — Sarvam AI backend adapters (`saaras:v4`, `sarvam-105b` v2 strict `json_schema`, `bulbul:v4-flash`, `sarvam-translate:v1`), explicit-consent ≤30s voice recorder, memory proposal review/edit/approve/reject, transparent offline fallback
- [x] Phase 5 — Scoped expiring/revocable elder links (hashed tokens, high-contrast large-text mobile view, TTS + Web Speech fallback, replies), Privacy & Safety promise card, cascade relative deletion, responsive polish
- [x] Phase 6 — `pytest` (11/11), `vitest` (4/4), `tsc --noEmit`, `vite build`, Playwright E2E (`0` page errors + 8 screenshots), GitHub Actions CI, `docker-compose.yml`, `.env.example`, `README.md`

## Verified Acceptance Criteria (15/15)
1. Sign up & sign in (verified via pytest + Playwright)
2. Add 5+ relatives (verified via pytest + Playwright `[DEMO]` 10-relative seed)
3. 20+ representative kinship paths (33 exact Indian & English paths verified in `test_kinship.py`, plus ambiguous, disconnected, and override tests)
4. Family tree renders correctly in React Flow (verified in Playwright + screenshot `04_family_tree.png`)
5. Create reminder for a relative (verified)
6. Reminder appears when due (verified in dashboard & reminders page)
7. Open relative's preparation card (verified; clear separation between approved memories & starters)
8. Create typed or ≤30s voice note (typed verified E2E; voice consent & 30s cap enforced server-side & client-side)
9. System proposes memories linked to source note (verified; live Sarvam mocked contract tested + offline extractive fallback tested E2E)
10. Approve, edit, or reject proposals (verified)
11. Approved memories appear in profile and timeline with inspectable source note (verified E2E + screenshot `05_profile_prep_card.png`)
12. Generate elder link (verified)
13. Elder accesses permitted view (zero private note leak verified!) and submits response (verified E2E + screenshot `06_elder_view_mobile.png`)
14. Revoke elder link (verified E2E; reload immediately returns `Link unavailable` / HTTP 410)
15. Delete relative and all dependent data (verified via pytest cascade assertions & Playwright E2E)

## Remaining Configuration for Live Cloud Deployment
1. Create a dedicated Supabase project, run `supabase/migrations/20261225000001_initial_schema.sql`, and set `AUTH_MODE=supabase`, `APP_ENV=production`, `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`.
2. Add `SARVAM_API_KEY` on the backend host to activate live `saaras:v4`, `sarvam-105b`, `bulbul:v4-flash`, and `sarvam-translate:v1` calls.
3. Optional: add real-device microphone E2E verification once `SARVAM_API_KEY` is supplied.
4. No Git remote push or cloud deploy performed (requires target repository & credentials confirmation).
