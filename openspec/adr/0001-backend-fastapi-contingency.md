# ADR 0001: Use FastAPI as the Single Backend Modular Monolith

- **Status:** Accepted
- **Date:** 2026-12-25

## Context
The preferred backend stack is Rust (Axum, Tokio, Serde, SQLx). On inspecting this Windows development environment:
- `rustc 1.100.1` and `cargo 1.100.1` are installed targeting `x86_64-pc-windows-msvc`.
- Neither MSVC Build Tools (`cl.exe`, `link.exe`, `vswhere.exe`) nor MinGW `gcc.exe` is installed.
- Without a C/Windows linker, Cargo cannot compile and link even a minimal Axum binary without installing multi-GB build tools.
- Meanwhile, Python `3.12.10` with `fastapi 0.138.2`, `uvicorn 0.49.0`, `pydantic 2.13.4`, `SQLAlchemy 2.0.51`, `httpx 0.28.1`, `pytest 8.3.4`, and `supabase 2.31.0` are already installed.

## Decision
Use **FastAPI (Python 3.12)** as the sole backend modular monolith for the hackathon MVP. Do NOT maintain a competing Rust backend.

## Consequences
- Fast iteration to a verified vertical slice and complete end-to-end MVP within the session.
- Automatic OpenAPI 3.1 documentation at `/openapi.json` and `/docs`.
- Strict Pydantic v2 schemas and SQLAlchemy 2.0 normalized relational models matching the canonical Supabase PostgreSQL migration (`supabase/migrations/20261225000001_initial_schema.sql`).
- The kinship/Rishta engine remains cleanly isolated in `backend/app/kinship/` so it can be ported to Rust cleanly if desired later.
