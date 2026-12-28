"""Discovery of candidate blocks: no tag rule, no class rule."""

from bs4 import BeautifulSoup

from extract.discover import _is_metadata_hit, _promote, find_candidates
from extract.scope import resolve_section


def _section(html):
    soup = BeautifulSoup(f'<section id="sec-bulletin">{html}</section>', "html.parser")
    return resolve_section(soup)


def test_promote_climbs_to_text_container():
    section = _section('<article><span data-source="official"></span>'
                       "<p>This is a long enough text run for promotion.</p></article>")
    promoted = _promote(section.find("span"), section)
    assert promoted is section.find("article")


def test_promote_keeps_long_hit():
    section = _section('<article data-source="official">Long enough text to stay here.</article>')
    hit = section.find("article")
    assert _promote(hit, section) is hit


def test_metadata_hit_on_aria_label():
    section = _section('<article aria-label="Bulletin officiel · En vigueur · v1 · A"><p>text</p></article>')
    assert _is_metadata_hit(section.find("article"), section) is True


def test_metadata_hit_on_aria_labelledby():
    section = _section('<article aria-labelledby="lbl"><span id="lbl">Bulletin officiel</span>'
                       "<p>text long enough here</p></article>")
    assert _is_metadata_hit(section.find("article"), section) is True


def test_non_metadata_element_is_not_a_hit():
    section = _section("<article><p>text</p></article>")
    assert _is_metadata_hit(section.find("article"), section) is False


def test_bloc_id_comes_from_the_id():
    section = _section('<article id="bloc-X" data-source="official">'
                       "<p>text long enough here</p></article>")
    candidates = find_candidates(section)
    assert [candidate.bloc_id for candidate in candidates] == ["bloc-X"]


def test_nested_hit_is_dropped():
    section = _section('<article data-source="official"><div data-version="2">'
                       "<p>text long enough here</p></div></article>")
    assert len(find_candidates(section)) == 1


def test_no_section_returns_no_candidate():
    assert find_candidates(None) == []
