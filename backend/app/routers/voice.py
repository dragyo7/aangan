from __future__ import annotations

import io
import wave
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from app.ai import get_ai_provider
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


def _inspect_wav_duration_seconds(audio_bytes: bytes) -> float | None:
    """Best-effort server-side WAV duration check (does not trust client duration)."""
    if len(audio_bytes) < 44 or audio_bytes[:4] != b"RIFF" or audio_bytes[8:12] != b"WAVE":
        return None
    try:
        with wave.open(io.BytesIO(audio_bytes), "rb") as wf:
            rate = wf.getframerate()
            if rate <= 0:
                return None
            return wf.getnframes() / float(rate)
    except Exception:
        return None

router = APIRouter(prefix="/voice", tags=["Voice & Sarvam AI"])


@router.get("/status", response_model=VoiceStatusOut)
def voice_status(
    _user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> VoiceStatusOut:
    return VoiceStatusOut(
        sarvam_configured=settings.sarvam_configured,
        stt_model=settings.sarvam_stt_model,
        llm_model=settings.sarvam_llm_model,
        tts_model=settings.sarvam_tts_model,
        translate_model=settings.sarvam_translate_model,
        max_duration_seconds=settings.max_voice_duration_seconds,
        message=(
            "Sarvam AI is connected on the backend."
            if settings.sarvam_configured
            else "SARVAM_API_KEY is not configured. Typing, grounded draft memories, and browser speech fallback remain active."
        ),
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
    rate_limiter.check(f"voice:stt:{user.user_id}", limit=12, window_seconds=60)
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

    server_wav_duration = _inspect_wav_duration_seconds(audio_bytes)
    if server_wav_duration is not None and server_wav_duration > settings.max_voice_duration_seconds + 0.5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Voice clips must be {int(settings.max_voice_duration_seconds)} seconds or shorter (detected {server_wav_duration:.1f}s).",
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
    rate_limiter.check(f"voice:tts:{user.user_id}", limit=15, window_seconds=60)
    provider = get_ai_provider(settings)
    result = await provider.synthesize_speech(
        text=body.text,
        language_code=body.language_code,
        speaker=body.speaker,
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
    rate_limiter.check(f"voice:translate:{user.user_id}", limit=20, window_seconds=60)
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
