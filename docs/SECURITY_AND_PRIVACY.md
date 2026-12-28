# Aangan — Security and Privacy

Aangan stores personal family notes, memories, dates, and optional greeting messages. This document explains what data is processed, how access is isolated, verified controls, known gaps, and how to report vulnerabilities.

---

## Data Handled

| Data Type | Purpose | Storage |
| :--- | :--- | :--- |
| Account email & auth metadata | Authentication (`auth.users` / local dev `local_users`) | Supabase Auth (prod) / SQLite (dev) |
| Family space profile | Display name, family name, preferred language, onboarding state | `public.family_spaces` |
| Relatives & relationship edges | Family graph & deterministic kinship calculation | `public.relatives`, `public.relationships` |
| Important dates & reminders | Call reminders and upcoming milestone prep | `public.important_dates`, `public.reminders` |
| Conversation notes | Typed or transcribed post-call reflections | `public.conversation_notes` |
| Memories | Approved or pending facts linked to a `source_note_id` | `public.memories` |
| Timeline events | Activity history (deleted memory content is removed on deletion) | `public.timeline_events` |
| Elder links & responses | Scoped greeting messages, `SHA-256` token hashes, expiry, replies | `public.elder_links`, `public.elder_responses` |
| Voice audio clips (<=30s) | Temporary upload for consent-gated transcription (`saaras:v4`) | **Not persisted** (0 Supabase storage buckets) |
| Synthesized TTS audio | Temporary playback cache scoped by `owner_id` or `elder_link:id` | In-memory TTL cache only (evicted on revoke/delete) |

## Authentication & Authorization

- **Production mode (`AUTH_MODE=supabase`):** `backend/app/config.py` forbids `AUTH_MODE=local` when `APP_ENV=production`. The backend verifies asymmetric Supabase JWTs (`ES256`/`RS256`) against cached JWKS (`backend/app/auth.py`), with legacy HS256 (only if `SUPABASE_JWT_SECRET` is configured) and `/auth/v1/user` API fallback.
- **Session renewal:** The frontend (`frontend/src/lib/auth.tsx`) stores access and refresh tokens, coordinates single-flight refresh via `navigator.locks` when available, preserves unsaved note drafts in `sessionStorage` on expiration, and never signs out on transient network errors.
- **Identity invariant:** `owner_id` is never accepted from client requests. Every query filters by the server-verified `user.user_id`.

## Database Tenant Isolation (Verified on `iztmnebiychpsbxcqvvp`)

- **Row Level Security (RLS):** Enabled on all **10/10** `public.*` tables (`0` disabled). Every policy targets `TO authenticated` using `(select auth.uid()) = owner_id`, with both `USING` and `WITH CHECK` on `UPDATE`.
- **Zero `anon` table access:** `revoke all ... from anon` applied across all 10 tables.
- **Same-owner composite foreign keys:** Migration `20261225000003_same_owner_fks.sql` (verified applied) adds 3 unique `(id, owner_id)` constraints and 11 composite foreign keys so rows cannot point to another family's relatives, notes, or elder links even via direct SQL.
- **Important RLS caveat:** When the FastAPI backend connects using a database owner role, backend queries bypass RLS. Explicit `owner_id` checks in every router remain essential defense-in-depth.

## Elder Links

- Tokens are 256-bit random values (`secrets.token_urlsafe(32)`). Only the `SHA-256` hash is stored in `elder_links.token_hash`.
- Public routes (`/api/v1/elder-links/public/:token`) expose only `relative_first_name`, `sender_display_name`, `display_message`, `language_code`, `expires_at`, and `sarvam_tts_available`.
- Private notes, memories, phone numbers, and other relatives are never returned.
- Links expire automatically, can be revoked instantly (`HTTP 410 Gone`), cap replies at 25 per link, evict scoped TTS cache on revoke, send `Cache-Control: no-store, private` and `Referrer-Policy: no-referrer`, and redact tokens from backend logs (`loggable_path()`).

## Consent & AI Processing Safeguards

- **Voice recording:** Explicit consent (`consent_given=true`) is required by both UI and API before audio is sent for transcription. Audio clips are capped at 30 seconds (with container inspection in `backend/app/ai/audio.py` and a 1 MB limit on unverified-duration uploads).
- **Pre-send credential redaction:** `redact_sensitive_sentences()` (`backend/app/ai/safety.py`) drops sentences containing detected credentials, UPI VPAs, Aadhaar/PAN/IFSC patterns, OTP/PIN codes (including Devanagari digits & Hindi/Marathi keywords), or encoded secrets before text is sent to Sarvam AI.
- **Post-LLM filtering:** `filter_memory_proposals()` and `filter_conversation_starters()` re-screen model outputs for sensitive data and prompt-injection patterns before anything enters the user approval queue.
- **Human approval gate:** AI memory proposals start as `status="pending"` and must be explicitly approved by the user before appearing in prep cards.

## HTTP Security Headers (Verified Live on `https://dragyo7-aangan.vercel.app`)

Configured in `vercel.json` and `backend/app/main.py`:
- `Content-Security-Policy`: `default-src 'self'; script-src 'self'; ... connect-src 'self' https://*.supabase.co; frame-ancestors 'none'`
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Referrer-Policy: no-referrer` (frontend & elder routes) / `strict-origin-when-cross-origin` (non-elder API routes)
- `Strict-Transport-Security: max-age=63072000; includeSubDomains; preload`
- `Cache-Control: no-store, private` on `/api/*` and `/elder/*`

## Data Export & Deletion

- **Export:** `GET /api/v1/auth/export` returns the authenticated user's family space, relatives, relationships, dates, reminders, notes, memories, timeline events, elder links (excluding `token_hash`), and elder responses as JSON (rate-limited 5/min per user).
- **Deletion:** `DELETE /api/v1/auth/me` evicts scoped TTS cache entries, deletes all app rows child-to-parent, and in PostgreSQL attempts to remove the `auth.users` row (returning an explicit message if the database role cannot delete `auth.users`). Deleting a memory or note removes its content from `timeline_events`.

## Known Risks & Open Security Items

1. **Leaked password protection disabled (Supabase Advisor `WARN`):** Supabase Auth advisor flagged `auth_leaked_password_protection` on `iztmnebiychpsbxcqvvp`. Enable it in **Supabase Dashboard → Authentication → Providers → Email** ([Supabase docs](https://supabase.com/docs/guides/auth/password-security#password-strength-and-leaked-password-protection)).
2. **In-memory rate limiting:** `SlidingWindowRateLimiter` does not share state across serverless instances. For high-traffic public deployment, move rate limiting to Redis / edge WAF rules.
3. **Anonymous demo sign-ins:** controlled by a Supabase setting. Demo sessions have per-user quotas on Sarvam endpoints and demo seeding, held in memory per instance. CAPTCHA (not yet supported by the frontend) and stale-account cleanup are still missing, so some AI cost and spam risk remains while it is on.
4. **Access/refresh tokens in browser storage:** Stored in `localStorage` rather than `HttpOnly` cookies, making the strict CSP (`script-src 'self'`) critical against XSS.
5. **Public OpenAPI docs:** `/docs` and `/openapi.json` are routed publicly in `vercel.json`. Decide deliberately before GA whether to disable them in production.
6. **Regex safety limits:** Pattern-based credential redaction lowers accidental exposure risk but cannot catch every novel secret format.

## Reporting a Vulnerability & Public Legal Pages

- **Public pilot legal pages:** `/privacy` (`frontend/src/pages/PrivacyPage.tsx`) and `/terms` (`frontend/src/pages/TermsPage.tsx`) — pilot drafts pending formal legal counsel review before general public launch.
- **Vulnerability reporting:** See [SECURITY.md](../SECURITY.md) for responsible disclosure instructions.
