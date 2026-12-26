> **Archived document (historical snapshot).** Superseded by [PRODUCT_OVERVIEW.md](../PRODUCT_OVERVIEW.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Design System Specification

**Mood:** Warm, calm, private, trustworthy, familiar — inspired by a sunlit family courtyard (*aangan*), never a generic AI dashboard.

---

## 1. Colour Tokens (`frontend/src/index.css`)

| Token | Hex | Role |
| :--- | :---: | :--- |
| `--color-ivory` | `#faf7f1` | App canvas background (with subtle radial dot grain, no heavy gradients) |
| `--color-courtyard` | `#f3ede2` | Secondary surface, hover pills, soft containers |
| `--color-surface` | `#ffffff` | Cards, dialogs, inputs, header/bottom navigation bars |
| `--color-ink` | `#1f2420` | Primary readable text (high contrast on ivory & white) |
| `--color-ink-muted` | `#535c54` | Secondary copy, timestamps, labels |
| `--color-line` | `#e2dbcf` | Subtle default dividers and card borders |
| `--color-line-strong` | `#cfc6b6` | Input borders, outlined buttons |
| `--color-tulsi` | `#2f5a45` | Primary brand accent (actions, active navigation, verified states) |
| `--color-tulsi-hover` | `#244736` | Primary hover state |
| `--color-tulsi-soft` | `#e6efe9` | Active nav background, success & elder "I am doing well" button |
| `--color-terracotta` | `#a6522c` | Warm secondary accent (AI proposal indicator, elder call action) |
| `--color-terracotta-soft` | `#f6e9e1` | Proposed memory card tint, avatar default background |
| `--color-ochre` | `#8c5a12` | Caution / tentative note / negation warnings (non-alarmist) |
| `--color-ochre-soft` | `#fbf2e1` | Soft warning background |
| `--color-clay-red` | `#9f2f2f` | Destructive actions & genuine errors |
| `--color-clay-red-soft` | `#fae8e8` | Error banners & recording pill |

---

## 2. Typography
- **Display / Headings:** `"Crimson Pro", Georgia, serif` (`.font-display`, tight tracking `-0.015em`) — brings literary warmth to family names and page titles.
- **Body / Controls / Elder View:** `"Atkinson Hyperlegible", system-ui, sans-serif` — designed specifically for high legibility across ages and low-vision readers.
- **Line height:** `1.55` base, generous `leading-relaxed` on elder messages.

---

## 3. Elevation, Radii & Spacing
- **Radii:** Inputs & buttons `rounded-xl` (`12px`, small `rounded-lg`), cards & dialogs `rounded-2xl` (`16px`), elder cards `rounded-3xl` (`24px`), badges & filter pills `rounded-full`.
- **Shadows:**
  - `--shadow-soft`: `0 2px 12px rgba(31, 36, 32, 0.045), 0 1px 2px rgba(31, 36, 32, 0.03)`
  - `--shadow-lift`: `0 8px 24px rgba(31, 36, 32, 0.07), 0 2px 6px rgba(31, 36, 32, 0.04)` (used **only** on dialogs and interactive cards on hover).
- **Focus:** Unified `:focus-visible` outline (`2px solid var(--color-tulsi)`, `offset: 2px`).

---

## 4. Core Primitives (`frontend/src/components/ui/index.tsx`)
- **`Button`:** Variants `primary | secondary | outline | ghost | danger | accent`; sizes `sm | md | lg`; built-in `loading` spinner + `aria-busy`; subtle `active:scale-[0.985]` press feedback.
- **`Card`:** Static by default; pass `interactive` **only** when the whole card is clickable (prevents misleading hover effects on non-interactive containers).
- **`Dialog`:** Built on Radix Dialog with keyboard Escape, focus trap, overlay dim (`bg-ink/35`), smooth open animation, and `max-h-[90vh] overflow-y-auto` mobile sizing.
- **`EmptyState`:** Warm dashed courtyard container with icon, human guidance, and direct next step.
- **`Badge`, `Input`, `Textarea`, `Select`, `Label`, `Avatar`.**
