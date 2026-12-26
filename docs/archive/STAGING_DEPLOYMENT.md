> **Archived document (historical snapshot).** Superseded by [RELEASE_AND_OPERATIONS.md](../RELEASE_AND_OPERATIONS.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Live Deployment & Verification Summary

**Date:** 2026-12-25
**Public Staging URL:** **`https://aangan-ten.vercel.app`** *(alias: `https://aangan-dragyo7s-projects.vercel.app`)*
**GitHub Repository (Private):** **`https://github.com/dragyo7/aangan`** (`main`)
**Supabase Staging Project:** **`aangan-staging`** (`iztmnebiychpsbxcqvvp`, `ap-south-1`, `ACTIVE_HEALTHY`)

## Architecture Deployed
Deployed via **Vercel Services (Beta)** (`vercel.json`) — **single atomic same-origin deployment** hosting:
- **Frontend:** React 19 + TypeScript + Vite (`frontend/`) on `/*`
- **Backend:** FastAPI (`backend/app/main.py`) on `/api/*`, `/health`, `/docs`, `/openapi.json`
- **Database & Auth:** Supabase PostgreSQL (`aangan-staging`, `ES256` JWKS) — unrelated Supabase projects untouched.

## Verified Live Results
1. **GitHub Actions CI (`run 51749515303`):** `frontend` (`23s`) ✅, `backend` (`21s`) ✅.
2. **Vercel Deployment (`dpl_WsUFtCPaJGnjpE8zDqNK9QdfsZMy`):** `READY` in `26s` ✅.
3. **Public HTTPS Endpoints (`https://aangan-ten.vercel.app`):**
   - `/` → `HTTP 200`, `nosniff`, `DENY`, `no-referrer` ✅
   - `/health` → `HTTP 200`, `{"status":"ok","service":"aangan-api","version":"0.1.0","auth_mode":"supabase","sarvam_configured":false}` (`718ms`) ✅
   - `/api/v1/auth/config` → `HTTP 200`, `cache-control: no-store, private`, pointing at `https://iztmnebiychpsbxcqvvp.supabase.co` ✅
   - `/elder/*` → `HTTP 200`, `cache-control: no-store, private`, `referrer-policy: no-referrer` ✅
4. **Live HTTPS Playwright Smoke Test:** Auth desktop + Elder mobile 404 screen verified with **0 page errors** ✅.
5. **Live Sarvam AI (via local `.env`):** `sarvam-105b` (EN/HI/Hinglish/MR + starters), `bulbul:v4-flash`, `sarvam-translate:v1`, `saaras:v4` all passed sub-second (`405–814ms`) ✅.
6. **Live Supabase Staging:** 10/10 tables RLS, 0 `anon` grants, 2-user isolation, `ON DELETE CASCADE`, 0 security advisors, 0 FK index warnings, live `ES256` JWKS ✅.

## Exact Remaining Action for Full Authenticated Public Staging
Add these **2 secrets only** in **Vercel Dashboard → `aangan` → Settings → Environment Variables** (never committed or echoed in chat), then redeploy:
1. **`DATABASE_URL`** — Supabase Dashboard → `aangan-staging` → **Project Settings → Database → Connection string** (URI format with `postgresql+psycopg://...`, use Session/Transaction Pooler URI for serverless!).
2. **`SARVAM_API_KEY`** — your Sarvam API key from local `.env`.

*(Note: After adding those two secrets, redeploying flips `/health` to `"sarvam_configured": true` and enables full authenticated signup → family tree → notes → AI proposals → elder links on `https://aangan-ten.vercel.app`!)*

## Other Open Items
- Attach a physical Android device (`adb devices` currently `0`) to run the 8-item checklist in `FINAL_RELEASE_CHECKLIST.md`.
- Review GitHub Dependabot alerts on `dragyo7/aangan/security/dependabot` (`npm audit --omit=dev` already reports `0` production vulnerabilities; alerts are in devDependencies).
