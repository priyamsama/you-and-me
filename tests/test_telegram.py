"""Tests for Telegram notification service using mocked HTTP calls only."""

from __future__ import annotations

from datetime import date

import requests

from services.achievement_service import create_achievement
from services.telegram_service import (
    format_achievement_message,
    format_hug_message,
    get_achievement_share_status,
    send_achievement_share,
    send_hug_request,
    send_test_notification,
)


class _FakeResponse:
    def __init__(self, status_code: int = 200, json_body: dict | None = None):
        self.status_code = status_code
        self._json_body = json_body if json_body is not None else {"ok": True}

    def json(self):
        return self._json_body


def test_format_messages_exclude_private_extra_fields():
    msg = format_achievement_message(
        title="Completed my first online course.",
        category="Learning",
        feeling="Proud",
        achievement_date=date(2027, 1, 15),
    )
    assert "Muthu has a little win!" in msg
    assert "Completed my first online course." in msg
    assert "15 January 2027" in msg
    assert format_hug_message() == "Your Muthe is sending you a little hug request. 🤍"


def test_share_achievement_success_and_duplicate_prevention(session_factory, mock_settings):
    ach, _ = create_achievement(
        title="Submitted a project draft",
        achievement_date=date(2027, 2, 10),
        description="PRIVATE DETAILS MUST NOT BE SENT",
        reflection="PRIVATE REFLECTION MUST NOT BE SENT",
        category="Career",
        feeling="Relieved",
        session_factory=session_factory,
    )
    assert ach is not None

    calls = []

    def fake_post(url, json, timeout):
        calls.append((url, json, timeout))
        return _FakeResponse(200, {"ok": True})

    res1 = send_achievement_share(ach.id, settings=mock_settings, session_factory=session_factory, http_post=fake_post)
    assert res1.success is True
    assert res1.status == "delivered"
    assert len(calls) == 1
    assert "PRIVATE DETAILS" not in calls[0][1]["text"]
    assert "PRIVATE REFLECTION" not in calls[0][1]["text"]

    # Second share attempt must be blocked as duplicate
    res2 = send_achievement_share(ach.id, settings=mock_settings, session_factory=session_factory, http_post=fake_post)
    assert res2.success is True
    assert res2.status == "duplicate"
    assert len(calls) == 1


def test_share_achievement_failure_and_manual_retry(session_factory, mock_settings):
    ach, _ = create_achievement(
        title="Had a productive study session",
        achievement_date=date(2027, 3, 5),
        session_factory=session_factory,
    )
    assert ach is not None

    def failing_post(url, json, timeout):
        raise requests.Timeout("timed out")

    fail_res = send_achievement_share(
        ach.id, settings=mock_settings, session_factory=session_factory, http_post=failing_post
    )
    assert fail_res.success is False
    assert fail_res.status == "failed"
    assert "safely saved" in fail_res.message.lower()

    status_log = get_achievement_share_status(ach.id, session_factory=session_factory)
    assert status_log is not None and status_log.delivery_status == "failed"

    def ok_post(url, json, timeout):
        return _FakeResponse(200, {"ok": True})

    retry_res = send_achievement_share(
        ach.id,
        settings=mock_settings,
        session_factory=session_factory,
        http_post=ok_post,
        is_retry=True,
    )
    assert retry_res.success is True
    assert retry_res.status == "delivered"


def test_share_unconfigured_telegram_does_not_claim_delivery(session_factory, unconfigured_settings):
    ach, _ = create_achievement(
        title="Cooked a great dinner",
        achievement_date=date(2027, 1, 20),
        session_factory=session_factory,
    )
    assert ach is not None

    res = send_achievement_share(ach.id, settings=unconfigured_settings, session_factory=session_factory)
    assert res.success is False
    assert res.status == "unconfigured"


def test_hug_request_rate_limiting_and_test_notification(session_factory, mock_settings):
    def ok_post(url, json, timeout):
        return _FakeResponse(200, {"ok": True})

    r1 = send_hug_request(settings=mock_settings, session_factory=session_factory, http_post=ok_post)
    assert r1.success is True
    assert r1.status == "delivered"

    # Immediate second hug request should be rate limited
    r2 = send_hug_request(settings=mock_settings, session_factory=session_factory, http_post=ok_post)
    assert r2.success is False
    assert r2.status == "rate_limited"

    test_res = send_test_notification(settings=mock_settings, http_post=ok_post)
    assert test_res.success is True
    assert test_res.status == "delivered"


def test_telegram_http_error_never_leaks_bot_token(session_factory, mock_settings):
    def bad_status(url, json, timeout):
        return _FakeResponse(401, {"ok": False, "description": "Unauthorized"})

    res = send_test_notification(settings=mock_settings, http_post=bad_status)
    assert res.success is False
    assert mock_settings.telegram_bot_token not in res.message
