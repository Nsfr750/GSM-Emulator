"""
Log viewer utility for the GSM / LTE Smart Card Emulator.

Usage:
    python view_log.py            # show the whole log
    python view_log.py -n 50      # show the last 50 lines
    python view_log.py -f         # follow the log (Ctrl+C to stop)

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

import argparse
import sys
import time

from logger import LOG_FILE


def tail(path: str, lines: int) -> list:
    """Return the last ``lines`` lines of a file."""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.readlines()[-lines:]
    except FileNotFoundError:
        return []


def follow(path: str) -> None:
    """Print new lines appended to the log file (like ``tail -f``)."""
    print(f"Following {path} — Ctrl+C to stop")
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        f.seek(0, 2)  # end of file
        try:
            while True:
                line = f.readline()
                if line:
                    print(line, end="")
                else:
                    time.sleep(0.25)
        except KeyboardInterrupt:
            pass


def main() -> None:
    parser = argparse.ArgumentParser(description="View the emulator log file")
    parser.add_argument(
        "-n",
        "--lines",
        type=int,
        default=100,
        help="number of trailing lines to show (default: 100)",
    )
    parser.add_argument(
        "-f", "--follow", action="store_true", help="follow the log file for new entries"
    )
    parser.add_argument("--file", default=LOG_FILE, help=f"log file path (default: {LOG_FILE})")
    args = parser.parse_args()

    if args.follow:
        follow(args.file)
        return

    lines = tail(args.file, args.lines)
    if not lines:
        print(f"No log entries (or file not found): {args.file}")
        sys.exit(1)
    print("".join(lines), end="")


if __name__ == "__main__":
    main()
