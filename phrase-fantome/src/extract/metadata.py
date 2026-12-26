"""Resolve a discovered Block into a Meta record."""

from __future__ import annotations

import logging
import re
import warnings
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Iterable, Optional

from bs4 import BeautifulSoup, Tag

from .discover import Block

logger = logging.getLogger(__name__)

UTC = timezone.utc

STATUS_MAP = {
    "en vigueur": "current",
    "en_vigueur": "current",
    "current": "current",
    "valide": "current",
    "archive": "archive",
    "archivé": "archive",
    "archived": "archive",
    "échu": "expired",
    "echu": "expired",
    "expired": "expired",
    "expire": "expired",
    "expiré": "expired",
}

SOURCE_MAP = {
    "bulletin officiel": "official",
    "bulletin_officiel": "official",
    "official": "official",
    "officiel": "official",
    "démonstration": "example",
    "demonstration": "example",
    "example": "example",
    "exemple": "example",
    "demo": "example",
}

ISO_RE = re.compile(
    r"\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)?"
)


def _normalize_key(value: str) -> str:
    return " ".join(str(value).split()).strip().lower()


def parse_utc(value: Any) -> Optional[datetime]:
    """Parse an ISO-8601 value into an aware UTC datetime."""
    if value is None:
        return None
    if isinstance(value, datetime):
        dt = value
        if dt.tzinfo is None:
            return None
        return dt.astimezone(UTC)
    text = str(value).strip()
    if not text:
        return None
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    # Handle space separator.
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        return None
    return dt.astimezone(UTC)


def _label_parts(label: Optional[str]) -> list[str]:
    if not label:
        return []
    return [p.strip() for p in str(label).split("·") if p.strip()]


def parse_label(label: Optional[str]) -> dict[str, str]:
    """Parse 'Bulletin officiel · En vigueur · v13 · B' into fields."""
    out: dict[str, str] = {}
    for part in _label_parts(label):
        key = _normalize_key(part)
        if key in SOURCE_MAP and "source" not in out:
            out["source"] = SOURCE_MAP[key]
        if key in STATUS_MAP and "status" not in out:
            out["status"] = STATUS_MAP[key]
        m = re.fullmatch(r"v(\d+)", part.strip(), re.I)
        if m and "version" not in out:
            out["version"] = m.group(1)
    return out


def _map_source(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    key = _normalize_key(text)
    if key in SOURCE_MAP:
        return SOURCE_MAP[key]
    low = text.lower()
    if low in ("official", "example"):
        return low
    return text


def _map_status(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    key = _normalize_key(text)
    if key in STATUS_MAP:
        return STATUS_MAP[key]
    low = text.lower()
    if low in ("current", "archive", "expired"):
        return low
    return text


def _root_of(element: Tag):
    cur = element
    while getattr(cur, "parent", None) is not None:
        cur = cur.parent
    return cur


def _aria_text(element: Tag, attr: str) -> Optional[str]:
    if attr != "aria-labelledby":
        direct = element.get(attr)
        if direct:
            return str(direct).strip()
    if attr == "aria-labelledby":
        raw = element.get("aria-labelledby")
        if raw:
            for token in str(raw).split():
                root = _root_of(element)
                target = None
                try:
                    target = root.find(id=token)
                except Exception:
                    target = None
                if target is None:
                    target = element.find(id=token)
                if target is not None:
                    text = target.get_text(" ", strip=True)
                    if text:
                        return text
    return None


def _visible_label(element: Tag) -> Optional[str]:
    b = element.find("b", id=lambda v: isinstance(v, str) and v.lower().startswith("info-"))
    if b is not None:
        text = b.get_text(" ", strip=True)
        if text:
            return text
    return None


def _collect_timestamps(element: Tag) -> list[datetime]:
    values: list[str] = []
    for t in element.find_all("time", attrs={"datetime": True}):
        if t.get("datetime"):
            values.append(str(t.get("datetime")).strip())
    # ISO-looking text.
    text = element.get_text(" ", strip=True)
    for match in ISO_RE.finditer(text):
        candidate = match.group(0).strip()
        if candidate:
            values.append(candidate)
    # Deduplicate while preserving order.
    seen: set[str] = set()
    unique: list[str] = []
    for v in values:
        if v not in seen:
            seen.add(v)
            unique.append(v)
    result: list[datetime] = []
    for v in unique:
        dt = parse_utc(v)
        if dt is not None:
            result.append(dt)
    return result


def _element_id_list(element: Tag) -> list[str]:
    ids: list[str] = []
    if element.get("id"):
        ids.append(str(element.get("id")).strip())
    b = element.find("b", id=lambda v: isinstance(v, str) and v.lower().startswith("info-"))
    if b is not None and b.get("id"):
        bid = str(b.get("id")).strip()
        if bid not in ids:
            ids.append(bid)
    raw = element.get("aria-labelledby")
    if raw:
        for token in str(raw).split():
            if token not in ids:
                ids.append(token)
    return ids


def _block_element(block: Any) -> Tag:
    if isinstance(block, Tag):
        return block
    if isinstance(block, Block):
        return block.element
    if hasattr(block, "element"):
        return block.element
    raise TypeError("resolve() expects a Block or Tag")


@dataclass
class Meta:
    source: Optional[str] = None
    status: Optional[str] = None
    version: Optional[str] = None
    valide_de: Optional[datetime] = None
    valide_jusqua: Optional[datetime] = None
    label: Optional[str] = None
    ids: list[str] = field(default_factory=list)
    provenance: dict[str, str] = field(default_factory=dict)
    raison: Optional[str] = None

    # Aliases.
    @property
    def valid_from(self) -> Optional[datetime]:
        return self.valide_de

    @property
    def valid_until(self) -> Optional[datetime]:
        return self.valide_jusqua

    @property
    def id(self) -> Optional[str]:
        return self.ids[0] if self.ids else None

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "status": self.status,
            "version": self.version,
            "valide_de": self.valide_de,
            "valide_jusqua": self.valide_jusqua,
            "label": self.label,
            "ids": list(self.ids),
            "provenance": dict(self.provenance),
            "raison": self.raison,
        }

    def __getitem__(self, key: str) -> Any:
        return self.to_dict()[key]

    def get(self, key: str, default: Any = None) -> Any:
        return self.to_dict().get(key, default)


def _warn_unresolved(meta: Meta) -> None:
    if meta.source is None:
        msg = "metadata: unresolved field 'source'"
        logger.warning(msg)
        warnings.warn(msg, UserWarning, stacklevel=3)
    if meta.status is None:
        msg = "metadata: unresolved field 'status'"
        logger.warning(msg)
        warnings.warn(msg, UserWarning, stacklevel=3)
    if meta.version is None:
        msg = "metadata: unresolved field 'version'"
        logger.warning(msg)
        warnings.warn(msg, UserWarning, stacklevel=3)
    if meta.valide_de is None:
        msg = "metadata: unresolved field 'valide_de'"
        logger.warning(msg)
        warnings.warn(msg, UserWarning, stacklevel=3)
    if meta.valide_jusqua is None:
        msg = "metadata: unresolved field 'valide_jusqua'"
        logger.warning(msg)
        warnings.warn(msg, UserWarning, stacklevel=3)
    if meta.label is None:
        msg = "metadata: unresolved field 'label'"
        logger.warning(msg)
        warnings.warn(msg, UserWarning, stacklevel=3)
    if not meta.ids:
        msg = "metadata: unresolved field 'ids'"
        logger.warning(msg)
        warnings.warn(msg, UserWarning, stacklevel=3)


def resolve(block: Any) -> Meta:
    element = _block_element(block)
    block_meta = getattr(block, "metadata", {}) if not isinstance(block, Tag) else {}
    if not isinstance(block_meta, dict):
        block_meta = {}

    # Explicit attributes.
    source_attr = element.get("data-source")
    status_attr = element.get("data-status")
    version_attr = element.get("data-version")
    from_attr = element.get("data-from")
    until_attr = element.get("data-until")

    # Aria label text.
    aria_text = None
    if element.get("aria-label"):
        aria_text = str(element.get("aria-label")).strip()
    elif element.get("aria-labelledby"):
        aria_text = _aria_text(element, "aria-labelledby")

    # Visible label.
    visible = _visible_label(element)

    provenance = {}
    raison = None

    # Source resolution.
    source = None
    if source_attr not in (None, ""):
        source = _map_source(source_attr)
        provenance["source"] = "attribute"
    if source is None and aria_text:
        parsed = parse_label(aria_text).get("source")
        if parsed is not None:
            source = parsed
            provenance["source"] = "aria"
    if source is None and visible:
        parsed = parse_label(visible).get("source")
        if parsed is not None:
            source = parsed
            provenance["source"] = "visible"
    if source is None:
        val = block_meta.get("source", block_meta.get("data-source"))
        if val not in (None, ""):
            source = _map_source(val)
            provenance["source"] = "metadata"
    if "source" not in provenance:
        provenance["source"] = "none"

    # Status resolution.
    status = None
    if status_attr not in (None, ""):
        status = _map_status(status_attr)
        provenance["status"] = "attribute"
    if status is None and aria_text:
        parsed = parse_label(aria_text).get("status")
        if parsed is not None:
            status = parsed
            provenance["status"] = "aria"
    if status is None and visible:
        parsed = parse_label(visible).get("status")
        if parsed is not None:
            status = parsed
            provenance["status"] = "visible"
    if status is None:
        val = block_meta.get("status", block_meta.get("data-status"))
        if val not in (None, ""):
            status = _map_status(val)
            provenance["status"] = "metadata"
    if "status" not in provenance:
        provenance["status"] = "none"

    # Version resolution.
    version = None
    if version_attr not in (None, ""):
        version = str(version_attr).strip()
        provenance["version"] = "attribute"
    if version is None and aria_text:
        parsed = parse_label(aria_text).get("version")
        if parsed is not None:
            version = parsed
            provenance["version"] = "aria"
    if version is None and visible:
        parsed = parse_label(visible).get("version")
        if parsed is not None:
            version = parsed
            provenance["version"] = "visible"
    if version is None:
        val = block_meta.get("version", block_meta.get("data-version"))
        if val not in (None, ""):
            version = str(val).strip()
            provenance["version"] = "metadata"
    if "version" not in provenance:
        provenance["version"] = "none"

    label = aria_text or visible
    if label is None and block_meta.get("info"):
        label = str(block_meta.get("info")).strip()

    # Timestamps.
    valide_de = None
    valide_jusqua = None
    from_origin = "none"
    until_origin = "none"

    if from_attr not in (None, ""):
        raw = str(from_attr).strip()
        valide_de = parse_utc(raw)
        from_origin = "attribute"
        if valide_de is None:
            raison = raw

    timestamps = _collect_timestamps(element)
    if valide_de is None and timestamps:
        valide_de = timestamps[0]
        from_origin = "time"
    if valide_jusqua is None and len(timestamps) >= 2:
        valide_jusqua = timestamps[1]
        until_origin = "time"

    if valide_de is None and from_origin in ("none",):
        fallback_from = block_meta.get("from")
        if fallback_from in (None, ""):
            times = block_meta.get("times") or []
            fallback_from = times[0] if times else None
        if fallback_from not in (None, ""):
            raw = str(fallback_from).strip()
            valide_de = parse_utc(raw)
            from_origin = "metadata"
            if valide_de is None and raison is None:
                raison = raw

    if until_attr not in (None, ""):
        raw = str(until_attr).strip()
        valide_jusqua = parse_utc(raw)
        until_origin = "attribute"
        if valide_jusqua is None and raison is None:
            raison = raw
    if valide_jusqua is None and until_origin == "none" and len(timestamps) < 2:
        fallback_until = block_meta.get("until")
        if fallback_until in (None, ""):
            times = block_meta.get("times") or []
            fallback_until = times[1] if len(times) >= 2 else None
        if fallback_until not in (None, ""):
            raw = str(fallback_until).strip()
            valide_jusqua = parse_utc(raw)
            until_origin = "metadata"
            if valide_jusqua is None and raison is None:
                raison = raw

    provenance["valide_de"] = from_origin
    provenance["valide_jusqua"] = until_origin

    meta = Meta(
        source=source,
        status=status,
        version=version,
        valide_de=valide_de,
        valide_jusqua=valide_jusqua,
        label=label,
        ids=_element_id_list(element),
        provenance=provenance,
        raison=raison,
    )
    _warn_unresolved(meta)
    return meta


# Aliases for callers/tests.
def resolve_metadata(block: Any) -> Meta:
    return resolve(block)


def resolve_block(block: Any) -> Meta:
    return resolve(block)


def resolve_meta(block: Any) -> Meta:
    return resolve(block)
