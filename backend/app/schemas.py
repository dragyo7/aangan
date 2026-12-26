from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator


Gender = Literal["female", "male", "non_binary", "unspecified"]
RelationType = Literal["parent", "spouse", "sibling"]
ReminderCadence = Literal["once", "daily", "weekly", "biweekly", "monthly", "quarterly", "yearly"]
NoteSource = Literal["typed", "voice"]
MemoryCategory = Literal["health", "interest", "milestone", "preference", "family", "life_update", "followup"]
MemoryStatus = Literal["pending", "approved", "rejected"]
ElderResponseType = Literal["doing_well", "call_me", "thinking_of_you", "message"]


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class CleanIn(BaseModel):
    """Request body whose text is trimmed first, so blank values fail min_length with a 422."""

    @field_validator("*", mode="before")
    @classmethod
    def _clean_text(cls, value: Any) -> Any:
        # Postgres text columns cannot store NUL characters.
        return value.replace("\x00", "").strip() if isinstance(value, str) else value


# ── Auth & Family Space ──────────────────────────────────────────────────────
class AuthConfigOut(BaseModel):
    auth_mode: str
    supabase_url: str | None = None
    supabase_anon_key: str | None = None
    sarvam_configured: bool
    sarvam_models: dict[str, str]


class RegisterIn(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    display_name: str = Field(..., min_length=1, max_length=120)
    family_name: str = Field(default="Our Aangan", min_length=1, max_length=120)
    preferred_language: str = Field(default="en-IN", max_length=16)


class LoginIn(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class FamilySpaceOut(ORMModel):
    id: str
    owner_id: str
    display_name: str
    family_name: str
    preferred_language: str
    onboarding_completed: bool
    created_at: datetime


class AuthSessionOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    email: str | None = None
    family_space: FamilySpaceOut


class UserMeOut(BaseModel):
    user_id: str
    email: str | None = None
    family_space: FamilySpaceOut


class OnboardingUpdateIn(CleanIn):
    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    family_name: str | None = Field(default=None, min_length=1, max_length=120)
    preferred_language: str | None = Field(default=None, max_length=16)
    onboarding_completed: bool | None = None


# ── Kinship ──────────────────────────────────────────────────────────────────
class KinshipResultOut(BaseModel):
    from_relative_id: str
    to_relative_id: str
    english_label: str
    indian_label: str | None = None
    side: Literal["paternal", "maternal", "in_law", "direct", "extended", "unknown"]
    confidence: Literal["exact", "partial", "ambiguous", "override", "unknown"]
    path_steps: list[str]
    path_names: list[str]
    explanation: str
    override_label: str | None = None


# ── Relatives & Dates ────────────────────────────────────────────────────────
class RelativeCreateIn(CleanIn):
    full_name: str = Field(..., min_length=1, max_length=120)
    nickname: str | None = Field(default=None, max_length=80)
    is_self: bool = False
    gender: Gender = "unspecified"
    relationship_label: str | None = Field(default=None, max_length=100)
    relationship_override: str | None = Field(default=None, max_length=100)
    birth_date: date | None = None
    preferred_language: str = Field(default="hi-IN", max_length=16)
    phone: str | None = Field(default=None, max_length=40)
    email: str | None = Field(default=None, max_length=160)
    city: str | None = Field(default=None, max_length=100)
    notes: str | None = Field(default=None, max_length=2000)


class RelativeUpdateIn(CleanIn):
    full_name: str | None = Field(default=None, min_length=1, max_length=120)
    nickname: str | None = Field(default=None, max_length=80)
    is_self: bool | None = None
    gender: Gender | None = None
    relationship_label: str | None = Field(default=None, max_length=100)
    relationship_override: str | None = Field(default=None, max_length=100)
    birth_date: date | None = None
    preferred_language: str | None = Field(default=None, max_length=16)
    phone: str | None = Field(default=None, max_length=40)
    email: str | None = Field(default=None, max_length=160)
    city: str | None = Field(default=None, max_length=100)
    notes: str | None = Field(default=None, max_length=2000)


class RelativeOut(ORMModel):
    id: str
    owner_id: str
    full_name: str
    nickname: str | None = None
    is_self: bool
    gender: Gender
    relationship_label: str | None = None
    relationship_override: str | None = None
    birth_date: date | None = None
    preferred_language: str
    phone: str | None = None
    email: str | None = None
    city: str | None = None
    notes: str | None = None
    last_contacted_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    derived_kinship: KinshipResultOut | None = None
    approved_memory_count: int = 0
    pending_memory_count: int = 0
    next_due_reminder_at: datetime | None = None


class ImportantDateCreateIn(CleanIn):
    title: str = Field(..., min_length=1, max_length=120)
    date_value: date
    is_recurring_yearly: bool = True
    notes: str | None = Field(default=None, max_length=500)


class ImportantDateOut(ORMModel):
    id: str
    relative_id: str
    title: str
    date_value: date
    is_recurring_yearly: bool
    notes: str | None = None
    days_until: int | None = None
    relative_name: str | None = None


# ── Relationships & Family Tree ──────────────────────────────────────────────
class RelationshipEdgeCreateIn(CleanIn):
    from_relative_id: str
    to_relative_id: str
    relation_type: RelationType
    label_override: str | None = Field(default=None, max_length=80)
    notes: str | None = Field(default=None, max_length=500)


class RelationshipEdgeOut(ORMModel):
    id: str
    from_relative_id: str
    to_relative_id: str
    relation_type: RelationType
    label_override: str | None = None
    notes: str | None = None
    created_at: datetime


class TreeNodeOut(BaseModel):
    id: str
    full_name: str
    nickname: str | None = None
    is_self: bool
    gender: Gender
    preferred_language: str
    city: str | None = None
    display_relationship: str
    indian_label: str | None = None
    confidence: str
    generation: int


class TreeEdgeOut(BaseModel):
    id: str
    source: str
    target: str
    relation_type: RelationType
    label: str


class FamilyTreeOut(BaseModel):
    self_relative_id: str | None = None
    nodes: list[TreeNodeOut]
    edges: list[TreeEdgeOut]


# ── Reminders ────────────────────────────────────────────────────────────────
class ReminderCreateIn(CleanIn):
    relative_id: str
    title: str = Field(..., min_length=1, max_length=160)
    context_note: str | None = Field(default=None, max_length=500)
    cadence: ReminderCadence = "weekly"
    next_due_at: datetime


class ReminderUpdateIn(CleanIn):
    title: str | None = Field(default=None, min_length=1, max_length=160)
    context_note: str | None = Field(default=None, max_length=500)
    cadence: ReminderCadence | None = None
    next_due_at: datetime | None = None
    is_paused: bool | None = None


class ReminderOut(ORMModel):
    id: str
    relative_id: str
    relative_name: str | None = None
    relationship_display: str | None = None
    title: str
    context_note: str | None = None
    cadence: ReminderCadence
    next_due_at: datetime
    last_completed_at: datetime | None = None
    is_paused: bool
    is_due: bool = False
    is_overdue: bool = False
    created_at: datetime
    updated_at: datetime


# ── Conversation Notes ───────────────────────────────────────────────────────
class NoteCreateIn(CleanIn):
    relative_id: str
    content: str = Field(..., min_length=1, max_length=4000)
    original_transcript: str | None = Field(default=None, max_length=4000)
    source: NoteSource = "typed"
    language_code: str = Field(default="en-IN", max_length=16)
    voice_duration_seconds: float | None = Field(default=None, ge=0, le=30.5)
    recording_consent_given: bool = False
    transcription_provider: str | None = Field(default=None, max_length=60)
    auto_propose_memories: bool = True


class NoteOut(ORMModel):
    id: str
    relative_id: str
    content: str
    original_transcript: str | None = None
    source: NoteSource
    language_code: str
    voice_duration_seconds: float | None = None
    recording_consent_given: bool
    transcription_provider: str | None = None
    created_at: datetime


# ── Memories ─────────────────────────────────────────────────────────────────
class MemoryOut(ORMModel):
    id: str
    relative_id: str
    source_note_id: str | None = None
    content: str
    category: MemoryCategory
    status: MemoryStatus
    is_ai_generated: bool
    provider: str
    confidence_note: str | None = None
    reviewed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    source_note_preview: str | None = None
    source_note_created_at: datetime | None = None


class MemoryUpdateIn(CleanIn):
    content: str | None = Field(default=None, min_length=1, max_length=600)
    category: MemoryCategory | None = None
    status: MemoryStatus | None = None


class ProposeMemoriesOut(BaseModel):
    note_id: str
    provider: str
    is_ai_generated: bool
    notice: str | None = None
    proposals: list[MemoryOut]


class NoteCreateResponseOut(BaseModel):
    note: NoteOut
    proposal_result: ProposeMemoriesOut | None = None


# ── Preparation Card ─────────────────────────────────────────────────────────
class ConversationStarterOut(BaseModel):
    text: str
    basis: str
    is_ai_generated: bool
    provider: str


class PrepCardOut(BaseModel):
    relative: RelativeOut
    kinship: KinshipResultOut | None = None
    approved_memories: list[MemoryOut]
    pending_proposals: list[MemoryOut]
    important_dates: list[ImportantDateOut]
    recent_notes: list[NoteOut]
    active_reminders: list[ReminderOut]
    conversation_starters: list[ConversationStarterOut]
    starters_provider: str
    starters_ai_generated: bool
    ai_notice: str | None = None


# ── Timeline ─────────────────────────────────────────────────────────────────
class TimelineItemOut(BaseModel):
    id: str
    item_type: Literal[
        "note",
        "approved_memory",
        "important_date",
        "relationship_updated",
        "contacted",
        "elder_replied",
    ]
    title: str
    content: str
    timestamp: datetime
    source_note_id: str | None = None
    source_note_content: str | None = None
    badge: str | None = None
    is_ai_generated: bool = False


# ── Dashboard ────────────────────────────────────────────────────────────────
class DashboardOut(BaseModel):
    family_name: str
    total_relatives: int
    due_reminders: list[ReminderOut]
    upcoming_reminders: list[ReminderOut]
    reconnect_suggestions: list[RelativeOut]
    recent_notes: list[dict]
    important_dates: list[ImportantDateOut]
    pending_memory_count: int
    sarvam_configured: bool


# ── Voice / AI Endpoints ─────────────────────────────────────────────────────
class VoiceStatusOut(BaseModel):
    sarvam_configured: bool
    openai_compat_configured: bool = False
    active_provider: str = "fallback"
    stt_model: str
    llm_model: str
    tts_model: str
    translate_model: str
    max_duration_seconds: float
    message: str


class TranscribeOut(BaseModel):
    available: bool
    transcript: str | None = None
    language_code: str | None = None
    provider: str
    notice: str | None = None


class SynthesizeIn(CleanIn):
    text: str = Field(..., min_length=1, max_length=2500)
    language_code: str = Field(default="hi-IN", max_length=16)
    speaker: str | None = Field(default=None, max_length=80)


class SynthesizeOut(BaseModel):
    available: bool
    audio_base64: str | None = None
    mime_type: str = "audio/wav"
    provider: str
    notice: str | None = None


class TranslateIn(CleanIn):
    text: str = Field(..., min_length=1, max_length=2000)
    source_language_code: str = Field(default="auto", max_length=16)
    target_language_code: str = Field(default="hi-IN", max_length=16)


class TranslateOut(BaseModel):
    available: bool
    translated_text: str | None = None
    source_language_code: str | None = None
    provider: str
    notice: str | None = None


# ── Elder Links ──────────────────────────────────────────────────────────────
class ElderLinkCreateIn(CleanIn):
    relative_id: str
    display_message: str = Field(..., min_length=1, max_length=800)
    language_code: str = Field(default="hi-IN", max_length=16)
    expires_in_hours: int = Field(default=72, ge=1, le=720)


class ElderResponseOut(ORMModel):
    id: str
    response_type: ElderResponseType
    message: str | None = None
    created_at: datetime


class ElderLinkOut(ORMModel):
    id: str
    relative_id: str
    relative_name: str | None = None
    display_message: str
    language_code: str
    sender_display_name: str
    expires_at: datetime
    revoked_at: datetime | None = None
    last_accessed_at: datetime | None = None
    created_at: datetime
    is_active: bool = True
    responses: list[ElderResponseOut] = Field(default_factory=list)


class ElderLinkCreatedOut(BaseModel):
    link: ElderLinkOut
    share_token: str
    share_url: str


class PublicElderViewOut(BaseModel):
    relative_first_name: str
    sender_display_name: str
    display_message: str
    language_code: str
    expires_at: datetime
    sarvam_tts_available: bool


class PublicElderReplyIn(CleanIn):
    response_type: ElderResponseType = "message"
    message: str | None = Field(default=None, max_length=600)


class PublicElderTtsIn(CleanIn):
    language_code: str | None = Field(default=None, max_length=16)
