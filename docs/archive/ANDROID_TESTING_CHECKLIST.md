> **Archived document (historical snapshot).** Superseded by [ROADMAP.md](../ROADMAP.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Physical Android Testing Checklist

Run on a real Android phone (Chrome / Chromium, `>=360px` wide) against **`https://dragyo7-aangan.vercel.app`**. Mark each item PASS / FAIL and note device model + Android version.

- **Device:** _______________________  **Android / Chrome:** _______________________
- **Date:** _________________________  **Tester:** ________________________________

## 1. Auth, Onboarding & Multi-Account Isolation
- [ ] Open `https://dragyo7-aangan.vercel.app` — loads cleanly with no horizontal scroll or clipped text.
- [ ] Sign up / sign in works with mobile keyboard (email autofill, password manager, error message visible on wrong password).
- [ ] Onboarding **Load `[DEMO]` sample family** populates Dashboard cleanly.
- [ ] **Account-switching isolation:** Sign out → sign in as a second test account → confirm **zero** relatives, reminders, or notes from Account A flash on screen.

## 2. Navigation, Touch Targets & Accessibility
- [ ] Bottom navigation bar (`Home`, `Family`, `Tree`, `Reminders`, `Settings`) stays anchored above Android gesture bar, with comfortable tap targets (`>=44px`).
- [ ] Increase Android system font size to **Large** — text wraps cleanly without overlapping buttons.
- [ ] Toggle system **Reduce motion** — transitions remain calm and usable.

## 3. Family Tree & Rishta Explorer (Mobile)
- [ ] Pinch-to-zoom, pan, and tap on a node work smoothly in `/tree`.
- [ ] Tapping **Open preparation card** navigates cleanly to `/relatives/:id`.
- [ ] **Rishta Explorer** displays paternal/maternal Indian label cleanly (`Dadi ji`, `Mama ji`, `Chacheri Behen`).

## 4. Voice Recording (≤30s), Consent & Fallbacks
- [ ] Before checking consent, **Record voice note (≤30s)** is disabled.
- [ ] Deny microphone permission → shows clear error + typed note stays usable.
- [ ] Allow microphone permission → record 5–10s Hindi/Hinglish/English clip → **Discard** stops mic indicator without uploading.
- [ ] Record 5–10s clip → stop → `saaras:v4` transcribes into editable textarea; review/edit before saving.
- [ ] Confirm recording automatically stops at **30 seconds**.
- [ ] Approve, edit after approval, and delete a memory; confirm source note inspection expands/collapses.

## 5. Elder View (Second Browser Profile / Incognito Tab — Zero Login!)
- [ ] Create an expiring **Elder link** on a relative's profile and share/open it on Android (try pasting via WhatsApp/SMS preview too — confirm no private notes appear in preview).
- [ ] Large text, high contrast, and huge buttons render cleanly on mobile.
- [ ] Tap **Listen to this message** → plays live **Bulbul v4 Flash** audio (toggle **Stop listening** works).
- [ ] Switch to airplane mode / block audio → graceful device `speechSynthesis` fallback message.
- [ ] Tap **Please call me** → confirmation banner appears and reply shows up in sender's **Timeline** & **Settings → Shared Elder Links**.
- [ ] Revoke link from **Settings** → reload Elder tab → immediately shows **Link unavailable**.

## 6. Error Recovery, PWA Install & Data Deletion
- [ ] Turn on Airplane mode → open `Family` or `Reminders` → shows error card with **Retry** button; turn network back on and tap **Retry** → recovers cleanly.
- [ ] Chrome menu → **Add to Home screen / Install app** → opens standalone with warm ivory theme and Aangan icon.
- [ ] In **Settings → Delete my data**, type `DELETE` and confirm → clears session and redirects to `/auth` (use a disposable test account!).
