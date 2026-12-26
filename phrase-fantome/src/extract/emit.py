"""Emit and persist classification output."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from .classify import classify_html


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _schema_path() -> Path:
    return _project_root() / "docs" / "schema.json"


def require_raison(obj: dict[str, Any]) -> None:
    if obj.get("preuve") is not None:
        if not obj["preuve"].get("raison"):
            raise ValueError("missing raison in preuve")
    for c in obj.get("candidats_retenus", []):
        if not c.get("raison") and "raison" in c:
            raise ValueError("missing raison in candidat")
    if not obj.get("notes"):
        raise ValueError("missing notes")
    for r in obj.get("rejets", []):
        if not r.get("raison"):
            raise ValueError("missing raison in rejet")


def validate_output(obj: dict[str, Any]) -> dict[str, Any]:
    require_raison(obj)
    schema_path = _schema_path()
    if schema_path.exists():
        try:
            import jsonschema

            schema = json.loads(schema_path.read_text(encoding="utf-8"))
            jsonschema.validate(obj, schema)
        except ImportError:
            pass
    # Basic required keys.
    for key in ("schema", "etat", "texte", "capture", "manche", "observed", "preuve", "candidats_retenus", "rejets", "notes"):
        if key not in obj:
            raise ValueError(f"missing {key}")
    return obj


def write_output(obj: dict[str, Any], out_dir: str | Path) -> Path:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    capture = obj.get("capture") or uuid.uuid4().hex
    out_path = out / f"{capture}.json"
    out_path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(obj, ensure_ascii=False, indent=2))
    return out_path


def classify_file(path: str | Path, out_dir: str | Path | None = None) -> dict[str, Any]:
    html = Path(path).read_text(encoding="utf-8")
    result = classify_html(html)
    validate_output(result)
    if out_dir is not None:
        write_output(result, out_dir)
    return result
