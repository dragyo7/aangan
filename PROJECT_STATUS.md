# Aangan — Project Status

**Last Updated:** 2026-12-25 (Final Release-Quality Phase on top of `3bd10b3`)
**Status:** **Release-Ready Staging MVP (Hackathon Demo Ready)** — *all code audits, 6 Dependabot dev alerts, backend/frontend tests, bundle optimization, and security hardening complete; physical Android device check and Supabase Auth token-refresh remain documented post-hackathon items.*

## Verified Gates Summary
- **Backend tests (`pytest -v`):** **29 passed**, 1 Starlette deprecation warning (`httpx2`).
- **Frontend typecheck (`tsc --noEmit`):** **0 errors**.
- **Frontend unit tests (`vitest v4.1.12`):** **4 passed**.
- **Frontend production build (`vite v6.4.6`):** **0 warnings** (`index.js` `401.18 kB` / `127.75 kB` gzip; lazy `FamilyTreePage` `200.47 kB` / `65.36 kB` gzip; lazy `ElderViewPage` `8.38 kB` / `3.01 kB` gzip).
- **Dependency audit (`npm audit`):** **`found 0 vulnerabilities`** across **all** production & dev dependencies (all 6 GitHub Dependabot alerts resolved via `vitest@^4.1.12` + `jsdom@^29.1.1`).
- **Supabase Staging (`aangan-staging`, `iztmnebiychpsbxcqvvp`, `ap-south-1`):** 10/10 tables `rowsecurity = true`, 0 `anon` grants, 0 security advisors, 0 FK index warnings, live `ES256` JWKS verified.
- **Public Staging URL:** `https://aangan-ten.vercel.app` (Vercel Services unified deploy; verify `/health` shows `"sarvam_configured": true` after adding secrets in Vercel Dashboard).
- **Sarvam AI (live verified via `.env`):** `sarvam-105b` (`413–724ms`), `bulbul:v4-flash` (`705–847ms`), `sarvam-translate:v1` (`843–937ms`), `saaras:v4` (`598ms`).

## Final-Phase Enhancements Completed
- Self-service full data deletion (`DELETE /api/v1/auth/me` + **Settings → Delete my data** confirmation dialog).
- Transitive BFS cycle rejection on parent edges (`POST /api/v1/relationships`).
- Per-user rate limiting on authenticated Sarvam voice endpoints (`/transcribe`, `/synthesize`, `/translate`).
- Eliminated N+1 queries in `/relatives`, `/dashboard`, `/memories`, `/notes`, and `/prep-card` via batch aggregate helpers.
- Serverless Postgres `NullPool` on Vercel (`VERCEL` env var).
- UI/a11y/error recovery: Retry buttons on all fetch failures, skip-to-content link, `min-h-[44px]` mobile nav targets, `aria-expanded` / `aria-pressed` / `aria-live`, local-time `datetime-local` defaults, `confidence_note` warnings on memory proposals, inline edit/delete for approved memories, delete for important dates, elder audio stop button, and separated elder `loadError` vs `replyError`.
- Enhanced synthetic `[DEMO]` seed with 1 sample pending memory proposal and UTC-consistent dates.
- Created [DEMO_GUIDE.md](DEMO_GUIDE.md) with 2-minute script and failure backup plan.

## Key Documentation
- [README.md](README.md) · [DEMO_GUIDE.md](DEMO_GUIDE.md)
- [STAGING_DEPLOYMENT.md](STAGING_DEPLOYMENT.md) · [VERIFIED_RELEASE_REPORT.md](VERIFIED_RELEASE_REPORT.md)
- [FINAL_RELEASE_CHECKLIST.md](FINAL_RELEASE_CHECKLIST.md)
- [AUDIT_REPORT.md](AUDIT_REPORT.md) · [SECURITY_AUDIT.md](SECURITY_AUDIT.md)
- [RUST_MIGRATION_PLAN.md](RUST_MIGRATION_PLAN.md)
