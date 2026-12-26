from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.auth import (
    AuthenticatedUser,
    create_hs256_jwt,
    ensure_family_space,
    get_current_user,
    hash_password,
    revoke_local_token,
    verify_password,
)
from app.security import client_ip, rate_limiter
from app.config import Settings, get_settings
from app.database import get_db
from app.models import (
    CalendarFeed,
    ConversationNote,
    ElderLink,
    ElderResponse,
    FamilySpace,
    ImportantDate,
    LocalUser,
    Memory,
    RelationshipEdge,
    Relative,
    Reminder,
    TimelineEvent,
)
from app.schemas import (
    AuthConfigOut,
    AuthSessionOut,
    FamilySpaceOut,
    LoginIn,
    OnboardingUpdateIn,
    RegisterIn,
    UserMeOut,
)

logger = logging.getLogger("aangan.auth")

router = APIRouter(prefix="/auth", tags=["Auth & Onboarding"])


@router.get("/config", response_model=AuthConfigOut)
def get_auth_config(settings: Annotated[Settings, Depends(get_settings)]) -> AuthConfigOut:
    return AuthConfigOut(
        auth_mode=settings.auth_mode,
        supabase_url=settings.supabase_url if settings.auth_mode == "supabase" else None,
        supabase_anon_key=settings.supabase_anon_key if settings.auth_mode == "supabase" else None,
        sarvam_configured=settings.sarvam_configured,
        sarvam_models={
            "stt": settings.sarvam_stt_model,
            "llm": settings.sarvam_llm_model,
            "tts": settings.sarvam_tts_model,
            "translate": settings.sarvam_translate_model,
        },
    )


@router.post("/register", response_model=AuthSessionOut, status_code=status.HTTP_201_CREATED)
def register(
    body: RegisterIn,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AuthSessionOut:
    rate_limiter.check(f"auth:register:{client_ip(request)}", limit=20, window_seconds=60)
    if settings.auth_mode.lower() != "local":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Account registration is handled by Supabase Auth in supabase mode.",
        )
    email = body.email.strip().lower()
    if "@" not in email or "." not in email.split("@", 1)[-1]:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Please enter a valid email address.")
    if db.query(LocalUser).filter(LocalUser.email == email).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")

    user = LocalUser(email=email, password_hash=hash_password(body.password))
    db.add(user)
    db.flush()

    space = FamilySpace(
        owner_id=user.id,
        display_name=body.display_name.strip(),
        family_name=body.family_name.strip(),
        preferred_language=body.preferred_language,
        onboarding_completed=False,
    )
    db.add(space)

    # Create the owner's "Self" anchor node in the family tree.
    self_rel = Relative(
        owner_id=user.id,
        full_name=body.display_name.strip(),
        is_self=True,
        gender="unspecified",
        relationship_label="Self",
        preferred_language=body.preferred_language,
    )
    db.add(self_rel)
    db.commit()
    db.refresh(space)

    token = create_hs256_jwt(
        {"sub": user.id, "email": user.email},
        settings.local_jwt_secret,
        settings.local_jwt_expire_hours,
    )
    return AuthSessionOut(
        access_token=token,
        user_id=user.id,
        email=user.email,
        family_space=FamilySpaceOut.model_validate(space),
    )


@router.post("/login", response_model=AuthSessionOut)
def login(
    body: LoginIn,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AuthSessionOut:
    rate_limiter.check(f"auth:login:{client_ip(request)}", limit=20, window_seconds=60)
    if settings.auth_mode.lower() != "local":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Sign-in is handled by Supabase Auth in supabase mode.",
        )
    email = body.email.strip().lower()
    user = db.query(LocalUser).filter(LocalUser.email == email).first()
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password.")

    space = ensure_family_space(db, user.id, display_name=email.split("@")[0].title())
    token = create_hs256_jwt(
        {"sub": user.id, "email": user.email},
        settings.local_jwt_secret,
        settings.local_jwt_expire_hours,
    )
    return AuthSessionOut(
        access_token=token,
        user_id=user.id,
        email=user.email,
        family_space=FamilySpaceOut.model_validate(space),
    )


@router.post("/logout")
def logout(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, str]:
    if settings.auth_mode.lower() == "local":
        revoke_local_token(db, user.jti, user.exp)
    return {"status": "signed_out"}


@router.get("/me", response_model=UserMeOut)
def get_me(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> UserMeOut:
    default_name = (user.email or "Family Member").split("@")[0].title()
    space = ensure_family_space(
        db,
        user.user_id,
        display_name=user.profile.get("display_name", default_name),
        family_name=user.profile.get("family_name", "Our Aangan"),
        preferred_language=user.profile.get("preferred_language", "en-IN"),
    )
    # Serialise parallel first requests so only one Self node is created (no-op on SQLite).
    db.query(FamilySpace.id).filter(FamilySpace.id == space.id).with_for_update().first()

    # Ensure a self node exists for Supabase-provisioned accounts as well.
    self_rel = db.query(Relative).filter(Relative.owner_id == user.user_id, Relative.is_self == True).first()  # noqa: E712
    if self_rel is None:
        db.add(
            Relative(
                owner_id=user.user_id,
                full_name=space.display_name,
                is_self=True,
                gender="unspecified",
                relationship_label="Self",
                preferred_language=space.preferred_language,
            )
        )
    db.commit()

    return UserMeOut(
        user_id=user.user_id,
        email=user.email,
        family_space=FamilySpaceOut.model_validate(space),
    )


@router.patch("/onboarding", response_model=FamilySpaceOut)
def update_onboarding(
    body: OnboardingUpdateIn,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> FamilySpaceOut:
    space = ensure_family_space(db, user.user_id, display_name=body.display_name or "Me")
    if body.display_name is not None:
        space.display_name = body.display_name.strip()
        self_rel = db.query(Relative).filter(Relative.owner_id == user.user_id, Relative.is_self == True).first()  # noqa: E712
        if self_rel is not None:
            self_rel.full_name = space.display_name
    if body.family_name is not None:
        space.family_name = body.family_name.strip()
    if body.preferred_language is not None:
        space.preferred_language = body.preferred_language
    if body.onboarding_completed is not None:
        space.onboarding_completed = body.onboarding_completed
    db.commit()
    db.refresh(space)
    return FamilySpaceOut.model_validate(space)


@router.get("/export")
def export_my_data(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, object]:
    """Export all family data owned by the authenticated user (no hashes or auth secrets)."""
    rate_limiter.check(f"auth:export:{user.user_id}", limit=5, window_seconds=60)
    uid = user.user_id
    space = db.query(FamilySpace).filter(FamilySpace.owner_id == uid).first()
    relatives = db.query(Relative).filter(Relative.owner_id == uid).all()
    edges = db.query(RelationshipEdge).filter(RelationshipEdge.owner_id == uid).all()
    dates = db.query(ImportantDate).filter(ImportantDate.owner_id == uid).all()
    reminders = db.query(Reminder).filter(Reminder.owner_id == uid).all()
    notes = db.query(ConversationNote).filter(ConversationNote.owner_id == uid).all()
    memories = db.query(Memory).filter(Memory.owner_id == uid).all()
    timeline = db.query(TimelineEvent).filter(TimelineEvent.owner_id == uid).all()
    elder_links = db.query(ElderLink).filter(ElderLink.owner_id == uid).all()
    elder_responses = db.query(ElderResponse).filter(ElderResponse.owner_id == uid).all()

    return {
        "schema_version": "1.0",
        "account_email": user.email,
        "family_space": (
            {
                "display_name": space.display_name,
                "family_name": space.family_name,
                "preferred_language": space.preferred_language,
                "onboarding_completed": space.onboarding_completed,
            }
            if space
            else None
        ),
        "relatives": [
            {
                "id": r.id,
                "full_name": r.full_name,
                "nickname": r.nickname,
                "is_self": r.is_self,
                "gender": r.gender,
                "relationship_label": r.relationship_label,
                "relationship_override": r.relationship_override,
                "birth_date": r.birth_date.isoformat() if r.birth_date else None,
                "preferred_language": r.preferred_language,
                "phone": r.phone,
                "email": r.email,
                "city": r.city,
                "notes": r.notes,
                "last_contacted_at": r.last_contacted_at.isoformat() if r.last_contacted_at else None,
            }
            for r in relatives
        ],
        "relationships": [
            {
                "id": e.id,
                "from_relative_id": e.from_relative_id,
                "to_relative_id": e.to_relative_id,
                "relation_type": e.relation_type,
                "label_override": e.label_override,
                "notes": e.notes,
            }
            for e in edges
        ],
        "important_dates": [
            {
                "id": d.id,
                "relative_id": d.relative_id,
                "title": d.title,
                "date_value": d.date_value.isoformat(),
                "is_recurring_yearly": d.is_recurring_yearly,
                "notes": d.notes,
            }
            for d in dates
        ],
        "reminders": [
            {
                "id": rm.id,
                "relative_id": rm.relative_id,
                "title": rm.title,
                "context_note": rm.context_note,
                "cadence": rm.cadence,
                "next_due_at": rm.next_due_at.isoformat(),
                "last_completed_at": rm.last_completed_at.isoformat() if rm.last_completed_at else None,
                "is_paused": rm.is_paused,
            }
            for rm in reminders
        ],
        "conversation_notes": [
            {
                "id": n.id,
                "relative_id": n.relative_id,
                "content": n.content,
                "original_transcript": n.original_transcript,
                "source": n.source,
                "language_code": n.language_code,
                "voice_duration_seconds": n.voice_duration_seconds,
                "recording_consent_given": n.recording_consent_given,
                "transcription_provider": n.transcription_provider,
                "created_at": n.created_at.isoformat(),
            }
            for n in notes
        ],
        "memories": [
            {
                "id": m.id,
                "relative_id": m.relative_id,
                "source_note_id": m.source_note_id,
                "content": m.content,
                "category": m.category,
                "status": m.status,
                "is_ai_generated": m.is_ai_generated,
                "provider": m.provider,
                "confidence_note": m.confidence_note,
                "reviewed_at": m.reviewed_at.isoformat() if m.reviewed_at else None,
            }
            for m in memories
        ],
        "timeline_events": [
            {
                "id": ev.id,
                "relative_id": ev.relative_id,
                "event_type": ev.event_type,
                "summary": ev.summary,
                "created_at": ev.created_at.isoformat(),
            }
            for ev in timeline
        ],
        "elder_links": [
            {
                "id": lnk.id,
                "relative_id": lnk.relative_id,
                "display_message": lnk.display_message,
                "language_code": lnk.language_code,
                "sender_display_name": lnk.sender_display_name,
                "expires_at": lnk.expires_at.isoformat(),
                "revoked_at": lnk.revoked_at.isoformat() if lnk.revoked_at else None,
                "last_accessed_at": lnk.last_accessed_at.isoformat() if lnk.last_accessed_at else None,
                "created_at": lnk.created_at.isoformat(),
            }
            for lnk in elder_links
        ],
        "elder_responses": [
            {
                "id": er.id,
                "elder_link_id": er.elder_link_id,
                "relative_id": er.relative_id,
                "response_type": er.response_type,
                "message": er.message,
                "created_at": er.created_at.isoformat(),
            }
            for er in elder_responses
        ],
    }


def _delete_supabase_identity(db: Session, user_id: str) -> bool:
    """Remove the login row itself. Needs the backend's own database role; no service key involved."""
    if db.get_bind().dialect.name != "postgresql":
        return False
    try:
        result = db.execute(text("delete from auth.users where id = cast(:uid as uuid)"), {"uid": user_id})
        db.commit()
        return bool(result.rowcount)
    except SQLAlchemyError as exc:
        db.rollback()
        logger.warning("Could not delete login identity: %s", type(exc).__name__)
        return False


@router.delete("/me")
def delete_my_data(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, str]:
    """Permanently delete all family data owned by the authenticated user."""
    from app.ai.tts_cache import tts_cache

    uid = user.user_id
    # Evict any cached TTS audio scoped to this user or their elder links before deleting rows.
    elder_link_ids = [
        row[0] for row in db.query(ElderLink.id).filter(ElderLink.owner_id == uid).all()
    ]
    tts_cache.evict_scope(f"owner:{uid}")
    for link_id in elder_link_ids:
        tts_cache.evict_scope(f"elder_link:{link_id}")

    # Delete child-to-parent explicitly so deletion is deterministic on both SQLite and PostgreSQL.
    for model in (
        CalendarFeed,
        ElderResponse,
        ElderLink,
        TimelineEvent,
        Memory,
        ConversationNote,
        Reminder,
        ImportantDate,
        RelationshipEdge,
        Relative,
        FamilySpace,
    ):
        db.query(model).filter(model.owner_id == uid).delete(synchronize_session=False)

    if settings.auth_mode.lower() == "local":
        db.query(LocalUser).filter(LocalUser.id == uid).delete(synchronize_session=False)
        db.commit()
        return {
            "status": "deleted",
            "message": "Your account and all family data have been permanently deleted.",
        }

    db.commit()
    if _delete_supabase_identity(db, uid):
        return {
            "status": "deleted",
            "message": "Your account and all family data have been permanently deleted.",
        }
    return {
        "status": "deleted",
        "message": (
            "All your Aangan family data has been permanently deleted from our database. "
            "If you also want to remove your login identity, contact support or delete it in your auth provider."
        ),
    }
