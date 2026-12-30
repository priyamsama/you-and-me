"""Tests for Quiet Corner journal, favourites, and editable JSON content."""

from __future__ import annotations

import json
from datetime import date

from services.favourite_service import get_favourite_letter_ids, toggle_favourite_letter
from services.journal_service import (
    create_journal_entry,
    delete_journal_entry,
    export_journal_json,
    export_journal_markdown,
    list_journal_entries,
    update_journal_entry,
)
from utils.content_loader import (
    get_daily_reminder,
    load_closing_letter,
    load_open_when_letters,
    load_reminders,
    load_through_my_eyes,
    load_welcome_letter,
)


def test_content_files_meet_requirements():
    welcome = load_welcome_letter()
    assert "Happy New Year, Muthe!" in welcome["title"]
    assert welcome["signature"] == "Priyam"

    letters = load_open_when_letters()
    assert len(letters) >= 18
    ids = [l["id"] for l in letters]
    assert len(ids) == len(set(ids))
    for l in letters:
        assert l["title"] and l["category"] and l["greeting"] and l["body"] and l["signature"]

    reminders = load_reminders()
    assert len(reminders) >= 50
    assert len(reminders) == len(set(reminders))

    assert get_daily_reminder(date(2027, 1, 15)) == get_daily_reminder(date(2027, 1, 15))

    eyes = load_through_my_eyes()
    assert len(eyes) >= 7

    closing = load_closing_letter()
    assert closing["signature"] == "Priyam"


def test_favourite_letters_toggle(session_factory):
    assert toggle_favourite_letter("doubt-yourself", session_factory=session_factory) is True
    assert "doubt-yourself" in get_favourite_letter_ids(session_factory=session_factory)
    assert toggle_favourite_letter("doubt-yourself", session_factory=session_factory) is False
    assert "doubt-yourself" not in get_favourite_letter_ids(session_factory=session_factory)


def test_journal_crud_and_export(session_factory):
    entry, err = create_journal_entry(
        content="Feeling curious today.",
        entry_date=date(2027, 1, 4),
        title="Morning note",
        session_factory=session_factory,
    )
    assert err == "" and entry is not None

    updated, uerr = update_journal_entry(
        entry.id,
        content="Feeling curious and calm today.",
        entry_date=date(2027, 1, 4),
        title="Morning note",
        session_factory=session_factory,
    )
    assert uerr == "" and updated is not None

    by_date = list_journal_entries(entry_date=date(2027, 1, 4), session_factory=session_factory)
    assert len(by_date) == 1
    assert "calm" in by_date[0].content

    md = export_journal_markdown(session_factory=session_factory)
    assert "Morning note" in md
    assert "Feeling curious and calm today." in md

    raw_json = export_journal_json(session_factory=session_factory)
    parsed = json.loads(raw_json)
    assert len(parsed) == 1

    assert delete_journal_entry(entry.id, session_factory=session_factory) is True
    assert list_journal_entries(session_factory=session_factory) == []
