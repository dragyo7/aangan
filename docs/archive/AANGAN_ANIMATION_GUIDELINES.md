> **Archived document (historical snapshot).** Superseded by [PRODUCT_OVERVIEW.md](../PRODUCT_OVERVIEW.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Animation & Micro-Interaction Guidelines

**Library Decision:** **Pure CSS animations (`frontend/src/index.css`)** — zero new npm animation libraries added (saves ~35–50 kB gzip vs adding Framer Motion/Motion, keeps `npm audit` at `0` vulnerabilities, and adds only **`+0.51 kB` gzip** CSS!).

---

## 1. Timing & Easing Standard
- **Easing curve:** `--ease-aangan: cubic-bezier(0.22, 1, 0.36, 1)` (calm deceleration, zero bounce).
- **Ordinary interactions:** `150–220ms`.
- **No delays on critical content:** Animations must never obscure or delay reading family names, errors, or elder messages.

---

## 2. Implemented Patterns

| Surface | Class / Mechanism | Duration | Reduced-Motion Behavior |
| :--- | :--- | :---: | :--- |
| **Route entrances** (`Layout.tsx`) | `.aangan-page` (`aanganFadeUp`, `6px` lift) | `220ms` | Instant (`0.01ms`) |
| **Card grids** (`RelativesPage.tsx`) | `.aangan-stagger` (`35ms` step, capped at child 6) | `220ms` | Instant (`0.01ms`) |
| **Interactive cards** (`Card interactive`) | `.aangan-card-interactive` (`-1px` lift + `--shadow-lift`) | `180ms` | Instant (`0.01ms`) |
| **Buttons** (`Button`, `ElderViewPage`) | `transition-all duration-150 active:scale-[0.985]` | `150ms` | Instant (`0.01ms`) |
| **Dialogs** (`Dialog` via Radix `[data-state=open]`) | `.aangan-dialog-overlay` + `.aangan-dialog-content` | `160ms` / `210ms` | Instant (`0.01ms`) |
| **Voice recording indicator** (`VoiceRecorder.tsx`) | `.aangan-record-dot` (`aanganRecordPulse`) | `1.15s` loop | Static (`0.01ms`) |
| **Elder interface** (`ElderViewPage.tsx`) | Tactile press feedback only — **no entrance/looping motion** | `150ms` | Instant (`0.01ms`) |

---

## 3. Accessibility Guarantee
Global rule in `frontend/src/index.css`:
```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
```
Verified live in headless Chromium via `page.emulate_media(reduced_motion="reduce")`: computed `.aangan-page` `animationDuration` = **`1e-05s` (`0.01ms`)**.
