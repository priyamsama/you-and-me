"""Tests for My Little Steps task persistence, filtering, and validation."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from sqlalchemy.orm import sessionmaker

from services.database import create_db_engine
from services.task_service import (
    create_task,
    delete_task,
    gentle_progress_message,
    get_task_stats,
    list_tasks,
    set_task_completed,
    update_task,
)


def test_task_crud_and_persistence_across_restart(db_path: Path, session_factory):
    today = date(2027, 1, 10)
    task, err = create_task(
        title="Explore Master's programmes",
        description="Bookmark 2 courses that feel interesting.",
        category="Higher Studies",
        priority="Gentle",
        due_date=today,
        session_factory=session_factory,
    )
    assert err == ""
    assert task is not None

    # Simulate application restart with a fresh engine & sessionmaker pointing at same SQLite file
    fresh_engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    fresh_factory = sessionmaker(bind=fresh_engine, autoflush=False, autocommit=False, expire_on_commit=False)
    try:
        items = list_tasks(view="today", today=today, session_factory=fresh_factory)
        assert len(items) == 1
        assert items[0].title == "Explore Master's programmes"

        updated, uerr = update_task(
            task.id,
            title="Explore two Master's programmes",
            description="No rush.",
            category="Higher Studies",
            priority="Important",
            due_date=today + timedelta(days=3),
            session_factory=fresh_factory,
        )
        assert uerr == ""
        assert updated is not None
        assert updated.priority == "Important"

        assert list_tasks(view="today", today=today, session_factory=fresh_factory) == []
        upcoming = list_tasks(view="upcoming", today=today, session_factory=fresh_factory)
        assert len(upcoming) == 1

        done = set_task_completed(task.id, True, session_factory=fresh_factory)
        assert done is not None and done.completed is True
        assert get_task_stats(session_factory=fresh_factory) == {"total": 1, "completed": 1, "remaining": 0}
        assert len(list_tasks(view="completed", today=today, session_factory=fresh_factory)) == 1

        reopened = set_task_completed(task.id, False, session_factory=fresh_factory)
        assert reopened is not None and reopened.completed is False

        assert delete_task(task.id, session_factory=fresh_factory) is True
        assert get_task_stats(session_factory=fresh_factory)["total"] == 0
    finally:
        fresh_engine.dispose()


def test_task_validation_and_search(session_factory):
    bad, err = create_task("   ", session_factory=session_factory)
    assert bad is None
    assert "task title" in err.lower()

    too_long, err_long = create_task("x" * 200, session_factory=session_factory)
    assert too_long is None
    assert "140" in err_long

    create_task("Morning walk", "Fresh air", category="Health", session_factory=session_factory)
    create_task("Read Python chapter", "SQLAlchemy notes", category="Learning", session_factory=session_factory)

    found = list_tasks(search="sqlalchemy", session_factory=session_factory)
    assert len(found) == 1
    assert found[0].category == "Learning"

    assert "three" in gentle_progress_message(3).lower()
    assert "no rush" in gentle_progress_message(0).lower()
