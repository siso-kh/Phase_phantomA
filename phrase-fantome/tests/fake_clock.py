"""Monkeypatchable clock used by the extractor and the tests.

Tests can freeze the execution timestamp by replacing ``now``:

    monkeypatch.setattr("tests.fake_clock.now", lambda: fixed_datetime)
"""

from __future__ import annotations

import os
from datetime import datetime, timezone


def now() -> datetime:
    fixed = os.environ.get("P6_FIXED_NOW")
    if fixed:
        value = fixed.strip()
        if value.endswith(("Z", "z")):
            value = value[:-1] + "+00:00"
        return datetime.fromisoformat(value)
    return datetime.now(timezone.utc)
