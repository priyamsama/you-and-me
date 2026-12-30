"""Private task persistence service for 'My Little Steps'."""

from __future__ import annotations

from datetime import date
from typing import Optional

from sqlalchemy import func, or_, select
from sqlalchemy.orm import sessionmaker

from models.database_models import TASK_CATEGORIES, TASK_PRIORITIES, Task
from services.database import get_session
from utils.date_utils import utc_now
from utils.validators import (
    MAX_LONG_TEXT_LENGTH,
    MAX_TITLE_LENGTH,
    validate_optional_text,
    validate_required_text,
)


def create_task(
    title: str,
    description: str = "",
    category: str = "Personal",
    priority: str = "None",
    due_date: Optional[date] = None,
    session_factory: Optional[sessionmaker] = None,
) -> tuple[Optional[Task], str]:
    ok, clean_title, err = validate_required_text(title, "task title", MAX_TITLE_LENGTH)
    if not ok:
        return None, err

    ok_desc, clean_desc, err_desc = validate_optional_text(description, "notes", MAX_LONG_TEXT_LENGTH)
    if not ok_desc:
        return None, err_desc

    safe_cat = category if category in TASK_CATEGORIES else "Other"
    safe_prio = priority if priority in TASK_PRIORITIES else "None"
    now = utc_now()

    with get_session(session_factory) as session:
        task = Task(
            title=clean_title,
            description=clean_desc,
            category=safe_cat,
            priority=safe_prio,
            due_date=due_date,
            completed=False,
            completed_at=None,
            created_at=now,
            updated_at=now,
        )
        session.add(task)
        session.flush()
        session.refresh(task)
        return task, ""


def list_tasks(
    view: str = "all",  # "today", "upcoming", "all", "completed"
    today: Optional[date] = None,
    category: Optional[str] = None,
    priority: Optional[str] = None,
    search: str = "",
    session_factory: Optional[sessionmaker] = None,
) -> list[Task]:
    ref_today = today or utc_now().date()
    stmt = select(Task)

    if view == "today":
        stmt = stmt.where(Task.completed.is_(False), Task.due_date == ref_today)
    elif view == "upcoming":
        stmt = stmt.where(Task.completed.is_(False), Task.due_date.is_not(None), Task.due_date > ref_today)
    elif view == "completed":
        stmt = stmt.where(Task.completed.is_(True))
    # "all" includes everything

    if category and category != "All":
        stmt = stmt.where(Task.category == category)

    if priority and priority != "All":
        stmt = stmt.where(Task.priority == priority)

    q = (search or "").strip()
    if q:
        pattern = f"%{q}%"
        stmt = stmt.where(or_(Task.title.ilike(pattern), Task.description.ilike(pattern)))

    if view == "completed":
        stmt = stmt.order_by(Task.completed_at.desc(), Task.updated_at.desc())
    else:
        stmt = stmt.order_by(
            Task.completed.asc(),
            Task.due_date.asc().nulls_last(),
            Task.created_at.desc(),
        )

    with get_session(session_factory) as session:
        return list(session.execute(stmt).scalars().all())


def update_task(
    task_id: int,
    title: str,
    description: str = "",
    category: str = "Personal",
    priority: str = "None",
    due_date: Optional[date] = None,
    session_factory: Optional[sessionmaker] = None,
) -> tuple[Optional[Task], str]:
    ok, clean_title, err = validate_required_text(title, "task title", MAX_TITLE_LENGTH)
    if not ok:
        return None, err

    ok_desc, clean_desc, err_desc = validate_optional_text(description, "notes", MAX_LONG_TEXT_LENGTH)
    if not ok_desc:
        return None, err_desc

    safe_cat = category if category in TASK_CATEGORIES else "Other"
    safe_prio = priority if priority in TASK_PRIORITIES else "None"

    with get_session(session_factory) as session:
        task = session.get(Task, task_id)
        if task is None:
            return None, "Task not found."
        task.title = clean_title
        task.description = clean_desc
        task.category = safe_cat
        task.priority = safe_prio
        task.due_date = due_date
        task.updated_at = utc_now()
        session.flush()
        session.refresh(task)
        return task, ""


def set_task_completed(
    task_id: int,
    completed: bool,
    session_factory: Optional[sessionmaker] = None,
) -> Optional[Task]:
    with get_session(session_factory) as session:
        task = session.get(Task, task_id)
        if task is None:
            return None
        task.completed = bool(completed)
        task.completed_at = utc_now() if completed else None
        task.updated_at = utc_now()
        session.flush()
        session.refresh(task)
        return task


def delete_task(
    task_id: int,
    session_factory: Optional[sessionmaker] = None,
) -> bool:
    with get_session(session_factory) as session:
        task = session.get(Task, task_id)
        if task is None:
            return False
        session.delete(task)
        return True


def get_task_stats(session_factory: Optional[sessionmaker] = None) -> dict[str, int]:
    with get_session(session_factory) as session:
        total = session.execute(select(func.count(Task.id))).scalar_one()
        completed = session.execute(
            select(func.count(Task.id)).where(Task.completed.is_(True))
        ).scalar_one()
        return {
            "total": int(total),
            "completed": int(completed),
            "remaining": int(total - completed),
        }


def gentle_progress_message(completed_count: int) -> str:
    """Kind, non-pressuring progress message."""
    if completed_count == 0:
        return "No rush at all. Even picking one tiny step today is a gentle start."
    if completed_count == 1:
        return "You completed 1 little step. That is something worth appreciating."
    words = {2: "two", 3: "three", 4: "four", 5: "five"}
    label = words.get(completed_count, str(completed_count))
    return f"You completed {label} little steps. That is something worth appreciating."
