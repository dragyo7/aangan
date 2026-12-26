# Aangan Integrations Guide

Aangan connects with the tools Indian families already use every day — **WhatsApp, Google Calendar, Apple Calendar, Outlook, Phone Contacts, Telegram, SMS, and Email** — using **zero-API, privacy-first open standards** first, so everything works immediately without account lock-in, background chat access, or surprise fees.

---

## 1. Shipped & Working Today (Zero Paid Keys)

| Integration | How It Works | Where to Find It | Privacy Boundary |
| --- | --- | --- | --- |
| **WhatsApp Composer** | Prefilled templates (Check-in, Birthday, Anniversary, Upcoming Festival, Thinking of you) + **Sarvam Translate (`sarvam-translate:v1`)** + `wa.me` deep links | Relative profile header, Reminders cards, Dashboard Festival card, Call Sheet | Opens WhatsApp directly; nothing is sent silently or via a business bot |
| **WhatsApp Chat Export Import (`.txt`)** | 100% **client-side** parser supporting Android (12h/24h, `\u202f` spaces) and iOS (`\u200e` LRM) exports, multiline messages, sender filtering, noise stripping (`<Media omitted>`, system/deleted lines), and OTP/Aadhaar/PAN/UPI auto-uncheck | Relative profile → **After your call** → **Import WhatsApp chat (`.txt`)** | Full chat logs **never leave the browser**; only selected snippets enter the note box and go through `filter_memory_proposals` |
| **Google Calendar, Apple Calendar & Outlook Sync (`.ics`)** | Private, token-hashed, revocable RFC 5545 subscription feed with **UTF-8 octet line folding** (safe for Devanagari/regional scripts), **`VALARM`** gentle alerts (`-PT30M` calls, `-PT15H` birthdays/dates/festivals), optional **`?festivals=1`** Indian festivals (2027–2028), and **`?download=1`** offline snapshot | Settings → **Calendar Sync (`.ics`)** (one-tap Google `cid=webcal://`, Apple `webcal://`, Outlook Web `addfromweb`, Download `.ics`) | **Zero private notes, medical memories, phone numbers, or emails** ever appear in the feed |
| **Single-Event Calendar Exports** | One-tap **Google Calendar**, **Outlook Web**, and **`.ics` download** (with `VALARM`) for timed reminders, yearly birthdays/anniversaries, and upcoming festivals | Reminders page, Relative profile → Important Dates, Dashboard Festival card | Leaves private `context_note` and memories out of external calendars |
| **Android Contact Picker API** | Feature-detected `navigator.contacts.select()` on Android Chrome (`['name','tel','email','address']`) with duplicate checking before save | Family page → **Pick from phone** | Transient one-shot selection only — zero persistent `READ_CONTACTS` permission |
| **vCard (`.vcf`) Import & Export** | Local RFC 3.0/6350 import (`FN` + `N:` fallback, duplicate guard) and export (name, nickname, phone, email, birthday, city) | Family page & Settings → **Integrations** | Never exports private notes or family memories |
| **Android PWA Web Share Target** | Share text/links from WhatsApp or Chrome directly into Aangan as a prefilled relative note | Android installed PWA (`manifest.webmanifest`) | Requires explicit user selection of the target relative and manual save |
| **Cross-App Share (`navigator.share`, Telegram, SMS, Email, Maps)** | Native OS share sheet with clipboard fallback, `t.me/share/url`, `sms:`, `mailto:`, and city Google Maps links | Elder Link share dialog, WhatsApp Composer, Relative profile header | User-initiated only |

---

## 2. Optional API-Gated Connectors (Research & Blueprints)

These connectors require external business verification, user OAuth review, or recurring per-message fees. They are intentionally **not enabled by default** so Aangan remains free, calm, and privacy-first:

| Connector | Real-World Value | Why It Is Optional / Gated | What Enabling It Requires |
| --- | --- | --- | --- |
| **WhatsApp Business Cloud API** | Two-way reminders and voice note forwarding without opening Aangan | Requires Meta Business verification + dedicated virtual number. Inbound messages are free, **but** proactive reminders outside a 24-hour user-initiated window require approved Utility Templates billed per delivered message (service replies have 1,000 free/month/number). | Verified phone↔`owner_id` linking table with OTP, `X-Hub-Signature-256` webhook HMAC check, Meta `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_APP_SECRET`, and approved reminder templates |
| **Google Calendar OAuth (2-Way Sync)** | Instant event creation/deletion & moving rescheduled calls back into Aangan | Read/write `calendar.events` is a sensitive Google OAuth scope requiring Google app verification and storing encrypted OAuth refresh tokens — `.ics` + `VALARM` + deep links already cover 90% of value with **zero Google token storage** | Google Cloud OAuth 2.0 client, encrypted `refresh_token` column, incremental sync token job, and Google OAuth consent screen verification |
| **Telegram Bot Integration** | Free proactive family reminders & voice-note capture (zero per-message template fee) | Great zero-cost alternative to WhatsApp Business API for tech-savvy families, but far lower adoption among Indian grandparents than WhatsApp | BotFather token, one-time `/start <code>` linking token per user, webhook secret header check, and explicit memory approval loop |
| **Web Push Notifications (VAPID)** | Native Android/desktop reminder notifications while Aangan is closed | Requires generating VAPID keys, a push subscription table with RLS, a Service Worker `push` listener, and a scheduled sender (Vercel Schedules / Supabase Edge Cron) | `VAPID_PUBLIC_KEY` / `VAPID_PRIVATE_KEY`, `push_subscriptions` migration, and hourly cron trigger |

---

## 3. Verification Coverage

- **Backend:** `backend/tests/test_connected_features.py` verifies `.ics` token hashing, revocation (`410`), privacy exclusions, RFC 5545 UTF-8 line folding (incl. Devanagari), `VALARM`, `?festivals=1`, `?alarms=0`, and `?download=1`.
- **Frontend:** `frontend/src/lib/share.test.ts`, `frontend/src/lib/whatsapp.test.ts`, and `frontend/src/lib/vcard.test.ts` verify all calendar URL builders, single-event `.ics` generation, Android/iOS WhatsApp export parsing, sensitive-data auto-unchecking (with postal PIN safety), and `.vcf` round-trip export/import.
