> **Archived document (historical snapshot).** Superseded by [AI_AND_SARVAM.md](../AI_AND_SARVAM.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Live Integration Report

**Date:** 2026-12-25
**Baseline Commits Preserved:** `ab42a6b`, `f96c949`
**Dedicated Supabase Staging Project:** **`aangan-staging`** (`iztmnebiychpsbxcqvvp`, region `ap-south-1`, status `ACTIVE_HEALTHY`)
**Unrelated Projects Touched:** **None** (`Agrichain` and `Healthcare AI Platform` left untouched).

---

## 1. Live Supabase Staging Results (VERIFIED ✅)
| Check | Actual Live Output |
| :--- | :--- |
| Project created & healthy | `iztmnebiychpsbxcqvvp` (`https://iztmnebiychpsbxcqvvp.supabase.co`, `ap-south-1`, `ACTIVE_HEALTHY`) |
| Migrations applied | `initial_schema` (`20261225000001_initial_schema.sql`) + `add_fk_indexes` (`20261225000002_add_fk_indexes.sql`) → both `{"success": true}` |
| RLS enabled on all tables | All **10 tables** in `public` report `rowsecurity: true` |
| `anon` grants on private tables | **`[]` (0 rows)** — completely denied by default |
| Live JWKS endpoint | `python scripts/verify_live_integrations.py` → **`[PASS] Supabase JWKS: 1017ms, 1 key(s), algorithms=['ES256']`** |
| Two-user live PostgreSQL RLS isolation | Executed disposable transaction as `User A` & `User B` (`role = authenticated`): User B saw **0** rows across `relatives`, `conversation_notes`, `memories`, `elder_links`; updated **0** rows; deleted **0** rows; INSERT spoofing `owner_id = user_a` raised `insufficient_privilege`; `anon` SELECT raised `insufficient_privilege` |
| Real PostgreSQL `ON DELETE CASCADE` | Deleting `Dadi A` left **0 orphan rows** across all 8 child tables; synthetic test users cleaned up |
| Security advisors (`get_advisors`) | **`{"lints": []}` — 0 warnings** |
| Performance advisors (`get_advisors`) | Fixed all **6 `unindexed_foreign_keys`** via `add_fk_indexes`; **0 FK warnings remain** (only expected `INFO unused_index` on fresh empty DB) |

---

## 2. Local Automated Tests (VERIFIED ✅)
| Suite | Command | Result |
| :--- | :--- | :--- |
| Backend unit, kinship, security, JWKS, Sarvam mocks | `cd backend && python -m pytest -v` | **24 passed** |
| Frontend typecheck | `cd frontend && npm run typecheck` | **Clean (0 errors)** |
| Frontend unit tests | `cd frontend && npm test` | **4 passed** (`vitest`) |
| Frontend production build | `cd frontend && npm run build` | **Clean (0 warnings, `ErrorBoundary` + `VoiceRecorder` discard button included)** |
| Playwright E2E (local Chromium) | `python tests/e2e/test_aangan_e2e.py` | **Verified at `ab42a6b` (`0` page errors)** |

---

## 3. Mocked Integration Tests (NOT Live External Calls)
- **Sarvam AI contracts (`test_sarvam_adapter.py`):** Verified URLs, `api-subscription-key`, `saaras:v4`, `sarvam-105b` v2 strict `json_schema`, `bulbul:v4-flash`, 503 unavailability, and malformed JSON fallback via `httpx.MockTransport`.
- **Supabase JWKS verification (`test_jwks_supabase.py`):** Real generated EC P-256 (`ES256`) and RSA-2048 (`RS256`) keypairs, wrong key/aud rejection, `HS256` rejection, and `kid` rotation refresh.

---

## 4. Remaining External Blockers (BLOCKED ⏸)
1. **`SARVAM_API_KEY` (only essential AI dependency):** Not present in environment. Live `saaras:v4`, `sarvam-105b`, `bulbul:v4-flash`, and `sarvam-translate:v1` calls are **not yet live-verified**. All backend endpoints & adapters are env-configured and fall back cleanly until the key is supplied.
2. **Backend/Frontend hosting target:** `render.yaml`, `backend/railway.json`, `frontend/vercel.json`, and `.env.staging.example` are ready; no hosting CLI (`vercel`, `render`, `railway`, `flyctl`) is installed/authenticated locally, and `DATABASE_URL` password lives only in the Supabase dashboard.
3. **Real Android device:** `adb` is installed, **`adb devices` = 0 attached**. Physical microphone, elder mobile playback, and PWA install checks await a connected device.
4. **Ponytail plugin:** Not present among installed skills/plugins/MCP servers in this session; reused installed `supabase_mcp`, `superpowers`, `modern-web-guidance`, `ui-ux-pro-max`, and `playwright`.

**Honest Release Status:** **Supabase-verified & Sarvam-API-key-ready staging MVP.** NOT cleared for public production until `SARVAM_API_KEY`, deployed HTTPS staging E2E, and real Android testing pass.
