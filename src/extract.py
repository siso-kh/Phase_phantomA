#!/usr/bin/env python3
"""P6 · La Phrase fantôme — offline snapshot extractor.

Reads a Studrz P6 practice snapshot (or any HTML with the same metadata
conventions) and returns the valid official sentence at the observation time.

Usage:
    python src/extract.py data/snapshots/01.html
    python src/extract.py data/snapshots/04.html --pretty
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

from bs4 import BeautifulSoup, Tag

SCHEMA = "p6.phrase-fantome/1"

SOURCES = {
    "official": "official",
    "officiel": "official",
    "bulletin officiel": "official",
    "example": "example",
    "exemple": "example",
    "démonstration": "example",
    "demonstration": "example",
    "demo": "example",
}
STATUSES = {
    "current": "current",
    "en vigueur": "current",
    "valide": "current",
    "archive": "archive",
    "archivé": "archive",
    "archived": "archive",
    "expired": "expired",
    "expiré": "expired",
    "expire": "expired",
    "échu": "expired",
    "echu": "expired",
}

WS_RE = re.compile(r"\s+")
INFO_ID_RE = re.compile(r"^info-", re.I)
BLOC_ID_RE = re.compile(r"^bloc-", re.I)
LABEL_SPLIT_RE = re.compile(r"[·•]")


# --------------------------------------------------------------------------- helpers

def parse_utc(value: str | None) -> datetime | None:
    """Parse an ISO-8601 timestamp as UTC-aware. 'Z' and offsets are handled."""
    if not value:
        return None
    value = value.strip()
    if value.endswith(("Z", "z")):
        value = value[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(value)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def fmt_utc(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def normalize_text(text: str) -> str:
    """NFC, collapse Unicode whitespace runs, trim. Keeps case, accents, punctuation."""
    text = unicodedata.normalize("NFC", text)
    return WS_RE.sub(" ", text).strip()


def normalize_key(value: str | None) -> str | None:
    if value is None:
        return None
    v = normalize_text(value).lower()
    return v or None


def parse_label(label: str | None) -> dict[str, str]:
    """Parse a visible label like 'Bulletin officiel · Archive · v12 · A'."""
    out: dict[str, str] = {}
    if not label:
        return out
    parts = [p.strip() for p in LABEL_SPLIT_RE.split(label) if p.strip()]
    for part in parts:
        low = part.lower()
        if low in SOURCES:
            out["source"] = SOURCES[low]
        elif low in STATUSES:
            out["status"] = STATUSES[low]
        m = re.fullmatch(r"v(\d+)", part, re.I)
        if m:
            out["version"] = m.group(1)
        if re.fullmatch(r"[A-Za-z]", part) and "letter" not in out:
            out["letter"] = part
    return out


def _attr_from_block(block: Tag, name: str) -> str | None:
    """First non-empty value of attribute `name` on the block or a descendant."""
    if block.get(name):
        return str(block.get(name)).strip()
    el = block.find(attrs={name: True})
    if el is not None and el.get(name):
        return str(el.get(name)).strip()
    return None


def _label_from_block(block: Tag, soup: BeautifulSoup) -> str | None:
    """Visible label: b#info-*, aria-label, or aria-labelledby target."""
    b = block.find("b", id=INFO_ID_RE)
    if b and b.get_text(" ", strip=True):
        return b.get_text(" ", strip=True)
    if block.get("aria-label"):
        return str(block.get("aria-label")).strip()
    labelledby = block.get("aria-labelledby")
    if labelledby:
        target = soup.find(id=str(labelledby).split()[0])
        if target and target.get_text(" ", strip=True):
            return target.get_text(" ", strip=True)
    for el in block.find_all(attrs={"aria-label": True}):
        return str(el.get("aria-label")).strip()
    return None


def content_text(block: Tag) -> str:
    """Descendant text in document order, metadata subtrees removed, no separators added."""
    clone = copy.deepcopy(block)
    removable = ["small", "time", "figcaption"]
    while True:
        node = clone.find(removable)
        if node is None:
            node = clone.find(id=INFO_ID_RE)
        if node is None:
            break
        node.decompose()
    return normalize_text(clone.get_text(""))


def find_blocks(soup: BeautifulSoup) -> list[Tag]:
    """Candidate blocks by id='bloc-*'; fallback to elements carrying metadata."""
    blocks = [t for t in soup.find_all(True) if BLOC_ID_RE.match(str(t.get("id", "")))]
    if blocks:
        return blocks

    # Fallback for unseen layouts without bloc-* ids: topmost nodes that carry metadata.
    meta_attrs = ("data-source", "data-status", "data-version", "data-from", "data-until", "aria-label")
    found: list[Tag] = []
    for t in soup.find_all(True):
        has_meta = any(t.get(a) for a in meta_attrs) or t.find("b", id=INFO_ID_RE) is not None
        if not has_meta:
            continue
        if any((p.get("id", "") and BLOC_ID_RE.match(str(p.get("id", "")))) for p in t.parents):
            continue
        if any(p in found for p in t.parents):
            continue
        found.append(t)
    return found


# --------------------------------------------------------------------------- extraction

def read_block(block: Tag, soup: BeautifulSoup) -> dict:
    label = _label_from_block(block, soup)
    lab = parse_label(label)

    source_raw = _attr_from_block(block, "data-source")
    status_raw = _attr_from_block(block, "data-status")
    version_raw = _attr_from_block(block, "data-version")
    from_raw = _attr_from_block(block, "data-from")
    until_raw = _attr_from_block(block, "data-until")
    published_raw = _attr_from_block(block, "data-published") or _attr_from_block(block, "data-publication")

    times = [str(t.get("datetime")).strip() for t in block.find_all("time", datetime=True) if t.get("datetime")]
    from_raw = from_raw or (times[0] if len(times) >= 1 else None)
    until_raw = until_raw or (times[1] if len(times) >= 2 else None)

    source = SOURCES.get(normalize_key(source_raw) or "", None) or lab.get("source")
    status = STATUSES.get(normalize_key(status_raw) or "", None) or lab.get("status")
    version = version_raw or lab.get("version")

    block_id = block.get("id") or (f"bloc-{lab['letter']}" if "letter" in lab else None)

    d_from = parse_utc(from_raw)
    d_until = parse_utc(until_raw)
    d_published = parse_utc(published_raw) or d_from  # no separate publication date -> validity start

    return {
        "bloc": block_id,
        "source": source,
        "source_brute": source_raw,
        "status": status,
        "status_brut": status_raw,
        "version": version,
        "label": label,
        "from": fmt_utc(d_from),
        "until": fmt_utc(d_until),
        "published": fmt_utc(d_published),
        "_from": d_from,
        "_until": d_until,
        "_published": d_published,
        "texte": content_text(block),
    }


def validate(candidate: dict, observed: datetime) -> tuple[bool, str]:
    """Official, not archived/expired, published and valid: start <= t < end."""
    if candidate["source"] != "official":
        return False, f"source non officielle ({candidate['source'] or 'inconnue'})"
    if candidate["status"] == "archive":
        return False, "archive"
    if candidate["status"] == "expired":
        return False, "expiré"
    d_from, d_until, d_pub = candidate["_from"], candidate["_until"], candidate["_published"]
    if d_from is None or d_until is None:
        return False, "dates de validité manquantes"
    if observed < d_from:
        return False, "pas encore valide (début > observation)"
    if not (observed < d_until):
        return False, "hors de la fenêtre de validité (fin exclue)"
    if d_pub is not None and observed < d_pub:
        return False, "pas encore publié"
    if not candidate["texte"]:
        return False, "texte vide"
    return True, "officiel, non archivé, publié et valide à l'observation"


def extract(html: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")

    h1 = soup.find("h1")
    capture = None
    if h1:
        m = re.search(r"instantan[ée]\s+([0-9a-f]+)", h1.get_text(" ", strip=True), re.I)
        if m:
            capture = m.group(1)

    top_header = soup.find("header")
    manche = None
    observed_raw = None
    if top_header:
        m = re.search(r"manche\s+([0-9A-Za-z]+)", top_header.get_text(" ", strip=True), re.I)
        if m:
            manche = m.group(1)
        t = top_header.find("time", datetime=True)
        if t:
            observed_raw = str(t.get("datetime")).strip()
    observed = parse_utc(observed_raw)

    if observed is None:
        return {
            "schema": SCHEMA,
            "etat": "absente",
            "texte": None,
            "capture": capture,
            "manche": manche,
            "observed": observed_raw,
            "preuve": None,
            "candidats_retenus": [],
            "rejets": [],
            "notes": "instant d'observation illisible",
        }

    retained: list[dict] = []
    rejected: list[dict] = []
    for block in find_blocks(soup):
        c = read_block(block, soup)
        ok, reason = validate(c, observed)
        if ok:
            retained.append(c)
        else:
            rejected.append({"bloc": c["bloc"], "version": c["version"], "raison": reason})

    distinct: dict[str, list[dict]] = {}
    for c in retained:
        distinct.setdefault(c["texte"], []).append(c)

    def public(c: dict) -> dict:
        return {
            "bloc": c["bloc"],
            "version": c["version"],
            "source": "official",
            "status": c["status"],
            "from": c["from"],
            "until": c["until"],
            "published": c["published"],
            "texte": c["texte"],
        }

    if not distinct:
        state, text, proof, notes = "absente", None, None, "aucun candidat valide"
    elif len(distinct) == 1:
        text, group = next(iter(distinct.items()))
        first = group[0]
        state = "trouvée"
        proof = {
            "bloc": first["bloc"],
            "version": first["version"],
            "source": "official",
            "status": first["status"],
            "from": first["from"],
            "until": first["until"],
            "published": first["published"],
            "raison": "officiel, non archivé, publié et valide à l'observation (début inclus, fin exclue)",
        }
        notes = "un seul texte distinct valide"
        if len(group) > 1:
            notes += f" ({len(group)} blocs concordants)"
    else:
        state, text, proof = "ambiguë", None, None
        notes = "plusieurs textes valides distincts sans critère pour trancher"

    return {
        "schema": SCHEMA,
        "etat": state,
        "texte": text,
        "capture": capture,
        "manche": manche,
        "observed": fmt_utc(observed),
        "preuve": proof,
        "candidats_retenus": [public(c) for c in retained],
        "rejets": rejected,
        "notes": notes,
    }


def extract_file(path: str | Path) -> dict:
    return extract(Path(path).read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="P6 · La Phrase fantôme — extractor")
    parser.add_argument("snapshot", help="path to the HTML snapshot")
    parser.add_argument("--pretty", action="store_true", help="indent the JSON output")
    args = parser.parse_args(argv)

    result = extract_file(args.snapshot)
    print(json.dumps(result, ensure_ascii=False, indent=2 if args.pretty else None))
    return 0


if __name__ == "__main__":
    sys.exit(main())
