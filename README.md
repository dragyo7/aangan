<div align="center">

# Aangan

**The little things that keep us close.**

A private, AI-assisted family relationship companion that helps you remember what matters between calls—without replacing the call.

[![CI](https://github.com/dragyo7/aangan/actions/workflows/ci.yml/badge.svg)](https://github.com/dragyo7/aangan/actions/workflows/ci.yml)
[![Live App](https://img.shields.io/badge/Live_App-dragyo7--aangan.vercel.app-2d6a4f)](https://dragyo7-aangan.vercel.app)
[![Backend](https://img.shields.io/badge/Backend-FastAPI_%7C_Python_3.12-009688)](docs/ARCHITECTURE.md)
[![Frontend](https://img.shields.io/badge/Frontend-React_19_%7C_Vite-61dafb)](docs/ARCHITECTURE.md)
[![Database](https://img.shields.io/badge/Database-Supabase_PostgreSQL_RLS-3ecf8e)](docs/SECURITY_AND_PRIVACY.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

[**Watch the 2-minute demo**](https://dragyo7-aangan.vercel.app/demo.mp4) · [Live App](https://dragyo7-aangan.vercel.app) · [Demo & Judging Guide](docs/DEMO_AND_JUDGING.md) · [Architecture](docs/ARCHITECTURE.md) · [Local Quickstart](docs/LOCAL_DEVELOPMENT.md) · [Security & Privacy](docs/SECURITY_AND_PRIVACY.md) · [Privacy Policy](https://dragyo7-aangan.vercel.app/privacy) · [Terms](https://dragyo7-aangan.vercel.app/terms)

</div>

---

[![Demo video: a grandmother opens a Hindi greeting on her phone and Bulbul reads it aloud](docs/assets/demo-poster.jpg)](https://dragyo7-aangan.vercel.app/demo.mp4)
*Click to watch the 2-minute demo. It uses a sample family and synthetic voices with real Sarvam API responses, recorded on a local build.*

![Aangan dashboard showing reminders and upcoming family dates using synthetic Sharma sample data](docs/assets/dashboard-desktop.png)
*Calm home dashboard loaded with synthetic `[DEMO]` Sharma family data across three generations.*

---

## Why Aangan?

Most adults living away from parents and grandparents do not drift apart because they stop caring. Life gets loud—small updates from the last call fade, birthdays sneak up, and dialing home feels harder when you cannot remember what you promised to ask about.

Chat apps bury updates under forwards. Social feeds turn family into an audience. CRMs feel cold. **Aangan** is a quiet, private courtyard designed around one outcome: **making the next real phone call warmer.**

## How It Works

```mermaid
flowchart LR
    A["1. Remind<br/>Gentle cadence &<br/>upcoming dates"] --> B["2. Prepare<br/>Approved memories<br/>& call starters"]
    B --> C["3. Call Outside App<br/>Normal phone or<br/>WhatsApp call"]
    C --> D["4. Capture Note<br/>Typed or <=30s<br/>consented voice"]
    D --> E["5. Review Proposal<br/>Draft linked to<br/>its source note"]
    E --> F{"6. Approve or Reject"}
    F -- "Approve / edit" --> B
    F -- "Reject" --> G["Discarded"]
```

## Sarvam Products Used

| Sarvam product | Model | What it does in Aangan |
| :--- | :--- | :--- |
| **Speech to Text** | `saaras:v4` | Turns a short voice note, or an elder's spoken reply, into text |
| **Chat Completion** | `sarvam-105b` | Suggests memories from your note and conversation starters from approved facts |
| **Text Translation** | `sarvam-translate:v1` | Translates your greeting into the elder's language |
| **Text to Speech** | `bulbul:v4-flash` | Reads the greeting aloud on the elder's phone |

All calls go through one backend adapter, [`backend/app/ai/sarvam.py`](backend/app/ai/sarvam.py). Family relationships never use AI.

## Key Features

- **Deterministic Family Context:** Map parents, grandparents, aunts, uncles, and cousins in an interactive tree. Kinship labels (*Dada*, *Dadi*, *Nana*, *Nani*, *Chacha*, *Mama*) are computed by a pure, zero-LLM graph engine (`backend/app/kinship/`) with cycle prevention.
- **Conversation Preparation Cards:** Before you dial, see approved memories, upcoming birthdays, recent notes, and optional `sarvam-105b` conversation starters grounded only in approved facts.
- **Human-in-the-Loop Notes & Memory Proposals:** Jot a typed note or record a consented voice clip (capped at 30 seconds, transcribed via `saaras:v4` when configured). AI drafts memory proposals linked to their exact source note—nothing saves until you edit and approve it.
- **Elder-Friendly Scoped Links:** Send a single expiring, revocable greeting link over WhatsApp. Elders open it directly in a mobile browser—no app download or password—with UI copy localized across **10 Indian languages** (English, Hindi, Marathi, Gujarati, Bengali, Tamil, Telugu, Kannada, Malayalam, Punjabi), optional voice playback (`bulbul:v4-flash`), and one-tap replies.
- **Privacy & Ownership Controls:** Strict tenant isolation (PostgreSQL RLS on 10/10 tables + 11 composite same-owner foreign keys), pre-send credential redaction, JSON data export, permanent account deletion, and zero ads or guilt streaks.

> **Language support note:** Elder-page UI copy is localized in **10 Indian languages** (`en`, `hi`, `mr`, `gu`, `bn`, `ta`, `te`, `kn`, `ml`, `pa`; Odia falls back gracefully to English). In `backend/app/ai/sarvam.py`, `hi-IN`, `en-IN`, and `mr-IN` (`ishita_mr_conversational`) TTS voices passed live API verification (with human phone-speaker listening QA still pending). Other Indian languages fall back to the default Hindi speaker until native voices are verified. See [docs/AI_AND_SARVAM.md](docs/AI_AND_SARVAM.md).

## Product Tour

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/assets/family-tree-desktop.png" alt="Interactive multi-generation family tree built with React Flow using synthetic Sharma family data" />
      <p><sub><strong>Deterministic Family Tree</strong> — 3 generations of synthetic data with parent/spouse edges and zero AI relationship guessing.</sub></p>
    </td>
    <td width="50%" valign="top">
      <img src="docs/assets/relative-prep-desktop.png" alt="Relative profile and conversation preparation card for Dadi ji showing approved memories and call starters" />
      <p><sub><strong>Conversation Prep Card</strong> — Approved memories, dates, and starters before calling Dadi ji.</sub></p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/assets/memory-proposal-desktop.png" alt="Note capture and pending memory proposal showing source attribution with edit, approve, and reject buttons" />
      <p><sub><strong>Source-Backed Memory Proposal</strong> — Pending draft linked to its source note, waiting for explicit approval.</sub></p>
    </td>
    <td width="50%" valign="top" align="center">
      <img src="docs/assets/elder-view-mobile.png" width="240" alt="Mobile view of a scoped Hindi elder greeting link requiring no login" />
      <p><sub><strong>Elder View (Mobile, No Login)</strong> — Scoped, expiring Hindi greeting with large calm reply buttons.</sub></p>
    </td>
  </tr>
</table>

*All screenshots show synthetic `[DEMO]` data captured locally from the built app via Playwright.*

## Architecture

```mermaid
flowchart TB
    U["Family User SPA<br/>(React 19 + Vite + Tailwind v4)"] -- "HTTPS + JWT" --> BE["FastAPI Backend<br/>(Vercel Services)"]
    E["Elder Browser<br/>(/elder/:token, no login)"] -- "Scoped Public API" --> BE
    U -- "Sign in / refresh" --> SA["Supabase Auth<br/>(ES256 JWKS)"]
    BE -- "JWKS verify" --> SA
    BE -- "SQLAlchemy + psycopg" --> PG["Supabase PostgreSQL 17<br/>(10 RLS tables + 11 same-owner FKs)"]
    BE -- "Backend only" --> SV["Sarvam AI<br/>(saaras:v4 · sarvam-105b · bulbul:v4-flash · translate)"]
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for sequence diagrams (memory provenance, elder-link revocation, CI/deployment) and trust boundaries.

## Tech Stack

- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS v4, TanStack Query, React Router, `@xyflow/react`, Radix UI
- **Backend:** FastAPI (Python 3.12), SQLAlchemy 2, Pydantic v2, PyJWT (`ES256` JWKS), `psycopg`
- **Database & Auth:** Supabase PostgreSQL 17 (strict RLS + composite owner FKs) & Supabase Auth; SQLite for zero-dependency local dev
- **AI (Backend Adapter):** Sarvam AI (`saaras:v4`, `sarvam-105b`, `bulbul:v4-flash`, `sarvam-translate:v1`) with deterministic offline fallbacks
- **Hosting & CI:** Vercel Services + GitHub Actions (backend on Postgres 17, frontend, production-mode Playwright E2E)

## Quickstart (Local, Zero External Keys)

```bash
git clone https://github.com/dragyo7/aangan.git
cd aangan
cp .env.example .env

# Terminal 1 — Backend (SQLite + local auth + offline AI fallback)
cd backend
python -m pip install -e ".[dev]"
python -m uvicorn app.main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend
npm ci
npm run dev
```

Open `http://localhost:5173`, register a synthetic local account, and click **Load [DEMO] sample family** to explore 10 `[DEMO]` relatives across 3 generations. See [docs/LOCAL_DEVELOPMENT.md](docs/LOCAL_DEVELOPMENT.md) for environment variable details, Windows PowerShell notes, and optional local Supabase + Mailpit testing.

## Tests

```bash
# Backend unit, kinship & security tests
cd backend && pytest -v

# Frontend typecheck, unit tests & production build
cd frontend && npm run typecheck && npm test && npm run build

# Local Playwright E2E
python tests/e2e/test_aangan_e2e.py
```

PostgreSQL integration tests (`backend/tests/test_postgres.py`) and production-mode browser E2E (`tests/e2e/test_production_mode.py`) run automatically in [GitHub Actions CI](.github/workflows/ci.yml) on every push and PR.

## Demo & Judge Access

- **Demo video:** https://dragyo7-aangan.vercel.app/demo.mp4
- **Live URL:** https://dragyo7-aangan.vercel.app *(health verified at `/health`)*
- **No-signup demo:** The `"Try a sample family, no signup"` button on the sign-in page appears whenever anonymous sign-ins are enabled in Supabase. Demo sessions have tighter Sarvam and seeding limits.
- **Fastest evaluation path:** Run the zero-dependency local quickstart above, or see [docs/DEMO_AND_JUDGING.md](docs/DEMO_AND_JUDGING.md) for the 60-second judging flow.

## Security & Privacy Highlights

- `SARVAM_API_KEY` and database credentials live strictly on the backend; no credentials are exposed in frontend bundles.
- `owner_id` is always derived from validated server-side tokens—never trusted from client payloads.
- Voice clips are consent-gated, capped at 30 seconds, and **not persisted** in object storage.
- Detected sensitive patterns (OTPs, PINs, Aadhaar/PAN/IFSC, UPI VPAs, keys) are redacted before leaving the backend.
- Full controls, headers, and known open items (including Supabase's `auth_leaked_password_protection` warning and in-memory rate limits): [docs/SECURITY_AND_PRIVACY.md](docs/SECURITY_AND_PRIVACY.md) · Vulnerability reporting: [SECURITY.md](SECURITY.md).

## Limitations & Roadmap

- **Android Studio `Pixel_8` emulator tested**, but **not yet tested on physical Android hardware** (TalkBack, WhatsApp in-app browser, real phone speaker & live Marathi audio perception).
- **Custom SMTP not yet configured** on `aangan-staging`, so external email signups hit Supabase's built-in mailer limit.
- **In-memory rate limiting & TTS cache** are per serverless instance (Redis/edge limits planned for Beta).
- **Single active Supabase project** (`aangan-staging`); separate production project planned before real family onboarding.
- Full gates (Pilot → Beta → GA): [docs/ROADMAP.md](docs/ROADMAP.md).

## Documentation

| Doc | Contents |
| :--- | :--- |
| [Product Overview](docs/PRODUCT_OVERVIEW.md) | Problem, core loop, scope & explicit non-goals |
| [Architecture](docs/ARCHITECTURE.md) | System diagram, sequence flows, trust boundaries & constraints |
| [Local Development](docs/LOCAL_DEVELOPMENT.md) | Setup, `.env.example` reference, tests & troubleshooting |
| [Security & Privacy](docs/SECURITY_AND_PRIVACY.md) | RLS, auth, elder links, AI redaction & known risks |
| [AI & Sarvam](docs/AI_AND_SARVAM.md) | Model contracts, language status, safety & caching |
| [Demo & Judging](docs/DEMO_AND_JUDGING.md) | 60-second judging flow & sample family |
| [Release & Operations](docs/RELEASE_AND_OPERATIONS.md) | CI, Vercel, Supabase migrations, rollback & recommendations |
| [Roadmap](docs/ROADMAP.md) | Pilot, Beta & GA gates |
| [Contributing](CONTRIBUTING.md) | Engineering invariants & PR checklist |
| [Archive](docs/archive/README.md) | 62 historical audits, sprint notes & superseded checklists |

## License

Released under the [MIT License](LICENSE). Copyright (c) 2026 Abhyudaya Aware.

---

<div align="center"><sub>Built with care for families staying close across distance.</sub></div>
