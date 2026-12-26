"""Shared, calm India-aware festival dates (2026–2028) for calendar feeds and prompts.

Lunar dates vary slightly by region and panchangam; dates marked ``approximate=True``
include a gentle note in calendar descriptions.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class FestivalEntry:
    id: str
    name: str
    date_value: date
    greeting_hint: str
    approximate: bool = False


FESTIVALS: tuple[FestivalEntry, ...] = (
    FestivalEntry("new-year-2027", "New Year", date(2027, 1, 1), "Wishing you a calm, healthy, and joyful new year!"),
    FestivalEntry("sankranti-2027", "Makar Sankranti / Pongal", date(2027, 1, 14), "Warm wishes for Makar Sankranti and Pongal!"),
    FestivalEntry("eid-fitr-2027", "Eid al-Fitr", date(2027, 3, 10), "Eid Mubarak! Thinking of you and sending warm wishes.", approximate=True),
    FestivalEntry("holi-2027", "Holi", date(2027, 3, 22), "Sending warm colours and love for Holi!", approximate=True),
    FestivalEntry("gudi-padwa-2027", "Gudi Padwa / Ugadi", date(2027, 4, 7), "Warm wishes for a bright and peaceful new year!", approximate=True),
    FestivalEntry("baisakhi-2027", "Baisakhi / Vishu", date(2027, 4, 14), "Warm wishes for Baisakhi and Vishu!"),
    FestivalEntry("rakhi-2027", "Raksha Bandhan", date(2027, 8, 17), "Thinking of you warmly on Raksha Bandhan!", approximate=True),
    FestivalEntry("onam-2027", "Onam", date(2027, 9, 12), "Happy Onam! Hope your home is full of warmth and good food.", approximate=True),
    FestivalEntry("dussehra-2027", "Dussehra / Vijayadashami", date(2027, 10, 9), "Warm Dussehra wishes to you and everyone at home!", approximate=True),
    FestivalEntry("diwali-2027", "Diwali", date(2027, 10, 29), "Happy Diwali! Wishing you light, peace, and good health.", approximate=True),
    FestivalEntry("christmas-2027", "Christmas", date(2027, 12, 25), "Merry Christmas! Sending warm wishes from afar."),
    FestivalEntry("new-year-2028", "New Year", date(2028, 1, 1), "Wishing you a calm, healthy, and joyful new year!"),
    FestivalEntry("sankranti-2028", "Makar Sankranti / Pongal", date(2028, 1, 14), "Warm wishes for Makar Sankranti and Pongal!"),
    FestivalEntry("holi-2028", "Holi", date(2028, 3, 11), "Sending warm colours and love for Holi!", approximate=True),
    FestivalEntry("diwali-2028", "Diwali", date(2028, 10, 17), "Happy Diwali! Wishing you light, peace, and good health.", approximate=True),
    FestivalEntry("christmas-2028", "Christmas", date(2028, 12, 25), "Merry Christmas! Sending warm wishes from afar."),
)
