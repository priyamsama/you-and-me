"""Centralised runtime configuration loader.

Reads values from environment variables (loaded via python-dotenv from .env)
and optionally from Streamlit secrets (st.secrets) when running inside Streamlit.
Secrets are never logged or exposed to frontend HTML.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
CONTENT_DIR = BASE_DIR / "content"
ASSETS_DIR = BASE_DIR / "assets"
DECORATIONS_DIR = ASSETS_DIR / "decorations"
DATA_DIR = BASE_DIR / "data"

load_dotenv(BASE_DIR / ".env", override=False)


def _get_raw(key: str, default: str = "") -> str:
    """Lookup key in environment first, then Streamlit secrets if available."""
    env_val = os.getenv(key)
    if env_val is not None and env_val != "":
        return str(env_val)

    try:
        import streamlit as st  # Local import keeps non-Streamlit tests fast

        if key in st.secrets:
            secret_val = st.secrets[key]
            if secret_val is not None:
                return str(secret_val)
    except Exception:
        # Running outside Streamlit or secrets.toml does not exist
        pass

    return default


def _get_bool(key: str, default: bool = False) -> bool:
    raw = _get_raw(key, "true" if default else "false").strip().lower()
    return raw in {"1", "true", "yes", "on"}


def _get_int(key: str, default: int) -> int:
    raw = _get_raw(key, str(default)).strip()
    try:
        return int(raw)
    except ValueError:
        return default


def _normalize_database_url(raw_url: str) -> str:
    """Ensure SQLite parent folder exists and handle legacy postgres:// URLs."""
    url = raw_url.strip()
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+psycopg://", 1)
    elif url.startswith("postgresql://") and "+psycopg" not in url and "+psycopg2" not in url:
        # SQLAlchemy 2.0 defaults plain postgresql:// to psycopg2; select psycopg v3 if installed.
        try:
            import psycopg  # noqa: F401
            url = url.replace("postgresql://", "postgresql+psycopg://", 1)
        except ImportError:
            pass

    if url.startswith("sqlite:///"):
        db_path_str = url.replace("sqlite:///", "", 1)
        if db_path_str and db_path_str != ":memory:":
            db_path = Path(db_path_str)
            if not db_path.is_absolute():
                db_path = BASE_DIR / db_path
            db_path.parent.mkdir(parents=True, exist_ok=True)
            return f"sqlite:///{db_path.as_posix()}"

    return url


@dataclass(frozen=True)
class AppSettings:
    database_url: str
    timezone: str
    app_password_hash: str
    allow_unauthenticated_local: bool
    telegram_bot_token: str
    telegram_chat_id: str
    telegram_win_cooldown_seconds: int
    telegram_hug_cooldown_seconds: int
    telegram_timeout_seconds: int
    recipient_name: str
    sender_name: str
    countdown_target_date: str
    app_today_override: Optional[str]

    @property
    def telegram_configured(self) -> bool:
        return bool(self.telegram_bot_token.strip() and self.telegram_chat_id.strip())

    @property
    def auth_configured(self) -> bool:
        return bool(self.app_password_hash.strip())

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite:")


def get_settings() -> AppSettings:
    """Build current settings snapshot from env and Streamlit secrets."""
    default_db = f"sqlite:///{(DATA_DIR / 'open_when.db').as_posix()}"
    raw_db = _get_raw("DATABASE_URL", default_db)
    override = _get_raw("APP_TODAY_OVERRIDE", "").strip() or None

    return AppSettings(
        database_url=_normalize_database_url(raw_db),
        timezone=_get_raw("APP_TIMEZONE", "Asia/Colombo").strip() or "Asia/Colombo",
        app_password_hash=_get_raw("APP_PASSWORD_HASH", "").strip(),
        allow_unauthenticated_local=_get_bool("ALLOW_UNAUTHENTICATED_LOCAL", False),
        telegram_bot_token=_get_raw("TELEGRAM_BOT_TOKEN", "").strip(),
        telegram_chat_id=_get_raw("TELEGRAM_CHAT_ID", "").strip(),
        telegram_win_cooldown_seconds=max(0, _get_int("TELEGRAM_WIN_COOLDOWN_SECONDS", 10)),
        telegram_hug_cooldown_seconds=max(0, _get_int("TELEGRAM_HUG_COOLDOWN_SECONDS", 60)),
        telegram_timeout_seconds=max(2, _get_int("TELEGRAM_TIMEOUT_SECONDS", 8)),
        recipient_name=_get_raw("RECIPIENT_NAME", "Muthe").strip() or "Muthe",
        sender_name=_get_raw("SENDER_NAME", "Priyam").strip() or "Priyam",
        countdown_target_date=_get_raw("COUNTDOWN_TARGET_DATE", "2027-06-30").strip() or "2027-06-30",
        app_today_override=override,
    )
