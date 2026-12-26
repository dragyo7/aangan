# Aangan — Sarvam Sprint Release Readiness

**Date:** 2026-12-25
**Reviewed Scope:** Uncommitted Sarvam reliability & cost optimisation sprint (10 modified files, 5 new code/test files, plus sprint docs) on top of `HEAD` (`9038cc0`).
**Decision:** **`Needs Changes`** — **Do NOT commit or push until SR-01 through SR-06 are resolved.**

---

## 1. Gate Summary

| Gate | Status | Details |
| :--- | :---: | :--- |
| Cross-family cache isolation & zero PII logging | **PASS** | Mandatory `scope_hash` preimage; logs contain counts/status/exception types only |
| Sequential TTS call reduction | **PASS** | `20 → 1` (`-95%`), `25 → 5` (`-80%`) |
| `asyncio.CancelledError` propagation | **PASS** | Propagates cleanly without swallowing or hanging |
| Concurrent TTS single-flight coalescing | **FAIL (`SR-01`, High)** | 10 concurrent identical calls caused 10 Sarvam calls (9 duplicate billings) |
| Null/empty payload validation | **FAIL (`SR-02`, High)** | `transcript: null` / `translated_text: null` return `"None"` with `available=True`; `audios: [""]` returns `""` with `available=True` |
| Audio header & omitted-duration validation | **FAIL (`SR-03`, Medium)** | Fake `0xFF 0xE0` MP3 passed `HTTP 200`; `mvhd=0` and `ogg` negative granule falsely claim `duration_verified=True, 0.0s` |
| Post-LLM secret filter evasion & false positives | **FAIL (`SR-04`, Medium)** | Misses zero-width chars, Hindi/Marathi keywords, dotted/spaced obfuscation; false-positives Indian postal `"pin code"` |
| Cache revocation TOCTOU race | **WARN (`SR-05`, Medium)** | In-flight TTS request can resurrect cache entry after `evict_scope()` (HTTP route still blocks with `410`) |
| `Retry-After` numeric hygiene | **WARN (`SR-06`, Medium)** | `Retry-After: nan` passes `_parse_retry_after()` as `NaN`; HTTP-date ignored |
| Event-loop client leak & `delete_relative` eviction | **WARN (`SR-07`, `SR-08`, Low–Med)** | Old pooled client unclosed on loop switch; `delete_relative` leaves cache entry in RAM (`404` on HTTP) |
| Native speaker coverage (9/11 languages) | **WARN (`SR-09`, Low)** | Only `hi-IN` & `en-IN` verified; 9 regional languages fall back to `kavya_hi_conversational` |

---

## 2. Minimum Fixes Required Before Commit (`Safe to Commit` Bar)

1. **`SR-01` (High):** Add per-key single-flight `asyncio.Lock` around `synthesize_speech()` upstream fetch (re-check cache after acquiring lock).
2. **`SR-02` (High):** Replace `str(body.get(...))` with explicit `isinstance(val, str)` and non-empty check across `transcribe_audio`, `translate_text`, and `synthesize_speech` (`audios[0]`).
3. **`SR-03` (Medium):** Fix `mvhd.duration == 0` and `ogg` negative tail granule so they return `duration_verified=False`; tighten MP3 header validation (require valid MPEG frame header, not bare `0xFF 0xE0`).
4. **`SR-04` (Medium):** Strip Unicode format/zero-width characters (`Cf`) + NFKC normalize before secret matching; add Hindi/Marathi keywords (`ओटीपी`, `पासवर्ड`, `आधार`, `पिन`, `खाता संख्या`, `बँक खाते`); exclude Indian postal PIN codes from false-positive blocking.
5. **`SR-05` (Medium):** Add monotonic `scope_generation` guard in `ScopedTtsCache` so an in-flight TTS response cannot resurrect an evicted scope.
6. **`SR-06` (Medium):** Reject non-finite `Retry-After` values (`not math.isfinite(delay)`) and support HTTP-date parsing.
7. **`SR-07` & `SR-08` (Low–Medium):** Close replaced clients on loop switch (best-effort) and evict child `elder_link:{id}` scopes in `delete_relative()`.
8. **Regression tests:** Add permanent pytest tests for all 8 probes above inside `backend/tests/test_sarvam_reliability_sprint.py`.

---

## 3. Separate Post-Commit / Pre-Public-Launch Items
- Configure verified native `bulbul:v4-flash` persona IDs for `mr-IN`, `ta-IN`, `te-IN`, `bn-IN`, `gu-IN`, `kn-IN`, `ml-IN`, `pa-IN`, and `od-IN` via `SARVAM_TTS_SPEAKERS_JSON` and smoke-test live.
- Add rate limiting to `POST /api/v1/notes`, `POST /api/v1/notes/{id}/propose-memories`, and `GET /api/v1/relatives/{id}/prep-card`.
- Move `ScopedTtsCache` and `SlidingWindowRateLimiter` to shared Redis/Storage before multi-instance GA traffic.
- Run physical Android & WhatsApp in-app browser QA with real HI/MR/Hinglish voice recordings and elder playback.
- Obtain approval for Vercel `bom1` region co-location benchmark to eliminate `iad1 ↔ ap-south-1` DB latency.

---

## 4. Final Recommendation

**`Needs Changes`** — Fix `SR-01` through `SR-08` in one short follow-up pass, convert the scratch adversarial probes into permanent regression tests, re-run `pytest -v`, and **then** commit.

*(No source files were edited, no commits/pushes/deploys occurred, and no hosted infrastructure was modified during this review.)*
