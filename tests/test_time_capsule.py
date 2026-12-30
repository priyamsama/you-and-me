"""Tests for Future Me time capsule server-side unlock enforcement."""

from __future__ import annotations

from datetime import date

from services.time_capsule_service import (
    create_time_capsule,
    delete_time_capsule,
    list_time_capsules_safe,
)


def test_time_capsule_withholds_content_before_unlock_date(session_factory):
    created, err = create_time_capsule(
        content="Dear future Muthe, I hope you feel lighter.",
        unlock_at=date(2027, 6, 30),
        reference_date=date(2027, 1, 1),
        session_factory=session_factory,
    )
    assert err == ""
    assert created is not None

    # Before unlock date: content must be strictly withheld
    before = list_time_capsules_safe(date(2027, 6, 29), session_factory=session_factory)
    assert len(before) == 1
    assert before[0].unlocked is False
    assert before[0].content is None
    assert before[0].days_remaining == 1

    # On unlock date: content becomes visible
    after = list_time_capsules_safe(date(2027, 6, 30), session_factory=session_factory)
    assert len(after) == 1
    assert after[0].unlocked is True
    assert after[0].content == "Dear future Muthe, I hope you feel lighter."

    # Emergency delete
    assert delete_time_capsule(created.id, session_factory=session_factory) is True
    assert list_time_capsules_safe(date(2027, 6, 30), session_factory=session_factory) == []


def test_time_capsule_rejects_past_or_today_date_and_empty_text(session_factory):
    cap, err = create_time_capsule(
        content="   ",
        unlock_at=date(2027, 6, 30),
        reference_date=date(2027, 1, 1),
        session_factory=session_factory,
    )
    assert cap is None and err

    cap2, err2 = create_time_capsule(
        content="Hello",
        unlock_at=date(2027, 1, 1),
        reference_date=date(2027, 1, 1),
        session_factory=session_factory,
    )
    assert cap2 is None and "future" in err2.lower()
