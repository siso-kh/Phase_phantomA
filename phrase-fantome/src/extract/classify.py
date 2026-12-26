"""Classify a P6 snapshot into the phrase-fantome JSON result."""

from __future__ import annotations

import copy
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from bs4 import BeautifulSoup, Tag

from .discover import find_candidates
from .scope import resolve_section
from .clock import now
from .metadata import resolve
from .normalize import normalize
from .validate import evaluate


def now():
    """Return the current UTC time. Delegates to tests.fake_clock when present."""
    try:
        import tests.fake_clock as _fc

        return _fc.now()
    except Exception:  # pragma: no cover - fallback when tests package is absent
        return datetime.now(timezone.utc)


def _text_without_metadata(element: Tag) -> str:
    return normalize(element)


def _capture_manche_observed(soup: BeautifulSoup, section: Any = None):
    root = section if section is not None else soup
    capture = None
    observed_raw = None
    manche = None

    # Prefer data-* attributes on #sec-bulletin (live capture).
    if hasattr(root, "get"):
        attr_capture = root.get("data-capture")
        if attr_capture not in (None, ""):
            capture = str(attr_capture).strip()
        attr_observed = root.get("data-observed")
        if attr_observed not in (None, ""):
            observed_raw = str(attr_observed).strip()

    import re

    # h1 fallback for capture.
    if capture is None:
        h1 = None
        if hasattr(root, "find"):
            h1 = root.find("h1")
        if h1 is None:
            h1 = soup.find("h1")
        if h1:
            m = re.search(r"instantan[ée]\s+([0-9a-f]+)", h1.get_text(" ", strip=True), re.I)
            if m:
                capture = m.group(1)

    header = None
    if hasattr(root, "find"):
        header = root.find("header")
    if header is None:
        header = soup.find("header")
    if header:
        m = re.search(r"manche\s+([0-9A-Za-z]+)", header.get_text(" ", strip=True), re.I)
        if m:
            manche = m.group(1)
        if observed_raw is None:
            t = header.find("time", attrs={"datetime": True})
            if t and t.get("datetime"):
                observed_raw = str(t.get("datetime")).strip()
    return capture, manche, observed_raw


def _fmt_dt(value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, str):
        from .metadata import parse_utc

        value = parse_utc(value)
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return str(value)


def classify_html(html: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")

    section = resolve_section(soup)
    capture, manche, observed_raw = _capture_manche_observed(soup, section)
    observed_dt = None
    if observed_raw:
        from .metadata import parse_utc

        observed_dt = parse_utc(observed_raw)

    survivors: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    if section is not None:
        for block in find_candidates(section):
            # Skip text-only containers already covered by their metadata-owning parent.
            if (block.element.name or "").lower() == "p":
                continue
            meta = resolve(block)
            accepted, reason = evaluate(meta, observed_dt if observed_dt is not None else observed_raw)
            if not accepted:
                rejected.append({"bloc": block.bloc_id, "version": meta.version, "raison": reason})
                continue
            text = _text_without_metadata(block.element)
            bloc_id = block.bloc_id
            record = {
                "bloc": bloc_id,
                "version": meta.version,
                "source": meta.source,
                "statut": meta.status,
                "valide_de": _fmt_dt(meta.valide_de),
                "valide_jusqua": _fmt_dt(meta.valide_jusqua),
                "raison": reason,
                "_text": text,
            }
            survivors.append(record)

    # Distinct normalized texts.
    distinct: dict[str, list[dict[str, Any]]] = {}
    for rec in survivors:
        distinct.setdefault(rec["_text"], []).append(rec)

    def public(rec: dict[str, Any]) -> dict[str, Any]:
        return {
            "bloc": rec["bloc"],
            "version": rec["version"],
            "source": rec["source"],
            "statut": rec["statut"],
            "valide_de": rec["valide_de"],
            "valide_jusqua": rec["valide_jusqua"],
            "raison": rec["raison"],
        }

    if not survivors:
        etat = "absente"
        texte = None
        preuve = None
        candidats_retenus = []
        notes = "aucun bloc valide"
    elif len(distinct) == 1:
        etat = "trouvée"
        texte = next(iter(distinct))
        first = distinct[texte][0]
        preuve = {
            "bloc": first["bloc"],
            "version": first["version"],
            "source": first["source"],
            "status": first["statut"],
            "from": _fmt_dt(first["valide_de"]),
            "until": _fmt_dt(first["valide_jusqua"]),
            "published": None,
            "raison": "unique bloc officiel en vigueur",
        }
        candidats_retenus = []
        for r in survivors:
            candidats_retenus.append({
                "bloc": r["bloc"],
                "version": r["version"],
                "source": r["source"],
                "status": r["statut"],
                "from": _fmt_dt(r["valide_de"]),
                "until": _fmt_dt(r["valide_jusqua"]),
                "published": None,
                "texte": r["_text"],
            })
        notes = "unique bloc officiel en vigueur"
    else:
        etat = "ambiguë"
        texte = None
        preuve = None
        candidats_retenus = []
        for r in survivors:
            candidats_retenus.append({
                "bloc": r["bloc"],
                "version": r["version"],
                "source": r["source"],
                "status": r["statut"],
                "from": _fmt_dt(r["valide_de"]),
                "until": _fmt_dt(r["valide_jusqua"]),
                "published": None,
                "texte": r["_text"],
            })
        notes = "plusieurs textes distincts"

    for rec in survivors:
        rec.pop("_text", None)

    result = {
        "schema": "p6.phrase-fantome/1",
        "etat": etat,
        "texte": texte,
        "capture": capture,
        "manche": manche,
        "observed": observed_raw,
        "preuve": preuve,
        "candidats_retenus": candidats_retenus,
        "rejets": rejected,
        "notes": notes,
    }
    return result

