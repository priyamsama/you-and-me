"""SQLAlchemy database engine, session factory, and automatic schema init."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator, Optional

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from models.database_models import Base
from utils.config import get_settings

_engine: Optional[Engine] = None
_SessionFactory: Optional[sessionmaker[Session]] = None
_current_url: Optional[str] = None


def create_db_engine(database_url: str) -> Engine:
    """Create a configured SQLAlchemy engine for SQLite or PostgreSQL."""
    is_sqlite = database_url.startswith("sqlite:")
    connect_args = {"check_same_thread": False} if is_sqlite else {}
    engine_kwargs = {"pool_pre_ping": True} if not is_sqlite else {}

    engine = create_engine(
        database_url,
        connect_args=connect_args,
        future=True,
        **engine_kwargs,
    )

    if is_sqlite:
        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


def init_db(database_url: Optional[str] = None) -> Engine:
    """Initialise global engine & session factory and create tables if needed."""
    global _engine, _SessionFactory, _current_url

    url = database_url or get_settings().database_url
    if _engine is None or _current_url != url:
        if _engine is not None:
            _engine.dispose()
        _engine = create_db_engine(url)
        _SessionFactory = sessionmaker(
            bind=_engine,
            autoflush=False,
            autocommit=False,
            expire_on_commit=False,
        )
        _current_url = url

    Base.metadata.create_all(bind=_engine)
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    if _SessionFactory is None:
        init_db()
    assert _SessionFactory is not None
    return _SessionFactory


@contextmanager
def get_session(session_factory: Optional[sessionmaker[Session]] = None) -> Iterator[Session]:
    """Provide a transactional SQLAlchemy session scope."""
    factory = session_factory or get_session_factory()
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def reset_engine() -> None:
    """Dispose global engine (useful for tests or config reloads)."""
    global _engine, _SessionFactory, _current_url
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _SessionFactory = None
    _current_url = None
