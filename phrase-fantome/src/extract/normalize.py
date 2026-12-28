"""Text normalization helpers for phrase-fantome."""

from __future__ import annotations

import copy
import re
import unicodedata

from bs4 import BeautifulSoup, Comment, NavigableString, Tag

SKIP_TAGS = {"script", "style", "template"}
ARIA_TOKENS_RE = re.compile(r"\s+")
SPACES_RE = re.compile(r"\s+")


def _is_info_id(tag: Tag) -> bool:
    """True for any container that carries an `info-*` id."""
    element_id = tag.get("id")
    return isinstance(element_id, str) and element_id.lower().startswith("info-")


def _aria_tokens(clone: Tag) -> list[str]:
    """Collect the ids that any aria-labelledby in the subtree points at."""
    tokens: list[str] = []
    for element in [clone, *clone.find_all(True)]:
        raw = element.get("aria-labelledby")
        if raw:
            tokens.extend(token for token in ARIA_TOKENS_RE.split(str(raw).strip()) if token)
    return tokens


def _remove_for_text(clone: Tag) -> None:
    """Remove every node that holds metadata rather than phrase text."""
    for token in _aria_tokens(clone):
        for target in list(clone.find_all(id=token)):
            target.decompose()
    for time_tag in list(clone.find_all("time")):
        time_tag.decompose()
    for element in list(clone.find_all(True)):
        if _is_info_id(element) or element.name in SKIP_TAGS:
            element.decompose()


def normalize_text_node(value: str) -> str:
    part = re.sub(SPACES_RE, " ", str(value).strip())
    return unicodedata.normalize("NFC", part)


def normalize_node(node) -> str:
    """Concatenate the text nodes of a tag in document order, with no separator."""
    if isinstance(node, str):
        return normalize_text_node(node)
    clone = copy.copy(node)
    if isinstance(clone, Tag):
        _remove_for_text(clone)
    parts: list[str] = []
    for descendant in getattr(clone, "descendants", []):
        if isinstance(descendant, Comment) or not isinstance(descendant, NavigableString):
            continue
        parts.append(normalize_text_node(str(descendant)))
    return "".join(parts)


def normalize(value) -> str:
    """Normalize a tag, an HTML string or a plain text value."""
    if isinstance(value, Tag):
        return normalize_node(value)
    if isinstance(value, str):
        if "<" in value and ">" in value:
            try:
                return normalize_node(BeautifulSoup(value, "html.parser"))
            except Exception:
                pass
        return normalize_text_node(value)
    if hasattr(value, "descendants"):
        return normalize_node(value)
    return normalize_text_node(value)


# Backwards-compatible alias.
normalize_text = normalize
