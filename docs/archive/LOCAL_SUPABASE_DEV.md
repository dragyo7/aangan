> **Archived document (historical snapshot).** Superseded by [LOCAL_DEVELOPMENT.md](../LOCAL_DEVELOPMENT.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Local Supabase + Mailpit Development Guide

All routine authentication testing (signup, email confirmation, login, logout, password recovery) runs **100% locally** via Supabase CLI + Docker + **Mailpit**. **Zero outbound emails** leave your machine — protecting hosted Supabase staging from bounced-email warnings and SMTP rate limits (`HTTP 429`).

---

## 1. Environment Separation (Strict)

| Environment | Auth & Database | Email Delivery | Config Files |
| :--- | :--- | :--- | :--- |
| **Local Development** | Local Supabase (`http://127.0.0.1:54321`, Postgres 17 on `:54322`) | **Mailpit** (`http://127.0.0.1:54324`, zero outbound SMTP) | `.env.local` & `frontend/.env.local` *(gitignored!)* |
| **Hosted Staging / DB** | `aangan-staging` (`iztmnebiychpsbxcqvvp`, `ap-south-1`) | Hosted Supabase SMTP (real emails only) | `.env` *(never committed)* |
| **Production** | `https://dragyo7-aangan.vercel.app` (`prj_bfGwW6WPGQbgLO4hgzYQJkgcza3B`) | Hosted Supabase SMTP | Vercel Encrypted Environment Variables |

> `backend/app/config.py` loads `(".env", "../.env", ".env.local", "../.env.local")` in order, so `.env.local` cleanly overrides `.env` during local development without modifying `.env`. Process env vars (`os.environ`) still take highest precedence (so `pytest` uses isolated SQLite). Vite automatically loads `frontend/.env.local` ahead of `.env`.

---

## 2. Exact Commands (Start, Setup Env, Run, Stop, Reset)

> **Windows Host Note:** On this machine, `docker` on Windows PATH is a `.cmd` shim wrapping **WSL Kali Linux** (`wsl -u root -d kali-linux docker`). Supabase CLI `3.8.0` on Windows cannot invoke `.cmd` shims, so native Linux `supabase 3.8.0` is installed at `/usr/local/bin/supabase` inside WSL Kali. (On macOS/Linux or Windows with native Docker Desktop, drop the `wsl -u root -d kali-linux -- bash -c "..."` wrapper and run `supabase` directly.)

### Start Local Supabase + Mailpit
```powershell
wsl -u root -d kali-linux -- bash -c "cd /mnt/d/Apnapan/Call-Family-More && supabase start -x logflare,vector,edge-runtime,imgproxy,storage-api,realtime,supavisor"
```
First boot applies existing migrations untouched (`20261225000001_initial_schema.sql` and `20261225000002_add_fk_indexes.sql`).

### Generate Gitignored `.env.local` & `frontend/.env.local`
```powershell
python scripts/setup_local_env.py
```
Template: [.env.local.example](../../.env.local.example). Never commit `.env.local`.

### Run Backend & Frontend Locally
```powershell
# Terminal 1 — FastAPI (reads .env.local -> http://127.0.0.1:54321 + :54322)
cd backend && uvicorn app.main:app --reload --port 8000

# Terminal 2 — Vite React (reads frontend/.env.local -> http://127.0.0.1:54321)
cd frontend && npm run dev
```

### Open Local Dev Tools
- **App:** `http://localhost:5173`
- **Mailpit Inbox (confirmation & recovery emails):** `http://127.0.0.1:54324`
- **Supabase Studio (inspect local DB & users):** `http://127.0.0.1:54323`
- **Local API / Auth / JWKS:** `http://127.0.0.1:54321/auth/v1/.well-known/jwks.json`

### Stop Local Supabase
```powershell
wsl -u root -d kali-linux -- bash -c "cd /mnt/d/Apnapan/Call-Family-More && supabase stop"
```
*(Add `--no-backup` only if you want to discard local test users and data.)*

### Reset Local DB & Re-apply Migrations
```powershell
wsl -u root -d kali-linux -- bash -c "cd /mnt/d/Apnapan/Call-Family-More && supabase db reset"
```

---

## 3. Compatibility & Migration Findings Discovered
1. **Existing migrations applied cleanly** to local Postgres 17 with **0 errors**: all **10 tables** have `rowsecurity = true` and **`0` `anon` grants**, matching hosted staging.
2. **Supabase CLI 3.8.0 config syntax:** Replaced unsupported `[inbucket]` with **`[local_smtp]`** and deprecated `auth.email.enable_signup` with **`auth.email.enabled = true`** in [supabase/config.toml](../../supabase/config.toml).
3. **Local Auth signing algorithm matches staging:** Local GoTrue issues **`ES256` JWTs** verified via JWKS (`http://127.0.0.1:54321/auth/v1/.well-known/jwks.json`), matching hosted staging `aangan-staging`.
4. **SMTP isolation verified:** Inspected `supabase_auth_aangan` container env → `GOTRUE_SMTP_HOST=supabase_inbucket_aangan`, `GOTRUE_SMTP_PORT=1025`, `GOTRUE_MAILER_AUTOCONFIRM=false`.
5. **Frontend gap noted (not silently modified):** Supabase Auth **password recovery API** works end-to-end via Mailpit (`POST /auth/v1/recover` → redirect with `access_token` → `PUT /auth/v1/user`), **but `AuthPage.tsx` does not yet have a `"Forgot password?"` button or `#type=recovery` reset form.** Likewise, clicking the confirmation link redirects to `http://localhost:5173/#access_token=...&type=signup`; the user can sign in immediately afterward.
6. **Before returning to hosted staging/production emails:** Always configure custom SMTP (e.g., Resend / Postmark) on hosted Supabase so real users never hit the built-in 2-emails/hour limit or bounce warnings.
