"""Aangan Model Context Protocol (MCP) Server — Open Family Companion Bridge.

Connects Claude Desktop, Cursor, Antigravity, Gemini CLI, and Google ADK (MCPToolset)
to your private Aangan instance over stdio using strictly scoped REST calls.

Safety invariants:
- Auth via AANGAN_ACCESS_TOKEN env var only (never hardcoded).
- Never auto-approves memories: note capture creates PENDING proposals for human review.
- Never guesses family relationships: always delegates to Aangan's deterministic kinship engine.
- Never exposes delete-account, elder-token hashes, or other families' data.
"""

from __future__ import annotations

import os
from typing import Any

import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Aangan Family Companion")


def _api_config() -> tuple[str, dict[str, str]]:
    base_url = os.environ.get("AANGAN_API_URL", "http://127.0.0.1:8000").rstrip("/")
    token = os.environ.get("AANGAN_ACCESS_TOKEN", "").strip()
    if not token:
        raise RuntimeError(
            "AANGAN_ACCESS_TOKEN is not set. Export a valid bearer token for your Aangan account."
        )
    return base_url, {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


def _get(path: str, params: dict[str, Any] | None = None) -> Any:
    base_url, headers = _api_config()
    with httpx.Client(timeout=20.0) as client:
        resp = client.get(f"{base_url}{path}", headers=headers, params=params)
        resp.raise_for_status()
        return resp.json()


def _post(path: str, body: dict[str, Any]) -> Any:
    base_url, headers = _api_config()
    with httpx.Client(timeout=25.0) as client:
        resp = client.post(f"{base_url}{path}", headers=headers, json=body)
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
def list_family_relatives() -> list[dict[str, Any]]:
    """List relatives in your private Aangan with deterministic relationship labels (no private notes)."""
    rows = _get("/api/v1/relatives")
    return [
        {
            "id": r["id"],
            "full_name": r["full_name"],
            "nickname": r.get("nickname"),
            "is_self": r.get("is_self", False),
            "city": r.get("city"),
            "preferred_language": r.get("preferred_language"),
            "relationship": (
                r.get("relationship_override")
                or (r.get("derived_kinship") or {}).get("indian_label")
                or (r.get("derived_kinship") or {}).get("english_label")
                or r.get("relationship_label")
            ),
            "approved_memory_count": r.get("approved_memory_count", 0),
            "pending_memory_count": r.get("pending_memory_count", 0),
        }
        for r in rows
    ]


@mcp.tool()
def get_relative_prep_card(relative_id: str) -> dict[str, Any]:
    """Fetch a conversation preparation card with verified approved memories, upcoming dates, and starters."""
    return _get(f"/api/v1/relatives/{relative_id}/prep-card")


@mcp.tool()
def explain_kinship_path(from_relative_id: str, to_relative_id: str) -> dict[str, Any]:
    """Compute the deterministic, zero-LLM relationship path between two relatives."""
    return _get(
        "/api/v1/relatives/kinship-path",
        params={"from_id": from_relative_id, "to_id": to_relative_id},
    )


@mcp.tool()
def search_family_memories(query: str) -> list[dict[str, Any]]:
    """Source-cited search across approved memories and notes (English, Hindi, Marathi, Hinglish)."""
    return _get("/api/v1/search", params={"q": query.strip()})


@mcp.tool()
def list_due_reminders(due_only: bool = False) -> list[dict[str, Any]]:
    """List gentle call reminders from your private Aangan."""
    return _get("/api/v1/reminders", params={"due_only": str(due_only).lower()})


@mcp.tool()
def propose_note_from_summary(
    relative_id: str,
    note_text: str,
    language_code: str = "en-IN",
) -> dict[str, Any]:
    """Save a typed conversation note and generate PENDING memory proposals for human review.

    Never auto-approves memories into the profile.
    """
    return _post(
        "/api/v1/notes",
        {
            "relative_id": relative_id,
            "content": note_text.strip()[:4000],
            "source": "typed",
            "language_code": language_code,
            "auto_propose_memories": True,
        },
    )


@mcp.tool()
def create_gentle_reminder(
    relative_id: str,
    title: str,
    next_due_iso: str,
    cadence: str = "weekly",
    context_note: str | None = None,
) -> dict[str, Any]:
    """Create a recurring check-in reminder (cadence: once|daily|weekly|biweekly|monthly|quarterly|yearly)."""
    payload: dict[str, Any] = {
        "relative_id": relative_id,
        "title": title.strip()[:160],
        "cadence": cadence,
        "next_due_at": next_due_iso,
    }
    if context_note and context_note.strip():
        payload["context_note"] = context_note.strip()[:500]
    return _post("/api/v1/reminders", payload)


if __name__ == "__main__":
    mcp.run()
