from bs4 import BeautifulSoup
from extract.metadata import resolve, parse_utc, parse_label, _map_source, _map_status, Meta


def _block(html):
    soup = BeautifulSoup(html, "html.parser")
    # return first element with id starting bloc-
    for el in soup.find_all(True):
        if str(el.get("id", "")).lower().startswith("bloc-"):
            return el
    return soup.find(True)


def test_parse_utc_variants():
    from datetime import datetime, timezone
    assert parse_utc(None) is None
    assert parse_utc("") is None
    assert parse_utc("bad") is None
    dt = parse_utc(datetime(2026, 1, 1, tzinfo=timezone.utc))
    assert dt is not None
    assert parse_utc("2026-01-01T00:00:00Z") is not None
    assert parse_utc("2026-01-01 00:00:00") is None
    assert parse_utc("2026-01-01T00:00:00+02:00") is not None


def test_parse_label_and_maps():
    assert parse_label(None) == {}
    assert parse_label("Bulletin officiel · En vigueur · v13 · B")["source"] == "official"
    assert _map_source("official") == "official"
    assert _map_source("foo") == "foo"
    assert _map_source(None) is None
    assert _map_status("current") == "current"
    assert _map_status("foo") == "foo"
    assert _map_status(None) is None


def test_aria_labelledby_and_meta():
    html = """
    <section id="bloc-X" aria-labelledby="info-X">
      <b id="info-X">Bulletin officiel · En vigueur · v1 · X</b>
      <p>Hello</p>
      <time datetime="2026-01-01T00:00:00Z"></time>
      <time datetime="2026-01-02T00:00:00Z"></time>
    </section>
    """
    m = resolve(_block(html))
    assert m.source == "official"


def test_block_meta_fallback():
    from extract.discover import Block
    soup = BeautifulSoup("<section><p>x</p></section>", "html.parser")
    el = soup.find("section")
    import types
    blk = types.SimpleNamespace(element=el, metadata={"source": "official", "status": "current", "version": "2",
                                    "info": "Bulletin officiel · En vigueur · v2 · Z",
                                    "from": "2026-01-01T00:00:00Z", "until": "2026-01-02T00:00:00Z",
                                    "times": ["2026-01-01T00:00:00Z", "2026-01-02T00:00:00Z"]})
    m = resolve(blk)
    assert m.version == "2"


def test_attribute_fallback_and_timestamps():
    html = """
    <section id="bloc-Y" data-source="example" data-status="archive" data-version="9"
             data-from="2026-01-01T00:00:00Z" data-until="2026-01-02T00:00:00Z">
      <p>Hi 2026-01-01 2026-01-02</p>
    </section>
    """
    m = resolve(_block(html))
    assert m.source == "example"


def test_tag_direct():
    from bs4 import Tag
    html = "<section id='bloc-Z'>x</section>"
    soup = BeautifulSoup(html, "html.parser")
    el = soup.find("section")
    m = resolve(el)
    assert isinstance(m, Meta)


def test_invalid_block_type():
    try:
        resolve(123)
    except TypeError:
        pass
    else:
        # _block_element raises TypeError for non-Tag/non-Block
        assert False
