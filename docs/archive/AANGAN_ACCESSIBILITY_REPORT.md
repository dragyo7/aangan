> **Archived document (historical snapshot).** Superseded by [PRODUCT_OVERVIEW.md](../PRODUCT_OVERVIEW.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Accessibility & Responsive QA Report

**Date:** 2026-12-25
**Target:** WCAG 2.2 AA where applicable
**Method:** Automated headless Chromium DOM/a11y checks + manual keyboard/reduced-motion/viewport checks across **11 viewport widths × 8 routes = 88 checks**.

---

## 1. Responsive Viewport Matrix (`88 / 88` PASS)

**Widths tested:** `320px`, `360px`, `375px`, `390px`, `412px`, `430px`, `768px`, `1024px`, `1280px`, `1440px`, `1920px`
**Routes tested:** `/auth`, `/`, `/relatives`, `/relatives/:id`, `/tree`, `/reminders`, `/settings`, `/elder/:token`

| Check | Result |
| :--- | :---: |
| Horizontal overflow (`scrollWidth - clientWidth > 1px`) | **`0` failures / `88` checks** |
| Mobile bottom nav fit at `320px` (fixed with `flex-1 min-w-0`) | **PASS** |
| `RelativesPage` & `RemindersPage` action/filter wrapping at `320px` | **PASS** |
| Elder view touch targets `< 48px` | **`0`** *(primary actions `60–64px`)* |

---

## 2. Accessibility Checks

| Check | Method | Result |
| :--- | :--- | :---: |
| `<html lang="en">` present | Automated Playwright | **PASS** |
| Exactly one `<main>` landmark per route | Automated Playwright | **PASS (`0` issues across all routes)** |
| Unlabeled visible `<button>` elements | Automated Playwright | **`0` issues** |
| Unlabeled visible `<input>/<textarea>/<select>` elements | Automated Playwright | **`0` issues** |
| Skip-to-content link (`#main-content`) | Code review (`Layout.tsx`) | **PASS** |
| Focus visibility (`:focus-visible` `2px` Tulsi ring) | Code review (`index.css`) | **PASS** |
| Dialog focus trap & `Escape` dismissal | Playwright (`Add relative` dialog) | **PASS (`dialog_opened: true`, `dialog_closed_on_esc: true`)** |
| `prefers-reduced-motion: reduce` | Playwright `emulate_media` | **PASS (`animationDuration = 1e-05s`)** |
| ARIA live feedback (`VoiceRecorder`, `Dashboard`, `ElderView`) | Code review | **PASS (`role="status"`, `role="alert"`, `aria-live="polite"`)** |
| `aria-busy` on buttons & memory proposals | Code review | **PASS** |
| WCAG 2.5.3 Label in Name (`SettingsPage` revoke button) | Prior fix verified in `b4f969f` | **PASS** |

---

## 3. Manual / Untested A11y Limitations (Honest Declaration)
Automated scans do **NOT** prove full WCAG conformance. Still pending before broad public launch:
- Real screen-reader traversal (Android **TalkBack** & iOS **VoiceOver**) across `/tree`, `/relatives/:id`, and `/elder/:token`.
- Physical Android dynamic font scaling (`150%–200%` system text size).
- Formal colour-contrast audit on every dynamic React Flow edge label and muted badge state.
