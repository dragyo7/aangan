from __future__ import annotations

from app.ai.base import AIProvider
from app.ai.fallback import FallbackAIProvider
from app.ai.openai_compat import OpenAICompatibleAIProvider
from app.ai.sarvam import SarvamAIProvider, parse_speaker_overrides
from app.config import Settings, get_settings


def _build_sarvam(cfg: Settings) -> SarvamAIProvider:
    return SarvamAIProvider(
        api_key=cfg.sarvam_api_key.strip(),
        base_url=cfg.sarvam_base_url,
        stt_model=cfg.sarvam_stt_model,
        llm_model=cfg.sarvam_llm_model,
        tts_model=cfg.sarvam_tts_model,
        tts_speaker=cfg.sarvam_tts_speaker,
        tts_speaker_map=parse_speaker_overrides(cfg.sarvam_tts_speakers_json),
        translate_model=cfg.sarvam_translate_model,
        timeout_seconds=cfg.sarvam_timeout_seconds,
        stt_timeout_seconds=cfg.sarvam_stt_timeout_seconds,
        llm_timeout_seconds=cfg.sarvam_llm_timeout_seconds,
        tts_timeout_seconds=cfg.sarvam_tts_timeout_seconds,
        translate_timeout_seconds=cfg.sarvam_translate_timeout_seconds,
        max_retries=cfg.sarvam_max_retries,
        tts_cache_ttl_seconds=cfg.sarvam_tts_cache_ttl_seconds,
    )


def _build_openai_compat(cfg: Settings) -> OpenAICompatibleAIProvider:
    return OpenAICompatibleAIProvider(
        base_url=cfg.openai_compat_base_url,
        model=cfg.openai_compat_model,
        api_key=cfg.openai_compat_api_key,
        timeout_seconds=cfg.openai_compat_timeout_seconds,
    )


def get_ai_provider(settings: Settings | None = None) -> AIProvider:
    cfg = settings or get_settings()
    mode = (cfg.ai_provider or "auto").strip().lower()

    if mode == "fallback":
        return FallbackAIProvider(reason="AI_PROVIDER=fallback is enabled.")
    if mode == "openai_compat" and cfg.openai_compat_configured:
        return _build_openai_compat(cfg)
    if mode == "sarvam" and cfg.sarvam_configured:
        return _build_sarvam(cfg)

    # Default auto routing: Sarvam AI first (full Indic STT/TTS/LLM/Translate),
    # then optional BYO/local OpenAI-compatible LLM (Ollama/Gemini/Groq/OpenRouter),
    # then deterministic offline fallback.
    if cfg.sarvam_configured:
        return _build_sarvam(cfg)
    if cfg.openai_compat_configured:
        return _build_openai_compat(cfg)
    return FallbackAIProvider(
        reason="No AI provider configured (set SARVAM_API_KEY or OPENAI_COMPAT_BASE_URL + OPENAI_COMPAT_MODEL)."
    )
