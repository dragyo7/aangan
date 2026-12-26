# Aangan — Local Dummy QA Database Record

> **No secrets or passwords are stored in this file.** Local QA passwords, active/revoked elder-link tokens, and full JSON records live strictly under gitignored `backend/data/`.

## Purpose

A reproducible local SQLite QA database (`backend/data/aangan_qa.db`) seeded with synthetic multi-family data for end-to-end functional, isolation, privacy, and Android Studio emulator testing — without touching hosted Supabase or production data.

## Reproducing the Database

```bash
python scripts/seed_qa_database.py
```

Outputs (all gitignored under `backend/data/`):

- `backend/data/aangan_qa.db` — persistent SQLite database (`AUTH_MODE=local`, offline AI fallback)
- `backend/data/QA_ACCOUNTS_AND_DATA_RECORD.json` — full structured record of seeded accounts, entities, and functional checks
- `backend/data/QA_ACCOUNTS_AND_DATA_RECORD.md` — human-readable local record with QA login credentials and direct elder-link URLs

## Seeded Synthetic Accounts

| Family Space | Email | Language | Relatives | Persona / Coverage |
| :--- | :--- | :---: | :---: | :--- |
| `Sharma Aangan (QA)` | `aarav.sharma.qa@example.com` | `hi-IN` | 11 (incl. 10 `[DEMO]`) | Busy adult child away from parents (EN/HI household, active Hindi elder link + revoked EN elder link) |
| `Deshmukh Parivar (QA)` | `meera.deshmukh.qa@example.com` | `mr-IN` | 4 | Marathi household organiser (exact derived kinship `Paternal Grandmother` / `Dadi ji`, Marathi reminder & negation note, active Marathi elder link) |
| `Nair Courtyard (QA)` | `rohan.nair.qa@example.com` | `en-IN` | 2 | Privacy-conscious user & cross-family isolation test account (OTP filter vs postal PIN preservation, JSON data export) |

## Verified Table Row Counts (`backend/data/aangan_qa.db`)

Measured after running `scripts/seed_qa_database.py` plus one live Android Studio `Pixel_8` tap reply (`doing_well`) on the active Hindi elder link:

| Table | Rows |
| :--- | ---: |
| `local_users` | 3 |
| `family_spaces` | 3 |
| `relatives` | 17 |
| `relationships` | 20 |
| `important_dates` | 11 |
| `reminders` | 4 |
| `conversation_notes` | 4 |
| `memories` | 9 |
| `timeline_events` | 15 |
| `elder_links` | 3 |
| `elder_responses` | 3 *(2 seeded + 1 live Android tap)* |
| `revoked_tokens` | 0 |

## Safety Notes

- Re-running `scripts/seed_qa_database.py` rebuilds `backend/data/aangan_qa.db` cleanly from scratch.
- Do **not** run this script against hosted Supabase or production URLs.
- Always keep `backend/data/` ignored by Git (verified via `git status`).
