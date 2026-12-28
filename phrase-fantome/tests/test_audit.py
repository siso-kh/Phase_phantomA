"""Audit rule, metrics and command line."""

from extract.audit import decide, evaluate, format_rate, is_blocked, load_rows, main, metrics, run


def test_passed_challenge_allows():
    assert decide({"challenge_pass": 1, "views_60s": 100, "decoys_60s": 10}) == "allow"


def test_view_threshold():
    assert decide({"challenge_pass": 0, "views_60s": 13, "decoys_60s": 0}) == "block"
    assert decide({"challenge_pass": 0, "views_60s": 12, "decoys_60s": 0}) == "allow"


def test_burst_with_decoys():
    assert decide({"challenge_pass": 0, "views_60s": 7, "decoys_60s": 2}) == "block"
    assert decide({"challenge_pass": 0, "views_60s": 7, "decoys_60s": 1}) == "allow"
    assert decide({"challenge_pass": 0, "views_60s": 6, "decoys_60s": 2}) == "allow"


def test_custom_thresholds():
    row = {"challenge_pass": 0, "views_60s": 10, "decoys_60s": 0}
    assert decide(row, threshold=10) == "allow"
    assert decide(row, threshold=9) == "block"


def test_undefined_rate_on_empty_class():
    assert format_rate(0, 0) == "non défini"
    measured = metrics([], 12, 6)
    assert measured["fp_rate"] == "non défini"
    assert measured["tp_rate"] == "non défini"


def test_format_rate():
    assert format_rate(1, 2) == "1/2 = 50.0 %"
    assert format_rate(1, 0) == "non défini"


def test_baseline_numbers():
    rows = load_rows("data/logs/visites.csv")
    measured = metrics(rows, 12, 6)
    assert (measured["legit_total"], measured["bot_total"]) == (120, 40)
    assert (measured["blocked_legit"], measured["blocked_bots"]) == (10, 27)
    assert measured["allowed_legit"] == 110
    assert measured["allowed_bots"] == 13


def test_alternative_numbers():
    rows = load_rows("data/logs/visites.csv")
    measured = metrics(rows, 8, 4, 2)
    assert (measured["blocked_legit"], measured["blocked_bots"]) == (20, 31)


def test_metadata_aliases():
    row = {"challenge_pass": 0, "views_60s": 13, "decoys_60s": 0, "decision": "block"}
    assert evaluate(row) == "block"
    assert is_blocked(row) is True
    assert evaluate({"challenge_pass": 1, "views_60s": 13, "decoys_60s": 0}, 12, 6, 2) == "allow"


def test_load_rows_skips_unknown_truth():
    rows = load_rows("tests/synthetic_visits.csv")
    assert rows
    assert {row["truth"] for row in rows} <= {"legitimate", "automated"}


def test_load_rows_on_a_malformed_file(tmp_path):
    path = tmp_path / "v.csv"
    path.write_text(
        "| visit | truth | views_60s |\n"
        "| --- | --- | --- |\n"
        "| x | legitimate | bad |\n"
        "| y | other | 1 |\n"
        "|   |   |   |\n",
        encoding="utf-8",
    )
    rows = load_rows(path)
    assert len(rows) == 1
    assert rows[0]["views_60s"] == "bad"


def test_run_and_main():
    assert run("tests/synthetic_visits.csv", 8, 4, 2) == 0
    assert main(["tests/synthetic_visits.csv"]) == 0
