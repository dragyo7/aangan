> **Archived document (historical snapshot).** Superseded by [RELEASE_AND_OPERATIONS.md](../RELEASE_AND_OPERATIONS.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Deployment & Custom SMTP Runbook

**Canonical Production App:** **`https://dragyo7-aangan.vercel.app`** (`prj_bfGwW6WPGQbgLO4hgzYQJkgcza3B`)
**Do NOT deploy or demo:** `https://aangan-ten.vercel.app` (`prj_pVocBme2IAFuh8z1OiImyD55nQSb` — legacy secret-less duplicate missing `DATABASE_URL` & `SARVAM_API_KEY`).
**Rollback Candidate (Current Live Prod):** `dpl_2HScHFVcP2ncbCDftmigkWp8QEdj` (commit `a3234cb`)

---

## 1. Pre-Push Verification Gate *(Run Only When Ready to Push)*
1. Verify branch `main` and commit list (`git log --oneline origin/main..HEAD`).
2. Confirm zero `.env`, `.db`, `.png`, or credential literals in commits.
3. Confirm required Vercel env vars on `dragyo7-aangan` (do NOT print values):
   - `APP_ENV=production`, `AUTH_MODE=supabase`
   - `DATABASE_URL` (pooled Supabase Postgres URI)
   - `SUPABASE_URL`, `SUPABASE_ANON_KEY` (and `SUPABASE_JWT_SECRET` if HS256 fallback used)
   - `SARVAM_API_KEY` (backend only)
   - `PUBLIC_APP_URL=https://dragyo7-aangan.vercel.app`
   - `CORS_ORIGINS=https://dragyo7-aangan.vercel.app`
   - *(Optional later)* `SARVAM_TTS_SPEAKERS_JSON` once regional v4 personas are verified live.
4. **Database migrations:** None added by commits `2e3d8ab`–`bf7f47e` or this sprint — **zero hosted Supabase schema changes required.**

---

## 2. Controlled Push & Live Smoke Procedure *(Requires Explicit User Approval)*
1. Push local `main` to `origin/main` (only after approval!).
2. Verify **GitHub Actions CI** passes both `backend` and `frontend` jobs.
3. Verify Vercel `dragyo7-aangan` deploys exact new `HEAD` (`READY`).
4. Run live read-only & smoke checks:
   - `GET /health` → `HTTP 200`, `auth_mode: "supabase"`, `sarvam_configured: true`
   - `GET /api/v1/auth/config` → points to expected Supabase project
   - `GET /privacy` & `GET /terms` → `HTTP 200`, zero console errors
   - `GET /api/v1/dashboard` (unauthenticated) → `HTTP 401`
   - Disposable synthetic account E2E: login → seed → note + secret filter (`OTP` blocked, postal PIN kept) → elder link + `bulbul:v4-flash` TTS (verify 2nd tap hits cache faster) → JSON export → revoke (`410`) → delete data → delete `auth.users` row.
5. **Instant Rollback:** Vercel Dashboard → `dragyo7-aangan` → Deployments → `dpl_2HScHFVcP2ncbCDftmigkWp8QEdj` → **Instant Rollback**.

---

## 3. Custom SMTP Setup for Hosted Supabase *(HUMAN ACTION REQUIRED — Zero Paid Services Activated Yet)*
To stop hosted Supabase transactional email bounce warnings before inviting pilot families:
1. Choose provider: **Resend** (`smtp.resend.com`, port `465`/`587`) or **Postmark** (`smtp.postmarkapp.com`, port `587`).
2. Verify a dedicated sender domain (e.g., `mail.<yourdomain>`) with DNS records:
   - **SPF** (`TXT`)
   - **DKIM** (`TXT` / `CNAME` provided by Resend/Postmark)
   - **DMARC** (`TXT` at `_dmarc.<yourdomain>`, start with `v=DMARC1; p=none;`)
3. In **Supabase Dashboard → Authentication → SMTP Settings**:
   - Enable Custom SMTP, enter host, port, username, password (SMTP API key — never commit!), sender email (`no-reply@mail.<yourdomain>`), sender name (`Aangan`).
   - Keep **Confirm email = ON** (never disable on staging/production!).
4. Configure **Bounce/Complaint Webhook** in Resend/Postmark to alert pilot admin immediately on bounces.
5. Test with **1** real controlled inbox: signup → verify arrival in Inbox (not Spam) → click confirmation link → password recovery round-trip.

---

## 4. Optional `bom1` Region Co-Location Plan *(Deferred — Requires Approval)*
After pilot smoke tests, benchmark adding `"regions": ["bom1"]` (Mumbai) to `vercel.json` to reduce `iad1 ↔ ap-south-1` DB RTT (`~2.8–9.1s` → projected `~0.4–1.5s`), keeping `dpl_2HScHFVcP2ncbCDftmigkWp8QEdj` ready for instant rollback.
