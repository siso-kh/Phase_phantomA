from bs4 import BeautifulSoup
from extract.classify import classify_html, _fmt_dt, _capture_manche_observed
from extract.validate import evaluate
from extract.metadata import Meta
from datetime import datetime, timezone


def test_classify_minimal():
    html = "<html><body><p>no capture</p></body></html>"
    r = classify_html(html)
    assert r["etat"] in ("trouvée", "absente", "ambiguë")


def test_classify_header_no_time():
    html = "<h1>Instantané abc</h1><header>Manche X</header><main></main>"
    r = classify_html(html)
    assert "capture" in r


def test_fmt_dt():
    assert _fmt_dt(None) is None
    assert _fmt_dt("2026-01-01T00:00:00Z") is not None
    assert _fmt_dt(datetime(2026,1,1,tzinfo=timezone.utc)) is not None
    assert _fmt_dt(123) == "123"


def test_validate_str_and_expired():
    meta = Meta(source="official", status="expired", label="x",
                valide_de=datetime(2026,1,1,tzinfo=timezone.utc),
                valide_jusqua=datetime(2026,1,2,tzinfo=timezone.utc))
    ok, reason = evaluate(meta, "2026-01-01T00:00:00Z")
    assert reason == "expiré"
    # str bounds
    meta2 = Meta(source="official", status="current", label="x",
                 valide_de="2026-01-01T00:00:00Z", valide_jusqua="2026-01-02T00:00:00Z")
    ok, reason = evaluate(meta2, datetime(2026,1,1,tzinfo=timezone.utc))
    assert ok is True
    # naive observed
    ok, reason = evaluate(meta2, datetime(2026,1,1))
    assert ok is True
    # invalid observed
    ok, reason = evaluate(meta2, "bad")
    assert reason == "t_obs manquant"


def test_capture_manche():
    soup = BeautifulSoup("<h1>Instantané abc123</h1><header>Manche Z <time datetime='2026-01-01T00:00:00Z'></time></header>", "html.parser")
    c, m, o = _capture_manche_observed(soup)
    assert c == "abc123"
    assert m == "Z"
    assert o == "2026-01-01T00:00:00Z"
