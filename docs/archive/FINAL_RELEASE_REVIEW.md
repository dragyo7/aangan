> **Archived document (historical snapshot).** Superseded by [AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md](../../AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Final Read-Only Release Review (`HEAD` `219e18a`)

**Date:** 2026-12-25
**Reviewed Range:** `17f2d39..219e18a` (4 local unpushed commits, `62` files changed, `+5,098 / -376` lines)
**Mode:** Strictly read-only review. Zero existing files modified, zero commits, zero pushes, zero PRs, zero deploys, zero hosted infrastructure changes.

---

## 1. Executive Verdict

**Push Readiness (4 Local Commits `2e3d8ab` → `b4f969f` → `9038cc0` → `219e18a`):** **`Ready to Push (for Controlled Staging / Pilot)`** — **NOT** yet approved for broad public GA launch without addressing the pre-GA production items in Section 6.

- **Code, tests & security hygiene across `17f2d39..219e18a`:** Clean, well-scoped, zero leaked secrets, zero `.env`/`.db`/`.png` files tracked (only `.env.local.example` with `<local-postgres-password>` placeholder).
- **Fresh verification at `HEAD` `219e18a`:** Backend **`62/62`**, Frontend **`typecheck` + `4/4` Vitest + `vite build`**, and local Playwright E2E **`PASS` (`0` page errors)**.
- **Claims accuracy in the 3 committed remediation reports:** Substantially accurate and backed directly by implementation & tests, with minor precision caveats noted in Section 3 (`R-01`, `R-02`).

---

## 2. Commit Range Inventory (`17f2d39..219e18a`)

| Commit | Files | Scope Summary | Status |
| :--- | :---: | :--- | :---: |
| `2e3d8ab` | 6 | Local Supabase CLI (`3.8.0`) + Mailpit config, `.env.local.example`, `.gitignore`, `scripts/setup_local_env.py`, `LOCAL_SUPABASE_DEV.md` | **Clean** |
| `b4f969f` | 15 | Kinship confidence & `("S","B")` edge fixes, password recovery UI/token clearing, `prep-card` SHA-256 cache incl. `relative.full_name`, mobile 390px overflow fixes, regression tests | **Clean** |
| `9038cc0` | 23 | Product validation, remediation plan, independent review pack & redacted JSON artifacts (all 18 QA PNGs excluded) | **Clean** |
| `219e18a` | 20 | SR-01–SR-10 Sarvam hardening (`audio.py`, `client.py`, `safety.py`, `tts_cache.py`, `sarvam.py`, routers, 2 test suites, 3 remediation reports) | **Clean** |

**Secret / Banned-File Scan (`17f2d39..219e18a`):**
- Tracked `.env`/`.db`/`.png`/`.jpg`/`.sqlite` matches: **only `.env.local.example`** (placeholder template).
- Non-markdown credential scan (`SARVAM_API_KEY=...`, `postgres.*@`, `eyJ...`): **0 real secrets** (only `<local-postgres-password>` placeholder and `SARVAM_API_KEY=\n`).

---

## 3. Independent Verification of SR-01–SR-10 & Committed Report Claims

| ID | Implementation Verified? | Report Claim Matches Code & Tests? | Independent Notes |
| :--- | :---: | :---: | :--- |
| **SR-01** Single-flight TTS | **Yes** | **Yes** | `ScopedTtsCache.single_flight()` (`tts_cache.py`) uses ref-counted per-`(loop_id, key)` `asyncio.Lock` on the shared cache singleton (works across per-request `SarvamAIProvider` instances). Parametrized tests confirm `10/25/50` concurrent identical calls hit upstream `1` time; unrelated keys run concurrently; errors & cancellations release locks cleanly. |
| **SR-02** Strict payload validation | **Yes** | **Yes** | `_non_empty_str()` and `_extract_chat_content()` eliminate `"None"` stringification and `[""]` / `["   "]` empty audio successes across `transcribe_audio`, `translate_text`, `synthesize_speech`, `extract_memories`, and `generate_conversation_starters`. |
| **SR-03** Audio signature & duration | **Yes (with nuance)** | **Mostly (`R-01`)** | Strict MPEG frame check rejects fake `0xFF 0xE0` (`HTTP 415`), fragmented MP4 `mvhd=0` and OGG negative granule return `duration_verified=False`, and unverified uploads `> 2 MB` return `HTTP 400`. **Nuance:** a valid streaming WebM/FLAC/AAC **under 2 MB** (~4 min at 64 kbps Opus) with omitted `duration_seconds` still reaches Sarvam. |
| **SR-04** Multilingual secret filter | **Yes (with nuance)** | **Mostly (`R-03`)** | NFKC + Unicode `Cf` strip + Devanagari digits + Hindi/Marathi keywords + collapsed abbreviations + spelled-out codes w/ context + single-pass standard base64 decode; postal PIN codes (`411001`, `400001`) allowed. URL-safe base64 (`-`/`_`) and hex-encoded secrets remain un-decoded. |
| **SR-05** Revocation generation guard | **Yes** | **Yes** | `_scope_generations` increments atomically in `evict_scope()`; `synthesize_speech()` snapshots `expected_gen` before remote fetch and refuses post-revoke write-back (`stale_writes_blocked: 1`, `0` resurrected entries). |
| **SR-06** `Retry-After` hygiene | **Yes** | **Yes** | `math.isfinite()` rejects `NaN` & `±Infinity`; RFC 9110 HTTP-date parsed and clamped to `[0.0, 2.0]s`. |
| **SR-07** HTTP client lifecycle | **Yes** | **Yes** | `weakref.ref(loop)` + `loop.is_closed()` fixes Python `id()` reuse across short-lived loops; retired clients are closed cleanly; `SarvamAIProvider.aclose()` cleans up test transports. |
| **SR-08** `delete_relative` eviction | **Yes** | **Yes** | Queries child `ElderLink.id`s before `db.delete(rel)` and evicts `elder_link:{id}` scopes post-commit (`1 → 0`). |
| **SR-09** Explicit speaker metadata | **Yes** | **Yes** | `list_verified_tts_speakers()` marks only `hi-IN` (`kavya_hi_conversational`) & `en-IN` (`simran_en_customer`) as `native_verified: True`; 9 regional languages explicitly report `False` / `default_fallback` without inventing IDs. |
| **SR-10** All-invalid LLM fallback | **Yes** | **Yes** | Tracks `invalid_items`; delegates to `extractive_fallback` when a non-empty list yields zero valid items and `dropped == 0`. |

---

## 4. Severity-Ranked Findings Table

| ID | Severity | Finding | Category | Status |
| :--- | :---: | :--- | :--- | :--- |
| **R-01** | **Low–Med** | **Unverified streaming audio ≤2 MB can exceed 30s MVP cap:** Valid streaming WebM/FLAC/AAC under `2 MB` with omitted `duration_seconds` still reaches Sarvam (~4 min at 64 kbps Opus). | Audio validation | Accepted for pilot; consider tightening or client-duration check for GA |
| **R-02** | **Low–Med** | **Stale claims in 5 untracked Sarvam docs:** Pre-sprint audits describe fixed issues (`zero TTS caching`, `hardcoded speaker`, `25s×2 timeout`, `sarvam_error` STT) as still broken. | Documentation accuracy | Do **not** commit verbatim without archival disclaimer (see Section 5) |
| **R-03** | **Low** | **URL-safe base64 / hex secrets & novel obfuscation not decoded:** `safety.py` decodes standard base64 only; spelled-out secrets without keyword context or creative phrasing still require human review. | Secret filtering | Defense-in-depth limit (user approval gate remains primary safety net) |
| **R-04** | **Medium (Pre-GA)** | **In-memory cache & rate limiter reset across serverless instances/cold starts:** `ScopedTtsCache` and `SlidingWindowRateLimiter` are per-process RAM — single-flight & cache hit rates degrade under Vercel horizontal scaling. | Multi-instance scale | Move to shared Redis / Supabase Storage before public GA |
| **R-05** | **Medium (Pre-GA)** | **LLM endpoints lack rate limiting:** `POST /api/v1/notes`, `POST /api/v1/notes/{id}/propose-memories`, and `GET /api/v1/relatives/{id}/prep-card` still have no `rate_limiter.check(...)`. | Cost / abuse | Track for next short hardening PR |
| **R-06** | **Medium (Pre-GA)** | **9 of 11 TTS languages lack verified native personas:** `mr-IN`, `ta-IN`, `te-IN`, `bn-IN`, `gu-IN`, `kn-IN`, `ml-IN`, `pa-IN`, `od-IN` fall back to `kavya_hi_conversational`. | Multilingual UX | Populate `SARVAM_TTS_SPEAKERS_JSON` from Sarvam Voices dashboard & live-test |
| **R-07** | **Low** | **Dead frontend-unused API endpoints remain:** `POST /api/v1/voice/synthesize` and `POST /api/v1/voice/translate` are backend-only (shown as `Translation` model in `SettingsPage.tsx:126`). | Surface hygiene | Wire to UI or remove in a future cleanup PR |
| **R-08** | **Low** | **Cosmetic test name mismatch:** `test_sarvam_llm_memory_extraction_uses_v2_and_strict_schema` still references `strict_schema` though payload uses `json_object`. | Test hygiene | Optional rename later |

---

## 5. Triage of the 7 Untracked Sarvam Documents

| Document | Unique Value | Outdated / Contradictory Claims vs `219e18a` | Status | Recommendation |
| :--- | :--- | :--- | :---: | :--- |
| **`SARVAM_COST_AND_PERFORMANCE.md`** | **High** — Only doc with 2026 published INR pricing, unit-cost formulas, light/avg/heavy monthly tables & measured `412–768ms` direct latencies | Says TTS is *"currently uncached"* and `iad1` baseline applies (code now caches TTS) | **Keep w/ historical note** | **Commit separately** after adding a 1-line banner: *Baseline snapshot at `9038cc0` before `219e18a` TTS caching.* |
| **`SARVAM_PRODUCT_OPPORTUNITIES.md`** | **High** — Disciplined product filter (what to build vs defer/skip, incl. voice-agent AI & cloning rejections) | Mentions *"hardcoded `kavya_hi_conversational`"* (partially replaced by `hi-IN`/`en-IN` map) | **Keep w/ minor banner** | **Commit separately** (valuable strategy doc) |
| **`SARVAM_INTEGRATION_AUDIT.md`** | **Medium** — Full model/endpoint/config inventory table | **Outdated:** claims zero TTS caching, no post-LLM secret filter, `sarvam_error` STT, `50.6s` timeout, dead schemas | **Superseded by `219e18a`** | **Do NOT commit as current** — archive locally or mark superseded if keeping history |
| **`SARVAM_OPTIMISATION_RESULTS.md`** | **Medium** — Unique before/after `MockTransport` table (`9,907ms → 0.03ms`, `25 → 5`, timeout reductions) | Pre-SR-01–SR-10 snapshot (before single-flight & `weakref` fix) | **Partially superseded** | **Skip** (key results captured in `SARVAM_ADVERSARIAL_TEST_RESULTS.md`) |
| **`SARVAM_RELIABILITY_IMPLEMENTATION.md`** | **Low** — Superseded draft implementation summary | Pre-remediation (`id(loop)`, no single-flight, bare `0xFF 0xE0` MP3, no gen guard) | **Superseded** | **Skip / delete locally later** |
| **`SARVAM_SECURITY_AND_CONCURRENCY_REVIEW.md`** | **Medium** — Historical record of how SR-01–SR-10 were discovered | Lists SR-01–SR-10 as **FAIL / `Needs Changes`** (contradicts `219e18a`!) | **Superseded (historical)** | **Skip** (or commit only inside `docs/archive/` clearly marked *Resolved in `219e18a`*) |
| **`SARVAM_RELEASE_READINESS.md`** | **None** — Superseded `Needs Changes` gate table | Contradicts `SARVAM_UPDATED_RELEASE_READINESS.md` (`Safe to Commit`) | **Duplicate / Superseded** | **Skip** |

> **Summary Recommendation:** Keep local screenshots (`research/screenshots/`, `research/sprint_screenshots/`) untracked. If you want a single clean docs follow-up commit later, commit **only** `SARVAM_COST_AND_PERFORMANCE.md` and `SARVAM_PRODUCT_OPPORTUNITIES.md` (with a 1-line `9038cc0` baseline note). Leave the other 5 superseded working drafts out of `main` so readers never hit contradictory `Needs Changes` reports.

---

## 6. Exact Fresh Test Outputs (Rerun at `HEAD` `219e18a`)

### Backend (`cd backend && pytest -v`)
```text
platform win32 -- Python 3.12.10, pytest-8.3.4, pluggy-1.5.0
collected 62 items
... (all 62 tests PASSED) ...
%APPDATA%\Python\Python312\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
======================= 62 passed, 1 warning in 12.10s ========================
```

### Frontend (`cd frontend && npm run typecheck && npm test && npm run build`)
```text
> aangan-frontend@0.1.0 typecheck
> tsc --noEmit          (exit 0)

> aangan-frontend@0.1.0 test
> vitest run
 RUN  v4.1.12 D:/Apnapan/Call-Family-More/frontend
 ✓ src/lib/utils.test.ts (4 tests) 3ms
 Test Files  1 passed (1)
      Tests  4 passed (4)
   Duration  1.15s

> aangan-frontend@0.1.0 build
> tsc -b && vite build
vite v6.4.6 building for production...
✓ 1752 modules transformed.
dist/index.html                                1.26 kB │ gzip:   0.61 kB
dist/assets/FamilyTreePage-DINGBjRx.js       200.48 kB │ gzip:  65.37 kB
dist/assets/index-CL6kR8Cz.js                402.48 kB │ gzip: 128.16 kB
✓ built in 3.13s       (exit 0, 0 warnings)
```

### Playwright E2E (`tests/e2e/test_aangan_e2e.py` via fresh local uvicorn + Vite)
```text
Command exited with code 0 (Duration: 13s)
E2E PASSED: All critical user journeys verified with zero page errors!
```

---

## 7. Verified Behaviour vs. Untested Assumptions

### Verified Behaviour (Proven Directly by Code & Fresh Executions)
- All 62 backend tests, frontend typecheck/tests/build, and local Playwright E2E pass on `HEAD` `219e18a`.
- Zero real secrets, `.env`, `.db`, or `.png` files exist in `17f2d39..219e18a`.
- Deterministic zero-LLM kinship, cycle prevention, password recovery UI/token clearing, `prep-card` SHA-256 invalidation, and mobile overflow fixes are committed cleanly in `b4f969f`.
- SR-01 single-flight coalescing (`10/25/50` → `1`), SR-02 null/empty rejection, SR-03 strict container signatures + `2 MB` unverified cap, SR-04 NFKC/Indic/obfuscation filtering + postal PIN allowlist, SR-05 revocation generation guard, SR-06 finite/HTTP-date `Retry-After`, SR-07 `weakref` loop-switch client closing, SR-08 `delete_relative` cache eviction, SR-09 explicit speaker metadata, and SR-10 all-invalid LLM fallback are all implemented and passing.
- Prior live production checks (on earlier commit `a3234cb`, `https://dragyo7-aangan.vercel.app`) verified real Supabase `ES256` Auth, Postgres, `saaras:v4`, `sarvam-105b`, `bulbul:v4-flash`, and `sarvam-translate:v1`.

### Untested Assumptions (Do NOT Claim Verified Yet)
- **Live post-`219e18a` deployment:** None of the 4 local commits (`2e3d8ab`–`219e18a`) have been pushed, CI-verified on GitHub Actions, or deployed/tested live on `https://dragyo7-aangan.vercel.app`.
- **Real mobile HI/MR/Hinglish/elder-voice STT accuracy:** `saaras:v4` has not been tested against noisy real-world phone microphone recordings.
- **Physical Android & WhatsApp in-app browser playback:** `data:audio/wav;base64` playback in `ElderViewPage.tsx`, autoplay policies, and touch targets remain pending (`ANDROID_TESTING_CHECKLIST.md`).
- **Regional TTS accent quality (9 languages):** Only `hi-IN` & `en-IN` have verified native persona IDs; the other 9 fall back to `kavya_hi_conversational`.
- **Sarvam pricing third-party figures:** `bulbul:v4-flash` (`₹2.00/1k chars`), `saaras:v4` (`₹0.49/min`), and `sarvam-translate:v1` (`₹2.00/1k chars`) should be confirmed against your live Sarvam billing dashboard before public pricing commitments.
- **Multi-instance serverless behavior:** Single-flight locks, TTS cache, and rate limiting have only been verified inside a single Python process.
- **Vercel `bom1` co-location speedup:** Projected RTT improvement remains unbenchmarked and unapplied.

---

## 8. Recommended Commit & Push Plan (Awaiting Approval)

1. **Push Ready:** All 4 local commits (`2e3d8ab`, `b4f969f`, `9038cc0`, `219e18a`) are clean and safe to push to `origin/main` to trigger GitHub Actions CI + Vercel staging/production deployment (followed by live health + smoke checks against `dragyo7-aangan.vercel.app`).
2. **Optional Follow-Up Docs Commit:** Commit `FINAL_RELEASE_REVIEW.md` (and optionally `SARVAM_COST_AND_PERFORMANCE.md` + `SARVAM_PRODUCT_OPPORTUNITIES.md` with a `9038cc0` baseline disclaimer). Discard or archive the 5 superseded working-draft Sarvam reports locally.
3. **Do NOT deploy to broad public GA** until completing: (a) live post-push verification, (b) `ANDROID_TESTING_CHECKLIST.md` on physical Android hardware, (c) `SARVAM_TTS_SPEAKERS_JSON` regional voices, (d) LLM endpoint rate limits, and (e) shared Redis/Storage cache & rate limiting when traffic scales.

*Review complete. No files were modified (only this report created), and no git mutations or deployments occurred. Waiting for your approval.*
