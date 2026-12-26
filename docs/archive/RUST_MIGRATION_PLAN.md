> **Archived document (historical snapshot).** Superseded by [ARCHITECTURE.md](../ARCHITECTURE.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Rust Migration Plan (`Axum + Tokio + SQLx`)

**Status:** Planning document only — **do NOT introduce a second backend.**
FastAPI (`backend/`) remains the sole production backend until a deliberate, single-cutover replacement is approved.

## 1. Verified Current Rust Toolchain (2026-12-25)
- `rustc 1.100.1 (20ddd0171 2026-11-25)` installed (`stable-x86_64-pc-windows-msvc`).
- `cargo 1.100.1 (3acc79c0c 2026-11-05)` installed.
- Directories exist under `C:\Program Files\Microsoft Visual Studio\2022` and `C:\Program Files (x86)\Microsoft Visual Studio\Shared`, **but `vswhere.exe`, `cl.exe`, `link.exe`, and MinGW `gcc.exe` are missing.**
- Result: Cargo cannot compile and link native MSVC binaries on this Windows host without installing Visual Studio Build Tools.

## 2. Windows Linker Setup Required
To enable local Rust builds on Windows:
1. Install **Visual Studio 2022 Build Tools** (or modify existing VS 2022 install):
   - Select workload: **"Desktop development with C++"**
   - Required components:
     - MSVC v143 – VS 2022 C++ x64/x86 build tools
     - Windows 10 or Windows 11 SDK
2. Re-open shell and verify:
   ```powershell
   where.exe link.exe
   cargo new --bin rust_probe && cargo run --manifest-path rust_probe/Cargo.toml
   ```
3. Alternative (Linux CI / Docker): Rust compiles smoothly inside `rust:1.83-slim` containers or GitHub Actions `ubuntu-latest` without Windows SDK requirements.

## 3. Minimal Proof-of-Build Target
Before migrating any feature, prove a single minimal crate builds and connects to Postgres:
- Dependencies: `axum = "0.8"`, `tokio = { version = "1", features = ["full"] }`, `serde = { version = "1", features = ["derive"] }`, `sqlx = { version = "0.8", features = ["runtime-tokio", "postgres", "uuid", "chrono"] }`, `reqwest = { version = "0.12", features = ["json", "multipart"] }`, `jsonwebtoken = "9"`, `sha2 = "0.10"`.
- Endpoints: `GET /health` + `GET /api/v1/relatives` (with JWT verification & `owner_id` scoping).

## 4. Recommended First Crate: `aangan-kinship`
The highest-leverage, lowest-risk piece to port first is `backend/app/kinship/` (`engine.py` + `terminology.py` = ~550 lines, zero I/O, zero async, zero DB):
- Pure deterministic graph BFS with `petgraph` or `std::collections::VecDeque`.
- Port all 33+ Indian/English kinship tests + half-sibling, conflict, cycle, and override tests directly into `#[cfg(test)]`.
- Can optionally compile to WASM later for instant client-side Rishta previews.

## 5. FastAPI → Axum Contract Mapping
| FastAPI Module | Rust Target Module | Notes |
| :--- | :--- | :--- |
| `app/config.py` | `src/config.rs` | `dotenvy` + typed config struct with `APP_ENV=production` guard |
| `app/auth.py` | `src/auth.rs` | `jsonwebtoken` (strict `HS256`, `iss`, `aud`, `exp`, `nbf`) + `revoked_tokens` table |
| `app/kinship/` | `crates/aangan-kinship/` | Pure deterministic library crate |
| `app/ai/sarvam.py` | `src/ai/sarvam.rs` | `reqwest` with timeout, retry, `serde` strict schemas |
| `app/routers/*.py` | `src/routes/*.rs` | Keep identical `/api/v1/*` paths & JSON payloads so frontend requires zero changes |
| `app/security.py` | `tower_governor` / Redis | Production-grade rate limiting |

## 6. Effort & Risk Estimate
- **Total single-cutover migration effort:** ~3–5 focused engineering days (assuming MSVC Build Tools or Docker Linux build environment).
  - Day 1: Build environment, SQLx Postgres setup, Auth/JWT middleware, `/health`.
  - Day 2: `aangan-kinship` crate + relatives + relationships + tree routes.
  - Day 3: Reminders, notes, memories, timeline, dashboard.
  - Day 4: Sarvam AI adapters (`reqwest`), voice upload validation, elder links + rate limiting.
  - Day 5: Parity verification via existing Playwright E2E suite, then **remove `backend/` FastAPI in the same PR**.
- **Recommendation:** Keep **FastAPI** for the hackathon submission. It is already tested, clean, modular, and fast enough for thousands of family spaces. Revisit the Rust migration post-hackathon **only** if throughput, single-binary deployment, or memory footprint becomes a real requirement.
