"""Tests for password hashing, login, logout, and unauthenticated gating."""

from __future__ import annotations

from services.authentication import (
    hash_password,
    is_authenticated,
    login_session,
    logout_session,
    verify_password,
)


def test_hash_and_verify_password():
    pw_hash = hash_password("my-secret-passphrase", rounds=4)
    assert pw_hash != "my-secret-passphrase"
    assert pw_hash.startswith("$2")
    assert verify_password("my-secret-passphrase", pw_hash) is True
    assert verify_password("wrong-passphrase", pw_hash) is False
    assert verify_password("", pw_hash) is False


def test_verify_password_rejects_plaintext_and_invalid_hash():
    assert verify_password("secret", "secret") is False
    assert verify_password("secret", "not-a-valid-hash") is False
    assert verify_password("secret", "") is False


def test_long_password_over_72_bytes():
    long_pw = "a" * 120
    pw_hash = hash_password(long_pw, rounds=4)
    assert verify_password(long_pw, pw_hash) is True
    assert verify_password(long_pw + "b", pw_hash) is False


def test_login_and_logout_session():
    pw_hash = hash_password("sunlight-2027", rounds=4)
    state: dict = {}

    assert is_authenticated(state, pw_hash) is False
    assert login_session(state, "incorrect", pw_hash) is False
    assert is_authenticated(state, pw_hash) is False
    assert state["auth_failed_attempts"] == 1

    assert login_session(state, "sunlight-2027", pw_hash) is True
    assert is_authenticated(state, pw_hash) is True

    # Simulate transient sensitive flags
    state["active_letter_id"] = "doubt-yourself"
    state["pending_share_achievement_id"] = 42

    logout_session(state)
    assert is_authenticated(state, pw_hash) is False
    assert "active_letter_id" not in state
    assert "pending_share_achievement_id" not in state


def test_unauthenticated_blocked_when_hash_missing():
    state: dict = {}
    assert is_authenticated(state, "", allow_unauthenticated_local=False) is False
    assert is_authenticated(state, "", allow_unauthenticated_local=True) is True
