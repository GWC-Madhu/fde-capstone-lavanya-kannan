"""Create the .env file with two new random keys. Run once: python scripts/create_env.py"""

import secrets
import sys
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


def main() -> int:
    if ENV_FILE.exists():
        print(".env already exists, so nothing was changed. Open it to see your keys.")
        return 0
    ENV_FILE.write_text(
        f"AGENT_API_KEY=agent-{secrets.token_urlsafe(24)}\n"
        f"ADMIN_API_KEY=admin-{secrets.token_urlsafe(24)}\n",
        encoding="utf-8",
    )
    print("Created .env with two new keys. Open it to see them. Never commit this file.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
