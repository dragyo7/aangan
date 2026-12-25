from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models import ConversationNote, ImportantDate, Memory, TimelineEvent
from app.schemas import TimelineItemOut
from app.services.reminders import ensure_utc


def build_relative_timeline(db: Session, owner_id: str, relative_id: str) -> list[TimelineItemOut]:
    items: list[TimelineItemOut] = []

    notes = (
        db.query(ConversationNote)
        .filter(ConversationNote.owner_id == owner_id, ConversationNote.relative_id == relative_id)
        .all()
    )
    notes_by_id = {n.id: n for n in notes}
    for note in notes:
        badge = "Voice note" if note.source == "voice" else "Typed note"
        items.append(
            TimelineItemOut(
                id=f"note-{note.id}",
                item_type="note",
                title="Conversation note",
                content=note.content,
                timestamp=ensure_utc(note.created_at),
                source_note_id=note.id,
                source_note_content=note.original_transcript if note.source == "voice" else None,
                badge=badge,
                is_ai_generated=False,
            )
        )

    memories = (
        db.query(Memory)
        .filter(
            Memory.owner_id == owner_id,
            Memory.relative_id == relative_id,
            Memory.status == "approved",
        )
        .all()
    )
    for mem in memories:
        src = notes_by_id.get(mem.source_note_id) if mem.source_note_id else None
        items.append(
            TimelineItemOut(
                id=f"mem-{mem.id}",
                item_type="approved_memory",
                title=f"Approved memory · {mem.category.replace('_', ' ').title()}",
                content=mem.content,
                timestamp=ensure_utc(mem.reviewed_at or mem.updated_at or mem.created_at),
                source_note_id=mem.source_note_id,
                source_note_content=src.content if src else None,
                badge="Approved from AI" if mem.is_ai_generated else "Approved memory",
                is_ai_generated=mem.is_ai_generated,
            )
        )

    dates = (
        db.query(ImportantDate)
        .filter(ImportantDate.owner_id == owner_id, ImportantDate.relative_id == relative_id)
        .all()
    )
    for d in dates:
        dt = datetime(d.date_value.year, d.date_value.month, d.date_value.day, tzinfo=timezone.utc)
        items.append(
            TimelineItemOut(
                id=f"date-{d.id}",
                item_type="important_date",
                title=d.title,
                content=d.notes or f"Important date: {d.date_value.isoformat()}",
                timestamp=dt,
                badge="Yearly" if d.is_recurring_yearly else "Date",
            )
        )

    events = (
        db.query(TimelineEvent)
        .filter(TimelineEvent.owner_id == owner_id, TimelineEvent.relative_id == relative_id)
        .all()
    )
    for ev in events:
        if ev.event_type in ("note_added", "memory_approved"):
            # Represented directly above with richer source links.
            continue
        title_map = {
            "relationship_updated": "Relationship updated",
            "contacted": "Reached out",
            "elder_replied": "Reply from elder link",
        }
        items.append(
            TimelineItemOut(
                id=f"ev-{ev.id}",
                item_type=ev.event_type,  # type: ignore[arg-type]
                title=title_map.get(ev.event_type, "Update"),
                content=ev.summary,
                timestamp=ensure_utc(ev.created_at),
                badge="Elder reply" if ev.event_type == "elder_replied" else None,
            )
        )

    items.sort(key=lambda item: item.timestamp, reverse=True)
    return items
