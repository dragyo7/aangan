# Aangan — Release & Operations

Operational reference for CI/CD, environments, migrations, rollback, and recommended pre-launch improvements. Contains **no secrets**.

---

## Environments Topology

| Environment | Frontend / API | Database & Auth | Status |
| :--- | :--- | :--- | :--- |
| **Local dev** | Vite (`:5173`) + Uvicorn (`:8000`) | SQLite (`backend/data/aangan.db`) or local Supabase + Mailpit | Active |
| **CI** | GitHub Actions (`ubuntu-latest`) | Ephemeral `postgres:17` service container + mock Supabase/Sarvam | Active (green on `3e4ee93`) |
| **Hosted (current)** | `https://dragyo7-aangan.vercel.app` (Vercel Services project `dragyo7-aangan`) | Supabase `aangan-staging` (`iztmnebiychpsbxcqvvp`, `ap-south-1`, PG 17) | Active (**note:** no separate prod vs. staging DB yet) |
| **Legacy duplicate** | `aangan-ten.vercel.app` (Vercel project `aangan`) | Missing `DATABASE_URL` & `SARVAM_API_KEY` | **Do not use** |

## Verified Live Status (2026-12-25)

- **HEAD commit:** `3e4ee937b5733ab48f926d11608e44c6b3bebb05` (`main` matches `origin/main`).
- **GitHub Actions CI:** Run `51810381132` — `completed / success` (`1m52s`).
- **Vercel deployment (`dragyo7-aangan`):** `dpl_GmBjseAeVr6hHbsWNSk7mjZP7noz` — `READY`, SHA `3e4ee937b5733ab48f926d11608e44c6b3bebb05`.
- **Health check (`GET /health`):** `HTTP 200` — `{"status":"ok","service":"aangan-api","version":"0.1.0","auth_mode":"supabase","sarvam_configured":true}`.
- **Supabase migrations applied (`iztmnebiychpsbxcqvvp`):**
  - `20261225072347` — `initial_schema`
  - `20261225072544` — `add_fk_indexes`
  - `20261225155358` — `same_owner_fks` (verified all 3 unique + 11 composite FK constraints present)

## Migration Procedure

1. Add forward-only SQL migrations in `supabase/migrations/YYYYMMDDHHMMSS_name.sql`.
2. Verify cleanly on a disposable PostgreSQL 17 instance (and run `pytest tests/test_postgres.py`).
3. Confirm RLS remains enabled on all `public.*` tables and no `anon` grants are introduced.
4. Apply to the intended Supabase project only after verifying the project ref (`iztmnebiychpsbxcqvvp` for `aangan-staging`).
5. Never edit or drop already-applied migration files.

## Rollback Procedure

- **Application (Vercel):**
  In the Vercel Dashboard (`dragyo7-aangan` project → Deployments), promote the prior known-good `READY` deployment (`dpl_hkwcLiLEczdcLXaXJa5ThnNW2Q8x` for `e7f0a6f` or earlier rollback candidate listed in archived release reports).
- **Database:**
  Migrations are additive/constraint-hardening. Avoid destructive down-migrations on live data; prefer forward-fix migrations. For `same_owner_fks`, dropping only the named composite constraints reverses the migration without losing rows (only if explicitly approved).
- **Anonymous Auth (if enabled later):**
  Toggle **Allow anonymous sign-ins** off in Supabase Dashboard → Authentication → Sign In / Providers. The frontend automatically hides the demo button on next load.

## Launch Evaluation Recommendations (Not Yet Executed)

### 1. Vercel Region (`bom1` Mumbai vs. `iad1` US East)
- **Observation:** Reported measurements indicate functions in `iad1` querying Supabase `ap-south-1` incur noticeable cross-region round-trip latency (~2–4s cold DB calls).
- **Recommendation:** Do **not** change region blindly. Measure baseline p50/p95 latencies across `/health`, `/api/v1/dashboard`, `/api/v1/relatives`, and `/api/v1/elder-links/public/:token`, verify Sarvam API latency from `bom1` vs. `iad1`, then test and approve changing `regions` in `vercel.json`.

### 2. Custom SMTP Setup Comparison (For External Signups)
Supabase's default mailer is strictly rate-limited and intended for project team addresses. Before opening pilot signups, configure custom SMTP using one of:
- **Resend:** Simple DNS setup (SPF/DKIM/DMARC), generous starter tier, strong deliverability docs for Supabase.
- **Postmark:** Reliable transactional focus, fast delivery, paid plans after free developer quota.
- **Amazon SES:** Lowest cost at scale in `ap-south-1`, requires sandbox exit approval & IAM setup.
- **Checklist:** Verify domain DNS records → configure SMTP host/port/user/key in **Supabase Dashboard → Authentication → SMTP Settings** → test signup + password recovery on a non-team email address → never commit SMTP credentials.

### 3. Privacy-Safe Error Monitoring
- Keep exception logs free of note bodies, names, phone numbers, emails, JWTs, and elder tokens (`loggable_path()` already strips tokens).
- Recommended minimal setup: Vercel Runtime Logs + external uptime ping on `GET https://dragyo7-aangan.vercel.app/health` (alerting on non-200 or >5s timeout). If adding Sentry later, set `send_default_pii=False` and scrub request bodies and URL params.

### 4. Test vs. Live Separation
- Currently `aangan-staging` is the only active Aangan Supabase project. Before real families onboard, provision a separate `aangan-production` Supabase project with isolated `DATABASE_URL`, Auth SMTP, and daily backups, keeping `aangan-staging` strictly for demo/testing.
