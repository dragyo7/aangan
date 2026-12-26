> **Archived document (historical snapshot).** Superseded by [AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md](../../AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Independent Release Readiness Decision

**Review Date:** 2026-12-25
**Reviewed State:** Uncommitted working tree on top of `17f2d39` (`main`)
**Mode:** Read-only independent review — **no commits, pushes, deploys, or hosted changes performed.**

---

## Recommendation: **`NEEDS CHANGES`** *(small, quick 5-minute fixes before committing — no Critical or High blockers!)*

The remediation sprint is **solidly built** (`0` Critical, `0` High, `34/34` pytest, `4/4` vitest, `0` tsc errors, `0` build warnings, `0` npm audit vulnerabilities, `0/38` mobile overflows, `7/7` local Mailpit recovery checks). However, **three real Medium findings** caught in this independent review are tiny to fix and worth landing cleanly *before* committing and deploying:

### Must Fix Before Commit (Small, Surgical — ~10 Lines Total)
1. **`REG-01` (Medium) — Cache key omits `relative.full_name`:** Add `"name": rel.full_name` to `cache_payload` in [backend/app/routers/relatives.py](../../backend/app/routers/relatives.py) (plus a rename assertion in `test_prep_card_starter_cache_invalidates_on_memory_change`), so renaming a relative cannot serve stale starters containing the old name.
2. **`SEC-R1` (Medium) — Reflected URL `#error_description` spoofing:** In [frontend/src/pages/AuthPage.tsx](../../frontend/src/pages/AuthPage.tsx), replace raw `errDesc?.replace(/\+/g, ' ')` with static allowlisted messages per `error_code` (`otp_expired`, `access_denied`, generic fallback).
3. **`SEC-R2` / `REG-03` (Medium) — `switchMode()` doesn't clear sensitive reset state:** Clear `recoveryToken`, `password`, and `confirmPassword` inside `switchMode()` in [frontend/src/pages/AuthPage.tsx](../../frontend/src/pages/AuthPage.tsx).

### Recommended Cleanup Before Commit (Low)
4. **`SEC-R3` (Low):** Redact `"user_id"` in `research/qa_results.json`.
5. **`DIFF-01` (Medium):** Split uncommitted work into 3 logical commits (`chore(supabase)`, `fix(auth,kinship,perf,mobile)`, `docs(research)`).
6. **`REG-E2E`:** Re-run updated `tests/e2e/test_aangan_e2e.py` after those tiny edits to verify the updated button/link selectors pass end-to-end.

### External / Approved Items Still Gating Public Production GA
- Configure **custom SMTP** (Resend / Postmark) on hosted Supabase (prevents `429` & bounce warnings).
- Complete **physical Android device QA** ([ANDROID_TESTING_CHECKLIST.md](ANDROID_TESTING_CHECKLIST.md)).
- Approve & benchmark **Vercel region change `iad1` → `bom1`** ([PERFORMANCE_BENCHMARK.md](PERFORMANCE_BENCHMARK.md)).
- Add founder-reviewed **Privacy Policy & Terms** links before paid ads or public cohort recruitment.
