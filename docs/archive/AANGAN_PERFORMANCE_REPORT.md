> **Archived document (historical snapshot).** Superseded by [RELEASE_AND_OPERATIONS.md](../RELEASE_AND_OPERATIONS.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Performance Report

**Date:** 2026-12-25
**Measurement Discipline:** Strictly separates **(a) Frontend production bundle measurements**, **(b) Local dev / mocked measurements**, and **(c) Prior live production measurements**. No production RTT is extrapolated from local/mocked benchmarks.

---

## 1. Production Bundle Size (Before vs. After Phase C–D)

Measured directly via `cd frontend && npm run build` (`vite v6.4.6`):

| Asset | BEFORE (`219e18a`) | AFTER (This Sprint) | Delta |
| :--- | :---: | :---: | :---: |
| `index.html` | `1.26 kB` (`0.61 kB` gz) | `1.26 kB` (`0.61 kB` gz) | `0` |
| `dist/assets/index-*.css` | `37.11 kB` (`7.26 kB` gz) | `39.09 kB` (`7.77 kB` gz) | **`+0.51 kB` gz** |
| `dist/assets/index-*.js` (main app) | `402.48 kB` (`128.16 kB` gz) | `403.20 kB` (`128.36 kB` gz) | **`+0.20 kB` gz** |
| `dist/assets/FamilyTreePage-*.js` (lazy `/tree`) | `200.48 kB` (`65.37 kB` gz) | `200.48 kB` (`65.37 kB` gz) | `0` |
| `dist/assets/RelativeProfilePage-*.js` (lazy) | `33.47 kB` (`9.20 kB` gz) | `33.53 kB` (`9.26 kB` gz) | `+0.06 kB` gz |
| `dist/assets/DashboardPage-*.js` (lazy) | `10.63 kB` (`3.20 kB` gz) | `11.10 kB` (`3.37 kB` gz) | `+0.17 kB` gz |
| `dist/assets/ElderViewPage-*.js` (lazy) | `9.12 kB` (`3.32 kB` gz) | `9.38 kB` (`3.38 kB` gz) | `+0.06 kB` gz |
| **Total new npm dependencies** | `0` | **`0`** | Pure CSS motion avoided ~35–50 kB gz! |

---

## 2. Caching, Connection Pooling & Cost Efficiency *(Already Hardened in `219e18a`)*
- **Elder-link TTS cache + single-flight (`tts_cache.py`):**
  - Sequential `20` repeat taps → **`1` API call (-95%)** (`MockTransport`).
  - Concurrent `10 / 25 / 50` cold taps → **`1` API call each** (`0` duplicates).
  - Multi-link `25` taps across `5` links → **`5` API calls (-80%)**, est. PAYG cost `₹9.00 → ₹1.80`.
- **Prep-card starter cache (`relatives.py`):** Content-addressed SHA-256 cache (`1800s`, `256` entries) keyed on `owner`, `rel`, `name`, `rel_label`, `sarvam`, `memories`, `dates`, `notes`.
- **Pooled `httpx.AsyncClient` (`client.py`):** `max_connections=20`, `max_keepalive_connections=10`, `keepalive_expiry=30s`, `weakref.ref(loop)` safe lifecycle.
- **Per-op timeouts:** STT `15s`, LLM `12s`, TTS `10s`, Translate `10s` (worst-case retry down from `50.6s`).

---

## 3. Local Dev Route Load Measurements *(Playwright, `127.0.0.1` Vite + SQLite)*
| Route | Measured `networkidle` Load Time |
| :--- | :---: |
| `/auth` | `839.1 ms` |
| `/` (Dashboard, 10 `[DEMO]` relatives) | `1,007.9 ms` |
| `/relatives` | `880.8 ms` |
| `/tree` (`@xyflow/react` lazy chunk) | `886.7 ms` |

---

## 4. Known Production Bottleneck *(Unchanged — Requires Approval)*
- **Vercel region mismatch (`iad1` ↔ `ap-south-1`):** Prior live benchmarks on `dragyo7-aangan.vercel.app` (`a3234cb`) measured **`2,842–9,077ms`** on DB-heavy routes vs **`<313ms`** local due to US-East ↔ Mumbai round trips (while direct Sarvam API calls take only **`412–768ms`**).
- **Recommended next step (after approval):** Benchmark `"regions": ["bom1"]` in `vercel.json` with `dpl_2HScHFVcP2ncbCDftmigkWp8QEdj` retained for instant rollback.
- **No Redis added yet:** Per instruction, single-process caching + rate limiting is appropriate for a controlled pilot; add shared Redis/Storage only when multi-instance production traffic justifies operational cost.
