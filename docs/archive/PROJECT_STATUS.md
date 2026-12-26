> **Archived document (historical snapshot).** Superseded by [AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md](../../AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Project Status

**Last Updated:** 2026-12-25 (Production Release Verified on commit `a3234cb`)
**Status:** **Production-Deployed & End-to-End Verified Hackathon Release** *(only physical Android hardware QA remains pending).*

## Production Release Coordinates
- **GitHub Repository:** `https://github.com/dragyo7/aangan` (`main`)
- **Released Commit:** `a3234cbb9d6e518f3f5aaf9641057edaba5b787f` (`a3234cb`)
- **GitHub Actions CI:** [run 51795479149](https://github.com/dragyo7/aangan/actions/runs/51795479149) — `backend` (`21s`) ✅, `frontend` (`28s`) ✅
- **Dependabot Alerts:** **`0` open** (all 6 alerts `#1`–`#6` verified `state: "fixed"` on GitHub)
- **Active Production URL:** **`https://dragyo7-aangan.vercel.app`** (`prj_bfGwW6WPGQbgLO4hgzYQJkgcza3B`, deployment `dpl_2HScHFVcP2ncbCDftmigkWp8QEdj`, `READY` on `a3234cb`)
- **Rollback Deployment:** `dpl_CRyKA9ag3AViCEnSK2JUgWLB8aPJ` (commit `3bd10b3`, marked `isRollbackCandidate: true`)
- **Duplicate/Legacy Vercel Project:** `aangan-ten.vercel.app` (`prj_pVocBme2IAFuh8z1OiImyD55nQSb`) deploys `a3234cb` too, **but intentionally lacks `DATABASE_URL` and `SARVAM_API_KEY` — use `https://dragyo7-aangan.vercel.app` as the canonical URL.**
- **Supabase Backend:** `aangan-staging` (`iztmnebiychpsbxcqvvp`, `ap-south-1`, `ACTIVE_HEALTHY`, 10/10 tables RLS, `ES256` JWKS)

## Live Production Verification Summary (`https://dragyo7-aangan.vercel.app`)
- `/health` → `200`, `auth_mode: "supabase"`, `sarvam_configured: true`
- Security headers → `HSTS`, `nosniff`, `DENY`, `no-referrer` + `no-store, private` on `/elder/*`
- Authenticated full E2E (disposable Supabase user, deleted afterward with `0` leftover rows):
  - Supabase `ES256` login + `/auth/me` JWKS verification: **PASS**
  - `[DEMO]` seed (10 relatives, 3 generations, 1 pending proposal): **PASS**
  - Batched `/dashboard` & `/relatives`: **PASS**
  - Transitive parent cycle rejected (`400`, `"Cycle rejected"`): **PASS**
  - Live `sarvam-105b` memory extraction (EN/HI/Hinglish/MR + starters), `bulbul:v4-flash` TTS, `sarvam-translate:v1`, `saaras:v4` STT: **PASS**
  - Memory approve + post-approval edit + delete: **PASS**
  - Elder link + live Bulbul TTS + reply + revoke → `HTTP 410`: **PASS**
  - Authenticated Playwright UI + error recovery `Retry` card + **Delete my data** UI (`DELETE /api/v1/auth/me`): **PASS** (`0` page errors)

## Known Limitations
- **Cross-region latency:** Vercel serverless region (`iad1`) calls Supabase Postgres (`ap-south-1`), causing `2.7s–8.2s` latency on multi-query/AI endpoints (`demo/seed` `7.75s`, `notes`+AI `8.19s`). Co-locating Vercel functions in `bom1` (Mumbai) would reduce DB latency substantially post-hackathon.
- **Physical Android testing:** Not yet executed (`adb` device unavailable). See [ANDROID_TESTING_CHECKLIST.md](ANDROID_TESTING_CHECKLIST.md).
- **Supabase Auth token refresh:** No automatic `refresh_token` rotation yet; users sign in again after token expiry.
- **In-memory rate limiter:** Resets per serverless cold start; add Redis/edge limits before high-traffic scaling.
- **Token storage:** SPA stores bearer token in `localStorage` (mitigated by `queryClient.clear()` + strict headers).
- **Email deletion boundary:** `DELETE /api/v1/auth/me` deletes all Aangan family rows in PostgreSQL; in `supabase` mode, removing the `auth.users` login identity itself remains an admin/provider step.

## Key Documentation
- [VERIFIED_RELEASE_REPORT.md](VERIFIED_RELEASE_REPORT.md) · [DEMO_GUIDE.md](DEMO_GUIDE.md) · [ANDROID_TESTING_CHECKLIST.md](ANDROID_TESTING_CHECKLIST.md)
- [README.md](README.md) · [STAGING_DEPLOYMENT.md](STAGING_DEPLOYMENT.md)
- [AUDIT_REPORT.md](AUDIT_REPORT.md) · [SECURITY_AUDIT.md](SECURITY_AUDIT.md)
- [FINAL_RELEASE_CHECKLIST.md](FINAL_RELEASE_CHECKLIST.md) · [RUST_MIGRATION_PLAN.md](RUST_MIGRATION_PLAN.md)
