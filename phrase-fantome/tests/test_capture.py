from types import SimpleNamespace
import pytest

from extract.capture import guarded, read_capture


def _candidate(holder):
    return SimpleNamespace(element=SimpleNamespace(get=lambda key: holder["value"]))


def test_unchanged():
    holder = {"value": "cap1"}
    cand = _candidate(holder)
    out = guarded(cand, lambda: "ok")
    assert out == ("ok", "cap1")
    assert out["capture"] == "cap1"


def test_changes_twice_then_settles(monkeypatch):
    values = iter(["a", "b", "c", "c"])
    monkeypatch.setattr("extract.capture.read_capture", lambda c: next(values))
    calls = {"n": 0}

    def fn():
        calls["n"] += 1
        return "ok"

    out = guarded(None, fn)
    assert out.result == "ok"
    assert out.capture == "c"
    assert calls["n"] == 2


def test_never_settles(monkeypatch):
    values = iter(["a", "b", "c", "d", "e", "f"])
    monkeypatch.setattr("extract.capture.read_capture", lambda c: next(values))
    out = guarded(None, lambda: "ok")
    assert out.result == "ambigue"
    assert out.raison == "capture instable"
    assert out.capture == "f"
