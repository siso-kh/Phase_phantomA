"""Snapshot classification tests."""

from pathlib import Path

from extract.classify import classify_html
from extract.emit import classify_file


SNAP = Path("data/snapshots")


def _state(path):
    html = (SNAP / path).read_text(encoding="utf-8")
    return classify_html(f'<section id="sec-bulletin">{html}</section>')['etat']


# 01: trap — archived block ends exactly at observation (end exclusive), current block starts at it.
def test_01():
    assert _state("01.html") == "trouvée"
    assert classify_html(f'<section id="sec-bulletin">{(SNAP / "01.html").read_text()}')["texte"] == "–· TunisLa page est mise à jour."


# 02: trap — figure/q layout, no data-* on block, aria-label only.
def test_02():
    assert _state("02.html") == "trouvée"


# 03: trap — li with only aria-labelledby, archived -> no survivor.
def test_03():
    assert _state("03.html") == "absente"


# 04: trap — two valid blocks with different texts -> ambiguous.
def test_04():
    assert _state("04.html") == "ambiguë"


# 05: trap — Démonstration v991 decoy rejected on source before version; real data in aside.
def test_05():
    assert _state("05.html") == "trouvée"


# 06: trap — block A says current but ends exactly at observation (end exclusive).
def test_06():
    assert _state("06.html") == "trouvée"


# 07: trap — metadata in footer after text, dates in <time>.
def test_07():
    assert _state("07.html") == "trouvée"
    assert classify_html(f'<section id="sec-bulletin">{(SNAP / "07.html").read_text()}')["texte"] == "Le guichet ouvre à midi.–· Tunis"


# 08: trap — Arabic RTL, split span/em, v991 decoy.
def test_08():
    assert _state("08.html") == "trouvée"
    assert classify_html(f'<section id="sec-bulletin">{(SNAP / "08.html").read_text()}')["texte"] == "–· Tunisتفتحالقاعةأبوابها بعد قليل."


# Synthetic: two identical survivors collapse to a single trouvee.
def test_synthetic_identical_survivors():
    html = """
    <h1>Instantané synth01</h1>
    <header>Manche SYNTH · <time datetime="2026-10-12T09:30:00Z">x</time></header>
    <main><div>
      <section id="bloc-A" data-source="official" data-status="current" data-version="1"
               data-from="2026-10-12T09:30:00Z" data-until="2026-10-12T10:00:00Z">
        <p>Hello.</p>
      </section>
      <section id="bloc-B" data-source="official" data-status="current" data-version="2"
               data-from="2026-10-12T09:30:00Z" data-until="2026-10-12T10:00:00Z">
        <p>Hello.</p>
      </section>
    </div></main>
    """
    result = classify_html(f'<section id="sec-bulletin">{html}</section>')
    assert result["etat"] == "trouvée"
    assert result["texte"] == "Hello."


# Synthetic: two conflicting survivors stay ambigue.
def test_synthetic_conflicting_survivors():
    html = """
    <h1>Instantané synth02</h1>
    <header>Manche SYNTH · <time datetime="2026-10-12T09:30:00Z">x</time></header>
    <main><div>
      <section id="bloc-A" data-source="official" data-status="current" data-version="1"
               data-from="2026-10-12T09:30:00Z" data-until="2026-10-12T10:00:00Z">
        <p>Hello.</p>
      </section>
      <section id="bloc-B" data-source="official" data-status="current" data-version="2"
               data-from="2026-10-12T09:30:00Z" data-until="2026-10-12T10:00:00Z">
        <p>Goodbye.</p>
      </section>
    </div></main>
    """
    result = classify_html(f'<section id="sec-bulletin">{html}</section>')
    assert result["etat"] == "ambiguë"


# Synthetic: all-archive file yields absente.
def test_synthetic_all_archive():
    html = """
    <h1>Instantané synth03</h1>
    <header>Manche SYNTH · <time datetime="2026-10-12T09:30:00Z">x</time></header>
    <main><div>
      <section id="bloc-A" data-source="official" data-status="archive" data-version="1"
               data-from="2026-10-12T09:00:00Z" data-until="2026-10-12T09:30:00Z">
        <p>Hello.</p>
      </section>
    </div></main>
    """
    result = classify_html(html)
    assert result["etat"] == "absente"
