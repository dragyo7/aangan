# Contributing to Aangan

Thank you for checking out Aangan!

## Engineering Invariants

Before opening a pull request, keep these core invariants intact:

1. **Single backend:** FastAPI (`backend/`). Do not introduce a second backend service.
2. **Deterministic kinship:** `backend/app/kinship/` must stay pure and zero-LLM.
3. **Human approval for AI memories:** Every memory proposal must reference a `source_note_id` and start with `status="pending"`.
4. **Strict tenant isolation:** Never trust client-supplied `owner_id`; always derive user identity from validated server-side tokens. Keep RLS enabled on all tables and never expose `service_role` or `SARVAM_API_KEY` to the frontend.
5. **No real family data or secrets:** Use synthetic data only in tests, fixtures, screenshots, and PR descriptions.

## Branching & Commit Style

- Create a focused branch off `main` (e.g., `feat/...`, `fix/...`, `docs/...`).
- Keep commits small and descriptive using conventional prefixes (`feat:`, `fix:`, `docs:`, `chore:`, `test:`).
- Do not rewrite shared history on `main`.

## Required Verification Before PR

Run the relevant checks locally (and ensure all 3 GitHub Actions CI jobs pass):

```bash
# Backend unit & kinship tests
cd backend && pytest -v

# Frontend typecheck, unit tests & production build
cd frontend && npm run typecheck && npm test && npm run build
```

For database, auth, or migration changes, also run `backend/tests/test_postgres.py` and `tests/e2e/test_production_mode.py` against a disposable local PostgreSQL 17 database.

## Reporting Issues

- For bugs and feature ideas, open a GitHub issue with reproduction steps (use synthetic data only).
- For security vulnerabilities, do **not** open a public issue—see [SECURITY.md](../SECURITY.md).
