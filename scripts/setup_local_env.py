"""Generate gitignored `.env.local` and `frontend/.env.local` from local Supabase CLI status.

Usage (from repo root, after starting local Supabase):
    python scripts/setup_local_env.py

Never prints secret values and never modifies `.env` (staging/production).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read_supabase_status() -> dict[str, str]:
    cmds = [
        ["supabase", "status", "-o", "json"],
        ["wsl", "-u", "root", "-d", "kali-linux", "--", "bash", "-c", f"cd /mnt/{ROOT.drive[0].lower()}{ROOT.as_posix()[2:]} && supabase status -o json"],
    ]
    last_err: Exception | None = None
    for cmd in cmds:
        try:
            out = subprocess.check_output(cmd, text=True, stderr=subprocess.DEVNULL)
            return json.loads(out)
        except Exception as exc:
            last_err = exc
    raise RuntimeError(f"Could not read local Supabase status: {last_err}")


def main() -> None:
    data = _read_supabase_status()
    api_url = data.get("API_URL", "http://127.0.0.1:54321")
    if "127.0.0.1" not in api_url and "localhost" not in api_url:
        print("ERROR: Refusing to write non-local SUPABASE_URL:", api_url, file=sys.stderr)
        sys.exit(1)

    db_url = data.get("DB_URL", "")
    if db_url.startswith("postgresql://"):
        db_url = "postgresql+psycopg://" + db_url[len("postgresql://"):]

    anon = data.get("ANON_KEY") or data.get("PUBLISHABLE_KEY") or ""
    publishable = data.get("PUBLISHABLE_KEY") or anon
    jwt_secret = data.get("JWT_SECRET") or ""

    (ROOT / ".env.local").write_text(
        "# Auto-generated from local Supabase CLI — GITIGNORED, NEVER COMMIT\n"
        "APP_ENV=development\n"
        "CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173\n"
        "PUBLIC_APP_URL=http://localhost:5173\n"
        f"DATABASE_URL={db_url}\n"
        "AUTH_MODE=supabase\n"
        f"SUPABASE_URL={api_url}\n"
        f"SUPABASE_ANON_KEY={anon}\n"
        f"SUPABASE_JWT_SECRET={jwt_secret}\n"
        "SARVAM_API_KEY=\n"
        "VITE_API_BASE_URL=http://127.0.0.1:8000\n"
        f"VITE_SUPABASE_URL={api_url}\n"
        f"VITE_SUPABASE_PUBLISHABLE_KEY={publishable}\n",
        encoding="utf-8",
    )

    (ROOT / "frontend" / ".env.local").write_text(
        "# Auto-generated from local Supabase CLI — GITIGNORED, NEVER COMMIT\n"
        "VITE_API_BASE_URL=http://127.0.0.1:8000\n"
        f"VITE_SUPABASE_URL={api_url}\n"
        f"VITE_SUPABASE_PUBLISHABLE_KEY={publishable}\n",
        encoding="utf-8",
    )

    print(f"Wrote .env.local and frontend/.env.local targeting {api_url} (keys present: {sorted(data.keys())}).")
    print("Mailpit UI: http://127.0.0.1:54324 | Supabase Studio: http://127.0.0.1:54323")


if __name__ == "__main__":
    main()
