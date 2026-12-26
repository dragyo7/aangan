# Aangan — Architecture

This document describes the actual deployed architecture verified at commit `3e4ee93`.

## High-Level Architecture

Aangan is a **modular monolith**: a React/Vite TypeScript SPA served alongside a single FastAPI backend via Vercel Services, backed by Supabase (Auth + PostgreSQL) and Sarvam AI behind a provider-independent backend adapter.

```mermaid
flowchart TB
    subgraph Client["User & Elder Browsers"]
        U["Family User SPA<br/>(React 19 + Vite + Tailwind v4)"]
        E["Elder Link View<br/>(/elder/:token — no login)"]
    end

    subgraph Vercel["Vercel Services (dragyo7-aangan.vercel.app)"]
        FE["Frontend Static Service<br/>(frontend/dist, CSP + headers)"]
        BE["Backend FastAPI Service<br/>(backend/app/main.py)"]
        KE["Kinship Engine<br/>(deterministic, zero-LLM)"]
        SF["Safety Filter<br/>(credentials & injection checks)"]
        TC["Scoped TTS Cache<br/>(in-memory single-flight)"]
        BE --> KE
        BE --> SF
        BE --> TC
    end

    subgraph Supabase["Supabase (aangan-staging, ap-south-1)"]
        SA["Supabase Auth<br/>(GoTrue, ES256 JWKS)"]
        PG["PostgreSQL 17<br/>(10 RLS-enabled tables +<br/>11 same-owner FKs)"]
    end

    subgraph External["External AI Provider (Backend Only)"]
        SV["Sarvam AI API<br/>saaras:v4 · sarvam-105b<br/>bulbul:v4-flash · sarvam-translate:v1"]
    end

    U -- "HTTPS + Bearer JWT" --> FE
    U -- "/api/v1/* (JWT)" --> BE
    U -- "Sign in / refresh token" --> SA
    E -- "GET/POST /api/v1/elder-links/public/:token" --> BE
    BE -- "JWKS verify (cached ES256/RS256)" --> SA
    BE -- "SQLAlchemy + psycopg" --> PG
    BE -- "HTTPS + API key (never in frontend)" --> SV
```

### Trust Boundaries

1. **Browser → Backend:** `owner_id` is never trusted from client payloads. All authenticated routes derive `user_id` strictly from validated server-side tokens (`backend/app/auth.py`).
2. **Backend → Database:**
   - **Canonical schema:** `supabase/migrations/` enforces Row Level Security (`TO authenticated`, `(select auth.uid()) = owner_id`) across all 10 tables, revokes all privileges from `anon`, and adds 11 composite foreign keys (`(id, owner_id)`) in `20261225000003_same_owner_fks.sql` so rows cannot reference another family's relatives, notes, or elder links even via direct SQL.
   - **Runtime caveat:** If `DATABASE_URL` connects using a database owner/superuser role, SQL queries from the backend bypass RLS. Application-level `owner_id` filtering in every router is therefore a critical defense-in-depth layer alongside RLS.
3. **Backend → Sarvam AI:** `SARVAM_API_KEY` exists solely on the backend. Sentences matching credential/ID patterns are redacted before leaving the backend (`redact_sensitive_sentences` in `backend/app/ai/safety.py`).
4. **Elder Links → Backend:** Public elder routes do **not** grant `anon` table access. The backend hashes the 256-bit opaque URL token (`SHA-256`) and returns only `relative_first_name`, `sender_display_name`, `display_message`, `language_code`, `expires_at`, and `sarvam_tts_available`. Raw tokens are redacted from request error logs via `loggable_path()` in `backend/app/main.py`.

## Memory Proposal Approval & Provenance Flow

```mermaid
sequenceDiagram
    participant U as Family User
    participant API as FastAPI (/notes & /memories)
    participant SF as Safety Filter (safety.py)
    participant AI as Sarvam 105B / Fallback
    participant DB as PostgreSQL / SQLite

    U->>API: POST /api/v1/notes (content, relative_id, auto_propose_memories=true)
    API->>DB: Save ConversationNote + TimelineEvent (owner-scoped)
    API->>SF: redact_sensitive_sentences(note.content)
    SF-->>API: Sanitized text (or empty string if sensitive)
    API->>AI: extract_memories(sanitized text)
    AI-->>API: Candidate JSON proposals (or extractive fallback)
    API->>SF: filter_memory_proposals(candidates)
    SF-->>API: Safe proposals only (drops credentials & injections)
    API->>DB: Insert Memory rows (status="pending", source_note_id=note.id)
    API-->>U: Note + pending proposals with source provenance
    U->>API: PATCH /api/v1/memories/:id (edit / approve / reject)
    API->>DB: Update status & reviewed_at (owner-scoped)
    Note over U,DB: Only "approved" memories feed future Prep Cards.<br/>Deleting a note cascades to its memories and timeline events.
```

## Elder-Link Access & Revocation Flow

```mermaid
sequenceDiagram
    participant U as Family User
    participant API as FastAPI (/elder-links)
    participant DB as PostgreSQL / SQLite
    participant TC as Scoped TTS Cache
    participant E as Elder Mobile Browser

    U->>API: POST /api/v1/elder-links (relative_id, display_message, language_code, expires_in_hours)
    API->>DB: Store SHA-256(token) only (raw token never persisted)
    API-->>U: Return share_url (/elder/:raw_token) once
    U->>E: Share via WhatsApp / SMS (outside app)
    E->>API: GET /api/v1/elder-links/public/:token (rate-limited by IP)
    API->>DB: Verify hash, revoked_at IS NULL, expires_at > now()
    API-->>E: Minimal payload (first name, sender name, message, language)
    E->>API: POST /api/v1/elder-links/public/:token/tts (optional)
    API->>TC: Single-flight cache lookup (scope = elder_link:id)
    TC-->>API: Audio base64 (or browser speech fallback)
    E->>API: POST /api/v1/elder-links/public/:token/reply (capped at 25 replies/link)
    API->>DB: Store ElderResponse + clipped TimelineEvent summary
    U->>API: POST /api/v1/elder-links/:id/revoke
    API->>DB: Set revoked_at = now()
    API->>TC: evict_scope(elder_link:id)
    E->>API: Subsequent GET /public/:token
    API-->>E: HTTP 410 Gone
```

## Deployment & Migration Flow

```mermaid
flowchart LR
    Commit["Git Push / PR to main"] --> CI["GitHub Actions CI<br/>(ci.yml)"]
    subgraph Jobs["3 Parallel CI Jobs"]
        J1["backend<br/>PostgreSQL 17 + pytest"]
        J2["frontend<br/>typecheck + vitest + vite build"]
        J3["e2e<br/>PostgreSQL 17 + Playwright prod mode"]
    end
    CI --> J1
    CI --> J2
    CI --> J3
    Commit --> Vercel["Vercel Services Build<br/>(frontend static + FastAPI Python)"]
    Vercel --> Prod["https://dragyo7-aangan.vercel.app"]
    Mig["SQL Migrations<br/>(supabase/migrations/*.sql)"] --> Supa["Supabase Postgres 17<br/>(aangan-staging, ap-south-1)"]
    Prod -. "DATABASE_URL + JWKS" .-> Supa
```

## Backend Module Map (`backend/app/`)

| Module | Responsibility |
| :--- | :--- |
| `main.py` | FastAPI app factory, CORS, security headers, safe exception handlers, token-redacted logging |
| `config.py` | Pydantic settings; blocks `AUTH_MODE=local` when `APP_ENV=production` |
| `auth.py` | Supabase JWKS (`ES256`/`RS256`) + HS256 fallback + local scrypt/HS256 auth |
| `database.py` | SQLAlchemy engine factory (SQLite foreign keys enabled; Postgres `psycopg`) |
| `security.py` | In-memory sliding-window rate limiter & IP helper |
| `kinship/` | Standalone deterministic Indian kinship graph engine (zero LLM calls) |
| `ai/` | Provider interface (`base.py`), `sarvam.py`, `fallback.py`, `safety.py`, `audio.py`, `tts_cache.py`, `client.py` |
| `services/` | Reminder cadence math (`reminders.py`) and timeline builder (`timeline.py`) |
| `routers/` | `auth`, `dashboard`, `relatives`, `relationships`, `reminders`, `notes`, `memories`, `voice`, `elder`, `demo` |

## Frontend Module Map (`frontend/src/`)

| Area | Responsibility |
| :--- | :--- |
| `pages/` | `AuthPage`, `OnboardingPage`, `DashboardPage`, `RelativesPage`, `FamilyTreePage`, `RelativeProfilePage`, `RemindersPage`, `SettingsPage`, `ElderViewPage`, `PrivacyPage`, `TermsPage` |
| `lib/auth.tsx` | Auth context, single-flight token refresh (`navigator.locks`), safe network error handling, demo gate check |
| `lib/api.ts` | Fetch wrapper with automatic 401 refresh retry and `aangan:session-expired` event |
| `lib/drafts.ts` | Session draft persistence so unsaved notes survive token expiration |
| `lib/elderText.ts` | Localized elder page copy (English, Hindi, Marathi) |
| `lib/share.ts` | WhatsApp share links and Google Calendar reminder URL builders |
| `components/` | Shared calm UI primitives (`ui/`), layout shell, dialogs |

## Known Architectural Constraints

- **In-memory rate limits & TTS cache:** `SlidingWindowRateLimiter` (`backend/app/security.py`) and `ScopedTtsCache` (`backend/app/ai/tts_cache.py`) live in process memory. Across multiple serverless instances, limits and cache hits are per-instance rather than globally shared.
- **Cross-region DB latency (reported):** Prior archived checks noted Vercel Python functions executing in `iad1` while Supabase `aangan-staging` sits in `ap-south-1` (Mumbai). Region co-location has not yet been benchmarked before/after in this pass.
- **No background worker / queue:** Reminder scheduling is pull-based inside the app (supplemented by Google Calendar links). No cron job currently purges expired anonymous sessions or sends outbound alerts.
- **Duplicate Vercel project:** Both `dragyo7-aangan` and `aangan` projects exist on Vercel; `https://dragyo7-aangan.vercel.app` is the canonical production deployment (verified `/health` reports `auth_mode: supabase`, `sarvam_configured: true`).
