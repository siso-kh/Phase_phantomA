"""Validation order: source, status, then the validity window."""

from datetime import datetime
from pathlib import Path

from bs4 import BeautifulSoup

from extract.discover import find_candidates
from extract.metadata import Meta, resolve
from extract.validate import _get, evaluate


def dt(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def current(**fields):
    base = dict(source="official", status="current", label="Bulletin officiel",
                valide_de=dt("2026-01-01T00:00:00Z"), valide_jusqua=dt("2026-01-02T00:00:00Z"))
    base.update(fields)
    return Meta(**base)


class Broken:
    def get(self, key):
        raise RuntimeError("boom")


def test_start_is_included():
    assert evaluate(current(), "2026-01-01T00:00:00Z") == (True, "valide")


def test_end_is_excluded():
    assert evaluate(current(), "2026-01-02T00:00:00Z") == (False, "expire")


def test_demonstration_is_rejected_on_source():
    meta = current(source="example", label="Démonstration · En vigueur · v991 · C")
    assert evaluate(meta, "2026-01-01T00:00:00Z") == (False, "demonstration")


def test_non_official():
    assert evaluate(current(source="foo", label="x"), "2026-01-01T00:00:00Z") == (False, "non-officiel")


def test_archive():
    assert evaluate(current(status="archive", label="Bulletin officiel · Archive"),
                    "2026-01-01T00:00:00Z") == (False, "archive")


def test_expired_status():
    assert evaluate(current(status="expired"), "2026-01-01T00:00:00Z") == (False, "expiré")


def test_missing_start_is_open():
    assert evaluate(current(valide_de=None), "2026-01-01T00:00:00Z") == (True, "valide")


def test_missing_observation_is_a_hard_failure():
    assert evaluate(current(), None) == (False, "t_obs manquant")
    assert evaluate(current(), "bad") == (False, "t_obs manquant")


def test_not_yet_valid():
    meta = current(valide_de=dt("2026-01-02T00:00:00Z"), valide_jusqua=dt("2026-01-03T00:00:00Z"))
    assert evaluate(meta, "2026-01-01T00:00:00Z") == (False, "pas-encore-valide")


def test_label_alone_proves_the_source():
    meta = current(source=None, status=None, label="Bulletin officiel · En vigueur · v1 · A")
    assert evaluate(meta, "2026-01-01T00:00:00Z") == (True, "valide")


def test_evaluate_accepts_a_dict_and_string_bounds():
    meta = {
        "source": "official",
        "status": "current",
        "label": "x",
        "valide_de": "2026-01-01T00:00:00Z",
        "valide_jusqua": "2026-01-02T00:00:00Z",
    }
    assert evaluate(meta, "2026-01-01T00:00:00Z") == (True, "valide")
    assert evaluate(meta, None) == (False, "t_obs manquant")
    assert _get({"a": 1}, "a") == 1
    assert _get(Broken(), "a") is None
    assert _get(42, "a") is None


def test_snapshot_06_block_a_expires():
    soup = BeautifulSoup(Path("data/snapshots/06.html").read_text(encoding="utf-8"), "html.parser")
    section = soup.new_tag("section", id="sec-bulletin")
    for child in list(soup.contents):
        section.append(child.extract())
    reasons = []
    for block in find_candidates(section):
        meta = resolve(block)
        bloc_id = block.element.get("id") or (meta.ids[0] if meta.ids else None)
        if bloc_id and "A" in str(bloc_id):
            reasons.append(evaluate(meta, "2026-10-12T09:30:00Z")[1])
    assert reasons == ["expire"]
