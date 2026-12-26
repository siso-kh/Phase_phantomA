"""Structural discovery of candidate blocks in a P6 snapshot.

Discovery never selects on tag name, class, or position.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from typing import List, Optional

from bs4 import BeautifulSoup, Tag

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


def _label_known(text: str) -> bool:
    low = (text or "").strip().lower()
    if any(label in low for label in KNOWN_LABELS):
        return True
    return bool(VERSION_RE.search(low))


def _aria_target_text(section: Tag, token: str) -> str:
    target = section.find(id=token)
    if target is None:
        # fallback search whole document
        target = section.find(id=token)
    if target is None:
        return ""
    return target.get_text(" ", strip=True)


def _is_metadata_hit(el: Tag, section: Tag) -> bool:
    if el.get("data-bloc"):
        return True
    eid = el.get("id")
    if isinstance(eid, str) and re.match(r"bloc-", eid, re.I):
        return True
    for attr in ("data-source", "data-status", "data-version", "data-from", "data-until"):
        if el.get(attr):
            return True
    if el.get("aria-label"):
        if _label_known(str(el.get("aria-label"))):
            return True
    raw = el.get("aria-labelledby")
    if raw:
        for token in str(raw).split():
            if _label_known(_aria_target_text(section, token)):
                return True
    return False


def _text_len(el: Tag) -> int:
    return len(" ".join((el.get_text() or "").split()))


def _promote(hit: Tag, section: Tag) -> Tag:
    if _text_len(hit) >= 20:
        return hit
    cur = hit
    for _ in range(3):
        parent = cur.parent
        if parent is None or parent is section:
            break
        if isinstance(parent, Tag) and _text_len(parent) >= 20:
            return parent
        cur = parent
    return hit


def _is_descendant(child: Tag, parent: Tag) -> bool:
    cur = child.parent
    while cur is not None:
        if cur is parent:
            return True
        cur = cur.parent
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


def find_candidates(section: Tag) -> List[Candidate]:
    if not isinstance(section, Tag):
        return []

    hits = [el for el in section.find_all(True) if _is_metadata_hit(el, section)]

    promoted = []
    seen_ids = set()
    for hit in hits:
        cand_el = _promote(hit, section)
        if id(cand_el) in seen_ids:
            continue
        seen_ids.add(id(cand_el))
        promoted.append(cand_el)

    # Outermost wins.
    result_elements = []
    for el in promoted:
        if any(other is not el and _is_descendant(el, other) for other in promoted):
            continue
        result_elements.append(el)

    # Document order.
    order = {}
    for i, el in enumerate(section.descendants):
        if isinstance(el, Tag) and id(el) not in order:
            order[id(el)] = i
    result_elements.sort(key=lambda e: order.get(id(e), 10**9))

    candidates = [Candidate(element=el, bloc_id=_bloc_id(el)) for el in result_elements]
    return candidates
