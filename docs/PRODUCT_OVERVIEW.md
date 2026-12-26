# Aangan — Product Overview

> **The little things that keep us close.**
> A private, AI-assisted family relationship companion built as a modular monolith.

---

## The Problem

Adults living away from parents, grandparents, and extended family rarely lose touch because they stop caring. They lose touch because daily life gets noisy—small details from the last phone call fade, birthdays creep up quietly, and picking up the phone starts to feel awkward when you cannot remember what you promised to ask about last time.

Existing tools rarely fit this use case:
- **Chat apps** bury meaningful updates inside forwards and group threads.
- **Generic calendars & task managers** feel transactional and strip away family context.
- **Social feeds** expose private family moments to algorithms and public audiences.
- **Enterprise CRMs** treat parents and grandparents like sales leads.

## Who Aangan Is For

- **Primary user:** Adults (often living in a different city or country) who want a calm, private place to keep up with parents, grandparents, and close relatives.
- **Secondary participant (no account required):** Elders / older relatives who receive a simple, large-text, one-tap greeting link opened directly in a mobile browser from WhatsApp.

## The Core Loop

Aangan is designed to help you make **better phone calls outside the app**, not replace them:

```mermaid
flowchart LR
    A["1. Remind<br/>Gentle cadence &<br/>upcoming dates"] --> B["2. Prepare<br/>Prep card with approved<br/>memories & starters"]
    B --> C["3. Call Outside App<br/>Normal phone / WhatsApp<br/>call — no in-app calling"]
    C --> D["4. Capture Note<br/>Typed or <=30s consented<br/>voice note"]
    D --> E["5. Review Proposal<br/>Draft memory linked to<br/>its source note"]
    E --> F{"6. Approve or Reject"}
    F -- "Approve (or edit)" --> B
    F -- "Reject" --> G["Discarded from<br/>profile context"]
```

## Product Principles

1. **Deterministic kinship, never AI guesswork:** Family relationships (e.g., *Dada*, *Dadi*, *Nana*, *Nani*, *Chacha*, *Mama*, *Maasi*) are computed by a pure, deterministic graph engine (`backend/app/kinship/`), never inferred by an LLM.
2. **Human-in-the-loop memory:** Every AI-extracted memory proposal links to its source note and waits in a pending queue until the user edits, approves, or rejects it.
3. **Calm & private by default:** No ads, no social feed, no guilt streaks, and no public family profiles.
4. **Elder-first simplicity:** Shared elder links require no app install, no password, and no login—exposing only the sender's display name, the elder's first name, and the single greeting message written for them.
5. **Graceful degradation:** If Sarvam AI is unconfigured, slow, or unavailable, typing, deterministic reminders, kinship derivation, and extractive fallback drafts continue working.

## Current Scope (Verified at `3e4ee93`)

- Account auth via Supabase Auth (`ES256` JWKS verification in production) or local HS256 auth (`APP_ENV=development` only).
- Interactive family tree (`@xyflow/react`) with deterministic Indian kinship derivation and cycle prevention.
- Reminders with flexible cadences (`once`, `daily`, `weekly`, `biweekly`, `monthly`, `quarterly`, `yearly`) and Google Calendar reminder links.
- Conversation preparation cards combining approved memories, upcoming important dates, recent notes, and optional `sarvam-105b` conversation starters.
- Post-call note capture (typed or consented <=30s voice recording transcribed via `saaras:v4` when configured).
- Source-attributed memory proposal queue (edit, approve, reject, delete).
- Multilingual elder links (English, Hindi, and Marathi UI copy on `/elder/:token`), optional greeting translation (`sarvam-translate:v1`), optional speech synthesis (`bulbul:v4-flash`), WhatsApp share links, one-tap replies, expiry, and instant revocation.
- JSON data export (`GET /api/v1/auth/export`), permanent account/data deletion (`DELETE /api/v1/auth/me`), and Privacy/Terms pages.
- Explicit opt-in synthetic sample family (`POST /api/v1/demo/seed` — 10 `[DEMO]` relatives across 3 generations).

## Explicit Non-Goals (Current Release)

- In-app voice/video calling
- Payments or subscription billing
- Public social feeds or multi-user shared sibling editing
- Long-term audio file storage (voice clips are capped at 30s and not stored in object storage)
- Automated push/WhatsApp outbound reminder delivery (planned/assessed, not built)
- Rust backend rewrite (FastAPI modular monolith is the active single backend; see ADR in `openspec/adr/0001-backend-fastapi-contingency.md`)

## Evidence Status Summary

- **Verified (local & live checks through 2026-12-26):** Core app loop, **88/88 backend tests** (`81` SQLite + `7` disposable Postgres 16 incl. `20261226000001_calendar_feeds.sql`), frontend `typecheck`/`15` Vitest (5 files)/chunked `build` (`0` warnings), `tests/e2e/test_aangan_e2e.py`, full 16-route Playwright audit, Connected E2E pack (`tel:`/`wa.me`, `.ics` feed rotate/fetch/revoke, Path Explorer highlight, multilingual search, festival cards, `.vcf` import, Share Target), **consented `<=15s` Elder Voice-to-Text Reply**, **Family Keepsake Booklet PDF**, **`motion/react` animation system** (`reducedMotion="user"`), CI run on `3e4ee93`, Vercel deployment at `https://dragyo7-aangan.vercel.app`, live 4-model Sarvam AI synthetic check (incl. `mr-IN` `ishita_mr_conversational`), Android Studio `Pixel_8` (Android 35, `Chrome/150`) QA (`0` overflow, `0` errors), PWA PNG icons, `"Load more"` pagination UI, 10-language elder UI strings, and `is_anonymous` AI/seed quota enforcement.
- **Not yet tested on real hardware / external CI:** Physical Android phone (real microphone capture, speaker clarity, WhatsApp in-app browser, manual TalkBack swipe-through, WebAPK install prompt), real noisy elder speech recordings, live anonymous-user demo sessions, and `tests/e2e/test_production_mode.py` on Linux CI (stalled on Windows Docker Desktop `psycopg` port-forwarding).
- **See:** [ANDROID_AND_FUNCTIONAL_QA_REPORT.md](ANDROID_AND_FUNCTIONAL_QA_REPORT.md) and [DUMMY_QA_DATA_RECORD.md](DUMMY_QA_DATA_RECORD.md).
