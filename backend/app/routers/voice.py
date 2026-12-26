from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from app.ai import get_ai_provider
from app.ai.audio import inspect_audio
from app.auth import AuthenticatedUser, get_current_user
from app.config import Settings, get_settings
from app.schemas import SynthesizeIn, SynthesizeOut, TranscribeOut, TranslateIn, TranslateOut, VoiceStatusOut
from app.security import rate_limiter

_ALLOWED_AUDIO_MIME_PREFIXES = (
    "audio/webm",
    "audio/wav",
    "audio/x-wav",
    "audio/wave",
    "audio/mpeg",
    "audio/mp3",
    "audio/mp4",
    "audio/m4a",
    "audio/ogg",
    "audio/aac",
    "audio/flac",
    "application/octet-stream",
)

router = APIRouter(prefix="/voice", tags=["Voice & Sarvam AI"])


@router.get("/status", response_model=VoiceStatusOut)
def voice_status(
    _user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> VoiceStatusOut:
    mode = (settings.ai_provider or "auto").strip().lower()
    if mode == "fallback":
        active = "fallback"
        msg = "Offline fallback mode is explicitly enabled (AI_PROVIDER=fallback)."
    elif mode == "openai_compat" and settings.openai_compat_configured:
        active = f"openai-compat:{settings.openai_compat_model}"
        msg = f"OpenAI-compatible LLM ({settings.openai_compat_model}) is active for memories, starters, and translation."
    elif settings.sarvam_configured and mode != "openai_compat":
        active = "sarvam"
        msg = "Sarvam AI is connected on the backend."
    elif settings.openai_compat_configured:
        active = f"openai-compat:{settings.openai_compat_model}"
        msg = f"OpenAI-compatible LLM ({settings.openai_compat_model}) is active for memories, starters, and translation."
    else:
        active = "fallback"
        msg = "No external AI key configured. Typing, grounded draft memories, and browser speech fallback remain active."
    return VoiceStatusOut(
        sarvam_configured=settings.sarvam_configured,
        openai_compat_configured=settings.openai_compat_configured,
        active_provider=active,
        stt_model=settings.sarvam_stt_model,
        llm_model=settings.openai_compat_model if active.startswith("openai-compat:") else settings.sarvam_llm_model,
        tts_model=settings.sarvam_tts_model,
        translate_model=settings.sarvam_translate_model,
        max_duration_seconds=settings.max_voice_duration_seconds,
        message=msg,
    )


@router.post("/transcribe", response_model=TranscribeOut)
async def transcribe_voice_note(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_settings)],
    file: UploadFile = File(...),
    language_code: str | None = Form(default=None),
    consent_given: bool = Form(default=False),
    duration_seconds: float | None = Form(default=None),
) -> TranscribeOut:
    rate_limiter.check(f"voice:stt:{user.user_id}", limit=3 if user.is_anonymous else 12, window_seconds=60)
    if not consent_given:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit recording consent is required before sending audio for transcription.",
        )
    if duration_seconds is not None and duration_seconds > settings.max_voice_duration_seconds + 0.5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Voice clips must be {int(settings.max_voice_duration_seconds)} seconds or shorter.",
        )

    content_type = (file.content_type or "audio/webm").split(";", 1)[0].strip().lower()
    if content_type not in _ALLOWED_AUDIO_MIME_PREFIXES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Unsupported audio format. Please record a standard audio clip or type your note.",
        )

    audio_bytes = await file.read(settings.max_voice_bytes + 1)
    if not audio_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Audio file is empty.")
    if len(audio_bytes) > settings.max_voice_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Audio file exceeds the 10 MB safety limit.",
        )

    inspection = inspect_audio(audio_bytes)
    if inspection.detected_format is None:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Unrecognized or unsupported audio container. Please record a standard audio clip or type your note.",
        )
    if (
        inspection.duration_verified
        and inspection.duration_seconds is not None
        and inspection.duration_seconds > settings.max_voice_duration_seconds + 0.5
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Voice clips must be {int(settings.max_voice_duration_seconds)} seconds or shorter "
                f"(detected {inspection.duration_seconds:.1f}s)."
            ),
        )

    # R-01: cap unverified-duration uploads (e.g., streaming WebM/FLAC/AAC/frag-MP4) at 1 MB
    # (~2 min max at 64 kbps Opus; still 2x–8x headroom over typical 30s mobile clips).
    _MAX_UNVERIFIED_BYTES = 1 * 1024 * 1024
    if not inspection.duration_verified and len(audio_bytes) > _MAX_UNVERIFIED_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not verify duration for this large audio clip (>1 MB). Please record a shorter clip (<=30s) or upload WAV/M4A.",
        )

    provider = get_ai_provider(settings)
    result = await provider.transcribe_audio(
        audio_bytes=audio_bytes,
        filename=file.filename or "note.webm",
        content_type=file.content_type or "audio/webm",
        language_code=language_code,
    )
    return TranscribeOut(
        available=result.available,
        transcript=result.transcript,
        language_code=result.language_code,
        provider=result.provider,
        notice=result.notice,
    )


@router.post("/synthesize", response_model=SynthesizeOut)
async def synthesize_text_to_speech(
    body: SynthesizeIn,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> SynthesizeOut:
    rate_limiter.check(f"voice:tts:{user.user_id}", limit=5 if user.is_anonymous else 15, window_seconds=60)
    provider = get_ai_provider(settings)
    result = await provider.synthesize_speech(
        text=body.text,
        language_code=body.language_code,
        speaker=body.speaker,
        cache_scope=f"owner:{user.user_id}",
    )
    return SynthesizeOut(
        available=result.available,
        audio_base64=result.audio_base64,
        mime_type=result.mime_type,
        provider=result.provider,
        notice=result.notice,
    )


@router.post("/translate", response_model=TranslateOut)
async def translate_text(
    body: TranslateIn,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> TranslateOut:
    rate_limiter.check(f"voice:translate:{user.user_id}", limit=5 if user.is_anonymous else 20, window_seconds=60)
    provider = get_ai_provider(settings)
    result = await provider.translate_text(
        text=body.text,
        source_language_code=body.source_language_code,
        target_language_code=body.target_language_code,
    )
    return TranslateOut(
        available=result.available,
        translated_text=result.translated_text,
        source_language_code=result.source_language_code,
        provider=result.provider,
        notice=result.notice,
    )
