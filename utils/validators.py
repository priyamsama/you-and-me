"""Input validation and safe escaping helpers."""

from __future__ import annotations

import html
from typing import Optional

MAX_TITLE_LENGTH = 140
MAX_SHORT_TEXT_LENGTH = 500
MAX_LONG_TEXT_LENGTH = 8000
MAX_TELEGRAM_TEXT_LENGTH = 3500


def clean_text(value: Optional[str], max_length: int = MAX_LONG_TEXT_LENGTH) -> str:
    """Normalize line endings, trim outer whitespace, and enforce length cap."""
    if value is None:
        return ""
    text = str(value).replace("\r\n", "\n").replace("\r", "\n").strip()
    # Remove null bytes if any
    text = text.replace("\x00", "")
    if len(text) > max_length:
        text = text[:max_length].rstrip()
    return text


def validate_required_text(
    value: Optional[str],
    field_name: str,
    max_length: int = MAX_TITLE_LENGTH,
) -> tuple[bool, str, str]:
    """Validate required user text.

    Returns (is_valid, cleaned_value, error_message).
    """
    cleaned = clean_text(value, max_length=max_length + 1)
    if not cleaned:
        return False, "", f"Please enter a {field_name}."
    if len(cleaned) > max_length:
        return False, "", f"{field_name.capitalize()} must be {max_length} characters or fewer."
    return True, cleaned, ""


def validate_optional_text(
    value: Optional[str],
    field_name: str,
    max_length: int = MAX_LONG_TEXT_LENGTH,
) -> tuple[bool, str, str]:
    """Validate optional user text with max length check."""
    cleaned = clean_text(value, max_length=max_length + 1)
    if len(cleaned) > max_length:
        return False, "", f"{field_name.capitalize()} must be {max_length} characters or fewer."
    return True, cleaned, ""


def escape_html(value: Optional[str]) -> str:
    """Escape text safely for rendering inside HTML templates."""
    if value is None:
        return ""
    return html.escape(str(value), quote=True)


def escape_html_paragraphs(text: Optional[str]) -> str:
    """Convert plain text into safe HTML paragraphs."""
    cleaned = escape_html(text)
    if not cleaned:
        return ""
    return cleaned.replace("\n", "<br/>")


def sanitize_telegram_text(value: Optional[str], max_length: int = 300) -> str:
    """Sanitize user-provided text for plain-text Telegram messages."""
    text = clean_text(value, max_length=max_length)
    # Strip ASCII control characters except newline/tab
    return "".join(ch for ch in text if ch in ("\n", "\t") or ord(ch) >= 32)
