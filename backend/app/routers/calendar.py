"""Private, revocable RFC 5545 (.ics) calendar subscription feed.

Security & privacy invariants:
- Only SHA-256 hash of the feed token is stored; raw token is returned ONCE on rotate.
- Revocation or rotation immediately invalidates old URLs (HTTP 410 / 404).
- Feed exposes ONLY relative display names, reminder titles/cadences, birthdays, and
  important dates — NEVER private notes, medical memories, phone numbers, or emails.
"""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth import AuthenticatedUser, ensure_family_space, get_current_user
from app.config import Settings, get_settings
from app.database import get_db
from app.models import CalendarFeed, ImportantDate, Relative, Reminder
from app.routers.helpers import utcnow
from app.security import client_ip, rate_limiter
from app.services.festivals import FESTIVALS

router = APIRouter(prefix="/calendar", tags=["Calendar Sync"])

_CADENCE_TO_RRULE = {
    "daily": "FREQ=DAILY",
    "weekly": "FREQ=WEEKLY",
    "biweekly": "FREQ=WEEKLY;INTERVAL=2",
    "monthly": "FREQ=MONTHLY",
    "quarterly": "FREQ=MONTHLY;INTERVAL=3",
    "yearly": "FREQ=YEARLY",
}


class CalendarFeedStatusOut(BaseModel):
    enabled: bool
    created_at: datetime | None = None
    revoked_at: datetime | None = None
    last_accessed_at: datetime | None = None


class CalendarFeedRotatedOut(BaseModel):
    status: CalendarFeedStatusOut
    feed_url: str


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _ics_escape(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
        .replace("\r", "\\n")
    )


def _ics_fold(line: str, max_octets: int = 75) -> str:
    """RFC 5545 UTF-8 octet line folding without splitting multibyte characters."""
    encoded = line.encode("utf-8")
    if len(encoded) <= max_octets:
        return line

    chunks: list[str] = []
    current = ""
    current_bytes = 0
    limit = max_octets
    for ch in line:
        ch_bytes = len(ch.encode("utf-8"))
        if current and current_bytes + ch_bytes > limit:
            chunks.append(current)
            current = " " + ch
            current_bytes = 1 + ch_bytes
            limit = max_octets
        else:
            current += ch
            current_bytes += ch_bytes
    if current:
        chunks.append(current)
    return "\r\n".join(chunks)


def _ics_dt(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _valarm(trigger: str, description: str) -> list[str]:
    return [
        "BEGIN:VALARM",
        "ACTION:DISPLAY",
        f"TRIGGER:{trigger}",
        f"DESCRIPTION:{_ics_escape(description)}",
        "END:VALARM",
    ]


def _status_out(feed: CalendarFeed | None) -> CalendarFeedStatusOut:
    if feed is None:
        return CalendarFeedStatusOut(enabled=False)
    return CalendarFeedStatusOut(
        enabled=feed.revoked_at is None,
        created_at=feed.created_at,
        revoked_at=feed.revoked_at,
        last_accessed_at=feed.last_accessed_at,
    )


@router.get("", response_model=CalendarFeedStatusOut)
def get_calendar_feed_status(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> CalendarFeedStatusOut:
    feed = db.query(CalendarFeed).filter(CalendarFeed.owner_id == user.user_id).first()
    return _status_out(feed)


@router.post("/rotate", response_model=CalendarFeedRotatedOut)
def rotate_calendar_feed(
    request: Request,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> CalendarFeedRotatedOut:
    rate_limiter.check(f"calendar:rotate:{user.user_id}", limit=10, window_seconds=60)
    raw_token = secrets.token_urlsafe(32)
    token_hash = _hash_token(raw_token)
    now = utcnow()
    feed = db.query(CalendarFeed).filter(CalendarFeed.owner_id == user.user_id).first()
    if feed is None:
        feed = CalendarFeed(owner_id=user.user_id, token_hash=token_hash, created_at=now, revoked_at=None)
        db.add(feed)
    else:
        feed.token_hash = token_hash
        feed.revoked_at = None
        feed.created_at = now
        feed.last_accessed_at = None
    db.commit()
    db.refresh(feed)

    origin = settings.public_app_url.rstrip("/") or str(request.base_url).rstrip("/")
    feed_url = f"{origin}/api/v1/calendar/feed/{raw_token}.ics"
    return CalendarFeedRotatedOut(status=_status_out(feed), feed_url=feed_url)


@router.delete("", response_model=CalendarFeedStatusOut)
def revoke_calendar_feed(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> CalendarFeedStatusOut:
    feed = db.query(CalendarFeed).filter(CalendarFeed.owner_id == user.user_id).first()
    if feed is None:
        return CalendarFeedStatusOut(enabled=False)
    feed.revoked_at = utcnow()
    db.commit()
    db.refresh(feed)
    return _status_out(feed)


@router.get("/feed/{token}.ics")
def download_calendar_feed(
    token: str,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
    festivals: bool = Query(default=False, description="Include upcoming Indian festivals (2027-2028)."),
    alarms: bool = Query(default=True, description="Include gentle VALARM display alerts."),
    download: bool = Query(default=False, description="Return as attachment for offline calendar import."),
) -> Response:
    rate_limiter.check(f"calendar:feed:{client_ip(request)}", limit=12, window_seconds=60)
    if len(token) < 24 or len(token) > 128:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Calendar feed not found.")

    feed = db.query(CalendarFeed).filter(CalendarFeed.token_hash == _hash_token(token)).first()
    if feed is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Calendar feed not found.")
    if feed.revoked_at is not None:
        raise HTTPException(status_code=status.HTTP_410_GONE, detail="This calendar feed has been revoked.")

    feed.last_accessed_at = utcnow()
    db.commit()

    space = ensure_family_space(db, feed.owner_id, display_name="Aangan")
    relatives = db.query(Relative).filter(Relative.owner_id == feed.owner_id).all()
    rel_names = {r.id: r.full_name for r in relatives}
    reminders = (
        db.query(Reminder)
        .filter(Reminder.owner_id == feed.owner_id, Reminder.is_paused == False)  # noqa: E712
        .all()
    )
    dates = db.query(ImportantDate).filter(ImportantDate.owner_id == feed.owner_id).all()

    origin = settings.public_app_url.rstrip("/") or str(request.base_url).rstrip("/")
    now_dt = _ics_dt(utcnow())
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Aangan//Family Relationship Companion//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-TIMEZONE:UTC",
        "REFRESH-INTERVAL;VALUE=DURATION:PT6H",
        "X-PUBLISHED-TTL:PT6H",
        f"X-WR-CALNAME:{_ics_escape(space.family_name + ' — Aangan')}",
    ]

    for rem in reminders:
        who = rel_names.get(rem.relative_id, "Family")
        start = rem.next_due_at
        if start.tzinfo is None:
            start = start.replace(tzinfo=timezone.utc)
        end = start + timedelta(minutes=15)
        summary = f"{rem.title} ({who})"
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:aangan-rem-{rem.id}@aangan.app",
                f"DTSTAMP:{now_dt}",
                f"DTSTART:{_ics_dt(start)}",
                f"DTEND:{_ics_dt(end)}",
                f"SUMMARY:{_ics_escape(summary)}",
                f"DESCRIPTION:{_ics_escape(f'Gentle reminder from your private Aangan. Prepare: {origin}/relatives/{rem.relative_id}')}",
            ]
        )
        rrule = _CADENCE_TO_RRULE.get(rem.cadence)
        if rrule:
            lines.append(f"RRULE:{rrule}")
        if alarms:
            lines.extend(_valarm("-PT30M", f"Upcoming call: {summary}"))
        lines.append("END:VEVENT")

    for d in dates:
        who = rel_names.get(d.relative_id, "Family")
        ds = d.date_value.strftime("%Y%m%d")
        ds_end = (d.date_value + timedelta(days=1)).strftime("%Y%m%d")
        summary = f"{d.title} — {who}"
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:aangan-date-{d.id}@aangan.app",
                f"DTSTAMP:{now_dt}",
                f"DTSTART;VALUE=DATE:{ds}",
                f"DTEND;VALUE=DATE:{ds_end}",
                f"SUMMARY:{_ics_escape(summary)}",
                f"DESCRIPTION:{_ics_escape(f'Family date from Aangan. Prepare: {origin}/relatives/{d.relative_id}')}",
            ]
        )
        if d.is_recurring_yearly:
            lines.append("RRULE:FREQ=YEARLY")
        if alarms:
            lines.extend(_valarm("-PT15H", f"Tomorrow: {summary}"))
        lines.append("END:VEVENT")

    for rel in relatives:
        if rel.birth_date is not None and not rel.is_self:
            ds = rel.birth_date.strftime("%Y%m%d")
            ds_end = (rel.birth_date + timedelta(days=1)).strftime("%Y%m%d")
            summary = f"{rel.full_name} — Birthday"
            lines.extend(
                [
                    "BEGIN:VEVENT",
                    f"UID:aangan-bday-{rel.id}@aangan.app",
                    f"DTSTAMP:{now_dt}",
                    f"DTSTART;VALUE=DATE:{ds}",
                    f"DTEND;VALUE=DATE:{ds_end}",
                    f"SUMMARY:{_ics_escape(summary)}",
                    f"DESCRIPTION:{_ics_escape(f'Birthday reminder from Aangan. Prepare: {origin}/relatives/{rel.id}')}",
                    "RRULE:FREQ=YEARLY",
                ]
            )
            if alarms:
                lines.extend(_valarm("-PT15H", f"Tomorrow: {summary}"))
            lines.append("END:VEVENT")

    if festivals:
        for fest in FESTIVALS:
            ds = fest.date_value.strftime("%Y%m%d")
            ds_end = (fest.date_value + timedelta(days=1)).strftime("%Y%m%d")
            approx_note = " (Approximate lunar date; may vary by region.)" if fest.approximate else ""
            lines.extend(
                [
                    "BEGIN:VEVENT",
                    f"UID:aangan-fest-{fest.id}@aangan.app",
                    f"DTSTAMP:{now_dt}",
                    f"DTSTART;VALUE=DATE:{ds}",
                    f"DTEND;VALUE=DATE:{ds_end}",
                    f"SUMMARY:{_ics_escape(fest.name)}",
                    f"DESCRIPTION:{_ics_escape(fest.greeting_hint + approx_note + f' Send warm wishes via Aangan: {origin}/relatives')}",
                ]
            )
            if alarms:
                lines.extend(_valarm("-PT15H", f"Tomorrow: {fest.name}"))
            lines.append("END:VEVENT")

    lines.append("END:VCALENDAR")
    body = "\r\n".join(_ics_fold(line) for line in lines) + "\r\n"
    disposition = "attachment" if download else "inline"
    return Response(
        content=body,
        media_type="text/calendar; charset=utf-8",
        headers={
            "Cache-Control": "no-store, private",
            "Referrer-Policy": "no-referrer",
            "Content-Disposition": f'{disposition}; filename="aangan-calendar.ics"',
        },
    )
