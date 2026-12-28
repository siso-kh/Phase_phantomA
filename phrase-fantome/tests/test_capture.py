"""Capture guard: read the capture before and after the work."""

from types import SimpleNamespace

from bs4 import BeautifulSoup

from extract.capture import GuardedResult, guarded, read_capture


def _candidate(holder):
    return SimpleNamespace(element=SimpleNamespace(get=lambda key: holder["value"]))


def test_unchanged_capture():
    candidate = _candidate({"value": "cap1"})
    out = guarded(candidate, lambda: "ok")
    assert out == ("ok", "cap1")
    assert out["capture"] == "cap1"
    assert out.etat == "ok"


def test_changes_twice_then_settles(monkeypatch):
    values = iter(["a", "b", "c", "c"])
    monkeypatch.setattr("extract.capture.read_capture", lambda candidate: next(values))
    calls = {"n": 0}

    def work():
        calls["n"] += 1
        return "ok"

    out = guarded(None, work)
    assert out.result == "ok"
    assert out.capture == "c"
    assert calls["n"] == 2


def test_never_settles(monkeypatch):
    values = iter(["a", "b", "c", "d", "e", "f"])
    monkeypatch.setattr("extract.capture.read_capture", lambda candidate: next(values))
    out = guarded(None, lambda: "ok")
    assert out.result == "ambigue"
    assert out.raison == "capture instable"
    assert out.capture == "f"


def test_read_capture_on_a_tag_and_on_other_objects():
    tag = BeautifulSoup('<div data-capture="abc"></div>', "html.parser").find("div")
    assert read_capture(tag) == "abc"
    assert read_capture(object()) is None


def test_guarded_result_is_comparable():
    result = GuardedResult({"etat": "trouvée"}, "cap")
    assert result["etat"] == "trouvée"
    assert result.get("missing") is None
    assert GuardedResult("ok", "cap").get("missing", 5) == 5
    assert result == GuardedResult({"etat": "trouvée"}, "cap")
    assert result == {"result": {"etat": "trouvée"}, "capture": "cap"}
    assert list(result) == [{"etat": "trouvée"}, "cap"]
