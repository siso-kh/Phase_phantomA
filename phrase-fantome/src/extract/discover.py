"""Structural discovery of candidate blocks in a P6 snapshot.

Discovery never selects on tag name, class, or position.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import List

from bs4 import Tag

from .normalize import normalize

KNOWN_LABELS = {
    "bulletin officiel",
    "démonstration",
    "demonstration",
    "en vigueur",
    "archive",
    "expiré",
    "expired",
    "échu",
    "echu",
}
VERSION_RE = re.compile(r"v\d+", re.I)
METADATA_ATTRS = ("data-bloc", "data-source", "data-status", "data-version", "data-from", "data-until")
ARIA_TOKENS_RE = re.compile(r"\s+")


def _label_known(text: str) -> bool:
    low = (text or "").strip().lower()
    if any(label in low for label in KNOWN_LABELS):
        return True
    return bool(VERSION_RE.search(low))


def _aria_target_text(section: Tag, token: str) -> str:
    target = section.find(id=token)
    if target is None:
        return ""
    return target.get_text(" ", strip=True)


def _has_known_aria(el: Tag, section: Tag) -> bool:
    raw = el.get("aria-label")
    if raw and _label_known(str(raw)):
        return True
    labelled = el.get("aria-labelledby")
    if not labelled:
        return False
    return any(_label_known(_aria_target_text(section, token)) for token in ARIA_TOKENS_RE.split(str(labelled).strip()))


def _is_metadata_hit(el: Tag, section: Tag) -> bool:
    if el.get("data-bloc"):
        return True
    element_id = el.get("id")
    if isinstance(element_id, str) and re.match(r"bloc-", element_id, re.I):
        return True
    if any(el.get(attr) for attr in METADATA_ATTRS):
        return True
    return _has_known_aria(el, section)


def _text_len(el: Tag) -> int:
    return len(" ".join((el.get_text() or "").split()))


def _promote(hit: Tag, section: Tag) -> Tag:
    """Climb to the first container that holds enough text to be a block."""
    if _text_len(hit) >= 20:
        return hit
    current = hit
    for _ in range(3):
        parent = current.parent
        if parent is None or parent is section:
            break
        if isinstance(parent, Tag) and _text_len(parent) >= 20:
            return parent
        current = parent
    return hit


def _is_descendant(child: Tag, parent: Tag) -> bool:
    current = child.parent
    while current is not None:
        if current is parent:
            return True
        current = current.parent
    return False


def _bloc_id(el: Tag) -> str:
    if el.get("data-bloc"):
        return str(el.get("data-bloc")).strip()
    if el.get("id"):
        return str(el.get("id")).strip()
    text = normalize(el)
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


@dataclass
class Candidate:
    element: Tag
    bloc_id: str


# Backwards-compatible alias.
Block = Candidate


def _outermost(elements: list[Tag]) -> list[Tag]:
    kept = []
    for element in elements:
        if any(other is not element and _is_descendant(element, other) for other in elements):
            continue
        kept.append(element)
    return kept


def _document_order(section: Tag) -> dict[int, int]:
    order: dict[int, int] = {}
    for index, node in enumerate(section.descendants):
        if isinstance(node, Tag) and id(node) not in order:
            order[id(node)] = index
    return order


def find_candidates(section: Tag) -> List[Candidate]:
    """Return the candidate blocks of the section, in document order."""
    if not isinstance(section, Tag):
        return []

    promoted = []
    seen: set[int] = set()
    for hit in section.find_all(True):
        if not _is_metadata_hit(hit, section):
            continue
        candidate = _promote(hit, section)
        if id(candidate) in seen:
            continue
        seen.add(id(candidate))
        promoted.append(candidate)

    order = _document_order(section)
    elements = sorted(_outermost(promoted), key=lambda element: order.get(id(element), 10**9))
    return [Candidate(element=element, bloc_id=_bloc_id(element)) for element in elements]
