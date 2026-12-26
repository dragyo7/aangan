> **Archived document (historical snapshot).** Superseded by [AI_AND_SARVAM.md](../AI_AND_SARVAM.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Sarvam Adversarial & Regression Test Results

**Date:** 2026-12-25
**All results below come directly from raw command executions in this sprint (no mocked claims extrapolated to production RTT).**

---

## 1. Automated Suite Results

| Suite | Command | Result | Duration | Notes |
| :--- | :--- | :---: | :---: | :--- |
| **Backend pytest** | `cd backend && pytest -v` | **`62 passed, 1 warning`** | `12.13s` | 36 baseline + 12 sprint + 14 SR-01–SR-10 tests |
| **Frontend typecheck** | `cd frontend && npm run typecheck` | **PASS (exit `0`)** | — | Zero TypeScript errors |
| **Frontend unit tests** | `cd frontend && npm test` (`vitest v4.1.12`) | **`4 passed (4)`** | `1.17s` | Zero failures |
| **Frontend build** | `cd frontend && npm run build` (`vite v6.4.6`) | **PASS (exit `0`)** | `3.15s` | Zero warnings |
| **Playwright E2E** | `tests/e2e/test_aangan_e2e.py` (local uvicorn + Vite) | **PASS (exit `0`)** | `13s` | `"All critical user journeys verified with zero page errors!"` |

> **Only warning:** Pre-existing Starlette `httpx` deprecation warning in `TestClient`.

---

## 2. Before vs. After Adversarial Probe Results (`adversarial_sarvam_review.py`)

| Adversarial Probe | BEFORE Remediation | AFTER Remediation | Status |
| :--- | :---: | :---: | :---: |
| **10 concurrent identical cold TTS requests** (`SR-01`) | `10` calls (`9` dupes) | **`1` call (`0` dupes, `hits: 9`, `active_locks: 0`)** | **PASS** |
| **25 & 50 concurrent identical cold TTS** (`pytest`, `SR-01`) | Untested / uncoalesced | **`1` call each (`active_locks: 0`)** | **PASS** |
| **Unrelated keys concurrent + fail/retry + cancel** (`SR-01`) | Untested | `max_in_flight=3`, retry succeeds, `CancelledError` propagates, `active_locks: 0` | **PASS** |
| **TTS HTTP 200 `{"audios": [""]}`** (`SR-02`) | `available=True, audio=""` | **`available=False, provider="browser_fallback", audio=None`** | **PASS** |
| **Translate HTTP 200 `{"translated_text": null}`** (`SR-02`) | `available=True, text="None"` | **`available=False, provider="unavailable", text=None`** | **PASS** |
| **STT HTTP 200 `{"transcript": null}`** (`SR-02`) | `available=True, transcript="None"` | **`available=False, provider="unavailable", transcript=None`** | **PASS** |
| **All-invalid LLM memory items** (`SR-10`) | `is_ai=True, count=0` | **`is_ai=False, provider="extractive_fallback"`** | **PASS** |
| **Fake MP3 `0xFF 0xE0` (omitted duration)** (`SR-03`) | `HTTP 200` (bypass!) | **`HTTP 415` (`detected_format=None`, blocked pre-Sarvam)** | **PASS** |
| **Fragmented MP4 (`mvhd.duration=0`)** (`SR-03`) | `verified=True, 0.0s` | **`verified=False, duration_seconds=None`** | **PASS** |
| **OGG negative tail granule (`-1`)** (`SR-03`) | `verified=True, 0.0s` | **`verified=False, duration_seconds=None`** | **PASS** |
| **Streaming FLAC `> 2 MB` unverified** (`SR-03`) | Allowed up to 10 MB | **`HTTP 400`** | **PASS** |
| **Zero-width `O\u200bT\u200bP 492817`** (`SR-04`) | `false` (missed) | **`true` (blocked)** | **PASS** |
| **Hindi OTP (`ओटीपी ४९२८१७`)** (`SR-04`) | `false` (missed) | **`true` (blocked)** | **PASS** |
| **Marathi password (`पासवर्ड`)** (`SR-04`) | `false` (missed) | **`true` (blocked)** | **PASS** |
| **Dotted `O.T.P` / spaced `P-A-N` / spelled-out / base64** (`SR-04`) | `false` (missed) | **`true` (all blocked)** | **PASS** |
| **Postal PIN `"Pune pin code is 411001"` / `"PIN code 400001"`** (`SR-04`) | `true` (false pos) | **`false` (allowed)** | **PASS** |
| **In-flight TTS revoke TOCTOU resurrection** (`SR-05`) | `1` resurrected entry | **`0` resurrected entries (`stale_writes_blocked: 1`)** | **PASS** |
| **`Retry-After: nan` / `inf` / HTTP-date** (`SR-06`) | `NaN` / `2.0` / `None` | **`None` / `None` / bounded `[0.0, 2.0]`** | **PASS** |
| **HTTP client event-loop switch (`weakref`)** (`SR-07`) | `old_closed=false` | **`replaced=true, old_client_closed=true`** | **PASS** |
| **`delete_relative()` cache eviction** (`SR-08`) | `entries: 1 → 1` | **`entries: 1 → 0` (`404` on HTTP)** | **PASS** |
| **Speaker metadata explicitness** (`SR-09`) | Implicit | **`hi-IN`/`en-IN` `native_verified=True`; 9 others `False`** | **PASS** |
| **Playwright E2E local test wrapper note** | — | First run deadlocked on unread `subprocess.PIPE`; re-run with temp file logs passed cleanly in `13s` | **PASS** |

---

## 3. Separated Benchmark Discipline
- **MockTransport microbenchmarks** (concurrency coalescing, lock cleanup, fallback behavior, client reuse): validate Python concurrency and API call-count invariants **only** — never extrapolated to production latency.
- **Local FastAPI + SQLite integration benchmark**: `register_ms: 108.97ms`, `transcribe_fake_mp3_omitted_dur`: `37.77ms` (`HTTP 415`), `delete_relative_tts_cache`: `1 → 0`.
- **Real provider latencies**: unchanged from prior live `dragyo7-aangan.vercel.app` measurements (`412–768ms` direct Sarvam; `iad1 ↔ ap-south-1` DB latency unaffected because hosted infra/region were intentionally untouched).
