# Aangan — Roadmap & Launch Gates

This roadmap separates **confirmed completed work**, **active pre-pilot/launch gates**, and **future ideas** (not committed or built).

---

## Current Milestone: Hackathon Public Release (Verified Foundation)

**Completed & Verified Locally (`3e4ee93` + local evolution pass):**
- Modular monolith (React 19 + Vite + Tailwind v4 SPA + FastAPI backend) deployed at `https://dragyo7-aangan.vercel.app` (`3e4ee93` live; local fixes pending push).
- Deterministic Indian kinship engine (`backend/app/kinship/`) with cycle prevention.
- Source-attributed AI memory proposals with explicit user approval, pre-send credential redaction, and case-insensitive `sarvam-105b` conversation-starter deduplication.
- Multilingual elder link UI (English, Hindi, Marathi), greeting translation, scoped expiry/revocation, and token log redaction.
- Live 4-model Sarvam AI synthetic verification (`sarvam-translate:v1`, `bulbul:v4-flash` incl. `mr-IN` `ishita_mr_conversational`, `saaras:v4` round-trip STT, `sarvam-105b` extraction + starters).
- Session refresh (`navigator.locks`), unsaved draft preservation, clean post-deletion logout (`logout(true)` — zero spurious `401`), JSON export, account deletion, and updated Privacy/Terms pages.
- Strict Supabase PostgreSQL 17 RLS (10/10 tables) + 11 composite same-owner foreign keys (`20261225000003_same_owner_fks.sql`).
- Android Studio `Pixel_8` (Android 35, `Chrome/150`) full QA across auth, Hindi/Marathi elder views (`font_scale=1.5`), live reply persistence, and all 6 authenticated routes + landscape (`0` overflow, `0` console/HTTP errors).
- Android PWA PNG icons (`192×192`, `512×512`, `maskable 512×512`, `apple-touch-icon 180×180`) in `manifest.webmanifest` and `index.html`.
- Backwards-compatible `limit`/`offset` + `X-Total-Count` pagination (with CORS `expose_headers`) across notes, memories, elder links, and timeline endpoints, `"Load more"` UI controls in Settings & Relative Profile, and `demo:seed` rate limiting (`5/min/user`, `2/min` anonymous).
- Anonymous Supabase session hardening (`AuthenticatedUser.is_anonymous`): tighter AI & seed rate limits (`voice:stt` 3/min, `voice:tts` 5/min, `voice:translate` 5/min, `notes:propose` 3/min, `notes:create` 6/min, `demo:seed` 2/min).
- Regional elder-link UI localization expanded from 3 to **10 Indian languages** (`en`, `hi`, `mr`, `gu`, `bn`, `ta`, `te`, `kn`, `ml`, `pa`, with graceful English fallback for `od`/unknown).
- **Connected Aangan pack (verified locally):**
  - Connected Call Sheet on Relative Profile (`tel:` Call, `wa.me` WhatsApp, per-starter WhatsApp send button, `?prefill=` note handoff).
  - Private revocable RFC 5545 `.ics` calendar subscription feed (`backend/app/routers/calendar.py`, `20261226000001_calendar_feeds.sql`, token-hashed, zero private notes/memories/phones, Settings UI card).
  - Two-person deterministic Kinship Path Explorer (`GET /api/v1/relatives/kinship-path`, highlighted path nodes/edges + `Print / save PDF tree` on `/tree`).
  - Source-cited multilingual search (`GET /api/v1/search?q=...`, approved memories & notes only, Devanagari/Indic safe, Dashboard UI).
  - Calm upcoming Indian festival cards (`frontend/src/lib/festivals.ts`) on Dashboard.
  - Android PWA `share_target` in `manifest.webmanifest` + opt-in local `.vcf` vCard contacts import (`frontend/src/lib/vcard.ts` + review dialog in `/relatives`).
- **Hackathon impact & motion pack (verified locally):**
  - **Consented Elder Voice-to-Text Reply (`<=15s`, `saaras:v4`, RAM-only)** via `POST /api/v1/elder-links/public/{token}/transcribe` (`5/min/IP`, `512 KB` unverified / `3 MB` max, `inspect_audio()` container checks, `redact_sensitive_sentences()`, 10-language UI strings).
  - **Printable Family Keepsake Booklet (`Keepsake PDF`)** on Relative Profile — heirloom serif card with approved memories, important dates, kinship path, and `@media print` PDF export (100% browser-local).
  - **Purposeful `motion` (`motion/react`) animation system** wrapped in `<MotionConfig reducedMotion="user">`: gliding `layoutId` active pills on desktop/mobile nav, smooth enter-only route transitions, `VoicePulseRing`, `AudioBars`, `TactilePress`, and `SuccessBloom`, split into dedicated `vendor` & `motion` Vite chunks (`0` build warnings).
- Full **88-test backend suite** verified (`81 passed, 7 skipped` SQLite + `7/7 passed` in disposable Postgres 16 incl. `calendar_feeds` migration), frontend `typecheck`, `15/15` Vitest (5 files), `vite build` (`0` warnings, `4.19s`), `tests/e2e/test_aangan_e2e.py`, full 16-route Playwright audit, Connected E2E, and Elder Voice Reply + Keepsake visual checks.
- Late-reminder time-of-day preservation verified (`test_late_reminder_keeps_its_time_of_day`).
- GitHub Actions CI running backend (Postgres 17), frontend (typecheck, Vitest, build), and production-mode Playwright E2E.

---

## Gate A — Controlled Family Pilot (10–15 Families, 2–4 Weeks)

Required before inviting external pilot families:
- [ ] **Custom SMTP** configured in Supabase Auth so external users can receive confirmation & password recovery emails without hitting the built-in mailer rate limit.
- [ ] **Leaked password protection** enabled in Supabase Auth (addresses the active `auth_leaked_password_protection` advisor warning).
- [ ] **Physical Android QA** completed on real hardware (WhatsApp in-app browser, mic permissions, TalkBack, 150% font scale, Marathi TTS listening check).
- [ ] **Test / production separation:** Confirm whether `aangan-staging` stays dedicated to staging/demo while a separate Supabase project holds real pilot families.
- [ ] **Privacy-safe error alerting:** Lightweight uptime & 5xx monitoring that never logs user notes, names, tokens, or emails.
- [ ] **Safe judge/demo path:** `POST /api/v1/demo/seed` is rate-limited (`5/min`, `2/min` anonymous) and `is_anonymous` AI caps are enforced in `backend/app/auth.py` + routers; still needed if enabling anonymous auth: CAPTCHA and stale-account cleanup (or a dedicated demo project).

---

## Gate B — Public Beta

- [ ] **Distributed rate limiting:** Replace in-memory `SlidingWindowRateLimiter` with Redis or edge WAF limits.
- [ ] **Region co-location benchmark:** Measure before/after database-dependent latency comparing current Vercel region (`iad1`, reported) against `bom1` (Mumbai) alongside Supabase `ap-south-1`.
- [ ] **Reminder delivery evaluation:** Assess opt-in reminder channels (web push vs. calendar vs. WhatsApp templates) with consent and cost analysis.
- [ ] **Additional native TTS verification:** Verify native speaker IDs for `bn-IN`, `ta-IN`, `te-IN`, `gu-IN`, `kn-IN`, `ml-IN`, `pa-IN`, and `od-IN` with human native-speaker listening tests before marking them verified.
- [x] **Pagination** on notes, memories, timeline events, and elder links lists (`limit`/`offset` + `X-Total-Count` header, CORS-exposed, plus `"Load more"` UI controls in Settings and Relative Profile).

---

## Gate C — General Availability (Ideas / Conditional on Pilot Evidence)

- Deliberate decision on exposing `/docs` and `/openapi.json` publicly in production.
- Evaluate `HttpOnly` cookie session storage vs. `localStorage` + strict CSP.
- Automated backups, restore drill, and operational incident SLA.
- **Explicitly deferred (only if pilot evidence validates need):**
  - Shared sibling family spaces (requires granular multi-member permissions & privacy boundaries).

## Explicitly Not Planned

- Payments / subscription billing
- In-app voice/video calling
- Rust backend rewrite
- Public social feeds or engagement streaks
