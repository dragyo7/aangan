from __future__ import annotations

from app.ai.base import AIProvider
from app.ai.fallback import FallbackAIProvider
from app.ai.sarvam import SarvamAIProvider
from app.config import Settings, get_settings


def get_ai_provider(settings: Settings | None = None) -> AIProvider:
    cfg = settings or get_settings()
    if cfg.sarvam_configured:
        return SarvamAIProvider(
            api_key=cfg.sarvam_api_key.strip(),
            base_url=cfg.sarvam_base_url,
            stt_model=cfg.sarvam_stt_model,
            llm_model=cfg.sarvam_llm_model,
            tts_model=cfg.sarvam_tts_model,
            tts_speaker=cfg.sarvam_tts_speaker,
            translate_model=cfg.sarvam_translate_model,
            timeout_seconds=cfg.sarvam_timeout_seconds,
        )
    return FallbackAIProvider(
        reason="SARVAM_API_KEY is not configured in backend environment."
    )
