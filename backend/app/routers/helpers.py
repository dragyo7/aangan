from __future__ import annotations

from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.kinship import EdgeInput, KinshipResult, PersonInput, derive_kinship
from app.models import ConversationNote, Memory, RelationshipEdge, Relative, Reminder
from app.schemas import KinshipResultOut, MemoryOut, RelativeOut, ReminderOut
from app.services.reminders import compute_reminder_flags, ensure_utc


def get_owned_relative(db: Session, owner_id: str, relative_id: str) -> Relative:
    rel = db.query(Relative).filter(Relative.id == relative_id, Relative.owner_id == owner_id).first()
    if rel is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Relative not found.")
    return rel


def load_kinship_graph(db: Session, owner_id: str) -> tuple[list[PersonInput], list[EdgeInput], str | None]:
    relatives = db.query(Relative).filter(Relative.owner_id == owner_id).all()
    edges = db.query(RelationshipEdge).filter(RelationshipEdge.owner_id == owner_id).all()
    self_rel = next((r for r in relatives if r.is_self), None)
    people = [
        PersonInput(
            id=r.id,
            full_name=r.full_name,
            gender=r.gender,
            override_label=r.relationship_override,
        )
        for r in relatives
    ]
    edge_inputs = [
        EdgeInput(from_id=e.from_relative_id, to_id=e.to_relative_id, relation_type=e.relation_type)
        for e in edges
    ]
    return people, edge_inputs, (self_rel.id if self_rel else None)


def kinship_to_schema(res: KinshipResult) -> KinshipResultOut:
    return KinshipResultOut(
        from_relative_id=res.from_relative_id,
        to_relative_id=res.to_relative_id,
        english_label=res.english_label,
        indian_label=res.indian_label,
        side=res.side,  # type: ignore[arg-type]
        confidence=res.confidence,  # type: ignore[arg-type]
        path_steps=res.path_steps,
        path_names=res.path_names,
        explanation=res.explanation,
        override_label=res.override_label,
    )


def enrich_relatives_batch(
    db: Session,
    owner_id: str,
    rels: list[Relative],
    people: list[PersonInput] | None = None,
    edges: list[EdgeInput] | None = None,
    self_id: str | None = None,
) -> list[RelativeOut]:
    """Batch-enrich relatives in 2 aggregate queries instead of 3N queries."""
    if not rels:
        return []
    if people is None or edges is None:
        people, edges, self_id = load_kinship_graph(db, owner_id)

    rel_ids = [r.id for r in rels]

    mem_rows = (
        db.query(Memory.relative_id, Memory.status, func.count(Memory.id))
        .filter(
            Memory.owner_id == owner_id,
            Memory.relative_id.in_(rel_ids),
            Memory.status.in_(("approved", "pending")),
        )
        .group_by(Memory.relative_id, Memory.status)
        .all()
    )
    approved_map: dict[str, int] = {}
    pending_map: dict[str, int] = {}
    for rel_id, mem_status, cnt in mem_rows:
        if mem_status == "approved":
            approved_map[rel_id] = int(cnt)
        elif mem_status == "pending":
            pending_map[rel_id] = int(cnt)

    rem_rows = (
        db.query(Reminder.relative_id, func.min(Reminder.next_due_at))
        .filter(
            Reminder.owner_id == owner_id,
            Reminder.relative_id.in_(rel_ids),
            Reminder.is_paused == False,  # noqa: E712
        )
        .group_by(Reminder.relative_id)
        .all()
    )
    next_rem_map = {rel_id: ensure_utc(dt) for rel_id, dt in rem_rows if dt is not None}

    results: list[RelativeOut] = []
    for rel in rels:
        kinship_out: KinshipResultOut | None = None
        if self_id:
            kinship_out = kinship_to_schema(derive_kinship(people, edges, self_id, rel.id))
        out = RelativeOut.model_validate(rel)
        out.derived_kinship = kinship_out
        out.approved_memory_count = approved_map.get(rel.id, 0)
        out.pending_memory_count = pending_map.get(rel.id, 0)
        out.next_due_reminder_at = next_rem_map.get(rel.id)
        results.append(out)
    return results


def enrich_relative(
    db: Session,
    owner_id: str,
    rel: Relative,
    people: list[PersonInput] | None = None,
    edges: list[EdgeInput] | None = None,
    self_id: str | None = None,
) -> RelativeOut:
    return enrich_relatives_batch(db, owner_id, [rel], people, edges, self_id)[0]


def display_relationship_for(rel: Relative, kinship: KinshipResultOut | None) -> str:
    if rel.relationship_override:
        return rel.relationship_override
    if kinship and kinship.confidence != "unknown":
        if kinship.indian_label and kinship.english_label != "Self":
            return f"{kinship.english_label} · {kinship.indian_label}"
        return kinship.english_label
    return rel.relationship_label or "Family member"


def enrich_memories_batch(db: Session, memories: list[Memory]) -> list[MemoryOut]:
    """Batch-load source notes in 1 query instead of N queries."""
    if not memories:
        return []
    note_ids = list({m.source_note_id for m in memories if m.source_note_id})
    notes_by_id: dict[str, ConversationNote] = {}
    if note_ids:
        notes = db.query(ConversationNote).filter(ConversationNote.id.in_(note_ids)).all()
        notes_by_id = {n.id: n for n in notes}

    out_list: list[MemoryOut] = []
    for mem in memories:
        out = MemoryOut.model_validate(mem)
        note = notes_by_id.get(mem.source_note_id) if mem.source_note_id else None
        if note:
            preview = note.content[:140] + ("..." if len(note.content) > 140 else "")
            out.source_note_preview = preview
            out.source_note_created_at = ensure_utc(note.created_at)
        out_list.append(out)
    return out_list


def enrich_memory(db: Session, mem: Memory) -> MemoryOut:
    return enrich_memories_batch(db, [mem])[0]


def enrich_reminder(
    rem: Reminder,
    rel: Relative | None,
    kinship: KinshipResultOut | None = None,
    now: datetime | None = None,
) -> ReminderOut:
    is_due, is_overdue = compute_reminder_flags(rem.next_due_at, rem.is_paused, now=now)
    out = ReminderOut.model_validate(rem)
    out.next_due_at = ensure_utc(rem.next_due_at)
    out.last_completed_at = ensure_utc(rem.last_completed_at) if rem.last_completed_at else None
    out.relative_name = rel.full_name if rel else None
    out.relationship_display = display_relationship_for(rel, kinship) if rel else None
    out.is_due = is_due
    out.is_overdue = is_overdue
    return out


TIMELINE_SUMMARY_MAX = 400  # Mirrors the CHECK constraint on public.timeline_events.summary


def clip_summary(text: str) -> str:
    return text if len(text) <= TIMELINE_SUMMARY_MAX else text[: TIMELINE_SUMMARY_MAX - 1] + "…"


def utcnow() -> datetime:
    return datetime.now(timezone.utc)
