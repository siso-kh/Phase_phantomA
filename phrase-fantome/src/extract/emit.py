"""Emit and persist classification output."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from .classify import classify_html
from .paths import schema_path

REQUIRED_KEYS = (
    "schema",
    "etat",
    "texte",
    "capture",
    "manche",
    "observed",
    "preuve",
    "candidats_retenus",
    "rejets",
    "notes",
)


def require_raison(obj: dict[str, Any]) -> None:
    """Reject a result that lacks a reason or notes."""
    preuve = obj.get("preuve")
    if preuve is not None and not preuve.get("raison"):
        raise ValueError("missing raison in preuve")
    for candidate in obj.get("candidats_retenus", []):
        if not candidate.get("raison") and "raison" in candidate:
            raise ValueError("missing raison in candidat")
    if not obj.get("notes"):
        raise ValueError("missing notes")
    for rejected in obj.get("rejets", []):
        if not rejected.get("raison"):
            raise ValueError("missing raison in rejet")


def _validate_schema(obj: dict[str, Any]) -> None:
    path = schema_path()
    if not path.exists():
        return
    try:
        import jsonschema
    except ImportError:
        return
    schema = json.loads(path.read_text(encoding="utf-8"))
    jsonschema.validate(obj, schema)


def validate_output(obj: dict[str, Any]) -> dict[str, Any]:
    """Check the contract of docs/schema.json and the required keys."""
    require_raison(obj)
    for key in REQUIRED_KEYS:
        if key not in obj:
            raise ValueError(f"missing {key}")
    _validate_schema(obj)
    return obj


def write_output(obj: dict[str, Any], out_dir: str | Path) -> Path:
    """Write the result as `<capture>.json` in `out_dir`. Return the path."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    capture = obj.get("capture") or uuid.uuid4().hex
    out_path = out / f"{capture}.json"
    out_path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out_path


def classify_file(path: str | Path, out_dir: str | Path | None = None) -> dict[str, Any]:
    """Classify one HTML file, validate the result, and write it when `out_dir` is given."""
    html = Path(path).read_text(encoding="utf-8")
    result = classify_html(html)
    validate_output(result)
    if out_dir is not None:
        write_output(result, out_dir)
    return result
