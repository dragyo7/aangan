from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from app.ai import get_ai_provider
from app.auth import AuthenticatedUser, get_current_user
from app.config import Settings, get_settings
from app.schemas import SynthesizeIn, SynthesizeOut, TranscribeOut, TranslateIn, TranslateOut, VoiceStatusOut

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
    _user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_settings)],
    file: UploadFile = File(...),
    language_code: str | None = Form(default=None),
    consent_given: bool = Form(default=False),
    duration_seconds: float | None = Form(default=None),
) -> TranscribeOut:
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

    audio_bytes = await file.read(settings.max_voice_bytes + 1)
    if not audio_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Audio file is empty.")
    if len(audio_bytes) > settings.max_voice_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Audio file exceeds the 10 MB safety limit.",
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
    _user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> SynthesizeOut:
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
    _user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> TranslateOut:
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
