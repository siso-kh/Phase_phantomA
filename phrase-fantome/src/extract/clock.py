"""Injectable clock and page-load budget."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

BUDGET_MINUTES = 30

_now_value: Optional[datetime] = None
_last_load: Optional[datetime] = None


def _default_now() -> datetime:
    return datetime.now(timezone.utc)


def now() -> datetime:
    if _now_value is not None:
        return _now_value
    return _default_now()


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
