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
5. **Memory proposals** extracted into strict JSON via Sarvam **Sarvam 105B** (linked to the source note).
6. **Human approval** — edit, approve, or reject every proposal before it enters the relative's profile.
7. **Continuous warmth** — approved memories enrich future preparation cards and the chronological timeline with inspectable source references.

---

## Architecture

Modular monolith — zero premature microservices.

```text
Call-Family-More/
├── backend/                     # FastAPI modular monolith (Python 3.12, SQLAlchemy 2.0, Pydantic v2)
│   ├── app/
│   │   ├── main.py              # App wiring, CORS, security headers, /health, OpenAPI (/docs)
│   │   ├── config.py            # Environment-driven Settings with production safety checks
│   │   ├── database.py          # PostgreSQL (Supabase) or SQLite (PRAGMA foreign_keys=ON)
│   │   ├── models.py            # Normalized relational schema with cascade deletes
│   │   ├── schemas.py           # Strict Pydantic v2 API contracts
│   │   ├── auth.py              # Supabase JWT validation + local dev scrypt/JWT adapter
│   │   ├── kinship/             # Standalone deterministic kinship / Indian Rishta engine (0 LLM)
│   │   ├── ai/                  # Provider-independent AIProvider + SarvamAIProvider + Fallback
│   │   ├── services/            # Deterministic reminders & timeline aggregation
│   │   └── routers/             # auth, dashboard, relatives, relationships, reminders, notes,
│   │                            # memories, voice, elder, demo
│   └── tests/                   # 33+ kinship paths, API lifecycle, owner isolation, Sarvam mocks
├── frontend/                    # React 19 + TypeScript + Vite + Tailwind CSS v4 + Radix UI
│   │                            # + React Flow family tree + TanStack Query + PWA shell
│   └── src/
│       ├── pages/               # Auth, Onboarding, Dashboard, Relatives, Profile/Prep Card,
│       │                        # Family Tree, Reminders, Settings/Privacy, Public Elder View
│       ├── components/          # Layout, VoiceRecorder, MemoryProposalList, RelativeFormDialog, PrivacyCard
│       └── lib/                 # Typed API client, AuthContext, formatters
├── supabase/
│   ├── config.toml
│   └── migrations/
│       └── 20261225000001_initial_schema.sql   # Full Postgres schema + RLS policies
├── openspec/                    # Living requirements spec & ADR 0001 (FastAPI contingency)
├── tests/e2e/                   # Playwright end-to-end verification + screenshots
└── .github/workflows/ci.yml     # Backend pytest + frontend typecheck, unit tests, prod build
```

> **Backend Stack Note (ADR 0001):** Rust/Axum was evaluated first. On this Windows machine, `rustc`/`cargo` are installed without an MSVC (`link.exe`) or MinGW (`gcc`) linker. Following the documented contingency, **FastAPI** serves as the single backend modular monolith.

---

## Sarvam AI Integration

All AI calls live strictly on the backend behind the provider-independent `AIProvider` interface (`backend/app/ai/sarvam.py`), using endpoints verified against `docs.sarvam.ai`:

| Capability | Endpoint | Model | Fallback when unconfigured/unavailable |
| :--- | :--- | :--- | :--- |
| Voice STT (≤30s) | `POST /speech-to-text` | `saaras:v4` | Typed note input remains fully available |
| Memory Extraction | `POST /v2/chat/completions` | `sarvam-105b` (strict `json_schema`) | Grounded extractive drafts labeled clearly as offline fallback |
| Conversation Starters | `POST /v2/chat/completions` | `sarvam-105b` (strict `json_schema`) | Deterministic prompts built strictly from approved facts & dates |
| Elder Voice Playback (TTS) | `POST /text-to-speech` | `bulbul:v4-flash` (persona speaker ID) | Browser Web Speech API (`speechSynthesis`) |
| Translation | `POST /translate` | `sarvam-translate:v1` | Graceful unavailability message |

Never set `SARVAM_API_KEY` or `SUPABASE_SERVICE_ROLE_KEY` in frontend code or Git.

---

## Local Quickstart

### 1. Environment
Copy `.env.example` to `.env` and fill in values if connecting live Supabase or Sarvam AI (defaults work locally with zero external keys):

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

### 4. Apply Supabase Migration (Production)
Run `supabase/migrations/20261225000001_initial_schema.sql` against your Supabase PostgreSQL project via the Supabase SQL Editor or CLI:
```bash
supabase link --project-ref <your-project-ref>
supabase db push
```
Then set `AUTH_MODE=supabase`, `DATABASE_URL=postgresql+psycopg://...`, `SUPABASE_URL`, and `SUPABASE_ANON_KEY` on the backend host. Note: `AUTH_MODE=local` is automatically rejected when `APP_ENV=production`.

---

## Running Tests

```bash
# Backend unit, kinship (33+ paths), API lifecycle & Sarvam contract tests
cd backend && python -m pytest -v

# Frontend typecheck, unit tests & production build
cd frontend && npm run typecheck && npm test && npm run build

# End-to-end Playwright verification (with backend & frontend running)
python tests/e2e/test_aangan_e2e.py
```

---

## Privacy & Safety Design

- **Private by default:** Every Supabase table has Row Level Security enabled using `TO authenticated` and `(select auth.uid()) = owner_id`. `anon` has no grants on private tables.
- **Server-derived ownership:** Client-supplied `owner_id` values are never trusted.
- **Consent & memory approval:** Voice notes enforce explicit consent and a 30-second cap. Proposed memories require explicit user approval before entering profiles or preparation cards.
- **Scoped elder links:** Public elder URLs use SHA-256 hashed opaque tokens, expire automatically, can be revoked anytime, and return only the greeting message, sender name, and elder's first name.
- **Full cascade deletion:** Deleting a relative permanently removes all edges, notes, memories, reminders, dates, timeline entries, elder links, and replies.

---

## 2-Minute Hackathon Demo Script

1. **Welcome & Onboarding (15s):** Create a private family space and click **Load `[DEMO]` sample family** to populate 10 relatives across 3 generations (clearly labeled `[DEMO]`).
2. **Deterministic Family Tree & Rishta Explorer (25s):** Open **Tree** to show the interactive React Flow graph and calculate exact paternal vs. maternal Indian kinship terms (`Dadi ji`, `Nana ji`, `Chacha / Tau ji`, `Mama ji`, `Chachera Bhai`).
3. **Calm Dashboard & Preparation Card (25s):** Return to **Home** to view due reminders (no guilt streaks!), open **Kamla Sharma (Dadi ji)**, and highlight the clear separation between **Approved Memories** and **Conversation Starters**.
4. **Core Loop — Note → Proposal → Approval → Timeline (30s):** Type a post-call note (or toggle consent for ≤30s voice note), watch proposals appear, edit/approve one, and expand **Inspect source note** in the timeline.
5. **Elder-Friendly Link & Revocation (25s):** Generate a scoped **Elder link**, open it in mobile view showing huge high-contrast text, voice playback, and one-tap **Please call me** reply, then return to **Settings** and revoke it—proving the link immediately locks.
