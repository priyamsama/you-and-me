"""Achievement journal persistence service for 'Little Wins'."""

from __future__ import annotations

from collections import Counter
from datetime import date
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

from models.database_models import (
    ACHIEVEMENT_CATEGORIES,
    ACHIEVEMENT_FEELINGS,
    Achievement,
    NotificationLog,
)
from services.database import get_session
from utils.date_utils import utc_now
from utils.validators import (
    MAX_LONG_TEXT_LENGTH,
    MAX_TITLE_LENGTH,
    validate_optional_text,
    validate_required_text,
)


def create_achievement(
    title: str,
    achievement_date: date,
    description: str = "",
    category: str = "Personal Growth",
    feeling: str = "Proud",
    reflection: str = "",
    session_factory: Optional[sessionmaker] = None,
) -> tuple[Optional[Achievement], str]:
    ok, clean_title, err = validate_required_text(title, "achievement title", MAX_TITLE_LENGTH)
    if not ok:
        return None, err

    ok_d, clean_desc, err_d = validate_optional_text(description, "description", MAX_LONG_TEXT_LENGTH)
    if not ok_d:
        return None, err_d

    ok_r, clean_refl, err_r = validate_optional_text(reflection, "reflection", MAX_LONG_TEXT_LENGTH)
    if not ok_r:
        return None, err_r

    safe_cat = category if category in ACHIEVEMENT_CATEGORIES else "Other"
    safe_feel = feeling if feeling in ACHIEVEMENT_FEELINGS else "Proud"
    now = utc_now()

    with get_session(session_factory) as session:
        item = Achievement(
            title=clean_title,
            description=clean_desc,
            category=safe_cat,
            feeling=safe_feel,
            achievement_date=achievement_date,
            reflection=clean_refl,
            created_at=now,
            updated_at=now,
        )
        session.add(item)
        session.flush()
        session.refresh(item)
        return item, ""


def list_achievements(
    month_filter: str = "All",  # "YYYY-MM" or "All"
    category: str = "All",
    session_factory: Optional[sessionmaker] = None,
) -> list[Achievement]:
    stmt = select(Achievement)
    if category and category != "All":
        stmt = stmt.where(Achievement.category == category)

    stmt = stmt.order_by(Achievement.achievement_date.desc(), Achievement.created_at.desc())

    with get_session(session_factory) as session:
        items = list(session.execute(stmt).scalars().all())

    if month_filter and month_filter != "All":
        items = [a for a in items if a.achievement_date.strftime("%Y-%m") == month_filter]

    return items


def get_achievement(
    achievement_id: int,
    session_factory: Optional[sessionmaker] = None,
) -> Optional[Achievement]:
    with get_session(session_factory) as session:
        return session.get(Achievement, achievement_id)


def update_achievement(
    achievement_id: int,
    title: str,
    achievement_date: date,
    description: str = "",
    category: str = "Personal Growth",
    feeling: str = "Proud",
    reflection: str = "",
    session_factory: Optional[sessionmaker] = None,
) -> tuple[Optional[Achievement], str]:
    ok, clean_title, err = validate_required_text(title, "achievement title", MAX_TITLE_LENGTH)
    if not ok:
        return None, err

    ok_d, clean_desc, err_d = validate_optional_text(description, "description", MAX_LONG_TEXT_LENGTH)
    if not ok_d:
        return None, err_d

    ok_r, clean_refl, err_r = validate_optional_text(reflection, "reflection", MAX_LONG_TEXT_LENGTH)
    if not ok_r:
        return None, err_r

    safe_cat = category if category in ACHIEVEMENT_CATEGORIES else "Other"
    safe_feel = feeling if feeling in ACHIEVEMENT_FEELINGS else "Proud"

    with get_session(session_factory) as session:
        item = session.get(Achievement, achievement_id)
        if item is None:
            return None, "Achievement not found."
        item.title = clean_title
        item.description = clean_desc
        item.category = safe_cat
        item.feeling = safe_feel
        item.achievement_date = achievement_date
        item.reflection = clean_refl
        item.updated_at = utc_now()
        session.flush()
        session.refresh(item)
        return item, ""


def delete_achievement(
    achievement_id: int,
    session_factory: Optional[sessionmaker] = None,
) -> bool:
    with get_session(session_factory) as session:
        item = session.get(Achievement, achievement_id)
        if item is None:
            return False
        # Clean up related notification logs so no dangling references remain
        logs = session.execute(
            select(NotificationLog).where(
                NotificationLog.event_type == "achievement_share",
                NotificationLog.related_record_id == achievement_id,
            )
        ).scalars().all()
        for log in logs:
            session.delete(log)
        session.delete(item)
        return True


def count_achievements(session_factory: Optional[sessionmaker] = None) -> int:
    with get_session(session_factory) as session:
        return int(session.execute(select(func.count(Achievement.id))).scalar_one())


def get_available_months(session_factory: Optional[sessionmaker] = None) -> list[str]:
    with get_session(session_factory) as session:
        dates = session.execute(select(Achievement.achievement_date)).scalars().all()
    months = sorted({d.strftime("%Y-%m") for d in dates}, reverse=True)
    return months


def get_monthly_summaries(session_factory: Optional[sessionmaker] = None) -> list[dict]:
    items = list_achievements(session_factory=session_factory)
    month_counts: Counter[str] = Counter()
    month_labels: dict[str, str] = {}
    for item in items:
        key = item.achievement_date.strftime("%Y-%m")
        month_counts[key] += 1
        month_labels[key] = item.achievement_date.strftime("%B %Y")

    return [
        {"month_key": k, "month_label": month_labels[k], "count": month_counts[k]}
        for k in sorted(month_counts.keys())
    ]
