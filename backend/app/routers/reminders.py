from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.auth import AuthenticatedUser, get_current_user
from app.database import get_db
from app.kinship import derive_kinship
from app.models import Relative, Reminder, TimelineEvent
from app.routers.helpers import (
    enrich_reminder,
    get_owned_relative,
    kinship_to_schema,
    load_kinship_graph,
    utcnow,
)
from app.schemas import ReminderCreateIn, ReminderOut, ReminderUpdateIn
from app.services.reminders import advance_due_date, ensure_utc

router = APIRouter(prefix="/reminders", tags=["Reminders"])


@router.get("", response_model=list[ReminderOut])
def list_reminders(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    due_only: bool = Query(default=False),
) -> list[ReminderOut]:
    rows = (
        db.query(Reminder)
        .filter(Reminder.owner_id == user.user_id)
        .order_by(Reminder.is_paused.asc(), Reminder.next_due_at.asc())
        .all()
    )
    rels = {r.id: r for r in db.query(Relative).filter(Relative.owner_id == user.user_id).all()}
    people, edges, self_id = load_kinship_graph(db, user.user_id)
    out: list[ReminderOut] = []
    for rem in rows:
        rel = rels.get(rem.relative_id)
        kin = kinship_to_schema(derive_kinship(people, edges, self_id, rel.id)) if (self_id and rel) else None
        dto = enrich_reminder(rem, rel, kin)
        if due_only and not dto.is_due:
            continue
        out.append(dto)
    return out


@router.post("", response_model=ReminderOut, status_code=status.HTTP_201_CREATED)
def create_reminder(
    body: ReminderCreateIn,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ReminderOut:
    rel = get_owned_relative(db, user.user_id, body.relative_id)
    rem = Reminder(
        owner_id=user.user_id,
        relative_id=rel.id,
        title=body.title.strip(),
        context_note=body.context_note.strip() if body.context_note else None,
        cadence=body.cadence,
        next_due_at=ensure_utc(body.next_due_at),
        is_paused=False,
    )
    db.add(rem)
    db.commit()
    db.refresh(rem)
    people, edges, self_id = load_kinship_graph(db, user.user_id)
    kin = kinship_to_schema(derive_kinship(people, edges, self_id, rel.id)) if self_id else None
    return enrich_reminder(rem, rel, kin)


@router.patch("/{reminder_id}", response_model=ReminderOut)
def update_reminder(
    reminder_id: str,
    body: ReminderUpdateIn,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ReminderOut:
    rem = (
        db.query(Reminder)
        .filter(Reminder.id == reminder_id, Reminder.owner_id == user.user_id)
        .first()
    )
    if rem is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reminder not found.")
    data = body.model_dump(exclude_unset=True)
    for k, v in data.items():
        if v is None and k != "context_note":
            continue  # Required columns: null means "leave unchanged".
        if k == "next_due_at" and v is not None:
            v = ensure_utc(v)
        elif k == "title" and isinstance(v, str):
            v = v.strip()
        elif k == "context_note" and isinstance(v, str):
            v = v.strip() or None
        setattr(rem, k, v)
    db.commit()
    db.refresh(rem)
    rel = get_owned_relative(db, user.user_id, rem.relative_id)
    return enrich_reminder(rem, rel)


@router.post("/{reminder_id}/complete", response_model=ReminderOut)
def complete_reminder(
    reminder_id: str,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ReminderOut:
    rem = (
        db.query(Reminder)
        .filter(Reminder.id == reminder_id, Reminder.owner_id == user.user_id)
        .first()
    )
    if rem is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reminder not found.")
    now = utcnow()
    rem.last_completed_at = now
    if rem.cadence == "once":
        rem.is_paused = True
    else:
        rem.next_due_at = advance_due_date(rem.next_due_at, rem.cadence, from_now=now)

    rel = get_owned_relative(db, user.user_id, rem.relative_id)
    rel.last_contacted_at = now
    db.add(
        TimelineEvent(
            owner_id=user.user_id,
            relative_id=rel.id,
            event_type="contacted",
            summary=f"Completed reminder: {rem.title}",
            reference_id=rem.id,
        )
    )
    db.commit()
    db.refresh(rem)
    return enrich_reminder(rem, rel, now=now)


@router.delete("/{reminder_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_reminder(
    reminder_id: str,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    rem = (
        db.query(Reminder)
        .filter(Reminder.id == reminder_id, Reminder.owner_id == user.user_id)
        .first()
    )
    if rem is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reminder not found.")
    db.delete(rem)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
