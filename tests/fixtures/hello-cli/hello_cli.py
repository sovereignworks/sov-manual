"""Tiny greeter. The real command is `start`, not the README's `serve`."""

from __future__ import annotations

import argparse
import sys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="hello-cli")
    sub = parser.add_subparsers(dest="command", required=True)
    start = sub.add_parser("start", help="Greet someone")
    start.add_argument("--name", default="friend")
    sub.add_parser("version", help="Print the version")
    args = parser.parse_args(argv)
    if args.command == "start":
        sys.stdout.write(f"Hello, {args.name}.\n")
        return 0
    if args.command == "version":
        sys.stdout.write("hello-cli 1.2.0\n")
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
