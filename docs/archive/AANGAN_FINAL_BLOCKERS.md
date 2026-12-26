> **Archived document (historical snapshot).** Superseded by [ROADMAP.md](../ROADMAP.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Final Blockers & Consolidated Human Action Checklist

**Date:** 2026-12-25
**Summary:** All locally executable engineering, security, legal-draft, export, responsive, and QA work is **complete**. Only actions requiring human credentials, physical devices, real voices, paid services, legal counsel, or explicit push/deploy approval remain.

---

## Consolidated `HUMAN ACTION REQUIRED` Checklist

### Gate 1 — Before Controlled Private Family Pilot (10–15 Families)
1. **Approve Git Push:** Explicitly approve pushing local `main` commits to `origin/main` (verify GitHub Actions CI + canonical `dragyo7-aangan.vercel.app` deployment + live smoke tests).
2. **Configure Hosted Custom SMTP:** Set up Resend or Postmark + SPF/DKIM/DMARC on hosted Supabase (`AANGAN_DEPLOYMENT_RUNBOOK.md`) so confirmation & recovery emails deliver reliably without bounces.
3. **Physical Android QA (Nothing Phone 3a Pro):** Execute all 15 checks in [AANGAN_PHYSICAL_DEVICE_QA.md](AANGAN_PHYSICAL_DEVICE_QA.md) across Android Chrome, installed PWA, WhatsApp in-app browser, `150%` font scale, and TalkBack.
4. **Pilot Support Contact & Auth-User Deletion Process:** Assign one email address for pilot support and Supabase `auth.users` deletion requests when requested after `Settings → Delete my data`.
5. **Confirm Sarvam Pricing:** Verify `bulbul:v4-flash` (`₹2.00/1k chars`), `saaras:v4` (`₹0.49/min`), and `sarvam-translate:v1` (`₹2.00/1k chars`) on the live `sarvam.ai` billing dashboard.

### Gate 2 — Before Broad Public GA
6. **Real-World Voice QA:** Execute `12–20` consenting HI/MR/Hinglish/EN recordings (elder voice + noise + negation + OTP vs postal PIN) per [AANGAN_VOICE_QUALITY_REPORT.md](AANGAN_VOICE_QUALITY_REPORT.md).
7. **Regional Native TTS Speakers (9/11 Languages):** Verify live v4 persona IDs for `mr-IN`, `ta-IN`, `te-IN`, `bn-IN`, `gu-IN`, `kn-IN`, `ml-IN`, `pa-IN`, and `od-IN` from Sarvam's Voices dashboard and set `SARVAM_TTS_SPEAKERS_JSON` on Vercel.
8. **Legal Counsel Review:** Review `/privacy` and `/terms` pilot drafts under applicable Indian DPDP / privacy rules before public launch.
9. **Multi-Instance Scaling:** Move `ScopedTtsCache` and `SlidingWindowRateLimiter` to shared Redis / Supabase Storage once horizontal serverless scaling or abuse traffic warrants it.
10. **Vercel `bom1` Region Benchmark (Optional):** Approve & benchmark Mumbai co-location to eliminate `iad1 ↔ ap-south-1` DB latency.
11. **Clean Up Duplicate Vercel Project (Optional):** Remove or rename `aangan-ten.vercel.app` (`prj_pVocBme2IAFuh8z1OiImyD55nQSb`) to prevent accidental use.
12. **Wire or Remove Unused Endpoints (Optional):** Wire `POST /api/v1/voice/synthesize` (elder-link voice preview) & `POST /api/v1/voice/translate` (opt-in greeting translation) or delete them.
