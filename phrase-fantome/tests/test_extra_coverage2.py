from bs4 import BeautifulSoup
from types import SimpleNamespace
from extract import metadata
from extract.metadata import resolve, parse_label, parse_utc, Meta


def _resolve_html(html):
    soup = BeautifulSoup(html, "html.parser")
    el = soup.find(True)
    return resolve(SimpleNamespace(element=el, metadata={}))


def test_metadata_attribute_and_aria():
    m = _resolve_html('<section data-source="official" data-status="current" data-version="3" data-from="2026-01-01T00:00:00Z" data-until="2026-01-02T00:00:00Z"><p>text</p></section>')
    assert m.source == "official"
    assert m.status == "current"
    assert m.provenance["source"] == "attribute"


def test_metadata_aria_label():
    m = _resolve_html('<section aria-label="Bulletin officiel · En vigueur · v9 · X"><p>text</p></section>')
    assert m.source == "official"
    assert m.provenance["source"] == "aria"


def test_metadata_visible_label():
    m = _resolve_html('<section><b id="info-A">Bulletin officiel · En vigueur · v2 · A</b><p>text</p></section>')
    assert m.source == "official"


def test_metadata_aria_labelledby():
    html = '<section aria-labelledby="lbl"><span id="lbl">Bulletin officiel · En vigueur · v4 · A</span><p>text</p></section>'
    m = _resolve_html(html)
    assert m.source == "official"


def test_metadata_times():
    m = _resolve_html('<section><p>text</p><time datetime="2026-02-02T00:00:00Z">x</time><time datetime="2026-02-03T00:00:00Z">y</time></section>')
    assert m.valide_de is not None
    assert m.valide_jusqua is not None
    assert m.provenance["valide_de"] == "time"


def test_metadata_bad_timestamp_raison():
    m = _resolve_html('<section data-from="bad" data-until="2026-01-02T00:00:00Z"><p>text</p></section>')
    assert m.raison == "bad"


def test_parse_utc_naive():
    assert parse_utc("2026-01-01T00:00:00") is None


def test_parse_label_variants():
    p = parse_label("Démonstration · Archive · v5 · X")
    assert p["source"] == "example"
    assert p["status"] == "archive"
    assert p["version"] == "5"


def test_meta_dict():
    m = Meta(source="official", status="current", version="1")
    d = m.to_dict()
    assert d["source"] == "official"
    assert "provenance" in d
