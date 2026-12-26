> **Archived document (historical snapshot).** Superseded by [RELEASE_AND_OPERATIONS.md](../RELEASE_AND_OPERATIONS.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Performance Benchmark & Vercel Region Plan

**Date:** 2026-12-25
**Safety Constraint:** **No production region change or deploy was performed.**

---

## 1. Cross-Region Production vs. Local Postgres Benchmark (Actual Measured Data)

| Endpoint | Production (`iad1` ↔ Supabase `ap-south-1`, `a3234cb`) | Local (`127.0.0.1` Postgres 17 + offline fallback) | Gap Factor | Primary Bottleneck |
| :--- | :---: | :---: | :---: | :--- |
| `POST /api/v1/demo/seed` | **`9,077ms`** *(prior run `7,750ms`)* | **`313ms`** | **~25×–29×** | Cross-region US-East ↔ Mumbai TCP/TLS + serial ORM inserts (~18 round trips) |
| `GET /api/v1/auth/me` | **`7,734ms`** | *<100ms local* | **>50×** | Cold serverless start + JWKS fetch + `iad1 ↔ ap-south-1` DB queries |
| `GET /api/v1/relatives` (11 rows, batched) | **`2,842ms`** | *<150ms local* | **~19×** | Cross-region `iad1 ↔ ap-south-1` RTT (~180–220ms/round-trip × ~5 queries + TLS) |
| `GET /api/v1/dashboard` | **`3,952ms`** | — | — | Same cross-region RTT |
| `GET /api/v1/relatives/:id/prep-card` (Call 1 — miss) | **`5,155ms`** *(live `sarvam-105b`)* | **`250ms`** *(fallback)* | **~20×** | Cross-region DB + uncached live LLM call (~650ms Sarvam + DB) |
| `GET /api/v1/relatives/:id/prep-card` (Call 2 — hit) | **`4,891ms`** *(prior: **no cache**)* | **`219ms`** *(now **cached**)* | — | Fixed starter re-generation via content-addressed SHA-256 cache! |

---

## 2. Implemented Safe Caching (Zero Stale-Data Risk)
- **Where:** [backend/app/routers/relatives.py](../../backend/app/routers/relatives.py) (`_starter_cache`).
- **Cache Key:** `SHA-256(owner_id, relative_id, relationship_label, sarvam_configured, approved_memories[], upcoming_dates[], recent_note_summaries[])`.
- **Correctness Guarantee:** Any edit, approval, addition, or deletion of a memory, date, note, or relationship label changes the key hash immediately → **impossible to serve stale starters**.
- **Safety Guard:** Bounded `256` entries + `30-min` TTL + **never caches transient AI outage fallbacks** when `SARVAM_API_KEY` is configured.
- **Expected Prod Impact:** Cuts ~`650–2,000ms` + 1 LLM call on every repeated `/prep-card` open! (Measured unit test confirms `calls == 1` on repeat, `calls == 2` after adding a note.)
- **Also fixed:** Singleton `fetchAuthConfigOnce()` eliminates duplicate `/api/v1/auth/config` calls on initial page load (`2 → 1`).

---

## 3. Vercel Region Change Proposal (NOT Applied Yet — Requires Approval)

- **Diagnosis:** Vercel serverless functions currently execute in **`iad1` (Washington, D.C.)** while Supabase `aangan-staging` (`iztmnebiychpsbxcqvvp`) sits in **`ap-south-1` (Mumbai)** AND Sarvam AI runs in India (`api.sarvam.ai`). Every SQL query and AI call crosses two oceans (~180–250ms extra RTT *per query*).
- **Proposed Change (after your approval):** Set `"regions": ["bom1"]` (Mumbai, India) on the backend service in `vercel.json` (or Vercel Project Settings → Functions → Region → `bom1`).
- **Projected Benefit *(Estimate — verify by benchmark!)*:** Dropping `iad1 ↔ ap-south-1` (~200ms RTT) to `bom1 ↔ ap-south-1` (~5–15ms RTT) should reduce `/relatives` from `~2.8s` → **`~0.4s–0.7s`**, `/demo/seed` from `~9.1s` → **`~0.8s–1.5s`**, and `/prep-card` (cache hit) from `~4.9s` → **`~0.5s–0.9s`**.
- **Rollback Plan (1-Minute Safe Revert):**
  1. Keep current `READY` deployment ID (`dpl_2HScHFVcP2ncbCDftmigkWp8QEdj` on `a3234cb`) recorded before changing region.
  2. If `bom1` shows errors, higher cold starts, or Vercel Services beta incompatibilities: revert `"regions"` in `vercel.json` (or promote previous `dpl_2HScHFVcP2ncbCDftmigkWp8QEdj` instantly in Vercel Dashboard → **Instant Rollback**).
  3. Benchmark `/health`, `/relatives`, `/dashboard`, `/prep-card` (miss + hit) before and after in the same script to confirm improvement.
