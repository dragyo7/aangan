> **Archived document (historical snapshot).** Superseded by [SECURITY_AND_PRIVACY.md](../SECURITY_AND_PRIVACY.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Independent Security Review (Uncommitted Working Tree)

**Review Date:** 2026-12-25
**Scope:** Full uncommitted diff + 22 untracked files + dependency audit + token/RLS review.

---

## 1. Automated Scans Executed
- **Secret / credential regex scan** (`jwt`, `sb_secret_`, `sk_`, `gho_`/`ghp_`, Postgres URI with password, test passwords, raw `access_token=`/`token=` values) across **all** modified & untracked text files:
  - **`0` real secrets, JWTs, API keys, or test passwords found.**
  - `1` false-positive/low-severity hit (subsequently replaced with `<local-postgres-password>` placeholder): `.env.local.example` previously contained the local Supabase CLI default URI.
- **Dependency audit (`cd frontend && npm audit`):** **`found 0 vulnerabilities`** (prod + dev).
- **Gitignore verification:** `.env`, `.env.local`, `frontend/.env.local`, `supabase/.temp/`, `supabase/.branches/` all confirmed ignored.

---

## 2. Detailed Security Findings

| ID | Severity | Area | Finding | Impact & Remediation |
| :--- | :---: | :--- | :--- | :--- |
| **SEC-R1** | **Medium** | URL Error Reflection (`AuthPage.tsx`) | `#error_description=...` is rendered directly into the `role="alert"` banner (`errDesc?.replace(/\+/g, ' ')`). React escapes HTML (no XSS), **but** attackers can craft a phishing link like `/auth#error_description=Account+locked+call+FAKE-NUMBER` using Aangan's legitimate domain. | Map known `error_code` values (`otp_expired`, `access_denied`) to static trusted messages; never echo arbitrary URL-supplied prose verbatim. |
| **SEC-R2** | **Medium** | Recovery Token Hygiene (`AuthPage.tsx`) | `switchMode()` does not clear `recoveryToken`, `password`, or `confirmPassword` if the user clicks `"Back to sign in"` from the password reset screen. Token stays in React component memory until unmount/reload. | Reset `setRecoveryToken(null)`, `setPassword('')`, `setConfirmPassword('')` inside `switchMode()`. |
| **SEC-R3** | **Low** | Committed QA Metadata (`research/qa_results.json`) | Previously contained a disposable staging `user_id` (now redacted to `"[redacted-disposable-qa-user]"`). Not a credential or PII, and all app rows were deleted via `DELETE /api/v1/auth/me`. | Redacted in `research/qa_results.json` (delete that synthetic row in Supabase Dashboard if desired). |
| **SEC-R4** | **Low** | Default Local DB Example (`.env.local.example`) | Previously contained literal local-default DB password (now replaced with `<local-postgres-password>`). | Resolved in `.env.local.example`. |
| **SEC-R5** | **Low** | `Referrer-Policy` & Recovery Hash | Recovery `#access_token=...` is stripped immediately via `window.history.replaceState(null, '', window.location.pathname)`, and `frontend/index.html` + `vercel.json` both enforce `Referrer-Policy: no-referrer`. | Verified sound; zero token leakage in address bar (`assert "access_token" not in page.url` passed). |
| **SEC-R6** | **Info** | Account Isolation & RLS | All 10 local Postgres tables verified `rowsecurity = true` and `0` `anon` grants; `prep-card` cache key includes `owner_id` & `relative_id`; cross-owner `/prep-card` returns `HTTP 404`; `owner_id` spoofing ignored. | Verified sound. |
| **SEC-R7** | **Info** | Screenshots & Reports Hygiene | Checked all 18 screenshots & 17 markdown reports: synthetic `[DEMO]` households only (`Sharma`/`Verma`/`Kulkarni`), zero real family PII, zero live secrets. | Verified sound. |

---

## 3. Severity Tally
- **Critical:** `0`
- **High:** `0`
- **Medium:** `2` (`SEC-R1` URL error text spoofing, `SEC-R2` recovery state clearing)
- **Low:** `2` (`SEC-R3` QA `user_id` in JSON, `SEC-R4` `.env.local.example` literal)
