"""Classify a P6 snapshot into the phrase-fantome JSON result."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Optional

from bs4 import BeautifulSoup, Tag

from .discover import find_candidates
from .metadata import parse_utc, resolve
from .normalize import normalize
from .scope import resolve_section
from .validate import evaluate

SCHEMA = "p6.phrase-fantome/1"
CAPTURE_RE = re.compile(r"instantan[ée]\s+([0-9a-f]+)", re.I)
MANCHE_RE = re.compile(r"manche\s+([0-9A-Za-z]+)", re.I)


def _attribute(element: Any, name: str) -> Optional[str]:
    if not hasattr(element, "get"):
        return None
    raw = element.get(name)
    if raw in (None, ""):
        return None
    return str(raw).strip()


def _find(root: Any, name: str) -> Optional[Tag]:
    if not hasattr(root, "find"):
        return None
    return root.find(name)


def _capture_manche_observed(soup: BeautifulSoup, section: Any = None):
    """Read capture, round and observation time. The section wins, the document is the fallback."""
    root = section if section is not None else soup
    capture = _attribute(root, "data-capture")
    observed_raw = _attribute(root, "data-observed")
    manche = None

    if capture is None:
        heading = _find(root, "h1") or _find(soup, "h1")
        if heading is not None:
            match = CAPTURE_RE.search(heading.get_text(" ", strip=True))
            if match:
                capture = match.group(1)

    header = _find(root, "header") or _find(soup, "header")
    if header is not None:
        match = MANCHE_RE.search(header.get_text(" ", strip=True))
        if match:
            manche = match.group(1)
        if observed_raw is None:
            time_tag = header.find("time", attrs={"datetime": True})
            if time_tag is not None and time_tag.get("datetime"):
                observed_raw = str(time_tag.get("datetime")).strip()

    return capture, manche, observed_raw


def _fmt_dt(value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, str):
        value = parse_utc(value)
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return str(value)


def _retained(record: dict[str, Any]) -> dict[str, Any]:
    """Public form of a surviving block."""
    return {
        "bloc": record["bloc"],
        "version": record["version"],
        "source": record["source"],
        "status": record["statut"],
        "from": record["valide_de"],
        "until": record["valide_jusqua"],
        "published": None,
        "texte": record["_text"],
    }


def _preuve(record: dict[str, Any]) -> dict[str, Any]:
    return {
        "bloc": record["bloc"],
        "version": record["version"],
        "source": record["source"],
        "status": record["statut"],
        "from": record["valide_de"],
        "until": record["valide_jusqua"],
        "published": None,
        "raison": "unique bloc officiel en vigueur",
    }


def _collect(section: Optional[Tag], observed: Any) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return the surviving records and the rejected blocks of the section."""
    survivors: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    if section is None:
        return survivors, rejected

    for block in find_candidates(section):
        # A paragraph never owns metadata when its parent already carries it.
        if (block.element.name or "").lower() == "p":
            continue
        meta = resolve(block)
        accepted, reason = evaluate(meta, observed)
        if not accepted:
            rejected.append({"bloc": block.bloc_id, "version": meta.version, "raison": reason})
            continue
        survivors.append({
            "bloc": block.bloc_id,
            "version": meta.version,
            "source": meta.source,
            "statut": meta.status,
            "valide_de": _fmt_dt(meta.valide_de),
            "valide_jusqua": _fmt_dt(meta.valide_jusqua),
            "raison": reason,
            "_text": normalize(block.element),
        })
    return survivors, rejected


def classify_html(html: str) -> dict[str, Any]:
    """Classify one snapshot. Return the JSON-ready result."""
    soup = BeautifulSoup(html, "html.parser")
    section = resolve_section(soup)
    capture, manche, observed_raw = _capture_manche_observed(soup, section)
    observed = parse_utc(observed_raw) if observed_raw else observed_raw
    survivors, rejected = _collect(section, observed)

    texts: dict[str, list[dict[str, Any]]] = {}
    for record in survivors:
        texts.setdefault(record["_text"], []).append(record)

    if not survivors:
        etat, texte, preuve, notes = "absente", None, None, "aucun bloc valide"
    elif len(texts) == 1:
        etat, notes = "trouvée", "unique bloc officiel en vigueur"
        texte = next(iter(texts))
        preuve = _preuve(texts[texte][0])
    else:
        etat, texte, preuve, notes = "ambiguë", None, None, "plusieurs textes distincts"

    return {
        "schema": SCHEMA,
        "etat": etat,
        "texte": texte,
        "capture": capture,
        "manche": manche,
        "observed": observed_raw,
        "preuve": preuve,
        "candidats_retenus": [_retained(record) for record in survivors],
        "rejets": rejected,
        "notes": notes,
    }
