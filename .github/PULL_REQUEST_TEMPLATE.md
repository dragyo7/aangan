## Summary

<!-- Describe what changed and why. Use synthetic data only. -->

## Type of Change

- [ ] Bug fix
- [ ] New feature
- [ ] Documentation / visual assets
- [ ] Security / database migration
- [ ] Refactor / chore

## Invariants Checklist

- [ ] No secrets, `.env` values, JWTs, or real family data committed or pasted here
- [ ] FastAPI remains the sole backend; `backend/app/kinship/` remains deterministic and zero-LLM
- [ ] AI memory proposals link to `source_note_id` and require explicit user approval
- [ ] Server-side auth derives `owner_id` (never trusts client-supplied `owner_id`)
- [ ] RLS remains enabled on all `public.*` tables (if migration touched)

## Verification

- [ ] `cd backend && pytest -v`
- [ ] `cd frontend && npm run typecheck && npm test && npm run build`
- [ ] Postgres / E2E checks (if DB, auth, or flows changed)
