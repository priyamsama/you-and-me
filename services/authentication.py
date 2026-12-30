"""Password hashing and server-side authentication helpers.

Passwords are never stored or compared in plaintext.
Uses salted bcrypt hashes configured via APP_PASSWORD_HASH.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from typing import MutableMapping

import bcrypt

AUTH_SESSION_KEY = "is_authenticated"
AUTH_TOKEN_KEY = "auth_session_nonce"
AUTH_ATTEMPTS_KEY = "auth_failed_attempts"


def hash_password(plain_password: str, rounds: int = 12) -> str:
    """Generate a salted bcrypt password hash."""
    if not plain_password:
        raise ValueError("Password cannot be empty.")
    pw_bytes = plain_password.encode("utf-8")
    if len(pw_bytes) > 72:
        # bcrypt truncates after 72 bytes; pre-hash explicitly with SHA-256 tag
        pw_bytes = hashlib.sha256(pw_bytes).hexdigest().encode("utf-8")
    salt = bcrypt.gensalt(rounds=rounds)
    return bcrypt.hashpw(pw_bytes, salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a password against a stored bcrypt hash safely."""
    if not plain_password or not password_hash:
        return False
    hash_str = password_hash.strip()
    if not hash_str.startswith(("$2a$", "$2b$", "$2y$")):
        return False

    pw_bytes = plain_password.encode("utf-8")
    if len(pw_bytes) > 72:
        pw_bytes = hashlib.sha256(pw_bytes).hexdigest().encode("utf-8")

    try:
        return bcrypt.checkpw(pw_bytes, hash_str.encode("utf-8"))
    except ValueError:
        return False


def is_authenticated(
    session_state: MutableMapping,
    password_hash: str,
    allow_unauthenticated_local: bool = False,
) -> bool:
    """Check whether the current session is allowed to access protected pages."""
    if not password_hash.strip():
        return bool(allow_unauthenticated_local)
    return bool(session_state.get(AUTH_SESSION_KEY) and session_state.get(AUTH_TOKEN_KEY))


def login_session(
    session_state: MutableMapping,
    plain_password: str,
    password_hash: str,
) -> bool:
    """Attempt authentication and establish server-side session markers."""
    if verify_password(plain_password, password_hash):
        session_state[AUTH_SESSION_KEY] = True
        session_state[AUTH_TOKEN_KEY] = secrets.token_urlsafe(24)
        session_state[AUTH_ATTEMPTS_KEY] = 0
        return True

    attempts = int(session_state.get(AUTH_ATTEMPTS_KEY, 0)) + 1
    session_state[AUTH_ATTEMPTS_KEY] = attempts
    return False


def logout_session(session_state: MutableMapping) -> None:
    """Clear authentication markers and sensitive transient UI flags."""
    for key in (
        AUTH_SESSION_KEY,
        AUTH_TOKEN_KEY,
        "welcome_letter_open",
        "active_letter_id",
        "active_monthly_letter_id",
        "pending_share_achievement_id",
        "pending_hug_confirm",
        "show_virtual_hug",
        "hug_delivery_feedback",
        "win_feedback",
        "editing_task_id",
        "editing_win_id",
        "editing_journal_id",
        "confirm_delete_journal_id",
        "journal_draft_title",
        "capsule_draft",
        "confirm_capsule_seal",
        "confirm_capsule_delete",
        "current_page",
    ):
        session_state.pop(key, None)


def constant_time_equals(a: str, b: str) -> bool:
    """Constant-time string comparison helper."""
    return hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))
