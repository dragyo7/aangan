# Security Policy

## Reporting a Vulnerability

If you discover a security or privacy vulnerability in Aangan, **please do not open a public GitHub issue or post exploit details publicly**.

### Preferred Channel: GitHub Private Vulnerability Reporting

Aangan is configured to direct security reports through **GitHub Private Vulnerability Reporting (Security Advisories)** rather than a public issue tracker or hardcoded email address:

- **URL (active once enabled on the public repository):**
  `https://github.com/dragyo7/aangan/security/advisories/new`
- **Current status (checked 2026-12-26):** `GET /repos/dragyo7/aangan/private-vulnerability-reporting` returned `404 Not Found` because the repository is currently **`PRIVATE`** (GitHub enables Private Vulnerability Reporting on public repositories by default; private repositories require GitHub Advanced Security).
- **Founder action on going public:** Immediately after switching `dragyo7/aangan` from `PRIVATE` to `PUBLIC`, enable **Settings → Security → Code security → Private vulnerability reporting** (or call `PUT /repos/dragyo7/aangan/private-vulnerability-reporting`).

### What to Include in a Report

- Affected endpoint, file, or flow
- Minimal reproduction steps using **synthetic data only**
- Potential impact and suggested fix (if known)

### What Not to Include

- Real family names, phone numbers, emails, or personal notes
- Live session tokens, elder-link tokens, API keys, or unauthorized testing against other users' accounts

## Supported Scope

| Surface | Status |
| :--- | :--- |
| `main` branch (`https://github.com/dragyo7/aangan`) | Active |
| Live deployment (`https://dragyo7-aangan.vercel.app`) | Active (backed by Supabase `aangan-staging`) |
| Historical archived docs (`docs/archive/`) | Read-only snapshots |

## Security Architecture & Known Risks

See [docs/SECURITY_AND_PRIVACY.md](docs/SECURITY_AND_PRIVACY.md) for verified controls:
- Server-verified auth (`ES256`/`RS256` JWKS in production; `AUTH_MODE=local` blocked when `APP_ENV=production`)
- Row Level Security on 10/10 `public.*` tables + 11 composite same-owner foreign keys (`20261225000003_same_owner_fks.sql`)
- Scoped expiring/revocable elder links (`SHA-256` token hashes, token redaction in logs)
- Consent-gated <=30s voice notes (not stored in object storage) and pre-send credential redaction
- Known open risks: `auth_leaked_password_protection` warning in Supabase Advisor, in-memory rate limiting, and anonymous sign-ins intentionally kept **disabled** (`false`)
