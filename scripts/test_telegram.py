"""Send a manual test notification via Telegram Bot API.

Usage:
    python scripts/test_telegram.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from services.telegram_service import send_test_notification  # noqa: E402
from utils.config import get_settings  # noqa: E402


def main() -> None:
    settings = get_settings()
    result = send_test_notification(settings=settings)
    print(f"Status: {result.status}")
    print(f"Message: {result.message}")
    sys.exit(0 if result.success else 1)


if __name__ == "__main__":
    main()
