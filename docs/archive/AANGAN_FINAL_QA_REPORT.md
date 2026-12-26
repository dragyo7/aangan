> **Archived document (historical snapshot).** Superseded by [AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md](../../AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Final QA Report

**Date:** 2026-12-25
**HEAD:** `219e18a` + local uncommitted Phase B–D hardening & polish (all 4 prior local commits preserved intact).
**Boundaries Honored:** Zero pushes, PRs, deploys, or hosted Supabase/Vercel changes.

---

## 1. Test Suite Results (Fresh Raw Outputs)

| Suite | Command | Result | Duration |
| :--- | :--- | :---: | :---: |
| **Backend pytest** | `cd backend && pytest -v` | **`65 passed, 1 warning`** | `13.09s` |
| **Frontend typecheck** | `cd frontend && npm run typecheck` | **PASS (exit `0`)** | — |
| **Frontend unit tests** | `cd frontend && npm test` (`vitest v4.1.12`) | **`4 passed (4)`** | `1.15s` |
| **Frontend build** | `cd frontend && npm run build` (`vite v6.4.6`) | **PASS (exit `0`, 0 warnings)** | `3.17s` |
| **Playwright E2E (`test_aangan_e2e.py`)** | Local uvicorn + Vite runner | **`E2E PASSED` (`0` page errors)** | `15s` |
| **11-Viewport + A11y + Isolation QA** | Scratch script (`verify_11_viewports_and_journeys.py`) | **PASS (exit `0`)** | `20s` |

> **Only warning:** Pre-existing Starlette `httpx` deprecation warning in `TestClient`.

---

## 2. User Journey Coverage Matrix

| Journey | Status | Evidence |
| :--- | :---: | :--- |
| **J1:** New user → signup → onboarding → add relative | **Verified (local)** | `test_aangan_e2e.py` + `test_api_flow.py` |
| **J2:** Note → extraction → proposals → approve/reject → saved memory + secret filtering | **Verified (local)** | `test_aangan_e2e.py` + `verify_11_viewports_and_journeys.py` (`OTP 492817` blocked, Pune PIN `411001` preserved!) |
| **J3:** Relative profile → context → prep card | **Verified (local)** | `test_aangan_e2e.py` + `test_prep_card_starter_cache_invalidates_on_memory_change` |
| **J4:** Elder link create → open → reply → revoke → denied (`410`) | **Verified (local)** | `test_aangan_e2e.py` + `verify_11_viewports_and_journeys.py` (`"This family link has ended"`) |
| **J5:** Password recovery → reset → login new password | **Verified earlier (local Supabase + Mailpit)** | Committed in `b4f969f` (`AUTH_RECOVERY_IMPLEMENTATION.md`); not re-run in this sprint |
| **J6:** Voice validation & fallback + `R-01` 1 MB unverified cap | **Verified (local API)** | `test_phase_b_hardening.py` + `test_sarvam_remediation_sr01_sr10.py` *(real mic recording untested)* |
| **J7:** Mobile nav, profile, notes, tree, settings (`320px–1920px`) | **Verified (local)** | `0` overflow across `88` viewport checks |
| **J8:** Error handling, rate limits (`R-05`), AI fallback (`SR-02`, `SR-10`) | **Verified (local)** | `test_phase_b_hardening.py` (`429` on `notes`/`propose`/`prep-card`), `DashboardPage` inline error UI |
| **J9:** Cross-family isolation attack (`User B → User A`) | **Verified (local)** | `GET /relatives/:id` → `404`, `DELETE /relatives/:id` → `404`, `prep-card` → `404` |

---

## 3. Verified vs. Unverified Claims
- **Verified locally:** All 65 backend tests, frontend typecheck/Vitest/build, local Playwright E2E, 88 viewport overflow checks, reduced-motion CSS check (`1e-05s`), dialog Escape close, cross-family isolation `404`s, `R-01` 1 MB cap, `R-03` URL-safe base64 + hex filtering, `R-05` LLM rate limits.
- **Unverified (do NOT claim complete):** Live deployment of `2e3d8ab..219e18a` + this sprint on `https://dragyo7-aangan.vercel.app`, physical Android / WhatsApp in-app browser playback, TalkBack/VoiceOver manual testing, real HI/MR/Hinglish microphone STT accuracy, native speakers for 9/11 languages, production SMTP deliverability, and Vercel `bom1` region benchmark.

---

## 4. Production Blockers Before Broad Public GA
1. Push & verify GitHub Actions CI + live Vercel deployment (after user approval).
2. Execute `ANDROID_TESTING_CHECKLIST.md` on real Android hardware (incl. WhatsApp in-app browser & TalkBack).
3. Run real-voice HI/MR/Hinglish/elder audio QA (`AANGAN_PILOT_READINESS.md`).
4. Configure verified native `bulbul:v4-flash` persona IDs via `SARVAM_TTS_SPEAKERS_JSON` for 9 regional languages.
5. Resolve Supabase staging email bounce warning / configure production custom SMTP before inviting real pilot users.
6. Back `ScopedTtsCache` & `SlidingWindowRateLimiter` with shared Redis/Storage before multi-replica scaling.

## 5. Verdict
**`Ready for Controlled Private Family Pilot`** *(subject to completing push/deploy verification and real-device + SMTP setup before inviting external families)*. **Not ready for broad public GA.**
