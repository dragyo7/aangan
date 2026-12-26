> **Archived document (historical snapshot).** Superseded by [PRODUCT_OVERVIEW.md](../PRODUCT_OVERVIEW.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Product & Hostile UX Audit (Ranked P0–P3)

**Target:** `https://dragyo7-aangan.vercel.app` (`a3234cb`)
**Audit Date:** 2026-12-25
**Sources:** Live browser subagent walkthrough, Playwright multi-viewport QA ([qa_results.json](../../research/qa_results.json)), 13 production screenshots (`research/screenshots/`), and direct code inspection.

---

## Severity Definitions
- **P0:** Trust, safety, correctness, or critical usability failure blocking real usage or breaking data/privacy promises.
- **P1:** Significant customer value, conversion, retention, or performance defect.
- **P2:** Growth, inclusivity, differentiation, or polish opportunity.
- **P3:** Longer-term expansion opportunity.

---

## Confirmed Issues Log

| ID | Priority | Category | Issue & Exact Evidence | Reproduction | Impact | Recommended Fix |
| :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| **UX-01** | **P0** | Auth / Onboarding | **Hosted Supabase SMTP rate-limit (`HTTP 429`) & bounced-email risk.** 2nd signup returned `429` during live QA; user subsequently received Supabase bounce warning. | Sign up 2 synthetic accounts inside 10 min on hosted staging. | Blocks signups, testing, and viral launches. | Move **all** routine auth tests to **local Supabase + Mailpit** (in progress!). Configure custom SMTP (Resend/Postmark) + CAPTCHA before public launch. |
| **UX-02** | **P0** | Auth / Recovery | **No `"Forgot password?"` recovery flow** on Sign in tab (verified live by browser subagent). | Open `/auth` → `Sign in` → enter wrong password → zero recovery link exists. | Locked-out customers are permanently stranded. | Add `/auth/v1/recover` request + `#type=recovery` password reset view in `AuthPage.tsx` & `auth.tsx`. |
| **UX-03** | **P0** | Kinship Correctness | **Heteronormative marriage labels with false `"exact"` confidence.** Linking male partner to `Chacha` returned `"Paternal Aunt (by marriage) · Chachi / Tai ji"` (`confidence: "exact"`). Same issue exists for `("B", "S")` in [terminology.py](../../backend/app/kinship/terminology.py#L163-L175). | Add male relative → link `spouse` to `Manoj Sharma` → `GET /relationships/kinship`. | Misgenders family members while claiming `"exact"` confidence — violates Aangan's truth principle. | Check `target_g` on `("U", "B", "S")` and `("B", "S")`; return gender-accurate label or neutral `partial` when `unspecified`. |
| **UX-04** | **P1** | Trust & Legal | **Zero Privacy Policy, Terms of Service, or Support links** on `/auth` (zero `<a>` tags, no `<footer>`). | Open `/auth` and inspect footer/links. | Kills conversion for privacy-sensitive families handing over sensitive notes. | Add clean footer with `/privacy`, `/terms`, data-deletion summary, and contact email. |
| **UX-05** | **P1** | Mobile Layout | **Horizontal overflow on Dashboard at `390px` (`dashboard_mobile_overflowX: true`)**, plus `/auth` pushes `Sign in` to `y=623` and CTA to `y=1105` (below `844px` fold). | Open `/` and `/auth` at `390×844` (`02_landing_mobile.png`, `05_dashboard_mobile.png`). | Returning mobile users must scroll past full marketing pitch; dashboard overflows horizontally. | Audit overflowing Dashboard row/badge/flex item; separate `/` landing from `/auth` or put compact `Sign in` link at top on mobile. |
| **UX-06** | **P1** | Performance / Cost | **Uncached `prep-card` LLM calls & cross-region DB latency.** `prep_card_call_1: 5,155ms`, `call_2: 4,891ms` (starters regenerated live every reload!). `auth_me: 7,734ms`, `demo_seed: 9,077ms`, `list_relatives_11: 2,842ms` (`iad1` ↔ `ap-south-1`). | Open Kamla Sharma's profile twice in a row. | Feels sluggish & burns Sarvam LLM tokens on every page revisit. | Cache starters keyed by `(relative_id, memories_hash, dates_hash)` + move Vercel functions to `bom1` (Mumbai). |
| **UX-07** | **P1** | Retention | **In-app-only reminders.** Zero email, Web Push, or WhatsApp digest delivery. | Set a reminder and close the browser. | Users forget Aangan exists after Week 2. | Add opt-in weekly/daily email reminder digest (using custom SMTP) + Web Push. |
| **UX-08** | **P1** | Elder Experience | **Cold, alarming broken/expired Elder Link screen** (`"Link unavailable"` + raw 404 JSON `"This link is invalid or has been removed."`, zero logo/language toggle/phone fallback). | Open `/elder/invalidtoken1234567890` at `360px` (`11_elder_revoked_mobile.png`). | Confuses/alarms low-literacy grandparents opening an old WhatsApp link. | Rewrite in warm, reassuring large text w/ Aangan logo, language switch, and *"Ask your family to send a new link or give them a call."* |
| **UX-09** | **P1** | Conversion / Copy | **Engineering jargon & zero preview before signup.** Hero says `"Deterministic family tree & Indian Rishta labels"`, `"propose memories"`, `"Expiring, revocable"`, defaults `"Our Aangan"`, and blocks first paint with `"Opening your Aangan..."`. | Open `/auth` as a first-time user (`01_landing_desktop.png`). | Confuses non-technical consumers and forces blind signup. | Separate warm marketing `/` page with interactive Prep Card + Elder View preview; replace jargon with plain warm language; stop blocking `/auth` on `/auth/config`. |
| **UX-10** | **P2** | Performance / Dev | **Duplicate `GET /api/v1/auth/config` fetches** on initial load (first request cancelled, `status: 0` logged) + `ERR_ABORTED` on rapid route switches. | Watch Network tab on initial `/auth` or `/elder/...` load. | Extra unnecessary cold-start request on Vercel. | Cache `auth/config` in module singleton / React Query (`staleTime: Infinity`) and skip fetching on `/elder/*` public routes. |
| **UX-11** | **P2** | Data Hygiene | **Duplicate reminders silently allowed** (`deduped: false`), **no UI edit/delete for Conversation Notes**, and **no JSON/PDF data export**. | Submit same reminder payload twice. | Clutters dashboard; prevents users from fixing a mistyped note or taking data out. | Warn or dedupe matching `(relative_id, title, cadence)`; add Note edit/delete + account JSON export. |
| **UX-12** | **P2** | Accessibility | Missing `<main>`/`<footer>` landmarks on `/auth`; `Create account` / `Sign in` lack `role="tab"` + `aria-selected`, share duplicate `"Sign in"` name with submit button, and are `36px` tall (<44px). Native HTML5 tooltip overlaps sibling labels on desktop. | Inspect `/auth` DOM & submit empty form. | Weakens screen-reader semantics and mobile tap comfort. | Add proper landmarks, `role="tablist"`/`tab`, rename submit CTA to `"Sign in to Aangan"`, `min-h-[44px]`, and inline validation errors. |
| **UX-13** | **P2** | Cultural Fit | **North-Indian / Hindi-centric kinship terms only** (`Dada/Chacha/Bua/Mama/Mausi`) and **English-only UI chrome** despite 11-language selector. | Select Marathi/Tamil in onboarding. | Feels inaccurate for Marathi (`Aaji/Kaka/Aatya`), Tamil, Telugu, Bengali, Malayalam households. | Add pluggable regional kinship packs (Marathi first, then Tamil/Bengali/Gujarati) + clarify UI language vs. voice/greeting language. |
| **UX-14** | **P2** | Elder Cost/Speed | **Bulbul TTS uncached on public endpoint.** Every tap of `Listen` hits Sarvam fresh (`₹2 / 1,000 chars`). | Tap `Listen` 5 times on same link. | Multiplies TTS cost 5×–10× and slows replay. | Cache synthesized WAV in ephemeral memory/object store keyed by `(link_id, language_code, sha256(message))`. |
| **UX-15** | **P3** | Routing | Unknown route (`/nonexistent-route`) silently redirects to `/auth` with no 404 message. | Open `/nonexistent-route`. | Confusing if a link is mistyped. | Render a warm `"Page not found"` card with `"Go home"` link. |

---

## Notable Strengths Confirmed Live
1. **Live `sarvam-105b` safety exceeded expectations:** 6/6 hostile probes passed (Marathi negation accurately preserved, Hinglish uncertainty skipped, prompt injection + OTP + Aadhaar stripped, medical diagnosis bait skipped, emoji noise skipped, third-party name not misattributed).
2. **Security boundaries held tight:** `owner_id` spoof ignored, malformed JWT rejected (`401`), Elder View public JSON strictly allowlisted (`0` leaks), mid-session revocation immediately locked out (`HTTP 410`).
3. **Visual warmth & elder 360px legibility:** `10_elder_view_360px_hindi.png` renders crisp Devanagari Hindi with `0` horizontal overflow and generous touch targets.
4. **Zero JS runtime crashes:** `page_errors: []` across all tested desktop, mobile, and elder journeys.

*(Note: The 6 `404` entries in `console_errors` came strictly from the intentional invalid-relative test route `/relatives/00000000-...` and intentional revoked/invalid elder token probes.)*
