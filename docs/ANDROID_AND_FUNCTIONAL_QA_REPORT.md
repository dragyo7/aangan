# Aangan — Android Studio & Functional QA Report

- **Date:** 2026-12-26
- **Git Base Audited:** `3e4ee93` (`fix: harden sessions, deletion and elder replies; add Hindi/Marathi elder page`)
- **Environments Verified:**
  - Local SQLite (`backend/data/aangan_qa.db`, gitignored) + FastAPI (`AUTH_MODE=local`) + Vite (`127.0.0.1:5173`)
  - Disposable Docker `postgres:16-alpine` container (`TEST_POSTGRES_URL`, torn down after tests)
  - Live Sarvam AI API (`.env` key loaded in memory only; 100% synthetic strings; zero secrets printed)
  - Real Android Studio emulator `Pixel_8` (Android 35, `Chrome/150.0.7871.186` via CDP & `adb`)
- **Production / Hosted Supabase Impact:** None (nothing pushed, deployed, or modified on hosted Supabase)

---

## 1. Automated & Live Test Results

| Suite | Command / Target | Result |
| :--- | :--- | :--- |
| Backend pytest (SQLite) | `cd backend && pytest -v` | **73 passed**, 7 skipped (Postgres-only), 1 pre-existing Starlette/`httpx` warning (`24.56s`) |
| Backend pytest (Postgres 16) | `pytest tests/test_postgres.py -v` (disposable Docker PG 16) | **7 passed**, 1 warning (`1.67s`–`2.43s`) — **80/80 backend tests verified** |
| Frontend typecheck | `cd frontend && npm run typecheck` | **PASS** (`tsc --noEmit`, exit `0`) |
| Frontend unit tests | `cd frontend && npm test` | **PASS** — `2` files, **`8 passed`** (`utils.test.ts`, `share.test.ts`) |
| Frontend production build | `cd frontend && npm run build` | **PASS** (`vite build`, 0 warnings, `4.89s`) |
| Playwright E2E | `python tests/e2e/test_aangan_e2e.py` | **PASS** (`14s`, zero page errors) |
| Full 16-route & component audit | Playwright script across all routes + error states | **PASS** (exit `0`, `0` page errors, `0` console errors, `0` unexpected HTTP errors) |
| Production-mode E2E (`test_production_mode.py`) | Disposable Docker PG 16 + mock Supabase | **Incomplete on Windows** — `test_postgres.py` passed `7/7`, then `test_production_mode.py` stalled/timed out under Docker Desktop port-forwarding (`psycopg` v3 on Windows). Needs Linux/CI run to verify fully. |

---

## 2. Live Sarvam AI Verification (Synthetic Data Only)

Executed directly via `SarvamAIProvider` against `https://api.sarvam.ai` using synthetic strings and round-trip synthetic WAV audio (zero real family data):

| Capability | Model | Latency | Result |
| :--- | :--- | ---: | :--- |
| Translate EN → HI | `sarvam-translate:v1` | `1149 ms` | PASS — `"नमस्ते दादी माँ, मैं आज आपके बारे में सोच रही हूँ और आपको रविवार को फोन करूँगी।"` |
| Translate EN → MR | `sarvam-translate:v1` | `679 ms` | PASS — `"नमस्कार आजी, आज मी तुझा विचार करत आहे आणि रविवारी तुला फोन करेन."` |
| TTS `en-IN` | `bulbul:v4-flash` | `440 ms` | PASS — `153,438` B valid RIFF WAV |
| TTS `hi-IN` | `bulbul:v4-flash` | `487 ms` | PASS — `187,078` B valid RIFF WAV |
| TTS `mr-IN` (`ishita_mr_conversational`) | `bulbul:v4-flash` | `516 ms` | **PASS** — `186,728` B valid RIFF WAV (live-verified Marathi voice!) |
| STT round-trip `en-IN` | `saaras:v4` | `221 ms` | PASS — exact transcript match |
| STT round-trip `hi-IN` | `saaras:v4` | `154 ms` | PASS — exact transcript match |
| STT round-trip `mr-IN` | `saaras:v4` | `132 ms` | PASS — exact transcript match |
| Memory extraction (negation + OTP) | `sarvam-105b` | `348 ms` | PASS — `2` grounded proposals, negation preserved, OTP `482913` blocked (`otp_leaked: false`) |
| Conversation starters | `sarvam-105b` | `530 ms` | Caught **duplicate starter #1 & #3** → fixed below! |

---

## 3. Defects Found & Fixed in This Pass

1. **Live `sarvam-105b` duplicate conversation starters** — [sarvam.py](file:///d:/Apnapan/Call-Family-More/backend/app/ai/sarvam.py): added case-insensitive normalized deduplication in `generate_conversation_starters` (scanning up to 6 raw items, returning up to 4 unique starters). Covered by `test_duplicate_sarvam_starters_are_deduplicated` in [test_review_fixes.py](file:///d:/Apnapan/Call-Family-More/backend/tests/test_review_fixes.py) (`5/5` passed).
2. **Spurious `401 POST /api/v1/auth/logout` after account deletion** — [auth.tsx](file:///d:/Apnapan/Call-Family-More/frontend/src/lib/auth.tsx) & [SettingsPage.tsx](file:///d:/Apnapan/Call-Family-More/frontend/src/pages/SettingsPage.tsx): added `logout(skipRemote = false)` and called `await logout(true)` after `DELETE /api/v1/auth/me` since the backend already revoked the token. Re-verified via full 16-route audit (`unexpected_http_errors: []`).
3. **Mobile touch targets under `44dp` on `/auth`** — [AuthPage.tsx](file:///d:/Apnapan/Call-Family-More/frontend/src/pages/AuthPage.tsx): bumped `Forgot password?` to `min-h-[44px]` and `Show password` toggle from `32px` to `44px` (`h-11 w-11`).
4. **Stale AI label on Settings** — [SettingsPage.tsx](file:///d:/Apnapan/Call-Family-More/frontend/src/pages/SettingsPage.tsx): changed `"Translation (API ready) — UI coming soon"` to `"Greeting Translation"`.

---

## 4. Functional Verification (Persistent Dummy Database)

Seeded via [seed_qa_database.py](file:///d:/Apnapan/Call-Family-More/scripts/seed_qa_database.py) into gitignored `backend/data/aangan_qa.db` (see [DUMMY_QA_DATA_RECORD.md](file:///d:/Apnapan/Call-Family-More/docs/DUMMY_QA_DATA_RECORD.md)):

- `/health` ok, `10` `[DEMO]` relatives seeded, `2` offline proposals, `3` prep-card starters.
- Marathi kinship `Meera → Prakash → Indira`: `Paternal Grandmother` / `Dadi ji` (`exact`).
- Kinship cycle prevention (`400`), revoked elder link (`410`), spoofed MP3 upload (`415`).
- Secret filter: OTP `492817` blocked, Pune PIN `411001` preserved.
- Cross-family `GET`/`DELETE` isolation (`404`), isolated JSON export with zero hashes (`200`).

---

## 5. Full Route Reachability & Component Audit

All 16 route paths/states verified reachable in headless Chromium (`1280×860` + `390×844` mobile overflow check) with zero page errors, zero console errors, and zero unexpected HTTP errors:

- `/*` (logged out → `/auth`), `/auth` (password toggle, tabs, forgot password), `/privacy`, `/terms`
- `/elder/:token` (invalid `404` state, revoked `410` state, active Hindi + graceful offline TTS notice)
- `/onboarding`, `/` (Dashboard), `/relatives` (search + Add relative dialog), `/relatives/:id` (nonexistent `404` state + Kamla Sharma profile: note → propose → approve/reject, Elder Link dialog + WhatsApp `wa.me` href, Edit dialog + `Escape` close)
- `/tree` (React Flow nodes/edges + zoom/fit controls), `/reminders` (Google Calendar link), `/settings` (revoke link, JSON download `aangan-export-2026-12-25.json`, Delete my data → `DELETE` → `/auth` with zero `401`), `/*` (logged in → `/`).

---

## 6. Android Studio Emulator QA (`Pixel_8`, Android 35, `Chrome/150`)

All 15 screenshots stored **outside Git** under the conversation artifact directory (`.../android_qa/`):

- **Public & Elder views (`01_`–`08_`):** Auth, Hindi elder view, Marathi elder view, Marathi at `font_scale=1.5` (zero clipping/overflow), revoked bilingual state, Privacy Policy, Terms of Service, and **live Hindi reply tap** (`"मैं ठीक हूँ"` → `"आपका संदेश परिवार तक पहुँच गया!"`, persisted row `2045d086502247a8a53e01237754d830` in `elder_responses`).
- **Authenticated CDP walkthrough (`09_`–`15_`):** Signed in via real `/auth` UI as `aarav.sharma.qa@example.com` and inspected:
  - `09_android_dashboard.png` (`411px`, no overflow)
  - `10_android_relatives.png` (`411px`, no overflow)
  - `11_android_relative_profile.png` (`411px`, no overflow)
  - `12_android_family_tree.png` (`411px`, React Flow 3-gen layout, no overflow)
  - `13_android_reminders.png` (`411px`, no overflow)
  - `14_android_settings.png` (`411px`, shows `"Greeting Translation"`, no overflow)
  - `15_android_dashboard_landscape.png` (clean responsive sidebar layout in landscape)
  - `page_errors: []`, `console_errors: []`, `http_errors: []`.
- **Accessibility / PWA notes:**
  - `uiautomator` reported **zero unlabeled interactive buttons** on audited screens.
  - [manifest.webmanifest](file:///d:/Apnapan/Call-Family-More/frontend/public/manifest.webmanifest) currently declares only `favicon.svg` (`sizes: "any"`). Adding `192×192` and `512×512` PNG icons is recommended for full Android Chrome WebAPK install prompts.

---

## 7. Remaining Items Requiring Physical Device / External Environment

- **Physical Android hardware** (no phone attached via `adb devices`): real microphone capture, audio speaker volume, WhatsApp in-app browser link opening, PWA WebAPK install prompt, and manual TalkBack swipe-through verification.
- **Real human voice recordings**: live Sarvam AI passed cleanly on synthetic TTS round-trip WAVs, but real elder speech, accents, and background noise still need consenting family recordings.
- **`tests/e2e/test_production_mode.py`:** Run on Linux / GitHub Actions CI where Docker Postgres TCP forwarding does not hit Windows `psycopg` stalls.
- **Release actions (awaiting approval):** reviewing/committing local changes, pushing to `origin/main`, deploying canonical Vercel `dragyo7-aangan`, and verifying `20261225000003_same_owner_fks.sql` on hosted Supabase Postgres.
