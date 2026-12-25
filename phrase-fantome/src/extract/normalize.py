"""Text normalization helpers for phrase-fantome."""

from __future__ import annotations

import copy
import html as _html
import re
import unicodedata
from bs4 import BeautifulSoup, Comment, NavigableString, Tag


def _is_info_b(tag: Tag) -> bool:
    if not isinstance(tag, Tag):
        return False
    if tag.name != "b":
        return False
    tid = tag.get("id")
    return isinstance(tid, str) and tid.lower().startswith("info-")


def _remove_for_text(clone: Tag) -> None:
    # aria targets
    raw = clone.get("aria-labelledby")
    if raw:
        for token in str(raw).split():
            for target in list(clone.find_all(id=token)):
                target.decompose()
    # <time> elements
    for t in list(clone.find_all("time")):
        t.decompose()
    # <b id="info-*">
    for b in list(clone.find_all("b")):
        if _is_info_b(b):
            b.decompose()
    # label block: containers whose id starts with info-
    for el in list(clone.find_all(True)):
        eid = el.get("id")
        if isinstance(eid, str) and eid.lower().startswith("info-"):
            el.decompose()


def normalize_text_node(value: str) -> str:
    part = str(value)
    part = part.strip()
    part = re.sub(r"\s+", " ", part)
    part = unicodedata.normalize("NFC", part)
    return part


def normalize_node(node: Any) -> str:
    if isinstance(node, str):
        # Treat as already-extracted text.
        return normalize_text_node(node)
    clone = copy.copy(node)
    if isinstance(clone, Tag):
        _remove_for_text(clone)
    parts: list[str] = []
    root = clone
    for descendant in getattr(root, "descendants", []):
        if isinstance(descendant, Comment):
            continue
        if not isinstance(descendant, NavigableString):
            continue
        parent = descendant.parent
        skip = False
        while parent is not None and parent is not root:
            if isinstance(parent, Tag) and parent.name in {"script", "style", "template"}:
                skip = True
                break
            parent = parent.parent
        if skip:
            continue
        parts.append(normalize_text_node(str(descendant)))
    return "".join(parts)


def normalize(value: Any) -> str:
    if isinstance(value, Tag):
        return normalize_node(value)
    if isinstance(value, str):
        # If it looks like HTML, parse it first.
        if "<" in value and ">" in value:
            try:
                soup = BeautifulSoup(value, "html.parser")
                return normalize_node(soup)
            except Exception:
                pass
        return normalize_text_node(value)
    # Fallback for objects with descendants.
    if hasattr(value, "descendants"):
        return normalize_node(value)
    return normalize_text_node(value)


# Backwards-compatible aliases.
normalize_text = normalize


def _is_skip(value):
    return False
