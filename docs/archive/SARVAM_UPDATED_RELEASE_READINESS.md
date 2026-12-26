> **Archived document (historical snapshot).** Superseded by [AI_AND_SARVAM.md](../AI_AND_SARVAM.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Updated Sarvam Release Readiness

**Date:** 2026-12-25
**Reviewed State:** Working tree with SR-01 through SR-10 remediated on top of intact local commits `2e3d8ab`, `b4f969f`, `9038cc0`.
**Recommendation:** **`Safe to Commit`** *(commit locally after approval; keep push/deploy gated separately).*

---

## 1. Readiness Gate Table

| Gate | Prior Review | Now | Evidence |
| :--- | :---: | :---: | :--- |
| **SR-01** Concurrent TTS single-flight | FAIL (High) | **PASS** | 10/25/50 concurrent cold requests → `1` call each; unrelated keys parallel; locks cleaned up |
| **SR-02** Strict provider response validation | FAIL (High) | **PASS** | Null/empty/malformed payloads fall back cleanly; zero `"None"` or `""` successes |
| **SR-03** Audio signature & duration validation | FAIL (Med) | **PASS** | Fake MP3 → `HTTP 415`; frag-MP4 & OGG neg granule → `duration_verified=False`; unverified >2 MB → `HTTP 400` |
| **SR-04** Multilingual/obfuscated secret filter | FAIL (Med) | **PASS** | Zero-width, Hindi/Marathi, dotted/spaced, spelled-out & base64 caught; postal PIN codes allowed |
| **SR-05** Cache revocation generation guard | WARN (Med) | **PASS** | In-flight write blocked (`stale_writes_blocked: 1`, `0` resurrected entries) |
| **SR-06** `Retry-After` finite + HTTP-date | WARN (Med) | **PASS** | `NaN`/`±Inf`/invalid → `None`; valid HTTP-date bounded `[0.0, 2.0]` |
| **SR-07** HTTP client loop-switch lifecycle | WARN (Low–Med) | **PASS** | `weakref.ref(loop)` detects loop changes immune to `id()` reuse; old clients closed cleanly |
| **SR-08** `delete_relative` cache eviction | WARN (Low) | **PASS** | Evicts all child `elder_link:{id}` scopes (`1 → 0`) |
| **SR-09** Explicit speaker verification metadata | WARN (Low) | **PASS** | `list_verified_tts_speakers()` explicitly marks 2 verified / 9 fallback |
| **SR-10** All-invalid LLM output semantics | WARN (Low) | **PASS** | Falls back transparently to `extractive_fallback` |
| Backend / Frontend / Playwright E2E | — | **PASS** | `62` pytest passed, `tsc` + `4` Vitest + `vite build` passed, Playwright E2E passed (`0` page errors) |

---

## 2. Remaining Limitations (Non-Blocking for Local Commit; Track for Pre-GA)

1. **In-memory cache & rate limiter scope:** Single-process RAM (`ScopedTtsCache` and `SlidingWindowRateLimiter`) resets on Vercel serverless cold starts and does not coordinate across replicas. Back with shared Redis/Supabase Storage before high-scale GA traffic.
2. **Native regional speaker IDs (9/11 languages):** Only `hi-IN` (`kavya_hi_conversational`) and `en-IN` (`simran_en_customer`) are verified from `docs.sarvam.ai`. Select and smoke-test verified native v4 persona IDs for `mr-IN`, `ta-IN`, `te-IN`, `bn-IN`, `gu-IN`, `kn-IN`, `ml-IN`, `pa-IN`, and `od-IN` and pass via `SARVAM_TTS_SPEAKERS_JSON`.
3. **LLM endpoint rate limiting:** Adding rate limits to `POST /api/v1/notes`, `POST /api/v1/notes/{id}/propose-memories`, and `GET /api/v1/relatives/{id}/prep-card` remains tracked from the original audit.
4. **Streaming audio container duration:** Browser `MediaRecorder` WebM clips without an EBML `Duration` header (and raw ADTS AAC) rely on the `2 MB` unverified-upload cap plus client timer.
5. **Cross-region latency (`iad1 ↔ ap-south-1`):** Vercel function region co-location (`bom1`) remains unapplied pending explicit approval and benchmark.
6. **Physical device & real-voice QA:** Live HI/MR/Hinglish mobile microphone recordings and WhatsApp in-app browser audio playback remain untested on physical Android hardware.

---

## 3. Final Recommendation

**`Safe to Commit`** — All 10 review findings (`SR-01` through `SR-10`) are fixed with targeted regression and adversarial tests, and backend (`62/62`), frontend (`typecheck`/`vitest`/`build`), and local Playwright E2E suites all pass.

*(Waiting for explicit approval before committing, pushing, or deploying. Earlier local commits `2e3d8ab`, `b4f969f`, and `9038cc0` remain untouched.)*
