from datetime import datetime, timezone

from extract.metadata import Meta
from extract.validate import evaluate


def dt(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def test_start_inclusive_accepted():
    meta = Meta(source="official", status="current", label="Bulletin officiel",
                valide_de=dt("2026-01-01T00:00:00Z"), valide_jusqua=dt("2026-01-02T00:00:00Z"))
    ok, reason = evaluate(meta, "2026-01-01T00:00:00Z")
    assert ok is True


def test_end_exclusive_rejected():
    meta = Meta(source="official", status="current", label="Bulletin officiel",
                valide_de=dt("2026-01-01T00:00:00Z"), valide_jusqua=dt("2026-01-02T00:00:00Z"))
    ok, reason = evaluate(meta, "2026-01-02T00:00:00Z")
    assert ok is False
    assert reason == "expire"


def test_v991_decoy_rejected_on_source():
    meta = Meta(source="example", status="current", label="Démonstration · En vigueur · v991 · C",
                valide_de=dt("2026-01-01T00:00:00Z"), valide_jusqua=dt("2026-01-02T00:00:00Z"))
    ok, reason = evaluate(meta, "2026-01-01T00:00:00Z")
    assert ok is False
    assert reason == "demonstration"


def test_non_official():
    meta = Meta(source="foo", status="current", label="x",
                valide_de=dt("2026-01-01T00:00:00Z"), valide_jusqua=dt("2026-01-02T00:00:00Z"))
    ok, reason = evaluate(meta, "2026-01-01T00:00:00Z")
    assert reason == "non-officiel"


def test_archive():
    meta = Meta(source="official", status="archive", label="Bulletin officiel · Archive",
                valide_de=dt("2026-01-01T00:00:00Z"), valide_jusqua=dt("2026-01-02T00:00:00Z"))
    ok, reason = evaluate(meta, "2026-01-01T00:00:00Z")
    assert reason == "archive"


def test_missing_start_open():
    meta = Meta(source="official", status="current", label="Bulletin officiel",
                valide_de=None, valide_jusqua=dt("2026-01-02T00:00:00Z"))
    ok, reason = evaluate(meta, "2026-01-01T00:00:00Z")
    assert ok is True

def test_missing_t_obs_hard_failure():
    meta = Meta(source="official", status="current", label="Bulletin officiel",
                valide_de=dt("2026-01-01T00:00:00Z"), valide_jusqua=dt("2026-01-02T00:00:00Z"))
    ok, reason = evaluate(meta, None)
    assert reason == "t_obs manquant"


def test_pas_encore():
    meta = Meta(source="official", status="current", label="Bulletin officiel",
                valide_de=dt("2026-01-02T00:00:00Z"), valide_jusqua=dt("2026-01-03T00:00:00Z"))
    ok, reason = evaluate(meta, "2026-01-01T00:00:00Z")
    assert reason == "pas-encore-valide"


def test_label_bulletin_officiel_passes_without_source():
    meta = Meta(source=None, status=None, label="Bulletin officiel · En vigueur · v1 · A",
                valide_de=dt("2026-01-01T00:00:00Z"), valide_jusqua=dt("2026-01-02T00:00:00Z"))
    ok, reason = evaluate(meta, "2026-01-01T00:00:00Z")
    assert ok is True


def test_snapshot_06_bloc_a_expire():
    from bs4 import BeautifulSoup
    from pathlib import Path
    from extract.discover import find_candidates
    from extract.metadata import resolve
    soup = BeautifulSoup(Path("data/snapshots/06.html").read_text(), "html.parser")
    section = soup.new_tag("section", id="sec-bulletin")
    for child in list(soup.contents):
        section.append(child.extract())
    for b in find_candidates(section):
        m = resolve(b)
        bloc_id = (b.element.get("id") or (m.ids[0] if m.ids else None))
        if bloc_id and "A" in str(bloc_id):
            ok, reason = evaluate(m, "2026-10-12T09:30:00Z")
            assert reason == "expire", (bloc_id, reason)
