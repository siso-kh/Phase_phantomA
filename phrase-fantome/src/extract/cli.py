"""Command-line interface for phrase-fantome."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .emit import classify_file


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pf")
    sub = parser.add_subparsers(dest="command")

    classify = sub.add_parser("classify", help="classify a snapshot")
    classify.add_argument("--file", required=True, help="path to HTML snapshot")
    classify.add_argument("--out", default="out", help="output directory")
    classify.add_argument("--pretty", action="store_true", help="indent JSON output")

    args = parser.parse_args(argv)
    if args.command != "classify":
        parser.print_help()
        return 2

    try:
        result = classify_file(args.file, args.out if args.out else None)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if not args.out:
        print(json.dumps(result, ensure_ascii=False, indent=2 if args.pretty else None))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
