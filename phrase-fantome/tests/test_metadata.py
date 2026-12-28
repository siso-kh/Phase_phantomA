"""Metadata resolution: attribute, aria, visible label, block metadata."""

import types
import warnings
from datetime import datetime, timezone

from bs4 import BeautifulSoup

from extract.metadata import (
    Meta,
    map_source,
    map_status,
    parse_label,
    parse_utc,
    resolve,
)


def _block(html):
    soup = BeautifulSoup(html, "html.parser")
    element = soup.find(True)
    for tag in soup.find_all(True):
        if tag.get_text(strip=True):
            element = tag
            break
    return types.SimpleNamespace(element=element, metadata={})


def _first(html):
    """Return the first element whose id starts with `bloc-`, else the first element."""
    soup = BeautifulSoup(html, "html.parser")
    for element in soup.find_all(True):
        if str(element.get("id", "")).lower().startswith("bloc-"):
            return element
    return soup.find(True)


def test_attribute_path():
    html = ('<article data-source="official" data-status="current" data-version="7"'
            ' data-from="2026-01-01T00:00:00Z" data-until="2026-01-02T00:00:00Z"><p>text</p></article>')
    meta = resolve(_block(html))
    assert (meta.source, meta.status, meta.version) == ("official", "current", "7")
    assert meta.valide_de is not None and meta.valide_jusqua is not None
    assert meta.provenance["source"] == "attribute"


def test_aria_label_path():
    html = ('<section aria-label="Bulletin officiel · En vigueur · v9 · X"><p>text</p>'
            '<time datetime="2026-02-02T00:00:00Z">x</time>'
            '<time datetime="2026-02-03T00:00:00Z">y</time></section>')
    meta = resolve(_block(html))
    assert (meta.source, meta.status, meta.version) == ("official", "current", "9")
    assert meta.provenance["source"] == "aria"
    assert meta.provenance["valide_de"] == "time"


def test_visible_label_path():
    html = ('<figure><figcaption><small><b id="info-Z">Démonstration · Archive · v42 · Z</b><br>'
            '<time datetime="2026-03-03T00:00:00Z">a</time> – '
            '<time datetime="2026-03-04T00:00:00Z">b</time></small></figcaption><p>text</p></figure>')
    soup = BeautifulSoup(html, "html.parser")
    meta = resolve(types.SimpleNamespace(element=soup.find("figure"), metadata={}))
    assert (meta.source, meta.status, meta.version) == ("example", "archive", "42")
    assert meta.valide_jusqua is not None


def test_aria_labelledby_path():
    html = ('<div aria-labelledby="info-Q"><b id="info-Q">Bulletin officiel · En vigueur · v5 · Q</b>'
            '<p>text</p><time datetime="2026-04-04T00:00:00Z">a</time>'
            '<time datetime="2026-04-05T00:00:00Z">b</time></div>')
    soup = BeautifulSoup(html, "html.parser")
    meta = resolve(types.SimpleNamespace(element=soup.find("div"), metadata={}))
    assert (meta.source, meta.status, meta.version) == ("official", "current", "5")


def test_attribute_wins_over_label():
    html = ('<article data-source="example" data-status="archive" data-version="1"'
            ' aria-label="Bulletin officiel · En vigueur · v999 · Z"><p>text</p>'
            '<time datetime="2026-05-05T00:00:00Z">a</time>'
            '<time datetime="2026-05-06T00:00:00Z">b</time></article>')
    meta = resolve(_block(html))
    assert (meta.source, meta.status, meta.version) == ("example", "archive", "1")


def test_block_metadata_fallback():
    soup = BeautifulSoup("<section><p>x</p></section>", "html.parser")
    block = types.SimpleNamespace(
        element=soup.find("section"),
        metadata={
            "source": "official",
            "status": "current",
            "version": "2",
            "info": "Bulletin officiel · En vigueur · v2 · Z",
            "from": "2026-01-01T00:00:00Z",
            "until": "2026-01-02T00:00:00Z",
            "times": ["2026-01-01T00:00:00Z", "2026-01-02T00:00:00Z"],
        },
    )
    meta = resolve(block)
    assert meta.version == "2"
    assert meta.provenance["valide_de"] == "metadata"
    assert meta.label == "Bulletin officiel · En vigueur · v2 · Z"


def test_single_timestamp_is_the_start():
    meta = resolve(_block('<div><p>text</p><time datetime="2026-06-06T00:00:00Z">x</time></div>'))
    assert meta.valide_de is not None
    assert meta.valide_jusqua is None


def test_iso_text_timestamp():
    meta = resolve(_block("<div><p>text 2026-07-07T00:00:00Z 2026-07-08T00:00:00Z</p></div>"))
    assert meta.valide_de is not None
    assert meta.valide_jusqua is not None


def test_invalid_attribute_keeps_the_raw_value_as_reason():
    meta = resolve(_block('<section data-from="bad" data-until="2026-01-02T00:00:00Z"><p>text</p></section>'))
    assert meta.raison == "bad"
    assert meta.valide_de is None


def test_unresolvable_warns():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        meta = resolve(_block("<div><p>text</p></div>"))
    assert meta.source is None
    assert any("unresolved" in str(item.message) for item in caught)


def test_parse_utc_variants():
    assert parse_utc(None) is None
    assert parse_utc("") is None
    assert parse_utc("bad") is None
    assert parse_utc(datetime(2026, 1, 1, tzinfo=timezone.utc)) is not None
    assert parse_utc("2026-01-01T00:00:00Z") is not None
    assert parse_utc("2026-01-01 00:00:00") is None
    assert parse_utc("2026-01-01T00:00:00+02:00") is not None


def test_parse_label():
    assert parse_label(None) == {}
    label = parse_label("Démonstration · Archive · v5 · X")
    assert label == {"source": "example", "status": "archive", "version": "5"}


def test_mappers():
    assert map_source("official") == "official"
    assert map_source("Bulletin officiel") == "official"
    assert map_source("foo") == "foo"
    assert map_source(None) is None
    assert map_status("Échu") == "expired"
    assert map_status("foo") == "foo"
    assert map_status(None) is None


def test_meta_is_a_mapping_view():
    meta = Meta(source="official", status="current", version="1")
    assert meta.to_dict()["source"] == "official"
    assert meta["status"] == "current"
    assert meta.get("missing", 5) == 5
    assert meta.valid_from is None
    assert meta.id is None


def test_resolve_accepts_a_tag():
    soup = BeautifulSoup("<section id='bloc-Z'>x</section>", "html.parser")
    assert isinstance(resolve(soup.find("section")), Meta)


def test_resolve_rejects_a_bad_type():
    try:
        resolve(123)
    except TypeError:
        return
    raise AssertionError("resolve() must raise TypeError")
