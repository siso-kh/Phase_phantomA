"""Pytest suite driven by tests/cases.yaml."""

import yaml
from pathlib import Path

from extract.classify import classify_html

ROOT = Path(__file__).resolve().parents[1]
CASES = yaml.safe_load((ROOT / "tests" / "cases.yaml").read_text(encoding="utf-8"))


def test_cases_yaml_snapshots():
    for case in CASES.get("snapshots", []):
        html = (ROOT / "data" / "snapshots" / case["name"]).read_text(encoding="utf-8")
        result = classify_html(f'<section id="sec-bulletin">{html}</section>')
        assert result["etat"] == case["expected_etat"]
        needle = case.get("expected_reason_substring")
        if needle is not None and result.get("candidats"):
            haystack = result.get("notes", "")
            if not haystack:
                haystack = " ".join(r.get("raison", "") for r in result.get("rejets", []))
            assert needle in haystack, (case["name"], haystack)
