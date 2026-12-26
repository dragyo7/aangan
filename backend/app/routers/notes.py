from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.ai import get_ai_provider
from app.ai.safety import filter_memory_proposals
from app.auth import AuthenticatedUser, get_current_user
from app.config import Settings, get_settings
from app.database import get_db
from app.kinship import derive_kinship
from app.models import ConversationNote, Memory, TimelineEvent
from app.routers.helpers import (
    display_relationship_for,
    enrich_memories_batch,
    get_owned_relative,
    kinship_to_schema,
    load_kinship_graph,
    utcnow,
)
from app.security import rate_limiter
from app.schemas import NoteCreateIn, NoteCreateResponseOut, NoteOut, ProposeMemoriesOut
from app.services.reminders import ensure_utc

router = APIRouter(prefix="/notes", tags=["Conversation Notes"])


@router.get("", response_model=list[NoteOut])
def list_notes(
    response: Response,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    relative_id: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[NoteOut]:
    q = db.query(ConversationNote).filter(ConversationNote.owner_id == user.user_id)
    if relative_id:
        get_owned_relative(db, user.user_id, relative_id)
        q = q.filter(ConversationNote.relative_id == relative_id)
    response.headers["X-Total-Count"] = str(q.count())
    rows = q.order_by(ConversationNote.created_at.desc()).offset(offset).limit(limit).all()
    out: list[NoteOut] = []
    for r in rows:
        dto = NoteOut.model_validate(r)
        dto.created_at = ensure_utc(r.created_at)
        out.append(dto)
    return out


async def _run_memory_proposals(
    db: Session,
    owner_id: str,
    note: ConversationNote,
    settings: Settings,
) -> ProposeMemoriesOut:
    rel = get_owned_relative(db, owner_id, note.relative_id)
    people, edges, self_id = load_kinship_graph(db, owner_id)
    kin = kinship_to_schema(derive_kinship(people, edges, self_id, rel.id)) if self_id else None

    provider = get_ai_provider(settings)
    result = await provider.extract_memories(
        relative_name=rel.full_name,
        relationship_label=display_relationship_for(rel, kin),
        note_text=note.content,
    )

    # Defense-in-depth: never let sensitive credentials or injection text enter approval queue.
    safe_proposals, dropped_count = filter_memory_proposals(result.proposals)
    notice = result.notice
    if dropped_count > 0 and not (notice and "Removed " in notice):
        extra = (
            f"Removed {dropped_count} draft item(s) that looked like sensitive credentials "
            "or unsafe instructions."
        )
        notice = f"{notice} {extra}".strip() if notice else extra

    existing_norms = {
        m.content.strip().lower()
        for m in db.query(Memory)
        .filter(Memory.owner_id == owner_id, Memory.source_note_id == note.id)
        .all()
    }
    created_memories: list[Memory] = []
    for item in safe_proposals:
        norm = item.content.strip().lower()
        if not norm or norm in existing_norms:
            continue
        existing_norms.add(norm)
        mem = Memory(
            owner_id=owner_id,
            relative_id=rel.id,
            source_note_id=note.id,
            content=item.content[:600],
            category=item.category,
            status="pending",
            is_ai_generated=result.is_ai_generated,
            provider=result.provider,
            confidence_note=item.confidence_note,
        )
        db.add(mem)
        created_memories.append(mem)

    db.commit()
    for m in created_memories:
        db.refresh(m)

    return ProposeMemoriesOut(
        note_id=note.id,
        provider=result.provider,
        is_ai_generated=result.is_ai_generated,
        notice=notice,
        proposals=enrich_memories_batch(db, created_memories),
    )


@router.post("", response_model=NoteCreateResponseOut, status_code=status.HTTP_201_CREATED)
async def create_note(
    body: NoteCreateIn,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> NoteCreateResponseOut:
    rate_limiter.check(f"notes:create:{user.user_id}", limit=6 if user.is_anonymous else 20, window_seconds=60)
    rel = get_owned_relative(db, user.user_id, body.relative_id)
    if body.source == "voice" and not body.recording_consent_given:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit recording consent is required to save a voice note.",
        )
    if body.voice_duration_seconds is not None and body.voice_duration_seconds > settings.max_voice_duration_seconds + 0.5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Voice notes are capped at {int(settings.max_voice_duration_seconds)} seconds in this MVP.",
        )

    note = ConversationNote(
        owner_id=user.user_id,
        relative_id=rel.id,
        content=body.content.strip(),
        original_transcript=body.original_transcript.strip() if body.original_transcript else None,
        source=body.source,
        language_code=body.language_code,
        voice_duration_seconds=body.voice_duration_seconds,
        recording_consent_given=body.recording_consent_given,
        transcription_provider=body.transcription_provider,
    )
    db.add(note)
    rel.last_contacted_at = utcnow()
    db.flush()
    db.add(
        TimelineEvent(
            owner_id=user.user_id,
            relative_id=rel.id,
            event_type="note_added",
            summary=f"Saved a {note.source} conversation note.",
            reference_id=note.id,
        )
    )
    db.commit()
    db.refresh(note)

    proposal_result: ProposeMemoriesOut | None = None
    if body.auto_propose_memories:
        proposal_result = await _run_memory_proposals(db, user.user_id, note, settings)

    note_dto = NoteOut.model_validate(note)
    note_dto.created_at = ensure_utc(note.created_at)
    return NoteCreateResponseOut(note=note_dto, proposal_result=proposal_result)


@router.post("/{note_id}/propose-memories", response_model=ProposeMemoriesOut)
async def propose_memories_for_note(
    note_id: str,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ProposeMemoriesOut:
    rate_limiter.check(f"notes:propose:{user.user_id}", limit=3 if user.is_anonymous else 10, window_seconds=60)
    note = (
        db.query(ConversationNote)
        .filter(ConversationNote.id == note_id, ConversationNote.owner_id == user.user_id)
        .first()
    )
    if note is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found.")
    return await _run_memory_proposals(db, user.user_id, note, settings)


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(
    note_id: str,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    note = (
        db.query(ConversationNote)
        .filter(ConversationNote.id == note_id, ConversationNote.owner_id == user.user_id)
        .first()
    )
    if note is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found.")
    # Memories cascade with the note, so remove the timeline events of both.
    memory_ids = [
        row[0]
        for row in db.query(Memory.id)
        .filter(Memory.owner_id == user.user_id, Memory.source_note_id == note.id)
        .all()
    ]
    db.query(TimelineEvent).filter(
        TimelineEvent.owner_id == user.user_id, TimelineEvent.reference_id.in_([note.id, *memory_ids])
    ).delete(synchronize_session=False)
    db.delete(note)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
