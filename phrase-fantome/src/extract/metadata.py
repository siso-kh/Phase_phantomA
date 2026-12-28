"""Resolve a discovered Block into a Meta record."""

from __future__ import annotations

import logging
import re
import warnings
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional

from bs4 import Tag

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

# DOM attribute that holds each field. An unresolved field returns the origin "none".
ATTRIBUTES = {name: f"data-{name}" for name in ("source", "status", "version", "from", "until")}

ISO_RE = re.compile(
    r"\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)?"
)
ARIA_TARGET_RE = re.compile(r"\s+")


def _normalize_key(value: str) -> str:
    return " ".join(str(value).split()).strip().lower()


def parse_utc(value: Any) -> Optional[datetime]:
    """Parse an ISO-8601 value into an aware UTC datetime. A value without a zone is rejected."""
    if value is None:
        return None
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return None
        return value.astimezone(UTC)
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
        return None
    return parsed.astimezone(UTC)


def _label_parts(label: Optional[str]) -> list[str]:
    if not label:
        return []
    return [part.strip() for part in str(label).split("·") if part.strip()]


def parse_label(label: Optional[str]) -> dict[str, str]:
    """Parse 'Bulletin officiel · En vigueur · v13 · B' into fields."""
    out: dict[str, str] = {}
    for part in _label_parts(label):
        key = _normalize_key(part)
        if key in SOURCE_MAP and "source" not in out:
            out["source"] = SOURCE_MAP[key]
        if key in STATUS_MAP and "status" not in out:
            out["status"] = STATUS_MAP[key]
        match = re.fullmatch(r"v(\d+)", part.strip(), re.I)
        if match and "version" not in out:
            out["version"] = match.group(1)
    return out


def _map_value(value: Any, mapping: dict[str, str], known: tuple[str, ...]) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    key = _normalize_key(text)
    if key in mapping:
        return mapping[key]
    low = text.lower()
    if low in known:
        return low
    return text


def map_source(value: Any) -> Optional[str]:
    return _map_value(value, SOURCE_MAP, ("official", "example"))


def map_status(value: Any) -> Optional[str]:
    return _map_value(value, STATUS_MAP, ("current", "archive", "expired"))


def _document_root(element: Tag):
    current = element
    while getattr(current, "parent", None) is not None:
        current = current.parent
    return current


def _aria_label_text(element: Tag) -> Optional[str]:
    """Return the text of an aria-label, or of the element an aria-labelledby points at."""
    direct = element.get("aria-label")
    if direct:
        return str(direct).strip()
    raw = element.get("aria-labelledby")
    if not raw:
        return None
    root = _document_root(element)
    for token in ARIA_TARGET_RE.split(str(raw).strip()):
        target = root.find(id=token) or element.find(id=token)
        if target is None:
            continue
        text = target.get_text(" ", strip=True)
        if text:
            return text
    return None


def _visible_label(element: Tag) -> Optional[str]:
    label = element.find("b", id=lambda value: isinstance(value, str) and value.lower().startswith("info-"))
    if label is None:
        return None
    text = label.get_text(" ", strip=True)
    return text or None


def _unique(values: list[str]) -> list[str]:
    seen: set[str] = set()
    unique: list[str] = []
    for value in values:
        if value not in seen:
            seen.add(value)
            unique.append(value)
    return unique


def _collect_timestamps(element: Tag) -> list[datetime]:
    """Return the `<time datetime>` values, then any ISO-looking text, in order."""
    raw = [str(t.get("datetime")).strip() for t in element.find_all("time", attrs={"datetime": True}) if t.get("datetime")]
    raw += [match.group(0).strip() for match in ISO_RE.finditer(element.get_text(" ", strip=True))]
    parsed = [parse_utc(value) for value in _unique([value for value in raw if value])]
    return [value for value in parsed if value is not None]


def _element_id_list(element: Tag) -> list[str]:
    ids: list[str] = []
    own = element.get("id")
    if own:
        ids.append(str(own).strip())
    label = element.find("b", id=lambda value: isinstance(value, str) and value.lower().startswith("info-"))
    if label is not None and label.get("id"):
        label_id = str(label.get("id")).strip()
        if label_id not in ids:
            ids.append(label_id)
    raw = element.get("aria-labelledby")
    if raw:
        for token in ARIA_TARGET_RE.split(str(raw).strip()):
            if token not in ids:
                ids.append(token)
    return ids


def _block_element(block: Any) -> Tag:
    if isinstance(block, Tag):
        return block
    if isinstance(block, (Block,)) or hasattr(block, "element"):
        element = block.element
        if isinstance(element, Tag):
            return element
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


def _unresolved(meta: Meta) -> list[str]:
    missing = [name for name in ("source", "status", "version", "valide_de", "valide_jusqua", "label") if getattr(meta, name) is None]
    if not meta.ids:
        missing.append("ids")
    return missing


def _warn_unresolved(meta: Meta) -> None:
    for name in _unresolved(meta):
        message = f"metadata: unresolved field '{name}'"
        logger.warning(message)
        warnings.warn(message, UserWarning, stacklevel=3)


def _pick(candidates: list[tuple[Any, str]]) -> tuple[Any, str]:
    """Return the first value that is not None, with its origin."""
    for value, origin in candidates:
        if value is not None:
            return value, origin
    return None, "none"


def _attribute(element: Tag, name: str) -> Optional[str]:
    raw = element.get(ATTRIBUTES[name])
    if raw in (None, ""):
        return None
    return str(raw).strip()


def _meta_value(block_meta: dict[str, Any], name: str) -> Optional[str]:
    raw = block_meta.get(name, block_meta.get(f"data-{name}"))
    if raw in (None, ""):
        return None
    return str(raw).strip()


def _resolve_simple(attribute: Optional[str], labels: list[dict[str, str]], block_meta: dict[str, Any], name: str, mapper) -> tuple[Any, str]:
    """Apply the order attribute, aria, visible label, block metadata for one text field."""
    return _pick([
        (mapper(attribute) if attribute is not None else None, "attribute"),
        (labels[0].get(name), "aria"),
        (labels[1].get(name), "visible"),
        (mapper(_meta_value(block_meta, name)) if _meta_value(block_meta, name) is not None else None, "metadata"),
    ])


def _resolve_version(attribute: Optional[str], labels: list[dict[str, str]], block_meta: dict[str, Any]) -> tuple[Any, str]:
    return _pick([
        (attribute, "attribute"),
        (labels[0].get("version"), "aria"),
        (labels[1].get("version"), "visible"),
        (_meta_value(block_meta, "version"), "metadata"),
    ])


def _meta_time(block_meta: dict[str, Any], name: str, index: int) -> Optional[str]:
    """Read a bound from the block metadata, then from its `times` list."""
    value = block_meta.get(name)
    if value in (None, ""):
        times = block_meta.get("times") or []
        value = times[index] if len(times) > index else None
    if value in (None, ""):
        return None
    return str(value).strip()


def _resolve_bounds(element: Tag, block_meta: dict[str, Any]) -> tuple[Optional[datetime], Optional[datetime], str, str, Optional[str]]:
    """Resolve the validity window. Return start, end, start origin, end origin, bad raw value."""
    timestamps = _collect_timestamps(element)
    raison: Optional[str] = None

    valide_de, from_origin = _pick([
        (parse_utc(_attribute(element, "from")), "attribute"),
        (timestamps[0] if timestamps else None, "time"),
        (parse_utc(_meta_time(block_meta, "from", 0)), "metadata"),
    ])
    bad_from = _attribute(element, "from")
    if valide_de is None and bad_from is not None:
        raison = bad_from
    elif valide_de is None and _meta_time(block_meta, "from", 0) is not None and from_origin == "metadata":
        raison = _meta_time(block_meta, "from", 0)

    valide_jusqua, until_origin = _pick([
        (parse_utc(_attribute(element, "until")), "attribute"),
        (timestamps[1] if len(timestamps) >= 2 else None, "time"),
        (parse_utc(_meta_time(block_meta, "until", 1)), "metadata"),
    ])
    if valide_jusqua is None and raison is None:
        bad_until = _attribute(element, "until")
        if bad_until is not None:
            raison = bad_until
        elif until_origin == "metadata" and _meta_time(block_meta, "until", 1) is not None:
            raison = _meta_time(block_meta, "until", 1)

    return valide_de, valide_jusqua, from_origin, until_origin, raison


def resolve(block: Any) -> Meta:
    """Resolve the metadata of one candidate block."""
    element = _block_element(block)
    block_meta = getattr(block, "metadata", {}) if not isinstance(block, Tag) else {}
    if not isinstance(block_meta, dict):
        block_meta = {}

    aria_text = _aria_label_text(element)
    visible = _visible_label(element)
    labels = [parse_label(aria_text), parse_label(visible)]

    source, source_origin = _resolve_simple(_attribute(element, "source"), labels, block_meta, "source", map_source)
    status, status_origin = _resolve_simple(_attribute(element, "status"), labels, block_meta, "status", map_status)
    version, version_origin = _resolve_version(_attribute(element, "version"), labels, block_meta)
    valide_de, valide_jusqua, from_origin, until_origin, raison = _resolve_bounds(element, block_meta)

    label = aria_text or visible
    if label is None and block_meta.get("info"):
        label = str(block_meta.get("info")).strip()

    meta = Meta(
        source=source,
        status=status,
        version=version,
        valide_de=valide_de,
        valide_jusqua=valide_jusqua,
        label=label,
        ids=_element_id_list(element),
        provenance={
            "source": source_origin,
            "status": status_origin,
            "version": version_origin,
            "valide_de": from_origin,
            "valide_jusqua": until_origin,
        },
        raison=raison,
    )
    _warn_unresolved(meta)
    return meta
