> **Archived document (historical snapshot).** Superseded by [PUBLIC_RELEASE_CHECKLIST.md](../../PUBLIC_RELEASE_CHECKLIST.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Final Release Checklist

Categories: **Live Verified** | **Local** | **Mocked** | **Pending External**

## Completed Gates
- [x] **[Local]** Preserved clean milestones `ab42a6b` and `f96c949`, zero hardcoded secrets or committed `.env`/`.db` files.
- [x] **[Live Verified]** Dedicated `aangan-staging` Supabase project (`iztmnebiychpsbxcqvvp`, `ap-south-1`, `ACTIVE_HEALTHY`) created — unrelated projects untouched.
- [x] **[Live Verified]** Migrations applied (`initial_schema` + `add_fk_indexes`). All **10 tables** have `rowsecurity = true`, **0 `anon` grants**, **0 security advisors**, **0 unindexed FK warnings**.
- [x] **[Live Verified]** Two-user PostgreSQL RLS isolation verified (`SELECT`/`UPDATE`/`DELETE` return 0 rows; spoofed `owner_id` INSERT raises `42501`; `anon` SELECT raises `42501`).
- [x] **[Live Verified]** Real PostgreSQL `ON DELETE CASCADE` verified (`0` orphan rows across all 8 child tables).
- [x] **[Live Verified]** Live Supabase JWKS endpoint verified (`algorithms=['ES256']`, matches `auth.py` asymmetric verifier).
- [x] **[Local]** Backend `pytest` (**24/24 passed**), frontend `tsc --noEmit`, `vitest` (**4/4 passed**), `vite build` (**0 warnings**), plus `ErrorBoundary` and `VoiceRecorder` discard/cancel support.
- [x] **[Local]** Staging env template ([.env.staging.example](../../.env.staging.example)) and deploy manifests ([render.yaml](../../render.yaml), [backend/railway.json](../../backend/railway.json), [frontend/vercel.json](../../frontend/vercel.json)) ready.
- [x] **[Mocked]** Sarvam AI adapter contracts (`saaras:v4`, `sarvam-105b`, `bulbul:v4-flash`, fallbacks) & EC/RSA JWKS tests passed.

## Remaining Gates (Required Before Public Production)
- [x] **[Live Verified]** Live `SARVAM_API_KEY` tests passed (English, Hindi, Hinglish, Marathi) for `sarvam-105b` (extraction + starters), `bulbul:v4-flash` TTS, `sarvam-translate:v1`, and `saaras:v4` STT — all sub-second (`413–843ms`).
- [x] **[Live Verified]** Live full-stack Playwright E2E with real `SARVAM_API_KEY` active passed (`0` page errors, `AI Proposal · sarvam-105b` verified in UI).
- [x] **[Local]** `npm audit --omit=dev` → `0` vulnerabilities; zero secret key leakage in `frontend/dist/`.
- [ ] **[Pending External]** Set `DATABASE_URL` (from Supabase dashboard), `SARVAM_API_KEY`, `CORS_ORIGINS`, and `PUBLIC_APP_URL` on Render/Railway, deploy frontend to Vercel, and confirm `/health`.
- [ ] **[Pending External]** Run `AANGAN_WEB_URL="https://<staging-frontend>" python tests/e2e/test_aangan_e2e.py` against the deployed HTTPS staging URL.
- [ ] **[Pending External]** Connect an Android device and verify sign-in/out, mic allow/deny, ≤30s recording + discard, elder view playback/reply/revocation, PWA install, and account-switching cache isolation.
