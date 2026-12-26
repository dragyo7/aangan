> **Archived document (historical snapshot).** Superseded by [DEMO_AND_JUDGING.md](../DEMO_AND_JUDGING.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Two-Minute Hackathon Demo Guide & Backup Plan

> **Tagline:** *Aangan — The little things that keep us close.*
> **Demo Data Policy:** Uses **100% fictional `[DEMO]` households** (`Sharma` & `Verma`, fake `+91-98000-000xx` numbers). Never load real family information during a pitch.

---

## Pre-Flight Checklist (5 Minutes Before Presenting)

1. Open **two tabs** in a clean browser profile (zoom 100%, notifications muted):
   - **Tab A:** Main Aangan web app (`https://dragyo7-aangan.vercel.app` or local `http://127.0.0.1:5173`)
   - **Tab B:** DevTools mobile viewport (`390×844` or `430×844`) ready to paste the Elder Link URL
2. Quick health probe:
   ```bash
   curl -s https://dragyo7-aangan.vercel.app/health
   ```
   Confirm `"status": "ok"`. Note whether `"sarvam_configured"` is `true` (live Sarvam models) or `false` (transparent offline fallbacks — **still 100% demo-ready!**).
3. Test microphone permission **only** if demoing live `saaras:v4` STT; otherwise use a typed Hinglish/English post-call note for zero-hiccup pacing.
4. Keep a fresh disposable demo account email ready (e.g., `demo-pitch-<num>@example.com`), OR pre-seed one account ahead of time.

---

## Exact 2-Minute Demo Script

| Time | Screen / Action | What to Say |
| :--- | :--- | :--- |
| **0:00 – 0:15** | **Auth → Onboarding**<br>Click **Load `[DEMO]` sample family** | *"Aangan isn't a social network or a guilt-streak tracker. It's a private courtyard that helps you remember the little things before you call your family. Let's load a clearly labeled fictional family across three generations."* |
| **0:15 – 0:40** | **Family Tree (`/tree`)**<br>Show graph → run **Rishta Explorer** (`You` → `Kamla Sharma` & `Ananya Sharma`) | *"Notice the relationship labels—`Dadi ji`, `Nana ji`, `Chacha ji`, `Mama ji`, `Chacheri Behen`. An LLM never guesses these. Our standalone deterministic kinship engine derives exact paternal vs. maternal Indian Rishta terms directly from graph edges—and rejects circular ancestry loops."* |
| **0:40 – 1:05** | **Home (`/`) → Kamla Sharma (`/relatives/:id`)**<br>Point out **Approved Memories** vs **Conversation Starters** | *"Back on Home, reminders are calm—'Ready when you are', never red streaks. When you open Dadi ji's Preparation Card, verified approved memories are visibly separated from suggested conversation starters. You always know what's fact vs. suggestion."* |
| **1:05 – 1:35** | **Post-call Note → Proposal → Approval → Timeline**<br>Paste: *"Spoke with Dadi ji. Her eye checkup went well and she wants Diwali photos."* → click **Save note & propose memories** → edit/approve one → expand **Inspect source note** | *"After calling outside the app, jot a quick note—or consent to a 30-second voice clip via Sarvam Saaras v4. Sarvam 105B proposes structured memories linked to the source note in ~500ms. Nothing becomes permanent until you edit and approve it—and every memory traces back to its source note."* |
| **1:35 – 2:00** | **Elder Link → Mobile View → Revoke**<br>Click **Elder link** → **Generate link** → open in mobile tab → tap **Listen** (`Bulbul v4 Flash` / device voice) → tap **Please call me** → return to **Settings**, click **Revoke link**, reload mobile tab | *"For elders who don't want apps or logins, send a scoped, expiring greeting link. Large text, high contrast, voice playback, one-tap replies—and zero access to private notes or other relatives. When you revoke it in Settings, reloading immediately locks it out."* |

*(Optional bonus line at the end if asked about privacy: point to **Delete my data** in Settings and mention Supabase RLS + SHA-256 hashed elder tokens + zero third-party ad/tracking scripts.)*

---

## Bulletproof Backup Plan (API / Network / Mic Failure)

| Failure Mode | Symptom | Instant Recovery (Stay Calm!) |
| :--- | :--- | :--- |
| **Wi-Fi / Public URL slow or down** | Page hangs or fails to fetch | Switch immediately to **pre-started local stack** (`AUTH_MODE=local`, SQLite, `http://127.0.0.1:5173`) — **zero external network needed.** Keep backend + frontend running in a minimized terminal before stepping on stage. |
| **Sarvam API key missing, rate-limited, or timeout** | Notice shows *offline fallback* / *extractive_fallback* | **Keep going honestly!** Point out the built-in graceful degradation: Aangan still extracts grounded draft proposals from the note with negation/uncertainty warnings, saves them for approval, builds starters from verified facts, and uses browser `speechSynthesis` on the Elder View. |
| **Venue microphone denied or noisy** | Mic permission blocked / noisy transcript | Uncheck voice or skip straight to the typed post-call note. Explain the explicit-consent + 30-second cap + discard button already built into the recorder. |
| **Live Supabase Auth email confirmation delay** | New signup waits for email link | Pre-create the demo user **before** the pitch and click **Sign in** instead of **Create account**, OR use the pre-seeded local demo stack. |
| **Browser audio autoplay blocked on Elder View** | `Listen` button produces no sound | Click directly on the button (user gesture satisfies autoplay). If device TTS voice is silent, point to the `Playing with...` / `Reading aloud...` status caption and show the Playwright screenshot `tests/e2e/screenshots/06_elder_view_mobile.png`. |
| **Catastrophic browser/tab crash** | Live demo unrecoverable in 10s | Open the verified screenshots in `tests/e2e/screenshots/` (`01_auth.png` → `08_dashboard_mobile.png`) to walk through the complete journey calmly without losing momentum. |
