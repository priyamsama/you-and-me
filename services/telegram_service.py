"""Telegram Bot API notification service.

Strict privacy contract:
- ONLY explicitly confirmed Little Wins and Hug requests are ever sent.
- Private journals, tasks, opened letters, favourites, and time capsules are never sent.
- Credentials are read solely on the backend and never exposed in errors, logs, or UI.
- Delivery status is reported honestly based on Telegram's actual response.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Optional

import requests
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from models.database_models import Achievement, NotificationLog
from services.database import get_session
from utils.config import AppSettings, get_settings
from utils.date_utils import format_display_date, utc_now
from utils.validators import MAX_TELEGRAM_TEXT_LENGTH, sanitize_telegram_text

TELEGRAM_API_BASE = "https://api.telegram.org"


@dataclass(frozen=True)
class NotificationResult:
    success: bool
    status: str  # "delivered", "failed", "duplicate", "rate_limited", "unconfigured"
    message: str
    log_id: Optional[int] = None


def validate_telegram_config(settings: Optional[AppSettings] = None) -> tuple[bool, str]:
    """Validate Telegram configuration without leaking secret values."""
    cfg = settings or get_settings()
    if not cfg.telegram_bot_token.strip():
        return False, "Telegram bot token is not configured."
    if ":" not in cfg.telegram_bot_token.strip():
        return False, "Telegram bot token format looks invalid."
    if not cfg.telegram_chat_id.strip():
        return False, "Telegram chat ID is not configured."
    return True, "Telegram configuration looks ready."


def format_achievement_message(
    title: str,
    category: str,
    feeling: str,
    achievement_date: date,
    recipient_name: str = "Muthu",
) -> str:
    """Format a safe, warm plain-text Telegram message for a shared Little Win."""
    safe_title = sanitize_telegram_text(title, max_length=200)
    safe_cat = sanitize_telegram_text(category, max_length=60)
    safe_feeling = sanitize_telegram_text(feeling, max_length=40)
    display_date = format_display_date(achievement_date)

    msg = (
        f"Muthu has a little win! 🤍\n\n"
        f"Achievement: {safe_title}\n\n"
        f"Category: {safe_cat}\n\n"
        f"Feeling: {safe_feeling}\n\n"
        f"Date: {display_date}\n\n"
        f"A little step towards his future. 🌱"
    )
    return msg[:MAX_TELEGRAM_TEXT_LENGTH]


def format_hug_message() -> str:
    """Exact hug-request Telegram message with no additional private details."""
    return "Your Muthe is sending you a little hug request. 🤍"


def _send_telegram_http(
    text: str,
    bot_token: str,
    chat_id: str,
    timeout_seconds: int = 8,
    http_post=None,
) -> tuple[bool, str]:
    """Execute the Bot API sendMessage call safely without logging the token."""
    url = f"{TELEGRAM_API_BASE}/bot{bot_token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text[:MAX_TELEGRAM_TEXT_LENGTH],
        "disable_web_page_preview": True,
    }
    post_fn = http_post or requests.post

    try:
        response = post_fn(url, json=payload, timeout=timeout_seconds)
    except requests.Timeout:
        return False, "Telegram request timed out."
    except requests.RequestException:
        return False, "Could not reach Telegram right now."

    if response.status_code != 200:
        return False, f"Telegram returned HTTP {response.status_code}."

    try:
        body = response.json()
    except ValueError:
        return False, "Telegram returned an unexpected response."

    if not body.get("ok"):
        desc = sanitize_telegram_text(body.get("description", "Delivery rejected."), max_length=120)
        return False, f"Telegram rejected the message: {desc}"

    return True, ""


def _check_rate_limit(
    event_type: str,
    cooldown_seconds: int,
    session_factory: Optional[sessionmaker] = None,
) -> tuple[bool, int]:
    """Return (is_allowed, seconds_remaining) based on recent attempts."""
    if cooldown_seconds <= 0:
        return True, 0

    cutoff = utc_now() - timedelta(seconds=cooldown_seconds)
    with get_session(session_factory) as session:
        latest = session.execute(
            select(NotificationLog)
            .where(
                NotificationLog.event_type == event_type,
                NotificationLog.delivery_status == "delivered",
                NotificationLog.attempted_at >= cutoff,
            )
            .order_by(NotificationLog.attempted_at.desc())
            .limit(1)
        ).scalar_one_or_none()

        if latest is None:
            return True, 0

        elapsed = (utc_now() - latest.attempted_at).total_seconds()
        remaining = max(1, int(cooldown_seconds - elapsed + 0.99))
        return False, remaining


def get_achievement_share_status(
    achievement_id: int,
    session_factory: Optional[sessionmaker] = None,
) -> Optional[NotificationLog]:
    """Return the latest notification log entry for a given achievement."""
    with get_session(session_factory) as session:
        return session.execute(
            select(NotificationLog)
            .where(
                NotificationLog.event_type == "achievement_share",
                NotificationLog.related_record_id == achievement_id,
            )
            .order_by(NotificationLog.attempted_at.desc())
            .limit(1)
        ).scalar_one_or_none()


def send_achievement_share(
    achievement_id: int,
    settings: Optional[AppSettings] = None,
    session_factory: Optional[sessionmaker] = None,
    http_post=None,
    is_retry: bool = False,
) -> NotificationResult:
    """Send an explicitly approved Little Win notification to Priyam.

    Prevents duplicate deliveries for the same achievement while allowing
    explicit manual retry after a failed attempt.
    """
    cfg = settings or get_settings()
    ok_cfg, cfg_err = validate_telegram_config(cfg)
    if not ok_cfg:
        return NotificationResult(
            success=False,
            status="unconfigured",
            message=f"Saved privately, but sharing is unavailable: {cfg_err}",
        )

    idempotency_key = f"achievement_share:{achievement_id}"

    with get_session(session_factory) as session:
        achievement = session.get(Achievement, achievement_id)
        if achievement is None:
            return NotificationResult(
                success=False,
                status="failed",
                message="Could not find that achievement to share.",
            )

        existing = session.execute(
            select(NotificationLog).where(NotificationLog.idempotency_key == idempotency_key)
        ).scalar_one_or_none()

        if existing and existing.delivery_status == "delivered":
            return NotificationResult(
                success=True,
                status="duplicate",
                message="This little win was already shared with Priyam.",
                log_id=existing.id,
            )

        ach_snapshot = (
            achievement.title,
            achievement.category,
            achievement.feeling,
            achievement.achievement_date,
        )

    if not is_retry:
        allowed, wait_sec = _check_rate_limit(
            "achievement_share",
            cfg.telegram_win_cooldown_seconds,
            session_factory=session_factory,
        )
        if not allowed:
            return NotificationResult(
                success=False,
                status="rate_limited",
                message=f"Please wait {wait_sec}s before sharing another win.",
            )

    message_text = format_achievement_message(*ach_snapshot, recipient_name=cfg.recipient_name)
    sent, err_summary = _send_telegram_http(
        text=message_text,
        bot_token=cfg.telegram_bot_token,
        chat_id=cfg.telegram_chat_id,
        timeout_seconds=cfg.telegram_timeout_seconds,
        http_post=http_post,
    )

    now = utc_now()
    with get_session(session_factory) as session:
        existing = session.execute(
            select(NotificationLog).where(NotificationLog.idempotency_key == idempotency_key)
        ).scalar_one_or_none()

        if existing is None:
            log = NotificationLog(
                event_type="achievement_share",
                related_record_id=achievement_id,
                idempotency_key=idempotency_key,
                delivery_status="delivered" if sent else "failed",
                attempted_at=now,
                delivered_at=now if sent else None,
                error_summary="" if sent else err_summary[:290],
            )
            session.add(log)
            session.flush()
            log_id = log.id
        else:
            existing.delivery_status = "delivered" if sent else "failed"
            existing.attempted_at = now
            existing.delivered_at = now if sent else None
            existing.error_summary = "" if sent else err_summary[:290]
            log_id = existing.id

    if sent:
        return NotificationResult(
            success=True,
            status="delivered",
            message="Shared with Priyam on Telegram. 🤍",
            log_id=log_id,
        )

    return NotificationResult(
        success=False,
        status="failed",
        message=f"Sharing failed ({err_summary}). Your achievement is safely saved here and you can retry anytime.",
        log_id=log_id,
    )


def send_hug_request(
    settings: Optional[AppSettings] = None,
    session_factory: Optional[sessionmaker] = None,
    http_post=None,
) -> NotificationResult:
    """Send an explicitly confirmed hug request with cooldown rate limiting."""
    cfg = settings or get_settings()
    ok_cfg, cfg_err = validate_telegram_config(cfg)
    if not ok_cfg:
        return NotificationResult(
            success=False,
            status="unconfigured",
            message=f"Hug request couldn't be sent yet: {cfg_err}",
        )

    allowed, wait_sec = _check_rate_limit(
        "hug_request",
        cfg.telegram_hug_cooldown_seconds,
        session_factory=session_factory,
    )
    if not allowed:
        return NotificationResult(
            success=False,
            status="rate_limited",
            message=f"Your last hug request just went through! Please wait {wait_sec}s before sending another.",
        )

    now = utc_now()
    idempotency_key = f"hug_request:{now.strftime('%Y%m%d%H%M%S%f')}"

    sent, err_summary = _send_telegram_http(
        text=format_hug_message(),
        bot_token=cfg.telegram_bot_token,
        chat_id=cfg.telegram_chat_id,
        timeout_seconds=cfg.telegram_timeout_seconds,
        http_post=http_post,
    )

    with get_session(session_factory) as session:
        log = NotificationLog(
            event_type="hug_request",
            related_record_id=None,
            idempotency_key=idempotency_key,
            delivery_status="delivered" if sent else "failed",
            attempted_at=now,
            delivered_at=now if sent else None,
            error_summary="" if sent else err_summary[:290],
        )
        session.add(log)
        session.flush()
        log_id = log.id

    if sent:
        return NotificationResult(
            success=True,
            status="delivered",
            message="Your hug request was gently sent to Priyam. 🤍",
            log_id=log_id,
        )

    return NotificationResult(
        success=False,
        status="failed",
        message=f"Could not send the hug request right now ({err_summary}).",
        log_id=log_id,
    )


def send_test_notification(
    settings: Optional[AppSettings] = None,
    http_post=None,
) -> NotificationResult:
    """Manual test-notification helper for setup verification."""
    cfg = settings or get_settings()
    ok_cfg, cfg_err = validate_telegram_config(cfg)
    if not ok_cfg:
        return NotificationResult(
            success=False,
            status="unconfigured",
            message=cfg_err,
        )

    text = (
        "Open When You Need Me — Test Notification 🌿\n\n"
        "Your Telegram connection is working properly. "
        "Only explicitly shared Little Wins and Hug requests will ever be sent here."
    )
    sent, err_summary = _send_telegram_http(
        text=text,
        bot_token=cfg.telegram_bot_token,
        chat_id=cfg.telegram_chat_id,
        timeout_seconds=cfg.telegram_timeout_seconds,
        http_post=http_post,
    )
    if sent:
        return NotificationResult(
            success=True,
            status="delivered",
            message="Test notification delivered successfully!",
        )
    return NotificationResult(
        success=False,
        status="failed",
        message=f"Test notification failed: {err_summary}",
    )
