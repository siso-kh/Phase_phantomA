"""Clock injection and page-load budget."""

from datetime import datetime, timezone

from extract.clock import (
    can_load_page,
    last_load,
    now,
    parse_fixed,
    record_load,
    reset,
    set_now,
)


def test_injected_clock_wins():
    reset()
    set_now(datetime(2026, 1, 1, tzinfo=timezone.utc))
    assert now().year == 2026
    reset()


def test_fixed_now_from_environment(monkeypatch):
    reset()
    monkeypatch.setenv("P6_FIXED_NOW", "2026-12-22T00:00:00Z")
    assert now() == datetime(2026, 12, 22, tzinfo=timezone.utc)
    reset()


def test_fixed_now_without_zone_is_utc():
    assert parse_fixed("2026-12-22T00:00:00") == datetime(2026, 12, 22, tzinfo=timezone.utc)


def test_fixed_now_bad_value(monkeypatch):
    reset()
    monkeypatch.setenv("P6_FIXED_NOW", "not a date")
    assert now().year >= 2026
    reset()


def test_load_budget():
    reset()
    set_now(datetime(2026, 1, 1, tzinfo=timezone.utc))
    assert can_load_page() is True
    record_load()
    assert can_load_page() is False
    set_now(datetime(2026, 1, 1, 0, 31, tzinfo=timezone.utc))
    assert can_load_page() is True
    reset()
    assert last_load() is None
