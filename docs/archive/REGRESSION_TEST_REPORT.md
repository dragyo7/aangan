> **Archived document (historical snapshot).** Superseded by [AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md](../../AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Independent Regression Test Report

**Review Date:** 2026-12-25
**Mode:** Fresh test execution against the uncommitted working tree (zero source edits).

---

## 1. Automated Suite Results

| Suite | Command | Result |
| :--- | :--- | :--- |
| Backend unit, kinship, security, cache | `cd backend && python -m pytest -v` | **`34 passed, 1 warning in 5.76s`** *(Starlette `httpx2` deprecation warning only)* |
| Frontend TypeScript | `cd frontend && npm run typecheck` | **Exit `0` (0 errors)** |
| Frontend unit tests | `cd frontend && npm test` | **`vitest v4.1.12` — `4 passed (4)` in `1.11s`** |
| Frontend production build | `cd frontend && npm run build` | **Exit `0`, 0 warnings (`3.04s`)** (`index.js` `402.48 kB` / `128.15 kB` gzip; `FamilyTreePage` `200.48 kB`; `ElderViewPage` `9.12 kB`; `AuthPage` `10.42 kB`) |
| Dependency audit | `cd frontend && npm audit` | **`found 0 vulnerabilities`** (prod + dev) |

---

## 2. Targeted Review Probes

### A. Prep-Card Starter Cache Invalidation Matrix (Freshly Executed)
Tested via `scratch/check_cache_matrix.py` against an isolated temp SQLite DB with call-spy instrumentation:

| Scenario | Expected | Actual | Status |
| :--- | :---: | :---: | :---: |
| Repeat identical request | Cache hit (no recompute) | `repeat_hit_recomputed: False` (`calls: 1`) | **PASS** |
| Different owner, same relative name | Separate cache entry | `other_owner_recomputed: True` (`calls: 2`) | **PASS** |
| Cross-owner request for User 1's ID | `HTTP 404` | `cross_owner_404: 404` | **PASS** |
| **`relationship_override` changed** | Recompute | `override_label_invalidated: True` | **PASS** |
| **Important date added** | Recompute | `date_added_invalidated: True` | **PASS** |
| **Note added** | Recompute | `note_added_invalidated: True` | **PASS** |
| **Memory approved / edited** | Recompute | `memory_approved_invalidated: True`, `memory_edited_invalidated: True` | **PASS** |
| **Date / memory deleted** | Returns prior valid starters | Matched prior state's valid content-addressed entry *(correct output; not stale!)* | **PASS** |
| **Relative renamed (`full_name`: `"Old Name"` → `"New Name"`)** | Recompute | **`rename_invalidated: False`, `starter_still_has_old_name: True`** | **FAIL (MEDIUM)** |

**Finding `REG-01` (Medium):** `relative.full_name` is missing from `cache_payload` in [backend/app/routers/relatives.py](../../backend/app/routers/relatives.py). Renaming a relative can serve stale conversation starters containing the **old name** for up to 30 minutes. Fix is a 1-line addition: `"name": rel.full_name` inside `cache_payload` (plus a regression assertion).

### B. Kinship Matrix & Remaining False-`exact` Cases
- **`test_same_sex_spouses_never_misgendered_or_falsely_exact`:** 6/6 **PASS**.
- **`test_non_binary_and_unspecified_spouses_never_exact_binary_terms`:** 6/6 **PASS**.
- **`test_great_aunt_uncle_and_great_grandchild_do_not_overclaim_exact`:** 3/3 **PASS**.
- **`test_reciprocal_relationship_pairs`:** 7/7 pairs **PASS**.
- **Finding `REG-02` (Low):** Dual birth-order labels `("U", "B")` (`"Chacha / Tau ji"`) and `("S", "B")` (`"Devar / Jeth ji"`) remain marked `"exact"` even though birth order isn't tracked; `("S", "B")` also uses `spouse_g` lookup without knowing `self`'s gender (potential same-sex spouse nuance).

### C. Auth Callback & Recovery Handling
- Hash forwarding (`RequireAuth` → `/auth${window.location.hash}`) and `useLocation().hash` reactivity verified end-to-end against local Supabase + Mailpit (`7/7` pass in `research/sprint_results.json`).
- **Finding `REG-03` (Medium):** `switchMode()` in `AuthPage.tsx` does **not** clear `recoveryToken`, `password`, or `confirmPassword` when clicking `"Back to sign in"` from reset mode.

### D. Mobile Overflow & Scrolling Safety
- `Layout.tsx` uses **`overflow-x-clip`** (not `overflow-x-hidden`), which preserves `position: sticky` and vertical scrolling.
- Verified `0/38` horizontal overflows across `320px`–`1280px` on all 6 screens + valid/ended Elder View (`research/sprint_results.json`).
- **Untested here:** `tests/e2e/test_aangan_e2e.py` updated selectors (`"Sign in to Aangan"`, `"This family link has ended"`, `exact=True`) were **not** re-run after the edit; re-run before pushing!
