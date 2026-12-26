"""Source-cited, multilingual search over the owner's approved memories & notes.

Never searches pending/rejected AI proposals or another family's rows. Works identically
on SQLite and PostgreSQL and preserves Devanagari / Indic scripts without tokenizer issues.
"""

from __future__ import annotations

import unicodedata
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth import AuthenticatedUser, get_current_user
from app.database import get_db
from app.models import ConversationNote, Memory, Relative
from app.security import rate_limiter
from app.services.reminders import ensure_utc

router = APIRouter(prefix="/search", tags=["Search"])


class SearchResultOut(BaseModel):
    id: str
    kind: Literal["approved_memory", "note"]
    relative_id: str
    relative_name: str
    content: str
    category: str | None = None
    source_note_preview: str | None = None
    timestamp: datetime


def _norm(text: str) -> str:
    return unicodedata.normalize("NFC", text).casefold()


def _matches_all_tokens(haystack: str, tokens: list[str]) -> bool:
    folded = _norm(haystack)
    return all(tok in folded for tok in tokens)


@router.get("", response_model=list[SearchResultOut])
def search_family_knowledge(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    q: str = Query(..., min_length=2, max_length=120),
    limit: int = Query(default=25, ge=1, le=50),
) -> list[SearchResultOut]:
    rate_limiter.check(f"search:{user.user_id}", limit=30, window_seconds=60)
    tokens = [_norm(t) for t in q.strip().split() if t.strip()]
    if not tokens:
        return []

    rels = db.query(Relative).filter(Relative.owner_id == user.user_id).all()
    rel_names = {r.id: r.full_name for r in rels}

    notes = (
        db.query(ConversationNote)
        .filter(ConversationNote.owner_id == user.user_id)
        .order_by(ConversationNote.created_at.desc())
        .limit(500)
        .all()
    )
    notes_by_id = {n.id: n for n in notes}

    memories = (
        db.query(Memory)
        .filter(Memory.owner_id == user.user_id, Memory.status == "approved")
        .order_by(Memory.reviewed_at.desc(), Memory.created_at.desc())
        .limit(500)
        .all()
    )

    results: list[SearchResultOut] = []

    for mem in memories:
        rel_name = rel_names.get(mem.relative_id, "Relative")
        hay = f"{mem.content} {mem.category} {rel_name}"
        if _matches_all_tokens(hay, tokens):
            src = notes_by_id.get(mem.source_note_id) if mem.source_note_id else None
            preview = None
            if src:
                preview = src.content[:140] + ("..." if len(src.content) > 140 else "")
            results.append(
                SearchResultOut(
                    id=mem.id,
                    kind="approved_memory",
                    relative_id=mem.relative_id,
                    relative_name=rel_name,
                    content=mem.content,
                    category=mem.category,
                    source_note_preview=preview,
                    timestamp=ensure_utc(mem.reviewed_at or mem.created_at),
                )
            )
            if len(results) >= limit:
                return results

    for note in notes:
        rel_name = rel_names.get(note.relative_id, "Relative")
        hay = f"{note.content} {rel_name}"
        if _matches_all_tokens(hay, tokens):
            results.append(
                SearchResultOut(
                    id=note.id,
                    kind="note",
                    relative_id=note.relative_id,
                    relative_name=rel_name,
                    content=note.content,
                    timestamp=ensure_utc(note.created_at),
                )
            )
            if len(results) >= limit:
                return results

    return results
