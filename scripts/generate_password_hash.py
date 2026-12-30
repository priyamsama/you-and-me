"""Generate a salted bcrypt hash for APP_PASSWORD_HASH.

Usage:
    python scripts/generate_password_hash.py
"""

from __future__ import annotations

import getpass
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from services.authentication import hash_password  # noqa: E402


def main() -> None:
    print("Open When You Need Me — Password Hash Generator")
    print("Your password is NOT echoed or saved to disk.\n")

    pw = getpass.getpass("Enter passphrase: ")
    confirm = getpass.getpass("Confirm passphrase: ")

    if not pw:
        print("Error: passphrase cannot be empty.", file=sys.stderr)
        sys.exit(1)
    if pw != confirm:
        print("Error: passphrases do not match.", file=sys.stderr)
        sys.exit(1)

    pw_hash = hash_password(pw)
    print("\nCopy this line into your .env file:")
    print(f"APP_PASSWORD_HASH={pw_hash}")
    print("\nOr into Streamlit secrets (.streamlit/secrets.toml):")
    print(f'APP_PASSWORD_HASH = "{pw_hash}"')


if __name__ == "__main__":
    main()
