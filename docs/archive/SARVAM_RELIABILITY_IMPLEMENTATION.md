# Aangan — Sarvam Reliability & Cost Optimisation Implementation Report

**Date:** 2026-12-25
**Scope:** Focused implementation of the 5 approved P0/P1 items from [SARVAM_INTEGRATION_AUDIT.md](SARVAM_INTEGRATION_AUDIT.md).
**Constraints Honored:** Preserved `AIProvider` interface and explicit user memory approval; zero production secret changes, hosted infrastructure changes, Vercel region changes, commits, pushes, or deploys.

---

## 1. Implemented Items

### P0.1 — Deterministic Post-LLM Sensitive-Data Filtering
- **New module:** `backend/app/ai/safety.py`
  - Shared high-precision patterns catching credentials and regulated identifiers (`password`, `passcode`, `OTP`, `CVV`, `PIN`, `MPIN`, `TPIN`, `UPI PIN`, `Aadhaar`, 12-digit grouped/contiguous Aadhaar, 13–19-digit payment cards, uppercase Indian `PAN`, `IFSC`, common Indian UPI VPAs, `sk-`/`pk_`/`eyJ` tokens, `secret`/`api`/`private` keys) and prompt-injection/override phrases (`ignore previous instructions`, `reveal prompt`, `auto-approve`, etc.).
  - Tuned to avoid false positives on family memories (ages, ISO dates like `2026-12-25`, ordinary emails, Marathi/Hindi text, negations).
  - Exposes `filter_memory_proposals()` and `filter_conversation_starters()`, returning `(kept, dropped_count)` with **zero raw text logging**.
- **Defense-in-depth integration:**
  - `backend/app/ai/sarvam.py`: Filters `sarvam-105b` memory proposals and conversation starters immediately after Pydantic validation; logs only integer drop count and surfaces a safe user-facing notice.
  - `backend/app/ai/fallback.py`: Reuses the shared `contains_sensitive_data()` and `contains_prompt_injection()` helpers (removed duplicate regexes).
  - `backend/app/routers/notes.py`: Re-applies `filter_memory_proposals()` right before persisting `Memory(status="pending")` so even a custom/alternate provider cannot push secrets into the approval queue.

### P0.2 — Secure Scoped Content-Addressed Bulbul TTS Cache
- **New module:** `backend/app/ai/tts_cache.py`
  - **Fail-closed isolation:** `build_tts_cache_key()` requires a non-empty `cache_scope` (raises `ValueError` if blank). Preimage is a canonical JSON object hashed with `SHA-256` covering:
    - `scope_hash` (`SHA-256(cache_scope)` — e.g., `elder_link:<link.id>` or `owner:<user.user_id>`)
    - exact `text` (clipped `[:2500]`)
    - `language_code`
    - `model`
    - resolved `speaker`
    - `pace` (`0.92`)
    - `sample_rate` (`24000`)
  - **Privacy & memory bounds:** Raw text, user IDs, and elder tokens are never stored as plaintext metadata or logged. Bounded `OrderedDict` LRU cache (`max_entries=128`, `max_total_bytes=24 MB`, default TTL `86400s` configurable via `SARVAM_TTS_CACHE_TTL_SECONDS`).
  - **Fallback guard:** Never caches `available=False` / `browser_fallback` responses.
  - **Targeted eviction:** `evict_scope(scope)` removes cached entries for a single revoked link or deleted user without affecting any other family.
- **Router wiring:**
  - `backend/app/ai/base.py`: Added optional `cache_scope: str | None = None` to `AIProvider.synthesize_speech()` (100% backwards-compatible).
  - `backend/app/routers/elder.py`: Passes `cache_scope=f"elder_link:{link.id}"` **after** `_get_active_public_link()` verifies active/unrevoked/unexpired status; calls `tts_cache.evict_scope(f"elder_link:{link.id}")` in `revoke_elder_link()`.
  - `backend/app/routers/voice.py`: Passes `cache_scope=f"owner:{user.user_id}"`.
  - `backend/app/routers/auth.py`: `delete_my_data()` evicts `owner:{uid}` and all owned `elder_link:{link_id}` scopes before deleting database rows.

### P1.3 — Language-Aware Speaker Selection with Verified Safe Fallbacks
- **Implementation:** `backend/app/ai/sarvam.py` + `backend/app/config.py` (`sarvam_tts_speakers_json`)
  - Verified `docs.sarvam.ai` persona IDs mapped in `_VERIFIED_TTS_SPEAKERS_BY_LANG`:
    - `hi-IN` → `kavya_hi_conversational` *(also verified live in Aangan prod)*
    - `en-IN` → `simran_en_customer`
  - **No invented speaker IDs:** Because `bulbul:v4-flash` rejects legacy/unknown speaker names with `HTTP 400`, the other 9 supported languages (`mr-IN`, `ta-IN`, `te-IN`, `bn-IN`, `gu-IN`, `kn-IN`, `ml-IN`, `pa-IN`, `od-IN`) fall back safely to the configured default (`kavya_hi_conversational`, language-agnostic per Sarvam docs) until verified persona IDs are supplied via `SARVAM_TTS_SPEAKERS_JSON`.
  - `parse_speaker_overrides()` safely parses operator JSON overrides, ignoring malformed JSON, unsupported languages, or invalid speaker formats.
  - Explicit `speaker` arguments are validated against `^[a-z0-9]+_[a-z]{2,4}_[a-z0-9]+$`; legacy v3 single-name IDs (e.g., `"kavya"`) are safely rejected and fall back instead of triggering `HTTP 400`.

### P1.4 — Lifecycle-Managed Shared `httpx.AsyncClient`, Timeouts & Bounded Retries
- **New module:** `backend/app/ai/client.py`
  - Process-wide pooled `httpx.AsyncClient` (`max_connections=20`, `max_keepalive_connections=10`, `keepalive_expiry=30.0`, `connect=5.0s`, `write=10.0s`, `pool=5.0s`).
  - Event-loop-aware recreation handles FastAPI lifespan, `pytest` multi-loop runs, and serverless loop recycling safely.
  - FastAPI `lifespan` in `backend/app/main.py` calls `await init_sarvam_client()` on startup and `await close_sarvam_client()` on shutdown.
  - Instance-level client reuse when a custom `transport` is injected in unit tests.
- **Per-operation timeouts & bounded retry policy (`backend/app/config.py`, `backend/app/ai/sarvam.py`):**
  - `SARVAM_STT_TIMEOUT_SECONDS=15.0` (down from `25.0s`)
  - `SARVAM_LLM_TIMEOUT_SECONDS=12.0` (down from `25.0s`)
  - `SARVAM_TTS_TIMEOUT_SECONDS=10.0` (down from `25.0s`)
  - `SARVAM_TRANSLATE_TIMEOUT_SECONDS=10.0` (down from `25.0s`)
  - `SARVAM_MAX_RETRIES=1` (clamped `0..2`); retries only `429, 502, 503, 504`, `TimeoutException`, `TransportError`. Non-retryable `4xx` (e.g., `400`) fail immediately on attempt 1.
  - Honors numeric `Retry-After` header capped at `2.0s`; otherwise exponential backoff `min(0.3 * 2**attempt, 1.5)`.
- **Cleanup:** Removed stale `json_schema` docstring and unused `_SarvamMemoryPayload`, `_SarvamStarterPayload`, `_MEMORY_JSON_SCHEMA`, `_STARTER_JSON_SCHEMA` from `backend/app/ai/sarvam.py`.

### P1.5 — Consistent STT Fallback & Multi-Format Server-Side Audio Validation
- **STT fallback fix (`backend/app/ai/sarvam.py`):** On non-200 HTTP responses, `transcribe_audio()` now delegates cleanly to `await self._fallback.transcribe_audio(...)` (`available=False`, `provider="unavailable"`) matching all other adapter methods instead of returning `"sarvam_error"`.
- **New module:** `backend/app/ai/audio.py` (pure-Python, zero new dependencies, RAM-only inspection)
  - Magic-byte container sniffing for `wav`, `flac`, `ogg`, `mp4`/`m4a`, `mp3`, `webm`, and `aac`; spoofed payloads (e.g., HTML/text disguised as `audio/wav` or `application/octet-stream`) are rejected with **`HTTP 415`**.
  - Exact/header-based server-side duration inspection for:
    - **WAV** (`wave` stdlib)
    - **FLAC** (`STREAMINFO` 20-bit sample rate + 36-bit total samples)
    - **OGG** (`OpusHead` 48 kHz w/ `pre_skip` and `vorbis` header + tail `OggS` granule scan)
    - **MP4/M4A** (`moov` → `mvhd` v0 32-bit & v1 64-bit box parser)
    - **MP3** (ID3v2 synchsafe skip + MPEG frame header + `Xing`/`Info`/`VBRI` VBR frame count or CBR estimate)
    - **WebM/Matroska** (EBML `Segment` → `Info` → `TimecodeScale` & `Duration` float32/float64)
- **Route update (`backend/app/routers/voice.py`):** Rejects unrecognized containers with `HTTP 415` and any verified duration exceeding `max_voice_duration_seconds + 0.5` with `HTTP 400`, regardless of spoofed client `duration_seconds`.

---

## 2. Verification Results

- **Full backend test suite (`cd backend && pytest -v`):** **`48 passed, 1 warning in 9.78s`**
  - 36 existing regression tests: **ALL PASSED**
  - 12 new sprint tests in `backend/tests/test_sarvam_reliability_sprint.py`: **ALL PASSED**
    1. `test_safety_patterns_catch_secrets_without_false_positives`
    2. `test_post_llm_filter_strips_leaked_secrets_and_never_logs_raw_text`
    3. `test_notes_endpoint_defense_in_depth_blocks_sensitive_provider_output`
    4. `test_filter_memory_proposals_counts_dropped`
    5. `test_tts_cache_isolates_scopes_and_keys_all_settings`
    6. `test_tts_cache_never_caches_fallbacks_and_evicts_lru_and_bytes`
    7. `test_elder_link_tts_caches_and_evicts_on_revoke_and_delete`
    8. `test_language_aware_speaker_resolution_and_overrides`
    9. `test_shared_http_client_pooling_and_lifecycle`
    10. `test_operation_timeouts_and_bounded_retry_policy`
    11. `test_audio_inspection_across_supported_formats`
    12. `test_voice_transcribe_rejects_spoofed_non_wav_duration_and_magic_bytes`
- **Only warning:** pre-existing Starlette `httpx` deprecation warning in `TestClient`.
- **Frontend:** Untouched (no frontend files modified).

---

## 3. Exact Changed & Added Files

**Modified (10):**
- `backend/app/ai/base.py`
- `backend/app/ai/factory.py`
- `backend/app/ai/fallback.py`
- `backend/app/ai/sarvam.py`
- `backend/app/config.py`
- `backend/app/main.py`
- `backend/app/routers/auth.py`
- `backend/app/routers/elder.py`
- `backend/app/routers/notes.py`
- `backend/app/routers/voice.py`

**Added (7, incl. reports):**
- `backend/app/ai/audio.py`
- `backend/app/ai/client.py`
- `backend/app/ai/safety.py`
- `backend/app/ai/tts_cache.py`
- `backend/tests/test_sarvam_reliability_sprint.py`
- `SARVAM_RELIABILITY_IMPLEMENTATION.md`
- `SARVAM_OPTIMISATION_RESULTS.md`

*(Untracked prior audit reports `SARVAM_*.md` and local QA screenshot dirs remain untouched.)*

---

## 4. Remaining Risks & Honest Limitations

1. **In-memory cache scope on serverless:** `ScopedTtsCache` is per-process — cold starts or multiple Vercel serverless instances will experience occasional cache misses until backed by a shared store (e.g., Supabase Storage/CDN or Redis) at higher scale.
2. **Regional TTS speaker coverage:** Only `hi-IN` (`kavya_hi_conversational`) and `en-IN` (`simran_en_customer`) were directly verified from `docs.sarvam.ai`. Native personas for `mr-IN`, `ta-IN`, `te-IN`, `bn-IN`, `gu-IN`, `kn-IN`, `ml-IN`, `pa-IN`, and `od-IN` should be selected from Sarvam's live Voices dashboard and supplied via `SARVAM_TTS_SPEAKERS_JSON` (and smoke-tested live before rollout).
3. **Streaming WebM without `Duration` header:** Live browser `MediaRecorder` WebM chunks sometimes omit the EBML `Duration` element (`duration_verified=False`). Those uploads still pass magic-byte validation and the 10 MB size cap, though exact duration enforcement falls back to the client timer unless transcoding/remuxing is added. Raw ADTS AAC also lacks a container duration header.
4. **LLM rate limiting not in this sprint:** As requested, scope stayed strictly to items 1–5; adding rate limiting to `POST /notes`, `propose-memories`, and `prep-card` remains tracked in [SARVAM_INTEGRATION_AUDIT.md](SARVAM_INTEGRATION_AUDIT.md).
5. **Regex secret filtering limits:** Deterministic regexes catch structured/keyworded credentials (OTP, Aadhaar, PAN, IFSC, UPI, cards, API keys, JWTs) but cannot catch novel obfuscated secrets written purely in spelled-out words (e.g., *"four nine two eight..."*). User review prior to approval remains essential.
