> **Archived document (historical snapshot).** Superseded by [AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md](../../AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Iterative Improvement Report

**Date:** 2026-12-25
**HEAD:** `219e18a` *(baseline `17f2d39`; all 4 prior local commits `2e3d8ab`, `b4f969f`, `9038cc0`, `219e18a` preserved intact)*
**Execution Mode:** Local-only iterative improvements. Zero pushes, PRs, deploys, or hosted Supabase/Vercel modifications.

---

## 1. Executive Summary

This sprint completed the Perceive → Fix → Test → Reassess loop across backend reliability/security (`R-01`, `R-03`, `R-05`), frontend design-system cohesion, zero-dependency purposeful motion (`prefers-reduced-motion` compliant), 11-viewport responsive verification (`320px–1920px`), accessibility verification, performance tracking, and pilot-readiness documentation.

**Key Results:**
- **Backend pytest:** **`65 passed, 1 warning in 13.09s`** *(up from 62; +3 new hardening tests)*.
- **Frontend:** `tsc --noEmit` exit **`0`**, `vitest run` **`4/4`**, `vite build` exit **`0`** (**`3.17s`**, 0 warnings).
- **Bundle impact of full motion & UX polish:** CSS **`+0.51 kB` gzip**, JS **`+0.20 kB` gzip** — **zero** new npm packages added.
- **11-viewport × 8-route Playwright QA (`88` checks):** **`0` overflow failures**, **`0` automated a11y issues**, **`0` page errors**, **`0` elder buttons <48px**, `Escape` dialog dismissal verified, `prefers-reduced-motion: reduce` collapses animations to **`0.01ms` (`1e-05s`)**.
- **Cross-family isolation:** User B → User A `GET`, `DELETE`, and `prep-card` all returned **`HTTP 404`**.

---

## 2. Issue Inventory & Resolution Status

| ID | Severity | Description | Root Cause | Fix & Files | Verification Evidence | Status |
| :--- | :---: | :--- | :--- | :--- | :--- | :---: |
| **R-01** | P1 | Unverified streaming audio cap (`2 MB`) still allowed ~4 min of 64 kbps Opus | Loose byte cap on containers missing duration headers | Tightened `_MAX_UNVERIFIED_BYTES` to **`1 MB`** (`backend/app/routers/voice.py`) | `test_r01_unverified_streaming_upload_capped_at_1mb` (`HTTP 400`) | **Fixed** |
| **R-03** | P1 | URL-safe base64 & hex-encoded credentials were not decoded by secret filter | Only standard base64 checked | Added single-pass URL-safe base64 & even-length hex UTF-8 decoding in `backend/app/ai/safety.py` (preserving postal PINs!) | `test_r03_urlsafe_base64_and_hex_secrets_blocked_without_false_positives` | **Fixed** |
| **R-05** | P1 | Missing rate limits on LLM endpoints (`notes`, `propose-memories`, `prep-card`) | No `rate_limiter.check(...)` on routes calling `sarvam-105b` | Added per-user limits: `notes:create` (`20/min`), `notes:propose` (`10/min`), `relatives:prep` (`30/min`) in `notes.py`, `relatives.py` | `test_r05_llm_endpoints_enforce_rate_limits` (`HTTP 429`) | **Fixed** |
| **UX-01** | P1 | Missing cohesive motion system, route transitions, dialog transitions & recording dot | Only flat color transitions existed | Added warm CSS motion tokens & keyframes in `index.css` + `Layout.tsx`, `ui/index.tsx`, `VoiceRecorder.tsx`, `RelativesPage.tsx` (zero new deps, `prefers-reduced-motion` respected) | Chromium `reduced_motion` = `1e-05s`; bundle `+0.71 kB` total gzip | **Fixed** |
| **UX-02** | P1 | `DashboardPage.tsx` silently swallowed `completeReminder` network errors | Mutation lacked `onError` UI state | Added inline `role="alert"` error and `role="status"` confirmation banners in `DashboardPage.tsx` | Manual code review + Vite build + E2E pass | **Fixed** |
| **UX-03** | P1 | Mobile bottom nav (`min-w-[60px]` × 5) was tight at `320px`; header/tab groups lacked wrapping | Fixed `min-w` per item | Switched to `flex-1 min-w-0` (`min-h-[44px]`) in `Layout.tsx`, `flex-wrap` in `RelativesPage.tsx` & `RemindersPage.tsx` | **`0` overflow failures** across all **88** viewport checks (`320px–1920px`) | **Fixed** |
| **UX-04** | P1 | Elder TTS status lacked `aria-live`; memory proposal lacked `aria-busy` & calm transition | Missing ARIA live / busy attributes | Added `aria-live="polite"` in `ElderViewPage.tsx`, `aria-busy` + `transition-all` in `MemoryProposalList.tsx`, tactile `active:scale` press feedback, `loading` prop on `Button` | `elder_small_buttons_under_48px: 0`, `a11y_issues: []` | **Fixed** |
| **UX-05** | P2 | `SettingsPage.tsx` displayed `Translation` model without noting UI isn't built yet | Misleading label for API-only endpoint | Clarified label as `Translation (API ready)` + `UI coming soon` (`SettingsPage.tsx`) | Verified in Settings page render | **Fixed** |
| **GAP-01** | Pre-GA | Single-process in-memory `ScopedTtsCache` & `SlidingWindowRateLimiter` | No shared store (intentional: avoid unapproved Redis dep) | Documented deployment path in `AANGAN_PILOT_READINESS.md` | N/A (deferred until traffic justifies Redis) | **Open (Pre-GA)** |
| **GAP-02** | Pre-GA | 9/11 TTS languages lack verified native v4 personas | Only `hi-IN` & `en-IN` verified in `docs.sarvam.ai` | Kept explicit `SARVAM_TTS_SPEAKERS_JSON` override + `list_verified_tts_speakers()` | Verified in `test_sr09` | **Open (Pre-GA)** |
| **GAP-03** | Pre-GA | Physical Android, WhatsApp in-app browser & real HI/MR/Hinglish voice QA pending | Requires real hardware & human recordings | Detailed protocol written in `AANGAN_PILOT_READINESS.md` | Untested | **Open (Pre-GA)** |

---

## 3. Exact Files Modified & Added (Uncommitted Local Changes)

**Modified (14):**
- Backend (4): `backend/app/ai/safety.py`, `backend/app/routers/notes.py`, `backend/app/routers/relatives.py`, `backend/app/routers/voice.py`
- Frontend (10): `frontend/src/index.css`, `frontend/src/components/Layout.tsx`, `frontend/src/components/MemoryProposalList.tsx`, `frontend/src/components/VoiceRecorder.tsx`, `frontend/src/components/ui/index.tsx`, `frontend/src/pages/DashboardPage.tsx`, `frontend/src/pages/ElderViewPage.tsx`, `frontend/src/pages/RelativesPage.tsx`, `frontend/src/pages/RemindersPage.tsx`, `frontend/src/pages/SettingsPage.tsx`

**Added (9):**
- Test (1): `backend/tests/test_phase_b_hardening.py`
- Reports (8): `AANGAN_ITERATIVE_IMPROVEMENT_REPORT.md`, `AANGAN_DESIGN_SYSTEM.md`, `AANGAN_FRONTEND_UX_AUDIT.md`, `AANGAN_ANIMATION_GUIDELINES.md`, `AANGAN_PERFORMANCE_REPORT.md`, `AANGAN_ACCESSIBILITY_REPORT.md`, `AANGAN_FINAL_QA_REPORT.md`, `AANGAN_PILOT_READINESS.md`

---

## 4. Pilot-Readiness Verdict
**`Ready for Controlled Private Family Pilot`** (after pushing the reviewed commits + verifying live Vercel deploy & real Android devices). **NOT** claimed ready for broad public GA until real HI/MR/Hinglish voice QA, native regional speakers, production email hygiene, and shared Redis/Storage scaling are completed.
