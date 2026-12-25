# Aangan — *The little things that keep us close.*

A private, AI-assisted family relationship companion designed like a warm digital home.

Aangan helps you remember important details, prepare for meaningful phone calls, jot down short post-call typed or voice notes, review and explicitly approve proposed memories, and share warm, expiring, revocable greeting links built specifically for elders.

It is **not** a social network, a call-log app, a streak-driven habit tracker, or an AI chatbot pretending to be family.

---

## Core Product Loop

1. **Gentle reminder** to reconnect with a relative (deterministic due dates — no always-on worker required).
2. **Preparation card** showing verified relationship paths, approved memories, important dates, recent notes, and clearly labeled conversation starters.
3. **Call outside the app** at your own pace.
4. **Post-call note** (typed or explicit-consent voice note capped at 30s, transcribed via Sarvam **Saaras v4**).
5. **Memory proposals** extracted into structured JSON via Sarvam **Sarvam 105B** (`json_object` + per-item Pydantic validation, linked to the source note).
6. **Human approval** — edit, approve, or reject every proposal (and edit/delete approved memories anytime).
7. **Continuous warmth** — approved memories enrich future preparation cards and the chronological timeline with inspectable source references.

---

## Architecture

Modular monolith — deployed atomically via **Vercel Services (Beta)** or independently via Docker / Render / Railway + Vercel.

```text
Call-Family-More/
├── backend/                     # FastAPI modular monolith (Python 3.12, SQLAlchemy 2.0, Pydantic v2)
│   ├── app/
│   │   ├── main.py              # App wiring, CORS, security headers, safe error logging, /health, /docs
│   │   ├── config.py            # Environment-driven Settings with production safety checks
│   │   ├── database.py          # Postgres (Supabase, NullPool on Vercel) or SQLite (PRAGMA foreign_keys=ON)
│   │   ├── models.py            # Portable Uuid(as_uuid=False) ORM schema with cascade deletes
│   │   ├── schemas.py           # Strict Pydantic v2 API contracts
│   │   ├── auth.py              # Supabase ES256/RS256 JWKS verifier + local dev scrypt/JWT w/ revocation
│   │   ├── security.py          # Sliding-window per-IP & per-user rate limiter
│   │   ├── kinship/             # Standalone deterministic kinship / Indian Rishta engine (0 LLM)
│   │   ├── ai/                  # Provider-independent AIProvider + SarvamAIProvider + Fallback
│   │   ├── services/            # Deterministic reminders & timeline aggregation
│   │   └── routers/             # auth (+ DELETE /me), dashboard, relatives, relationships (+ cycle BFS),
│   │                            # reminders, notes, memories, voice (rate-limited), elder, demo
│   └── tests/                   # Backend tests (kinship, security, JWKS, Sarvam mocks, deletion, Postgres)
├── frontend/                    # React 19 + TypeScript + Vite 6 + Tailwind CSS v4 + Radix UI
│   │                            # + React Flow family tree (lazy-split) + TanStack Query + PWA shell
│   └── src/
│       ├── pages/               # Auth, Onboarding, Dashboard, Relatives, Profile/Prep Card,
│       │                        # Family Tree, Reminders, Settings/Privacy, Public Elder View
│       ├── components/          # Layout (skip link), VoiceRecorder, MemoryProposalList,
│       │                        # RelativeFormDialog, PrivacyCard, ErrorBoundary
│       └── lib/                 # Typed API client, AuthContext (cache-purging), formatters
├── supabase/
│   ├── config.toml
│   └── migrations/
│       ├── 20261225000001_initial_schema.sql   # Full Postgres schema + strict RLS policies
│       ├── 20261225000002_add_fk_indexes.sql   # Foreign-key performance indexes
│       └── 20261225000003_same_owner_fks.sql   # Rows can only reference their own family's rows
├── openspec/                    # Living requirements spec & ADR 0001 (FastAPI contingency)
├── scripts/                     # Live external integration verification harness
├── tests/e2e/                   # Playwright end-to-end verification + screenshots
├── vercel.json                  # Unified Vercel Services deployment (frontend + backend)
├── render.yaml                  # Alternative Render backend Blueprint
├── docker-compose.yml           # Local containerized full-stack setup
└── .github/workflows/ci.yml     # Backend pytest + frontend typecheck, vitest, prod build
```

> **Backend Stack Note (ADR 0001):** Rust/Axum was evaluated first. On this Windows machine, `rustc`/`cargo` lack an MSVC (`link.exe`) or MinGW (`gcc`) linker. Following the documented contingency, **FastAPI** serves as the single backend modular monolith.

---

## Sarvam AI Integration

All AI calls live strictly on the backend behind the provider-independent `AIProvider` interface (`backend/app/ai/sarvam.py`), verified live against `api.sarvam.ai`:

| Capability | Endpoint | Model | Live Verified | Fallback when unconfigured/unavailable |
| :--- | :--- | :--- | :---: | :--- |
| Voice STT (≤30s) | `POST /speech-to-text` | `saaras:v4` | Yes (`598ms`) | Typed note input remains fully available |
| Memory Extraction | `POST /v2/chat/completions` | `sarvam-105b` (`json_object`) | Yes (`413–555ms`, EN/HI/Hinglish/MR) | Grounded extractive drafts w/ negation/uncertainty warnings |
| Conversation Starters | `POST /v2/chat/completions` | `sarvam-105b` (`json_object`) | Yes (`724ms`) | Deterministic prompts built strictly from approved facts & dates |
| Elder Voice Playback (TTS) | `POST /text-to-speech` | `bulbul:v4-flash` (`kavya_hi_conversational`) | Yes (`705–847ms`) | Browser Web Speech API (`speechSynthesis`) |
| Translation | `POST /translate` | `sarvam-translate:v1` | Yes (`843–937ms`) | Graceful unavailability message |

Never set `SARVAM_API_KEY` or `SUPABASE_SERVICE_ROLE_KEY` in frontend code or Git.

---

## Local Quickstart

### 1. Environment
Copy `.env.example` to `.env` (defaults work locally with zero external keys):

```bash
cp .env.example .env
```

### 2. Backend (FastAPI)
```bash
cd backend
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000
```
- Health check: `http://localhost:8000/health`
- Interactive OpenAPI docs: `http://localhost:8000/docs`

### 3. Frontend (React + Vite)
```bash
cd frontend
npm install
npm run dev
```
- App: `http://localhost:5173`

### 4. Production Deployment (Vercel Services + Supabase)
1. Apply all migrations in `supabase/migrations/` to your Supabase PostgreSQL project in order.
2. Set these **environment variables** in Vercel (or Render/Railway for split hosting — see [STAGING_DEPLOYMENT.md](STAGING_DEPLOYMENT.md)):
   - `AUTH_MODE=supabase` *(Note: `AUTH_MODE=local` is automatically rejected when `APP_ENV=production`.)*
   - `DATABASE_URL` → Supabase Session/Transaction Pooler URI (`postgresql+psycopg://...`, `prepare_threshold=None` and `NullPool` auto-enabled on Vercel)
   - `SUPABASE_URL`, `SUPABASE_ANON_KEY`
   - `SARVAM_API_KEY` *(backend only — never prefix with `VITE_`)*
   - `CORS_ORIGINS`, `PUBLIC_APP_URL`
3. Verify live deployment:
   ```bash
   python scripts/verify_live_integrations.py --api-url https://<your-app>.vercel.app
   ```

---

## Running Tests & Security Checks

```bash
# Backend unit, kinship (33+ paths), cycle detection, deletion, JWKS & Sarvam tests
cd backend && python -m pytest -v

# Frontend typecheck, unit tests, production build & dependency audit
cd frontend && npm run typecheck && npm test && npm run build && npm audit

# Postgres-only checks (disposable database: its public and auth schemas are reset!)
cd backend && TEST_POSTGRES_URL=postgresql://user:pass@localhost:5432/aangan_test python -m pytest tests/test_postgres.py

# End-to-end Playwright verification (with backend & frontend running)
python tests/e2e/test_aangan_e2e.py
```

---

## Privacy & Safety Design

- **Private by default:** All 10 Supabase tables enforce Row Level Security (`TO authenticated`, `(select auth.uid()) = owner_id`, `0` `anon` grants).
- **Server-derived ownership:** Client-supplied `owner_id` values are never trusted.
- **Consent & memory approval:** Voice notes require explicit consent and a server-checked 30-second cap. Proposed memories link to source notes, surface negation/uncertainty warnings, and require explicit approval.
- **Scoped elder links:** SHA-256 hashed opaque tokens, expiring, instantly revocable (`HTTP 410`), rate-limited, reply-capped (25), `Referrer-Policy: no-referrer`, `Cache-Control: no-store, private`.
- **Full data deletion:** Delete individual relatives (cascades all dependents), notes, important dates, approved memories, **or erase all account data** via **Settings → Delete my data** (`DELETE /api/v1/auth/me`).
- **Safe error logging:** Global exception handler logs only exception class + route (never raw messages or DSNs).

---

## Demo & Release Documentation

- **2-Minute Demo Script & Backup Plan:** [DEMO_GUIDE.md](DEMO_GUIDE.md)
- **Project Status & Release Verdict:** [PROJECT_STATUS.md](PROJECT_STATUS.md)
- **Live Deployment Summary:** [STAGING_DEPLOYMENT.md](STAGING_DEPLOYMENT.md)
- **Live Integration & Sarvam Report:** [VERIFIED_RELEASE_REPORT.md](VERIFIED_RELEASE_REPORT.md)
- **Security Audit:** [SECURITY_AUDIT.md](SECURITY_AUDIT.md)
- **Final Release Checklist:** [FINAL_RELEASE_CHECKLIST.md](FINAL_RELEASE_CHECKLIST.md)
