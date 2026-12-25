from extract.cli import main


def test_cli_classify(tmp_path):
    out = tmp_path / "out"
    rc = main(["classify", "--file", "data/snapshots/01.html", "--out", str(out), "--pretty"])
    assert rc == 0


def test_cli_help():
    assert main([]) == 2


def test_cli_error():
    assert main(["classify", "--file", "nope.html"]) == 2
