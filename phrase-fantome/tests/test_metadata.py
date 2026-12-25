import warnings
from bs4 import BeautifulSoup

from extract.discover import find_candidates
import types
from extract.metadata import Meta, resolve


def _block(html):
    soup = BeautifulSoup(html, "html.parser")
    el = soup.find(True)
    # find first element with text
    for tag in soup.find_all(True):
        if tag.get_text(strip=True):
            el = tag
            break
    return types.SimpleNamespace(element=el, metadata={})


def test_attribute_fallback_path():
    html = '<article data-source="official" data-status="current" data-version="7" data-from="2026-01-01T00:00:00Z" data-until="2026-01-02T00:00:00Z"><p>text</p></article>'
    m = resolve(_block(html))
    assert m.source == "official"
    assert m.status == "current"
    assert m.version == "7"
    assert m.valide_de is not None
    assert m.valide_jusqua is not None


def test_aria_label_fallback():
    html = '<section aria-label="Bulletin officiel · En vigueur · v9 · X"><p>text</p><time datetime="2026-02-02T00:00:00Z">x</time><time datetime="2026-02-03T00:00:00Z">y</time></section>'
    m = resolve(_block(html))
    assert m.source == "official"
    assert m.status == "current"
    assert m.version == "9"
    assert m.valide_de is not None
    assert m.valide_jusqua is not None


def test_visible_label_fallback():
    html = '<figure><figcaption><small><b id="info-Z">Démonstration · Archive · v42 · Z</b><br><time datetime="2026-03-03T00:00:00Z">a</time> – <time datetime="2026-03-04T00:00:00Z">b</time></small></figcaption><p>text</p></figure>'
    soup = BeautifulSoup(html, "html.parser")
    fig = soup.find("figure")
    m = resolve(types.SimpleNamespace(element=fig, metadata={}))
    assert m.source == "example"
    assert m.status == "archive"
    assert m.version == "42"
    assert m.valide_de is not None
    assert m.valide_jusqua is not None


def test_aria_labelledby_fallback():
    html = '<div aria-labelledby="info-Q"><b id="info-Q">Bulletin officiel · En vigueur · v5 · Q</b><p>text</p><time datetime="2026-04-04T00:00:00Z">a</time><time datetime="2026-04-05T00:00:00Z">b</time></div>'
    soup = BeautifulSoup(html, "html.parser")
    div = soup.find("div")
    m = resolve(types.SimpleNamespace(element=div, metadata={}))
    assert m.source == "official"
    assert m.status == "current"
    assert m.version == "5"


def test_attribute_wins_over_label():
    html = '<article data-source="example" data-status="archive" data-version="1" aria-label="Bulletin officiel · En vigueur · v999 · Z"><p>text</p><time datetime="2026-05-05T00:00:00Z">a</time><time datetime="2026-05-06T00:00:00Z">b</time></article>'
    m = resolve(_block(html))
    assert m.source == "example"
    assert m.status == "archive"
    assert m.version == "1"


def test_single_timestamp_is_start():
    html = '<p>text <time datetime="2026-06-06T00:00:00Z">x</time></p>'
    # wrap in div to be a block-like element with text
    html = '<div><p>text</p><time datetime="2026-06-06T00:00:00Z">x</time></div>'
    m = resolve(_block(html))
    assert m.valide_de is not None
    assert m.valide_jusqua is None


def test_iso_text_timestamp():
    html = '<div><p>text 2026-07-07T00:00:00Z 2026-07-08T00:00:00Z</p></div>'
    m = resolve(_block(html))
    assert m.valide_de is not None
    assert m.valide_jusqua is not None


def test_unresolvable_warns():
    html = '<div><p>text</p></div>'
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        m = resolve(_block(html))
    assert m.source is None
    assert any("unresolved" in str(x.message) for x in w)


def test_meta_type():
    html = '<article data-source="official"><p>text</p></article>'
    m = resolve(_block(html))
    assert isinstance(m, Meta)
