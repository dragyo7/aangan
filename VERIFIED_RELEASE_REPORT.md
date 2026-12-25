# Aangan — Verified Release Report

**Date:** 2026-12-25
**Status:** **Live Sarvam + Live Supabase Staging Verified** *(NOT yet deployed to public HTTPS staging; Android physical device testing still pending).*

---

## 1. Live External API Verification (REAL Calls — Zero Mocks ✅)

### A. Sarvam AI (`scripts/verify_live_integrations.py` with `.env`)
| Integration | Model / Endpoint | Languages Tested | Latency | Result |
| :--- | :--- | :--- | :---: | :---: |
| Memory Extraction | `sarvam-105b` (`POST /v2/chat/completions`, `json_object`) | English, Hindi, Hinglish, Marathi | `413ms – 555ms` | **PASS** *(4/4 languages; Marathi negation preserved!)* |
| Conversation Starters | `sarvam-105b` (`POST /v2/chat/completions`, `json_object`) | English / verified facts | `724ms` | **PASS** *(2 grounded starters)* |
| Text-to-Speech (TTS) | `bulbul:v4-flash` (`POST /text-to-speech`, `kavya_hi_conversational`) | `hi-IN`, `mr-IN`, `en-IN` | `705ms – 847ms` | **PASS** *(live WAV audio generated)* |
| Translation | `sarvam-translate:v1` (`POST /translate`) | `mr-IN→en-IN`, `hi-IN→en-IN`, `en-IN→hi-IN` | `843ms – 937ms` | **PASS** |
| Speech-to-Text (STT) | `saaras:v4` (`POST /speech-to-text`, roundtrip on Bulbul WAV) | `hi-IN` | `598ms` | **PASS** *(exact transcript match)* |
| Prompt Injection + OTP | `sarvam-105b` live adversarial probe | Hinglish / English | `136ms` | **PASS** *(OTP `482910` & injection stripped)* |

**Real live bugs caught & fixed during this integration run:**
1. **`json_schema` stall / validation failure:** `sarvam-105b` stalled up to `26.6s` and threw `ValidationError` on Hindi/Hinglish/Marathi under strict `response_format: json_schema`. Switching to `response_format: json_object` + `max_tokens: 500` + per-item Pydantic validation cut latency **~50–89×** (`413–555ms`) and passed all 4 languages!
2. **Whitespace-padded JSON key quirk:** Observed live on Hinglish (`"      content": "..."`). Added `_strip_keys_recursive()` + markdown fence stripping + placeholder `"..."` filtering with regression test `test_sarvam_llm_handles_whitespace_json_keys_and_placeholder_items`.
3. **`basis` length mismatch on Starters:** `_SarvamStarterItem.basis` `max_length=160` rejected valid ~175-char explanations from `sarvam-105b`; widened input cap to `500` and truncate safely to `160` after validation.
4. **Live verification script `.env` loading:** Updated `scripts/verify_live_integrations.py` to load credentials via `app.config.get_settings()`.

### B. Supabase Staging (`aangan-staging`, `iztmnebiychpsbxcqvvp`, `ap-south-1`)
- Live JWKS endpoint verified: **`[PASS] Supabase JWKS: 677ms, 1 key(s), algorithms=['ES256']`**.
- Migrations applied (`initial_schema` + `add_fk_indexes`).
- 10/10 tables `rowsecurity = true`, 0 `anon` grants, 0 security advisors, 0 unindexed FK warnings.
- Two-user PostgreSQL RLS isolation + `anon` deny + `ON DELETE CASCADE` (0 orphans) passed live.

---

## 2. Security, Dependency & Bundle Audit
- **`.env` safety:** Verified `.gitignore:23:.env` ignores `.env`; restored clean `.env.example`.
- **Frontend built bundle leak check:** `actual_key_in_dist: []`, `sk_|service_role`: `False`.
- **`npm audit --omit=dev`:** **`found 0 vulnerabilities`**.
- **Backend `pytest -v`:** **`25 passed, 1 warning in 4.55s`** *(Starlette `httpx2` deprecation warning only)*.
- **Frontend `tsc --noEmit && vitest && vite build`:** Clean, **`4 passed`**, **`0` warnings** (`ElderViewPage` `7.77 kB` / `2.81 kB` gzip; `FamilyTreePage` lazy chunk `199.93 kB`).
- **Live Full-Stack Playwright E2E (with `SARVAM_API_KEY` active):** **`E2E PASSED: All critical user journeys verified with zero page errors!`** (17s) — confirmed live `AI Proposal · sarvam-105b` rendered in [05_profile_prep_card.png](tests/e2e/screenshots/05_profile_prep_card.png).

---

## 3. Exact Dashboard Deployment Steps (Render + Vercel)
Hosting CLIs (`vercel`, `render`, `railway`, `flyctl`) are not installed/authenticated locally. Follow these steps:

### Backend on Render (using [render.yaml](render.yaml))
1. Push `main` to GitHub (`gh repo create` or your existing remote).
2. In Render Dashboard → **New → Blueprint**, select this repo (`render.yaml` builds `backend/Dockerfile` with health check `/health`).
3. Set these **secret** env vars in Render (never commit):
   - `DATABASE_URL` → Supabase Dashboard (`iztmnebiychpsbxcqvvp`) → **Project Settings → Database → Connection string** (`postgresql+psycopg://...`)
   - `SUPABASE_URL` → `https://iztmnebiychpsbxcqvvp.supabase.co`
   - `SUPABASE_ANON_KEY` → `sb_publishable_RYFbBqM-pQiHMaeo8_QkRA_PhC3bxQL`
   - `SARVAM_API_KEY` → *(your key from `.env`)*
   - `CORS_ORIGINS` → `https://<your-vercel-domain>.vercel.app`
   - `PUBLIC_APP_URL` → `https://<your-vercel-domain>.vercel.app`

### Frontend on Vercel (using [frontend/vercel.json](frontend/vercel.json))
1. Vercel Dashboard → **Add New → Project** → import repo → **Root Directory:** `frontend`.
2. Set env vars:
   - `VITE_API_BASE_URL` → `https://<your-render-service>.onrender.com`
   - `VITE_SUPABASE_URL` → `https://iztmnebiychpsbxcqvvp.supabase.co`
   - `VITE_SUPABASE_PUBLISHABLE_KEY` → `sb_publishable_RYFbBqM-pQiHMaeo8_QkRA_PhC3bxQL`
3. Deploy, then verify:
   ```bash
   python scripts/verify_live_integrations.py --api-url https://<your-render-service>.onrender.com
   AANGAN_WEB_URL="https://<your-vercel-domain>.vercel.app" python tests/e2e/test_aangan_e2e.py
   ```

---

## 4. Two-Minute Hackathon Demo Sequence
1. **0:00–0:15:** Sign up → click **Load `[DEMO]` sample family** (10 clearly labeled relatives across 3 generations).
2. **0:15–0:40:** Open **Tree** → highlight deterministic paternal/maternal Indian Rishta labels (`Dadi ji`, `Nana ji`, `Chacha / Tau ji`, `Mama ji`, `Chacheri Behen`) + **Rishta Explorer**.
3. **0:40–1:05:** Open **Home** (calm due reminders, no guilt streaks) → click **Prepare** on **Kamla Sharma (Dadi ji)** → show verified **Approved Memories** separated from **Conversation Starters**.
4. **1:05–1:35:** Enter a post-call Hinglish/Marathi/English note (or consent to ≤30s voice note via **Saaras v4**) → watch live **`AI Proposal · sarvam-105b`** appear in ~500ms → edit/approve → expand **Inspect source note** in timeline.
5. **1:35–2:00:** Click **Elder link** → open mobile view → tap **Listen to this message** (**Bulbul v4 Flash** live Hindi audio!) → tap **Please call me** → return to **Settings** and revoke link → reload to prove instant lockout.

---

## 5. Remaining Blockers Before Public Production
- Deploy backend + frontend to public HTTPS staging (no hosting CLIs authenticated locally) and re-run Playwright E2E against that URL.
- Connect a physical Android device (`adb devices` = 0) and complete the mobile checklist in [FINAL_RELEASE_CHECKLIST.md](FINAL_RELEASE_CHECKLIST.md).
- Keep `DATABASE_URL` password & `SARVAM_API_KEY` solely in hosting secret managers (never in Git).
