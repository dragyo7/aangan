> **Archived document (historical snapshot).** Superseded by [AI_AND_SARVAM.md](../AI_AND_SARVAM.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Sarvam AI Cost & Performance Analysis

**Audit Date:** 2026-12-25
**Commit Inspected:** `HEAD` (`9038cc0a4457f8d099ded0d675f174fcc8314cf4`) — *Historical baseline snapshot prior to `219e18a` TTS single-flight caching & `bf7f47e` rate limiting.*
**Discipline Notice:** This report strictly separates **(a) Published pricing**, **(b) Measured latencies**, and **(c) Usage/cost estimates**. No prices, benchmarks, or customer metrics are invented.

---

## 1. Pricing Basis (INR, Excl. GST — Fetched 2026-12-25)

| Model / API | Unit | Published PAYG Rate (INR) | Higher-Tier Rate | Source Status |
| :--- | :--- | :---: | :---: | :--- |
| **`sarvam-105b`** (input) | per 1M input tokens | **₹10.00** | — | First-party `sarvam.ai` (introductory serverless pricing) |
| **`sarvam-105b`** (cached input) | per 1M cached tokens | **₹0.25** | — | First-party `sarvam.ai` |
| **`sarvam-105b`** (output) | per 1M output tokens | **₹25.00** | — | First-party `sarvam.ai` |
| **`bulbul:v4-flash`** (TTS) | per 1,000 chars | **₹2.00** | down to ₹1.60 | Third-party summary of Sarvam pricing (`dograh.com`) — *confirm on `sarvam.ai` billing dashboard before pricing commitments* |
| **`saaras:v4`** (STT, standard) | per minute (billed/sec) | **₹0.49** | down to ₹0.38 | Third-party summary (`dograh.com`) — *confirm on `sarvam.ai` billing dashboard* |
| **`sarvam-translate:v1`** (text) | per 1,000 chars | **₹2.00** | down to ₹1.35 | Third-party summary (`dograh.com`) — *unverified on first-party `sarvam.ai` page (note: Document Translation API on `sarvam.ai` is ₹5.00/1k chars)* |

> **GST & FX Note:** All figures exclude 18% GST. Verify introductory `sarvam-105b` Token Factory rates before committing annual subscription pricing.

---

## 2. Estimated Unit Cost per Operation (Pay-As-You-Go)

Token/character counts below are **estimates** derived from Aangan's actual prompt templates (`backend/app/ai/sarvam.py:249–274, 329–354`) and payload caps (`schemas.py:379–410`):

| Operation | Model | Estimated Payload Size *(Assumption)* | Formula | Est. Cost / Op (INR) |
| :--- | :--- | :--- | :--- | :---: |
| **Voice note transcription (20s avg, 30s cap)** | `saaras:v4` | `0.33 min` (max `0.50 min`) | `0.33 × ₹0.49` | **₹0.16** *(max ₹0.25)* |
| **Memory extraction (1 note)** | `sarvam-105b` | ~`360` input tok *(~210 system + ~150 note)*, ~`120` output tok | `(360/1e6)×10 + (120/1e6)×25` | **₹0.0066** |
| **Memory extraction (retry w/o cache)** | `sarvam-105b` | Worst-case max `1,200` in, `500` out | `(1200/1e6)×10 + (500/1e6)×25` | **₹0.0245** |
| **Conversation starters (1 prep card miss)** | `sarvam-105b` | ~`380` input tok *(system + up to 8 mems, 4 dates, 3 notes)*, ~`160` output tok | `(380/1e6)×10 + (160/1e6)×25` | **₹0.0078** |
| **Elder-link TTS playback (1 tap)** | `bulbul:v4-flash` | ~`180` chars avg *(max `800` chars per `ElderLinkCreateIn`)* | `(180/1000)×₹2.00` | **₹0.36** *(max ₹1.60)* |
| **Text translation (unused in UI today)** | `sarvam-translate:v1` | ~`200` chars avg *(max `2,000` chars)* | `(200/1000)×₹2.00` | **₹0.40** *(unverified rate)* |

> **Critical Economic Insight:** **One single elder-link TTS replay (₹0.36) costs ~55× more than one `sarvam-105b` memory extraction (₹0.0066) and ~46× more than one conversation-starter generation (₹0.0078)!** Because `bulbul:v4-flash` is currently **uncached**, voice playback is by far Aangan's #1 variable AI cost driver.

---

## 3. Monthly Sarvam AI Cost per Active Family *(Estimates)*

Assuming **current uncached code at `HEAD`** (so TTS replays bill every time; Translate = 0 calls since unused in frontend). Figures exclude 18% GST and infrastructure (Supabase/Vercel).

### Usage Tier Assumptions
| Activity / Month | Light Family | Average Family | Heavy Family |
| :--- | :---: | :---: | :---: |
| Voice notes transcribed (20s avg) | 2 | 12 | 40 |
| Notes triggering `sarvam-105b` extraction | 4 | 20 | 60 |
| Uncached `/prep-card` starter misses *(with SHA-256 cache)* | 4 | 15 | 40 |
| Elder-link TTS taps (`180` chars avg, **currently uncached!**) | 4 | 25 | 100 |
| Translation calls *(unused by frontend today)* | 0 | 0 | 0 |

### Monthly Variable Cost Breakdown (INR / Family / Month)

| Cost Component | Light Family | Average Family | Heavy Family |
| :--- | :---: | :---: | :---: |
| STT (`saaras:v4`, ₹0.163/clip) | ₹0.33 | ₹1.96 | ₹6.53 |
| Memory extraction (`sarvam-105b`, ₹0.0066/note) | ₹0.03 | ₹0.13 | ₹0.40 |
| Conversation starters (`sarvam-105b`, ₹0.0078/miss) | ₹0.03 | ₹0.12 | ₹0.31 |
| **TTS (`bulbul:v4-flash`, ₹0.36/tap, uncached)** | **₹1.44** | **₹9.00** | **₹36.00** |
| Translate (currently 0 UI calls) | ₹0.00 | ₹0.00 | ₹0.00 |
| **Total AI Cost (excl. GST, current code)** | **₹1.83** | **₹11.21** | **₹43.24** |
| *Total AI Cost with 18% GST* | *₹2.16* | *₹13.23* | *₹51.02* |
| **Projected w/ Immutable Elder-Link TTS Cache** *(assuming 1 synthesis per unique link: 2 / 6 / 15 links)* | **₹1.11** | **₹4.37** | **₹12.64** |

### Takeaway for Business Model
- Even **without** TTS caching, Sarvam AI inference costs are remarkably affordable for an average family (**~₹11–₹13/mo**).
- **With** TTS caching, average family AI cost drops by **~61%** (from **₹11.21 → ₹4.37/mo**) and heavy family cost drops by **~71%** (from **₹43.24 → ₹12.64/mo**).
- If an elder link's `display_message` reaches the `800`-char max and is tapped 10 times uncached, that single link costs **₹16.00** vs **₹1.60** cached — a **10× savings**.
- Adding an **abuse/bot scenario**: because `POST /api/v1/elder-links/public/{token}/tts` allows `6/min` per IP without caching (`elder.py:233`), a single valid token looped at max rate on 1 IP could trigger `360` TTS calls/hour (`~₹130–₹576/hr` depending on message length). Caching completely neutralizes that blast radius.

---

## 4. Measured Performance & Latency Breakdown

All latency numbers below come directly from **prior recorded runs** in `VERIFIED_RELEASE_REPORT.md` and `PERFORMANCE_BENCHMARK.md` (not re-run in this read-only audit).

### 4.1 Direct Sarvam API Latencies *(Measured)*
| Endpoint / Model | Measured Latency | Source |
| :--- | :---: | :--- |
| `saaras:v4` STT (`/speech-to-text`) | **`425ms`** | `VERIFIED_RELEASE_REPORT.md:45` |
| `sarvam-105b` memory extraction (EN/HI/Hinglish/MR) | **`412–629ms`** | `VERIFIED_RELEASE_REPORT.md:41` |
| `sarvam-105b` conversation starters | **`655ms`** | `VERIFIED_RELEASE_REPORT.md:42` |
| `bulbul:v4-flash` TTS (`/text-to-speech`) | **`582ms`** (`b64_len=136416–176624`) | `VERIFIED_RELEASE_REPORT.md:43, 62` |
| `sarvam-translate:v1` (`/translate`) | **`768ms`** | `VERIFIED_RELEASE_REPORT.md:44` |

### 4.2 End-to-End Application Latencies *(Measured)*
| Endpoint | Production (`iad1` ↔ `ap-south-1` DB) | Local Postgres + Fallback | Key Bottleneck |
| :--- | :---: | :---: | :--- |
| `POST /api/v1/notes` + live `sarvam-105b` | **`8,186ms`** *(range across hostile probes: ~`6–8.5s`)* | — | Cross-region `iad1 ↔ ap-south-1` DB RTT + new TLS client + inline LLM call |
| `GET /api/v1/relatives/:id/prep-card` (miss) | **`5,155ms`** *(pre-cache)* | **`250ms`** | Cross-region DB queries + uncached live LLM call |
| `GET /api/v1/relatives/:id/prep-card` (hit) | **`4,891ms`** *(prior: no cache)* | **`219ms`** *(cached)* | Cross-region DB RTT (LLM call now skipped on cache hit) |

> **Gap Analysis:** Direct Sarvam API calls take only **`0.4s–0.8s`**, meaning **~80–90% of Aangan's user-perceived AI latency is NOT Sarvam** — it is Vercel US-East (`iad1`) ↔ Supabase Mumbai (`ap-south-1`) round trips plus per-call `httpx.AsyncClient` TLS handshakes!

---

## 5. High-ROI Cost & Performance Optimizations

| Optimization | Type | Estimated Impact *(Clearly Marked)* | Implementation Scope |
| :--- | :--- | :--- | :--- |
| **1. Cache immutable elder-link TTS audio** (keyed by `link_id + language + speaker + model`, served from Supabase Storage/CDN or LRU) | Cost + Latency + Security | **60–90% TTS cost reduction** & drops replay latency from `~582ms+` to `<100ms` (eliminates repeat-tap bill-burst) | Small (`backend/app/routers/elder.py`) |
| **2. Co-locate Vercel Functions to `bom1` (Mumbai)** | Latency | *Projected (unbenchmarked):* slashes DB RTT from ~200ms → ~5–15ms and keeps Sarvam calls inside India | Config-only (requires approval & rollback benchmark per `PERFORMANCE_BENCHMARK.md`) |
| **3. Shared `httpx.AsyncClient` singleton** | Latency | *Estimated:* saves ~80–200ms TCP/TLS handshake per Sarvam call (`sarvam.py:173`) | Small (`backend/app/ai/sarvam.py`) |
| **4. Tighten retry timeout (`25s` → `10–12s`)** | Reliability / UX | Cuts worst-case hang from **`50.6s` → `~20.6–24.6s`**; keeps Vercel serverless safely inside execution limits | Trivial (`config.py:43` + per-op overrides) |
| **5. Move `extract_memories` off blocking `POST /notes` path** (optional background task / optimistic UI) | Perceived Latency | User sees saved note instantly (`<300ms` local / `<800ms` `bom1`); proposals stream/poll cleanly | Medium (`notes.py` + `RelativeProfilePage.tsx`) |
| **6. Prompt prefix caching / deterministic rules** | Cost | Keep kinship, reminders, dates, empty-profile starters, and secret/injection filters **100% deterministic** (₹0); system prompt is already static so Sarvam cached-input billing (`₹0.25/1M`) applies if Sarvam auto-caches prefixes | Already partially implemented |
| **7. Replace raw 24kHz base64 WAV with compressed audio (if Bulbul supports MP3/Opus)** | Bandwidth + Mobile UX | *Estimated:* 6×–10× smaller payload vs `136–176 KB` base64 WAV | Small (verify Bulbul format parameter) |
| **8. Shared cache for `/prep-card` starters?** | Cost | *Low priority* — LLM starter cost is only `₹0.0078/miss`; keep simple in-memory SHA-256 cache until scale justifies Redis/DB cache | Defer |
| **9. Smaller LLM model for extraction?** | Cost | *Not worth optimizing today* — `sarvam-105b` extraction already costs **₹0.0066/note**; prioritize accuracy & safety over saving fractions of a paisa | Skip |
