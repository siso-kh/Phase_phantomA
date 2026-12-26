from bs4 import BeautifulSoup
from extract.scope import resolve_section, candidates_outside


def test_resolve_section_missing():
    soup = BeautifulSoup("<div></div>", "html.parser")
    assert resolve_section(soup) is None


def test_resolve_section_duplicate():
    soup = BeautifulSoup('<section id="sec-bulletin"></section><section id="sec-bulletin"></section>', "html.parser")
    assert resolve_section(soup) is None


def test_resolve_section_single():
    soup = BeautifulSoup('<section id="sec-bulletin">x</section>', "html.parser")
    sec = resolve_section(soup)
    assert sec is not None
    node = soup.find("section")
    assert candidates_outside(sec, [node]) == []
