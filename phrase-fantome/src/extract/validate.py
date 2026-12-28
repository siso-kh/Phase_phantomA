"""Validation rules for a resolved Meta record."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional, Tuple

from .metadata import parse_utc

UTC = timezone.utc


def _get(meta: Any, key: str) -> Any:
    """Read a field from a Meta record or from a plain dict."""
    if isinstance(meta, dict):
        return meta.get(key)
    if hasattr(meta, key):
        return getattr(meta, key)
    if hasattr(meta, "get"):
        try:
            return meta.get(key)
        except Exception:
            return None
    return None


def _parse_observed(observed_utc: Any) -> Optional[datetime]:
    if observed_utc is None:
        return None
    if isinstance(observed_utc, datetime):
        observed = observed_utc
        if observed.tzinfo is None:
            observed = observed.replace(tzinfo=UTC)
        return observed.astimezone(UTC)
    return parse_utc(observed_utc)


def _bound(value: Any) -> Optional[datetime]:
    if isinstance(value, str):
        return parse_utc(value)
    return value


def evaluate(meta: Any, observed_utc: Any) -> Tuple[bool, str]:
    """Apply the rules in order. Return (accepted, reason).

    The order is fixed: source, status, then the validity window.
    """
    source = _get(meta, "source")
    status = _get(meta, "status")
    label = _get(meta, "label")
    label_low = "" if label is None else str(label).lower()

    # a. The source must be official. A demonstration block is rejected first.
    if (source == "example") or ("démonstration" in label_low) or ("demonstration" in label_low):
        return False, "demonstration"
    if not ((source == "official") or ("bulletin officiel" in label_low)):
        return False, "non-officiel"

    # b. The status must be current.
    if (status == "archive") or ("archive" in label_low):
        return False, "archive"
    if (status == "expired") or any(word in label_low for word in ("échu", "expiré", "expired")):
        return False, "expiré"

    # c. Start included, end excluded. A missing bound is open. A missing observation is a failure.
    observed = _parse_observed(observed_utc)
    if observed is None:
        return False, "t_obs manquant"

    start = _bound(_get(meta, "valide_de"))
    end = _bound(_get(meta, "valide_jusqua"))
    if start is not None and observed < start:
        return False, "pas-encore-valide"
    if end is not None and not (observed < end):
        return False, "expire"

    return True, "valide"
