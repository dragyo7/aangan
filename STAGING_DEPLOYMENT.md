# Aangan — Staging Deployment Runbook

Zero-secret runbook for deploying Aangan's FastAPI backend, React/Vite frontend, and dedicated Supabase staging project.

## 1. Create Dedicated Supabase Staging Project
> Do **not** reuse unrelated Supabase projects (`Agrichain`, `Healthcare AI Platform`).

1. Create a new Supabase project named **`aangan-staging`** (region: `ap-south-1`).
2. Copy from **Project Settings → API & Database**:
   - `SUPABASE_URL` (`https://<ref>.supabase.co`)
   - `SUPABASE_ANON_KEY` (publishable key — safe for frontend)
   - `DATABASE_URL` (`postgresql+psycopg://postgres:<db-password>@db.<ref>.supabase.co:5432/postgres` — backend only)
3. Apply the schema & RLS migration in **Supabase SQL Editor** (or `supabase db push`):
   - File: `supabase/migrations/20261225000001_initial_schema.sql`
4. Verify all 10 tables have RLS enabled and zero `anon` grants:
   ```sql
   SELECT tablename, rowsecurity
   FROM pg_tables
   WHERE schemaname = 'public'
   ORDER BY tablename;
   -- Expect rowsecurity = true for all 10 tables.

   SELECT table_name, grantee, privilege_type
   FROM information_schema.role_table_grants
   WHERE table_schema = 'public' AND grantee = 'anon';
   -- Expect 0 rows.
   ```
5. Check **Authentication → JWT Signing Keys**:
   - Note whether the project uses **`ES256` / `RS256` (JWKS)** — FastAPI now verifies these automatically from `{SUPABASE_URL}/auth/v1/.well-known/jwks.json` with zero `SUPABASE_JWT_SECRET` needed!
   - If the project still uses legacy `HS256`, set `SUPABASE_JWT_SECRET` on the backend.

## 2. Deploy FastAPI Backend (Render or Railway)
**Render Blueprint:** Use repo-root [render.yaml](render.yaml) (Docker runtime from `backend/Dockerfile`, health check `/health`).
**Railway:** Point service root to `backend/`; [backend/railway.json](backend/railway.json) configures Dockerfile + `/health`.

Required backend environment variables (set in dashboard secrets — **never commit**):
| Variable | Staging Value |
| :--- | :--- |
| `APP_ENV` | `production` *(enforces `AUTH_MODE!=local`)* |
| `AUTH_MODE` | `supabase` |
| `DATABASE_URL` | `postgresql+psycopg://...` *(Supabase staging DB)* |
| `SUPABASE_URL` | `https://<staging-ref>.supabase.co` |
| `SUPABASE_ANON_KEY` | `<staging-publishable-key>` |
| `SUPABASE_JWT_SECRET` | *(optional — only needed for legacy HS256 projects)* |
| `SARVAM_API_KEY` | `<sarvam-key>` *(backend only)* |
| `CORS_ORIGINS` | `https://<your-staging-frontend>.vercel.app` |
| `PUBLIC_APP_URL` | `https://<your-staging-frontend>.vercel.app` |

> **Security Note:** FastAPI's `DATABASE_URL` connects with a privileged DB role, which bypasses Postgres RLS — therefore FastAPI's explicit `owner_id == user.user_id` filters remain active defense-in-depth on every endpoint. Never grant `anon` access to private tables.
> **Logging Note:** Avoid request-body logging or logging `Authorization` / `/elder/<token>` paths in reverse proxy access logs where possible.

## 3. Deploy React Frontend (Vercel)
1. Import repository in Vercel, set **Root Directory** to `frontend`.
2. [frontend/vercel.json](frontend/vercel.json) configures SPA rewrites and strict headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, and `Cache-Control: no-store, private` on `/elder/*`).
3. Set frontend environment variables:
   - `VITE_API_BASE_URL=https://<your-staging-api>.onrender.com` *(no trailing slash)*
   - `VITE_SUPABASE_URL=https://<staging-ref>.supabase.co`
   - `VITE_SUPABASE_PUBLISHABLE_KEY=<staging-publishable-key>`
4. Never add `SARVAM_API_KEY`, `DATABASE_URL`, or `SUPABASE_SERVICE_ROLE_KEY` to Vercel.

## 4. Post-Deploy Verification
```bash
# 1. Verify JWKS, live Sarvam APIs, /health, and security headers
SARVAM_API_KEY="<key>" SUPABASE_URL="https://<ref>.supabase.co" \
  python scripts/verify_live_integrations.py --api-url https://<staging-api>

# 2. Verify full end-to-end journey on deployed HTTPS staging URL
AANGAN_WEB_URL="https://<staging-frontend>" python tests/e2e/test_aangan_e2e.py
```
Then execute the manual Android checklist in [FINAL_RELEASE_CHECKLIST.md](FINAL_RELEASE_CHECKLIST.md).
