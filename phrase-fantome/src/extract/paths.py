"""Filesystem locations shared by the modules."""

from __future__ import annotations

from pathlib import Path


def project_root() -> Path:
    """Return the phrase-fantome folder (two levels above this module)."""
    return Path(__file__).resolve().parents[2]


def schema_path() -> Path:
    """Return the JSON output contract."""
    return project_root() / "docs" / "schema.json"
