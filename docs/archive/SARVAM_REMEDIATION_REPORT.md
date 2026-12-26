> **Archived document (historical snapshot).** Superseded by [AI_AND_SARVAM.md](../AI_AND_SARVAM.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Sarvam Remediation Report (SR-01 through SR-10)

**Date:** 2026-12-25
**Base Commit:** `9038cc0` (all 3 prior local commits `2e3d8ab`, `b4f969f`, `9038cc0` remain intact and unmodified).
**Git / Infra Constraints Honored:** Zero commits, zero pushes, zero deploys, zero hosted infrastructure changes.

---

## 1. Summary of Completed Fixes

| ID | Severity | Status | Exact Files & Implementation |
| :--- | :---: | :---: | :--- |
| **SR-01** | High | **Fixed & Verified** | `backend/app/ai/tts_cache.py`, `backend/app/ai/sarvam.py` — Added process-wide ref-counted per-key single-flight lock (`ScopedTtsCache.single_flight(key)` keyed by `(loop_id, cache_key)`) with fast-path hit check and double-checked lookup inside lock. Coalesces 10/25/50 concurrent identical cold calls across provider instances onto **1** upstream call while keeping unrelated keys concurrent. Cleans up locks on exit/exception/cancellation; never caches failures so retries succeed immediately. |
| **SR-02** | High | **Fixed & Verified** | `backend/app/ai/sarvam.py` — Added `_non_empty_str()` and `_extract_chat_content()` strict validators. `transcribe_audio` requires JSON dict + real `str` `transcript` (`null` no longer becomes `"None"`); `translate_text` requires non-empty `str` `translated_text`; `synthesize_speech` requires `audios` list with non-empty `str` `audios[0]` (`[""]` / `["   "]` now fall back); LLM calls require non-empty `str` `choices[0].message.content`. |
| **SR-03** | Medium | **Fixed & Verified** | `backend/app/ai/audio.py`, `backend/app/routers/voice.py` — Replaced bare `0xFF 0xE0` MP3 sniff with full MPEG Layer I/II/III frame header validation (fake MP3 garbage now rejected with **`HTTP 415`** before reaching Sarvam). Added strict ADTS AAC check, required `nframes > 0` for WAV, treated fragmented MP4 (`mvhd.duration == 0`) and OGG BOS/negative granule pages as `duration_verified=False` (never `0.0s`). Capped unverified-duration uploads at `2 MB` (`HTTP 400`). |
| **SR-04** | Medium | **Fixed & Verified** | `backend/app/ai/safety.py` — Added NFKC normalization, Unicode format-char (`Cf`) stripping (zero-width chars), Devanagari digit translation (`०-९` → `0-9`), punctuation-obfuscation collapsing (`O.T.P` → `OTP`, `P-A-N` → `PAN`), Hindi/Marathi credential keywords (`ओटीपी`, `पासवर्ड`, `आधार`, `खाता संख्या`, `बँक खाते`, etc.), spaced PAN/OTP patterns, spelled-out codes paired with credential context, and single-pass strict base64 decoding. Removed bare `pin\s*code` false-positive so Indian postal PIN codes (`411001`, `400001`) are allowed. |
| **SR-05** | Medium | **Fixed & Verified** | `backend/app/ai/tts_cache.py`, `backend/app/ai/sarvam.py` — Added monotonic per-`scope_hash` generation counter (`_scope_generations`). `evict_scope()` increments generation atomically under lock. `synthesize_speech()` snapshots `expected_gen` before upstream fetch and passes it to `tts_cache.set()`, blocking any in-flight write started prior to revocation/deletion (`stale_writes_blocked: 1`). |
| **SR-06** | Medium | **Fixed & Verified** | `backend/app/ai/sarvam.py` — `_parse_retry_after()` now rejects `NaN`, `±Infinity`, negative numbers, and invalid strings via `math.isfinite()`. Added RFC 9110 HTTP-date parsing via `email.utils.parsedate_to_datetime()` bounded to `[0.0, 2.0]` seconds. |
| **SR-07** | Low–Med | **Fixed & Verified** | `backend/app/ai/client.py`, `backend/app/ai/sarvam.py` — Replaced `id(loop)` tracking with **`weakref.ref(loop)`** + `loop.is_closed()` check (eliminates Python `id()` reuse bug across short-lived `asyncio.run()` loops). Retired clients are closed cleanly on loop switch and shutdown. Added `async def aclose()` on `SarvamAIProvider` for custom test transports. |
| **SR-08** | Low | **Fixed & Verified** | `backend/app/routers/relatives.py` — `delete_relative()` queries dependent `ElderLink.id` rows prior to deletion and calls `tts_cache.evict_scope(f"elder_link:{link_id}")` after commit (matching `auth.py` and `elder.py`). |
| **SR-09** | Low | **Fixed & Verified** | `backend/app/ai/sarvam.py` — Added `list_verified_tts_speakers()` returning explicit `native_verified: True/False` metadata across all 11 languages (`hi-IN` & `en-IN` verified; 9 regional languages explicitly marked unverified fallback without inventing speaker IDs) and cross-language speaker mismatch warnings (no PII). |
| **SR-10** | Low | **Fixed & Verified** | `backend/app/ai/sarvam.py` — `extract_memories()` now tracks `invalid_items`. When the LLM returns a non-empty `memories` list where **every** item fails Pydantic validation or placeholder filtering (and not because `safety.py` stripped secrets), it delegates cleanly to `FallbackAIProvider.extract_memories()` instead of reporting AI success with `0` items. |

---

## 2. Exact Changed & Added Files (Uncommitted Working Tree)

**Modified (11):**
- `backend/app/ai/base.py`
- `backend/app/ai/factory.py`
- `backend/app/ai/fallback.py`
- `backend/app/ai/sarvam.py`
- `backend/app/config.py`
- `backend/app/main.py`
- `backend/app/routers/auth.py`
- `backend/app/routers/elder.py`
- `backend/app/routers/notes.py`
- `backend/app/routers/relatives.py`
- `backend/app/routers/voice.py`

**Added Code & Tests (6):**
- `backend/app/ai/audio.py`
- `backend/app/ai/client.py`
- `backend/app/ai/safety.py`
- `backend/app/ai/tts_cache.py`
- `backend/tests/test_sarvam_reliability_sprint.py`
- `backend/tests/test_sarvam_remediation_sr01_sr10.py`

**Audit / Sprint Reports in Working Tree (10):**
- `SARVAM_INTEGRATION_AUDIT.md`, `SARVAM_COST_AND_PERFORMANCE.md`, `SARVAM_PRODUCT_OPPORTUNITIES.md`
- `SARVAM_RELIABILITY_IMPLEMENTATION.md`, `SARVAM_OPTIMISATION_RESULTS.md`
- `SARVAM_SECURITY_AND_CONCURRENCY_REVIEW.md`, `SARVAM_RELEASE_READINESS.md`
- `SARVAM_REMEDIATION_REPORT.md`, `SARVAM_ADVERSARIAL_TEST_RESULTS.md`, `SARVAM_UPDATED_RELEASE_READINESS.md`

---

## 3. Intact Local Commit History (`git log -n 4 --oneline`)
- `9038cc0` `docs(audit): add product validation, remediation and independent review pack`
- `b4f969f` `fix(release): harden kinship, password recovery, prep-card cache and mobile UX`
- `2e3d8ab` `chore(supabase): configure local Supabase CLI, Mailpit and env overrides`
- `17f2d39` `docs(release): record live production verification, rollback IDs & Android QA checklist`
