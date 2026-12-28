"""Command line: exit codes, printed JSON, written file."""

import json

from extract.cli import main

SNAPSHOT = "data/snapshots/01.html"


def test_classify_writes_a_file(tmp_path, capsys):
    assert main(["classify", "--file", SNAPSHOT, "--out", str(tmp_path), "--pretty"]) == 0
    assert list(tmp_path.glob("*.json"))
    json.loads(capsys.readouterr().out)


def test_classify_without_out_prints(tmp_path, capsys):
    assert main(["classify", "--file", SNAPSHOT]) == 0
    assert json.loads(capsys.readouterr().out)["etat"] == "absente"
    assert not list(tmp_path.glob("*.json"))


def test_empty_out_prints(capsys):
    assert main(["classify", "--file", SNAPSHOT, "--out", ""]) == 0
    assert json.loads(capsys.readouterr().out)


def test_no_command_prints_help():
    assert main([]) == 2


def test_missing_file_returns_an_error():
    assert main(["classify", "--file", "nope.html"]) == 2
