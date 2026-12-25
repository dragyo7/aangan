# AGENTS.md — Aangan Engineering Instructions

## Product
**Aangan — The little things that keep us close.**
Private, AI-assisted family relationship companion built as a modular monolith.

## Architecture & Invariants
- **Single Backend:** FastAPI (`backend/`) — Rust/Axum was evaluated first, but MSVC/MinGW linkers are unavailable on this Windows host. See `openspec/adr/0001-backend-fastapi-contingency.md`. Do NOT introduce a second backend.
- **Database:** Canonical PostgreSQL schema with strict Row Level Security in `supabase/migrations/`. Runtime connects via `DATABASE_URL` (Supabase PostgreSQL in production; SQLite with `PRAGMA foreign_keys=ON` for zero-dependency local dev & automated tests).
- **Kinship Engine:** `backend/app/kinship/` is a standalone, deterministic, zero-LLM module. Never ask an LLM to infer family relationships.
- **AI Adapters:** `backend/app/ai/` provides provider-independent interfaces. Primary provider is Sarvam AI (`saaras:v4`, `sarvam-105b`, `bulbul:v4-flash`, `sarvam-translate:v1`) called strictly from the backend. All AI failures degrade gracefully to text-only / transparent extractive fallback.
- **Truth & Consent Rules:**
  - Never invent relationships or personal memories.
  - AI memory proposals MUST link to a source note and require explicit user approval before becoming profile memories.
  - Voice recording requires explicit consent and is capped at 30 seconds in the MVP.
  - Elder links are scoped, expiring, revocable, token-hashed, and never expose private notes or other relatives.
  - Never trust client-supplied `owner_id`. Always derive user identity from validated server-side auth tokens.
  - Never expose service-role keys or API keys in frontend code or Git.

## Verification Commands
- Backend tests: `cd backend && pytest -v`
- Frontend typecheck & build: `cd frontend && npm run typecheck && npm run build`
- Frontend tests: `cd frontend && npm test`
- E2E tests (Playwright): `python tests/e2e/test_aangan_e2e.py`
