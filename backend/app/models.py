from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class LocalUser(Base):
    """Used strictly in AUTH_MODE=local (development / automated E2E tests).

    In production (AUTH_MODE=supabase), identity lives in Supabase `auth.users`.
    """

    __tablename__ = "local_users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class RevokedToken(Base):
    """Stores SHA-256 hashes of revoked local JWT IDs (`jti`) for real logout."""

    __tablename__ = "revoked_tokens"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    jti_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    revoked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class FamilySpace(Base):
    __tablename__ = "family_spaces"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), unique=True, nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    family_name: Mapped[str] = mapped_column(String(120), nullable=False, default="Our Aangan")
    preferred_language: Mapped[str] = mapped_column(String(16), nullable=False, default="en-IN")
    onboarding_completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


class Relative(Base):
    __tablename__ = "relatives"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    nickname: Mapped[str | None] = mapped_column(String(80), nullable=True)
    is_self: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    gender: Mapped[str] = mapped_column(String(20), nullable=False, default="unspecified")
    relationship_label: Mapped[str | None] = mapped_column(String(100), nullable=True)
    relationship_override: Mapped[str | None] = mapped_column(String(100), nullable=True)
    birth_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    preferred_language: Mapped[str] = mapped_column(String(16), nullable=False, default="hi-IN")
    phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    email: Mapped[str | None] = mapped_column(String(160), nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_contacted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

    important_dates: Mapped[list["ImportantDate"]] = relationship(
        back_populates="relative", cascade="all, delete-orphan"
    )
    reminders: Mapped[list["Reminder"]] = relationship(
        back_populates="relative", cascade="all, delete-orphan"
    )
    conversation_notes: Mapped[list["ConversationNote"]] = relationship(
        back_populates="relative", cascade="all, delete-orphan"
    )
    memories: Mapped[list["Memory"]] = relationship(
        back_populates="relative", cascade="all, delete-orphan"
    )
    timeline_events: Mapped[list["TimelineEvent"]] = relationship(
        back_populates="relative", cascade="all, delete-orphan"
    )
    elder_links: Mapped[list["ElderLink"]] = relationship(
        back_populates="relative", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint("gender IN ('female','male','non_binary','unspecified')", name="ck_relative_gender"),
        Index("ix_relatives_owner_name", "owner_id", "full_name"),
    )


class RelationshipEdge(Base):
    __tablename__ = "relationships"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), nullable=False, index=True)
    from_relative_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("relatives.id", ondelete="CASCADE"), nullable=False, index=True
    )
    to_relative_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("relatives.id", ondelete="CASCADE"), nullable=False, index=True
    )
    relation_type: Mapped[str] = mapped_column(String(20), nullable=False)
    label_override: Mapped[str | None] = mapped_column(String(80), nullable=True)
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    __table_args__ = (
        CheckConstraint("from_relative_id <> to_relative_id", name="ck_rel_no_self"),
        CheckConstraint("relation_type IN ('parent','spouse','sibling')", name="ck_rel_type"),
        UniqueConstraint(
            "owner_id", "from_relative_id", "to_relative_id", "relation_type", name="uq_rel_edge"
        ),
    )


class ImportantDate(Base):
    __tablename__ = "important_dates"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), nullable=False, index=True)
    relative_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("relatives.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    date_value: Mapped[date] = mapped_column(Date, nullable=False)
    is_recurring_yearly: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    relative: Mapped["Relative"] = relationship(back_populates="important_dates")


class Reminder(Base):
    __tablename__ = "reminders"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), nullable=False, index=True)
    relative_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("relatives.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    context_note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    cadence: Mapped[str] = mapped_column(String(20), nullable=False, default="weekly")
    next_due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_paused: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

    relative: Mapped["Relative"] = relationship(back_populates="reminders")

    __table_args__ = (
        CheckConstraint(
            "cadence IN ('once','daily','weekly','biweekly','monthly','quarterly','yearly')",
            name="ck_reminder_cadence",
        ),
        Index("ix_reminders_owner_due", "owner_id", "is_paused", "next_due_at"),
    )


class ConversationNote(Base):
    __tablename__ = "conversation_notes"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), nullable=False, index=True)
    relative_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("relatives.id", ondelete="CASCADE"), nullable=False, index=True
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    original_transcript: Mapped[str | None] = mapped_column(Text, nullable=True)
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="typed")
    language_code: Mapped[str] = mapped_column(String(16), nullable=False, default="en-IN")
    voice_duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    recording_consent_given: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    transcription_provider: Mapped[str | None] = mapped_column(String(60), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    relative: Mapped["Relative"] = relationship(back_populates="conversation_notes")
    memories: Mapped[list["Memory"]] = relationship(
        back_populates="source_note", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint("source IN ('typed','voice')", name="ck_note_source"),
        Index("ix_notes_owner_relative_created", "owner_id", "relative_id", "created_at"),
    )


class Memory(Base):
    __tablename__ = "memories"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), nullable=False, index=True)
    relative_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("relatives.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_note_id: Mapped[str | None] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("conversation_notes.id", ondelete="CASCADE"), nullable=True, index=True
    )
    content: Mapped[str] = mapped_column(String(600), nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False, default="life_update")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    is_ai_generated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    provider: Mapped[str] = mapped_column(String(60), nullable=False, default="user")
    confidence_note: Mapped[str | None] = mapped_column(String(240), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

    relative: Mapped["Relative"] = relationship(back_populates="memories")
    source_note: Mapped["ConversationNote | None"] = relationship(back_populates="memories")

    __table_args__ = (
        CheckConstraint("status IN ('pending','approved','rejected')", name="ck_memory_status"),
        CheckConstraint(
            "category IN ('health','interest','milestone','preference','family','life_update','followup')",
            name="ck_memory_category",
        ),
        Index("ix_memories_owner_rel_status", "owner_id", "relative_id", "status"),
    )


class TimelineEvent(Base):
    __tablename__ = "timeline_events"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), nullable=False, index=True)
    relative_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("relatives.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)
    summary: Mapped[str] = mapped_column(String(400), nullable=False)
    reference_id: Mapped[str | None] = mapped_column(Uuid(as_uuid=False), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    relative: Mapped["Relative"] = relationship(back_populates="timeline_events")


class ElderLink(Base):
    __tablename__ = "elder_links"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), nullable=False, index=True)
    relative_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("relatives.id", ondelete="CASCADE"), nullable=False, index=True
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    display_message: Mapped[str] = mapped_column(String(800), nullable=False)
    language_code: Mapped[str] = mapped_column(String(16), nullable=False, default="hi-IN")
    sender_display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_accessed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    relative: Mapped["Relative"] = relationship(back_populates="elder_links")
    responses: Mapped[list["ElderResponse"]] = relationship(
        back_populates="elder_link", cascade="all, delete-orphan"
    )


class ElderResponse(Base):
    __tablename__ = "elder_responses"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), nullable=False, index=True)
    elder_link_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("elder_links.id", ondelete="CASCADE"), nullable=False, index=True
    )
    relative_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("relatives.id", ondelete="CASCADE"), nullable=False, index=True
    )
    response_type: Mapped[str] = mapped_column(String(24), nullable=False, default="message")
    message: Mapped[str | None] = mapped_column(String(600), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    elder_link: Mapped["ElderLink"] = relationship(back_populates="responses")

    __table_args__ = (
        CheckConstraint(
            "response_type IN ('doing_well','call_me','thinking_of_you','message')",
            name="ck_elder_resp_type",
        ),
    )


class CalendarFeed(Base):
    """Token-hashed, revocable private .ics calendar subscription feed (one per owner)."""

    __tablename__ = "calendar_feeds"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), unique=True, nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_accessed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
