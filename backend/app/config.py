from __future__ import annotations

import logging
import secrets
from functools import lru_cache
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_logger = logging.getLogger("aangan.config")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env", ".env.local", "../.env.local"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    public_app_url: str = "http://localhost:5173"

    # Database: SQLite for zero-friction local dev/tests; Supabase Postgres in production.
    database_url: str = "sqlite:///./data/aangan.db"

    # Auth: "local" (dev/test only) or "supabase" (server-side Supabase JWT validation)
    auth_mode: str = "local"
    local_jwt_secret: str = ""
    local_jwt_expire_hours: int = 72

    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_jwt_secret: str = ""

    # Sarvam AI (backend only — never leaked to frontend)
    sarvam_api_key: str = ""
    sarvam_base_url: str = "https://api.sarvam.ai"
    sarvam_stt_model: str = "saaras:v4"
    sarvam_llm_model: str = "sarvam-105b"
    sarvam_tts_model: str = "bulbul:v4-flash"
    sarvam_tts_speaker: str = "kavya_hi_conversational"
    sarvam_tts_speakers_json: str = ""  # Optional JSON map: {"mr-IN": "<verified_v4_persona>", ...}
    sarvam_translate_model: str = "sarvam-translate:v1"
    sarvam_timeout_seconds: float = 25.0  # Legacy fallback upper bound
    sarvam_stt_timeout_seconds: float = 15.0
    sarvam_llm_timeout_seconds: float = 12.0
    sarvam_tts_timeout_seconds: float = 10.0
    sarvam_translate_timeout_seconds: float = 10.0
    sarvam_max_retries: int = 1
    sarvam_tts_cache_ttl_seconds: int = 86400

    # Optional open/BYO LLM provider (Ollama, Gemini OpenAI-compat, Groq, OpenRouter, vLLM)
    ai_provider: str = "auto"  # "auto" | "sarvam" | "openai_compat" | "fallback"
    openai_compat_base_url: str = ""
    openai_compat_api_key: str = ""
    openai_compat_model: str = ""
    openai_compat_timeout_seconds: float = 20.0

    # MVP voice cap (seconds)
    max_voice_duration_seconds: float = 30.0
    max_voice_bytes: int = 10 * 1024 * 1024  # 10 MB

    @model_validator(mode="after")
    def validate_security_invariants(self) -> "Settings":
        if self.app_env.lower() == "production" and self.auth_mode.lower() == "local":
            raise ValueError(
                "AUTH_MODE=local is forbidden when APP_ENV=production. Use AUTH_MODE=supabase."
            )
        if not self.local_jwt_secret:
            # Ephemeral strong secret for local dev when none is configured in .env.
            self.local_jwt_secret = secrets.token_urlsafe(48)
            if self.auth_mode.lower() == "local":
                _logger.warning(
                    "LOCAL_JWT_SECRET not set; using ephemeral secret. Local sessions will reset on restart."
                )
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def sarvam_configured(self) -> bool:
        return bool(self.sarvam_api_key.strip())

    @property
    def openai_compat_configured(self) -> bool:
        return bool(self.openai_compat_base_url.strip() and self.openai_compat_model.strip())

    @property
    def supabase_configured(self) -> bool:
        return bool(self.supabase_url.strip() and self.supabase_anon_key.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()
