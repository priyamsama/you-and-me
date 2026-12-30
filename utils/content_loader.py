"""Load editable JSON personal content files with server-side unlock gating."""

from __future__ import annotations

import hashlib
import json
import random
from datetime import date
from pathlib import Path
from typing import Any

from utils.config import CONTENT_DIR, DECORATIONS_DIR
from utils.date_utils import is_unlocked, parse_iso_date


def _read_json(filename: str, fallback: Any) -> Any:
    path: Path = CONTENT_DIR / filename
    if not path.exists():
        return fallback
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return fallback


def load_svg(filename: str) -> str:
    """Load an original local SVG decoration safely."""
    path: Path = DECORATIONS_DIR / filename
    if not path.exists():
        return ""
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def load_welcome_letter() -> dict[str, Any]:
    return _read_json(
        "welcome_letter.json",
        {
            "eyebrow": "January 1, 2027",
            "title": "Happy New Year, Muthe!",
            "subtitle": "A little corner of the world, made just for you.",
            "greeting": "Dear Muthe,",
            "paragraphs": ["I believe in you."],
            "closing": "With love,",
            "signature": "Priyam ♡",
            "envelope_label": "For Muthe",
        },
    )


def load_open_when_letters() -> list[dict[str, Any]]:
    data = _read_json("letters.json", [])
    return data if isinstance(data, list) else []


def load_reminders() -> list[str]:
    data = _read_json("reminders.json", [])
    return [str(item).strip() for item in data if str(item).strip()] if isinstance(data, list) else []


def get_daily_reminder(reference_date: date) -> str:
    """Return one deterministic, consistent encouraging message per day."""
    reminders = load_reminders()
    if not reminders:
        return "You are allowed to grow at your own pace."
    digest = hashlib.sha256(reference_date.isoformat().encode("utf-8")).hexdigest()
    index = int(digest, 16) % len(reminders)
    return reminders[index]


def get_random_reminder(exclude: str | None = None) -> str:
    reminders = load_reminders()
    if not reminders:
        return "You are allowed to grow at your own pace."
    candidates = [r for r in reminders if r != exclude] if len(reminders) > 1 and exclude else reminders
    return random.choice(candidates)


def load_through_my_eyes() -> list[dict[str, Any]]:
    data = _read_json("through_my_eyes.json", [])
    return data if isinstance(data, list) else []


def get_monthly_letters_view_state(reference_date: date) -> list[dict[str, Any]]:
    """Return monthly letter metadata with STRICT server-side content gating.

    Future letter body fields (greeting, paragraphs, closing, signature) are
    omitted completely before unlock_date so they are never sent to the client.
    """
    raw_letters = _read_json("monthly_letters.json", [])
    if not isinstance(raw_letters, list):
        return []

    result: list[dict[str, Any]] = []
    for item in raw_letters:
        unlock_dt = parse_iso_date(str(item.get("unlock_date", "")))
        unlocked = bool(unlock_dt and is_unlocked(unlock_dt, reference_date))

        entry: dict[str, Any] = {
            "id": item.get("id", ""),
            "month_name": item.get("month_name", ""),
            "theme": item.get("theme", ""),
            "unlock_date": item.get("unlock_date", ""),
            "unlocked": unlocked,
        }
        if unlocked:
            entry["greeting"] = item.get("greeting", "Dear Muthe,")
            entry["paragraphs"] = item.get("paragraphs", [])
            entry["closing"] = item.get("closing") or "With love,"
            entry["signature"] = item.get("signature") or "Priyam ♡"
        result.append(entry)

    return result


def get_next_locked_monthly_letter(reference_date: date) -> dict[str, Any] | None:
    """Return metadata of the soonest locked monthly letter, if any."""
    letters = get_monthly_letters_view_state(reference_date)
    for item in letters:
        if not item["unlocked"]:
            return item
    return None


def load_closing_letter() -> dict[str, Any]:
    return _read_json(
        "closing_letter.json",
        {
            "title": "Six Months Later, Muthe",
            "subtitle": "A quiet closing note",
            "greeting": "Dearest Muthe,",
            "paragraphs": ["Keep coming back whenever you need a quiet place to breathe."],
            "closing": "With love,",
            "signature": "Priyam ♡",
        },
    )
