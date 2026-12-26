> **Archived document (historical snapshot).** Superseded by [SECURITY_AND_PRIVACY.md](../SECURITY_AND_PRIVACY.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Password Recovery Implementation & Verification

**Date:** 2026-12-25
**Environment Tested:** Local Supabase CLI `3.8.0` + GoTrue + **Mailpit** (`http://127.0.0.1:54324`, `0` outbound emails) + FastAPI (`:8001`) + Vite React (`:5173`).
**Files Modified:**
- [frontend/src/lib/auth.tsx](../../frontend/src/lib/auth.tsx) — added `requestPasswordReset()`, `completePasswordReset()`, and module-level singleton `fetchAuthConfigOnce()`
- [frontend/src/pages/AuthPage.tsx](../../frontend/src/pages/AuthPage.tsx) — added `forgot` & `reset` modes, `Forgot password?` button, `Show password` toggle, `#type=recovery` / `#type=signup` / `#error_code=otp_expired` handling via `useLocation().hash`, and immediate `window.history.replaceState(...)` token stripping
- [frontend/src/App.tsx](../../frontend/src/App.tsx) — fixed `RequireAuth` to preserve `window.location.hash` when redirecting `/` → `/auth`

---

## Real Bugs Caught & Fixed During Browser Testing
1. **`RequireAuth` stripped Supabase auth hashes:** Clicking a confirmation email redirected to `http://localhost:5173/#access_token=...&type=signup`, which `<Navigate to="/auth" replace />` wiped before `AuthPage` could read it. Fixed by forwarding `window.location.hash`.
2. **Same-route hash changes ignored:** `useEffect(..., [])` didn't re-run when navigating from `/auth` → `/auth#error_code=otp_expired`. Fixed by depending on `location.hash` from `useLocation()`.
3. **Playwright strict-mode / a11y label collision:** `Show password` button substring-matched `get_by_label("Password")`; updated test selectors to `exact=True`.
4. **Duplicate `/api/v1/auth/config` fetch:** Eliminated via singleton promise (`duplicate_auth_config_count: 1`).

---

## Verified Local Test Matrix (`research/sprint_results.json`)

| Scenario | Result | Screenshot / Evidence |
| :--- | :---: | :--- |
| Signup requires email confirmation (`enable_confirmations = true`) | **PASS** | No `access_token` returned before confirm |
| Confirmation email captured in Mailpit & link opens confirmed banner | **PASS** | `"Your email is confirmed! Please sign in to open your Aangan."` |
| Expired / invalid recovery link (`#error_code=otp_expired`) | **PASS** | `research/sprint_screenshots/auth_expired_link_390.png` |
| Request password recovery via `Forgot password?` → Mailpit email | **PASS** | Mailpit captured recovery message |
| Open valid recovery link → `Choose a new password` & token stripped from URL | **PASS** | `research/sprint_screenshots/auth_reset_password_390.png` (`access_token` absent from `page.url`) |
| Password update (`PUT /auth/v1/user`) → old password rejected | **PASS** | `role="alert"` shown on old password |
| Login with new password succeeds (`→ /`) | **PASS** | Redirected cleanly to authenticated Dashboard |
| Zero page errors & `390px` mobile usability | **PASS** | `page_errors: []`, `auth_mobile_390.png` |

---

## Remaining Deployment Step (NOT Deployed Yet)
- Changes are verified **locally only** (per sprint safety rule — no deploy executed).
- Before deploying to production, configure **custom SMTP** (Resend / Postmark) on hosted Supabase so real password recovery emails do not hit the 2/hr built-in limit or bounce warnings.
