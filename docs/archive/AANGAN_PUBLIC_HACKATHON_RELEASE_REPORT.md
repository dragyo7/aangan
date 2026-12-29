# Aangan — Public Hackathon Release Report

**Date:** 2026-12-26 (updated post-Gitleaks full-history scan)
**Base Commit (HEAD):** `3e4ee937b5733ab48f926d11608e44c6b3bebb05` (`main`, matches `origin/main`)
**Canonical Live URL:** https://dragyo7-aangan.vercel.app
**GitHub Repository:** https://github.com/dragyo7/aangan — **`PRIVATE`** *(not changed; awaiting founder approval)*

---

## 1. Executive Summary & Release Verdict

**Verdict: `READY FOR FOUNDER REVIEW — NOT YET PUBLIC OR ANONYMOUS-DEMO ENABLED`**

Aangan's codebase, database schema, security invariants, CI pipeline, production deployment (`3e4ee93`), real screenshots, and public-facing documentation are verified and ready for founder sign-off.

Two deliberate gates remain open per the release brief's safety rules:
1. **GitHub visibility remains `PRIVATE`** until the founder selects a `LICENSE`, fills in the security contact in [`SECURITY.md`](SECURITY.md), and approves pushing the local documentation changes and flipping visibility. *(The secret & full 20-commit Git history scan **passed** with zero leaked secrets.)*
2. **Anonymous sign-in (`Try a sample family, no signup`) remains `false`** on Supabase `aangan-staging` (`iztmnebiychpsbxcqvvp`). Tenant isolation is verified strong, **but** cost/abuse controls (`is_anonymous` Sarvam AI caps, `demo/seed` rate limits, CAPTCHA, stale-account cleanup) are not yet implemented, and the available Supabase MCP toolset cannot toggle Auth settings.

---

## 2. Actual HEAD & Branch State (VERIFIED)

- **Workspace:** `D:\Apnapan\Call-Family-More`
- **Branch:** `main` (tracking `origin/main`)
- **HEAD SHA:** `3e4ee937b5733ab48f926d11608e44c6b3bebb05` (`fix: harden sessions, deletion and elder replies; add Hindi/Marathi elder page`)
- **Includes `3e4ee93`?** Yes — `3e4ee93` is HEAD and matches `origin/main`.
- **Latest migration committed?** Yes — `supabase/migrations/20261225000003_same_owner_fks.sql`.
- **Latest migration applied to `iztmnebiychpsbxcqvvp`?** **Yes (VERIFIED)** via `list_migrations` (`20261225155358 same_owner_fks`) and `pg_constraint` query (all 3 unique + 11 composite same-owner FK constraints exist).
- **Local commits:** **Not pushed** and no new history rewrite performed. Working tree holds prepared documentation, archived docs, templates, and visual assets awaiting founder review before committing/pushing.

---

## 3. Current Public URL & GitHub Visibility (VERIFIED)

- **Production URL:** `https://dragyo7-aangan.vercel.app`
  - `GET /` → `HTTP 200`, `Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Strict-Transport-Security: max-age=63072000; includeSubDomains; preload`
  - `GET /health` → `HTTP 200`: `{"status":"ok","service":"aangan-api","version":"0.1.0","auth_mode":"supabase","sarvam_configured":true}`
- **GitHub Visibility:** `PRIVATE` *(verified via `gh repo view dragyo7/aangan`)* — **not yet public**.
- **Legacy Duplicate Vercel Project:** `aangan` (`aangan-ten.vercel.app`) is also `READY` on `3e4ee93` but lacks `DATABASE_URL` and `SARVAM_API_KEY` (reported in prior release report). Always share `https://dragyo7-aangan.vercel.app`.

---

## 4. Documentation Created & Rewritten

| File | Status | Summary |
| :--- | :--- | :--- |
| [`README.md`](README.md) | Rewritten | Concise visual product landing page with real screenshots, Mermaid core loop & architecture, accurate language status, quickstart, tests, demo status, limitations & roadmap |
| [`docs/PRODUCT_OVERVIEW.md`](docs/PRODUCT_OVERVIEW.md) | Created | Problem, target user, core loop, principles, current scope, non-goals & evidence status |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Created | Actual modular monolith architecture + 5 Mermaid diagrams (core loop, architecture, memory provenance, elder-link lifecycle, deployment/migration) + module maps |
| [`docs/LOCAL_DEVELOPMENT.md`](docs/LOCAL_DEVELOPMENT.md) | Created | Zero-dependency SQLite quickstart, optional local Supabase + Mailpit, tests, env var reference & Windows/WSL troubleshooting |
| [`docs/SECURITY_AND_PRIVACY.md`](docs/SECURITY_AND_PRIVACY.md) | Created | Data inventory, auth/RLS/same-owner FKs, elder links, AI redaction, headers, export/deletion & known risks |
| [`docs/AI_AND_SARVAM.md`](docs/AI_AND_SARVAM.md) | Created | Exact model IDs (`saaras:v4`, `sarvam-105b`, `bulbul:v4-flash`, `sarvam-translate:v1`), accurate native TTS speaker map, safety gates & caching |
| [`docs/DEMO_AND_JUDGING.md`](docs/DEMO_AND_JUDGING.md) | Created | 60-second evaluation flow, synthetic `[DEMO]` family details, current anonymous-auth gate status & dashboard steps |
| [`docs/DEMO_VIDEO_SCRIPT.md`](docs/DEMO_VIDEO_SCRIPT.md) | Created | 2-minute founder recording script, shot list & pre-recording privacy checklist (no fabricated video) |
| [`docs/ROADMAP.md`](docs/ROADMAP.md) | Created | Gate A (Pilot), Gate B (Beta), Gate C (GA) & explicit non-goals |
| [`docs/RELEASE_AND_OPERATIONS.md`](docs/RELEASE_AND_OPERATIONS.md) | Created | Environment topology, verified live status, migration/rollback procedures & evaluated launch recommendations (`bom1`, SMTP, monitoring, test/live separation) |
| [`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md) | Created | Engineering invariants, branching, PR checks & issue guidelines |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | Created | Standard root entry point linking to `docs/CONTRIBUTING.md` |
| [`SECURITY.md`](SECURITY.md) | Created | Configured for GitHub Private Vulnerability Reporting (no invented email; activates once repo is public & PVR is enabled) |
| [`.github/PULL_REQUEST_TEMPLATE.md`](.github/PULL_REQUEST_TEMPLATE.md) | Created | PR checklist enforcing invariants & verification |
| [`.github/ISSUE_TEMPLATE/bug_report.md`](.github/ISSUE_TEMPLATE/bug_report.md) | Created | Privacy-safe bug report template |
| [`.github/ISSUE_TEMPLATE/feature_request.md`](.github/ISSUE_TEMPLATE/feature_request.md) | Created | Privacy-safe feature request template |
| [`PUBLIC_RELEASE_CHECKLIST.md`](PUBLIC_RELEASE_CHECKLIST.md) | Created | Full exposure gate scan evidence & click-by-click publishing steps |
| [`docs/archive/README.md`](docs/archive/README.md) | Created | Classification index of all 60 archived historical reports |

---

## 5. Documents Archived (60 Root Markdown Files)

Root `.md` count reduced from **62** historical/mixed files to clean public entry points (`README.md`, `AGENTS.md`, `CONTRIBUTING.md`, `SECURITY.md`, `PUBLIC_RELEASE_CHECKLIST.md`, `AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md`).

- **54 tracked files** moved via `git mv` into `docs/archive/` (full Git history retained; `> **Archived document (historical snapshot).**` banner prepended).
- **6 previously untracked files** (`AANGAN_INDEPENDENT_REVIEW.md`, `SARVAM_INTEGRATION_AUDIT.md`, `SARVAM_OPTIMISATION_RESULTS.md`, `SARVAM_RELEASE_READINESS.md`, `SARVAM_RELIABILITY_IMPLEMENTATION.md`, `SARVAM_SECURITY_AND_CONCURRENCY_REVIEW.md`) scanned clean and moved to `docs/archive/`.
- **0 code references** to any moved root `.md` file.
- Full per-file classification table (filename, category, superseded-by link, rationale): [`docs/archive/README.md`](docs/archive/README.md).

---

## 6. Visual Assets Created (`docs/assets/`)

All 9 assets were captured locally via Playwright against the built `frontend/dist` + disposable SQLite backend seeded strictly with synthetic `[DEMO]` Sharma family data (`SARVAM_API_KEY` empty during capture). All 9 passed independent visual QA inspection (text-only subagent report: zero spinners, zero real PII/tokens/secrets).

| Asset | Size | Viewport / Content | QA Status |
| :--- | ---: | :--- | :---: |
| `docs/assets/dashboard-desktop.png` | 55.7 KB | 1280×800 — Home dashboard with reminders & dates | **PASS** |
| `docs/assets/family-tree-desktop.png` | 65.2 KB | 1280×800 — 3-generation React Flow family tree | **PASS** |
| `docs/assets/relative-prep-desktop.png` | 55.0 KB | 1280×800 — Dadi ji profile & Conversation Prep Card | **PASS** |
| `docs/assets/memory-proposal-desktop.png` | 51.0 KB | 1280×800 — Pending source-backed memory proposal & note capture | **PASS** |
| `docs/assets/elder-view-mobile.png` | 20.6 KB | 390×844 — Scoped Hindi elder greeting view (logged out) | **PASS** |
| `docs/assets/dashboard-mobile.png` | 25.1 KB | 390×844 — Responsive mobile dashboard | **PASS** |
| `docs/assets/settings-privacy-desktop.png` | 40.7 KB | 1280×800 — Settings, AI status, elder links & privacy controls | **PASS** |
| `docs/assets/auth-desktop.png` | 33.9 KB | 1280×800 — Auth / landing screen | **PASS** |
| `docs/assets/social-preview.png` | 279.6 KB | 1280×640 — OpenGraph social preview embedding real dashboard | **PASS** |

*Note: 18 untracked images in `research/screenshots/` and `research/sprint_screenshots/` were left untouched and excluded from staging.*

---

## 7. Demo Flow Status

- **Sample family seed (`POST /api/v1/demo/seed`):** **VERIFIED** locally via API and Playwright E2E (creates 10 `[DEMO]` relatives, 16 edges, 3 reminders, 1 note, 2 approved memories, 1 pending proposal; idempotent guard skips when `>=5` relatives exist).
- **Zero-signup hosted demo (`"Try a sample family, no signup"`):** **OFF / NOT AVAILABLE** on `https://dragyo7-aangan.vercel.app` because live Supabase reports `external.anonymous_users: false`.
- **Hosted external email signup:** **Likely blocked for non-team emails** until custom SMTP is configured on `aangan-staging` (reported in independent review; built-in mailer rate limit observed).
- **Demo video:** Script & shot list ready ([`docs/DEMO_VIDEO_SCRIPT.md`](docs/DEMO_VIDEO_SCRIPT.md)); **not recorded**.

---

## 8. Anonymous Sign-In Security Assessment (`iztmnebiychpsbxcqvvp`)

- **Prior & current live setting (VERIFIED):** `external.anonymous_users: false`, `external.email: true`, `disable_signup: false`, `mailer_autoconfirm: false`.
- **Database state (VERIFIED):**
  - `auth.users`: `1` non-anonymous user, `0` anonymous users.
  - RLS enabled on **10/10** `public.*` tables (`0` disabled), all policies target `TO authenticated` using `(select auth.uid()) = owner_id`.
  - Composite same-owner FKs: **11/11** constraints + **3/3** unique keys verified applied (`20261225155358 same_owner_fks`).
  - Storage buckets: `0`.
  - Supabase Security Advisor: `0` table/RLS issues; **1 `WARN`**: `auth_leaked_password_protection` disabled.
- **Decision: DO NOT ENABLE YET.** Tenant isolation is strong, **but**:
  1. `backend/app/auth.py` does not inspect the `is_anonymous` JWT claim, so anonymous users would have full access to paid Sarvam AI endpoints (`saaras:v4`, `sarvam-105b`, `bulbul:v4-flash`, `sarvam-translate:v1`).
  2. `POST /api/v1/demo/seed` has no rate limit.
  3. `SlidingWindowRateLimiter` (`backend/app/security.py`) is in-memory per serverless instance, not globally enforced.
  4. No automated cleanup job removes stale `is_anonymous = true` accounts and seeded rows.
  5. Available Supabase MCP tools do not expose an Auth settings mutation endpoint.
- **Dashboard enablement & rollback steps:** Documented in [`docs/DEMO_AND_JUDGING.md`](docs/DEMO_AND_JUDGING.md) and [`docs/RELEASE_AND_OPERATIONS.md`](docs/RELEASE_AND_OPERATIONS.md).
- **Two-session anonymous isolation test:** **Not tested** (cannot run against live Supabase while anonymous sign-ins remain disabled).

---

## 9. Secret & Full Git History Scan

- **Scope:** All **20 commits** in reachable history, **179 tracked files**, all `.env*` files ever committed, all 6 untracked `.md` files moved to `docs/archive/`, and all blobs >500 KB.
- **Tool:** Official **Gitleaks v8.30.1** (local binary, `--redact`, `--log-opts="--all"`, zero external upload) + custom Python regex/PII scanner.
- **Result: PASS (2 public publishable-key findings, 0 real secrets)** — Gitleaks scanned **20 commits (~1.23 MB)** in `518ms` and flagged **2** lines, both `.env.staging.example` L10 & L32 (`rule=generic-api-key`), confirmed to be Supabase's intentionally public client-side publishable key (`sb_publishable_...`, `contains_sb_secret=False`, len=46). Scanning all new/modified publishable files (`README.md`, `CONTRIBUTING.md`, `SECURITY.md`, `PUBLIC_RELEASE_CHECKLIST.md`, `AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md`, `docs/`, `.github/`) returned **0 findings**. Zero private keys, `sb_secret_`, Sarvam keys, JWTs, or database passwords found.
- Full evidence table: [`PUBLIC_RELEASE_CHECKLIST.md`](PUBLIC_RELEASE_CHECKLIST.md).

---

## 10. Tests & Validation Results (EXACT)

| Command / Check | Duration | Exit Code | Result |
| :--- | ---: | :---: | :--- |
| `cd backend && pytest -v` | 15.13s | `0` | **72 passed, 7 skipped** (`test_postgres.py` skipped locally; no `TEST_POSTGRES_URL`) |
| `cd frontend && npm run typecheck` | — | `0` | **PASS** (0 TypeScript errors) |
| `cd frontend && npm test` | 14.56s | `0` | **8 passed** (2 test files: `share.test.ts`, `utils.test.ts`) |
| `cd frontend && npm run build` | 7.02s | `0` | **PASS** (`dist/` built cleanly) |
| `python tests/e2e/test_aangan_e2e.py` (local SQLite + built `dist/`) | 15.1s | `0` | **PASS** (all critical journeys, 0 page errors) |
| Visual screenshot QA (9 PNGs in `docs/assets/`) | — | — | **9/9 PASS** (synthetic data, zero PII/secrets) |
| Markdown link, image & Mermaid validator | — | `0` | Re-verified post-report (target: 0 broken links, 0 Mermaid header issues) |
| Local `test_postgres.py` & `test_production_mode.py` | — | — | **Not run locally** (no local PostgreSQL); **verified green in CI run `51810381132`** on `3e4ee93` |

---

## 11. CI & Vercel Status (VERIFIED)

- **GitHub Actions CI (`Aangan CI` on `3e4ee93`):** Run `51810381132` — `completed / success` (`1m52s`; includes `backend` on Postgres 17, `frontend`, and `e2e` production-mode Playwright).
- **Vercel Production (`dragyo7-aangan`):** `dpl_GmBjseAeVr6hHbsWNSk7mjZP7noz` — `READY`, commit `3e4ee937b5733ab48f926d11608e44c6b3bebb05`, live at `https://dragyo7-aangan.vercel.app`.
- **Duplicate Vercel Project (`aangan`):** `dpl_Emhkjsr5FJJDqwCQPPEUoS4FfVhe` — `READY` (legacy duplicate without secrets; do not demo).

---

## 12. Production Changes Made in This Session

**None.** No production database data, migrations, RLS policies, storage policies, Auth settings, DNS, billing, or Vercel environment variables were modified. All actions on hosted systems were strictly **read-only**.

---

## 13. Remaining Founder Actions (Before Dec 29 Submission)

1. **Choose a `LICENSE`** (e.g., MIT, Apache-2.0, or Source-Available) and add `LICENSE` to repo root.
2. **Complete [`SECURITY.md`](SECURITY.md):** Add a real security contact email or enable GitHub Private Vulnerability Reporting.
3. **Review & approve local changes**, then commit, push to `origin/main`, flip `dragyo7/aangan` visibility from `PRIVATE` → `PUBLIC`, enable GitHub Private Vulnerability Reporting, and upload `docs/assets/social-preview.png` as GitHub social preview.
4. **Decide judge access path:**
   - Option A (safest): Share a temporary synthetic reviewer account privately or add custom SMTP (e.g., Resend/Postmark/SES) so judges can confirm email signups.
   - Option B (instant demo): Implement `is_anonymous` Sarvam AI caps + `demo/seed` rate limit + CAPTCHA + cleanup job, then enable **Allow anonymous sign-ins** on `aangan-staging` (or a dedicated demo Supabase project) and test 2-session isolation.
5. **Record the 2-minute demo video** using [`docs/DEMO_VIDEO_SCRIPT.md`](docs/DEMO_VIDEO_SCRIPT.md) (synthetic data only).
6. **Enable Leaked Password Protection** in Supabase Auth Dashboard (`auth_leaked_password_protection` WARN).
7. **Run physical Android QA** (WhatsApp browser, TalkBack, 150% text, Marathi voice listening check) when convenient before real-family pilot.

---

## 14. Risks & Rollback Instructions

- **Risk — Uncapped anonymous AI costs (if anonymous auth enabled prematurely):** Mitigate via `is_anonymous` gating/quotas before enabling. Rollback: toggle **Allow anonymous sign-ins** off in Supabase Dashboard.
- **Risk — Single Supabase project (`aangan-staging`):** No separate production vs. staging DB yet. Keep real family onboarding paused until separated.
- **Risk — Duplicate Vercel URL (`aangan-ten.vercel.app`):** Consider removing/renaming in Vercel Dashboard to avoid confusion.
- **Risk — Untracked `research/` screenshots (18 PNGs):** Do not commit without inspecting every image for personal data.
- **Application rollback:** Promote a prior `READY` deployment in Vercel `dragyo7-aangan` (e.g., `dpl_hkwcLiLEczdcLXaXJa5ThnNW2Q8x` for `e7f0a6f`).

---

## 15. Status Separation Summary

- **Completed & Verified:** Ground-truth verification (`3e4ee93`, CI, Vercel, Supabase migrations/RLS/FKs), full 20-commit secret scan, 60-file archive (`54` via `git mv`), 9 real synthetic screenshots (+ visual QA), 11 canonical docs + rewritten `README.md` + `CONTRIBUTING.md` + `SECURITY.md` + `.github/` templates, `pytest` (72 passed), frontend `typecheck`/`test`/`build` (8/8 passed), local Playwright E2E (`PASS`, 0 page errors).
- **Blocked / Held for Founder Approval:** Flipping GitHub repo `PRIVATE` → `PUBLIC`, choosing `LICENSE`, filling `SECURITY.md` contact, pushing commits, enabling anonymous sign-in on Supabase `iztmnebiychpsbxcqvvp`, Vercel region move (`iad1` → `bom1`), custom SMTP setup.
- **Not Tested in This Pass:** Live 2-session anonymous isolation (disabled), live Sarvam accuracy/latency/Marathi voice perception on `3e4ee93` (prior `a3234cb` results are *reported*), physical Android device QA (TalkBack, WhatsApp browser, 150% font scaling), local PostgreSQL tests (verified via CI instead).
