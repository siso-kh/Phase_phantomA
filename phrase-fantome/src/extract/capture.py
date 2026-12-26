"""Capture guard: retry reads while data-capture changes."""

from __future__ import annotations

from bs4 import Tag

from typing import Any, Callable


def read_capture(candidate: Any) -> Any:
    if isinstance(candidate, Tag):
        element = candidate
    else:
        element = getattr(candidate, "element", candidate)
    if hasattr(element, "get"):
        return element.get("data-capture")
    return None


class GuardedResult:
    def __init__(self, result: Any, capture: Any, raison: str | None = None):
        self.result = result
        self.capture = capture
        self.raison = raison
        if isinstance(result, dict):
            self.etat = result.get("etat", result.get("state"))
        else:
            self.etat = result

    def __iter__(self):
        yield self.result
        yield self.capture

    def __getitem__(self, key: Any) -> Any:
        if key in ("result", "capture", "raison", "etat"):
            return getattr(self, key)
        if isinstance(self.result, dict):
            return self.result.get(key)
        raise KeyError(key)

    def __eq__(self, other: Any) -> bool:
        if isinstance(other, GuardedResult):
            return (self.result, self.capture, self.raison) == (other.result, other.capture, other.raison)
        if isinstance(other, tuple):
            return (self.result, self.capture) == other
        if isinstance(other, str):
            return self.result == other
        if isinstance(other, dict):
            return all(self.get(k) == v for k, v in other.items() if k in ("result", "capture", "raison", "etat"))
        return False

    def get(self, key: Any, default: Any = None) -> Any:
        try:
            return self[key]
        except Exception:
            return default


def guarded(candidate: Any, fn: Callable[[], Any]) -> GuardedResult:
    last_capture = None
    for _ in range(3):
        before = read_capture(candidate)
        result = fn()
        after = read_capture(candidate)
        last_capture = after
        if before == after:
            return GuardedResult(result, after)
    return GuardedResult("ambigue", last_capture, raison="capture instable")
