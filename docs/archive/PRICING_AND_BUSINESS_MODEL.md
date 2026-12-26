> **Archived document (historical snapshot).** Superseded by [PRODUCT_OVERVIEW.md](../PRODUCT_OVERVIEW.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Pricing, Unit Economics & Business Model

**Evidence Rule:** Infrastructure/AI unit costs below use **verified 2026 Sarvam AI published INR rates** (`sarvam.ai`, fetched 2026-12-25). Pricing tiers and conversion/retention numbers are **explicit hypotheses to test**, NOT validated revenue forecasts.

---

## 1. Verified AI Inference Cost Per Active Family (India — INR)

### Verified Sarvam AI Published Rates (Excl. GST)
- **`sarvam-105b` (LLM):** ₹10.00 / 1M input tokens · ₹25.00 / 1M output tokens
- **`saaras:v4` (STT):** ~₹0.49 / minute (PAYG; ~₹0.38/min at scale)
- **`bulbul:v4-flash` (TTS):** ₹2.00 / 1,000 characters (PAYG; down to ₹1.60/1k at scale)

### Monthly Usage Estimate — Typical Active Family *(Assumption: 12 calls/mo, 8 voice notes @ 30s, 12 LLM extractions, 24 prep-card loads, 6 elder TTS greetings @ 160 chars)*

| Workload | Volume / Month | Calculation | Est. Cost (INR/mo) |
| :--- | :--- | :--- | :---: |
| Voice STT (`saaras:v4`) | 4.0 min (`8 × 30s`) | `4.0 × ₹0.49` | **₹1.96** |
| Memory Extraction (`sarvam-105b`) | ~4,800 in + ~1,800 out tokens | `0.0048×10 + 0.0018×25` | **₹0.09** |
| Prep-Card Starters (`sarvam-105b`) | ~9,600 in + ~3,600 out tokens *(uncached!)* | `0.0096×10 + 0.0036×25` | **₹0.19** |
| Elder TTS (`bulbul:v4-flash`) | 960 chars (`6 × 160`) | `0.96 × ₹2.00` | **₹1.92** |
| Translation (`sarvam-translate:v1`) | ~1,000 chars *(light use)* | *Est. comparable to light API call* | **~₹0.25** *(assumption)* |
| **Total AI Cost (Active Family/mo)** | — | — | **~₹4.41 / mo (~$0.05/mo)** |

**⚠️ Important Margin Risk — Uncached Abuse & TTS Replay!**
- Notice **Elder TTS** (`₹1.92/mo` above) and **STT** drive **~88%** of variable AI cost!
- Right now, `POST /elder-links/public/{token}/tts` calls Bulbul **fresh on every tap of "Listen"**—if Dadi replays a 400-char greeting 10 times, that single greeting costs **₹8.00**! Caching generated audio bytes briefly per `(link_id, language_code)` cuts TTS cost by **70–90%**!
- Likewise, caching `prep-card` starters until memories/dates/notes change cuts redundant LLM calls by **~80%** AND removes `650–2,000ms` latency per profile load.

### Fixed / Hosting Infrastructure Cost (Early Stage Assumption)
- **Supabase Pro** (~$25/mo ≈ ₹2,150/mo) + **Vercel Pro** ($20/mo ≈ ₹1,700/mo) + custom SMTP (Resend free/starter ≈ ₹0–₹1,700/mo) ≈ **₹3,850–₹5,550/mo** fixed baseline covering hundreds of active families cleanly (excluding high media storage, since Aangan does **not** persist voice audio!).
- **Gross Margin Hypothesis at ₹199/mo paid:** Variable AI (~₹5–₹12/mo with conservative 2× buffer) + GST/payment fees (Razorpay ~2% ≈ ₹4 + 18% GST net) leaves **~75–85% contribution margin before fixed hosting & CAC**.

---

## 2. Competitive Pricing Anchor Summary (Verified Dec 2026)
- **India:** Khyaal = ₹0 (fintech monetized), Emoha = ₹1,999+/mo (physical care), Goodfellows = ~₹5,000/mo (in-person), Anvayaa = ₹82k–₹104k/yr.
- **Global:** Cozi Gold = $39/yr, Fabriq = ~$5–$10/mo, Monica Cloud = ~$9/mo ($90/yr), Dex = ~$12/mo annual, Storyworth / Remento = $69–$99/yr (with printed hardcover).

**Key Pricing Lesson:**
- **₹0–₹199/mo** (India) and **$5–$9/mo or $49–$69/yr** (Global/NRI) sits squarely in the **"affordable digital peace-of-mind"** band—far below physical elder care (₹2,000–₹5,000/mo), and competitive with Cozi/Monica/Fabriq.
- **Annual pricing converts better for family gifting** (think Diwali / Mother's Day / Father's Day / NRI gift-to-self).

---

## 3. Recommended Pricing Structure (Hypothesis to Validate)

| Tier | India Price (INR) | Diaspora / Global (USD) | Includes | Why It Converts |
| :--- | :---: | :---: | :--- | :--- |
| **Free (Courtyard)** | **₹0** | **$0** | Up to **5 relatives**, unlimited typed notes, manual memories, basic reminders, **3 voice notes/mo**, **2 elder links/mo** (device TTS fallback + 1 Bulbul preview), full data export & delete | Generous enough to feel real value with Mom, Dad & grandparents—zero ads, zero data selling. |
| **Family Plus** | **₹149/mo** or **₹1,199/yr** *(~₹100/mo)* | **$6/mo** or **$49/yr** | **Unlimited relatives**, **60 voice notes/mo** (Sarvam STT + 105B extraction), **unlimited Elder Links w/ Bulbul voice playback**, **2–3 co-caregiver invites** (siblings/spouse sharing one circle), **Email/Push reminder digests**, **PDF Memory Export / Seasonal Recap** | Unlocks the true "shared family & elder voice" job without feeling greedy. |
| **Keepsake / Gift Add-on** *(Phase 3)* | **₹1,499–₹2,499 one-time** | **$49–$79 one-time** | Annual **printed hardcover family memory book** curated from approved memories & dates (analogous to Storyworth/Remento, localized for Indian languages!) | High-margin gifting revenue around Diwali & anniversaries. |
| **B2B2C Senior Community** *(Phase 3)* | **₹35–₹75 / resident / mo** *(annual contract)* | Custom | Branded resident greeting links, staff-free setup, bulk onboarding | Predictable recurring revenue + lower CAC than consumer ads. |

### What Should NEVER Be Paywalled
- Exporting or deleting your own family data.
- Privacy / security / link revocation controls.
- Manual approval before AI saves a memory.

---

## 4. North-Star Metric & Business KPI Framework

### North-Star Metric
> **Meaningful Remembered Loops / Month** *(weekly active families completing ≥1 full cycle: Reminder or Prep Card opened → Note saved → ≥1 Memory approved OR Elder Link opened & replied).*
*(Why NOT "Daily Active Users" or "Calls logged"? Because healthy family relationships aren't daily doom-scrolling—a child who calls home thoughtfully every Sunday and remembers what matters is a wildly successful customer!)*

### Core Funnel Metrics
1. **Activation (D1–D7):** % of signups who (a) add ≥1 real (non-`[DEMO]`) relative AND (b) save ≥1 note & approve ≥1 memory *(or send ≥1 elder link that gets opened)*.
2. **Retention:** **W4 & W12 Family Retention** (at least 1 meaningful action in Week 4 and Week 12 — aligned to natural biweekly/monthly family calling rhythms).
3. **Trust & AI Quality:**
   - **Proposal Approval Rate** (`approved / (approved + rejected)`) — measures real `sarvam-105b` usefulness vs. noise.
   - **Edit Distance on Approval** — high edit rate signals extraction tone/accuracy problems.
   - **Zero-fabrication / Negation Incident Rate** — user-reported wrong memory claims.
4. **Referral / Viral Loop:**
   - **Elder Link Open Rate** & **Reply Rate** within 48h.
   - **Co-Caregiver Invite Conversion** (once sibling sharing ships).
5. **Monetization:**
   - Free → Paid conversion by D30/D60.
   - Annual vs. Monthly mix.
   - AI variable cost as % of net revenue (target **<12%**).

---

## 5. Three Low-Cost Validation Experiments (Before Heavy Spend)

| Experiment | Metric / Pass Threshold *(Hypothesis)* | Timeline & Cost |
| :--- | :--- | :--- |
| **1. Concierge Cohort (25 Real Indian Families)** | Recruit 15 metro adult children + 10 NRIs (free 30 days, weekly 10-min check-in). **Pass:** ≥10 families still logging notes/sending links in **Week 4** without founder nudging. | 4 weeks · ~₹500 AI cost |
| **2. "Van Door" Pricing Test** | After D14 active usage, show a real ₹1,199/yr vs ₹149/mo upgrade prompt (UPI/Razorpay checkout intent or waitlist button) for *Family Plus*. **Pass:** ≥10% click-to-pay intent among W4-retained users. | 2 weeks · ₹0 |
| **3. Elder Link Delight Test** | Measure 20 real grandparents (ages 65+) opening a WhatsApp-shared link **unassisted**. **Pass:** ≥75% successfully hear audio AND tap a reply button on the first try. | 2 weeks · ~₹100 TTS cost |
