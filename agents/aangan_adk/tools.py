"""Scoped REST tool functions for the Aangan Google ADK companion agent."""

from __future__ import annotations

import os
from typing import Any

import httpx


def _cfg() -> tuple[str, dict[str, str]]:
    base = os.environ.get("AANGAN_API_URL", "http://127.0.0.1:8000").rstrip("/")
    token = os.environ.get("AANGAN_ACCESS_TOKEN", "").strip()
    if not token:
        raise RuntimeError("Set AANGAN_ACCESS_TOKEN before running the Aangan ADK agent.")
    return base, {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


def list_family_relatives() -> dict[str, Any]:
    """List relatives in the user's private Aangan with deterministic Rishta labels."""
    base, headers = _cfg()
    with httpx.Client(timeout=15.0) as client:
        r = client.get(f"{base}/api/v1/relatives", headers=headers)
        r.raise_for_status()
        items = r.json()
    return {
        "relatives": [
            {
                "id": p["id"],
                "full_name": p["full_name"],
                "nickname": p.get("nickname"),
                "city": p.get("city"),
                "relationship": (
                    p.get("relationship_override")
                    or (p.get("derived_kinship") or {}).get("indian_label")
                    or (p.get("derived_kinship") or {}).get("english_label")
                ),
                "approved_memory_count": p.get("approved_memory_count", 0),
                "pending_memory_count": p.get("pending_memory_count", 0),
            }
            for p in items
        ]
    }


def get_relative_prep_card(relative_id: str) -> dict[str, Any]:
    """Return verified approved memories, upcoming dates, and starters before calling a relative."""
    base, headers = _cfg()
    with httpx.Client(timeout=20.0) as client:
        r = client.get(f"{base}/api/v1/relatives/{relative_id}/prep-card", headers=headers)
        r.raise_for_status()
        return r.json()


def explain_kinship_path(from_relative_id: str, to_relative_id: str) -> dict[str, Any]:
    """Look up the exact, deterministic family relationship path between two relatives."""
    base, headers = _cfg()
    with httpx.Client(timeout=15.0) as client:
        r = client.get(
            f"{base}/api/v1/relatives/kinship-path",
            headers=headers,
            params={"from_id": from_relative_id, "to_id": to_relative_id},
        )
        r.raise_for_status()
        return r.json()


def search_family_memories(query: str) -> dict[str, Any]:
    """Search approved memories and notes across English, Hindi, Marathi, and Hinglish."""
    base, headers = _cfg()
    with httpx.Client(timeout=15.0) as client:
        r = client.get(f"{base}/api/v1/search", headers=headers, params={"q": query})
        r.raise_for_status()
        return {"results": r.json()}


def list_due_reminders(due_only: bool = True) -> dict[str, Any]:
    """List gentle call reminders from Aangan."""
    base, headers = _cfg()
    with httpx.Client(timeout=15.0) as client:
        r = client.get(
            f"{base}/api/v1/reminders",
            headers=headers,
            params={"due_only": str(due_only).lower()},
        )
        r.raise_for_status()
        return {"reminders": r.json()}


def propose_post_call_note(relative_id: str, note_text: str, language_code: str = "en-IN") -> dict[str, Any]:
    """Save a typed post-call note and create PENDING memory proposals for explicit human review."""
    base, headers = _cfg()
    with httpx.Client(timeout=25.0) as client:
        r = client.post(
            f"{base}/api/v1/notes",
            headers=headers,
            json={
                "relative_id": relative_id,
                "content": note_text.strip()[:4000],
                "source": "typed",
                "language_code": language_code,
                "auto_propose_memories": True,
            },
        )
        r.raise_for_status()
        return r.json()
