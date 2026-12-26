> **Archived document (historical snapshot).** Superseded by [PRODUCT_OVERVIEW.md](../PRODUCT_OVERVIEW.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Customer Research & Problem Validation

**Date:** 2026-12-25
**Target Inspected:** `https://dragyo7-aangan.vercel.app` (`a3234cb`)
**Methodological Honesty Rule:** **Zero fabricated customer interviews, surveys, NPS scores, or market statistics.** Everything below is tagged strictly as:
- **[EVIDENCE]** — directly observed in live testing, code inspection, or public competitor data (`2026-12-25`).
- **[HYPOTHESIS]** — reasoned product belief that **must** be validated with 20–30 real families.
- **[ASSUMPTION]** — operating constraint accepted for planning purposes.

---

## 1. The Painful Problem — Is It Real and Frequent Enough?

- **[HYPOTHESIS]** Adult children living away from parents (metro migration & NRI diaspora) *want* to stay meaningfully close, but experience two compounding friction points:
  1. **Context loss between calls:** Important details (physiotherapy progress, medication changes, upcoming festivals, a grandchild's exam, favorite books/flowers) scatter across memory and chaotic WhatsApp threads. Calls default to shallow status checks (*"khana khaya? sab theek?"*).
  2. **The elder digital gap:** Grandparents and older parents often struggle with English-heavy apps, tiny buttons, logins, OTPs, and app updates.
- **[HYPOTHESIS — Critical Risk!]** Is this painful *frequently enough* to earn a dedicated standalone app? **Uncertain.** Phone calls to parents happen **weekly to biweekly** for most busy adults—lower frequency than messaging (daily) or work calendars (daily). Unless Aangan **pushes** calm reminders *outside* the app (email / WhatsApp / Web Push) or owns a shared sibling care ritual, users will **forget to open it** after Week 2.

---

## 2. Current Alternatives & Switching Costs

| Alternative | Cost | Why People Use It Today | Where It Breaks | Switching Barrier |
| :--- | :---: | :--- | :--- | :--- |
| **WhatsApp + mental memory** | ₹0 | Already open daily; voice notes & family groups | Updates buried under forwards/memes; no pre-call card; no structured memory | **Very high** — zero effort beats opening a second app |
| **Phone Calendar / Reminders** | ₹0 | OS-level push notifications actually fire | Zero context, no kinship, no elder link, feels transactional | High — **Aangan lacks OS/email push today!** |
| **Apple / Google Contacts Notes** | ₹0 | Built-in, private, offline | No voice transcription, no memory proposals, no family tree, no elder reply | Medium |
| **Monica CRM / Dex / Fabriq** | $0–$12/mo | Purpose-built personal relationship trackers | Western/corporate tone; zero Indian languages or zero-login elder TTS link | Low for Indian families |
| **Emoha / Anvayaa / Goodfellows** | ₹1,999–₹8,500/mo | Real physical care & emergencies | Overkill & expensive when parents are healthy/independent | Not direct competitors |

---

## 3. What Creates Recurring Value?

1. **[HYPOTHESIS — Strongest Wedge]** The **Pre-Call Preparation Card** (when paired with an **external reminder ping**). Value triggers right before dialing: *"Oh right, ask Dadi about her marigold pots and eye checkup!"*
2. **[HYPOTHESIS — Highest Delight]** The **Zero-Login Elder Voice Link**. One-tap Hindi/Marathi/English voice greeting + `"Please call me"` reply produces immediate emotional reward with zero onboarding friction for the elder.
3. **[HYPOTHESIS — High Paid Value]** **Shared Co-Caregiver Notes** *(not yet built)* — siblings/spouses coordinating around aging parents without losing doctor/life details inside noisy group chats.

---

## 4. What Makes People Trust vs. Distrust Aangan?

### Trust Builders **[EVIDENCE]**
- Manual approval gate before any AI proposal enters a relative's profile (`sarvam-105b` passed all 6 hostile probes in `research/qa_results.json`, including Marathi negation and OTP/Aadhaar stripping).
- Source-note provenance (`Inspect source note` expands exact original text).
- One-tap **Delete my data** (`DELETE /api/v1/auth/me`) verified live on production.
- No guilt streaks, no ads, no scraping of contacts/WhatsApp/email.
- Scoped, expiring, instantly revocable elder links (`HTTP 410` mid-session verified).

### Trust Killers **[EVIDENCE from live browser audit]**
1. **Zero Privacy Policy / Terms / Contact links** on `/auth` — asking for intimate family details & elders' info with zero legal transparency kills trust immediately.
2. **No product preview or "How it works"** before demanding name, email, and password.
3. **Engineering jargon** (`"Deterministic"`, `"propose memories"`, `"Expiring, revocable"`) feels like a developer tool rather than a warm family home.
4. **No `"Forgot password?"`** recovery path on Sign in.
5. **No data export (JSON/PDF)** yet — privacy-conscious users hesitate to invest months of notes without an exit ramp.

---

## 5. Why Would People Uninstall or Abandon?

1. **[EVIDENCE]** **In-app-only reminders:** Without email/push/WhatsApp nudges, forgetting to open the app once breaks the habit permanently.
2. **[EVIDENCE]** **Cross-region slowness (`2.8s–8.5s` on Vercel `iad1` → Supabase `ap-south-1`):** Feeling sluggish after a quick call kills the *"20-second post-call note"* promise!
3. **[EVIDENCE]** **Signup friction:** Supabase default email rate limit returned **`HTTP 429`** on the 2nd signup in our live QA, and email-confirm blocks immediate exploration without a clear preview/OAuth path.
4. **[HYPOTHESIS]** **North-Indian kinship mismatch:** Calling a Marathi grandmother *"Dadi ji"* instead of *"Aaji"* or a Tamil uncle *"Chacha ji"* instead of *"Chithappa"* feels tone-deaf.
5. **[HYPOTHESIS]** **Uncached prep-card latency (`4.9s–5.2s`)** on every single revisit to a relative's profile.

---

## 6. Willingness to Pay (Hypotheses Only)

- **[HYPOTHESIS]** Most casual users will **not** pay just for reminders or a family tree (Calendar and FamilySearch are free).
- **[HYPOTHESIS]** Users **will** consider paying **₹149/mo (₹1,199/yr)** in India or **$6/mo ($49/yr)** globally for **three combined values**:
  1. Effortless **multilingual voice capture** (Hindi/Marathi/Hinglish/regional) turning 30s post-call thoughts into clean approved memories.
  2. **Unlimited zero-login voice greetings** (`bulbul:v4-flash`) for elders across languages.
  3. **Shared private sibling/spouse circle** *(to be built)* + **PDF/printable memory keepsake**.
- **Must validate** with the 25-family Concierge Cohort and Van Door pricing test defined in [PRICING_AND_BUSINESS_MODEL.md](PRICING_AND_BUSINESS_MODEL.md).
