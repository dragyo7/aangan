# Aangan — Live Integration Report

**Date:** 2026-12-25
**Baseline Commit:** `ab42a6b` (clean working tree verified prior to Phase 2 changes)
**Rule:** Local, mocked, real external API, and staging/device results are strictly separated. Zero fabricated passes.

---

## 1. Local Automated Tests (Verified ✅)
| Suite | Command | Result |
| :--- | :--- | :--- |
| Backend unit, kinship, security, JWKS, Sarvam mocks | `cd backend && python -m pytest -v` | **24 passed** *(22 baseline + 2 new real EC/RSA JWKS tests)* |
| Frontend typecheck | `cd frontend && npm run typecheck` | **Clean (0 errors)** |
| Frontend unit tests | `cd frontend && npm test` | **4 passed** (`vitest`) |
| Frontend production build | `cd frontend && npm run build` | **Clean (0 warnings, `344.12 kB` initial JS / `7.77 kB` elder chunk)** |
| Playwright E2E (local Chromium) | `python tests/e2e/test_aangan_e2e.py` | **Verified at `ab42a6b` (`0` page errors)** |

---

## 2. Mocked Integration Tests (Verified ✅ — NOT Live External Calls)
- **Sarvam AI contracts (`test_sarvam_adapter.py`):** Verified request URLs, `api-subscription-key` header, `saaras:v4`, `sarvam-105b` v2 strict `json_schema`, `bulbul:v4-flash`, 503 unavailability fallback, and malformed JSON fallback using `httpx.MockTransport`.
- **Supabase asymmetric JWKS (`test_jwks_supabase.py`):** Verified real generated **EC P-256 (`ES256`)** and **RSA-2048 (`RS256`)** keypairs, signature rejection on tampered keys, wrong `aud` rejection, `HS256` rejection against asymmetric verifier, and JWKS cache refresh on key rotation (`kid` miss).

---

## 3. Real External API Verification (Blocked on Missing Credentials ⏸)
Checked environment, `.env*`, and connected MCP accounts:
- **No `.env` file** present (only `.env.example`).
- **`SARVAM_API_KEY`:** **NOT SET** → Live `saaras:v4`, `sarvam-105b`, `bulbul:v4-flash`, and `sarvam-translate:v1` calls are **BLOCKED**.
- **Dedicated Aangan Supabase staging project:** **NOT FOUND**. Only two unrelated existing projects exist in MCP (`Agrichain` INACTIVE, `Healthcare AI Platform` ACTIVE_HEALTHY) and were **NOT modified**. Supabase CLI is not installed locally.
- **Live PostgreSQL (`DATABASE_URL`):** **NOT SET** → Real Postgres migration, RLS policy enforcement, two-user isolation, and `ON DELETE CASCADE` on Postgres are **BLOCKED**.

### Ready-to-run Harness
Once credentials are exported, run:
```bash
python scripts/verify_live_integrations.py --api-url <staging-api-url> --audio <sample-hi.wav>
```
This script measures real HTTP status, latency (ms), and outputs across **English, Hinglish, and Marathi**, tests `bulbul:v4-flash`, `sarvam-translate:v1`, `saaras:v4`, Supabase JWKS signing algorithms, and staging security headers.

---

## 4. Real Android Device Testing (Blocked — No Device Attached ⏸)
- `adb` is installed (`D:\Android Stuudio SDK\Sdk\platform-tools\adb.exe`).
- `adb devices` returned **0 attached devices** (no physical phone or emulator running).
- All real-device checks (sign-in/out, mic permission, ≤30s voice recording, transcription/edit, elder link view, TTS playback, reply, revocation, PWA install, account switching cache isolation) remain **NOT YET EXECUTED**.

---

## 5. Deployed Public Staging Verification (Blocked — No Hosting Target ⏸)
- Hosting CLIs (`vercel`, `netlify`, `flyctl`, `railway`, `render`) are not installed locally, and no target staging URL/project credentials were provided.
- Deployment manifests are ready: [render.yaml](render.yaml), [backend/railway.json](backend/railway.json), [backend/Dockerfile](backend/Dockerfile), [frontend/vercel.json](frontend/vercel.json), and [.github/workflows/ci.yml](.github/workflows/ci.yml).
- **Production Readiness Decision:** **NOT production-ready yet.** Remains **staging-ready locally** until live Supabase RLS, live Sarvam APIs, real Android testing, and deployed HTTPS staging E2E pass.
