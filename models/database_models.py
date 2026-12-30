"""SQLAlchemy ORM models for Open When You Need Me.

Compatible with both SQLite (local development) and PostgreSQL (production).
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from utils.date_utils import utc_now

TASK_CATEGORIES = ("Career", "Higher Studies", "Learning", "Personal", "Health", "Other")
TASK_PRIORITIES = ("None", "Gentle", "Important")

ACHIEVEMENT_CATEGORIES = (
    "Career",
    "Higher Studies",
    "Learning",
    "Personal Growth",
    "Health",
    "Relationships",
    "Other",
)
ACHIEVEMENT_FEELINGS = ("Happy", "Proud", "Excited", "Relieved", "Grateful")


class Base(DeclarativeBase):
    """Base declarative class for all ORM models."""


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(140), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    category: Mapped[str] = mapped_column(String(40), nullable=False, default="Personal", index=True)
    priority: Mapped[str] = mapped_column(String(20), nullable=False, default="None")
    due_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True, index=True)
    completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=utc_now, onupdate=utc_now
    )


class Achievement(Base):
    __tablename__ = "achievements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(140), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    category: Mapped[str] = mapped_column(String(40), nullable=False, default="Personal Growth", index=True)
    feeling: Mapped[str] = mapped_column(String(30), nullable=False, default="Proud")
    achievement_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    reflection: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=utc_now, onupdate=utc_now
    )


class JournalEntry(Base):
    __tablename__ = "journal_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(140), nullable=False, default="")
    content: Mapped[str] = mapped_column(Text, nullable=False)
    entry_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=utc_now, onupdate=utc_now
    )


class FavouriteLetter(Base):
    __tablename__ = "favourite_letters"
    __table_args__ = (UniqueConstraint("letter_id", name="uq_favourite_letter_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    letter_id: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utc_now)


class TimeCapsule(Base):
    __tablename__ = "time_capsules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utc_now)
    unlock_at: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    sealed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class NotificationLog(Base):
    __tablename__ = "notification_logs"
    __table_args__ = (
        UniqueConstraint("idempotency_key", name="uq_notification_idempotency_key"),
        Index("ix_notification_event_record", "event_type", "related_record_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    related_record_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    idempotency_key: Mapped[str] = mapped_column(String(120), nullable=False)
    delivery_status: Mapped[str] = mapped_column(String(24), nullable=False, default="pending")
    attempted_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utc_now)
    delivered_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    error_summary: Mapped[str] = mapped_column(String(300), nullable=False, default="")
