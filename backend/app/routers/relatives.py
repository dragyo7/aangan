from __future__ import annotations

import hashlib
import json
import threading
import time
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.ai import get_ai_provider
from app.ai.tts_cache import tts_cache
from app.auth import AuthenticatedUser, get_current_user
from app.config import Settings, get_settings
from app.database import get_db
from app.kinship import derive_kinship
from app.models import ConversationNote, ElderLink, ImportantDate, Memory, Relative, RelationshipEdge, Reminder, TimelineEvent
from app.routers.helpers import (
    display_relationship_for,
    enrich_memories_batch,
    enrich_relative,
    enrich_relatives_batch,
    enrich_reminder,
    get_owned_relative,
    kinship_to_schema,
    load_kinship_graph,
    utcnow,
)
from app.schemas import (
    ConversationStarterOut,
    ImportantDateCreateIn,
    ImportantDateOut,
    KinshipResultOut,
    NoteOut,
    PrepCardOut,
    RelativeCreateIn,
    RelativeOut,
    RelativeUpdateIn,
    TimelineItemOut,
)
from app.services.gedcom import export_gedcom
from app.services.reminders import days_until_date, ensure_utc
from app.services.timeline import build_relative_timeline
from app.security import rate_limiter

router = APIRouter(prefix="/relatives", tags=["Relatives"])

# Content-addressed in-memory cache for prep-card conversation starters.
# Keyed by SHA-256 of the exact inputs (relationship + approved memories + upcoming dates + recent notes),
# guaranteeing instant invalidation whenever any underlying fact changes.
_STARTER_CACHE_TTL_SECONDS = 1800
_STARTER_CACHE_MAX_ENTRIES = 256
_starter_cache_lock = threading.Lock()
_starter_cache: dict[str, tuple[float, object]] = {}


def _starter_cache_get(key: str):  # type: ignore[no-untyped-def]
    now = time.monotonic()
    with _starter_cache_lock:
        entry = _starter_cache.get(key)
        if entry and now < entry[0]:
            return entry[1]
        if entry:
            _starter_cache.pop(key, None)
        return None


def _starter_cache_set(key: str, value: object) -> None:
    now = time.monotonic()
    with _starter_cache_lock:
        if len(_starter_cache) >= _STARTER_CACHE_MAX_ENTRIES:
            expired = [k for k, (exp, _) in _starter_cache.items() if now >= exp]
            for k in expired:
                _starter_cache.pop(k, None)
            if len(_starter_cache) >= _STARTER_CACHE_MAX_ENTRIES:
                oldest_key = next(iter(_starter_cache))
                _starter_cache.pop(oldest_key, None)
        _starter_cache[key] = (now + _STARTER_CACHE_TTL_SECONDS, value)


def clear_starter_cache() -> None:
    with _starter_cache_lock:
        _starter_cache.clear()


@router.get("/export.ged")
def export_family_tree_gedcom(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    """Export the user's family tree as UTF-8 GEDCOM 5.5.1 (structure only, zero private notes)."""
    from app.auth import ensure_family_space

    rels = (
        db.query(Relative)
        .filter(Relative.owner_id == user.user_id)
        .order_by(Relative.is_self.desc(), Relative.full_name.asc())
        .all()
    )
    edges = db.query(RelationshipEdge).filter(RelationshipEdge.owner_id == user.user_id).all()
    space = ensure_family_space(db, user.user_id, display_name="Aangan")
    content = export_gedcom(rels, edges, family_name=space.family_name)
    return Response(
        content=content,
        media_type="text/plain; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="aangan-family-tree.ged"',
            "Cache-Control": "no-store, private",
        },
    )


@router.get("/kinship-path", response_model=KinshipResultOut)
def compute_kinship_path(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    from_id: str = Query(...),
    to_id: str = Query(...),
) -> KinshipResultOut:
    """Compute the deterministic relationship path between ANY two relatives owned by this user."""
    get_owned_relative(db, user.user_id, from_id)
    get_owned_relative(db, user.user_id, to_id)
    people, edges, _self_id = load_kinship_graph(db, user.user_id)
    result = derive_kinship(people, edges, from_id, to_id)
    return kinship_to_schema(result)


@router.get("", response_model=list[RelativeOut])
def list_relatives(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[RelativeOut]:
    rels = (
        db.query(Relative)
        .filter(Relative.owner_id == user.user_id)
        .order_by(Relative.is_self.desc(), Relative.full_name.asc())
        .all()
    )
    people, edges, self_id = load_kinship_graph(db, user.user_id)
    return enrich_relatives_batch(db, user.user_id, rels, people, edges, self_id)


@router.post("", response_model=RelativeOut, status_code=status.HTTP_201_CREATED)
def create_relative(
    body: RelativeCreateIn,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> RelativeOut:
    # Enforce single self node per family space.
    if body.is_self:
        existing_self = db.query(Relative).filter(Relative.owner_id == user.user_id, Relative.is_self == True).first()  # noqa: E712
        if existing_self:
            existing_self.is_self = False

    rel = Relative(
        owner_id=user.user_id,
        full_name=body.full_name.strip(),
        nickname=body.nickname.strip() if body.nickname else None,
        is_self=body.is_self,
        gender=body.gender,
        relationship_label=body.relationship_label.strip() if body.relationship_label else None,
        relationship_override=body.relationship_override.strip() if body.relationship_override else None,
        birth_date=body.birth_date,
        preferred_language=body.preferred_language,
        phone=body.phone.strip() if body.phone else None,
        email=body.email.strip() if body.email else None,
        city=body.city.strip() if body.city else None,
        notes=body.notes.strip() if body.notes else None,
    )
    db.add(rel)
    db.flush()

    if body.birth_date:
        db.add(
            ImportantDate(
                owner_id=user.user_id,
                relative_id=rel.id,
                title=f"{rel.full_name}'s Birthday",
                date_value=body.birth_date,
                is_recurring_yearly=True,
                notes="Added from profile birth date",
            )
        )

    db.add(
        TimelineEvent(
            owner_id=user.user_id,
            relative_id=rel.id,
            event_type="relationship_updated",
            summary=f"Added {rel.full_name} to your Aangan.",
            reference_id=rel.id,
        )
    )
    db.commit()
    db.refresh(rel)
    return enrich_relative(db, user.user_id, rel)


@router.get("/{relative_id}", response_model=RelativeOut)
def get_relative(
    relative_id: str,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> RelativeOut:
    rel = get_owned_relative(db, user.user_id, relative_id)
    return enrich_relative(db, user.user_id, rel)


@router.patch("/{relative_id}", response_model=RelativeOut)
def update_relative(
    relative_id: str,
    body: RelativeUpdateIn,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> RelativeOut:
    rel = get_owned_relative(db, user.user_id, relative_id)
    data = body.model_dump(exclude_unset=True)

    if data.get("is_self") is True and not rel.is_self:
        old_self = db.query(Relative).filter(Relative.owner_id == user.user_id, Relative.is_self == True).first()  # noqa: E712
        if old_self:
            old_self.is_self = False

    # Required columns: null means "leave unchanged".
    for key in ("full_name", "gender", "preferred_language", "is_self"):
        if key in data and data[key] is None:
            data.pop(key)

    override_changed = "relationship_override" in data and data["relationship_override"] != rel.relationship_override

    for key, val in data.items():
        if isinstance(val, str):
            val = val.strip() or None if key not in ("full_name", "preferred_language") else val.strip()
        setattr(rel, key, val)

    if override_changed:
        db.add(
            TimelineEvent(
                owner_id=user.user_id,
                relative_id=rel.id,
                event_type="relationship_updated",
                summary=f"Updated relationship label to '{rel.relationship_override or 'derived automatically'}'.",
                reference_id=rel.id,
            )
        )

    db.commit()
    db.refresh(rel)
    return enrich_relative(db, user.user_id, rel)


@router.delete("/{relative_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_relative(
    relative_id: str,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    rel = get_owned_relative(db, user.user_id, relative_id)
    if rel.is_self:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete your own anchor profile from the family tree.",
        )
    # SR-08: evict all dependent elder-link cached audio before deleting the relative.
    elder_link_ids = [
        row[0]
        for row in db.query(ElderLink.id)
        .filter(ElderLink.owner_id == user.user_id, ElderLink.relative_id == rel.id)
        .all()
    ]
    # Foreign keys & ORM cascades delete dependent relationships, notes, memories,
    # reminders, important dates, timeline events, elder links, and elder responses.
    db.delete(rel)
    db.commit()
    for link_id in elder_link_ids:
        tts_cache.evict_scope(f"elder_link:{link_id}")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{relative_id}/contacted", response_model=RelativeOut)
def mark_relative_contacted(
    relative_id: str,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> RelativeOut:
    rel = get_owned_relative(db, user.user_id, relative_id)
    rel.last_contacted_at = utcnow()
    db.add(
        TimelineEvent(
            owner_id=user.user_id,
            relative_id=rel.id,
            event_type="contacted",
            summary=f"Marked {rel.full_name} as contacted.",
            reference_id=rel.id,
        )
    )
    db.commit()
    db.refresh(rel)
    return enrich_relative(db, user.user_id, rel)


@router.post("/{relative_id}/dates", response_model=ImportantDateOut, status_code=status.HTTP_201_CREATED)
def add_important_date(
    relative_id: str,
    body: ImportantDateCreateIn,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ImportantDateOut:
    rel = get_owned_relative(db, user.user_id, relative_id)
    item = ImportantDate(
        owner_id=user.user_id,
        relative_id=rel.id,
        title=body.title.strip(),
        date_value=body.date_value,
        is_recurring_yearly=body.is_recurring_yearly,
        notes=body.notes.strip() if body.notes else None,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    out = ImportantDateOut.model_validate(item)
    out.days_until = days_until_date(item.date_value, item.is_recurring_yearly)
    out.relative_name = rel.full_name
    return out


@router.delete("/{relative_id}/dates/{date_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_important_date(
    relative_id: str,
    date_id: str,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    get_owned_relative(db, user.user_id, relative_id)
    item = (
        db.query(ImportantDate)
        .filter(
            ImportantDate.id == date_id,
            ImportantDate.relative_id == relative_id,
            ImportantDate.owner_id == user.user_id,
        )
        .first()
    )
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Important date not found.")
    db.delete(item)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{relative_id}/timeline", response_model=list[TimelineItemOut])
def get_relative_timeline(
    relative_id: str,
    response: Response,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[TimelineItemOut]:
    get_owned_relative(db, user.user_id, relative_id)
    items = build_relative_timeline(db, user.user_id, relative_id)
    response.headers["X-Total-Count"] = str(len(items))
    return items[offset : offset + limit]


@router.get("/{relative_id}/prep-card", response_model=PrepCardOut)
async def get_prep_card(
    relative_id: str,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> PrepCardOut:
    rate_limiter.check(f"relatives:prep:{user.user_id}", limit=30, window_seconds=60)
    rel = get_owned_relative(db, user.user_id, relative_id)
    people, edges, self_id = load_kinship_graph(db, user.user_id)
    rel_out = enrich_relative(db, user.user_id, rel, people, edges, self_id)
    kinship_out = kinship_to_schema(derive_kinship(people, edges, self_id, rel.id)) if self_id else None

    approved_rows = (
        db.query(Memory)
        .filter(Memory.owner_id == user.user_id, Memory.relative_id == rel.id, Memory.status == "approved")
        .order_by(Memory.reviewed_at.desc(), Memory.created_at.desc())
        .all()
    )
    pending_rows = (
        db.query(Memory)
        .filter(Memory.owner_id == user.user_id, Memory.relative_id == rel.id, Memory.status == "pending")
        .order_by(Memory.created_at.desc())
        .all()
    )
    date_rows = (
        db.query(ImportantDate)
        .filter(ImportantDate.owner_id == user.user_id, ImportantDate.relative_id == rel.id)
        .all()
    )
    dates_out: list[ImportantDateOut] = []
    for d in date_rows:
        dto = ImportantDateOut.model_validate(d)
        dto.days_until = days_until_date(d.date_value, d.is_recurring_yearly)
        dto.relative_name = rel.full_name
        dates_out.append(dto)
    dates_out.sort(key=lambda d: d.days_until if d.days_until is not None else 9999)

    note_rows = (
        db.query(ConversationNote)
        .filter(ConversationNote.owner_id == user.user_id, ConversationNote.relative_id == rel.id)
        .order_by(ConversationNote.created_at.desc())
        .limit(5)
        .all()
    )
    notes_out = []
    for n in note_rows:
        no = NoteOut.model_validate(n)
        no.created_at = ensure_utc(n.created_at)
        notes_out.append(no)

    rem_rows = (
        db.query(Reminder)
        .filter(Reminder.owner_id == user.user_id, Reminder.relative_id == rel.id, Reminder.is_paused == False)  # noqa: E712
        .order_by(Reminder.next_due_at.asc())
        .all()
    )
    reminders_out = [enrich_reminder(r, rel, kinship_out) for r in rem_rows]

    rel_label = display_relationship_for(rel, kinship_out)
    approved_texts = [m.content for m in approved_rows]
    upcoming_date_texts = [
        f"{d.title} (in {d.days_until} days)" for d in dates_out if d.days_until is not None and 0 <= d.days_until <= 60
    ]
    recent_summaries = [n.content[:140] for n in note_rows[:3]]
    cache_payload = json.dumps(
        {
            "owner": user.user_id,
            "rel": rel.id,
            "name": rel.full_name,
            "rel_label": rel_label,
            "sarvam": settings.sarvam_configured,
            "memories": approved_texts,
            "dates": upcoming_date_texts,
            "notes": recent_summaries,
        },
        sort_keys=True,
        ensure_ascii=False,
    )
    cache_key = hashlib.sha256(cache_payload.encode("utf-8")).hexdigest()
    starter_result = _starter_cache_get(cache_key)
    if starter_result is None:
        provider = get_ai_provider(settings)
        starter_result = await provider.generate_conversation_starters(
            relative_name=rel.full_name,
            relationship_label=rel_label,
            approved_memories=approved_texts,
            upcoming_dates=upcoming_date_texts,
            recent_note_summaries=recent_summaries,
        )
        # Cache only real AI or deterministic-from-facts outputs (never transient outage fallbacks
        # when Sarvam IS configured, so recovery happens cleanly on retry).
        if not (settings.sarvam_configured and not starter_result.is_ai_generated and (approved_texts or upcoming_date_texts or recent_summaries)):
            _starter_cache_set(cache_key, starter_result)

    return PrepCardOut(
        relative=rel_out,
        kinship=kinship_out,
        approved_memories=enrich_memories_batch(db, approved_rows),
        pending_proposals=enrich_memories_batch(db, pending_rows),
        important_dates=dates_out,
        recent_notes=notes_out,
        active_reminders=reminders_out,
        conversation_starters=[
            ConversationStarterOut(
                text=s.text,
                basis=s.basis,
                is_ai_generated=starter_result.is_ai_generated,
                provider=starter_result.provider,
            )
            for s in starter_result.starters
        ],
        starters_provider=starter_result.provider,
        starters_ai_generated=starter_result.is_ai_generated,
        ai_notice=starter_result.notice,
    )
