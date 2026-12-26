> **Archived document (historical snapshot).** Superseded by [AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md](../../AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Verified Production Release Report

**Date:** 2026-12-25
**Released Commit:** `a3234cbb9d6e518f3f5aaf9641057edaba5b787f` (`a3234cb`)
**Canonical Production URL:** **`https://dragyo7-aangan.vercel.app`**
**Rollback Candidate:** `dpl_CRyKA9ag3AViCEnSK2JUgWLB8aPJ` (commit `3bd10b3`, `isRollbackCandidate: true`)

---

## 1. CI, Security & Dependency Verification (VERIFIED ✅)

| Gate | Evidence | Result |
| :--- | :--- | :---: |
| **GitHub Actions CI** | [run 51795479149](https://github.com/dragyo7/aangan/actions/runs/51795479149) (`a3234cb`) — `backend` `21s`, `frontend` `28s` | **PASS** |
| **Dependabot Alerts (6/6)** | GitHub API `repos/dragyo7/aangan/dependabot/alerts?state=open` → **`0`**; `state=fixed` → `#1`–`#6` (`@vitest/mocker`, `vitest`, `tinypool`, `parse5`) all fixed at `2026-12-25T13:53:50Z` | **PASS** |
| **Local `npm audit`** | `cd frontend && npm audit` → `found 0 vulnerabilities` (prod + dev) | **PASS** |
| **Local Test Suites** | Backend `pytest`: **29 passed**, Frontend `tsc --noEmit`: **0 errors**, `vitest v4.1.12`: **4 passed**, `vite build`: **0 warnings**, local Playwright E2E: **PASS (0 page errors)** | **PASS** |
| **Secret Scan** | `git diff` + `frontend/dist/` scanned: **0 keys, DSNs, `.env`, or `.db` files tracked** | **PASS** |

---

## 2. Vercel Deployment Evidence (VERIFIED ✅)

| Project | Deployment ID | Commit SHA | State | Alias / Role |
| :--- | :--- | :--- | :---: | :--- |
| **`dragyo7-aangan`** (`prj_bfGwW6WPGQbgLO4hgzYQJkgcza3B`) | `dpl_2HScHFVcP2ncbCDftmigkWp8QEdj` | `a3234cbb9d6e518f3f5aaf9641057edaba5b787f` | **READY** | **`https://dragyo7-aangan.vercel.app`** *(Production — has `DATABASE_URL` & `SARVAM_API_KEY`)* |
| `dragyo7-aangan` (prior) | `dpl_CRyKA9ag3AViCEnSK2JUgWLB8aPJ` | `3bd10b3c749e18ff6682b6292ba9501e143d6e51` | READY | **Rollback Candidate** |
| `aangan` (`prj_pVocBme2IAFuh8z1OiImyD55nQSb`) | `dpl_AzRdrCM5DRd4URvr8gkwiZBGGSzx` | `a3234cbb9d6e518f3f5aaf9641057edaba5b787f` | READY | `https://aangan-ten.vercel.app` *(Legacy duplicate — missing `DATABASE_URL` & `SARVAM_API_KEY`; do not demo this URL)* |

---

## 3. Live Production Health, Headers & Sarvam Checks (VERIFIED ✅)

- `GET /health` → `HTTP 200` (`758ms`): `{"status":"ok","service":"aangan-api","version":"0.1.0","auth_mode":"supabase","sarvam_configured":true}`
- `GET /api/v1/auth/config` → `HTTP 200` (`569ms`), points to `https://iztmnebiychpsbxcqvvp.supabase.co`
- `GET /api/v1/dashboard` (unauthenticated) → `HTTP 401` (`734ms`)
- `GET /api/v1/elder-links/public/invalidtoken1234567890` → `HTTP 404` (`3.80s` cold Postgres start)
- `HEAD /elder/*` → `HTTP 200`, `Cache-Control: no-store, private`, `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Strict-Transport-Security: max-age=63072000; includeSubDomains; preload`
- Live Sarvam suite (`scripts/verify_live_integrations.py --api-url https://dragyo7-aangan.vercel.app`):
  - `sarvam-105b` extraction (EN/HI/Hinglish/MR): **PASS** (`412–629ms`)
  - `sarvam-105b` starters: **PASS** (`655ms`)
  - `bulbul:v4-flash` TTS: **PASS** (`582ms`)
  - `sarvam-translate:v1`: **PASS** (`768ms`)
  - `saaras:v4` STT: **PASS** (`425ms`)

---

## 4. Live Authenticated Production E2E (`https://dragyo7-aangan.vercel.app`) (VERIFIED ✅)

Executed against real Supabase Auth (`aangan-staging`, `ES256` JWT), real PostgreSQL, real Vercel backend/frontend, and real Sarvam AI using a disposable test account (`aangan.release.1798206940@gmail.com`, **subsequently erased from both app tables and `auth.users`**):

| Journey | Result | Observed Latency / Output |
| :--- | :---: | :--- |
| Supabase `ES256` login & `/api/v1/auth/me` JWKS verification | **PASS** | `HTTP 200` |
| `POST /api/v1/demo/seed` (10 relatives, 3 generations, 1 pending proposal) | **PASS** | `7750ms` (`iad1` ↔ `ap-south-1`) |
| `GET /api/v1/dashboard` (`sarvam_configured: true`) | **PASS** | `3952ms` |
| `GET /api/v1/relatives` (batched aggregate enrichment) | **PASS** | `2750ms` (`11` records incl. Self) |
| Transitive kinship cycle prevention (`Self → Dada`) | **PASS** | `HTTP 400`, `"Cycle rejected: this parent link would create a circular ancestry loop."` |
| Live post-call note + `sarvam-105b` proposals | **PASS** | `8186ms`, `provider=sarvam-105b`, `ai=True`, `2` proposals |
| Memory approve + post-approval edit + delete | **PASS** | `PATCH 200` → `PATCH 200` → `DELETE 204` |
| Elder link + live `bulbul:v4-flash` TTS + reply + revoke | **PASS** | `b64_len=176624`, reply `201`, post-revoke `HTTP 410` |
| Authenticated Playwright UI (`Home`, `Tree`, `Settings`, invalid-ID `Retry` recovery) | **PASS** | `0` page errors |
| Full data deletion UI (`Settings → Delete my data → DELETE`) | **PASS** | Redirected to `/auth`; API returned `[]`; `auth.users` row cleaned up |

---

## 5. Remaining Pre-GA Items (Not Marked Complete)
- **Physical Android device testing:** Pending — execute [ANDROID_TESTING_CHECKLIST.md](ANDROID_TESTING_CHECKLIST.md) on real hardware.
- **Region co-location optimization (optional):** Move Vercel Python functions from `iad1` to `bom1` (Mumbai) to cut cross-region DB latency to `aangan-staging` (`ap-south-1`).
- **Delete unused duplicate project (optional):** Consider removing or renaming `aangan-ten.vercel.app` (`prj_pVocBme2IAFuh8z1OiImyD55nQSb`) in Vercel Dashboard so nobody accidentally opens the secret-less duplicate.
- **Production hardening beyond MVP:** Add Supabase `refresh_token` rotation, Redis/edge rate limiting, and consider HttpOnly cookies.
