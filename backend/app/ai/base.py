from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Literal

MemoryCategory = Literal["health", "interest", "milestone", "preference", "family", "life_update", "followup"]


@dataclass(frozen=True)
class ProposedMemoryDTO:
    content: str
    category: MemoryCategory = "life_update"
    confidence_note: str | None = None


@dataclass(frozen=True)
class MemoryExtractionResult:
    provider: str
    is_ai_generated: bool
    proposals: list[ProposedMemoryDTO] = field(default_factory=list)
    notice: str | None = None


@dataclass(frozen=True)
class ProposedStarterDTO:
    text: str
    basis: str


@dataclass(frozen=True)
class StarterGenerationResult:
    provider: str
    is_ai_generated: bool
    starters: list[ProposedStarterDTO] = field(default_factory=list)
    notice: str | None = None


@dataclass(frozen=True)
class TranscriptionResult:
    available: bool
    provider: str
    transcript: str | None = None
    language_code: str | None = None
    notice: str | None = None


@dataclass(frozen=True)
class SynthesisResult:
    available: bool
    provider: str
    audio_base64: str | None = None
    mime_type: str = "audio/wav"
    notice: str | None = None


@dataclass(frozen=True)
class TranslationResult:
    available: bool
    provider: str
    translated_text: str | None = None
    source_language_code: str | None = None
    notice: str | None = None


class AIProvider(ABC):
    """Provider-independent interface for Aangan AI & voice capabilities."""

    @abstractmethod
    async def transcribe_audio(
        self,
        audio_bytes: bytes,
        filename: str,
        content_type: str,
        language_code: str | None = None,
    ) -> TranscriptionResult: ...

    @abstractmethod
    async def extract_memories(
        self,
        relative_name: str,
        relationship_label: str | None,
        note_text: str,
    ) -> MemoryExtractionResult: ...

    @abstractmethod
    async def generate_conversation_starters(
        self,
        relative_name: str,
        relationship_label: str | None,
        approved_memories: list[str],
        upcoming_dates: list[str],
        recent_note_summaries: list[str],
    ) -> StarterGenerationResult: ...

    @abstractmethod
    async def synthesize_speech(
        self,
        text: str,
        language_code: str,
        speaker: str | None = None,
        cache_scope: str | None = None,
    ) -> SynthesisResult: ...

    @abstractmethod
    async def translate_text(
        self,
        text: str,
        source_language_code: str,
        target_language_code: str,
    ) -> TranslationResult: ...
