> **Archived document (historical snapshot).** Superseded by [AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md](../../AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Post-MVP Engineering Audit Report

**Audit Date:** 2026-12-25
**Baseline Commit:** `17e0d21`
**Auditor:** Principal Engineer & Independent QA/Security Auditor

## 1. Feature Verification Matrix

| Feature | Implemented | Tested | Production Verified | Gaps / Notes |
| :--- | :---: | :---: | :---: | :--- |
| Auth (register, login, logout, session persistence) | Yes | Yes (unit + E2E) | **No** | Local JWT now revokes on logout (`revoked_tokens`). Frontend Supabase Auth REST wiring added, but untested against a live Supabase project. |
| Private family space & onboarding | Yes | Yes (unit + E2E) | **No** | Auto-creates `Self` node; `[DEMO]` seed explicitly labeled. |
| Relative CRUD & dependent cascade deletion | Yes | Yes (unit + E2E) | **No** | Verified on SQLite (`PRAGMA foreign_keys=ON`). PostgreSQL live staging verification pending. |
| Deterministic kinship / Rishta engine | Yes | Yes (33+ paths + edges) | Yes (pure logic) | Added half-sibling detection, conflicting-edge ambiguity flagging, and API cycle rejection. Step/adoptive relations require explicit `relationship_override` (documented). |
| Interactive React Flow family tree | Yes | Yes (E2E) | Local build | Lazily code-split (`199.96 kB` chunk). Cleaned repeated `parent of` edge labels. |
| Relationship dashboard (no streaks/guilt) | Yes | Yes (E2E) | Local build | Fixed non-deterministic sort anchor; verified due reminders, reconnect list, dates, notes. |
| Deterministic reminders (recurring/once, pause/resume) | Yes | Yes (unit + E2E) | Local build | Month-end, leap year, UTC date math, pause/resume, complete tested. **Note:** in-app due reminders only — no OS/Web Push background notifications in MVP. |
| Conversation preparation cards | Yes | Yes (unit + E2E) | Local build | Verified memories separated clearly from suggested starters. |
| Typed & ≤30s voice conversation notes | Yes | Partial | **No** | Typed flow verified E2E. Voice consent, MIME allowlist, and server-side WAV duration check verified via pytest. Live microphone + `saaras:v4` API untested (no `SARVAM_API_KEY`). |
| AI memory extraction & approval workflow | Yes | Yes (unit + E2E + mock) | **No** | Strict JSON schema, source linkage, duplicate proposal guard, prompt-injection delimiters, secret filtering, negation/uncertainty warnings verified. Live `sarvam-105b` untested (no key). |
| Chronological timeline w/ source inspection | Yes | Yes (E2E) | Local build | Approved memories link to expandable source note. |
| Elder links (scoped, expiring, revocable, TTS) | Yes | Yes (unit + E2E) | **No** | SHA-256 token hash, rate limits, reply cap (25), `no-referrer`, `no-store`, instant revocation (`HTTP 410`). Live `bulbul:v4-flash` untested (no key); browser `speechSynthesis` fallback works. |
| Privacy card & multi-account isolation | Yes | Yes (unit + E2E) | Local build | Fixed P0 missing `queryClient.clear()` on account switch/sign-out. |
| PWA shell & service worker | Yes | Inspected | Local build | Upgraded to `sw.js` v2 with strict allowlist caching and old-cache pruning. |
| Supabase PostgreSQL schema & RLS | Yes (SQL) | Static review | **No** | Not executed on live PostgreSQL yet — no dedicated staging credentials available. |
| GitHub Actions CI & Deploy configs | Yes | Not pushed | **No** | `.github/workflows/ci.yml`, `backend/Dockerfile`, `docker-compose.yml`, `frontend/vercel.json` present. |

## 2. Frontend Performance (Before vs. After)

| Metric | Before Audit (`17e0d21`) | After Route & React Flow Lazy Split | Improvement |
| :--- | :---: | :---: | :---: |
| Initial JS Bundle | `690.72 kB` (`213.62 kB` gzip) | **`344.12 kB` (`108.59 kB` gzip)** | **-50.2% minified / -49.2% gzip** |
| Initial CSS Bundle | `50.93 kB` (`9.36 kB` gzip) | **`35.12 kB` (`6.93 kB` gzip)** | **-31.0% minified / -26.0% gzip** |
| Vite >500 kB Warning | Yes | **Eliminated (0 warnings)** | Clean build |
| `FamilyTreePage` (+ `@xyflow/react`) | Bundled eagerly on all routes | Lazy chunk (`199.96 kB` / `65.18 kB` gzip) | Only fetched on `/tree` |
| `ElderViewPage` | Bundled with full app (`691 kB`) | Lazy chunk (**`7.77 kB` / `2.80 kB` gzip**) | **-98.9% JS payload for elders!** |

## 3. Confirmed Code Quality & Hygiene Findings
- **Dead / mock-only code check:** All dashboard/profile actions connect to real backend routes; no placeholder buttons found. `[DEMO]` seed is strictly opt-in and explicitly tagged.
- **Unused dependencies check:** All dependencies in `frontend/package.json` (`@radix-ui/*`, `@tanstack/react-query`, `@xyflow/react`, `lucide-react`, `react-router-dom`, `clsx`, `tailwind-merge`) are actively imported.
- **Duplicate proposal bug (Fixed):** Re-calling `POST /api/v1/notes/{note_id}/propose-memories` previously inserted duplicate pending proposals; now deduplicated by normalized text per `source_note_id`.
- **Open P2/P3 items (deferred intentionally):**
  - `helpers.py` `enrich_relative()` executes 3 count/lookup queries per relative (fine for family-sized graphs <100 members; batch-aggregate query recommended if scaling).
  - Rate limiter is in-memory per process; move to Redis/edge gateway for multi-replica deployments.
  - Adoptive / step-kinship graph edge types are currently handled via `relationship_override` instead of dedicated edge subtypes.
  - Actual OS/Web Push notifications are out of scope for MVP (in-app deterministic reminders only).
