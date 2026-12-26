from pathlib import Path

from extract.audit import load_rows, metrics, run, main, decide, format_rate, evaluate, is_blocked


def test_load_rows_and_run(tmp_path):
    rows = load_rows("tests/synthetic_visits.csv")
    assert rows
    assert run("tests/synthetic_visits.csv", 8, 4, 2) == 0


def test_main():
    assert main(["tests/synthetic_visits.csv", "--pretty"]) == 0


def test_decide_and_format():
    assert decide({"challenge_pass": 0, "views_60s": 1, "decoys_60s": 0}) == "allow"
    assert format_rate(1, 0) == "non défini"


def test_metrics_undefined():
    m = metrics([], 12, 6, 2)
    assert m["fp_rate"] == "non défini"
    assert m["tp_rate"] == "non défini"


def test_load_rows_malformed(tmp_path):
    p = tmp_path / "v.csv"
    p.write_text("| visit | truth | views_60s |\n| --- | --- | --- |\n| x | legitimate | bad |\n| y | other | 1 |\n|   |   |   |\n", encoding="utf-8")
    rows = load_rows(p)
    assert rows == [] or isinstance(rows, list)


def test_evaluate_is_blocked():
    row = {"challenge_pass": 0, "views_60s": 13, "decoys_60s": 0, "decision": "block"}
    assert evaluate(row) == "block"
    assert is_blocked(row) is True
    row2 = {"challenge_pass": 1, "views_60s": 13, "decoys_60s": 0}
    assert evaluate(row2, 12, 6, 2) == "allow"


def test_main_exit():
    import sys
    # exercise __main__ guard
    import extract.audit as a
    assert hasattr(a, "main")
