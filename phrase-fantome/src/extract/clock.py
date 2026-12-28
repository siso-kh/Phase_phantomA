"""Injectable clock and page-load budget."""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from typing import Optional

UTC = timezone.utc
BUDGET_MINUTES = 30
FIXED_NOW_ENV = "P6_FIXED_NOW"

_now_value: Optional[datetime] = None
_last_load: Optional[datetime] = None


def parse_fixed(value: str) -> Optional[datetime]:
    """Parse a fixed clock value. A value without a zone is read as UTC."""
    text = str(value).strip()
    if not text:
        return None
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def now() -> datetime:
    """Return the current UTC time.

    A value set by `set_now()` wins. Else `P6_FIXED_NOW` wins. Else the system clock.
    """
    if _now_value is not None:
        return _now_value
    fixed = parse_fixed(os.environ.get(FIXED_NOW_ENV, ""))
    if fixed is not None:
        return fixed
    return datetime.now(UTC)


def set_now(value: datetime) -> None:
    global _now_value
    _now_value = value


def reset() -> None:
    global _now_value, _last_load
    _now_value = None
    _last_load = None


def can_load_page() -> bool:
    current = now()
    if _last_load is None:
        return True
    return (current - _last_load) >= timedelta(minutes=BUDGET_MINUTES)


def record_load() -> None:
    global _last_load
    _last_load = now()


def last_load() -> Optional[datetime]:
    return _last_load
