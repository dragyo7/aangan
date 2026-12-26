> **Archived document (historical snapshot).** Superseded by [ROADMAP.md](../ROADMAP.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Physical Device QA Protocol (Nothing Phone 3a Pro)

**Status:** **`HUMAN ACTION REQUIRED — NOT YET EXECUTED ON PHYSICAL HARDWARE`**
*Desktop Chromium emulation was executed and passed, but is **NOT** a substitute for physical Android verification.*

---

## Target Setup
- **Device:** Nothing Phone 3a Pro (Android 15 / Nothing OS)
- **Browsers:** Android Chrome, Installed PWA (Add to Home Screen), **WhatsApp in-app browser**
- **URL:** `https://dragyo7-aangan.vercel.app` *(only after approved push & deploy)*
- **Account:** Disposable synthetic test email (never real family data for QA!)
- **Evidence folder:** Save screenshots & logs **outside Git** (never commit PNGs).

---

## Pass / Fail Checklist

| # | Test Scenario | Browser / Mode | Expected Behavior | Status | Notes |
| :---: | :--- | :--- | :--- | :---: | :--- |
| 1 | Sign up + email confirm link | Chrome | Opens `#type=signup`, confirms session, enters Onboarding | `[ ]` | |
| 2 | Password recovery end-to-end | Chrome | Request → email → reset → login new pass → old pass rejected | `[ ]` | |
| 3 | Add to Home Screen (PWA) | Chrome → PWA | Icon, standalone launch, warm ivory theme bar (`#2F5A45`) | `[ ]` | |
| 4 | Bottom nav & page layouts | Portrait & Landscape | All 5 tabs readable, zero overlap, zero horizontal scroll | `[ ]` | |
| 5 | **150% system font scaling** | Android Settings → Display | Headings, cards, buttons & Elder View stay legible and unclipped | `[ ]` | |
| 6 | Family tree touch pan/zoom | Chrome / PWA | Smooth pinch-zoom, tap node selects cleanly, no stuck pan | `[ ]` | |
| 7 | Voice note capture (15s & 30s) | Chrome / PWA | Mic permission prompt, live `"Recording"` dot, auto-stop at 30s, editable transcript | `[ ]` | |
| 8 | Voice denial recovery | Revoke mic perm | Clear error message, typed note remains usable | `[ ]` | |
| 9 | Elder link via **WhatsApp** | **WhatsApp in-app browser** | Opens cleanly, large text, zero login required, no clipped buttons | `[ ]` | |
| 10 | Elder audio playback | WhatsApp & Chrome | `Listen` plays `bulbul:v4-flash` or device voice smoothly; `Stop` stops audio | `[ ]` | |
| 11 | Elder quick reply & revoke | WhatsApp + Chrome | Reply appears on sender timeline; after revoke, reload shows `"This family link has ended"` | `[ ]` | |
| 12 | Export JSON & `/privacy` / `/terms` | Chrome / PWA | Downloads valid `.json`, `/privacy` & `/terms` readable with back link | `[ ]` | |
| 13 | Android **TalkBack** | TalkBack ON | Every nav tab, approval button, revoke button & elder action announces clear label | `[ ]` | |
| 14 | Slow 3G / airplane-mode flap | DevTools / toggle | Clear inline error + Retry buttons, zero silent hangs or lost typed notes | `[ ]` | |
| 15 | Delete test account data | Settings → Danger Zone | Typing `DELETE` removes all data & redirects to `/auth` | `[ ]` | |
