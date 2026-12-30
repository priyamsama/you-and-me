"""Interactive setup & verification utility for the Open When You Need Me Telegram bot.

Usage:
    python setup_telegram.py

Features:
    1. Loads TELEGRAM_BOT_TOKEN (and optional TELEGRAM_CHAT_ID) from .env using python-dotenv.
    2. Verifies .env is ignored by Git (.gitignore).
    3. Validates the bot token via Telegram's getMe API.
    4. Fetches recent updates via getUpdates and displays private chat ID(s).
    5. Optionally saves TELEGRAM_CHAT_ID to .env and sends a test notification.

Security:
    The bot token is NEVER printed, logged, or included in error messages.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"
GITIGNORE_PATH = BASE_DIR / ".gitignore"
TELEGRAM_API_BASE = "https://api.telegram.org"
REQUEST_TIMEOUT_SECONDS = 10

TEST_NOTIFICATION_TEXT = (
    "Hello Priyam! Your Pattu Kutty Bot is ready to deliver Muthu's little wins. 🤍"
)


def _redact(text: str, secret: str) -> str:
    """Remove any accidental occurrence of the bot token from messages."""
    if not secret:
        return text
    return text.replace(secret, "[REDACTED]")


def ensure_env_in_gitignore() -> tuple[bool, str]:
    """Verify .env is listed in .gitignore, adding it if missing."""
    if not GITIGNORE_PATH.exists():
        GITIGNORE_PATH.write_text(".env\n", encoding="utf-8")
        return True, "Created .gitignore with .env entry."

    lines = [line.strip() for line in GITIGNORE_PATH.read_text(encoding="utf-8").splitlines()]
    if ".env" in lines or "/.env" in lines:
        return True, ".env is already ignored in .gitignore."

    content = GITIGNORE_PATH.read_text(encoding="utf-8")
    separator = "" if content.endswith("\n") or not content else "\n"
    GITIGNORE_PATH.write_text(f"{content}{separator}.env\n", encoding="utf-8")
    return True, "Added .env to .gitignore."


def _telegram_get(
    bot_token: str,
    method: str,
    params: dict[str, Any] | None = None,
) -> tuple[bool, Any, str]:
    """Call a Telegram Bot API GET method safely without exposing the token."""
    url = f"{TELEGRAM_API_BASE}/bot{bot_token}/{method}"
    try:
        response = requests.get(url, params=params, timeout=REQUEST_TIMEOUT_SECONDS)
    except requests.Timeout:
        return False, None, "Connection timed out while contacting Telegram."
    except requests.ConnectionError:
        return False, None, "Could not connect to Telegram. Check your internet connection."
    except requests.RequestException:
        return False, None, "A network error occurred while contacting Telegram."

    if response.status_code == 401:
        return False, None, "Invalid bot token (HTTP 401 Unauthorized). Check TELEGRAM_BOT_TOKEN in .env."
    if response.status_code == 404:
        return False, None, "Telegram API rejected the bot token format (HTTP 404). Check TELEGRAM_BOT_TOKEN in .env."
    if response.status_code != 200:
        return False, None, f"Telegram returned unexpected HTTP status {response.status_code}."

    try:
        data = response.json()
    except ValueError:
        return False, None, "Telegram returned an unexpected non-JSON response."

    if not data.get("ok"):
        desc = _redact(str(data.get("description", "Request rejected by Telegram.")), bot_token)
        return False, None, f"Telegram API error: {desc}"

    return True, data.get("result"), ""


def _telegram_send_message(bot_token: str, chat_id: str, text: str) -> tuple[bool, str]:
    """Send a plain-text Telegram message safely without exposing the token."""
    url = f"{TELEGRAM_API_BASE}/bot{bot_token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "disable_web_page_preview": True,
    }
    try:
        response = requests.post(url, json=payload, timeout=REQUEST_TIMEOUT_SECONDS)
    except requests.Timeout:
        return False, "Connection timed out while sending the test message."
    except requests.ConnectionError:
        return False, "Could not connect to Telegram to send the test message."
    except requests.RequestException:
        return False, "A network error occurred while sending the test message."

    if response.status_code == 401:
        return False, "Invalid bot token (HTTP 401 Unauthorized)."
    if response.status_code != 200:
        try:
            desc = _redact(str(response.json().get("description", "")), bot_token)
        except ValueError:
            desc = ""
        detail = f" — {desc}" if desc else ""
        return False, f"Failed to send message (HTTP {response.status_code}){detail}"

    try:
        body = response.json()
    except ValueError:
        return False, "Telegram returned an unexpected non-JSON response."

    if not body.get("ok"):
        desc = _redact(str(body.get("description", "Delivery rejected.")), bot_token)
        return False, f"Telegram rejected the message: {desc}"

    return True, "Test notification delivered successfully!"


def extract_private_chats(updates: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Extract unique private chats from Telegram getUpdates results."""
    seen: set[str] = set()
    chats: list[dict[str, str]] = []

    for update in updates:
        message = (
            update.get("message")
            or update.get("edited_message")
            or update.get("channel_post")
            or {}
        )
        chat = message.get("chat") or {}
        if chat.get("type") != "private":
            continue

        chat_id = str(chat.get("id", "")).strip()
        if not chat_id or chat_id in seen:
            continue

        seen.add(chat_id)
        first = str(chat.get("first_name") or "").strip()
        last = str(chat.get("last_name") or "").strip()
        full_name = " ".join(part for part in (first, last) if part) or "Unknown"
        username = str(chat.get("username") or "").strip()
        sample_text = str(message.get("text") or "").strip()[:60]

        chats.append(
            {
                "chat_id": chat_id,
                "name": full_name,
                "username": f"@{username}" if username else "(no username)",
                "sample_text": sample_text,
            }
        )

    return chats


def save_chat_id_to_env(chat_id: str) -> None:
    """Safely add or update TELEGRAM_CHAT_ID in .env without modifying other keys."""
    if not ENV_PATH.exists():
        ENV_PATH.write_text(f"TELEGRAM_CHAT_ID={chat_id}\n", encoding="utf-8")
        return

    lines = ENV_PATH.read_text(encoding="utf-8").splitlines()
    updated = False
    new_lines: list[str] = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("TELEGRAM_CHAT_ID="):
            new_lines.append(f"TELEGRAM_CHAT_ID={chat_id}")
            updated = True
        else:
            new_lines.append(line)

    if not updated:
        new_lines.append(f"TELEGRAM_CHAT_ID={chat_id}")

    ENV_PATH.write_text("\n".join(new_lines) + "\n", encoding="utf-8")


def main() -> int:
    print("=" * 60)
    print("Open When You Need Me — Telegram Bot Setup")
    print("=" * 60)

    # 1. Ensure .env is ignored by Git
    _, git_msg = ensure_env_in_gitignore()
    print(f"[Security] {git_msg}")

    # 2. Load .env credentials
    if not ENV_PATH.exists():
        print("\n[Error] No .env file found in the project folder.")
        print(f"Expected path: {ENV_PATH}")
        print("Copy .env.example to .env and set TELEGRAM_BOT_TOKEN first.")
        return 1

    load_dotenv(ENV_PATH, override=True)
    bot_token = (os.getenv("TELEGRAM_BOT_TOKEN") or "").strip()
    configured_chat_id = (os.getenv("TELEGRAM_CHAT_ID") or "").strip()

    if not bot_token:
        print("\n[Error] TELEGRAM_BOT_TOKEN is missing or empty in .env.")
        print("Please add your BotFather token to .env and run this script again.")
        return 1

    if ":" not in bot_token:
        print("\n[Error] TELEGRAM_BOT_TOKEN format looks invalid (expected format: <digits>:<secret>).")
        print("Please double-check your .env file without sharing the token.")
        return 1

    print("[Config] TELEGRAM_BOT_TOKEN loaded from .env (value hidden).")

    # 3. Validate token via getMe
    print("\nChecking bot credentials with Telegram (getMe)...")
    ok, me, err = _telegram_get(bot_token, "getMe")
    if not ok:
        print(f"[Error] {err}")
        return 1

    bot_name = me.get("first_name", "Bot")
    bot_username = me.get("username", "")
    print(f"[OK] Connected to: {bot_name} (@{bot_username})")

    # 4. Fetch recent messages via getUpdates
    print("\nChecking recent messages with getUpdates...")
    ok, updates, err = _telegram_get(bot_token, "getUpdates")
    if not ok:
        print(f"[Error] {err}")
        return 1

    private_chats = extract_private_chats(updates if isinstance(updates, list) else [])

    if private_chats:
        print(f"[OK] Found {len(private_chats)} private chat(s):\n")
        for idx, chat in enumerate(private_chats, start=1):
            print(f"  {idx}. Name: {chat['name']} ({chat['username']})")
            print(f"     TELEGRAM_CHAT_ID={chat['chat_id']}")
            if chat["sample_text"]:
                print(f"     Last message: \"{chat['sample_text']}\"")
            print()
    else:
        print("[Notice] No private messages found yet in getUpdates.")
        print(f"To discover your chat ID:")
        print(f"  1. Open Telegram and search for @{bot_username or 'pattu_kutty_bot'}.")
        print("  2. Press Start (or send a message like 'hello').")
        print("  3. Run `python setup_telegram.py` again.\n")

    # 5. Determine chat ID to test with
    target_chat_id = configured_chat_id
    if target_chat_id:
        print(f"[Config] TELEGRAM_CHAT_ID is currently set in .env: {target_chat_id}")
    elif private_chats:
        suggested = private_chats[0]["chat_id"]
        if sys.stdin.isatty():
            choice = input(
                f"Would you like to save TELEGRAM_CHAT_ID={suggested} to .env? [y/N]: "
            ).strip().lower()
            if choice in {"y", "yes"}:
                save_chat_id_to_env(suggested)
                target_chat_id = suggested
                print(f"[OK] Saved TELEGRAM_CHAT_ID={suggested} to .env.")
            else:
                print(f"Add this line manually to your .env file:\n  TELEGRAM_CHAT_ID={suggested}")
        else:
            print(f"Add this line to your .env file:\n  TELEGRAM_CHAT_ID={suggested}")
    else:
        print("Skipping test notification until TELEGRAM_CHAT_ID is configured.")
        return 0

    # 6. Offer to send test notification
    if not target_chat_id:
        return 0

    if not sys.stdin.isatty():
        print("\nNon-interactive terminal detected; skipping interactive test send.")
        print("Run `python setup_telegram.py` interactively to send the test notification.")
        return 0

    send_choice = input(
        f"\nSend test notification to chat ID {target_chat_id} now? [y/N]: "
    ).strip().lower()
    if send_choice not in {"y", "yes"}:
        print("Test notification skipped. Run this script again anytime to verify delivery.")
        return 0

    print("\nSending test notification...")
    sent, status_msg = _telegram_send_message(bot_token, target_chat_id, TEST_NOTIFICATION_TEXT)
    if sent:
        print(f"[OK] {status_msg}")
        print(f"Message sent: \"{TEST_NOTIFICATION_TEXT}\"")
        return 0

    print(f"[Error] {status_msg}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
