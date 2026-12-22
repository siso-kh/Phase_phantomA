#!/usr/bin/env python3
"""Reproducible checks on the 8 practice snapshots.

Run:  python tests/test_snapshots.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from extract import extract_file  # noqa: E402

EXPECTED = {
    "01.html": ("trouvée", "La page est mise à jour.", "bloc-B", "13"),
    "02.html": ("trouvée", "La page est mise à jour.", "bloc-B", "13"),
    "03.html": ("absente", None, None, None),
    "04.html": ("ambiguë", None, None, None),
    "05.html": ("trouvée", "La page est mise à jour.", "bloc-B", "13"),
    "06.html": ("trouvée", "La page est mise à jour.", "bloc-B", "13"),
    "07.html": ("trouvée", "Le guichet ouvre à midi.", "bloc-C", "13"),
    "08.html": ("trouvée", "تفتح القاعة أبوابها بعد قليل.", "bloc-B", "13"),
}


def main() -> int:
    failures = 0
    for name, (etat, text, bloc, version) in EXPECTED.items():
        result = extract_file(ROOT / "data" / "snapshots" / name)
        got = (
            result["etat"],
            result["texte"],
            result["preuve"]["bloc"] if result["preuve"] else None,
            result["preuve"]["version"] if result["preuve"] else None,
        )
        want = (etat, text, bloc, version)
        ok = got == want
        failures += 0 if ok else 1
        print(("PASS" if ok else "FAIL"), name, got)
        if not ok:
            print("      expected", want)
            print("      rejets", result["rejets"])
    print(f"\n{len(EXPECTED) - failures}/{len(EXPECTED)} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
