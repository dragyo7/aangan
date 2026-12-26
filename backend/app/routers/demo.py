"""Explicit opt-in demo seed endpoint.

Clearly labeled demo records so users/judges can explore a realistic multi-generation
Indian family tree, reminders, and notes immediately without polluting empty accounts.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.auth import AuthenticatedUser, ensure_family_space, get_current_user
from app.database import get_db
from app.models import (
    ConversationNote,
    ImportantDate,
    Memory,
    RelationshipEdge,
    Relative,
    Reminder,
    TimelineEvent,
)
from app.routers.helpers import utcnow
from app.security import rate_limiter

router = APIRouter(prefix="/demo", tags=["Demo Seed"])


@router.post("/seed", status_code=status.HTTP_201_CREATED)
def seed_demo_family(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> dict:
    rate_limiter.check(f"demo:seed:{user.user_id}", limit=2 if user.is_anonymous else 5, window_seconds=60)
    existing_count = (
        db.query(Relative).filter(Relative.owner_id == user.user_id, Relative.is_self == False).count()  # noqa: E712
    )
    if existing_count >= 5:
        return {"seeded": False, "message": "Your Aangan already has relatives. Skipping demo seed."}

    space = ensure_family_space(db, user.user_id, display_name="Aarav")
    self_rel = db.query(Relative).filter(Relative.owner_id == user.user_id, Relative.is_self == True).first()  # noqa: E712
    if self_rel is None:
        self_rel = Relative(
            owner_id=user.user_id,
            full_name=space.display_name,
            is_self=True,
            gender="male",
            relationship_label="Self",
            preferred_language="en-IN",
        )
        db.add(self_rel)
        db.flush()
    elif self_rel.gender == "unspecified":
        self_rel.gender = "male"

    now = utcnow()
    today = now.date()

    def make_rel(
        full_name: str,
        nickname: str | None,
        gender: str,
        lang: str,
        city: str,
        phone: str,
        birth_date: date | None,
        last_contact_days: int | None,
        notes: str,
    ) -> Relative:
        r = Relative(
            owner_id=user.user_id,
            full_name=full_name,
            nickname=nickname,
            is_self=False,
            gender=gender,
            relationship_label="[DEMO] Sample relative",
            preferred_language=lang,
            city=city,
            phone=phone,
            birth_date=birth_date,
            last_contacted_at=(now - timedelta(days=last_contact_days)) if last_contact_days is not None else None,
            notes=notes,
        )
        db.add(r)
        db.flush()
        if birth_date:
            db.add(
                ImportantDate(
                    owner_id=user.user_id,
                    relative_id=r.id,
                    title=f"{full_name.split()[0]}'s Birthday [DEMO]",
                    date_value=birth_date,
                    is_recurring_yearly=True,
                    notes="Sample demo seed date",
                )
            )
        return r

    # Multi-generation Indian family demonstrating paternal & maternal lineages
    father = make_rel("Rajesh Sharma", "Papa", "male", "hi-IN", "Jaipur", "+91-98000-00001", date(1966, (today + timedelta(days=14)).month, min(28, (today + timedelta(days=14)).day)), 4, "DEMO: Enjoys morning walks and classic ghazals.")
    mother = make_rel("Sunita Sharma", "Maa", "female", "hi-IN", "Jaipur", "+91-98000-00002", date(1970, 8, 12), 2, "DEMO: Loves sharing home recipes and terrace tulsi care.")
    dada = make_rel("Harishchandra Sharma", "Dada ji", "male", "hi-IN", "Udaipur", "+91-98000-00003", date(1940, 3, 5), 18, "DEMO: Prefers calls around 6 PM after evening chai.")
    dadi = make_rel("Kamla Sharma", "Dadi ji", "female", "hi-IN", "Udaipur", "+91-98000-00004", date(1944, (today + timedelta(days=7)).month, min(28, (today + timedelta(days=7)).day)), 18, "DEMO: Recovering from knee physiotherapy; loves talking about her marigold pots.")
    nana = make_rel("Devendra Verma", "Nana ji", "male", "hi-IN", "Lucknow", "+91-98000-00005", date(1942, 11, 20), 21, "DEMO: Retired teacher, enjoys reading Hindi poetry.")
    nani = make_rel("Shanti Verma", "Nani ji", "female", "hi-IN", "Lucknow", "+91-98000-00006", date(1946, 5, 17), 21, "DEMO: Makes mango achaar every summer.")
    chacha = make_rel("Manoj Sharma", "Chacha ji", "male", "hi-IN", "Indore", "+91-98000-00007", date(1971, 9, 2), 26, "DEMO: Loves cricket and road trips.")
    mama = make_rel("Vivek Verma", "Mama ji", "male", "hi-IN", "Pune", "+91-98000-00008", date(1973, 4, 22), 14, "DEMO: Always happy to share photography tips.")
    cousin = make_rel("Ananya Sharma", "Anu", "female", "en-IN", "Bengaluru", "+91-98000-00009", date(1998, 12, 9), 12, "DEMO: Preparing for design school portfolio reviews.")
    sister = make_rel("Meera Sharma", "Meera", "female", "en-IN", "Mumbai", "+91-98000-00010", date(1999, 6, 30), 6, "DEMO: Adopted a stray puppy named Laddoo.")

    edges = [
        (father.id, self_rel.id, "parent"),
        (mother.id, self_rel.id, "parent"),
        (father.id, sister.id, "parent"),
        (mother.id, sister.id, "parent"),
        (father.id, mother.id, "spouse"),
        (dada.id, father.id, "parent"),
        (dadi.id, father.id, "parent"),
        (dada.id, dadi.id, "spouse"),
        (dada.id, chacha.id, "parent"),
        (dadi.id, chacha.id, "parent"),
        (chacha.id, cousin.id, "parent"),
        (nana.id, mother.id, "parent"),
        (nani.id, mother.id, "parent"),
        (nana.id, nani.id, "spouse"),
        (nana.id, mama.id, "parent"),
        (nani.id, mama.id, "parent"),
    ]
    for src, dst, rtype in edges:
        db.add(RelationshipEdge(owner_id=user.user_id, from_relative_id=src, to_relative_id=dst, relation_type=rtype))

    # Sample reminders (1 overdue/due, 2 upcoming)
    db.add(
        Reminder(
            owner_id=user.user_id,
            relative_id=dadi.id,
            title="Check on Dadi ji's knee recovery",
            context_note="DEMO: Ask about her physiotherapy walks and marigold garden.",
            cadence="weekly",
            next_due_at=now - timedelta(hours=2),
            is_paused=False,
        )
    )
    db.add(
        Reminder(
            owner_id=user.user_id,
            relative_id=nana.id,
            title="Weekend call with Nana ji",
            context_note="DEMO: Ask which poem he is reading this week.",
            cadence="biweekly",
            next_due_at=now + timedelta(days=2),
            is_paused=False,
        )
    )
    db.add(
        Reminder(
            owner_id=user.user_id,
            relative_id=mama.id,
            title="Catch up with Mama ji",
            context_note="DEMO: Share photos from last family dinner.",
            cadence="monthly",
            next_due_at=now + timedelta(days=5),
            is_paused=False,
        )
    )

    # Sample note + approved memories for Dadi ji
    note = ConversationNote(
        owner_id=user.user_id,
        relative_id=dadi.id,
        content="DEMO: Spoke with Dadi ji after her morning tea. She is recovering well from knee physiotherapy and enjoys tending her marigold pots on the veranda.",
        source="typed",
        language_code="en-IN",
    )
    db.add(note)
    db.flush()
    db.add(
        TimelineEvent(
            owner_id=user.user_id,
            relative_id=dadi.id,
            event_type="note_added",
            summary="DEMO: Saved a typed conversation note.",
            reference_id=note.id,
        )
    )
    m1 = Memory(
        owner_id=user.user_id,
        relative_id=dadi.id,
        source_note_id=note.id,
        content="Recovering well from knee physiotherapy.",
        category="health",
        status="approved",
        is_ai_generated=False,
        provider="demo_seed",
        reviewed_at=now - timedelta(days=2),
    )
    m2 = Memory(
        owner_id=user.user_id,
        relative_id=dadi.id,
        source_note_id=note.id,
        content="Enjoys tending marigold pots on the veranda.",
        category="interest",
        status="approved",
        is_ai_generated=False,
        provider="demo_seed",
        reviewed_at=now - timedelta(days=2),
    )
    m3_pending = Memory(
        owner_id=user.user_id,
        relative_id=dadi.id,
        source_note_id=note.id,
        content="[DEMO] Prefers phone calls right after morning tea.",
        category="preference",
        status="pending",
        is_ai_generated=False,
        provider="demo_seed",
        confidence_note="Sample pending proposal so you can try editing, approving, or rejecting right away.",
    )
    db.add_all([m1, m2, m3_pending])
    space.onboarding_completed = True
    db.commit()
    return {
        "seeded": True,
        "message": "Added a clearly labeled [DEMO] family with 10 relatives across 3 generations.",
        "relatives_added": 10,
    }
