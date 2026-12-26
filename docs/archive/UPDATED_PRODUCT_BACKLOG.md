> **Archived document (historical snapshot).** Superseded by [ROADMAP.md](../ROADMAP.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Updated Prioritized Product Backlog

**Date:** 2026-12-25
**Status Key:** `DONE (local)` · `OPEN` · `BLOCKED` · `WONT-DO`

## P0 — Trust, Safety, Correctness & Critical Usability
| Item | Status | Notes |
| :--- | :---: | :--- |
| Local Supabase + Mailpit for all dev/auth testing | **DONE (local)** | Zero outbound emails; migrations verified on Postgres 17. |
| Hosted Supabase custom SMTP (Resend/Postmark) + Turnstile | **BLOCKED** | Requires provider account + DNS records + founder approval before public launch. |
| Password recovery UI (`Forgot password?` + `#type=recovery` + expired link) | **DONE (local)** | Verified end-to-end against Mailpit; awaits approved deploy. |
| Fix heteronormative & false-`exact` kinship labels (`U,B,S`, `B,S`, `U,U,B`, `D,D,D`) | **DONE (local)** | `test_kinship_matrix.py` + `34/34` backend pytest pass. |
| Self-service `auth.users` deletion (beyond PostgreSQL app rows) | **OPEN** | Currently deletes all Aangan rows; full auth-identity removal requires backend admin key or Edge Function. |

## P1 — Significant Customer Value, Retention & Performance
| Item | Status | Notes |
| :--- | :---: | :--- |
| Mobile `390px` horizontal overflow + `/auth` mobile fold | **DONE (local)** | Verified across `320/360/390/412/768/1280px`. |
| Warm, reassuring broken/expired Elder Link screen (EN + HI) | **DONE (local)** | Verified at `360px` (`elder_ended_warm_360.png`). |
| Content-addressed `prep-card` starter cache (safe invalidation) | **DONE (local)** | Verified by regression test + local cache hit benchmark. |
| Duplicate `/api/v1/auth/config` singleton cache | **DONE (local)** | Eliminates double fetch on initial mount. |
| Plain-English consumer copy + `role="tablist"` + `Show password` | **DONE (local)** | Replaces engineering jargon & duplicate `"Sign in"` name. |
| Benchmark & deploy Vercel Python region → `bom1` (Mumbai) | **BLOCKED** | Requires approval; benchmark & rollback plan in [PERFORMANCE_BENCHMARK.md](PERFORMANCE_BENCHMARK.md). |
| Opt-in Email / Web Push reminder digest | **OPEN** | #1 retention lever (Days 31–60). |
| Public `/` landing page with interactive preview + `/privacy` & `/terms` | **OPEN** | Requires legal copy & design sign-off. |
| Physical Android QA on 2 real devices | **BLOCKED** | No device attached; checklist ready in [ANDROID_TESTING_CHECKLIST.md](ANDROID_TESTING_CHECKLIST.md). |
| Cache Elder Bulbul TTS WAV per `(link_id, lang, msg_hash)` | **OPEN** | Cuts TTS cost 70–90% on replays. |

## P2 — Growth, Inclusivity & Data Hygiene
| Item | Status | Notes |
| :--- | :---: | :--- |
| Regional kinship dialect packs (Marathi first, then Tamil/Bengali/Gujarati) | **OPEN** | Huge Indian differentiation + SEO micro-tool. |
| Age-order labels (`Chacha` vs `Tau`, `Devar` vs `Jeth`) using `birth_date` | **OPEN** | Currently dual label; mark `partial` if birth dates missing. |
| Adoptive / step-parent dedicated edge subtypes | **OPEN** | Handled via `relationship_override` today. |
| Shared Co-Caregiver Circle (2–3 siblings) | **OPEN** | Primary paid tier (`Family Plus`) trigger. |
| Duplicate reminder warning + Conversation Note edit/delete UI + JSON export | **OPEN** | Clean UX polish before scaling cohort. |
| Continue with Google (OAuth) | **OPEN** | Reduces signup friction & email bounces. |
| Remove unused duplicate Vercel project (`aangan-ten.vercel.app`) | **OPEN** | Manual Dashboard cleanup. |

## P3 / Explicitly Excluded (`WONT-DO`)
- **P3:** Printed annual keepsake memory book; B2B2C senior-living community pilots; custom 404 page; Supabase `refresh_token` rotation; Redis/edge rate limiting.
- **WONT-DO:** Rust rewrite (not the bottleneck); in-app calling/chat; public social feeds/guilt streaks; AI personas pretending to be family / voice cloning; genealogy/DNA database.
