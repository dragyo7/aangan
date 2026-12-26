> **Archived document (historical snapshot).** Superseded by [AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md](../../AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Release Readiness Matrix

**Date:** 2026-12-25
**Canonical Production URL:** `https://dragyo7-aangan.vercel.app` *(do NOT use duplicate `aangan-ten.vercel.app`)*

| Track | Gate | Status | Evidence / Blocker |
| :--- | :--- | :---: | :--- |
| **Engineering** | All P0 & actionable P1 findings fixed | **PASS** | `2e3d8ab`–`bf7f47e` + data export & legal pages |
| **Engineering** | Backend test suite | **PASS** | **`68 passed, 1 warning in 14.27s`** |
| **Engineering** | Frontend typecheck / Vitest / build | **PASS** | `tsc` exit `0`, **`4/4`**, `vite build` `3.19s` (0 warnings) |
| **Engineering** | Cross-family isolation & secret filtering | **PASS** | `404` on cross-family `GET`/`DELETE`/`prep-card`; `OTP` blocked; postal PIN preserved |
| **Engineering** | Zero secrets / `.env` / `.db` / `.png` in Git | **PASS** | Verified via diff scan |
| **Product UX** | Consistent design system & zero-dep motion | **PASS** | `AANGAN_DESIGN_SYSTEM.md`, `prefers-reduced-motion` = `1e-05s` |
| **Product UX** | Responsive `320px–1920px` (10 routes) | **PASS** | Updated QA covers `/privacy` & `/terms` too |
| **Product UX** | Privacy Policy, Terms & JSON Export | **PASS (Pilot Draft)** | `/privacy`, `/terms`, `GET /api/v1/auth/export` *(legal counsel review required before GA)* |
| **Pilot Ready** | Pilot playbook, onboarding, consent & tracking | **PASS** | `AANGAN_PILOT_OPERATIONS_PLAYBOOK.md` |
| **Pilot Ready** | Physical Android QA (Nothing Phone 3a Pro) | **HUMAN ACTION REQUIRED** | `AANGAN_PHYSICAL_DEVICE_QA.md` |
| **Pilot Ready** | Real-voice HI/MR/Hinglish/elder audio QA | **HUMAN ACTION REQUIRED** | `AANGAN_VOICE_QUALITY_REPORT.md` |
| **Public GA** | Custom SMTP on hosted Supabase (Resend/Postmark) | **HUMAN ACTION REQUIRED** | `AANGAN_DEPLOYMENT_RUNBOOK.md` |
| **Public GA** | Native `bulbul:v4-flash` IDs for 9 regional languages | **HUMAN ACTION REQUIRED** | `SARVAM_TTS_SPEAKERS_JSON` |
| **Public GA** | Multi-instance Redis/Storage cache & rate limiter | **OPEN (Pre-GA)** | Deferred cleanly until multi-replica traffic |
| **Public GA** | Live post-push CI & Vercel deployment verification | **AWAITING PUSH APPROVAL** | Do not push without explicit user instruction |
| **Public GA** | Vercel `bom1` co-location benchmark | **OPTIONAL (Pre-GA)** | `PERFORMANCE_BENCHMARK.md` |

## Clear Distinction
- **Controlled Private Family Pilot (10–15 consenting families):** Ready to proceed immediately after push approval, live deploy smoke test, Nothing Phone 3a Pro check, and hosted SMTP setup.
- **Broad Public GA:** **Blocked** on items marked `HUMAN ACTION REQUIRED` / `OPEN (Pre-GA)` above.
