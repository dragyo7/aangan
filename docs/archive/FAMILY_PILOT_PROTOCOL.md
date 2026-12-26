> **Archived document (historical snapshot).** Superseded by [ROADMAP.md](../ROADMAP.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Real-Family Pilot Protocol (2–4 Week Study)

**Date:** 2026-12-25
**Honesty Rule:** **Zero fabricated interviews, surveys, or PMF claims.** This is an actionable protocol ready to run with real families—not completed study results.

---

## 1. Recruitment Criteria (Target: 20–25 Families)

| Cohort | Count | Criteria | Exclude |
| :--- | :---: | :--- | :--- |
| **A. Metro Adult Children** | 10–12 | Ages 26–42, live in a different Indian city from at least 1 parent/grandparent (58+), call home ≥1×/month, use Android/iOS + WhatsApp | Close friends who won't critique honestly, hackathon judges |
| **B. NRI / Long-Distance** | 5–8 | Ages 28–45, live abroad (different timezone), coordinate calls around weekends | Users needing 24/7 clinical SOS |
| **C. Co-Caregiver / Multilingual** | 5 | Households primarily speaking Hindi, Marathi, Tamil, or Hinglish with 1+ older relative | Anyone unwilling to test optional 30s voice notes |

**Pre-Pilot Gate (DO NOT RECRUIT BEFORE THESE PASS):**
- Custom SMTP configured on hosted Supabase (zero `429` rate limits or bounce warnings).
- Privacy Policy, Terms & Support email live on the app.
- Physical Android QA checklist ([ANDROID_TESTING_CHECKLIST.md](ANDROID_TESTING_CHECKLIST.md)) passed on 2 real devices.
- Vercel region benchmark & latency fix completed (median `/prep-card` < 800ms).

---

## 2. Consent & Privacy Explanation (Read Verbatim Before Onboarding)

> *"Aangan is an early-stage private family companion. Please only add information you are comfortable sharing—do not store passwords, OTPs, Aadhaar/bank numbers, or sensitive medical diagnoses. Optional 30-second voice notes are sent to Sarvam AI (India-hosted) only for transcription and are never stored as audio files. AI only suggests drafts; nothing saves to a profile unless you tap Approve. You can export or permanently delete all your family data anytime in Settings → Delete my data. Participation is voluntary; you may stop anytime with zero pressure."*

- Collect written opt-in (short Google Form / email reply) covering: (1) app usage, (2) optional anonymized telemetry (no note contents ever logged!), (3) optional 20-min exit interview.
- **Consent for Elders:** Adult children must ask the elder's permission before sending an Elder Link or recording anything about them.

---

## 3. Onboarding Script (15 Minutes, Light Touch)
1. **Minutes 0–3:** Share the URL, watch silently without guiding (*"Pretend I'm not here. Open this and create your space."*). Record where they hesitate, scroll, or misclick.
2. **Minutes 3–7:** Ask them to add **1 real relative they plan to call this week** (not the `[DEMO]` family!).
3. **Minutes 7–10:** Ask them to write or speak **1 quick post-call note** (from their last real call) and review/edit/approve or reject the proposed memories.
4. **Minutes 10–13:** Optionally draft a warm greeting **Elder Link** and send it via WhatsApp to a consenting parent/grandparent (or test with their own second phone first).
5. **Minutes 13–15:** Confirm one gentle reminder time for the coming week. Stop nudging—**measure organic return!**

---

## 4. Two-to-Four-Week Testing Plan

| Week | Focus | Minimal Researcher Contact | Key Signal Captured |
| :--- | :--- | :--- | :--- |
| **Week 1** | First real call + note + approval | 1-line check on Day 3 (*"Did anything break?"*) | Signup completion, D7 return, % completing 1st loop |
| **Week 2** | Second call + Elder Link test | None unless bug reported | Organic return, Elder Link open/reply rate, AI proposal edit/reject rate |
| **Week 3** | Habit durability check | Optional 3-question async WhatsApp pulse | Did users remember Aangan **without** push reminders? |
| **Week 4** | Retention & willingness-to-pay | Schedule 20-min exit interview + pricing prompt | W4 retention, Van Door price reaction (`₹1,199/yr` vs `₹149/mo`) |

---

## 5. Metrics & Instrumentation (Privacy-Safe Event Names Only)
Never log note text, relative names, or greeting messages! Log only counts/booleans/IDs:
- `signup_completed`, `first_real_relative_added`
- `note_saved` (`source`: `typed` | `voice`, `language_code`)
- `memory_reviewed` (`action`: `approved` | `edited_approved` | `rejected`)
- `prep_card_opened` (`cache_hit`: bool, `latency_ms`)
- `elder_link_created`, `elder_link_opened`, `elder_link_replied` (`response_type`)
- `reminder_completed`, `reminder_paused`
- `data_deleted`

**Pass Thresholds (Hypotheses — Revise After Cohort 1):**
- **W4 Family Retention:** ≥40% (`≥10 / 25` families active in Week 4 without founder reminder)
- **Proposal Approval Rate:** ≥65% approved (with low rejection for hallucination/negation errors)
- **Elder Link First-Try Success:** ≥75% unassisted open + listen/reply
- **Paid Intent:** ≥10% clicking through `₹1,199/yr` ($49/yr) checkout-intent test

---

## 6. Exit Interview Questions (20 Minutes — Non-Leading!)
1. *"Walk me through the last time you called home. Did Aangan come to mind before or after the call? Why or why not?"*
2. *"What did you use **before** Aangan to remember things about family—and what broke down?"*
3. *"Show me one memory card Aangan suggested. Was anything wrong, awkward, or unhelpful?"*
4. *"If you sent an Elder Link, how did your parent/grandparent actually react? Did they need your help opening it?"*
5. *"What nearly made you stop using or uninstall Aangan?"*
6. *"What feature would make you immediately open Aangan every Sunday?"*
7. *"If Aangan disappeared tomorrow, would you be very disappointed, somewhat disappointed, or not disappointed?"* *(Sean Ellis PMF proxy)*
8. *"At ₹149/month (₹1,199/year) with unlimited voice notes, Bulbul greetings, and sibling sharing—would you pay today, wait, or never pay? What would have to change?"*
