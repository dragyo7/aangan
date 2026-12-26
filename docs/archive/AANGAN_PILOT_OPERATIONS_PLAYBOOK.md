> **Archived document (historical snapshot).** Superseded by [ROADMAP.md](../ROADMAP.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Controlled Family Pilot Operations Playbook

**Cohort:** `10–15` consenting families · **Duration:** `2–4` weeks
**North-Star Metric:** **Meaningful reconnections per active family per month** *(zero streaks, guilt notifications, or pressure scores).*

---

## 1. Recruitment & Consent
- **Ideal participants:** Adult children living in a different city/country from parents or grandparents, multilingual Indian households (EN/HI/MR/Hinglish), plus 1–2 family organisers.
- **Exclude from Pilot 1:** Anyone needing medical alerting, emergency monitoring, or formal enterprise/HIPAA/DPDP compliance certifications.
- **Written consent before signup:**
  1. Share `/privacy` and `/terms` (pilot drafts).
  2. Explicitly state: voice clips are opt-in (≤30s, RAM-only, never stored), AI only *proposes* memories for user approval, and participants should avoid typing OTPs/passwords/bank/Aadhaar numbers.
  3. Confirm right to export (`Settings → Download JSON`) and delete (`Settings → Delete my data`) anytime.

---

## 2. Guided Onboarding (`10 min` call or self-serve)
1. Sign up & confirm email (after custom SMTP is enabled).
2. Add **3–5 close relatives** (start with parents/grandparents/siblings — skip `[DEMO]` if using real names).
3. Connect parent/spouse/sibling edges on `/tree`; verify deterministic kinship labels (adjust `relationship_override` if preferred).
4. Set **1–2 gentle recurring reminders** (e.g., Sunday evening call).
5. Capture **1 post-call note** (typed or ≤30s voice) → review AI proposal → approve/edit/reject.
6. Create **1 elder link** and test opening on the grandparent's phone via WhatsApp (verify `Listen` and 1-tap reply).

---

## 3. Support, Feedback & Incident Escalation
- **Feedback cadence:** Quick 2-minute check-in at **Day 3**, **Week 1**, **Week 2**, and **Week 4 exit interview** (no automated guilt nudges).
- **Support channel:** Dedicated pilot contact email/WhatsApp group (never ask users to send screenshots containing private family notes or passwords).
- **Severity SLAs:**
  - **P0 (data exposure, cross-family leak, broken auth/deletion):** Immediately revoke affected link(s), promote rollback deployment `dpl_2HScHFVcP2ncbCDftmigkWp8QEdj` in Vercel, pause new invites, investigate root cause.
  - **P1 (AI/voice outage, email bounce spike):** Confirm graceful text-only fallback works; notify affected pilot families calmly.
  - **P2 (kinship nuance, translation, UI friction):** Log in issue tracker for next sprint.

---

## 4. Tracking Sheet Template *(Do Not Invent Results)*

| Family ID (Anon) | Onboarded? | 1st Relative Added | 1st Note Captured | Proposals Reviewed | Meaningful Reconnections (W1–W4) | Elder Link Tapped? | AI Edits / Rejects | Privacy Concerns? | Exit Status |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `PILOT-01` .. `PILOT-15` | — | — | — | — | — | — | — | — | Pending |

## 5. Exit & Deletion
At pilot end, offer every family the choice to: (a) stay in the private cohort, (b) download their JSON export (`Settings → Download JSON`), or (c) permanently delete all data (`Settings → Delete my data → DELETE`, plus admin removal of the Supabase `auth.users` row if requested).
