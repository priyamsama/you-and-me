"""Tests for Little Wins achievement CRUD, private saving, and filtering."""

from __future__ import annotations

from datetime import date

from sqlalchemy import select

from models.database_models import NotificationLog
from services.achievement_service import (
    count_achievements,
    create_achievement,
    delete_achievement,
    get_monthly_summaries,
    list_achievements,
    update_achievement,
)
from services.database import get_session


def test_achievement_crud_and_private_save_never_logs_notification(session_factory):
    ach, err = create_achievement(
        title="Completed my first online course.",
        achievement_date=date(2027, 1, 15),
        description="Took my time and finished it steadily.",
        category="Learning",
        feeling="Proud",
        reflection="Small consistent steps really work.",
        session_factory=session_factory,
    )
    assert err == ""
    assert ach is not None
    assert count_achievements(session_factory=session_factory) == 1

    # Private save must never create notification logs
    with get_session(session_factory) as session:
        logs = list(session.execute(select(NotificationLog)).scalars().all())
    assert logs == []

    updated, uerr = update_achievement(
        ach.id,
        title="Completed my first course!",
        achievement_date=date(2027, 1, 15),
        description="Updated note",
        category="Learning",
        feeling="Grateful",
        reflection="Really glad I didn't rush.",
        session_factory=session_factory,
    )
    assert uerr == ""
    assert updated is not None and updated.feeling == "Grateful"

    create_achievement(
        title="Went for a calm evening run.",
        achievement_date=date(2027, 2, 3),
        category="Health",
        feeling="Happy",
        session_factory=session_factory,
    )

    jan_only = list_achievements(month_filter="2027-01", session_factory=session_factory)
    assert len(jan_only) == 1
    assert jan_only[0].category == "Learning"

    summaries = get_monthly_summaries(session_factory=session_factory)
    assert len(summaries) == 2
    assert summaries[0]["month_key"] == "2027-01"
    assert summaries[0]["count"] == 1

    assert delete_achievement(ach.id, session_factory=session_factory) is True
    assert count_achievements(session_factory=session_factory) == 1


def test_achievement_validation(session_factory):
    bad, err = create_achievement("", achievement_date=date(2027, 1, 1), session_factory=session_factory)
    assert bad is None
    assert "achievement title" in err.lower()
