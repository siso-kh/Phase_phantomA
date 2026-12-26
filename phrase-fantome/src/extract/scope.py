"""Scope helpers: everything is confined to #sec-bulletin."""

from __future__ import annotations

from bs4 import BeautifulSoup, Tag
from typing import Iterable, List, Optional


def resolve_section(soup: BeautifulSoup) -> Optional[Tag]:
    """Return the single element with id='sec-bulletin', or None."""
    matches = [el for el in soup.find_all(id="sec-bulletin")]
    if len(matches) != 1:
        return None
    return matches[0]


def candidates_outside(section: Tag, nodes: Iterable) -> List:
    """Return nodes whose ancestor chain does not contain section."""
    outside = []
    for node in nodes:
        if isinstance(node, Tag):
            el = node
        else:
            el = getattr(node, "element", node)
        if not isinstance(el, Tag):
            outside.append(node)
            continue
        cur = el
        found = False
        while cur is not None:
            if cur is section:
                found = True
                break
            cur = cur.parent
        if not found:
            outside.append(node)
    return outside
