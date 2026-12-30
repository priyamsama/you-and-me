"""Digital time capsule service for 'Future Me'.

Enforces server-side unlock date checks before returning capsule contents.
Note: This provides application-level time-gating, not cryptographic time-locking.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from models.database_models import TimeCapsule
from services.database import get_session
from utils.date_utils import days_until, is_unlocked, utc_now
from utils.validators import MAX_LONG_TEXT_LENGTH, validate_required_text

DEFAULT_CAPSULE_UNLOCK_DATE = date(2027, 6, 30)

CAPSULE_PROMPTS = (
    "What am I hoping for?",
    "What am I currently afraid of?",
    "What do I want to learn?",
    "What kind of person do I want to become?",
    "What would I like to tell my future self?",
)


@dataclass(frozen=True)
class TimeCapsuleView:
    id: int
    created_at: datetime
    unlock_at: date
    sealed: bool
    unlocked: bool
    days_remaining: int
    content: Optional[str]  # Strictly None before unlock_at when sealed


def create_time_capsule(
    content: str,
    unlock_at: date,
    reference_date: date,
    session_factory: Optional[sessionmaker] = None,
) -> tuple[Optional[TimeCapsule], str]:
    ok, clean_content, err = validate_required_text(content, "time capsule letter", MAX_LONG_TEXT_LENGTH)
    if not ok:
        return None, err

    if unlock_at <= reference_date:
        return None, "Please choose an opening date in the future."

    with get_session(session_factory) as session:
        capsule = TimeCapsule(
            content=clean_content,
            created_at=utc_now(),
            unlock_at=unlock_at,
            sealed=True,
        )
        session.add(capsule)
        session.flush()
        session.refresh(capsule)
        return capsule, ""


def list_time_capsules_safe(
    reference_date: date,
    session_factory: Optional[sessionmaker] = None,
) -> list[TimeCapsuleView]:
    """Return time capsules with server-side content withholding before unlock_at."""
    with get_session(session_factory) as session:
        rows = list(
            session.execute(
                select(TimeCapsule).order_by(TimeCapsule.created_at.desc())
            ).scalars().all()
        )

    views: list[TimeCapsuleView] = []
    for row in rows:
        unlocked = (not row.sealed) or is_unlocked(row.unlock_at, reference_date)
        remaining = max(0, days_until(row.unlock_at, reference_date))
        views.append(
            TimeCapsuleView(
                id=row.id,
                created_at=row.created_at,
                unlock_at=row.unlock_at,
                sealed=row.sealed,
                unlocked=unlocked,
                days_remaining=remaining,
                content=row.content if unlocked else None,
            )
        )
    return views


def delete_time_capsule(
    capsule_id: int,
    session_factory: Optional[sessionmaker] = None,
) -> bool:
    """Explicit emergency delete for a time capsule."""
    with get_session(session_factory) as session:
        row = session.get(TimeCapsule, capsule_id)
        if row is None:
            return False
        session.delete(row)
        return True
