> **Archived document (historical snapshot).** Superseded by [PRODUCT_OVERVIEW.md](../PRODUCT_OVERVIEW.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Go-To-Market Strategy

**Evidence Rule:** Channel playbooks and funnel hypotheses below are **unvalidated GTM hypotheses** until measured in live experiments (defined in [PRICING_AND_BUSINESS_MODEL.md](PRICING_AND_BUSINESS_MODEL.md)). Zero fabricated conversion rates or ad ROAS claims.

---

## 1. Brand Positioning & Messaging Architecture

- **Category:** Private Family Relationship Companion *(avoid "Family CRM" — sounds cold/corporate; avoid "Elder Care" — sounds medical/depressing).*
- **Core Promise:** *Show up for the people you love—remembering the little things they mentioned last time.*
- **Tone of Voice:** Warm, grounded, respectful, zero guilt. Never scold users for "not calling Mom enough."

### Recommended Homepage Hero (Replaces Current Jargon-Heavy `/auth` Split)
- **Headline:** *Remember the little things that keep your family close.*
- **Subheadline:** *A private space to jot a 30-second note after calling home, get gentle context before your next call, and send one-tap voice greetings to parents and grandparents—no app download or login needed for them.*
- **Primary CTA:** *Start your private family space* *(free for up to 5 relatives)*
- **Secondary CTA:** *See how it works (60-sec preview)* *(shows interactive Prep Card + Elder View mockup BEFORE asking for signup)*
- **Trust Micro-copy:** *No ads · No guilt streaks · You approve every memory · Delete everything anytime*

### Recommended Landing Page Sections (Separate `/` Marketing Page from `/auth`)
1. **Hero + visual phone/desktop preview** (Prep Card next to mobile Elder Link).
2. **The 3-step loop:** *Before you call → After you hang up → Share a warm note with elders.*
3. **See an Elder Link in action** (interactive playable audio sample in Hindi/Marathi/English — zero signup required!).
4. **Built for Indian families** (honest about Hinglish/Hindi/Marathi voice notes + regional kinship customization coming).
5. **Privacy promise in plain English** (links to Privacy Policy, Terms, data deletion, and *why AI never guesses or auto-saves*).
6. **Simple transparent pricing** (Free tier vs Family Plus).
7. **FAQ** (What if my parents don't use smartphones well? Do you record my phone calls? How is data deleted? Can I share with siblings?).

---

## 2. Three Distinct Marketing Angles (No Guilt / No Fear)

| Angle | Target Segment | Core Hook | Why It Works Without Guilt |
| :--- | :--- | :--- | :--- |
| **A. "Better Conversations, Not More Obligation"** | Busy adult children (25–42) in metros or abroad | *"Skip 'aur sab theek hai?' — remember the doctor visit, the book, and the garden story."* | Focuses on joy and warmth of deeper calls rather than shame about call frequency. |
| **B. "Zero-App Warmth for Grandparents"** | Adult children + grandchildren wanting to delight elders | *"Send Dadi a big-text voice greeting on WhatsApp. She taps one button to listen and reply—no passwords, no app install."* | Tangible "aha!" shareable moment; built-in viral loop via WhatsApp. |
| **C. "Private Family Memory Vault"** | Family organisers / caregivers (32–55) managing multiple elders | *"One calm place for parents' meds preferences, birthdays, call notes, and important updates—never buried in group chats."* | Concrete utility worth paying for repeatedly. |

---

## 3. Acquisition Channels (Ranked by Early-Stage ROI Hypothesis)

### Tier 1 — High-Signal, Low-Cost (Months 1–3)
1. **WhatsApp Elder Link Viral Loop (Product-Led):**
   - Every time an adult child sends a greeting link, the elder sees a subtle, tasteful footer: *"Sent warmly via Aangan"* (optional subtle link on the sender's confirmation or reply notification—never intrusive ads on the elder's card!).
   - Better loop: **Sibling co-caregiver invite** *(once built — P1)*: *"Share Rajesh's updates with your sister?"*
2. **Short-Form Authentic Video (Instagram Reels / YouTube Shorts):**
   - Founder-led demos showing a **real 15-second Hinglish voice note → clean memory card → Hindi Bulbul voice greeting on a phone**. High visual contrast vs. generic AI SaaS demos.
3. **NRI / Metro Diaspora Communities:**
   - Reddit (`r/india`, `r/bangalore`, `r/nri`, `r/AskIndia`), curated WhatsApp alumni groups, and LinkedIn posts about *building thoughtful tech for aging Indian parents without manipulation*.

### Tier 2 — Partnerships (Months 3–6)
1. **Senior-Living Communities & Retirement Homes** (e.g., Ashiana, Columbia Pacific / Serene, Antara, Primus): offer Aangan as a branded *Resident Family Greeting* perk.
2. **Complementary Elder-Care Platforms** (e.g., Khyaal, Emoha, Goodfellows — non-competing software vs. physical/community): white-label or affiliate greeting/memory layer for adult-child buyers.
3. **Family Therapists, Geriatric Counsellors & NRI Relocation Advisers:** gentle tool recommended to clients navigating long-distance family care.
4. **Podcasts & YouTube Channels** covering Indian parenting, NRI life, emotional wellbeing, and personal organization.

### Tier 3 — Search / SEO (Months 4–9)
Target **long-tail high-intent queries** (NOT broad "family tree" against FamilySearch!):
- *"app to remember to call parents"*
- *"how to stay close to aging parents living abroad India"*
- *"simple greeting link for elderly grandparents no app"*
- *"private personal CRM for family alternatives to Monica"*
- *"remembering family medical and life updates without WhatsApp chaos"*
- Interactive free micro-tool: **Indian Rishta Calculator** (once regional packs — Marathi, Tamil, Telugu, Bengali — are added!).

---

## 4. Onboarding, Activation & Churn Prevention

### Fix Before Spending ₹1 on Acquisition
1. **Remove email-confirm friction on signup** or configure custom SMTP (Resend/Postmark) — **Supabase's default 2 emails/hour rate limit returned `HTTP 429` during our live QA!**
2. **Add "Continue with Google" (OAuth)** and **"Forgot password?"** recovery.
3. **Separate Marketing `/` from `/auth`**, and move **Sign in** above the mobile fold.
4. **First-run activation path (under 60 seconds):**
   - Ask for **1 person you want to call this week** (name + what you call them + optional birthday/topic) — *don't force a 10-person family tree!*
   - Prompt **1 quick note** (typed or 15s voice) → show instant approval card → offer *"Send them a warm voice greeting?"*

### Retention & Anti-Churn Loops
- **External reminder trigger (CRITICAL GAP):** Right now reminders are **in-app only** — if you forget to open Aangan, you miss the reminder! Adding **opt-in Email / Web Push / WhatsApp reminder digest** (e.g., Sunday 10 AM: *"2 gentle nudges for today"*) is the #1 retention unlock.
- **Anti-guilt pause/snooze:** Easy *"Busy week — pause until Sunday"* prevents users from abandoning or uninstalling out of shame.
- **Quarterly "Little Things" Recap:** Calm private summary (*"12 moments you kept about Maa & Papa this season"*) reinforcing emotional ROI right before annual renewal.
- **Data export (JSON / printable PDF):** Paradoxically *increases* retention and trust—people stay where they don't feel trapped.

---

## 5. Sales Strategy (Consumer PLG + B2B2C Partnerships)

- **Consumer Motion:** Pure Product-Led Growth (PLG) — zero sales team. Free tier proves value on 1–5 close relatives; paid upgrade unlocks unlimited relatives, full voice transcription quota, regional TTS greetings, shared co-caregiver circle, and printable memory books (later).
- **Partnership Motion (B2B2C):** Warm founder-led outreach to **20 senior-living communities & elder-care operators** in Pune, Bengaluru, Mumbai, NCR, and Chennai, pitching a **90-day pilot** with zero hardware cost (links open on residents' existing Android phones).
