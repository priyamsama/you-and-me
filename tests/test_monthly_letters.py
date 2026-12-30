"""Tests for server-side monthly letter unlock gating."""

from __future__ import annotations

from datetime import date

from utils.content_loader import get_monthly_letters_view_state, get_next_locked_monthly_letter


def test_all_monthly_letters_locked_before_2027():
    letters = get_monthly_letters_view_state(date(2026, 12, 31))
    assert len(letters) == 6
    for letter in letters:
        assert letter["unlocked"] is False
        # Future content must NEVER be exposed before unlock date
        assert "paragraphs" not in letter
        assert "greeting" not in letter
        assert "closing" not in letter

    next_locked = get_next_locked_monthly_letter(date(2026, 12, 31))
    assert next_locked is not None
    assert next_locked["month_name"] == "January 2027"


def test_progressive_unlocking_jan_to_jun():
    jan_view = get_monthly_letters_view_state(date(2027, 1, 1))
    assert jan_view[0]["unlocked"] is True
    assert "paragraphs" in jan_view[0]
    assert jan_view[1]["unlocked"] is False
    assert "paragraphs" not in jan_view[1]

    march_view = get_monthly_letters_view_state(date(2027, 3, 15))
    unlocked_ids = [l["id"] for l in march_view if l["unlocked"]]
    assert unlocked_ids == ["2027-01", "2027-02", "2027-03"]

    june_view = get_monthly_letters_view_state(date(2027, 6, 30))
    assert all(l["unlocked"] for l in june_view)
    assert get_next_locked_monthly_letter(date(2027, 6, 30)) is None
