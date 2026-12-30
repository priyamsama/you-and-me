"""Six-month reflection summary and export helper."""

from __future__ import annotations

import json
from datetime import date
from typing import Optional

from sqlalchemy.orm import sessionmaker

from services.achievement_service import get_monthly_summaries, list_achievements
from services.task_service import get_task_stats
from services.time_capsule_service import list_time_capsules_safe
from utils.date_utils import format_display_date


def build_six_month_summary(
    reference_date: date,
    session_factory: Optional[sessionmaker] = None,
) -> dict:
    task_stats = get_task_stats(session_factory=session_factory)
    achievements = list_achievements(session_factory=session_factory)
    monthly_summaries = get_monthly_summaries(session_factory=session_factory)
    capsules = list_time_capsules_safe(reference_date, session_factory=session_factory)
    unlocked_capsules = [c for c in capsules if c.unlocked and c.content]

    return {
        "completed_tasks": task_stats["completed"],
        "total_achievements": len(achievements),
        "achievements": achievements,
        "monthly_summaries": monthly_summaries,
        "unlocked_capsules": unlocked_capsules,
        "sealed_capsule_count": len([c for c in capsules if not c.unlocked]),
    }


def export_achievements_markdown(
    session_factory: Optional[sessionmaker] = None,
) -> str:
    achievements = list_achievements(session_factory=session_factory)
    lines = ["# Little Wins & Reflections — Open When You Need Me", ""]
    if not achievements:
        lines.append("_No achievements recorded yet._")
        return "\n".join(lines)

    for item in achievements:
        lines.append(f"## {format_display_date(item.achievement_date)} — {item.title}")
        lines.append(f"- **Category:** {item.category}")
        lines.append(f"- **Feeling:** {item.feeling}")
        if item.description:
            lines.append("")
            lines.append(item.description)
        if item.reflection:
            lines.append("")
            lines.append(f"> Reflection: {item.reflection}")
        lines.append("")
        lines.append("---")
        lines.append("")
    return "\n".join(lines)


def export_achievements_json(
    session_factory: Optional[sessionmaker] = None,
) -> str:
    achievements = list_achievements(session_factory=session_factory)
    payload = [
        {
            "id": a.id,
            "title": a.title,
            "description": a.description,
            "category": a.category,
            "feeling": a.feeling,
            "achievement_date": a.achievement_date.isoformat(),
            "reflection": a.reflection,
            "created_at": a.created_at.isoformat(),
        }
        for a in achievements
    ]
    return json.dumps(payload, indent=2, ensure_ascii=False)
