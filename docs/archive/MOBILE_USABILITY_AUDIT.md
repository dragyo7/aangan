> **Archived document (historical snapshot).** Superseded by [PRODUCT_OVERVIEW.md](../PRODUCT_OVERVIEW.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Mobile & Elder Usability Audit

**Date:** 2026-12-25
**Verified Locally Against:** Vite React (`:5173`) + FastAPI (`:8001`) + Local Supabase (`:54321`)
**Raw Results:** [research/sprint_results.json](../../research/sprint_results.json) · Screenshots in `research/sprint_screenshots/`

---

## 1. Root Cause of `390px` Dashboard Overflow & Fixes Applied
- **Previous Failure (Live QA on `a3234cb`):** `dashboard_mobile_overflowX: true` on `390×844` (`05_dashboard_mobile.png`), and `/auth` pushed `Sign in` down to `y=623` (CTA `y=1105`).
- **Root Cause:** CSS Grid children in `DashboardPage.tsx`, `RelativeProfilePage.tsx`, and `FamilyTreePage.tsx` lacked `min-w-0` (defaulting to `min-width: auto`), allowing wide flex/badge content to push the column wider than `390px`. On `/auth`, the 4 marketing bullets rendered unconditionally above the form on narrow phones.
- **Fixes Applied:**
  1. Added `min-w-0` on grid children in `DashboardPage.tsx`, `RelativeProfilePage.tsx`, and `FamilyTreePage.tsx`, plus `min-w-0 overflow-x-clip` on `<main>` in `Layout.tsx`.
  2. Hid secondary hero bullets below `sm` on `AuthPage.tsx` and added a compact top-right **`Sign in`** jump button on `<lg`.
  3. Replaced stark raw-404 broken Elder Link screen in `ElderViewPage.tsx` with a warm, reassuring screen featuring the Aangan logo, plain English + Hindi reassurance, and a clear WhatsApp/phone call-back instruction (`elder_ended_warm_360.png`).

---

## 2. Full 38-Check Viewport × Screen Overflow Matrix (`true` = overflow)

| Screen | `320px` | `360px` | `390px` | `412px` | `768px` | `1280px` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Dashboard (`/`)** | `false` ✅ | `false` ✅ | `false` ✅ | `false` ✅ | `false` ✅ | `false` ✅ |
| **Family (`/relatives`)** | `false` ✅ | `false` ✅ | `false` ✅ | `false` ✅ | `false` ✅ | `false` ✅ |
| **Prep Card (`/relatives/:id`)** | `false` ✅ | `false` ✅ | `false` ✅ | `false` ✅ | `false` ✅ | `false` ✅ |
| **Family Tree (`/tree`)** | `false` ✅ | `false` ✅ | `false` ✅ | `false` ✅ | `false` ✅ | `false` ✅ |
| **Reminders (`/reminders`)** | `false` ✅ | `false` ✅ | `false` ✅ | `false` ✅ | `false` ✅ | `false` ✅ |
| **Settings (`/settings`)** | `false` ✅ | `false` ✅ | `false` ✅ | `false` ✅ | `false` ✅ | `false` ✅ |
| **Elder View — Valid (Hindi)** | — | `false` ✅ | — | — | — | — |
| **Elder View — Ended / Invalid** | — | `false` ✅ | — | — | — | — |

**Total horizontal overflow failures:** **`0 / 38`!**

---

## 3. Elder-Link Journey Inspection
- **Valid Hindi greeting (`360×740`):** Renders crisp Devanagari text, generous touch targets (`min-h-[64px]`), audio Play/Stop toggle, 0 overflow, zero private data leakage.
- **Revoked mid-session:** Immediately transitions to **`This family link has ended`** (`HTTP 410`) with reassuring English + Hindi copy and no scary error codes.
- **Remaining physical device checks (unexecuted):** Real Android mic permission deny/allow, TalkBack screen-reader pass, Android system Large Font scaling, and WhatsApp link-preview check — tracked in [ANDROID_TESTING_CHECKLIST.md](ANDROID_TESTING_CHECKLIST.md).
