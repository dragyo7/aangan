# Aangan — AI and Sarvam Integration

Aangan uses Sarvam AI behind a provider-independent backend adapter (`backend/app/ai/`). All model calls execute strictly on the backend—never from the browser—and every failure degrades gracefully.

## Integrated Models (`backend/app/ai/sarvam.py`)

| Capability | Endpoint | Default Model ID | Purpose | Fallback When Unavailable |
| :--- | :--- | :--- | :--- | :--- |
| Speech-to-Text (STT) | `POST /speech-to-text` | `saaras:v4` | Transcribe consented <=30s post-call voice notes | Text-only note entry |
| LLM (Structured JSON) | `POST /v2/chat/completions` | `sarvam-105b` | Extract draft memory proposals & conversation starters (`response_format: json_object`) | Deterministic extractive fallback |
| Text-to-Speech (TTS) | `POST /text-to-speech` | `bulbul:v4-flash` | Speak elder greeting messages (`pace=0.92`, `24000 Hz`) | Browser Web Speech fallback |
| Translation | `POST /translate` | `sarvam-translate:v1` | Translate elder greeting drafts into the elder's preferred language | Original greeting text retained |

Model IDs are configurable via environment variables (`SARVAM_STT_MODEL`, `SARVAM_LLM_MODEL`, `SARVAM_TTS_MODEL`, `SARVAM_TRANSLATE_MODEL`).

## Language & Voice Support Status (Accurate as of `3e4ee93`)

Do not assume native TTS quality across all 11 languages listed in `_ALLOWED_TTS_LANGUAGES`. Based strictly on `_VERIFIED_TTS_SPEAKERS_BY_LANG` in `backend/app/ai/sarvam.py`:

| Language | Code | Configured TTS Speaker | Native Speaker Status |
| :--- | :--- | :--- | :--- |
| Hindi | `hi-IN` | `kavya_hi_conversational` | **Verified** in code map (`docs.sarvam.ai` persona ID) |
| English (India) | `en-IN` | `simran_en_customer` | **Verified** in code map (`docs.sarvam.ai` persona ID) |
| Marathi | `mr-IN` | `ishita_mr_conversational` | **Live API verified (2026-12-26)** — returned valid RIFF WAV (`186,728` B, `516 ms`) and exact `saaras:v4` round-trip transcript; human native-speaker listening check on phone speakers still pending |
| Bengali, Tamil, Telugu, Gujarati, Kannada, Malayalam, Punjabi, Odia | `bn-IN`, `ta-IN`, `te-IN`, `gu-IN`, `kn-IN`, `ml-IN`, `pa-IN`, `od-IN` | Falls back to `kavya_hi_conversational` (`default_fallback`) | **Unverified native voice** — override via `SARVAM_TTS_SPEAKERS_JSON` before enabling for native speakers |

**Elder page UI localization (`frontend/src/lib/elderText.ts`):** **10 Indian locales** implemented and unit-tested (`en`, `hi`, `mr`, `gu`, `bn`, `ta`, `te`, `kn`, `ml`, `pa`). Odia (`od-IN`) and unknown codes fall back gracefully to English UI strings until verified native copy is authored.

**Kinship engine (`backend/app/kinship/`):** Zero LLM calls. All family relationship labels are computed deterministically from the user-authored graph.

## Safety Gates

1. **Pre-send credential redaction:** `redact_sensitive_sentences()` (`backend/app/ai/safety.py`) removes sentences containing detected sensitive patterns (passwords, OTP/PIN codes including Devanagari digits and Hindi/Marathi terms, Aadhaar/PAN/IFSC, UPI VPAs, card-like digits, API keys, JWTs, base64/hex encoded secrets) before text is sent to `sarvam-105b` or other models.
2. **Post-LLM filtering:** All model-generated memory proposals and conversation starters pass `filter_memory_proposals()` / `filter_conversation_starters()`, dropping unsafe or prompt-injected text before it can reach the UI or database.
3. **Strict schema validation:** LLM responses are parsed via Pydantic (`_SarvamMemoryItem`, `_SarvamStarterItem`). Whitespace-padded JSON keys are normalized; if all items fail validation, the adapter falls back safely instead of storing malformed records.
4. **Human approval gate:** Every memory proposal enters `public.memories` with `status="pending"` and a `source_note_id`. Nothing becomes an approved profile fact without explicit user approval.
5. **Voice clip validation:** `backend/app/ai/audio.py` inspects uploaded audio containers, requires `consent_given=true`, rejects clips longer than 30.5s when duration is verifiable, and caps unverified-duration uploads at 1 MB.

## Reliability, Caching & Cost Controls

- **Pooled HTTP client:** Lifecycle-managed `httpx.AsyncClient` (`backend/app/ai/client.py`) with per-operation timeouts (`stt: 15s`, `llm: 12s`, `tts: 10s`, `translate: 10s`) and bounded retry (`SARVAM_MAX_RETRIES=1`, safe `Retry-After` parsing).
- **Scoped TTS cache (`backend/app/ai/tts_cache.py`):** Per-key single-flight generation avoids duplicate paid TTS requests for concurrent taps on the same elder greeting. Cached audio is scoped to `owner:<uid>` or `elder_link:<id>` and evicted immediately on revocation or deletion, with a generation guard preventing TOCTOU cache resurrection.
- **Content-addressed prep-card cache (`backend/app/routers/relatives.py`):** 30-minute in-memory TTL cache keyed by SHA-256 of the exact relative label, approved memories, upcoming dates, and recent notes—invalidated automatically whenever any underlying fact changes.
- **Per-user / per-IP rate limits:** `voice:stt` (12/min; 3/min anonymous), `voice:tts` (15/min; 5/min anonymous), `voice:translate` (20/min; 5/min anonymous), `notes:propose` (10/min; 3/min anonymous), `notes:create` (20/min; 6/min anonymous), `demo:seed` (5/min; 2/min anonymous), `elder:tts` (6/min/IP), `elder:stt` (5/min/IP, `<=15s` RAM-only). *Caveat: in-memory per serverless instance.*
- **Starter deduplication:** `generate_conversation_starters()` deduplicates case-insensitive normalized starter text after live testing caught duplicate outputs from `sarvam-105b`.

## Known Limitations

- Live perceptual voice quality (elder comprehension on phone speakers, noisy environments, Marathi `ishita_mr_conversational` pronunciation) is **not tested** on physical hardware yet.
- Sarvam API pricing is external and subject to change; archived cost notes are estimates only. Confirm current rates in the Sarvam billing console.
- Native speaker **listening QA** for `bn-IN`, `ta-IN`, `te-IN`, `gu-IN`, `kn-IN`, `ml-IN`, `pa-IN`, `od-IN` TTS and `mr-IN` `ishita_mr_conversational` on physical phone speakers is **not tested yet** (`elderText.ts` UI labels are localized for 10 locales, while TTS audio voices outside EN/HI/MR still fall back).
- Enabling anonymous Supabase sign-ins now automatically applies tighter `is_anonymous` AI/demo quotas, though CAPTCHA and stale-account cleanup remain recommended before turning it on publicly.
- Offline fallback produces extractive draft memories from the note text rather than semantic paraphrasing.

## Historical Evidence

Earlier integration audits, adversarial tests, remediation details (`SR-01`–`SR-10`), and benchmark notes are preserved in [docs/archive/](archive/README.md).
