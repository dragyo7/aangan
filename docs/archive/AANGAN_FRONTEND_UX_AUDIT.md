> **Archived document (historical snapshot).** Superseded by [PRODUCT_OVERVIEW.md](../PRODUCT_OVERVIEW.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Frontend & UX Audit (Post-Improvement)

**Date:** 2026-12-25
**Pages Inspected:** `/auth`, `/onboarding`, `/`, `/relatives`, `/relatives/:id`, `/tree`, `/reminders`, `/settings`, `/elder/:token`.

---

## 1. Strengths Preserved
- Cohesive warm paper palette & Crimson Pro / Atkinson Hyperlegible pairing — genuinely stands out from generic SaaS dashboards.
- Clear route-level code splitting (`@xyflow/react` isolated solely to `/tree` chunk).
- Calm, non-guilt phrasing throughout Reminders, Dashboard, and Elder Link expiry states (including bilingual Hindi note on ended elder links).
- Explicit consent checkbox before recording voice notes (`VoiceRecorder.tsx`).
- Human-in-the-loop memory approval (`MemoryProposalList.tsx`) with source-note previews and negation/uncertainty warnings.

---

## 2. Issues Found & Fixed in This Sprint
1. **Silent failure on Dashboard "Mark contacted" (`UX-02`):** Added explicit `role="alert"` error banner and `role="status"` confirmation message so users always know whether an update succeeded.
2. **Tight mobile bottom navigation at `320px` (`UX-03`):** Changed `min-w-[60px]` per tab to `flex-1 min-w-0` (`min-h-[44px]`), giving all 5 tabs clean breathing room down to `320px`.
3. **Header & filter wrapping at `320px` (`UX-03`):** Added `flex-wrap` to `RelativesPage.tsx` action buttons and `RemindersPage.tsx` filter pills.
4. **Recording indicator clarity (`UX-01`):** Added explicit `"Recording"` pill with pulsing red dot alongside `Stop (Xs / 30s)` and `Discard`.
5. **Elder playback status & tactile feel (`UX-04`):** Added `aria-live="polite"` on playback note and subtle `active:scale-[0.99]` feedback (zero distracting motion!).
6. **Memory proposal feedback (`UX-04`):** Added `aria-busy` and calm `transition-all duration-200` on approval/rejection cards.
7. **Unused Translation model transparency (`UX-05`):** Updated `SettingsPage.tsx` label to `"Translation (API ready) — UI coming soon"`.
8. **Dialog & route smoothness (`UX-01`):** Added lightweight CSS transitions (`160–220ms`) with full `prefers-reduced-motion: reduce` support.

---

## 3. Remaining UX Opportunities (Backlog / Pilot-Driven)
- Wire `POST /api/v1/voice/synthesize` as a **"Preview voice"** button inside the Create Elder Link modal.
- Wire `POST /api/v1/voice/translate` as an opt-in **"Draft in Marathi/Hindi"** button preserving original text (or remove the unused backend endpoint).
- Add a direct link from the Dashboard pending-memories banner to the specific relative profile(s) with pending proposals.
- Test `FamilyTreePage.tsx` pan/zoom usability with real thumbs on mid-range Android devices.
