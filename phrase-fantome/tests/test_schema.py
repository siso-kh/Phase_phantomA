"""Schema validation for every snapshot output."""

from pathlib import Path

from extract.classify import classify_html

SNAP = Path("data/snapshots")


def _valid(result):
    assert set(result.keys()) == {
        "schema", "etat", "texte", "capture", "manche", "observed",
        "preuve", "candidats_retenus", "rejets", "notes",
    }
    assert result["etat"] in ("trouvée", "absente", "ambiguë")
    assert isinstance(result["capture"], str)
    assert isinstance(result["manche"], (str, type(None)))
    assert isinstance(result["observed"], (str, type(None)))
    assert isinstance(result["candidats_retenus"], list)
    assert isinstance(result["rejets"], list)
    assert isinstance(result["notes"], str)
    if result["etat"] == "trouvée":
        assert isinstance(result["texte"], str)
        assert isinstance(result["preuve"], dict)
    else:
        assert result["texte"] is None


def test_schema_all_snapshots():
    for path in sorted(SNAP.glob("*.html")):
        html = path.read_text(encoding="utf-8")
        _valid(classify_html(f'<section id="sec-bulletin">{html}</section>'))
