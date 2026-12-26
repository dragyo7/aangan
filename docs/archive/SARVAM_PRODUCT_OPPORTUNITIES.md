> **Archived document (historical snapshot).** Superseded by [ROADMAP.md](../ROADMAP.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Sarvam AI Product Opportunities

**Audit Date:** 2026-12-25
*Baseline strategy note from `9038cc0` (`hi-IN` & `en-IN` speaker mapping and TTS caching have since landed in `219e18a`; 9 regional speakers remain open).*
**Guiding Filter:** Recommend Sarvam capabilities **only** where they materially strengthen Aangan's core job (*"help busy families remember the little things and stay warmly connected across generations and languages"*). Explicitly reject API-driven feature bloat.

---

## 1. High-Value Opportunities (Build / Validate Next)

### 1.1 Sender Voice Preview & Language-Matched Elder Voices (`bulbul:v4-flash`)
- **Classification:** Recommended improvement (wires existing unused `POST /api/v1/voice/synthesize` + fixes speaker gap)
- **Customer Problem:** When creating an elder link in Marathi, Tamil, Telugu, or Bengali, the family member cannot hear how it sounds, and today `sarvam_tts_speaker` is hardcoded to `"kavya_hi_conversational"` (`backend/app/config.py:41`). Hearing a mismatched Hindi accent read Marathi/Tamil hurts trust with grandparents.
- **Proposed Solution:**
  1. Map all 11 supported languages (`_ALLOWED_TTS_LANGUAGES`, `sarvam.py:37–39`) to verified native Sarvam speakers.
  2. Wire the existing `POST /api/v1/voice/synthesize` button into the elder-link modal as **"Preview voice"** before sending on WhatsApp.
  3. Cache the generated audio so the elder's first tap is instant and re-taps cost ₹0.
- **Why Sarvam Excels:** Strong Indic prosody and calmer pace (`pace=0.92`) outperform inconsistent Android/browser `speechSynthesis` voices.
- **Metric to Validate:** % of elder links where the elder taps "Listen" and leaves a quick reply.

### 1.2 Language-Aware Memory Capture & Original-Script Fidelity (`sarvam-105b` + `saaras:v4`)
- **Classification:** Recommended improvement
- **Customer Problem:** Right now `sarvam.py:258` forces all extracted memories into English, even when the user speaks or types in Marathi, Hindi, or Hinglish. Indian family warmth often lives in exact phrases (*"सकाळी गरम पाणी पितात"*, *"diwali la gaon jana hai"*).
- **Proposed Solution:**
  - Keep memory proposals in the **note's source language by default** (or offer a single user preference: *"Keep memories in my language / Summarize in English"*).
  - Test `saaras:v4` on **real** Hindi, Marathi, and Hinglish code-switched mobile recordings (current live check only tested synthetic/probe audio — **Untested assumption**).
  - Add a one-tap inline hint: *"Speak naturally in Hindi, Marathi, Hinglish, or English."*
- **Why Not Translate Everything Automatically:** Auto-translating every note risks corrupting kinship terms (*Aaji*, *Mausi*, *Kaka*) and flattening emotional nuance.

### 1.3 Voice-First Elder Replies (Short ≤15s Audio Reply on Elder Link)
- **Classification:** Recommended improvement *(Phase 2 — validate after pilot)*
- **Customer Problem:** Low-digital-literacy grandparents often struggle to type replies on small Android keyboards. Today they only have 3 quick tap buttons + a text box (`ElderViewPage.tsx`).
- **Proposed Solution:** Optional **single-button "Tap to reply by voice (≤15s)"** on the elder link page:
  - Uses explicit consent prompt in large native script.
  - Transcribes via `saaras:v4` into the family member's timeline (discarding raw audio immediately, preserving Aangan's zero-audio-retention privacy promise).
  - **Only build if pilot elders ask for more than the 3 one-tap buttons** — keep the elder screen ruthlessly uncluttered.
- **Cost Estimate *(Assumption)*:** 15s clip = `~₹0.12` per reply via `saaras:v4` PAYG.

### 1.4 Language-Aware Conversation Prep Cards (`sarvam-105b`)
- **Classification:** Recommended improvement
- **Customer Problem:** Some adult children speak English professionally but prefer talking to grandparents in Hindi/Marathi — seeing English prompts right before dialing creates slight friction.
- **Proposed Solution:** Add an optional prompt-language hint (matching the relative's `preferred_language`, e.g., warm Hinglish/Hindi/Marathi starter lines) **while strictly keeping `basis` grounded in verified approved memories**.
- **Risk Guardrail:** Never allow starters to invent facts or switch kinship labels — inject the deterministic kinship label from `backend/app/kinship/`.

### 1.5 Opt-In Greeting Translation with Original Text Preserved (`sarvam-translate:v1`)
- **Classification:** Recommended improvement *(Conditional — only if keeping `/voice/translate`)*
- **Customer Problem:** Distant family members (e.g., grandchild raised abroad typing in English) want to send a warm elder-link greeting in Marathi/Hindi script so grandparents can read and hear it naturally.
- **Proposed Solution:** Inside the **Create Elder Link** modal only, offer a single opt-in button: **"Draft in Marathi / Hindi"** powered by `POST /api/v1/voice/translate`.
  - Always show **both** the original English message and the translated draft side-by-side for user editing before creating the link.
  - Prompt/post-check to preserve proper names and kinship terms.
  - If we don't ship this button, **delete `POST /api/v1/voice/translate`** and remove `Translation` from `SettingsPage.tsx:126` so there is zero dead surface area.

---

## 2. Opportunities to Defer or Explicitly Skip

| Idea | Decision | Honest Reason |
| :--- | :---: | :--- |
| **Multilingual Semantic / Vector Memory Search** | **Defer** | Typical families have 10–150 approved memories per relative — SQL `ILIKE` + category filtering covers 95%+ of real needs cleanly. Adding embeddings/FAISS/pgvector before families cross hundreds of notes is premature complexity (YAGNI). |
| **Real-Time Voice-Agent AI Calling / Automated Check-Ins** | **Skip** | Destroys Aangan's core trust thesis (*real humans calling family*). An AI calling Grandma instead of her children undermines the product's emotional purpose and costs **₹3.50/min** (bundle rate) vs ₹0.49/min STT. |
| **Voice-First Full Onboarding Wizard** | **Defer** | Building a family tree requires structured edges, cycle prevention, and disambiguation. Form/guided selection is faster and far less error-prone; consider voice dictation only for free-text notes. |
| **Instant Voice Cloning (Family Member Voice)** | **Skip** | High consent, deepfake/impersonation, and regulatory risk for minimal pilot gain. Use clean, honest native-language `bulbul:v4-flash` personas labeled clearly as AI voice playback. |
| **Document Translation API / Long PDF Ingestion** | **Skip** | Outside Aangan's core relationship-companion workflow (and costs ₹5.00/1k chars). |
| **LLM-Based Kinship Inference** | **Never** | Violates `AGENTS.md` invariant. `backend/app/kinship/` MUST remain 100% deterministic, zero-LLM, and auditable. |
| **Always-On Call Recording / Full-Call Summarization** | **Skip** | Severe privacy, two-party consent, and storage-liability risks. Keep the MVP cap of **30-second voluntary post-call reflections**. |

---

## 3. Recommended Sequencing (Aligned with Product Validation)

1. **Before Public Launch (Now):** Fix P0/P1 audit items — post-LLM secret filter, immutable elder-link TTS caching, language-matched `bulbul:v4-flash` speaker map, shared `httpx.AsyncClient` + shorter timeouts, and LLM endpoint rate limits.
2. **During 2–4 Week Family Pilot:** Measure real HI/MR/Hinglish `saaras:v4` accuracy (editing distance between `original_transcript` and saved `content`), elder TTS tap rates, and whether users want native-language memory proposals.
3. **Post-Pilot (Only If Validated by Real Usage):** Wire sender TTS voice preview + opt-in elder-link greeting translation (preserving original text), and optionally test ≤15s voice replies for elders who struggle to type.
