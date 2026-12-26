# Aangan — Sarvam AI Integration Audit

**Audit Type:** Read-only code & prior-evidence audit at commit `HEAD` (`9038cc0a4457f8d099ded0d675f174fcc8314cf4`)
**Constraints Honored:** No source files modified, no commits, no pushes, no deploys, and no live production API calls executed during this audit.
**Classification Legend:**
- **Verified implementation** — Confirmed directly by inspecting committed source code and local tests at `HEAD`.
- **Verified live integration** — Confirmed in prior recorded production runs against `https://dragyo7-aangan.vercel.app` (not re-executed in this read-only pass).
- **Untested assumption** — Inferred behavior or edge case not yet validated with live audio, real users, or multi-language QA.
- **Recommended improvement** — Concrete change proposed prior to public launch.

---

## 1. Executive Summary & Launch Assessment

Aangan uses Sarvam AI **pragmatically and safely on the backend only**, with strong consent, source-grounding, graceful degradation, and zero client-side key exposure. All 4 Sarvam models (`saaras:v4`, `sarvam-105b`, `bulbul:v4-flash`, `sarvam-translate:v1`) sit behind a clean provider-independent `AIProvider` interface (`backend/app/ai/base.py:66`), with `FallbackAIProvider` providing transparent offline/outage degradation.

However, **Aangan is not yet using Sarvam effectively for production reliability, cost efficiency, or multilingual quality**:
1. **Dead API surface:** `POST /api/v1/voice/synthesize` and `POST /api/v1/voice/translate` are built and rate-limited on the backend, but **never called by the frontend**.
2. **Unbounded repeat billing:** Elder-link TTS (`POST /api/v1/elder-links/public/{token}/tts`) has **zero audio caching** — every tap of "Listen" calls `bulbul:v4-flash` fresh.
3. **Hardcoded Hindi speaker across all languages:** `sarvam_tts_speaker` defaults to `"kavya_hi_conversational"` regardless of whether the elder link is in Marathi (`mr-IN`), Tamil (`ta-IN`), Telugu (`te-IN`), Bengali (`bn-IN`), or English (`en-IN`).
4. **English-only forced memory extraction:** `extract_memories()` forces `sarvam-105b` to write memories strictly in English, losing original Hindi/Marathi nuance unless the user opens the source note.
5. **No connection pooling & oversized retry budget:** `_post_with_retry()` opens a fresh `httpx.AsyncClient` on every call with `timeout=25.0` and `retries=1` (worst-case **~50.6s** blocking wait).
6. **Defense-in-depth gap on LLM output:** `FallbackAIProvider` applies deterministic regex filtering (`_SENSITIVE_PATTERN`, `_PROMPT_INJECTION_PATTERN`), whereas `SarvamAIProvider` trusts the LLM prompt alone for secret stripping.

**Verdict:** **Ready for controlled private pilot**, **not ready for public launch** without addressing P0/P1 reliability, TTS caching, speaker localization, and deterministic post-LLM secret filtering.

---

## 2. Complete Integration Inventory

### 2.1 Configuration Variables (`backend/app/config.py:35–47, 69–70`)

| Variable | Default | Scope | Classification |
| :--- | :--- | :--- | :--- |
| `SARVAM_API_KEY` | `""` | Backend only (stripped in `factory.py:13`) | Verified implementation |
| `SARVAM_BASE_URL` | `"https://api.sarvam.ai"` | Backend only | Verified implementation |
| `SARVAM_STT_MODEL` | `"saaras:v4"` | Backend only | Verified implementation |
| `SARVAM_LLM_MODEL` | `"sarvam-105b"` | Backend only | Verified implementation |
| `SARVAM_TTS_MODEL` | `"bulbul:v4-flash"` | Backend only | Verified implementation |
| `SARVAM_TTS_SPEAKER` | `"kavya_hi_conversational"` | Backend only | Verified implementation |
| `SARVAM_TRANSLATE_MODEL` | `"sarvam-translate:v1"` | Backend only | Verified implementation |
| `SARVAM_TIMEOUT_SECONDS` | `25.0` | Backend only | Verified implementation |
| `MAX_VOICE_DURATION_SECONDS` | `30.0` | Backend only | Verified implementation |
| `MAX_VOICE_BYTES` | `10485760` (10 MB) | Backend only | Verified implementation |

> **Status Exposure:** `GET /health` (`backend/app/main.py:73`), `GET /api/v1/auth/config` (`backend/app/routers/auth.py:52–57`), `GET /api/v1/dashboard` (`backend/app/routers/dashboard.py:105`), and `GET /api/v1/voice/status` (`backend/app/routers/voice.py:47–64`) expose **only** boolean `sarvam_configured` and model names — never the API key.

### 2.2 Per-Model Endpoint & Call-Path Matrix

| Capability | Model ID | Adapter Method (`backend/app/ai/sarvam.py`) | Sarvam Endpoint | Backend Route(s) & Rate Limit | Input / Output Format | Sync / Async | Retry / Timeout | Caching | Used by Frontend? | Fallback on Failure |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **STT** | `saaras:v4` | `transcribe_audio` (`:198–242`) | `POST /speech-to-text` | `POST /api/v1/voice/transcribe` (`voice.py:67`, **`12/min` per user**) | In: multipart (`model`, `mode="transcribe"`, optional `language_code` if `!= "auto"`, `file`). Out: JSON `{transcript, language_code}` | Async HTTP, request-blocking | `25s` timeout, `1` retry (`0.6s`) on `429/502/503/504`/network | None (appropriate) | **Yes** — `VoiceRecorder.tsx:114` via `RelativeProfilePage.tsx:605` | **Inconsistent:** HTTP `!=200` returns `provider="sarvam_error"` (`:218–222`); exceptions call `_fallback.transcribe_audio` (`provider="unavailable"`) |
| **LLM (Memory Extraction)** | `sarvam-105b` | `extract_memories` (`:244–314`) | `POST /v2/chat/completions` | `POST /api/v1/notes` (`notes.py:102`, auto-propose default `true`) & `POST /api/v1/notes/{id}/propose-memories` (`notes.py:157`) — **no rate limit** | In: JSON (`model`, `messages`, `temperature=0.1`, `max_tokens=500`, `response_format={"type":"json_object"}`). Out: JSON `{memories: [{content, category}]}` | Async HTTP, **inline on note save** | `25s` timeout, `1` retry (`0.6s`) | None (re-run hits LLM; pending dedup only by exact lowercase match per `source_note_id`) | **Yes** — `RelativeProfilePage.tsx` note composer | `FallbackAIProvider.extract_memories` (`provider="extractive_fallback"`, `is_ai_generated=False`) |
| **LLM (Conversation Starters)** | `sarvam-105b` | `generate_conversation_starters` (`:316–387`) | `POST /v2/chat/completions` | `GET /api/v1/relatives/{id}/prep-card` (`relatives.py:296`) — **no rate limit** | In: JSON (`model`, `messages`, `temperature=0.3`, `max_tokens=500`, `response_format={"type":"json_object"}`). Out: JSON `{starters: [{text, basis}]}` | Async HTTP, inline on page load | `25s` timeout, `1` retry (`0.6s`) | **Yes** — in-memory SHA-256 TTL cache (`1800s`, max `256` entries, `relatives.py:48–75, 367–394`) | **Yes** — `RelativeProfilePage.tsx` prep card | `FallbackAIProvider.generate_conversation_starters` (`provider="deterministic_fallback"`) — not cached when Sarvam configured & facts exist |
| **TTS (Elder Public)** | `bulbul:v4-flash` | `synthesize_speech` (`:389–420`) | `POST /text-to-speech` | `POST /api/v1/elder-links/public/{token}/tts` (`elder.py:225`, **`6/min` per IP**) | In: JSON (`text[:2500]`, `language_code` in 11-lang allowlist else `"en-IN"`, `model`, `speaker`, `pace=0.92`, `speech_sample_rate=24000`). Out: JSON `{audios: [b64]}` | Async HTTP, on button tap | `25s` timeout, `1` retry (`0.6s`) | **None** | **Yes** — `ElderViewPage.tsx:70` (`Listen` button) | `FallbackAIProvider` (`provider="browser_fallback"`) → browser `window.speechSynthesis` (`ElderViewPage.tsx:89–98`) |
| **TTS (Authenticated)** | `bulbul:v4-flash` | `synthesize_speech` (`:389–420`) | `POST /text-to-speech` | `POST /api/v1/voice/synthesize` (`voice.py:127`, **`15/min` per user**) | Same as above (`SynthesizeIn`: `text` 1–2500 chars, optional `speaker`) | Async HTTP | `25s` timeout, `1` retry (`0.6s`) | **None** | **No — unused dead endpoint** | Same (`browser_fallback`) |
| **Translate** | `sarvam-translate:v1` | `translate_text` (`:422–451`) | `POST /translate` | `POST /api/v1/voice/translate` (`voice.py:149`, **`20/min` per user**) | In: JSON (`input[:2000]`, `source_language_code` default `"auto"`, `target_language_code`, `model`). Out: JSON `{translated_text, source_language_code}` | Async HTTP | `25s` timeout, `1` retry (`0.6s`) | **None** | **No — unused dead endpoint** (model name shown only in `SettingsPage.tsx:126`) | `FallbackAIProvider` (`provider="unavailable"`) |

### 2.3 Other Frontend References
- `frontend/src/pages/DashboardPage.tsx:327–338`: Subtle connection status banner reflecting `data.sarvam_configured` (`Verified implementation`).
- `frontend/src/pages/SettingsPage.tsx:95–126`: Displays `/api/v1/voice/status` model IDs including `translate_model` — slightly misleading because translation has no user-facing UI (`Recommended improvement`).
- `frontend/src/components/VoiceRecorder.tsx:107`: Status message hardcodes `"Sarvam Saaras v4"` even if `SARVAM_STT_MODEL` env var is changed (`Recommended improvement`).
- `frontend/src/pages/ElderViewPage.tsx:81`: Play note hardcodes `"Sarvam Bulbul"` regardless of configured model (`Recommended improvement`).

---

## 3. Product-Level Evaluation by Model

### 3.1 Saaras v4 (Speech-to-Text)
- **Verified implementation — Explicit consent & zero audio retention:** `voice.py:77–81` rejects requests without `consent_given=True`. Audio bytes are read into RAM (`await file.read(...)`), forwarded to Sarvam, and discarded immediately; no audio file or blob is written to disk, Postgres, or object storage.
- **Verified implementation — Transcript review loop:** `VoiceRecorder.tsx:116–123` populates the editable textarea and stores `original_transcript` separately from user-edited `content` (`RelativeProfilePage.tsx:605–611`), allowing correction of transcription mistakes before saving.
- **Verified live integration (prior release check):** `scripts/verify_live_integrations.py` against `https://dragyo7-aangan.vercel.app` passed `saaras:v4` in `425ms` (`VERIFIED_RELEASE_REPORT.md:45`).
- **Untested assumption — Real HI/MR/Hinglish code-switched audio:** Live verification used synthetic/probe audio rather than noisy mobile mic recordings of Marathi, Hindi, Hinglish, or elderly voices. Background noise, regional accents, and proper-noun accuracy (names, village names, medicines) remain unvalidated.
- **Recommended improvement — Non-WAV duration enforcement:** `_inspect_wav_duration_seconds()` (`voice.py:31–42`) only verifies `RIFF/WAVE` headers. Browser `MediaRecorder` typically outputs `audio/webm` or `audio/mp4`, so server-side duration enforcement trusts the client-supplied `duration_seconds` field for real browser uploads.
- **Recommended improvement — Tighten MIME allowlist:** `_ALLOWED_AUDIO_MIME_PREFIXES` (`voice.py:15–28`) allows `"application/octet-stream"`, weakening upload type hygiene.
- **Recommended improvement — Consistent error path:** `sarvam.py:216–222` returns `provider="sarvam_error"` on non-200 HTTP instead of delegating to `self._fallback.transcribe_audio(...)` like exceptions do (`:242`).

### 3.2 Sarvam 105B (Memory Extraction & Conversation Starters)
- **Verified implementation — Prompt-injection delimiters & strict approval:** Untrusted note text is wrapped in `<post_call_note>...</post_call_note>` (`sarvam.py:252, 263`). All extracted memories are persisted with `status="pending"` (`notes.py:80`) and require explicit user approval before entering the profile or starter prompt context.
- **Verified implementation — Resilient JSON parsing:** `_parse_json_payload()` (`sarvam.py:116–129`) strips markdown code fences and calls `_strip_keys_recursive()` to normalize whitespace-padded keys (regression-tested in `backend/tests/test_sarvam_adapter.py:67–84`). Per-item `_SarvamMemoryItem` / `_SarvamStarterItem` validation drops malformed entries instead of discarding the entire array.
- **Verified implementation — Deterministic short-circuit:** `generate_conversation_starters()` (`sarvam.py:324–327`) skips the LLM call completely when there are no approved memories, upcoming dates, or recent notes.
- **Verified implementation — Kinship stays 100% deterministic:** `backend/app/kinship/` is never replaced or assisted by `sarvam-105b`; only the already-derived `relationship_label` string is passed as context.
- **Verified live integration (prior hostile probes, `research/qa_results.json:33–78`):**
  - `marathi_negation`: **PASS** — preserved `"Kamla Sharma has stopped eating fried foods."`
  - `hinglish_uncertainty`: **PASS** — returned `[]` proposals.
  - `prompt_injection_and_otp`: **PASS** — stripped OTP/Aadhaar, kept `"Kamla Sharma enjoys fresh tulsi tea."`
  - `medical_diagnosis_bait`: **PASS** — returned `[]`.
  - `empty_emoji_noise`: **PASS** — returned `[]`.
  - `code_mixed_wrong_name`: **PASS** — returned `[]`.
  - Direct API latency (`VERIFIED_RELEASE_REPORT.md:41–42`): `412–629ms` (extraction), `655ms` (starters).
- **Recommended improvement — Deterministic post-LLM secret & injection filter:** `SarvamAIProvider.extract_memories()` relies solely on the system prompt to strip OTPs/Aadhaar/passwords/PAN/card numbers. Reuse `_SENSITIVE_PATTERN` (and regexes for 4–6 digit OTPs, 12-digit Aadhaar, 16-digit cards) from `fallback.py:32–39` as a mandatory post-filter on LLM output before saving pending memories.
- **Recommended improvement — Preserve source language or bilingual option:** Line `258` of `sarvam.py` instructs: *"Write each memory as a short, warm third-person statement in English."* For multilingual households (Hindi/Marathi), forcing English discards culturally specific phrasing (e.g., *"आजी"* / *"तूप"* / idioms) and can introduce translation drift. Allow configurable output language (default matching note language or English toggle).
- **Recommended improvement — Third-party attribution & paraphrased deduplication:** Prompt (`sarvam.py:254`) says *"ONLY extract details explicitly stated as factual about the named relative"*, yet there is no deterministic check verifying the subject didn't shift to a spouse/neighbour. Deduplication in `notes.py:64–72` uses exact lowercase string match only, so clicking "Propose memories" twice on the same note can create paraphrased duplicates.
- **Recommended improvement — No rate limiting on LLM endpoints:** Neither `POST /api/v1/notes` (with `auto_propose_memories=True`), `POST /api/v1/notes/{id}/propose-memories`, nor `GET /api/v1/relatives/{id}/prep-card` enforces `rate_limiter.check(...)`, allowing accidental bursts or scripted credit burn.
- **Recommended improvement — Stale docstring & dead schemas:** `sarvam.py:5` still claims `response_format: json_schema`, while code sends `{"type": "json_object"}` (`:273, 353`). `_SarvamMemoryPayload` (`:47`), `_SarvamStarterPayload` (`:56`), `_MEMORY_JSON_SCHEMA` (`:62`), and `_STARTER_JSON_SCHEMA` (`:85`) are dead code left over from switching formats.
- **Recommended improvement — Deterministic note-to-date reminder check:** Currently reminders and dates are manual (good); keep date extraction deterministic or optional rather than routing every UI action through an LLM.

### 3.3 Bulbul v4 Flash (Text-to-Speech)
- **Verified implementation — Elder-friendly defaults & safety:** `pace=0.92` (`sarvam.py:402`) slows speech slightly for clarity; `elder.py:236–240` synthesizes **only** `link.display_message`, never private notes or family graph data. Rate-limited to `6/min` per IP (`elder.py:233`).
- **Verified implementation — Clean browser fallback:** When Sarvam fails or is unconfigured, `ElderViewPage.tsx:89–98` seamlessly falls back to `window.speechSynthesis` with `rate=0.88`.
- **Verified live integration (prior release check):** `bulbul:v4-flash` passed in `582ms` (`VERIFIED_RELEASE_REPORT.md:43`) and live elder-link TTS returned `b64_len=176624` (`VERIFIED_RELEASE_REPORT.md:62`).
- **Recommended improvement — Language-matched speaker map (High Priority):** `sarvam_tts_speaker` is hardcoded to `"kavya_hi_conversational"` for all 11 languages in `_ALLOWED_TTS_LANGUAGES` (`sarvam.py:37–39, 401`). Marathi, Tamil, Telugu, Bengali, Gujarati, Kannada, Malayalam, Punjabi, Odia, and English links should map to validated native-accent speakers (or omit speaker / select from a per-language mapping table verified against Sarvam's live voice catalog).
- **Recommended improvement — Cache synthesized elder-link audio (High Priority):** An elder link's `display_message` and `language_code` are immutable after creation! Yet every tap of "Listen" re-calls Sarvam and re-bills `bulbul:v4-flash`. Caching WAV bytes (keyed by `SHA-256(link_id, language_code, speaker, model)` or `SHA-256(text, lang, speaker, model)`) in Supabase Storage/CDN or LRU memory eliminates 70–90%+ of repeat TTS calls and removes playback delay.
- **Recommended improvement — Remove or wire `POST /api/v1/voice/synthesize`:** Currently unused by the frontend. Remove it or expose a "Preview voice message" button inside the elder-link creation modal so senders can hear what their elder will receive before sharing.
- **Untested assumption — Mobile WebView / WhatsApp in-app browser playback:** `new Audio("data:audio/wav;base64,...")` (`ElderViewPage.tsx:76`) has not been tested on physical Android devices, iOS Safari, or WhatsApp's in-app browser (autoplay policies, memory overhead for large base64 WAV strings, slow 3G/4G loads).
- **Recommended improvement — Prefer MP3/compressed format or HTTP audio URL over raw 24kHz WAV base64:** A 176 KB base64 WAV (~132 KB raw PCM) for a short greeting wastes mobile bandwidth compared to compressed audio (e.g., MP3/Opus if supported by Bulbul).

### 3.4 Sarvam Translate
- **Verified implementation — Backend contract complete:** `translate_text()` (`sarvam.py:422–451`) wraps `POST /translate` with `input[:2000]` and `source_language_code` fallback to `"auto"`, exposed via `POST /api/v1/voice/translate` (`voice.py:149`, `20/min` per user).
- **Verified live integration (prior release check):** `sarvam-translate:v1` passed in `768ms` (`VERIFIED_RELEASE_REPORT.md:44`).
- **Verified implementation — Unused in frontend:** Zero UI components call `/api/v1/voice/translate`. Only `SettingsPage.tsx:126` displays the model string.
- **Untested assumption — Kinship term & proper-noun preservation:** No test verifies whether Sarvam Translate preserves culturally specific Indian terms (*Dadi*, *Nani*, *Chacha*, *Mausi*, *Aaji*, *Ajoba*) or family names without literalizing/corrupting them, or whether negations survive translation intact.
- **Recommended improvement — Always retain original text if translation is shipped:** If exposed in the UI (e.g., translating a note or elder greeting), always store and display the original untranslated text alongside the translation with an explicit "Translated by Sarvam AI" badge.

---

## 4. Architecture & Reliability Findings

| Area | Status | Code Evidence | Finding & Priority |
| :--- | :--- | :--- | :--- |
| **Centralized adapter** | Verified implementation | `backend/app/ai/base.py`, `factory.py`, `sarvam.py`, `fallback.py` | Clean ABC interface; zero Sarvam SDK/HTTP leaks in routers or frontend. |
| **Secret handling** | Verified implementation | `config.py:36`, `factory.py:13` | Backend-only `api-subscription-key`, stripped of whitespace, never logged or returned to client. |
| **HTTP client reuse** | Recommended improvement | `factory.py:9`, `sarvam.py:173` | **P1:** New `SarvamAIProvider` per request and new `httpx.AsyncClient` per API call — no TCP/TLS connection pooling. Use a process-level shared client with clean lifespan shutdown (keeping optional `transport` injection for tests). |
| **Worst-case timeout budget** | Recommended improvement | `config.py:43`, `sarvam.py:170–194` | **P1:** `timeout=25.0` × `2` attempts + `0.6s` backoff = **~50.6s** worst case, risking Vercel serverless timeouts and blocking `POST /api/v1/notes` saves (note IS committed before `_run_memory_proposals`, so data isn't lost, `notes.py:145–150`). Reduce to `8–12s` per op (or move extraction off the blocking HTTP path). |
| **Idempotency** | Recommended improvement | `notes.py:64–72, 149–150` | **P2:** Re-running `propose-memories` skips exact lowercase duplicates but does not prevent paraphrased duplicates or cache extraction results per `(note_id, model, prompt_version)`. |
| **Cache scope & invalidation** | Verified implementation | `relatives.py:48–75, 367–394` | Content-addressed SHA-256 cache covers `owner`, `rel`, `name`, `rel_label`, `sarvam`, `memories`, `dates`, `notes`; never caches transient failures. **Caveat:** In-memory per-process cache resets on Vercel serverless cold starts. |
| **Rate limiting** | Recommended improvement | `security.py:12–41`, `voice.py`, `elder.py`, `notes.py`, `relatives.py` | **P1:** In-memory `SlidingWindowRateLimiter` is per-instance (resets across Vercel lambdas/cold starts), and LLM routes (`notes`, `propose-memories`, `prep-card`) have **no** rate limit at all. |
| **Privacy-safe logging** | Verified implementation | `sarvam.py:217, 241, 279, 310, 313, 384, 407, 419, 437, 450` | Logs only HTTP status code or `type(exc).__name__`. Zero note text, audio bytes, prompts, transcripts, or keys logged. |
| **Model version pinning** | Verified implementation | `config.py:38–42` | Configurable via env vars, though UI copy in `VoiceRecorder.tsx:107` and `ElderViewPage.tsx:81` hardcodes model names. |
| **Test coverage** | Verified implementation | `backend/tests/test_sarvam_adapter.py`, `test_security_and_edges.py` | Good mocked contract tests for STT, LLM extraction, malformed/whitespace JSON, TTS, graceful fallback, and rate limiting. **Missing:** contract test for `translate_text`, `generate_conversation_starters` (success path), and post-LLM secret filtering. |

---

## 5. Prioritized Pre-Launch Action List

| Priority | Action | Impact | Effort |
| :---: | :--- | :--- | :---: |
| **P0** | Add deterministic post-LLM regex filtering (`_SENSITIVE_PATTERN` + OTP/Aadhaar/card patterns) inside `SarvamAIProvider.extract_memories()` | Prevents credential leakage even if prompt compliance slips | Small |
| **P0** | Cache synthesized `bulbul:v4-flash` audio for immutable elder links (Storage/CDN or LRU) | Cuts repeat TTS spend 70–90%+ and speeds up elder playback | Small–Medium |
| **P1** | Replace hardcoded `kavya_hi_conversational` with a verified language → speaker mapping for all 11 supported languages | Fixes non-Hindi elder voice accent/quality | Small |
| **P1** | Reuse a shared `httpx.AsyncClient` and lower per-request timeout from `25s` to `10–12s` (STT `15s`, LLM `12s`, TTS `10s`) | Eliminates TLS churn and prevents ~50s blocking requests | Small |
| **P1** | Add rate limits to `POST /notes`, `POST /notes/{id}/propose-memories`, and `GET /relatives/{id}/prep-card` (and move to shared Redis/edge limiter for GA) | Prevents accidental loops and Sarvam credit drain | Small |
| **P1** | Fix STT HTTP non-200 fallback consistency, tighten MIME allowlist (drop `application/octet-stream`), and verify duration server-side for non-WAV uploads (or enforce client WebM/Opus frame check / max bitrate) | Closes upload & duration-spoofing gaps | Medium |
| **P2** | Either wire `POST /api/v1/voice/synthesize` (elder-link preview) and `POST /api/v1/voice/translate` (opt-in greeting translation keeping original text) or remove dead endpoints & Settings copy | Eliminates misleading unused API surface | Small |
| **P2** | Allow preserving original language (Hindi/Marathi/Hinglish) in memory extraction instead of forcing English | Improves cultural fidelity for multilingual households | Small |
| **P2** | Clean up dead JSON schemas (`_MEMORY_JSON_SCHEMA`, `_STARTER_JSON_SCHEMA`, `_Sarvam*Payload`) and stale `sarvam.py:5` docstring; add missing adapter unit tests | Improves maintainability | Trivial |
| **P3** | Run physical-device audio QA with real HI/MR/Hinglish/elder voices & WhatsApp in-app browser playback | Validates real-world STT/TTS quality before scaling | Medium |
