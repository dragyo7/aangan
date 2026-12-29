# Public Release & Exposure Gate Checklist

**Evaluated:** 2026-12-26 (final Gitleaks v8.30.1 pass)
**Commit Evaluated:** `3e4ee937b5733ab48f926d11608e44c6b3bebb05` (`main`, matches `origin/main`)
**Repository:** `https://github.com/dragyo7/aangan`
**Current Visibility:** `PRIVATE` *(verified via `gh repo view dragyo7/aangan` — unchanged)*

---

## 1. Full-History Secret & Exposure Scan (VERIFIED)

- **Dedicated scanner:** Official **Gitleaks v8.30.1** (downloaded locally to temporary scratch dir; **zero external upload**, run with `--redact`).
- **Additional local checks:** Custom Python regex/PII/archive scanner + visual privacy inspection of all 22 publishable/tracked screenshots (text-only subagent QA).
- **Exact Git scope:**
  - Branches: `main` only (no feature branches)
  - Tags: **0** tags
  - Commits: **20** commits (~1.23 MB scanned in `518ms`)
  - Historical `.env*` revisions: **4** (`.env.example` ×2, `.env.local.example` ×1, `.env.staging.example` ×1)
  - Historical non-text blobs: **25** blobs — **all** are synthetic Playwright PNGs under `tests/e2e/screenshots/` (zero `.db`, `.sqlite`, `.pem`, `.key`, audio, or video files)

| Target / Check | Tool | Findings | Assessment |
| :--- | :--- | :---: | :--- |
| Full Git history (`--log-opts="--all"`) | Gitleaks v8.30.1 | `2` | Both are `.env.staging.example` L10 & L32 (`generic-api-key`) — verified to be Supabase's public client-side publishable key (`sb_publishable_...`, `contains_sb_secret=False`, len=46). **Not a secret.** |
| `README.md`, `CONTRIBUTING.md`, `SECURITY.md`, `PUBLIC_RELEASE_CHECKLIST.md`, `AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md` | Gitleaks v8.30.1 | `0` | **CLEAN** |
| `docs/` (including all 60 archived docs & 9 PNGs) | Gitleaks v8.30.1 | `0` | **CLEAN** |
| `.github/` (CI + PR/issue templates) | Gitleaks v8.30.1 | `0` | **CLEAN** |
| Tracked binaries (`tests/e2e/screenshots/`, 13 PNGs) | Visual privacy QA | `0` PII/secret leaks | **CLEAN** (synthetic demo/E2E data only; `08_dashboard_mobile.png` is a harmless skeleton loading screen) |
| New assets (`docs/assets/`, 9 PNGs) | Visual privacy QA | `0` PII/secret leaks | **9/9 PASS** (synthetic `[DEMO]` Sharma family data only) |
| Untracked `research/` screenshots (18 PNGs) | Excluded | Not scanned for publication | **HOLD — do NOT stage or commit** |
| Historical `.env*` files (4 revisions) | Python inspection | `0` real secrets | Only placeholders + public `sb_publishable_` key |
| Archived docs (`docs/archive/`, 60 `.md` files) | Python PII/ID scan | Low-risk metadata only | `0` phones, `0` IPs, `0` local `C:\Users\...` paths; `1` deleted synthetic test email (`VERIFIED_RELEASE_REPORT.md`); `20` non-secret Vercel IDs (`dpl_`/`prj_`) across 11 docs |
| Personal handle check (`abhyudaya` / `abhi.k`) | Python scan | `2` hits | Illustrative email-prefix string `abhi.k` in `backend/tests/test_postgres.py` and `docs/archive/AANGAN_INDEPENDENT_REVIEW.md` (not a real email/secret) |
| Relative link check (`README`, `docs/`, `docs/archive/`) | Python validator | `0` broken links | All 22 moved links inside `docs/archive/*.md` fixed (`0` remaining missing targets) |

---

## 2. Remaining Exposure Risks (Transparently Disclosed)

1. **Public Supabase project ref & publishable key:** `iztmnebiychpsbxcqvvp` and `sb_publishable_...` appear in `.env.staging.example` (intentional for Supabase client bundles, protected by RLS + server-side auth, **not** a secret). If you prefer zero project ref visibility before creating a separate prod project, keep in mind it already ships in `/api/v1/auth/config`.
2. **Non-secret operational metadata in `docs/archive/`:** 11 archived docs contain Vercel deployment/project IDs (`dpl_...`, `prj_...`) and 1 archived doc (`VERIFIED_RELEASE_REPORT.md`) mentions a deleted disposable test email (`aangan.release.1798206940@gmail.com`). These are not credentials, but founders who prefer minimal historical metadata can choose whether to keep `docs/archive/` public.
3. **Illustrative string `abhi.k`:** Appears in `backend/tests/test_postgres.py` and `docs/archive/AANGAN_INDEPENDENT_REVIEW.md` (no domain or password attached).
4. **Open Supabase Advisor warning:** `auth_leaked_password_protection` is disabled on `iztmnebiychpsbxcqvvp` (no repo secret involved; enable in Supabase Auth Dashboard).
5. **Public OpenAPI docs:** `/docs` and `/openapi.json` remain routed publicly on `dragyo7-aangan.vercel.app`.
6. **Untracked `research/` screenshots (18 PNGs):** Must stay excluded from git staging unless manually reviewed.

---

## 3. Proposed License (NOT Added Yet — Awaiting Founder Approval)

No `LICENSE` file has been created in the repository root.

- **Recommended:** **MIT License** — simple, widely trusted by hackathon judges, permissive for inspection/reuse/learning, clear liability disclaimer.
- **Alternatives:** Apache-2.0 (adds explicit patent grant/notice terms) or Source-Available (if you want judges to inspect the code without granting commercial reuse rights).
- **Proposed MIT text (pending founder confirmation of copyright holder name):**

  ```text
  MIT License

  Copyright (c) 2026 <Founder / Copyright Holder Name>

  Permission is hereby granted, free of charge, to any person obtaining a copy
  of this software and associated documentation files (the "Software"), to deal
  in the Software without restriction, including without limitation the rights
  to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
  copies of the Software, and to permit persons to whom the Software is
  furnished to do so, subject to the following conditions:

  The above copyright notice and this permission notice shall be included in all
  copies or substantial portions of the Software.

  THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
  IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
  FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
  AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
  LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
  OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
  SOFTWARE.
  ```

---

## 4. `SECURITY.md` & GitHub Private Vulnerability Reporting Status

- [`SECURITY.md`](SECURITY.md) is configured for **GitHub Private Vulnerability Reporting** (`https://github.com/dragyo7/aangan/security/advisories/new`) with **no invented email address**.
- Live check `GET /repos/dragyo7/aangan/private-vulnerability-reporting` returned **`404 Not Found`** because `dragyo7/aangan` is currently `PRIVATE` (GitHub PVR is for public repos, or private repos with GitHub Advanced Security).
- **Action immediately after going public:** Enable **Settings → Security → Code security → Private vulnerability reporting** (or `PUT /repos/dragyo7/aangan/private-vulnerability-reporting`).

---

## 5. Exact Gate Status

| Gate Item | Status | Notes |
| :--- | :---: | :--- |
| Full-history Gitleaks v8.30.1 scan | **PASS** | 20 commits, 0 real secrets (2 `sb_publishable_` hits) |
| Publishable files & docs Gitleaks scan | **PASS** | 0 findings |
| Tracked & new screenshot PII review | **PASS** | 13/13 tracked CLEAN + 9/9 new PASS |
| Relative links & Mermaid validation | **PASS** | 0 broken links across README, `docs/`, and `docs/archive/` |
| Supabase anonymous auth | **DISABLED (kept `false`)** | Unchanged per founder direction |
| Hosted Supabase / RLS / Vercel / DNS / Billing | **UNCHANGED** | Read-only checks only |
| `LICENSE` file | **NOT ADDED** | MIT proposal awaiting founder approval |
| Push to `origin/main` | **NOT DONE** | Awaiting founder approval |
| GitHub visibility (`PRIVATE` → `PUBLIC`) | **NOT DONE** | Awaiting founder approval |

---

## 6. Exact Commit Plan (Pending Founder Approval — Do NOT Execute Yet)

1. **`docs: archive historical root reports and preserve links`**
   - 54 tracked root `.md` files moved via `git mv` into `docs/archive/` (with superseded banners and 22 fixed relative links)
   - `docs/archive/README.md`
   - *(Decision needed before commit: include or leave out the 6 previously untracked `.md` files now sitting in `docs/archive/`)*
2. **`docs: add canonical documentation and real product visuals`**
   - `README.md`
   - `docs/PRODUCT_OVERVIEW.md`, `docs/ARCHITECTURE.md`, `docs/LOCAL_DEVELOPMENT.md`, `docs/SECURITY_AND_PRIVACY.md`, `docs/AI_AND_SARVAM.md`, `docs/DEMO_AND_JUDGING.md`, `docs/DEMO_VIDEO_SCRIPT.md`, `docs/ROADMAP.md`, `docs/RELEASE_AND_OPERATIONS.md`, `docs/CONTRIBUTING.md`
   - `docs/assets/*.png` (9 synthetic-data screenshots + `social-preview.png`)
3. **`chore: add security, contributing, templates, and release audit docs`**
   - `CONTRIBUTING.md`, `SECURITY.md`, `PUBLIC_RELEASE_CHECKLIST.md`, `AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md`
   - `.github/PULL_REQUEST_TEMPLATE.md`, `.github/ISSUE_TEMPLATE/bug_report.md`, `.github/ISSUE_TEMPLATE/feature_request.md`
4. **`chore: add MIT LICENSE`** *(only after founder approves MIT & confirms copyright holder)*
5. **Explicitly excluded from all commits:** `research/screenshots/` (13 PNGs) and `research/sprint_screenshots/` (5 PNGs).

---

## 7. Click-by-Click Publishing Steps (Only After Founder Approval)

1. Confirm copyright holder name (if approving MIT) and whether to include the 6 previously untracked `.md` reports in `docs/archive/`.
2. Approve executing the local commits above and pushing to `origin/main`.
3. Open **GitHub → `dragyo7/aangan` → Settings → General → Danger Zone → Change repository visibility → Make public**.
4. Immediately open **Settings → Security → Code security → Enable Private vulnerability reporting**.
5. Set repo topics (e.g., `family`, `fastapi`, `react`, `supabase`, `sarvam-ai`, `privacy-first`, `india`, `multilingual`) and upload `docs/assets/social-preview.png` under **Settings → General → Social preview**.
6. Verify in a **logged-out / incognito browser** that `https://github.com/dragyo7/aangan` renders README, images, and Mermaid diagrams, and `git clone https://github.com/dragyo7/aangan.git` succeeds.
