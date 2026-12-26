# Aangan — Sarvam Optimisation Benchmark Results

**Date:** 2026-12-25
**Test Method:** Identical local reproducible harness (`bench_sarvam.py` with `httpx.MockTransport` and realistic ~176 KB base64 WAV payload matching prior live `bulbul:v4-flash` measurements). Zero live production API calls were made during this sprint.

---

## 1. Before vs. After Benchmark Comparison *(Measured Locally)*

| Metric | BEFORE (`9038cc0`) | AFTER (This Sprint) | Improvement |
| :--- | :---: | :---: | :---: |
| **TTS 20 repeat taps (single elder link)** — API hits | **`20`** | **`1`** *(scoped)* | **-95% API calls** |
| **TTS 20 repeat taps (single elder link)** — harness time | **`17.57 ms`** | **`0.96 ms`** | **18.3× faster** *(excludes ~582ms live Sarvam RTT saved per hit!)* |
| **TTS 25 taps across 5 elder links (5 taps/link)** — API hits | **`25`** | **`5`** | **-80% API calls** |
| **TTS 25 taps across 5 elder links** — harness time | **`20.02 ms`** | **`4.73 ms`** | **4.2× faster** |
| **TTS 25 taps across 5 elder links** — est. PAYG cost *(180 chars @ ₹2.00/1k)* | **`₹9.00`** | **`₹1.80`** | **-80% cost (₹7.20 saved)** |
| **HTTP client 50 ops** *(create+close unpooled vs pooled reuse)* | **`9,907.89 ms`** | **`0.03 ms`** | **Eliminates per-call SSL context / socket setup overhead** |
| **Post-LLM leaked OTP + Aadhaar test** — proposals returned | **`3`** (`leaked=true`) | **`1`** (`leaked=false`) | **100% blocked deterministically** |
| **STT HTTP 503 fallback provider** | `"sarvam_error"` | `"unavailable"` | **Consistent `FallbackAIProvider` contract** |

---

## 2. Timeout Budget Reduction *(Configured Bounds)*

| Operation | BEFORE Worst-Case *(25s × 2 + 0.6s)* | AFTER Worst-Case *(op_timeout × 2 + backoff)* | Reduction |
| :--- | :---: | :---: | :---: |
| **STT (`saaras:v4`)** | `50.6 s` | **`30.3 s`** (`15s × 2 + 0.3s`) | **-20.3 s (-40%)** |
| **LLM (`sarvam-105b`)** | `50.6 s` | **`24.3 s`** (`12s × 2 + 0.3s`) | **-26.3 s (-52%)** |
| **TTS (`bulbul:v4-flash`)** | `50.6 s` | **`20.3 s`** (`10s × 2 + 0.3s`) | **-30.3 s (-60%)** |
| **Translate (`sarvam-translate:v1`)** | `50.6 s` | **`20.3 s`** (`10s × 2 + 0.3s`) | **-30.3 s (-60%)** |
| **Non-retryable `400` Bad Request** | 1 attempt (25s cap) | **1 attempt** (10–15s cap, no retry) | Fail fast |
| **`429` with `Retry-After`** | Fixed `0.6s` ignore header | **Honors numeric `Retry-After` (capped `2.0s`)** | Safer rate-limit recovery |

> **Real-World Impact Note:** Live `bulbul:v4-flash` measured **`582ms`** per synthesis call in prior production checks (`VERIFIED_RELEASE_REPORT.md:43`). On a single elder link tapped 20 times inside a warm server process, caching avoids **19 live network calls (~11.1 seconds of cumulative Sarvam latency saved)**.

---

## 3. Projected Monthly Cost Savings per Active Family *(Estimates)*

Using the exact same usage assumptions from [SARVAM_COST_AND_PERFORMANCE.md](SARVAM_COST_AND_PERFORMANCE.md) (excl. 18% GST; `bulbul:v4-flash` PAYG rate `₹2.00 / 1,000 chars` from third-party summary — *confirm on `sarvam.ai` billing dashboard*):

| Usage Tier | Assumed Monthly TTS Taps (Unique Links) | BEFORE Est. Total AI Cost / Mo | AFTER Est. Total AI Cost / Mo *(w/ Cache)* | Est. Savings |
| :--- | :---: | :---: | :---: | :---: |
| **Light Family** | 4 taps (2 links) | `₹1.83` | **`₹1.11`** | **`-₹0.72` (-39%)** |
| **Average Family** | 25 taps (6 links) | `₹11.21` | **`₹4.37`** | **`-₹6.84` (-61%)** |
| **Heavy Family** | 100 taps (15 links) | `₹43.24` | **`₹12.64`** | **`-₹30.60` (-71%)** |

> **Abuse-Path Blast Radius:** Previously, looping `POST /api/v1/elder-links/public/{token}/tts` at the `6/min` IP limit could trigger `360` billable Sarvam syntheses/hour (`~₹130–₹576/hr`). With scoped immutable link caching, a single warm instance executes **1** synthesis per link instead of `360` (**-99.7% API calls**).

---

## 4. Measurement Caveats
- **Mocked vs. live:** All BEFORE/AFTER numbers in Section 1 were measured locally with `httpx.MockTransport` — they accurately measure API call elimination, filtering correctness, and Python/client lifecycle overhead, **not** production network RTT (`iad1 ↔ ap-south-1` remains unchanged because Vercel region was intentionally untouched).
- **Serverless cold starts:** Because `ScopedTtsCache` lives in process RAM, real-world cache hit rates on Vercel serverless will be lower than `100%` whenever instances recycle. Backing the cache with persistent object storage or Redis is recommended once pilot volume warrants it.
- **Unscoped callers:** Direct calls to `synthesize_speech()` without `cache_scope` intentionally bypass the cache (`tts_20_unscoped_api_hits = 20`) to uphold the zero cross-family leakage invariant.
