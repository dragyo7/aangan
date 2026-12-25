from __future__ import annotations

from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import AuthenticatedUser, ensure_family_space, get_current_user
from app.config import Settings, get_settings
from app.database import get_db
from app.kinship import derive_kinship
from app.models import ConversationNote, ImportantDate, Memory, Relative, Reminder
from app.routers.helpers import enrich_relatives_batch, enrich_reminder, kinship_to_schema, load_kinship_graph, utcnow
from app.schemas import DashboardOut, ImportantDateOut
from app.services.reminders import days_until_date, ensure_utc

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("", response_model=DashboardOut)
def get_dashboard(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> DashboardOut:
    space = ensure_family_space(db, user.user_id, display_name="You")
    rels = db.query(Relative).filter(Relative.owner_id == user.user_id).all()
    rels_by_id = {r.id: r for r in rels}
    people, edges, self_id = load_kinship_graph(db, user.user_id)

    now = utcnow()
    rem_rows = (
        db.query(Reminder)
        .filter(Reminder.owner_id == user.user_id, Reminder.is_paused == False)  # noqa: E712
        .order_by(Reminder.next_due_at.asc())
        .all()
    )
    due_reminders = []
    upcoming_reminders = []
    for rem in rem_rows:
        rel = rels_by_id.get(rem.relative_id)
        kin = kinship_to_schema(derive_kinship(people, edges, self_id, rel.id)) if (self_id and rel) else None
        dto = enrich_reminder(rem, rel, kin, now=now)
        if dto.is_due:
            due_reminders.append(dto)
        else:
            upcoming_reminders.append(dto)

    # People not contacted recently (no guilt/streaks — calm gentle sorting).
    cutoff = now - timedelta(days=10)
    non_self = [r for r in rels if not r.is_self]
    not_recent = [
        r for r in non_self if r.last_contacted_at is None or ensure_utc(r.last_contacted_at) < cutoff
    ]
    fallback_dt = now - timedelta(days=3650)
    not_recent.sort(key=lambda r: ensure_utc(r.last_contacted_at) if r.last_contacted_at else fallback_dt)
    reconnect = enrich_relatives_batch(db, user.user_id, not_recent[:6], people, edges, self_id)

    recent_note_rows = (
        db.query(ConversationNote)
        .filter(ConversationNote.owner_id == user.user_id)
        .order_by(ConversationNote.created_at.desc())
        .limit(5)
        .all()
    )
    recent_notes = [
        {
            "id": n.id,
            "relative_id": n.relative_id,
            "relative_name": rels_by_id[n.relative_id].full_name if n.relative_id in rels_by_id else "Relative",
            "content": n.content,
            "source": n.source,
            "created_at": ensure_utc(n.created_at).isoformat(),
        }
        for n in recent_note_rows
    ]

    date_rows = db.query(ImportantDate).filter(ImportantDate.owner_id == user.user_id).all()
    important_dates: list[ImportantDateOut] = []
    for d in date_rows:
        days_left = days_until_date(d.date_value, d.is_recurring_yearly)
        if 0 <= days_left <= 90:
            dto = ImportantDateOut.model_validate(d)
            dto.days_until = days_left
            dto.relative_name = rels_by_id[d.relative_id].full_name if d.relative_id in rels_by_id else None
            important_dates.append(dto)
    important_dates.sort(key=lambda d: d.days_until if d.days_until is not None else 9999)

    pending_count = (
        db.query(Memory)
        .filter(Memory.owner_id == user.user_id, Memory.status == "pending")
        .count()
    )

    return DashboardOut(
        family_name=space.family_name,
        total_relatives=len(non_self),
        due_reminders=due_reminders[:6],
        upcoming_reminders=upcoming_reminders[:6],
        reconnect_suggestions=reconnect,
        recent_notes=recent_notes,
        important_dates=important_dates[:6],
        pending_memory_count=pending_count,
        sarvam_configured=settings.sarvam_configured,
    )
