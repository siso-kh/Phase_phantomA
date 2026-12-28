"""Command-line interface for phrase-fantome."""

from __future__ import annotations

import argparse
import json
import sys

from .emit import classify_file


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="pf")
    sub = parser.add_subparsers(dest="command")

    classify = sub.add_parser("classify", help="classify a snapshot")
    classify.add_argument("--file", required=True, help="path to HTML snapshot")
    classify.add_argument("--out", default=None, help="folder for the JSON file (default: print only)")
    classify.add_argument("--pretty", action="store_true", help="indent JSON output")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command != "classify":
        parser.print_help()
        return 2

    try:
        result = classify_file(args.file, args.out or None)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(json.dumps(result, ensure_ascii=False, indent=2 if args.pretty else None))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
