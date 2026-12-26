from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.auth import AuthenticatedUser, get_current_user
from app.database import get_db
from app.models import Memory, TimelineEvent
from app.routers.helpers import enrich_memories_batch, enrich_memory, get_owned_relative, utcnow
from app.schemas import MemoryOut, MemoryUpdateIn

router = APIRouter(prefix="/memories", tags=["Memories & Proposals"])


@router.get("", response_model=list[MemoryOut])
def list_memories(
    response: Response,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    relative_id: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[MemoryOut]:
    q = db.query(Memory).filter(Memory.owner_id == user.user_id)
    if relative_id:
        get_owned_relative(db, user.user_id, relative_id)
        q = q.filter(Memory.relative_id == relative_id)
    if status_filter:
        q = q.filter(Memory.status == status_filter)
    response.headers["X-Total-Count"] = str(q.count())
    rows = q.order_by(Memory.created_at.desc()).offset(offset).limit(limit).all()
    return enrich_memories_batch(db, rows)


@router.patch("/{memory_id}", response_model=MemoryOut)
def update_memory(
    memory_id: str,
    body: MemoryUpdateIn,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> MemoryOut:
    mem = (
        db.query(Memory)
        .filter(Memory.id == memory_id, Memory.owner_id == user.user_id)
        .first()
    )
    if mem is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Memory not found.")

    prev_status = mem.status
    data = body.model_dump(exclude_unset=True)
    if "content" in data and data["content"] is not None:
        mem.content = data["content"].strip()
    if "category" in data and data["category"] is not None:
        mem.category = data["category"]
    if "status" in data and data["status"] is not None:
        mem.status = data["status"]
        mem.reviewed_at = utcnow()
        if mem.status == "approved" and prev_status != "approved":
            db.add(
                TimelineEvent(
                    owner_id=user.user_id,
                    relative_id=mem.relative_id,
                    event_type="memory_approved",
                    summary="Approved a memory.",  # Never copy private text here: it would outlive deletion.
                    reference_id=mem.id,
                )
            )
    db.commit()
    db.refresh(mem)
    return enrich_memory(db, mem)


@router.delete("/{memory_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_memory(
    memory_id: str,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    mem = (
        db.query(Memory)
        .filter(Memory.id == memory_id, Memory.owner_id == user.user_id)
        .first()
    )
    if mem is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Memory not found.")
    # Also clears events written by older versions, which copied the memory text.
    db.query(TimelineEvent).filter(
        TimelineEvent.owner_id == user.user_id, TimelineEvent.reference_id == mem.id
    ).delete(synchronize_session=False)
    db.delete(mem)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
