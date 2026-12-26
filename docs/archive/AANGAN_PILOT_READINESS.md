> **Archived document (historical snapshot).** Superseded by [ROADMAP.md](../ROADMAP.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Controlled Family Pilot Readiness

**Date:** 2026-12-25
**Verdict:** Codebase is **`Ready for Controlled Private Family Pilot`** once pushed, deployed, and paired with the operational checklists below. **Do NOT invite external families until production email delivery & physical Android smoke checks pass.**

---

## 1. Privacy, Consent & Governance Checklist

| Area | Current Implementation | Pilot Action / Gap |
| :--- | :--- | :--- |
| **Consent before voice capture** | Explicit checkbox required in `VoiceRecorder.tsx` + server rejects `consent_given=False` (`voice.py:77`) | Ready |
| **Audio retention** | RAM-only in `voice.py`; zero audio written to disk, Postgres, or object storage | Ready |
| **AI memory approval** | Every AI/fallback proposal saves as `status="pending"` with source note link; requires explicit user approval | Ready |
| **Sensitive-data protection** | Deterministic `safety.py` filters OTP, Aadhaar, PAN, IFSC, UPI, cards, API keys, JWTs, Hindi/Marathi keywords, zero-width chars, base64/URL-safe base64/hex before approval queue; postal PIN codes preserved | Ready |
| **Elder-link permissions** | 256-bit random token, SHA-256 hashed at rest, expiring, revocable, scoped strictly to `display_message` + first name + sender name (`no-store`, `no-referrer`, `410` on revoke) | Ready |
| **Complete data deletion** | `Settings → Delete my data → DELETE` cascades all family rows and evicts owner + elder-link TTS caches | Ready *(note: in Supabase mode, auth login row deletion still requires support/admin action unless wired via Edge Function)* |
| **Data export** | Not yet implemented | Document manual export / backlog JSON export before public GA |
| **Privacy Policy & Terms of Service** | Summarized inside `SettingsPage.tsx` (`PrivacyCard`) | Publish formal hosted `/privacy` & `/terms` pages before inviting non-friends/family |
| **Support & incident handling** | Not yet configured | Set up dedicated pilot contact email + simple issue log |
| **Email delivery (Supabase Auth)** | Local dev uses Supabase CLI + Mailpit (zero outbound bounces) | Configure custom SMTP provider (Resend/Postmark/SES) on hosted Supabase before external signups |
| **Monitoring & backups** | Safe server exception logging (no DSNs/PII) | Enable Vercel runtime error alerts + verify Supabase PITR/daily backup schedule before external pilot |

---

## 2. Physical Android & WhatsApp In-App Browser Testing Protocol

Execute on at least **2 physical Android devices** (e.g., Chrome on mid-range Android 11–14 + WhatsApp in-app browser):
1. Open `/auth`, sign up via email link, confirm redirect lands on `#type=signup` properly.
2. Check **bottom navigation**, **Family**, **Tree** (pinch zoom/pan), **Reminders**, and **Settings** at portrait width + `150%` system font scale.
3. Record a 15s voice note (verify mic permission prompt, live `"Recording"` indicator, `Stop`, editable transcript, zero silent failures).
4. Create an elder link in Hindi and English, share to **WhatsApp**, open **inside WhatsApp's in-app browser**, tap **Listen to this message** (verify `bulbul:v4-flash` audio plays or falls back cleanly to device TTS), tap **I am doing well**, then revoke from Settings and confirm immediate lock-out (`"This family link has ended"`).
5. Enable Android **TalkBack** and verify button announcements on Home, Memory Approval, and Elder View.

*(Complement with existing [ANDROID_TESTING_CHECKLIST.md](ANDROID_TESTING_CHECKLIST.md).)*

---

## 3. Real-World Voice QA Protocol *(Not Yet Executed — Required Before GA)*

Collect **synthetic/consented** short recordings (`10–30s`) across:
- **Languages:** Hindi (`hi-IN`), Marathi (`mr-IN`), Hinglish code-mixed, English (`en-IN`).
- **Speakers & conditions:** Older adult voice (slower cadence / softer volume), quiet room vs household background noise (TV/fan).
- **Content probes:**
  1. Proper nouns (Indian names, cities, festivals).
  2. Kinship terminology (*Dadi*, *Nani*, *Aaji*, *Ajoba*, *Mausi*, *Chacha*).
  3. Negations (*"stopped eating sweets"*, *"नहीं जाती हैं"*, *"आता बंद केले"*).
  4. Uncertainty (*"maybe"*, *"शायद"*, *"कदाचित"*).
  5. Postal PIN code (`411001`) vs OTP (`492817`) — verify PIN preserved and OTP blocked!
- **Pass criteria:** Record word/edit distance between `original_transcript` and user-corrected `content`; confirm zero inverted negations and zero leaked credentials.

---

## 4. Pilot Guardrails
- Cap initial pilot at **5–15 consenting families**.
- Confirm third-party Sarvam pricing (`bulbul:v4-flash`, `saaras:v4`) against live Sarvam billing dashboard before setting any paid tier.
- Keep **zero production changes** until approved; verify `dpl_2HScHFVcP2ncbCDftmigkWp8QEdj` remains recorded as rollback candidate.
