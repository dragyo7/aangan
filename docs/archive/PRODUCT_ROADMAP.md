> **Archived document (historical snapshot).** Superseded by [ROADMAP.md](../ROADMAP.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — 30 / 60 / 90-Day Product Roadmap

**Date:** 2026-12-25
**Rule:** Ship **trust, speed, and retention** before growth features. No speculative Rust rewrite or unvalidated feature sprawl.

---

## Days 1–30: Fix Trust, Speed & Retention Blockers *(Ship Before Acquiring Users)*

**Goal:** Make Aangan reliable, fast, honest, and impossible to get stuck inside.

1. **Auth & Email Hygiene (P0)**
   - Local Supabase + Mailpit workflow for **all** dev/auth testing *(zero hosted bounce risk)*.
   - Custom SMTP (Resend/Postmark) + Cloudflare Turnstile / rate protection on hosted Supabase.
   - Implement **Forgot Password / Reset Password** flow end-to-end.
   - Fix `DELETE /api/v1/auth/me` transparency in UI (explain `auth.users` identity removal honestly, or wire safe server-side deletion).
2. **Correctness & UX Fixes (P0/P1)**
   - Fix `terminology.py` same-sex spouse labels (`("U","B","S")` and `("B","S")`) so wrong gender terms are never marked `"exact"`.
   - Warm up broken/expired Elder Link screen (logo, reassuring copy, language toggle, call-family fallback).
   - Fix `390px` Dashboard horizontal overflow (`dashboard_mobile_overflowX: true`).
   - Add duplicate-reminder warning, Conversation Note edit/delete UI, and JSON data export.
   - Cache `GET /auth/config` once globally (eliminate duplicate request & blocking splash) and skip on `/elder/*`.
3. **Latency & AI Cost (P1)**
   - Move Vercel Python service region from `iad1` → **`bom1` (Mumbai)** next to Supabase `ap-south-1`.
   - Cache `prep-card` starters until memories/dates/notes change (~5s → <300ms!).
   - Cache Elder TTS WAV per `(link_id, language_code, message_hash)`.
4. **Conversion Foundations (P1)**
   - Separate public marketing `/` page (interactive Prep Card + Elder View preview) from `/auth`; move `Sign in` above mobile fold.
   - Replace engineering jargon with warm plain-English copy + add Privacy Policy, Terms & Support footer.
   - Pass physical **Android QA Checklist** ([ANDROID_TESTING_CHECKLIST.md](ANDROID_TESTING_CHECKLIST.md)) on 2 real devices (1 flagship + 1 budget Android).

**Exit Gate:** 25-family Concierge Cohort onboarded with zero `429` auth failures, median `/prep-card` < 800ms, and Privacy Policy live.

---

## Days 31–60: Unlock Weekly Retention & Validate Willingness to Pay

**Goal:** Give customers real reasons to return **without** opening the app manually, and prove paid value.

1. **External Gentle Reminders (P1 — #1 Retention Unlock)**
   - Opt-in **Weekly/Due Email Digest** (e.g., Sunday 10 AM: *"2 gentle nudges for today"*, one-click snooze/pause).
   - Optional Web Push / Android PWA notifications.
2. **Frictionless First-Minute Onboarding (P1)**
   - Replace 10-person tree push with **"Pick 1 person to call this week"** → 1 quick note → 1 approved memory → optional elder link.
   - Add **Continue with Google** (OAuth) for lower signup drop-off.
3. **Regional Kinship Pack v1 (P2)**
   - Add **Marathi** (`Ajoba`, `Aaji`, `Kaka`, `Kaku`, `Aatya`, `Mavshi`, `Chulat Bhau`) + user-selectable relationship dialect.
4. **Validation Experiments**
   - Measure **W4 retention**, **proposal approval rate**, **elder link open/reply rate** across 25–50 families.
   - Run **Van Door pricing test** (`₹149/mo` / `₹1,199/yr` *Family Plus* vs `$6/mo` / `$49/yr`).

**Exit Gate:** ≥40% W4 family retention in concierge cohort + ≥10% paid intent among retained families.

---

## Days 61–90: Paid Tier, Shared Care & Sustainable Growth

**Goal:** Monetize the highest-value loop and start scalable B2C + B2B2C acquisition.

1. **Shared Co-Caregiver Circle (Paid Tier Core — P2)**
   - Invite 1–3 siblings/spouses to collaborate on *specific* aging parents' memories, dates & gentle reminders (strictly opt-in per relative; private notes remain private!).
2. **Billing & Subscriptions (P2)**
   - Razorpay (UPI AutoPay / cards for India) + Stripe (diaspora USD/GBP/CAD).
   - Enforce Free (`5` relatives, `3` voice notes/mo, `2` elder links/mo) vs *Family Plus* limits transparently.
3. **More Regional Packs & Keepsake Foundations (P2/P3)**
   - Tamil, Bengali, Gujarati kinship packs + public read-only **Indian Rishta Calculator** SEO micro-tool.
   - Quarterly *"Little Things"* printable PDF memory export.
4. **First 3 Senior-Living / Elder-Care Pilots (B2B2C)**
   - Run 90-day pilots with 2–3 communities in Pune/Bengaluru/Mumbai using the outreach templates in [MARKETING_ASSETS.md](MARKETING_ASSETS.md).

**Exit Gate:** First 25–50 paying families OR 1 signed B2B2C pilot letter of intent.
