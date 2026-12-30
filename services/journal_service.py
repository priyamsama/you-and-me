"""Private journal service for 'Quiet Corner'.

Journal entries stay strictly private and are never sent to Telegram,
external analytics services, or AI APIs.
"""

from __future__ import annotations

import json
from datetime import date
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from models.database_models import JournalEntry
from services.database import get_session
from utils.date_utils import format_display_date, utc_now
from utils.validators import (
    MAX_LONG_TEXT_LENGTH,
    MAX_TITLE_LENGTH,
    validate_optional_text,
    validate_required_text,
)

JOURNAL_PROMPTS = (
    "What is on your mind today?",
    "What is making you feel uncertain?",
    "What went well today?",
    "What would make tomorrow a little easier?",
    "What are you curious about?",
    "What do you want to explore next?",
)


def create_journal_entry(
    content: str,
    entry_date: date,
    title: str = "",
    session_factory: Optional[sessionmaker] = None,
) -> tuple[Optional[JournalEntry], str]:
    ok_t, clean_title, err_t = validate_optional_text(title, "title", MAX_TITLE_LENGTH)
    if not ok_t:
        return None, err_t

    ok_c, clean_content, err_c = validate_required_text(content, "journal entry", MAX_LONG_TEXT_LENGTH)
    if not ok_c:
        return None, err_c

    now = utc_now()
    with get_session(session_factory) as session:
        entry = JournalEntry(
            title=clean_title,
            content=clean_content,
            entry_date=entry_date,
            created_at=now,
            updated_at=now,
        )
        session.add(entry)
        session.flush()
        session.refresh(entry)
        return entry, ""


def list_journal_entries(
    entry_date: Optional[date] = None,
    session_factory: Optional[sessionmaker] = None,
) -> list[JournalEntry]:
    stmt = select(JournalEntry)
    if entry_date is not None:
        stmt = stmt.where(JournalEntry.entry_date == entry_date)
    stmt = stmt.order_by(JournalEntry.entry_date.desc(), JournalEntry.created_at.desc())

    with get_session(session_factory) as session:
        return list(session.execute(stmt).scalars().all())


def update_journal_entry(
    entry_id: int,
    content: str,
    entry_date: date,
    title: str = "",
    session_factory: Optional[sessionmaker] = None,
) -> tuple[Optional[JournalEntry], str]:
    ok_t, clean_title, err_t = validate_optional_text(title, "title", MAX_TITLE_LENGTH)
    if not ok_t:
        return None, err_t

    ok_c, clean_content, err_c = validate_required_text(content, "journal entry", MAX_LONG_TEXT_LENGTH)
    if not ok_c:
        return None, err_c

    with get_session(session_factory) as session:
        entry = session.get(JournalEntry, entry_id)
        if entry is None:
            return None, "Journal entry not found."
        entry.title = clean_title
        entry.content = clean_content
        entry.entry_date = entry_date
        entry.updated_at = utc_now()
        session.flush()
        session.refresh(entry)
        return entry, ""


def delete_journal_entry(
    entry_id: int,
    session_factory: Optional[sessionmaker] = None,
) -> bool:
    with get_session(session_factory) as session:
        entry = session.get(JournalEntry, entry_id)
        if entry is None:
            return False
        session.delete(entry)
        return True


def export_journal_markdown(session_factory: Optional[sessionmaker] = None) -> str:
    entries = list_journal_entries(session_factory=session_factory)
    lines = ["# Quiet Corner — Private Journal Export", ""]
    if not entries:
        lines.append("_No journal entries recorded yet._")
        return "\n".join(lines)

    for entry in entries:
        heading = entry.title if entry.title else "Quiet reflection"
        lines.append(f"## {format_display_date(entry.entry_date)} — {heading}")
        lines.append("")
        lines.append(entry.content)
        lines.append("")
        lines.append("---")
        lines.append("")
    return "\n".join(lines)


def export_journal_json(session_factory: Optional[sessionmaker] = None) -> str:
    entries = list_journal_entries(session_factory=session_factory)
    payload = [
        {
            "id": e.id,
            "entry_date": e.entry_date.isoformat(),
            "title": e.title,
            "content": e.content,
            "created_at": e.created_at.isoformat(),
            "updated_at": e.updated_at.isoformat(),
        }
        for e in entries
    ]
    return json.dumps(payload, indent=2, ensure_ascii=False)
