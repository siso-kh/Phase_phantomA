from bs4 import BeautifulSoup
from pathlib import Path
import types

from extract.clock import now, set_now, reset, can_load_page, record_load, last_load
from extract.scope import resolve_section, candidates_outside
from extract.capture import read_capture, guarded
from extract.emit import classify_file, validate_output
from extract.metadata import resolve, parse_utc
from extract.audit import decide, metrics, format_rate
from extract.normalize import normalize, normalize_text_node
from extract.discover import find_candidates
from datetime import datetime, timezone, timedelta


def test_clock_budget():
    reset()
    set_now(datetime(2026, 1, 1, tzinfo=timezone.utc))
    assert can_load_page() is True
    record_load()
    assert can_load_page() is False
    set_now(datetime(2026, 1, 1, 0, 31, tzinfo=timezone.utc))
    assert can_load_page() is True
    reset()
    assert last_load() is None


def test_scope_outside():
    soup = BeautifulSoup('<section id="sec-bulletin"><p>x</p></section><p>y</p>', "html.parser")
    sec = resolve_section(soup)
    outside = [n for n in soup.find_all("p") if n.parent is not sec]
    assert candidates_outside(sec, outside)


def test_capture_read():
    tag = BeautifulSoup('<div data-capture="abc"></div>', "html.parser").find("div")
    assert read_capture(tag) == "abc"
    g = guarded(tag, lambda: "ok")
    assert g.capture == "abc"


def test_emit_validate():
    from pathlib import Path
    import tempfile, os
    d = Path(tempfile.mkdtemp())
    res = classify_file("data/snapshots/02.html" if Path("data/snapshots/02.html").exists() else "data/snapshots/02.html", d)
    # bare file yields section absente but still valid
    validate_output(res)


def test_metadata_provenance():
    html = '<section aria-label="Bulletin officiel · En vigueur · v9 · X"><p>text</p><time datetime="2026-02-02T00:00:00Z">x</time><time datetime="2026-02-03T00:00:00Z">y</time></section>'
    soup = BeautifulSoup(html, "html.parser")
    el = soup.find("section")
    m = resolve(types.SimpleNamespace(element=el, metadata={}))
    assert "source" in m.provenance
    assert parse_utc("2026-01-01T00:00:00Z") is not None


def test_audit_views_and_decoys():
    row = {"challenge_pass": 0, "views_60s": 13, "decoys_60s": 0}
    assert decide(row, threshold=10) == "block"
    row2 = {"challenge_pass": 0, "views_60s": 3, "decoys_60s": 0}
    assert decide(row2, threshold=10) == "allow"
    m = metrics([{"truth": "legitimate", "views_60s": 1, "decoys_60s": 0, "challenge_pass": 0},
                 {"truth": "automated", "views_60s": 10, "decoys_60s": 0, "challenge_pass": 0}], 5)
    assert "allowed_legit" in m
    assert format_rate(1, 2) == "1/2 = 50.0 %"


def test_normalize_text_node():
    assert normalize_text_node("  a   b  ") == "a b"
    assert normalize("  a   b  ") == "a b"


def test_discover_metadata_after_text():
    from bs4 import BeautifulSoup
    html = '<section id="sec-bulletin"><article><p>This is a long enough text run.</p><span data-source="official"></span></article></section>'
    soup = BeautifulSoup(html, "html.parser")
    sec = resolve_section(soup)
    cands = find_candidates(sec)
    assert len(cands) >= 1
