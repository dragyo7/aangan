# Aangan — Independent Sarvam Security & Concurrency Review

**Review Type:** Read-only independent review of the uncommitted Sarvam reliability sprint working tree (on top of `HEAD` `9038cc0`).
**Constraints Honored:** Zero source/test files edited, zero commits, zero pushes, zero deploys, zero live production API calls. All adversarial probes were executed out-of-tree in scratch storage (`adversarial_sarvam_review.py`).

---

## 1. Executive Verdict

**Recommendation: `Needs Changes` (do not commit yet).**

The sprint's core architecture (`safety.py`, `tts_cache.py`, `client.py`, `audio.py`) is clean and well-structured, and **zero cross-family cache leakage or PII logging defects** were found. However, adversarial testing empirically confirmed **2 High**, **5 Medium**, and **3 Low** defects — including real duplicate-billing under concurrent TTS load, `"None"` string corruption on null API fields, a `Retry-After: nan` edge case, audio validation bypasses, and Unicode/Indic secret-filter evasions.

---

## 2. Severity-Ranked Findings (Confirmed Against Actual Code & Probes)

| ID | Severity | Area | Confirmed Evidence | Fix Summary |
| :--- | :---: | :--- | :--- | :--- |
| **SR-01** | **High** | **TTS Concurrency / Duplicate Billing** (`sarvam.py:498–552`) | **Probe:** `10` concurrent identical calls for `elder_link:herd` (80ms upstream delay) triggered **`10` upstream Sarvam calls (`9` duplicate billable calls)**. Zero per-key single-flight lock exists. | Add per-key `asyncio.Lock` (single-flight coalescing map, cleaned up on release) and re-check `tts_cache.get(cache_key)` inside the lock before calling Sarvam. |
| **SR-02** | **High** | **Null / Empty JSON Payload Handling** (`sarvam.py:294, 536–542, 578`) | **Probe:**<br>• `translate_text` with `{"translated_text": null}` returned **`available=True, translated_text="None"`**.<br>• `transcribe_audio` with `{"transcript": null}` returned **`available=True, transcript="None"`**.<br>• `synthesize_speech` with `{"audios": [""]}` returned **`available=True, audio_base64=""`**. | Validate `isinstance(raw, str)` and non-empty stripped value before returning `available=True`; otherwise delegate to `_fallback`. |
| **SR-03** | **Medium** | **Audio Validation Bypass & False `duration_verified=True`** (`audio.py`, `voice.py:89–106`) | **Probe:**<br>• Garbage bytes `b"\xff\xe0NOT_MP3_..."` with omitted `duration_seconds` passed `POST /api/v1/voice/transcribe` with **`HTTP 200`** (reached provider!).<br>• Fragmented MP4 (`mvhd.duration=0`) returned **`duration_verified=True, duration_seconds=0.0`**.<br>• OGG with negative tail granule (`-1`) fell back to page 1's `granule=0` and returned **`duration_verified=True, duration_seconds=0.0`**.<br>• Streaming WebM (`no Duration` or unknown-size `SeekHead`), streaming FLAC (`total_samples=0`), raw ADTS AAC, truncated MP4, and malformed WAV all returned `duration_verified=False`. | Treat `mvhd.duration == 0` and `ogg` page-1 `granule == 0` as `duration_verified=False`. Tighten MP3 detection to validate a real MPEG frame header (version/layer/bitrate/sample-rate). Add a max-bitrate/size heuristic or explicit client-duration requirement when `duration_verified=False` (or document streaming WebM risk explicitly). |
| **SR-04** | **Medium** | **Post-LLM Secret Filter Bypass & Postal PIN False Positives** (`safety.py`) | **Probe missed:**<br>• `zero_width_otp` (`"Her O\u200bT\u200bP is 492817"`) → **`false`**<br>• `hindi_otp_keyword` (`"उनका ओटीपी ४९२८१७ है"`) → **`false`**<br>• `marathi_password` (`"बँकेचा पासवर्ड आहे abc123"`) → **`false`**<br>• `dotted_otp` (`"O.T.P 4 9 2 8 1 7"`) → **`false`**<br>• `spaced_pan` (`"P-A-N ABCDE 1234 F"`) → **`false`**<br>• `spelled_out_otp` & `base64_secret` → **`false`**<br>**Probe false positives:**<br>• `"Her Pune pin code is 411001."` → **`true`**<br>• `"Send Diwali parcel to PIN code 400001."` → **`true`**<br>*(Note: Devanagari Aadhaar, UPI VPA, and IBAN-like digits WERE caught.)* | Strip zero-width/format chars (`\u200b-\u200f`, `\ufeff`, `unicodedata` category `Cf`) + normalize NFKC before matching. Add Hindi/Marathi secret keywords (`ओटीपी`, `पासवर्ड`, `आधार`, `पिन`, `खाता संख्या`, `बँक खाते`). Collapse single-letter punctuation (`O.T.P` → `OTP`). Change `pin\s*code` rule to target `atm\s*pin|upi\s*pin|mpin|tpin|secret\s*pin` (not Indian postal PIN codes!). |
| **SR-05** | **Medium** | **TOCTOU Cache Resurrection After Link Revocation** (`tts_cache.py`, `sarvam.py:544–551`) | **Probe:** An in-flight TTS request started before `evict_scope("elder_link:revoked-race")` wrote `SECRET_AUDIO` back into cache **after** revocation (`entries_resurrected_after_revoke: 1`). Public HTTP route still returns `410` on next request (`_get_active_public_link()` runs first), so no HTTP leak occurs, **but** revoked audio lingers in RAM. | Track a monotonic `scope_generation` integer per `scope_hash` incremented on `evict_scope()`. Capture generation before upstream fetch and refuse `set()` if the scope was evicted while in flight. |
| **SR-06** | **Medium** | **`Retry-After: nan` & HTTP-Date Ignored** (`sarvam.py:130–140`) | **Probe:** `_parse_retry_after("nan")` returned **`NaN`** (`nan < 0` is `False`, `min(nan, 2.0)` is `nan`!) — would pass `NaN` to `asyncio.sleep()`. `"Wed, 21 Oct 2015 07:28:00 GMT"` returned `None`. `Retry-After: inf` returned `2.0` (safe). | Add `if not math.isfinite(delay) or delay < 0: return None` and optionally parse HTTP-date via `email.utils.parsedate_to_datetime`. |
| **SR-07** | **Low–Medium** | **Unclosed HTTP Client Leak on Event-Loop Switch** (`client.py:45–54`) | **Probe:** Calling `get_sarvam_http_client()` across two `asyncio.run()` loops replaced the client (`replaced_on_loop_change: true`) **without closing the old client** (`old_client_closed_after_replace: false`). `SarvamAIProvider._custom_client` (test transport path) is also never closed. | Schedule best-effort close / track per-loop clients cleanly; expose `async def aclose()` on `SarvamAIProvider` for custom test clients. |
| **SR-08** | **Low** | **`delete_relative()` Doesn't Evict Elder-Link Cache** (`relatives.py:203–218`) | **Probe:** `entries_before_delete: 1, entries_after_delete: 1` after deleting a relative with an active cached elder link. Public URL correctly returned **`404`**, so no external leak, **but** audio stays in RAM until TTL/LRU expiry. | Query child `ElderLink.id`s before `db.delete(rel)` and call `tts_cache.evict_scope(f"elder_link:{lid}")` (matching `auth.py:delete_my_data`). |
| **SR-09** | **Low** | **Incomplete Native Speaker Coverage & Case Sensitivity** (`sarvam.py:50–58, 100–126`) | **Probe:** `hi-IN` → `kavya_hi_conversational`, `en-IN` → `simran_en_customer`; all **9 other languages** (`mr-IN`, `ta-IN`, `te-IN`, `bn-IN`, `gu-IN`, `kn-IN`, `ml-IN`, `pa-IN`, `od-IN`) fall back to `kavya_hi_conversational`. Uppercase `"Kavya_hi_conversational"` is rejected. Cross-lang `"simran_en_customer"` with `"mr-IN"` is accepted silently. | Verify and populate native v4 persona IDs from Sarvam's Voices dashboard into `SARVAM_TTS_SPEAKERS_JSON` before public launch; lowercase-normalize or warn on language-tag mismatch. |
| **SR-10** | **Low** | **`extract_memories` When All LLM Items Fail Validation** (`sarvam.py:362–389`) | **Probe:** `{"memories": [{"content": {"nested": "OTP 492817"}, "category": "x"}]}` safely dropped the nested object (`count: 0`, zero secret leak!), but returned `is_ai=True, provider="sarvam-105b"` instead of falling back or noting parse errors. | Track `invalid_count` and surface a subtle review notice or fall back when `len(raw_items) > 0` and all items fail schema validation. |

---

## 3. Area-by-Area Audit Matrix (Items 1–9)

| # | Review Area | Status | Notes |
| :---: | :--- | :---: | :--- |
| 1 | TTS cache concurrency, key completeness, isolation, expiry, memory limits, cold starts | **Partial** | Keys cover `v`, `scope_hash`, `text`, `language_code`, `model`, `speaker`, `pace`, `sample_rate`; cross-user isolation, TTL, LRU, byte budget, and fail-closed blank-scope check **PASS**. Gaps: **SR-05** (TOCTOU resurrection), **SR-08** (`delete_relative`), cold-start in-memory reset. |
| 2 | Concurrent identical TTS duplicate billing | **FAIL (SR-01)** | 10 concurrent identical calls caused **10** Sarvam calls (9 duplicates). |
| 3 | Post-LLM filtering (nested, obfuscated, multilingual, false positives) | **Partial (SR-04)** | Nested dict safely rejected by Pydantic (`SR-10`). Devanagari Aadhaar, UPI, IBAN caught. Gaps: zero-width chars, Hindi/Marathi keywords, dotted/spaced obfuscation, postal PIN false positives. |
| 4 | Shared HTTP client lifecycle, limits, shutdown, retry safety | **Partial (SR-07)** | Pool limits (`20`/`10`/`30s`), FastAPI `lifespan` init/close, and loop-change recreation work. Gap: old client not closed on loop switch; `_custom_client` unclosed. |
| 5 | `Retry-After`, timeouts, cancellation under concurrency | **Partial (SR-06)** | `asyncio.CancelledError` propagates cleanly (`true`), non-retryable `400` fails fast, `Retry-After: inf` caps at `2.0s`. Gap: `Retry-After: nan` not rejected; HTTP-date ignored. |
| 6 | Malformed / unusual audio header bypass | **FAIL (SR-03)** | Fake `0xFF 0xE0` MP3 with omitted `duration_seconds` returned `HTTP 200`; `mvhd=0` and `ogg` negative granule falsely report `duration_verified=True, duration_seconds=0.0`. |
| 7 | Fallback consistency across HTTP/network failures | **FAIL (SR-02)** | STT HTTP 503 now properly returns `"unavailable"`, `starters: []` falls back cleanly — **but** null `transcript`, null `translated_text`, and `[""]` audio return `available=True` with `"None"` / `""`. |
| 8 | Voice selection accuracy | **Partial (SR-09)** | Only `hi-IN` and `en-IN` are verified; 9 regional languages fall back cleanly without inventing broken IDs, though native accent mapping is still pending. |
| 9 | Family data leakage via shared cache keys or logs | **PASS** | Zero cross-family cache sharing possible (mandatory hashed `scope_hash`); logs contain only counts, HTTP status codes, lang, speaker source, and exception class names. |

---

## 4. Separated Benchmark Evidence

> **Strict Separation Rule:** Do **NOT** extrapolate production latency from `MockTransport` microbenchmarks.

### 4.1 `MockTransport` Microbenchmarks *(Python Logic & Call-Count Verification Only)*
| Probe | Result | What It Proves |
| :--- | :---: | :--- |
| 20 sequential repeat TTS taps (1 link) | `20 → 1` API hits (`17.57ms → 0.96ms`) | Sequential cache eliminates 95% of upstream calls |
| 10 **concurrent** cold TTS taps (1 link) | **`10` API hits (9 duplicates!)** | Missing single-flight lock (`SR-01`) |
| 25 TTS taps (5 links × 5 taps) | `25 → 5` API hits (`est. ₹9.00 → ₹1.80`) | Scoped isolation still preserves 80% call savings |
| 50 HTTP client ops (pooled vs unpooled) | `9,907.89ms → 0.03ms` | Eliminates per-call client/SSL context creation on Windows |

### 4.2 Local Integration Benchmarks *(FastAPI + SQLite + `TestClient`, Zero Sarvam Network)*
| Operation | Measured Local Latency | Result |
| :--- | :---: | :--- |
| `POST /api/v1/auth/register` (local bcrypt/scrypt + SQLite) | `106.08 ms` | Baseline local auth overhead |
| `POST /api/v1/voice/transcribe` (fake MP3 `0xFF 0xE0`, omitted `duration_seconds`) | `36.25 ms` | **`HTTP 200` (`provider="unavailable"`) — confirms SR-03 bypass** |
| `DELETE /api/v1/relatives/:id` w/ cached elder link | — | **`entries: 1 → 1` (SR-08); public `GET` → `404`** |

### 4.3 Real Provider Latency Measurements *(Prior Live Runs — Not Re-Run in Read-Only Audit)*
| Endpoint / Model | Measured Latency | Source |
| :--- | :---: | :--- |
| `saaras:v4` STT (direct API) | `425 ms` | `VERIFIED_RELEASE_REPORT.md:45` |
| `sarvam-105b` memory extraction (direct API) | `412–629 ms` | `VERIFIED_RELEASE_REPORT.md:41` |
| `sarvam-105b` starters (direct API) | `655 ms` | `VERIFIED_RELEASE_REPORT.md:42` |
| `bulbul:v4-flash` TTS (direct API) | `582 ms` (`b64_len=136416–176624`) | `VERIFIED_RELEASE_REPORT.md:43, 62` |
| `sarvam-translate:v1` (direct API) | `768 ms` | `VERIFIED_RELEASE_REPORT.md:44` |
| Production `POST /notes` + live LLM (`iad1 ↔ ap-south-1`) | `8,186 ms` | `VERIFIED_RELEASE_REPORT.md:60` |
| Production `/prep-card` (uncached, `iad1 ↔ ap-south-1`) | `4,891–5,155 ms` | `PERFORMANCE_BENCHMARK.md:17–18` |

---

## 5. Verification Status
- Working tree untouched (read-only review). Out-of-tree adversarial probe script executed cleanly with zero source modifications.
- Existing sprint test suite previously passed `48 passed, 1 warning in 9.78s` (before this review added no source changes).
