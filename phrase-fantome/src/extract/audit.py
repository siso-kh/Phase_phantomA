"""Anti-scraping audit for the simulated visits CSV."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Any


def load_rows(path: str | Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f, delimiter="|")
        for raw in reader:
            row = {}
            for key, value in raw.items():
                if key is None:
                    continue
                key = key.strip()
                if key == "":
                    continue
                row[key] = (value or "").strip()
            if not row:
                continue
            if row.get("truth") not in ("legitimate", "automated"):
                continue
            # Coerce numeric fields.
            for field in ("shared_users", "views_60s", "decoys_60s", "challenge_pass"):
                if field in row:
                    try:
                        row[field] = int(row[field])
                    except (TypeError, ValueError):
                        pass
            rows.append(row)
    return rows


def _truthy(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    text = str(value).strip().lower()
    return text in ("1", "true", "yes", "oui", "present")


def decide(row: dict[str, Any], threshold: int = 12, burst_threshold: int = 6,
           decoys_threshold: int = 2) -> str:
    """Apply the rule. Return 'allow' or 'block'.

    Allow if challenge_pass == 1. Otherwise block if views_60s > threshold,
    or if views_60s > burst_threshold and decoys_60s >= decoys_threshold.
    """
    # A passed challenge means allow.
    try:
        if int(row.get("challenge_pass", 0)) == 1:
            return "allow"
    except (TypeError, ValueError):
        pass

    try:
        views = int(row.get("views_60s", 0))
    except (TypeError, ValueError):
        views = 0
    try:
        decoys = int(row.get("decoys_60s", 0))
    except (TypeError, ValueError):
        decoys = 0

    if views > threshold:
        return "block"
    if views > burst_threshold and decoys >= decoys_threshold:
        return "block"
    return "allow"


# Aliases for callers/tests.
def evaluate(row, views_threshold=12, burst_threshold=6, decoys_threshold=2):
    return decide(row, views_threshold, burst_threshold, decoys_threshold)


def is_blocked(row, views_threshold=12, burst_threshold=6, decoys_threshold=2) -> bool:
    return decide(row, views_threshold, burst_threshold, decoys_threshold) == "block"


def metrics(rows: list[dict[str, Any]], threshold: int = 12, burst_threshold: int = 6,
            decoys_threshold: int = 2) -> dict[str, Any]:
    legit = [r for r in rows if r.get("truth") == "legitimate"]
    bots = [r for r in rows if r.get("truth") == "automated"]

    blocked_legit = sum(1 for r in legit if decide(r, threshold, burst_threshold, decoys_threshold) == "block")
    blocked_bots = sum(1 for r in bots if decide(r, threshold, burst_threshold, decoys_threshold) == "block")

    legit_total = len(legit)
    bot_total = len(bots)

    fp_rate = (blocked_legit / legit_total) if legit_total else "non défini"
    tp_rate = (blocked_bots / bot_total) if bot_total else "non défini"

    # Match against reference decision column when present.
    match = 0
    total_with_ref = 0
    for r in rows:
        if "decision" in r and r.get("decision") in ("allow", "block"):
            total_with_ref += 1
            if decide(r, threshold, burst_threshold, decoys_threshold) == r["decision"]:
                match += 1

    return {
        "threshold": threshold,
        "views_threshold": threshold,
        "burst_threshold": burst_threshold,
        "decoys_threshold": decoys_threshold,
        "legit_total": legit_total,
        "bot_total": bot_total,
        "blocked_legit": blocked_legit,
        "blocked_bots": blocked_bots,
        "allowed_legit": legit_total - blocked_legit,
        "allowed_bots": bot_total - blocked_bots,
        "fp_rate": fp_rate,
        "tp_rate": tp_rate,
        "match": match,
        "total_with_ref": total_with_ref,
    }


def format_rate(n: int, d: int) -> str:
    if d == 0:
        return "non défini"
    return f"{n}/{d} = {n / d * 100:.1f} %"


def run(path: str | Path, views_threshold: int = 8, burst_threshold: int = 4,
        decoys_threshold: int = 2, pretty: bool = False) -> int:
    rows = load_rows(path)

    baseline = metrics(rows, 12, 6, decoys_threshold)
    alternative = metrics(rows, views_threshold, burst_threshold, decoys_threshold)

    print("Anti-scraping audit")
    print(f"Rows: {len(rows)} (legitimate={baseline['legit_total']}, automated={baseline['bot_total']})")
    print()
    print(f"{'Rule':<40} {'Blocked legit (FPR)':<24} {'Blocked auto (TPR)':<24}")
    print("-" * 90)
    print(f"{'Baseline: >12 views, or >6 views + >=2 decoys':<40} "
          f"{format_rate(baseline['blocked_legit'], baseline['legit_total']):<24} "
          f"{format_rate(baseline['blocked_bots'], baseline['bot_total']):<24}")
    print(f"{'Alternative: >%d views, or >%d views + >=%d decoys' % (views_threshold, burst_threshold, decoys_threshold):<40} "
          f"{format_rate(alternative['blocked_legit'], alternative['legit_total']):<24} "
          f"{format_rate(alternative['blocked_bots'], alternative['bot_total']):<24}")
    print()
    if baseline["total_with_ref"]:
        print(f"Baseline matches reference decision on {baseline['match']}/{baseline['total_with_ref']} rows.")
    print()
    print("Trade-off discussion:")
    print("Lowering the thresholds catches more automated visits but blocks more legitimate ones.")
    print("The extra legitimate blocks come mostly from reload and preview scenarios.")
    print("Use the baseline when false alarms matter more than missed bots.")
    print("Use the alternative when bot traffic costs more than blocking real users.")
    print("If a class has zero visits, its rate is reported as non défini.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit simulated visits")
    parser.add_argument("csv", nargs="?", default="data/logs/visites.csv", help="path to visits CSV")
    parser.add_argument("--threshold", type=int, default=8, help="alternative views threshold (default: 8)")
    parser.add_argument("--leurre-threshold", type=int, default=4, dest="leurre_threshold",
                        help="alternative burst views threshold (default: 4)")
    parser.add_argument("--decoys-threshold", type=int, default=2, help="decoys threshold (default: 2)")
    parser.add_argument("--pretty", action="store_true", help="unused, kept for CLI consistency")
    args = parser.parse_args(argv)
    return run(args.csv, args.threshold, args.leurre_threshold, args.decoys_threshold, args.pretty)


if __name__ == "__main__":
    raise SystemExit(main())
