# Aangan: Independent Review

**Reviewed:** 25 Dec 2026, 20:59-21:15 IST · **Commit:** `e7f0a6f03f607ebb6f5aedfd86b3e9d0a6092247` (`main`)
**Method:** read-only on the repository, hosted Supabase and production. All tests ran on a disposable copy with synthetic data.

Evidence labels: **Verified** (checked in this review), **Reported** (from older docs), **Inferred**, **Not tested**.

> **Update, 25 Dec 2026 (local, uncommitted):** F-03 to F-10 and F-12, elder tokens in logs, silent failures, dialogs opening half off-screen (missed in the review), the English-only elder page, the Marathi voice, translation, WhatsApp sharing and calendar reminders are fixed in the working tree. Tests: 79 backend (7 on Postgres), 8 frontend, 2 browser runs, and a live Sarvam check of translation, voice, transcription and memories. **Still open:** F-01 (public repo), F-02 (judge access), F-11, deployment, migration `20261225000003`, hosting region, real phone tests. Everything below describes commit `e7f0a6f`.

---

## 1. Executive verdict

**Overall: `Promising with Conditions`.** The core loop works and the backend is unusually careful for a project this young. The hosted version is weaker than the local one, because the tests run on SQLite with local login while production runs on Postgres with Supabase login. Most serious findings sit in that gap.

| Area | Verdict | Why |
|---|---|---|
| Engineering | Strong | 68 backend tests, E2E and build pass; clear modular code |
| Security and privacy | Promising with Conditions | Tenant isolation held; deletion is incomplete |
| UX | Needs Significant Work | Signup, 1-hour sessions and an English-only elder page |
| AI reliability | Promising with Conditions | Good guards and fallbacks; live output not tested here |
| Hackathon readiness | Not Ready today, fixable | Repo is not public; outside signup is very likely blocked |
| Pilot readiness | Not Ready | Gate A below |
| Public GA readiness | Not Ready | Gate C below |

## 2. What was verified

| Check | Result |
|---|---|
| Local HEAD vs `origin/main` tracking ref | Same SHA, `e7f0a6f`. No fetch was run |
| Working tree | 5 untracked Sarvam docs and 2 untracked screenshot folders, as reported |
| `pytest -q` (Python 3.12.16) | **68 passed**, 1 warning, 12.67 s |
| `npm run typecheck` / `npm test` / `npm run build` | Exit 0 / **4 of 4** / exit 0, 3.04 s |
| `npm audit --omit=dev` | 0 vulnerabilities |
| `python tests/e2e/test_aangan_e2e.py` (local auth, no Sarvam key) | **Passed** |
| Both migrations on a throwaway Postgres, API driven against it | Applied; found F-04 to F-08 |
| Live `/health`, `/api/v1/auth/config` | 200; Supabase mode, Sarvam configured |
| Live `/api/v1/dashboard` without login | "Authentication required." |
| Live invalid elder link | 404 and a safe "link has ended" screen |
| Live `/privacy` | Loads |
| Hosted Supabase (`aangan-staging`, `ap-south-1`) | RLS on for all 10 tables, all empty; one security warning: leaked-password protection is off |
| Hosted auth settings | Email confirmation is required; no Google or anonymous login |
| Hosted auth logs, last 24 h | signup: 2 x 200, 2 x 400 `email_address_invalid`, 1 x 429 `over_email_send_rate_limit` |
| Secret pattern scan over Git history | No matches; only `.env*.example` files were ever committed |
| Anonymous fetch of the GitHub URL and anonymous clone | Both failed, consistent with a private repo |

## 3. Reported, not independently verified

- GitHub Actions run `51805608731` and Vercel deployment `dpl_hkwcLiLEczdcLXaXJa5ThnNW2Q8x`: no access. That production serves `e7f0a6f` is therefore Reported.
- Live Sarvam accuracy and latency, voice quality, and the "110 viewport checks".
- Sarvam prices for speech and translation (the repo's own doc cites a third party).

## 4. Product review

- **Problem:** adults living away from parents forget the small details that make a call warm.
- **Best part:** a no-login voice greeting for an elder plus memories traced to a note. This is the demo.
- **Biggest product gap:** reminders appear only inside the app. There is no push, email or calendar path in the code, so the first step of the loop depends on the user already opening Aangan.
- **Second gap:** the elder page is English only (`frontend/src/pages/ElderViewPage.tsx`), though links default to Hindi voice. Only the expired-link screen has Hindi.
- **Focus:** reasonable. The family tree is good support, not a reason to return.
- **Pilot design:** 10-15 families for 2-4 weeks is sensible. No real user evidence exists yet.

## 5. Architecture review

React PWA -> FastAPI modular monolith -> Supabase Postgres, with Sarvam behind a provider interface. No background jobs.

**Strengths:** deterministic kinship engine, clean AI abstraction with fallbacks, owner filters on every query read, bounded TTS cache with single-flight and a revocation guard.

**Weaknesses**
- SQLite tests do not enforce the Postgres `CHECK` limits.
- Rate limits and caches live in process memory (`backend/app/security.py`, `backend/app/ai/tts_cache.py`), so each serverless instance has its own.
- Async routes make blocking SQLAlchemy calls and hold the request open during the LLM call (`notes.py:163,185`).
- Functions run in `iad1` (US East) while the database is in Mumbai. An invalid elder link took 2.05-2.15 s over three requests; endpoints without a database call took 0.33-0.55 s.

## 6. Security and privacy findings

| ID | Severity | Finding and evidence | Fix | Gate |
|---|---|---|---|---|
| F-01 | High (hackathon) | Repo not publicly reachable. The hackathon requires a public repo | Make public after founder review | Submission |
| F-02 | High | **Outside users very likely cannot sign up.** Confirmation is on and logs show a send-limit 429. Supabase's built-in mailer serves only project team addresses. Whether custom SMTP is set could not be read directly | Custom SMTP, or a demo login for judges | Submission, A |
| F-03 | High | **Sessions end after the access token expires.** `auth.tsx:118,158` stores only the access token; `refresh_token` appears nowhere in `frontend/src`. Supabase's usual lifetime is 1 hour (hosted value not read). Simulated locally: saving fails, and a reload sends the user to login and loses the typed note | Store and refresh the session; redirect on 401; keep drafts | A |
| F-04 | High | **Long elder replies fail with 500.** API allows 600 characters (`schemas.py:454`), but the reply is copied into a timeline summary (`elder.py:213`) capped at 400 (`20261225000001_initial_schema.sql:145`). On Postgres 360 worked; 380 and 600 failed | Truncate the summary; add a Postgres test | Submission, A |
| F-05 | Medium | **Deleted memories survive.** Approval copies text into `timeline_events` (`memories.py:64`). After deleting the memory and its note, the text was still in the export | Store no content in the event, or delete it too | A |
| F-06 | Medium | "Delete my data" leaves the Supabase login. The UI discloses this | Admin deletion on the backend | A (manual), C |
| F-07 | Medium | Signup details lost when confirmation is on: family name and language are never saved, and the name becomes the email prefix (`routers/auth.py:168`). `RequireAuth` never sends unfinished users to onboarding. Elders could see "A message from abhi.k" | Redirect until onboarding is complete | Submission, A |
| F-08 | Low | 500 instead of 4xx for blank notes, bad UUIDs, null title/date/name patches and NUL characters. Six parallel first `/auth/me` calls gave one 200 and five 500s | Validate; handle the insert conflict | B |
| F-09 | Low | Via direct database access, a signed-in user can attach their own row to another family's `relative_id` if they know the UUID. They still cannot read that family's data | Composite foreign keys on owner and relative | C |
| F-10 | Low | No Content-Security-Policy header seen, while the token sits in `localStorage` | Add a CSP | B |
| F-11 | Low | API docs and schema are public | Decide deliberately | C |
| F-12 | Low | Notes go to Sarvam before any secret filter; the filter covers proposals. The privacy page wording matches this | Warn or redact before sending | B |

**Assessed areas**
- **Tenant isolation:** user B got 404 for A's relative and timeline; B saw 0 of A's rows under RLS.
- **RLS caveat:** if the backend connects as the database owner, as the example configuration suggests, API requests bypass RLS. Owner filters in code are then the real protection.
- **Elder links:** 256-bit tokens, hashed at rest, expiring, revocable, no-store. Good.
- **Audio:** no path in the code writes it to storage.
- **Logs:** the global handler logs only error type and route. Elder tokens are part of that path, so an unhandled error writes a live token to logs (seen during F-04). **Medium; redact before Gate A.**

## 7. AI and Sarvam review

- **Integrated:** Saaras v4, Sarvam 105B, Bulbul v4 Flash, Sarvam Translate. **Used by the UI:** the first three. No frontend code calls Translate.
- **Safety:** notes are delimited as untrusted, output is schema-checked, and every proposal needs approval. Sound design, though pattern filters can be bypassed.
- **Language:** only Hindi and English voices are verified. The other nine languages fall back to a Hindi voice, including **Marathi**.
- **Mismatch:** a greeting typed in English is read as Hindi by default. Nothing translates it.
- **Cost (estimate):** from the repo's figures, one 180-character greeting is 180/1000 x Rs 2.00 = Rs 0.36 and a 20 s note is 0.33 x Rs 0.49 = Rs 0.16. Confirm on the Sarvam billing page.
- **Not tested:** live accuracy, noisy speech, elder voices, real latency.

## 8. Frontend, UX and accessibility

- Calm, legible design with large elder buttons.
- Several actions fail without a message: delete relative, mark contacted, add date, add reminder, create or revoke an elder link, remove a tree connection. (Corrected: add and edit relative do show errors.)
- Note-save errors show visually but are not announced to screen readers (`RelativeProfilePage.tsx:639`).
- `refreshUser` signs the user out on any failure, including a network blip (`auth.tsx`).
- No WhatsApp share button; the user copies a URL.
- **Not tested:** physical Android, WhatsApp browser, TalkBack, 150% text.

## 9. Backend, database and API

- Schema, foreign keys, indexes and cascades are good.
- Lists of notes, memories and links have no pagination. Fine for a pilot.
- A late reminder moves its future time of day, because the next date counts from completion (`services/reminders.py:16`).
- Kinship spot check of 18 relations gave sensible labels, including Bua, Mausi, Jija, Bhanja and Bhabhi. Chacha/Tau is correctly shown as uncertain.

## 10. Testing and QA

Commands and results are in section 2. Gaps, in order:
1. No Postgres tests in CI. F-04 would have been caught.
2. No test of the Supabase login flow in the browser, session expiry or onboarding after confirmation.
3. Frontend unit tests cover one helper file only.
4. CI does not run the E2E test.
5. Sarvam tests use mocks, so they prove handling, not quality.

## 11. Deployment and operations

- CI covers backend tests, typecheck, unit tests and build.
- No error alerting or uptime monitor found in the repo. Backups and rollback were not verified.
- The production app uses a project named `aangan-staging`. Separate the two before real families join.

## 12. Business assessment

- **ICP and payer:** plausible, unproven.
- **Wedge:** elder voice links in Indian languages. The tree and reminders are easy to copy.
- **Pricing:** Rs 1,199 a year in the repo is a hypothesis with no willingness-to-pay evidence.
- **First 10 families:** personal network. **100:** only if elder links get opened and answered. **1,000:** no credible route shown yet.

## 13. Risk register

| Rank | Risk | Severity | Likelihood | Owner | Gate |
|---|---|---|---|---|---|
| 1 | Judges cannot sign in | High | High | Founder | Submission |
| 2 | Repo still private at submission | High | Certain until changed | Founder | Submission |
| 3 | User logged out, note lost | High | High | Engineering | A |
| 4 | Elder reply fails | High | Medium | Engineering | Submission |
| 5 | Deleted health detail remains stored | Medium | High | Engineering | A |
| 6 | Elder cannot read the page | Medium | High | Product | Submission |
| 7 | Users forget the app | Medium | High | Product | B |

## 14. Prioritised plan

| P | Action | Done when | Effort | Gate | Needs founder approval |
|---|---|---|---|---|---|
| P0 | Make repo public, add a licence | Opens in a logged-out browser | S | Submission | Yes |
| P0 | Working judge access | A stranger reaches the demo family in under 1 minute | S-M | Submission | Yes |
| P0 | Fix F-04 | A 600-character reply succeeds on Postgres | S | Submission | Deploy |
| P0 | Fix F-07 | New user always reaches onboarding; name is right | S | Submission | Deploy |
| P0 | Session refresh (F-03) | Session survives 2 hours | M | Submission, A | Deploy |
| P1 | Elder page in Hindi and Marathi; translate greeting with preview | Whole page follows the link language | M | Submission | Deploy |
| P1 | Verified Marathi voice | A Marathi speaker approves it | S | Submission | Config |
| P1 | Fix F-05; redact elder tokens in logs | Deleted text absent from the database and export | S | A | Deploy |
| P1 | Error messages on all actions | Every failed action shows a message | S | A | Deploy |
| P1 | WhatsApp share button | One tap opens WhatsApp with the link | S | Submission | Deploy |
| P2 | Move functions to Mumbai | Benchmark before and after | S | A | Yes |
| P2 | Postgres and E2E in CI | Both run on each push | M | B | No |
| P2 | One reminder channel outside the app | Reminder arrives with the app closed | M | B | Yes |
| P3 | Shared cache and rate limits, CSP, F-09 | Hold across instances | M | C | Yes |

## 15. Pilot checklist (Gate A)

| Item | Status |
|---|---|
| Tenant isolation | Pass |
| Voice consent and memory approval | Pass (code and local tests) |
| Elder link expiry and revocation | Pass |
| Signup email for outsiders | Fail (Inferred, strong evidence) |
| Session longer than token lifetime | Fail |
| Complete deletion | Fail |
| Physical Android and WhatsApp browser | Not tested |
| Real elder voice quality | Not tested |
| Support contact and incident process | Not verified |

## 16. Public GA checklist (Gate C)

| Item | Status |
|---|---|
| Everything in Gate A | Fail |
| Legal review of privacy and terms | Not done (page says so) |
| Shared rate limits and cache | Fail |
| Monitoring and alerts | Not found |
| Tested backup and restore | Not tested |
| Evidence of retention | None |

## 17. Founder decisions

1. When to make the repo public, and which internal docs to keep in it.
2. How judges get in: demo login, SMTP, or confirmation off for the event.
3. Main track: Call Family More is the natural fit.
4. Whether to move hosting to Mumbai.

## 18. What not to build yet

Rust rewrite, payments, in-app calling, sibling sharing, a medical feature, microservices, or voice cloning. None fixes a current failure.

**Documentation:** there are 61 Markdown files (about 45,000 words) in the root, many contradicting each other. README says 29 backend tests; there are 68. `AANGAN_PILOT_READINESS.md` says data export is missing; it exists. Keep README, DEMO_GUIDE, one security doc and one roadmap as sources of truth, and move the rest to `docs/archive`. `FINAL_RELEASE_REVIEW.md:89` also exposes a local Windows path.

## 19. Final recommendation

**Do not invite families yet.** Proceed with 3-5 known families once Gate A passes, then widen.

**Next five actions**
1. Open judge access and make the repo public.
2. Fix elder replies, onboarding and session refresh.
3. Make the elder page Hindi and Marathi, using Sarvam Translate.
4. Test on a real phone inside WhatsApp with one Marathi or Hindi speaker.
5. Record a 2-minute video built around the elder link.

**What would change the verdict:** a stranger completing signup unaided, a session lasting a day, and elders opening and answering links without help.

## 20. Appendix

- **Read in full or most part:** backend auth, config, database, security, all routers, Sarvam provider, safety filter, TTS cache; both migrations; CI, Vercel and Render config; frontend auth, API client, routes, elder page, recorder and login page. **Partly read:** profile, dashboard and onboarding pages, kinship engine, tests. **Not read closely:** audio parser, fallback provider, most Markdown files.
- **No access used:** GitHub settings, Vercel dashboard, Sarvam billing, secrets.
- **No changes made** to code, Git, production, hosted data or settings. This report is the only new file and is uncommitted.
- **Limits:** no authenticated production flow, live Sarvam call, load test or physical device was tested.
