"""Shared pytest fixtures with isolated temporary SQLite databases."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from sqlalchemy.orm import sessionmaker

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from models.database_models import Base  # noqa: E402
from services.database import create_db_engine  # noqa: E402
from utils.config import AppSettings  # noqa: E402


@pytest.fixture()
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "test_open_when.db"


@pytest.fixture()
def session_factory(db_path: Path):
    """Provide a real SQLite-backed sessionmaker so restart persistence can be tested."""
    engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    yield factory
    engine.dispose()


@pytest.fixture()
def mock_settings(db_path: Path) -> AppSettings:
    return AppSettings(
        database_url=f"sqlite:///{db_path.as_posix()}",
        timezone="Asia/Colombo",
        app_password_hash="",
        allow_unauthenticated_local=False,
        telegram_bot_token="123456:TEST_TOKEN_NOT_REAL",
        telegram_chat_id="987654321",
        telegram_win_cooldown_seconds=0,
        telegram_hug_cooldown_seconds=60,
        telegram_timeout_seconds=5,
        recipient_name="Muthe",
        sender_name="Priyam",
        countdown_target_date="2027-06-30",
        app_today_override=None,
    )


@pytest.fixture()
def unconfigured_settings(db_path: Path) -> AppSettings:
    return AppSettings(
        database_url=f"sqlite:///{db_path.as_posix()}",
        timezone="Asia/Colombo",
        app_password_hash="",
        allow_unauthenticated_local=False,
        telegram_bot_token="",
        telegram_chat_id="",
        telegram_win_cooldown_seconds=0,
        telegram_hug_cooldown_seconds=60,
        telegram_timeout_seconds=5,
        recipient_name="Muthe",
        sender_name="Priyam",
        countdown_target_date="2027-06-30",
        app_today_override=None,
    )
