"""Validation rules for a resolved Meta record."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional, Tuple

from .metadata import Meta, parse_utc

UTC = timezone.utc


def _as_meta(meta: Any) -> Any:
    return meta


def _get(meta: Any, key: str) -> Any:
    if isinstance(meta, dict):
        return meta.get(key)
    if hasattr(meta, key):
        return getattr(meta, key)
    if hasattr(meta, "get"):
        try:
            return meta.get(key)
        except Exception:
            pass
    return None


def _parse_observed(observed_utc: Any) -> Optional[datetime]:
    if observed_utc is None:
        return None
    if isinstance(observed_utc, datetime):
        dt = observed_utc
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        return dt.astimezone(UTC)
    return parse_utc(observed_utc)


def evaluate(meta: Any, observed_utc: Any) -> Tuple[bool, str]:
    """Apply validation rules in order. Return (accepted, reason)."""
    source = _get(meta, "source")
    status = _get(meta, "status")
    label = _get(meta, "label")
    valide_de = _get(meta, "valide_de")
    valide_jusqua = _get(meta, "valide_jusqua")

    label_text = "" if label is None else str(label)
    label_low = label_text.lower()

    # a. Source must be official.
    is_official = (source == "official") or ("bulletin officiel" in label_low)
    is_demo = (source == "example") or ("démonstration" in label_low) or ("demonstration" in label_low)
    if is_demo:
        return False, "demonstration"
    if not is_official:
        return False, "non-officiel"

    # b. Status must not be archive.
    is_archived = (status == "archive") or ("archive" in label_low)
    if is_archived:
        return False, "archive"
    is_expired = (status == "expired") or ("échu" in label_low) or ("expiré" in label_low) or ("expired" in label_low)
    if is_expired:
        return False, "expiré"

    # Convert bounds.
    dt_de = valide_de
    if isinstance(dt_de, str):
        dt_de = parse_utc(dt_de)
    dt_jusqua = valide_jusqua
    if isinstance(dt_jusqua, str):
        dt_jusqua = parse_utc(dt_jusqua)

    # c. Window: start <= t_obs < end; missing bound is open; missing t_obs is hard failure.
    observed = _parse_observed(observed_utc)
    if observed is None:
        return False, "t_obs manquant"

    if dt_de is not None and observed < dt_de:
        return False, "pas-encore-valide"
    if dt_jusqua is not None and not (observed < dt_jusqua):
        return False, "expire"

    return True, "valide"
