"""Output contract: reasons, required keys, schema, file name."""

from pathlib import Path

import pytest

from extract.emit import classify_file, require_raison, validate_output, write_output


def _result(**fields):
    base = {
        "schema": "p6.phrase-fantome/1",
        "etat": "absente",
        "texte": None,
        "capture": "cap",
        "manche": None,
        "observed": None,
        "preuve": None,
        "candidats_retenus": [],
        "rejets": [],
        "notes": "aucun bloc valide",
    }
    base.update(fields)
    return base


def test_valid_result_passes():
    assert validate_output(_result())["etat"] == "absente"


def test_missing_key_is_rejected():
    with pytest.raises(ValueError):
        validate_output({"etat": "absente"})


def test_missing_raison_is_rejected():
    with pytest.raises(ValueError):
        require_raison(_result(preuve={"raison": ""}))
    with pytest.raises(ValueError):
        require_raison(_result(notes=""))
    with pytest.raises(ValueError):
        require_raison(_result(candidats_retenus=[{"raison": ""}]))
    with pytest.raises(ValueError):
        require_raison(_result(rejets=[{"raison": ""}]))


def test_write_output_then_reuse_the_file(tmp_path):
    path = write_output(_result(), tmp_path)
    assert path == tmp_path / "cap.json"
    assert path.exists()


def test_write_output_without_capture_uses_a_uuid(tmp_path):
    written = write_output(_result(capture=None), tmp_path)
    assert written.suffix == ".json"
    assert written.exists()


def test_classify_file_writes_and_returns(tmp_path):
    result = classify_file(Path("data/examples/demo.html"), tmp_path)
    assert result["etat"] == "trouvée"
    assert list(tmp_path.glob("*.json"))


def test_classify_file_without_output_folder():
    result = classify_file("data/snapshots/02.html", None)
    assert isinstance(result, dict)
