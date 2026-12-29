# Aangan — Demo & Judging Guide

This guide helps hackathon judges and evaluators experience Aangan's core loop safely in under 2 minutes using synthetic sample-family data only.

---

## Live Deployment & Repository

- **Production URL:** https://dragyo7-aangan.vercel.app
- **Demo video (2 minutes):** https://dragyo7-aangan.vercel.app/demo.mp4
- **API Health Check:** https://dragyo7-aangan.vercel.app/health (verified `auth_mode: "supabase"`, `sarvam_configured: true`)
- **Legacy Duplicate (Do Not Use):** `aangan-ten.vercel.app` is an unconfigured duplicate Vercel project without database/AI secrets. Always evaluate `dragyo7-aangan.vercel.app`.

## Fastest Route: One-Click Sample Family

On the sign-in page, choose **Try a sample family, no signup**. It opens a private, synthetic Sharma family with no email or password.

- The button appears only while `external.anonymous_users` is `true` in Supabase Auth. If it is missing, use the local route below.
- Demo sessions have tighter limits: `voice:stt` 3/min, `voice:tts` 5/min, `voice:translate` 5/min, `notes:propose` 3/min, `notes:create` 6/min and `demo:seed` 2/min. If you hit one, wait a minute.
- Limits are held in memory per serverless instance, so they reduce abuse but do not cap total cost.

### Other Ways to Evaluate

1. **Local, no external keys:** follow [LOCAL_DEVELOPMENT.md](LOCAL_DEVELOPMENT.md), register any synthetic email (e.g., `judge@example.com`) and click **Load [DEMO] sample family**.
2. **Email signup on the live site** needs a confirmation email. Until custom SMTP is configured, Supabase's built-in mailer is limited and may not reach outside addresses.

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

## Founder Steps: Turning the Demo On

1. Open Supabase Dashboard → project `aangan-staging` → **Authentication → Sign In / Providers**.
2. Enable **Allow anonymous sign-ins** and save.
3. **Leave Bot and Abuse Protection (CAPTCHA) off.** The frontend does not send CAPTCHA tokens yet, so enabling it would break every sign-in and signup.
4. Open the live site in a private window and run the evaluation flow above.
5. Watch Sarvam usage during judging. To stop the demo, turn the same setting off; the button disappears on the next load.
6. After judging, delete stale demo logins (`auth.users` where `is_anonymous = true`); their family rows cascade.
