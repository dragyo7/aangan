# Aangan — Demo & Judging Guide

This guide helps hackathon judges and evaluators experience Aangan's core loop safely in under 2 minutes using synthetic sample-family data only.

---

## Live Deployment & Repository

- **Production URL:** https://dragyo7-aangan.vercel.app
- **API Health Check:** https://dragyo7-aangan.vercel.app/health (verified `auth_mode: "supabase"`, `sarvam_configured: true`)
- **Legacy Duplicate (Do Not Use):** `aangan-ten.vercel.app` is an unconfigured duplicate Vercel project without database/AI secrets. Always evaluate `dragyo7-aangan.vercel.app`.

## Current Status of One-Click "Try a Sample Family" (Anonymous Auth)

**Verified status (2026-12-26):**
- Live Supabase Auth (`iztmnebiychpsbxcqvvp`) currently reports `external.anonymous_users: false`.
- Therefore, the `"Try a sample family, no signup"` button on `/auth` is currently **hidden in production** (the frontend shows it automatically only when `external.anonymous_users === true`).
- **Ready locally, awaiting deploy & Dashboard toggle:** The backend now parses `is_anonymous` from verified Supabase JWTs and enforces tighter quotas on anonymous demo sessions (`voice:stt` 3/min, `voice:tts` 5/min, `voice:translate` 5/min, `notes:propose` 3/min, `notes:create` 6/min, `demo:seed` 2/min). What still remains before turning anonymous sign-in on publicly: deploying these local fixes to `dragyo7-aangan`, enabling Turnstile/CAPTCHA, and scheduling stale anonymous-account cleanup (and remembering `rate_limiter` is in-memory per serverless instance).

### How Judges Can Evaluate Right Now

1. **Fastest full evaluation (local zero-dependency mode, ~2 min):**
   Follow [LOCAL_DEVELOPMENT.md](LOCAL_DEVELOPMENT.md) to run SQLite + local auth locally with zero external keys or email confirmation friction. Register any synthetic email (e.g., `judge@example.com`) and click **Load [DEMO] sample family**.
2. **Hosted preview (`https://dragyo7-aangan.vercel.app`):**
   - You can immediately view `/auth`, `/privacy`, `/terms`, and an invalid/expired elder link view (`/elder/invalid-token-demo`).
   - External email signups on `aangan-staging` currently require email confirmation via Supabase's built-in mailer (which is strictly rate-limited and intended for team addresses until custom SMTP is configured).
   - Once the founder either configures custom SMTP, shares a temporary synthetic reviewer account privately, or enables hardened anonymous sign-ins (see dashboard steps below), judges can run the full hosted loop directly in the browser.

## 60-Second Evaluation Flow (Synthetic Sharma Family)

1. **Open Home Dashboard (`/`):**
   Inspect upcoming reminders (including an overdue check-in for *Dadi ji*) and upcoming birthdays across 3 generations.
2. **Open Family Tree (`/tree`):**
   See the deterministic Indian kinship graph (paternal *Dada/Dadi/Chacha* and maternal *Nana/Nani/Mama* lineages) with zero LLM guesswork.
3. **Open Dadi ji's Profile & Prep Card:**
   Review approved memories, upcoming dates, and conversation starters tailored only from approved facts.
4. **Add a Post-Call Note:**
   Type a synthetic note (e.g., `"Spoke with Dadi ji. She wants photos from Diwali and asked about our train tickets."`). Or test a <=30s consented voice note if `SARVAM_API_KEY` is configured.
5. **Review Memory Proposal & Provenance:**
   Inspect the pending proposal linked to its source note. Try **editing**, **approving**, or **rejecting** it. Notice nothing enters profile context until explicitly approved.
6. **Create a Scoped Elder Link (10 Indian Languages):**
   Write a short greeting, optionally translate it (`sarvam-translate:v1`), and generate a scoped expiring link. Open the link on a phone (or narrow mobile viewport) in an incognito tab—verify **zero login required**, large calm text, regional UI copy (`en`, `hi`, `mr`, `gu`, `bn`, `ta`, `te`, `kn`, `ml`, `pa`), optional voice playback (`bulbul:v4-flash`), and one-tap reply.
7. **Revoke & Verify `HTTP 410`:**
   Back in the main app, revoke the elder link and reload the elder page—it immediately shows the ended/revoked state.
8. **Inspect Privacy Controls (`/settings`):**
   Export all data as JSON (`GET /api/v1/auth/export`) or test permanent account deletion (`DELETE /api/v1/auth/me`) on your disposable synthetic account.

## Synthetic Sample Family Contents (`POST /api/v1/demo/seed`)

All seeded records are explicitly tagged `[DEMO]` and use synthetic phone numbers (`+91-98000-00001` to `00010`):
- **10 relatives across 3 generations:** Papa, Maa, Dada ji, Dadi ji, Nana ji, Nani ji, Chacha ji, Mama ji, Sister, Cousin.
- **16 relationship edges** (parent + spouse links).
- **3 reminders** (1 due/overdue, 2 upcoming).
- **1 typed conversation note** + **2 approved memories** + **1 pending proposal** (ready for immediate edit/approve/reject testing).

## Reset Behaviour & Safety Rules

- `POST /api/v1/demo/seed` is idempotent-guarded: if an account already has `>=5` non-self relatives, it skips seeding so existing data is never overwritten.
- Never enter real family members' names, phone numbers, medical details, or private notes during judging/demo evaluation.
- To reset a demo account cleanly, use **Settings → Delete my data** (deletes all rows and attempts to remove the `auth.users` row).

## Optional Founder Dashboard Steps (If Enabling Anonymous Auth After Mitigation)

Only perform this after accepting demo Sarvam budget risk or adding `is_anonymous` AI caps + CAPTCHA:
1. Open Supabase Dashboard → Project `aangan-staging` (`iztmnebiychpsbxcqvvp`).
2. Navigate to **Authentication → Sign In / Providers** → enable **Allow anonymous sign-ins**.
3. Enable **Bot and Abuse Protection (Turnstile / hCaptcha)** and review rate limits.
4. Schedule a periodic cleanup job for stale `auth.users WHERE is_anonymous = true`.
5. **Test isolation** using two independent incognito sessions (confirm session A cannot read/mutate/delete session B's relatives, notes, or elder links).
6. **Rollback:** Toggle **Allow anonymous sign-ins** off in the same screen—the frontend automatically hides the button on next load.
