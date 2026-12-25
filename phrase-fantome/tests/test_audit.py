from extract.audit import decide, format_rate, load_rows, metrics


def test_decide_challenge_pass():
    row = {"challenge_pass": 1, "views_60s": 100, "decoys_60s": 10}
    assert decide(row) == "allow"


def test_decide_views_threshold():
    row = {"challenge_pass": 0, "views_60s": 13, "decoys_60s": 0}
    assert decide(row) == "block"


def test_decide_burst():
    row = {"challenge_pass": 0, "views_60s": 7, "decoys_60s": 2}
    assert decide(row) == "block"


def test_zero_division():
    assert format_rate(0, 0) == "non défini"
    m = metrics([], 12, 6)
    assert m["fp_rate"] == "non défini"
    assert m["tp_rate"] == "non défini"


def test_baseline_numbers():
    rows = load_rows("data/logs/visites.csv")
    m = metrics(rows, 12, 6)
    assert m["blocked_legit"] == 10
    assert m["blocked_bots"] == 27
    assert m["legit_total"] == 120
    assert m["bot_total"] == 40
