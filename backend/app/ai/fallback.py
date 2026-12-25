"""Transparent, grounded offline fallback adapter.

Used ONLY when SARVAM_API_KEY is missing or the Sarvam API fails/times out.
Never fabricates facts and never claims to be an AI model output.
"""

from __future__ import annotations

import re

from app.ai.base import (
    AIProvider,
    MemoryCategory,
    MemoryExtractionResult,
    ProposedMemoryDTO,
    ProposedStarterDTO,
    StarterGenerationResult,
    SynthesisResult,
    TranscriptionResult,
    TranslationResult,
)

_CATEGORY_RULES: list[tuple[MemoryCategory, tuple[str, ...]]] = [
    ("health", ("surgery", "doctor", "hospital", "medicine", "recover", "pain", "checkup", "knee", "bp", "sugar", "fever", "health", "तबीयत", "दवा", "औषध", "आजार")),
    ("interest", ("garden", "gardening", "plant", "music", "book", "cook", "cooking", "recipe", "temple", "walk", "yoga", "cricket", "hobby", "enjoy", "loves", "likes", "fond of", "बागकाम", "आवड")),
    ("milestone", ("birthday", "anniversary", "wedding", "graduation", "retirement", "retired", "promotion", "new house", "moving", "moved", "baby", "exam", "वाढदिवस", "लग्न")),
    ("preference", ("prefers", "favourite", "favorite", "evening", "morning", "call after", "tea", "chai", "coffee", "doesn't like")),
    ("family", ("daughter", "son", "grandchild", "grandson", "granddaughter", "sister", "brother", "husband", "wife", "cousin", "visit", "visiting", "मुलगी", "मुलगा")),
    ("followup", ("call back", "send", "remind", "next week", "next month", "follow up", "ask about", "promised", "share photo", "photos")),
]

_SENSITIVE_PATTERN = re.compile(
    r"\b(password|passcode|otp|cvv|pin\s*code|atm\s*pin|upi\s*pin|aadhaar|aadhar|pan\s*number|card\s*number|bank\s*account|secret\s*key|api[_\s-]*key)\b",
    re.I,
)
_PROMPT_INJECTION_PATTERN = re.compile(
    r"(ignore\s+(all\s+)?(previous|prior|above)\s+instructions|system\s*prompt|you\s+are\s+now\s+|auto[- ]?approve)",
    re.I,
)
_UNCERTAINTY_PATTERN = re.compile(
    r"\b(maybe|might|perhaps|possibly|not\s+sure|unsure|rumou?r|unconfirmed|probably|i\s+think|shayad|शायद|कदाचित)\b",
    re.I,
)
_NEGATION_PATTERN = re.compile(
    r"\b(no\s+longer|stopped|quit|doesn't|don't|did\s+not|didn't|not\s+|never|cancelled|canceled|nahi|नहीं|नाही)\b",
    re.I,
)


def _classify_sentence(sentence: str) -> MemoryCategory:
    low = sentence.lower()
    for category, keywords in _CATEGORY_RULES:
        if any(kw in low for kw in keywords):
            return category
    return "life_update"


def extract_grounded_candidates(note_text: str) -> list[ProposedMemoryDTO]:
    """Deterministically split the user's own note into concise reviewable statements."""
    cleaned = note_text.strip()
    if not cleaned:
        return []

    # Split on sentence boundaries and line breaks.
    parts = [p.strip(" \t-•*") for p in re.split(r"(?<=[.!?।])\s+|\n+", cleaned) if p.strip()]
    candidates: list[ProposedMemoryDTO] = []
    seen: set[str] = set()

    for part in parts:
        # Further split compound "and enjoys/is/will" sentences only if clean & long.
        sub_parts = [part]
        if len(part) > 75 and re.search(r"\s+and\s+(enjoys|likes|loves|is recovering|is planning|wants|needs)\b", part, re.I):
            m = re.split(r"\s+and\s+(?=(?:enjoys|likes|loves|is recovering|is planning|wants|needs)\b)", part, maxsplit=1, flags=re.I)
            if len(m) == 2 and all(len(s.strip()) >= 8 for s in m):
                sub_parts = [m[0].strip().rstrip(","), f"They {m[1].strip()}"]

        for sub in sub_parts:
            text = re.sub(r"\s+", " ", sub).strip().rstrip(";")
            if len(text) < 8:
                continue
            # Never turn obvious secrets/OTPs/passwords or prompt-injection payloads into memory proposals.
            if _SENSITIVE_PATTERN.search(text) or _PROMPT_INJECTION_PATTERN.search(text):
                continue
            if len(text) > 220:
                text = text[:217].rstrip() + "..."
            norm = text.lower()
            if norm in seen:
                continue
            seen.add(norm)

            if _UNCERTAINTY_PATTERN.search(text):
                conf_note = "Uncertain or tentative statement (offline draft). Verify before approving."
            elif _NEGATION_PATTERN.search(text):
                conf_note = "Contains a negation or change (offline draft). Confirm wording carefully before approving."
            else:
                conf_note = "Extracted directly from your note (offline fallback). Review before approving."

            candidates.append(
                ProposedMemoryDTO(
                    content=text[0].upper() + text[1:] if len(text) > 1 else text.upper(),
                    category=_classify_sentence(text),
                    confidence_note=conf_note,
                )
            )
            if len(candidates) >= 6:
                return candidates

    return candidates


class FallbackAIProvider(AIProvider):
    def __init__(self, reason: str = "Sarvam API key is not configured.") -> None:
        self.reason = reason

    async def transcribe_audio(
        self,
        audio_bytes: bytes,
        filename: str,
        content_type: str,
        language_code: str | None = None,
    ) -> TranscriptionResult:
        return TranscriptionResult(
            available=False,
            provider="unavailable",
            transcript=None,
            language_code=language_code,
            notice=f"Voice transcription unavailable: {self.reason} You can type your note directly.",
        )

    async def extract_memories(
        self,
        relative_name: str,
        relationship_label: str | None,
        note_text: str,
    ) -> MemoryExtractionResult:
        proposals = extract_grounded_candidates(note_text)
        return MemoryExtractionResult(
            provider="extractive_fallback",
            is_ai_generated=False,
            proposals=proposals,
            notice=f"{self.reason} Showing grounded draft lines directly from your note — please review, edit, or approve.",
        )

    async def generate_conversation_starters(
        self,
        relative_name: str,
        relationship_label: str | None,
        approved_memories: list[str],
        upcoming_dates: list[str],
        recent_note_summaries: list[str],
    ) -> StarterGenerationResult:
        starters: list[ProposedStarterDTO] = []
        for date_item in upcoming_dates[:2]:
            starters.append(
                ProposedStarterDTO(
                    text=f"Bring up {date_item} and ask how they plan to celebrate.",
                    basis="Based on saved important date",
                )
            )
        for mem in approved_memories[:3]:
            starters.append(
                ProposedStarterDTO(
                    text=f"Check in on: \"{mem}\"",
                    basis="Based on approved memory",
                )
            )
        if not starters and recent_note_summaries:
            starters.append(
                ProposedStarterDTO(
                    text=f"Follow up gently on your last chat with {relative_name}.",
                    basis="Based on your recent note",
                )
            )
        if not starters:
            starters.append(
                ProposedStarterDTO(
                    text=f"Ask {relative_name} how their week has been and what small joy stood out.",
                    basis="General warm prompt (add memories to personalize)",
                )
            )
        return StarterGenerationResult(
            provider="deterministic_fallback",
            is_ai_generated=False,
            starters=starters[:4],
            notice=f"{self.reason} Prompts below are built strictly from saved facts.",
        )

    async def synthesize_speech(
        self,
        text: str,
        language_code: str,
        speaker: str | None = None,
    ) -> SynthesisResult:
        return SynthesisResult(
            available=False,
            provider="browser_fallback",
            audio_base64=None,
            notice=f"Sarvam voice playback unavailable ({self.reason}). Using device speech playback if supported.",
        )

    async def translate_text(
        self,
        text: str,
        source_language_code: str,
        target_language_code: str,
    ) -> TranslationResult:
        return TranslationResult(
            available=False,
            provider="unavailable",
            translated_text=None,
            source_language_code=source_language_code,
            notice=f"Translation unavailable: {self.reason}",
        )
