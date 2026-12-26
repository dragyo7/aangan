from __future__ import annotations

import secrets
from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.ai import get_ai_provider
from app.ai.audio import inspect_audio
from app.ai.safety import redact_sensitive_sentences
from app.ai.tts_cache import tts_cache
from app.auth import AuthenticatedUser, ensure_family_space, get_current_user, hash_elder_token
from app.config import Settings, get_settings
from app.database import get_db
from app.models import ElderLink, ElderResponse, Relative, TimelineEvent
from app.routers.helpers import clip_summary, get_owned_relative, utcnow
from app.security import client_ip, rate_limiter
from app.schemas import (
    ElderLinkCreatedOut,
    ElderLinkCreateIn,
    ElderLinkOut,
    ElderResponseOut,
    PublicElderReplyIn,
    PublicElderTtsIn,
    PublicElderViewOut,
    SynthesizeOut,
    TranscribeOut,
)
from app.services.reminders import ensure_utc

MAX_REPLIES_PER_LINK = 25

router = APIRouter(prefix="/elder-links", tags=["Elder Links"])


def _to_link_out(link: ElderLink, rel_name: str | None = None) -> ElderLinkOut:
    now = utcnow()
    expires = ensure_utc(link.expires_at)
    is_active = link.revoked_at is None and expires > now
    return ElderLinkOut(
        id=link.id,
        relative_id=link.relative_id,
        relative_name=rel_name,
        display_message=link.display_message,
        language_code=link.language_code,
        sender_display_name=link.sender_display_name,
        expires_at=expires,
        revoked_at=ensure_utc(link.revoked_at) if link.revoked_at else None,
        last_accessed_at=ensure_utc(link.last_accessed_at) if link.last_accessed_at else None,
        created_at=ensure_utc(link.created_at),
        is_active=is_active,
        responses=[
            ElderResponseOut(
                id=r.id,
                response_type=r.response_type,  # type: ignore[arg-type]
                message=r.message,
                created_at=ensure_utc(r.created_at),
            )
            for r in sorted(link.responses, key=lambda x: ensure_utc(x.created_at), reverse=True)
        ],
    )


def _get_active_public_link(db: Session, token: str) -> tuple[ElderLink, Relative]:
    cleaned = token.strip()
    if len(cleaned) < 20 or len(cleaned) > 128:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="This link is invalid or has been removed.")
    token_hash = hash_elder_token(cleaned)
    link = db.query(ElderLink).filter(ElderLink.token_hash == token_hash).first()
    if link is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="This link is invalid or has been removed.")
    if link.revoked_at is not None:
        raise HTTPException(status_code=status.HTTP_410_GONE, detail="This link has been revoked by the family member.")
    if ensure_utc(link.expires_at) <= utcnow():
        raise HTTPException(status_code=status.HTTP_410_GONE, detail="This link has expired. Please ask your family member for a new one.")
    rel = db.query(Relative).filter(Relative.id == link.relative_id).first()
    if rel is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="This link is no longer available.")
    return link, rel


@router.get("", response_model=list[ElderLinkOut])
def list_elder_links(
    response: Response,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    relative_id: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[ElderLinkOut]:
    q = db.query(ElderLink).filter(ElderLink.owner_id == user.user_id)
    if relative_id:
        get_owned_relative(db, user.user_id, relative_id)
        q = q.filter(ElderLink.relative_id == relative_id)
    response.headers["X-Total-Count"] = str(q.count())
    links = q.order_by(ElderLink.created_at.desc()).offset(offset).limit(limit).all()
    rels = {r.id: r.full_name for r in db.query(Relative).filter(Relative.owner_id == user.user_id).all()}
    return [_to_link_out(lnk, rels.get(lnk.relative_id)) for lnk in links]


@router.post("", response_model=ElderLinkCreatedOut, status_code=status.HTTP_201_CREATED)
def create_elder_link(
    body: ElderLinkCreateIn,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ElderLinkCreatedOut:
    rel = get_owned_relative(db, user.user_id, body.relative_id)
    space = ensure_family_space(db, user.user_id, display_name="Your family")

    raw_token = secrets.token_urlsafe(32)
    expires_at = utcnow() + timedelta(hours=body.expires_in_hours)

    link = ElderLink(
        owner_id=user.user_id,
        relative_id=rel.id,
        token_hash=hash_elder_token(raw_token),
        display_message=body.display_message.strip(),
        language_code=body.language_code,
        sender_display_name=space.display_name,
        expires_at=expires_at,
    )
    db.add(link)
    db.commit()
    db.refresh(link)

    share_url = f"{settings.public_app_url.rstrip('/')}/elder/{raw_token}"
    return ElderLinkCreatedOut(
        link=_to_link_out(link, rel.full_name),
        share_token=raw_token,
        share_url=share_url,
    )


@router.post("/{link_id}/revoke", response_model=ElderLinkOut)
def revoke_elder_link(
    link_id: str,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ElderLinkOut:
    link = (
        db.query(ElderLink)
        .filter(ElderLink.id == link_id, ElderLink.owner_id == user.user_id)
        .first()
    )
    if link is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Elder link not found.")
    link.revoked_at = utcnow()
    db.commit()
    db.refresh(link)
    tts_cache.evict_scope(f"elder_link:{link.id}")
    rel = db.query(Relative).filter(Relative.id == link.relative_id).first()
    return _to_link_out(link, rel.full_name if rel else None)


# ── Public Scoped Elder Endpoints (NO private notes or family graph exposed) ─
@router.get("/public/{token}", response_model=PublicElderViewOut)
def public_view_elder_link(
    token: str,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> PublicElderViewOut:
    rate_limiter.check(f"elder:view:{client_ip(request)}", limit=30, window_seconds=60)
    link, rel = _get_active_public_link(db, token)
    link.last_accessed_at = utcnow()
    db.commit()

    # Deliberately expose ONLY the greeting, first name, and sender display name.
    first_name = (rel.nickname or rel.full_name.split()[0]).strip()
    return PublicElderViewOut(
        relative_first_name=first_name,
        sender_display_name=link.sender_display_name,
        display_message=link.display_message,
        language_code=link.language_code,
        expires_at=ensure_utc(link.expires_at),
        sarvam_tts_available=settings.sarvam_configured,
    )


@router.post("/public/{token}/reply", response_model=ElderResponseOut, status_code=status.HTTP_201_CREATED)
def public_submit_elder_reply(
    token: str,
    body: PublicElderReplyIn,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> ElderResponseOut:
    rate_limiter.check(f"elder:reply:{client_ip(request)}", limit=10, window_seconds=60)
    link, rel = _get_active_public_link(db, token)
    existing_replies = db.query(ElderResponse).filter(ElderResponse.elder_link_id == link.id).count()
    if existing_replies >= MAX_REPLIES_PER_LINK:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="This link has reached its reply limit. Please call your family directly.",
        )
    if body.response_type == "message" and not (body.message and body.message.strip()):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Please enter a short message or tap a quick button.")

    resp_labels = {
        "doing_well": "I am doing well!",
        "call_me": "Please call me when free.",
        "thinking_of_you": "Thinking of you too!",
        "message": body.message.strip() if body.message else "",
    }
    resp = ElderResponse(
        owner_id=link.owner_id,
        elder_link_id=link.id,
        relative_id=rel.id,
        response_type=body.response_type,
        message=body.message.strip() if body.message else resp_labels.get(body.response_type),
    )
    db.add(resp)
    db.add(
        TimelineEvent(
            owner_id=link.owner_id,
            relative_id=rel.id,
            event_type="elder_replied",
            # timeline_events.summary is capped at 400 chars in Postgres; the full reply lives in elder_responses.
            summary=clip_summary(f"{rel.full_name} replied: \"{resp.message or body.response_type}\""),
            reference_id=link.id,
        )
    )
    db.commit()
    db.refresh(resp)
    return ElderResponseOut(
        id=resp.id,
        response_type=resp.response_type,  # type: ignore[arg-type]
        message=resp.message,
        created_at=ensure_utc(resp.created_at),
    )


@router.post("/public/{token}/tts", response_model=SynthesizeOut)
async def public_elder_tts(
    token: str,
    body: PublicElderTtsIn,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> SynthesizeOut:
    rate_limiter.check(f"elder:tts:{client_ip(request)}", limit=6, window_seconds=60)
    link, _rel = _get_active_public_link(db, token)
    provider = get_ai_provider(settings)
    # Synthesize ONLY the message explicitly written for this elder link, scoped strictly to link.id.
    result = await provider.synthesize_speech(
        text=link.display_message,
        language_code=body.language_code or link.language_code,
        cache_scope=f"elder_link:{link.id}",
    )
    return SynthesizeOut(
        available=result.available,
        audio_base64=result.audio_base64,
        mime_type=result.mime_type,
        provider=result.provider,
        notice=result.notice,
    )


_ELDER_STT_MAX_SECONDS = 15.0
_ELDER_STT_MAX_BYTES = 3 * 1024 * 1024
_ELDER_STT_MAX_UNVERIFIED_BYTES = 512 * 1024
_ELDER_ALLOWED_MIME = {
    "audio/webm", "audio/wav", "audio/x-wav", "audio/wave",
    "audio/mpeg", "audio/mp3", "audio/mp4", "audio/m4a",
    "audio/ogg", "audio/aac", "audio/flac", "application/octet-stream",
}


@router.post("/public/{token}/transcribe", response_model=TranscribeOut)
async def public_elder_transcribe_reply(
    token: str,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
    file: UploadFile = File(...),
    consent_given: bool = Form(default=False),
) -> TranscribeOut:
    """Ephemeral, consented <=15s voice-to-text reply transcription (RAM-only, zero audio stored)."""
    rate_limiter.check(f"elder:stt:{client_ip(request)}", limit=5, window_seconds=60)
    link, _rel = _get_active_public_link(db, token)
    if not consent_given:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please confirm you agree to transcribe this short voice reply.",
        )

    content_type = (file.content_type or "audio/webm").split(";", 1)[0].strip().lower()
    if content_type not in _ELDER_ALLOWED_MIME:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Unsupported audio format. Please try again or tap a quick reply button.",
        )

    audio_bytes = await file.read(_ELDER_STT_MAX_BYTES + 1)
    if not audio_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Voice clip is empty.")
    if len(audio_bytes) > _ELDER_STT_MAX_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Voice reply is too large. Please record 15 seconds or less.",
        )

    inspection = inspect_audio(audio_bytes)
    if inspection.detected_format is None:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Could not recognize audio format. Please try again or tap a quick reply button.",
        )
    if (
        inspection.duration_verified
        and inspection.duration_seconds is not None
        and inspection.duration_seconds > _ELDER_STT_MAX_SECONDS + 0.5
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Voice replies are capped at 15 seconds. Please record a shorter message.",
        )
    if not inspection.duration_verified and len(audio_bytes) > _ELDER_STT_MAX_UNVERIFIED_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not verify clip length for this large upload. Please record 15 seconds or less.",
        )

    provider = get_ai_provider(settings)
    result = await provider.transcribe_audio(
        audio_bytes=audio_bytes,
        filename=file.filename or "elder-reply.webm",
        content_type=file.content_type or "audio/webm",
        language_code=link.language_code,
    )
    safe_transcript = redact_sensitive_sentences(result.transcript) if result.transcript else result.transcript
    return TranscribeOut(
        available=result.available,
        transcript=safe_transcript,
        language_code=result.language_code,
        provider=result.provider,
        notice=result.notice,
    )
