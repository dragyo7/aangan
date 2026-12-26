# Aangan — Local Development Guide

This guide covers zero-dependency local development (SQLite + local auth), optional local Supabase + Mailpit testing, and Windows PowerShell / WSL notes.

## Prerequisites

- **Python 3.11+** (verified on Python 3.12)
- **Node.js 20+** (CI uses Node 22) and `npm`
- **Git**
- Optional: **Docker Desktop** + Supabase CLI (`npx supabase`) for local PostgreSQL + Mailpit email testing
- Optional: **Playwright** (`pip install playwright && playwright install chromium`) for browser E2E tests

## Quickstart (Zero-Dependency Local Mode)

Local mode uses SQLite (`backend/data/aangan.db` with `PRAGMA foreign_keys=ON`), local scrypt/HS256 auth, and offline extractive AI fallbacks when `SARVAM_API_KEY` is omitted.

### 1. Clone and configure environment

```bash
git clone https://github.com/dragyo7/aangan.git
cd aangan
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Generate a local JWT secret and set `LOCAL_JWT_SECRET` in `.env` (optional in dev; if left as default/empty, an ephemeral secret is generated per restart):

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Keep `AUTH_MODE=local` and `APP_ENV=development` for offline development. Never commit `.env` or `.env.local`.

### 2. Backend setup

```bash
cd backend
python -m pip install -e ".[dev]"
python -m uvicorn app.main:app --reload --port 8000
```

Verify health:

```bash
curl http://127.0.0.1:8000/health
```

Expected response: `{"status":"ok","service":"aangan-api","version":"0.1.0","auth_mode":"local","sarvam_configured":false}` (or `true` if you set `SARVAM_API_KEY`).

### 3. Frontend setup

In a second terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api` to `http://localhost:8000` (or uses `VITE_API_BASE_URL` if configured).

### 4. Try the sample family locally

1. Register any synthetic local account (e.g., `aarav.demo@example.com`) at `http://localhost:5173/auth`.
2. Complete or skip onboarding.
3. Click **Load [DEMO] sample family** (calls `POST /api/v1/demo/seed`), creating 10 `[DEMO]` relatives across 3 generations, reminders, a typed note, two approved memories, and one pending proposal.

> **Note:** On the auth screen, the `"Try a sample family, no signup"` button only appears in `AUTH_MODE=supabase` when Supabase reports `external.anonymous_users === true`.

## Local Supabase + Mailpit Mode (Optional)

If you want to test real PostgreSQL 17, RLS policies, ES256 JWKS auth, and password recovery emails without touching hosted Supabase:

1. Start Docker Desktop.
2. Start local Supabase: `npx supabase start`
3. Copy `.env.local.example` to `.env.local` (gitignored) or run `python scripts/setup_local_env.py` to populate local keys from `supabase status`.
4. All outbound auth emails are captured locally in Mailpit at `http://127.0.0.1:54324`.
5. Detailed historic notes are preserved in [docs/archive/LOCAL_SUPABASE_DEV.md](archive/LOCAL_SUPABASE_DEV.md).

## Running Tests

### Backend (SQLite + unit + kinship + security)

```bash
cd backend
pytest -v
```

### Backend PostgreSQL tests (matches CI)

Set `TEST_POSTGRES_URL` to a disposable local PostgreSQL database (never point at staging/production):

```bash
export TEST_POSTGRES_URL="$DISPOSABLE_POSTGRES_URL"
cd backend
pytest -v tests/test_postgres.py
```

### Frontend typecheck, unit tests & build

```bash
cd frontend
npm run typecheck
npm test
npm run build
```

### End-to-End tests (Playwright)

- **Local SQLite E2E:** `python tests/e2e/test_aangan_e2e.py`
- **Production-mode E2E (PostgreSQL + mock Supabase Auth + mock Sarvam + Vercel headers):**
  ```bash
  cd frontend && npm run build && cd ..
  TEST_POSTGRES_URL="$DISPOSABLE_POSTGRES_URL" python tests/e2e/test_production_mode.py
  ```

## Environment Variables Reference

See [.env.example](../.env.example) for placeholders. Key groups:

| Group | Variables | Exposure |
| :--- | :--- | :--- |
| App | `APP_ENV`, `CORS_ORIGINS`, `PUBLIC_APP_URL` | Backend |
| Database | `DATABASE_URL` | Backend secret |
| Auth | `AUTH_MODE`, `LOCAL_JWT_SECRET`, `LOCAL_JWT_EXPIRE_HOURS`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_JWT_SECRET` | Backend (never put `service_role` in frontend) |
| Sarvam AI | `SARVAM_API_KEY`, `SARVAM_BASE_URL`, `SARVAM_STT_MODEL`, `SARVAM_LLM_MODEL`, `SARVAM_TTS_MODEL`, `SARVAM_TTS_SPEAKER`, `SARVAM_TTS_SPEAKERS_JSON`, `SARVAM_TRANSLATE_MODEL`, `SARVAM_TIMEOUT_SECONDS` | Backend secret |
| Frontend | `VITE_API_BASE_URL`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_PUBLISHABLE_KEY` | Public client bundle (safe values only) |

## Troubleshooting (Windows / WSL)

- **PowerShell quote escaping with inline Python:** Prefer running `.py` files instead of complex multi-line `python -c "..."` commands.
- **SQLite file locking:** Stop running `uvicorn` processes before deleting `backend/data/aangan.db`.
- **`APP_ENV=production` rejects `AUTH_MODE=local`:** This is an intentional startup invariant in `backend/app/config.py`. Use `APP_ENV=development` for local auth.
- **PostgreSQL `psycopg` errors:** Install `pip install -e ".[dev,postgres]"` (included by default in current `backend/pyproject.toml`).
- **Missing Rust toolchain:** Not required. FastAPI (`backend/`) is the sole backend (see `openspec/adr/0001-backend-fastapi-contingency.md`).
