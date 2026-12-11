"""Agendador de repaso espaciado: +2, +7 y +30 días, con interleaving."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import List, Optional


DEFAULT_CALENDAR = [2, 7, 30]


@dataclass
class ReviewItem:
    skill_id: str
    scheduled_at: datetime
    days_delayed: int
    status: str = "pending"  # pending | completed | failed


def schedule_reviews(
    skill_id: str,
    last_correct_at: datetime,
    *,
    calendar: Optional[List[int]] = None,
    now: Optional[datetime] = None,
) -> List[ReviewItem]:
    """Programa los re-tests para una skill a partir de la última evidencia correcta."""
    calendar = calendar or DEFAULT_CALENDAR
    now = now or datetime.utcnow()
    reviews: List[ReviewItem] = []
    for days in calendar:
        scheduled = last_correct_at + timedelta(days=days)
        if scheduled >= now:
            reviews.append(
                ReviewItem(
                    skill_id=skill_id,
                    scheduled_at=scheduled,
                    days_delayed=days,
                )
            )
    return reviews


def reschedule_after_failure(
    skill_id: str,
    failed_at: datetime,
    *,
    calendar: Optional[List[int]] = None,
) -> List[ReviewItem]:
    """Reprograma el repaso tras un fallo en el re-test (empieza desde el fallo)."""
    return schedule_reviews(skill_id, failed_at, calendar=calendar, now=failed_at)
