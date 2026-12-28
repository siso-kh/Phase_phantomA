"""Snapshots read capture, round and observation time, and format the output."""

from datetime import datetime, timezone

from bs4 import BeautifulSoup

from extract.classify import _capture_manche_observed, _fmt_dt, classify_html
from extract.metadata import Meta
from extract.validate import evaluate


def test_classify_without_section():
    result = classify_html("<html><body><p>no capture</p></body></html>")
    assert result["etat"] == "absente"
    assert result["capture"] is None


def test_header_without_time():
    result = classify_html("<h1>Instantané abc</h1><header>Manche X</header><main></main>")
    assert "capture" in result


def test_section_attributes_win():
    html = '<section id="sec-bulletin" data-capture="cap9" data-observed="2026-01-01T00:00:00Z"></section>'
    soup = BeautifulSoup(html, "html.parser")
    from extract.scope import resolve_section

    capture, _, observed = _capture_manche_observed(soup, resolve_section(soup))
    assert capture == "cap9"
    assert observed == "2026-01-01T00:00:00Z"


def test_capture_and_manche_from_document():
    soup = BeautifulSoup(
        "<h1>Instantané abc123</h1>"
        "<header>Manche Z <time datetime='2026-01-01T00:00:00Z'></time></header>",
        "html.parser",
    )
    capture, manche, observed = _capture_manche_observed(soup)
    assert capture == "abc123"
    assert manche == "Z"
    assert observed == "2026-01-01T00:00:00Z"


def test_fmt_dt():
    assert _fmt_dt(None) is None
    assert _fmt_dt("2026-01-01T00:00:00Z") == "2026-01-01T00:00:00Z"
    assert _fmt_dt(datetime(2026, 1, 1, tzinfo=timezone.utc)) == "2026-01-01T00:00:00Z"
    assert _fmt_dt(123) == "123"


def test_validate_expired_and_string_bounds():
    meta = Meta(source="official", status="expired", label="x",
                valide_de=datetime(2026, 1, 1, tzinfo=timezone.utc),
                valide_jusqua=datetime(2026, 1, 2, tzinfo=timezone.utc))
    assert evaluate(meta, "2026-01-01T00:00:00Z") == (False, "expiré")

    meta = Meta(source="official", status="current", label="x",
                valide_de="2026-01-01T00:00:00Z", valide_jusqua="2026-01-02T00:00:00Z")
    assert evaluate(meta, datetime(2026, 1, 1, tzinfo=timezone.utc)) == (True, "valide")
    assert evaluate(meta, datetime(2026, 1, 1)) == (True, "valide")
    assert evaluate(meta, "bad") == (False, "t_obs manquant")
