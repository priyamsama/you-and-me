"""Favourite Open When letters persistence service."""

from __future__ import annotations

from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from models.database_models import FavouriteLetter
from services.database import get_session
from utils.date_utils import utc_now


def get_favourite_letter_ids(session_factory: Optional[sessionmaker] = None) -> set[str]:
    with get_session(session_factory) as session:
        ids = session.execute(select(FavouriteLetter.letter_id)).scalars().all()
        return set(ids)


def toggle_favourite_letter(
    letter_id: str,
    session_factory: Optional[sessionmaker] = None,
) -> bool:
    """Toggle favourite status for a letter. Returns True if now favourited."""
    clean_id = (letter_id or "").strip()
    if not clean_id:
        return False

    with get_session(session_factory) as session:
        existing = session.execute(
            select(FavouriteLetter).where(FavouriteLetter.letter_id == clean_id)
        ).scalar_one_or_none()
        if existing is not None:
            session.delete(existing)
            return False
        session.add(FavouriteLetter(letter_id=clean_id, created_at=utc_now()))
        return True
