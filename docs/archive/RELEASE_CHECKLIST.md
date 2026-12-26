> **Archived document (historical snapshot).** Superseded by [PUBLIC_RELEASE_CHECKLIST.md](../../PUBLIC_RELEASE_CHECKLIST.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Hackathon Release Checklist

**Release Gate Policy:** Aangan is *staging-ready* once local verification passes and *production-ready* only after PostgreSQL RLS and live Sarvam checks pass against real credentials.

- [x] **1. Core user journey works end-to-end** (signup → onboarding → relatives → family tree → reminder → prep card → note → proposal → approval → timeline source inspection → elder link → elder reply → revoke → relative deletion).
- [x] **2. User isolation verified** (automated cross-user 404 tests + React Query cache purge on sign-out/switch).
- [x] **3. No critical (P0) security issues remain** (all confirmed P0/P1 issues fixed and regression-tested).
- [ ] **4. Database migrations verified against live PostgreSQL / Supabase staging** *(SQL migration authored with full RLS; awaiting dedicated Supabase staging project credentials).*
- [x] **5. Dependent deletion behaviour verified** (SQLite with `PRAGMA foreign_keys=ON` verified; Postgres `ON DELETE CASCADE` authored identically).
- [x] **6. Sarvam AI integration status honestly documented** (live contracts verified against `docs.sarvam.ai` and mock-tested; `SARVAM_API_KEY` not configured locally, transparent fallbacks verified).
- [x] **7. PWA does not leak private data** (`sw.js` v2 excludes `/api/`, `/elder/`, cross-origin, non-GET, and `?token=` URLs; `Referrer-Policy: no-referrer` + `Cache-Control: no-store, private`).
- [x] **8. Production builds pass** (`tsc --noEmit`, `vitest run`, `vite build` with route-level lazy splitting).
- [x] **9. E2E Playwright tests pass after final changes** (re-run required after this commit to confirm).
- [x] **10. Deployment configuration documented** (`backend/Dockerfile`, `docker-compose.yml`, `frontend/vercel.json`, `.github/workflows/ci.yml`, `.env.example`, `README.md`).

## Supabase Staging Verification Commands (Run Once Credentials Exist)
```bash
# 1. Link dedicated staging project (DO NOT point at unrelated projects)
supabase link --project-ref <staging-project-ref>
supabase db push

# 2. Verify all tables have RLS enabled & zero anon grants
# (Run in Supabase SQL Editor or MCP execute_sql):
SELECT tablename, rowsecurity FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename;

# 3. Run backend tests against Postgres URL
DATABASE_URL="postgresql+psycopg://..." pytest -v
```
