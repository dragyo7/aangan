> **Archived document (historical snapshot).** Superseded by [PRODUCT_OVERVIEW.md](../PRODUCT_OVERVIEW.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Product Strategy

**Date:** 2026-12-25
**Note:** Strategic choices below separate **verified product realities** from **hypotheses to test**.

---

## 1. Ideal Customer Profile (ICP)

### Primary ICP — *The Thoughtful Distant Adult Child*
- **Who:** Ages **26–42**, living in a different city (Bengaluru, Mumbai, Pune, Hyderabad, NCR) or abroad (US, UK, Canada, Singapore, Australia, UAE) from parents aged **58–80+**.
- **Situation:** Calls parents 1–4×/month, cares deeply, uses WhatsApp daily, hates corporate CRMs and guilt-inducing habit trackers, comfortable with light privacy-respecting web/mobile tools.
- **Trigger moment:** Hanging up from a call and realizing they forgot to ask about a doctor visit—or watching parents struggle to open a shared app/link.

### Secondary Segments
1. **Family Organiser / Co-Caregiver (Ages 32–55):** Coordinating updates on aging parents with 1–2 siblings; highest **willingness to pay** once sibling sharing ships.
2. **Multilingual Grandparent Households:** Parents/grandparents preferring Hindi, Marathi, Tamil, Bengali, or Hinglish voice notes and big-text zero-login greetings.

### Who Is NOT the Customer
- Casual genealogists hunting 1800s ancestors (use FamilySearch).
- Families needing 24/7 clinical SOS/nursing hardware (use Emoha / Anvayaa).
- Salespeople/founders networking with LinkedIn contacts (use Dex / Clay).

---

## 2. Jobs-To-Be-Done (JTBD)

| Job Statement | Current Hack | Aangan's Better Solution |
| :--- | :--- | :--- |
| *"When I'm about to call my parents after a busy week, help me remember what mattered last time so our call feels warm instead of rushed."* | Searching WhatsApp or guessing | **Prep Card** with approved memories, dates & gentle starters |
| *"Right after I hang up, let me offload a 20-second thought in Hinglish/Marathi before I forget it."* | Never writing it down | **Voice/typed post-call note** → approval-gated memory draft |
| *"When I want to brighten Dadi's day without making her install an app, give me a one-tap greeting she can actually hear and answer."* | WhatsApp text she may squint at | **Zero-login Elder Link** w/ Bulbul TTS + one-tap reply |
| *"Keep my family's private health and life notes safe without AI inventing things or turning family into a social feed."* | Avoiding AI apps entirely | **Approval gate + source provenance + instant delete** |

---

## 3. Core Value Proposition & Category

- **Category:** Private Family Relationship Companion.
- **One-line Value Prop:** *"A quiet private space that helps you remember the little things before you call home—and send one-tap voice greetings elders can open without any app."*

---

## 4. Feature Prioritisation (Impact × Effort × Risk)

| Feature | Impact | Effort | Risk | Decision |
| :--- | :---: | :---: | :---: | :--- |
| **Fix `terminology.py` same-sex spouse bug + broken elder copy** | High | Low | Low | **DO FIRST (P0/P1)** |
| **Custom SMTP + Forgot Password + Local Supabase/Mailpit** | High | Low–Med | Low | **DO FIRST (P0)** |
| **Cache `prep-card` starters + Elder TTS audio + move Vercel to `bom1`** | High | Low | Low | **DO FIRST (P1)** |
| **External reminder delivery (Email digest + Web Push)** | **Very High** | Med | Low | **BUILD NEXT (P1 — #1 retention lever)** |
| **Separate `/` marketing landing page + Privacy/Terms + interactive preview** | High | Med | Low | **BUILD NEXT (P1)** |
| **Fix `390px` mobile overflow + Note edit/delete + Data Export (JSON)** | High | Low–Med | Low | **BUILD NEXT (P1)** |
| **Shared Co-Caregiver Circle (2–3 siblings)** | **Very High** | High | Med | **PHASE 2 (Primary paid upgrade trigger!)** |
| **Regional Kinship Packs (Marathi, Tamil, Bengali, Gujarati)** | Med–High | Med | Low | **PHASE 2 (Differentiation & SEO)** |
| **Printed Annual Keepsake Book (Storyworth-style)** | Med–High | High | Med | **PHASE 3 (High-margin gifting)** |
| **Full Genealogy / DNA / Public Tree** | Low | Very High | High | **DO NOT BUILD** |
| **In-app Calling / Video / Chat** | Low | Very High | High | **DO NOT BUILD (WhatsApp wins)** |
| **AI Companion Pretending to Be Family / Voice Cloning** | Negative | High | Severe | **NEVER BUILD (destroys trust)** |

---

## 5. Features to Remove or De-Emphasize
- **De-emphasize the React Flow Family Tree on Day 1:** It's visually impressive for demos, **but high setup friction for a first-time user.** Lead onboarding with *"Add 1 person you want to call this week"*, NOT *"Build your 3-generation graph."*
- **Remove `"Our Aangan"` hardcoded default** in `Family space name` input (replace with blank placeholder).
- **Remove `"Deterministic"` / `"propose memories"` jargon** from customer-facing UI copy.

---

## 6. Trust, Privacy & AI Transparency Strategy
1. **Explain AI honestly in 1 sentence:** *"We use Sarvam AI (India-hosted models) to transcribe optional 30-second voice notes and suggest drafts. Nothing saves permanently unless you tap Approve."*
2. **Never auto-ingest contacts, WhatsApp, or email.**
3. **Always offer free JSON/PDF export + full deletion** (including self-service `auth.users` deletion via Supabase Edge Function or backend admin key later!).
4. **Publish clear Privacy Policy & Terms** before running paid ads or partnerships.
