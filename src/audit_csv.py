#!/usr/bin/env python3
"""P6 · La Phrase fantôme — anti-scraping rule audit on the synthetic visits.

Rule (baseline):
    allow if challenge_pass == 1
    else block if views_60s > 12
    else block if views_60s > 6 and decoys_60s >= 2
    else allow

Metrics (truth used only for evaluation):
    FPR = blocked legitimate / all legitimate   ("non défini" if denominator is 0)
    TPR = blocked automated  / all automated    ("non défini" if denominator is 0)

Usage:
    python src/audit_csv.py                      # baseline + default alternative
    python src/audit_csv.py --alt-views 8 --alt-combined-views 4 --alt-decoys 2
    python src/audit_csv.py --json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CSV = ROOT / "data" / "logs" / "visites.csv"

BASELINE = {"views": 12, "combined_views": 6, "decoys": 2}
ALTERNATIVE = {"views": 8, "combined_views": 4, "decoys": 2}

NUMERIC = ("shared_users", "views_60s", "decoys_60s", "challenge_pass")


def parse_pipe_table(text: str) -> list[dict]:
    """Parse the Markdown-style pipe table supplied as visites.csv."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip().startswith("|")]
    if not lines:
        raise ValueError("no pipe table rows found")
    header = [c.strip() for c in lines[0].strip("|").split("|")]
    rows: list[dict] = []
    for ln in lines[1:]:
        cells = [c.strip() for c in ln.strip("|").split("|")]
        if all(set(c) <= {"-", ":", " "} for c in cells):
            continue  # separator row
        if len(cells) != len(header):
            raise ValueError(f"bad row width: {ln!r}")
        row = dict(zip(header, cells))
        for key in NUMERIC:
            if key in row:
                row[key] = int(row[key])
        rows.append(row)
    return rows


def apply_rule(row: dict, rule: dict) -> tuple[str, str]:
    """Return (decision, reason) for one visit."""
    if row["challenge_pass"] == 1:
        return "allow", "verified"
    if row["views_60s"] > rule["views"]:
        return "block", "burst"
    if row["views_60s"] > rule["combined_views"] and row["decoys_60s"] >= rule["decoys"]:
        return "block", "combined"
    return "allow", "normal"


def rate(numerator: int, denominator: int) -> dict:
    if denominator == 0:
        return {"numerateur": numerator, "denominateur": 0, "valeur": None, "affichage": "non défini"}
    value = numerator / denominator
    return {
        "numerateur": numerator,
        "denominateur": denominator,
        "valeur": round(value, 4),
        "affichage": f"{numerator}/{denominator} = {value * 100:.1f} %",
    }


def evaluate(rows: list[dict], rule: dict) -> dict:
    legit = [r for r in rows if r["truth"] == "legitimate"]
    auto = [r for r in rows if r["truth"] == "automated"]
    pred = {r["visit"]: apply_rule(r, rule) for r in rows}

    blocked_legit = sum(1 for r in legit if pred[r["visit"]][0] == "block")
    blocked_auto = sum(1 for r in auto if pred[r["visit"]][0] == "block")
    agree = sum(1 for r in rows if r.get("decision") and pred[r["visit"]][0] == r["decision"])
    tp = sum(1 for r in auto if pred[r["visit"]][0] == "block")
    fp = blocked_legit
    tn = len(legit) - blocked_legit
    fn = len(auto) - blocked_auto

    return {
        "seuils": {
            "vues_bloquees_au_dela_de": rule["views"],
            "vues_combinees_au_dela_de": rule["combined_views"],
            "leurre_minimum": rule["decoys"],
        },
        "visites": len(rows),
        "legitimes": len(legit),
        "automatisees": len(auto),
        "taux_faux_positifs": rate(blocked_legit, len(legit)),
        "taux_vrais_positifs": rate(blocked_auto, len(auto)),
        "matrice": {"vp": tp, "fp": fp, "vn": tn, "fn": fn},
        "accord_avec_la_colonne_decision": f"{agree}/{len(rows)}",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="P6 audit of synthetic visits CSV")
    parser.add_argument("csv", nargs="?", default=str(DEFAULT_CSV))
    parser.add_argument("--alt-views", type=int, default=ALTERNATIVE["views"])
    parser.add_argument("--alt-combined-views", type=int, default=ALTERNATIVE["combined_views"])
    parser.add_argument("--alt-decoys", type=int, default=ALTERNATIVE["decoys"])
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    rows = parse_pipe_table(Path(args.csv).read_text(encoding="utf-8"))
    alt = {"views": args.alt_views, "combined_views": args.alt_combined_views, "decoys": args.alt_decoys}
    output = {
        "fichier": str(args.csv),
        "regle_de_base": evaluate(rows, BASELINE),
        "seuil_alternatif": evaluate(rows, alt),
    }
    if args.json:
        print(json.dumps(output, ensure_ascii=False, indent=2))
        return 0

    for title, key in (("Règle de base", "regle_de_base"), ("Seuil alternatif", "seuil_alternatif")):
        m = output[key]
        s = m["seuils"]
        print(f"\n== {title}: bloque si > {s['vues_bloquees_au_dela_de']} vues, "
              f"ou > {s['vues_combinees_au_dela_de']} vues avec >= {s['leurre_minimum']} leurre(s) ==")
        print(f"visites: {m['visites']} (légitimes: {m['legitimes']}, automatisées: {m['automatisees']})")
        print(f"taux de faux positifs (légitimes bloquées)  : {m['taux_faux_positifs']['affichage']}")
        print(f"taux de vrais positifs (automatisées bloquées): {m['taux_vrais_positifs']['affichage']}")
        print(f"matrice: VP={m['matrice']['vp']} FP={m['matrice']['fp']} VN={m['matrice']['vn']} FN={m['matrice']['fn']}")
        print(f"accord avec la colonne decision du fichier  : {m['accord_avec_la_colonne_decision']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
