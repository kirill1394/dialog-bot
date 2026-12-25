import os
import sys

from dotenv import load_dotenv

from adapters.telegram_bot import run_telegram_bot


def main() -> None:
    load_dotenv()
    platform = os.getenv("PLATFORM", "telegram").strip().lower()

    if platform == "telegram":
        token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
        if not token:
            print("ERROR: TELEGRAM_BOT_TOKEN is not set in .env", file=sys.stderr)
            sys.exit(1)
        run_telegram_bot(token)
    else:
        print(f"ERROR: Unsupported PLATFORM='{platform}'", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
